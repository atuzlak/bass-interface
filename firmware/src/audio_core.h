/*
 * bass-(inter)face · prototype v1 — hardware-independent audio helpers
 *
 * Sample format conversion and the two small rate-matching decisions of the
 * firmware. Everything here is pure C without SDK dependencies so that it is
 * compiled and tested on the build host as well (tests/test_audio_core.c).
 *
 * There is deliberately no gain, mixing or filtering anywhere: samples are
 * moved bit-exactly between the converters and USB (SPEC 16, design
 * philosophy "no digital mixing or DSP in the signal path").
 *
 * SPDX-License-Identifier: MIT
 */
#ifndef BF_AUDIO_CORE_H
#define BF_AUDIO_CORE_H

#include <stdbool.h>
#include <stdint.h>

/* ---- I2S ring buffers ---------------------------------------------------- */

#define BF_RING_WORDS        1024u                 /* 32-bit words, L/R interleaved      */
#define BF_RING_FRAMES       (BF_RING_WORDS / 2u)  /* 512 frames = 10.7 ms at 48 kHz     */
#define BF_RING_FRAME_MASK   (BF_RING_FRAMES - 1u)
#define BF_RING_BYTES_LOG2   12u                   /* 1024 words * 4 bytes = 2^12        */

/* Distance from a to b on the frame ring (how far b is ahead of a). */
static inline uint32_t bf_ring_dist(uint32_t a, uint32_t b) {
  return (b - a) & BF_RING_FRAME_MASK;
}

/* ---- sample formats ------------------------------------------------------ */

/* Word delivered by the i2s_rx PIO program -> signed 24-bit sample.
 * Layout: [31] I2S delay bit, [30:7] sample, [6:0] slot padding. */
static inline int32_t bf_s24_from_i2s_rx(uint32_t word) {
  return (int32_t) (word << 1) >> 8;
}

/* With 24-bit words in 32-bit slots the delay bit and the 7 padding bits of a
 * correctly aligned receive word are always zero. Used by the clock
 * supervisor (i2s.c) to notice a bit slip. */
#define BF_I2S_RX_ZERO_MASK  0x8000007Fu
static inline bool bf_i2s_rx_word_aligned(uint32_t word) {
  return (word & BF_I2S_RX_ZERO_MASK) == 0u;
}

/* Signed 24-bit sample -> word for the i2s_master PIO program. */
static inline uint32_t bf_i2s_tx_from_s24(int32_t s) {
  return ((uint32_t) s) << 8;
}

/* USB audio: 24-bit little-endian samples in 3-byte subslots. */
static inline void bf_put_s24le(uint8_t *p, int32_t s) {
  p[0] = (uint8_t) s;
  p[1] = (uint8_t) (s >> 8);
  p[2] = (uint8_t) (s >> 16);
}

static inline int32_t bf_get_s24le(const uint8_t *p) {
  uint32_t u = (uint32_t) p[0] | ((uint32_t) p[1] << 8) | ((uint32_t) p[2] << 16);
  return (int32_t) (u << 8) >> 8;
}

/* ---- explicit feedback value formats -------------------------------------- */

/* The feedback value is "sample frames per USB frame". TinyUSB computes it as
 * 16.16 fixed point. A full-speed device per USB 2.0 5.12.4.2 sends 10.14 in
 * 3 bytes, little endian (what macOS expects): the same number with two
 * fractional bits less. 48.0 = 0x00300000 (16.16) = 0x0C0000 (10.14).
 * Returns the packet length. */
static inline uint8_t bf_feedback_10_14(uint32_t fb_16_16, uint8_t buf[4]) {
  const uint32_t v = fb_16_16 >> 2;
  buf[0] = (uint8_t) v;
  buf[1] = (uint8_t) (v >> 8);
  buf[2] = (uint8_t) (v >> 16);
  buf[3] = 0;
  return 3;
}

static inline uint8_t bf_feedback_16_16(uint32_t fb_16_16, uint8_t buf[4]) {
  buf[0] = (uint8_t) fb_16_16;
  buf[1] = (uint8_t) (fb_16_16 >> 8);
  buf[2] = (uint8_t) (fb_16_16 >> 16);
  buf[3] = (uint8_t) (fb_16_16 >> 24);
  return 4;
}

/* ---- capture (ADC -> USB IN) packet sizing ------------------------------- */

/* The ADCs produce samples at the device's own clock rate (RP2040 crystal);
 * the host asks for one packet per 1 ms frame of its own clock. The firmware keeps about BF_CAP_TARGET frames between the
 * ADC write position and its read position and sends 47, 48 or 49 frames per
 * packet. USB Audio (FMT-2 2.3.1.1) and the Windows class driver require
 * that a packet never deviates by more than one sample frame from nominal.
 *
 * The fill level is read in the USB interrupt, whose latency varies, so the
 * decision uses a low-pass filtered level (time constant 32 packets) with a
 * dead band. The unfiltered level only acts as a safety net. */
#define BF_CAP_NOMINAL       48u
#define BF_CAP_TARGET        96u    /* 2 ms */
#define BF_CAP_HYST          3u     /* dead band around the target (filtered level), frames */
#define BF_CAP_GUARD         36u    /* unfiltered level this far off: correct at once       */
#define BF_CAP_RESYNC        144u   /* unfiltered level this far above the target: resync   */
#define BF_CAP_AVG_SHIFT     5u     /* filter: avg += (x - avg) / 32                        */
#define BF_CAP_AVG_Q         8u     /* fixed point: 8 fractional bits                       */

typedef struct {
  uint32_t avg_q;           /* filtered fill level, BF_CAP_AVG_Q fractional bits */
} bf_cap_state_t;

typedef struct {
  uint32_t packet_frames;   /* frames to put into this packet: 47, 48 or 49           */
  uint32_t take_frames;     /* of those, how many come from the ring (rest: silence)  */
  bool     resync;          /* fill level is implausible: caller re-centres the reader */
} bf_cap_plan_t;

/* Call when a stream starts or after a resync (reader placed at the target). */
static inline void bf_capture_reset(bf_cap_state_t *st) {
  st->avg_q = BF_CAP_TARGET << BF_CAP_AVG_Q;
}

static inline bf_cap_plan_t bf_capture_plan(bf_cap_state_t *st, uint32_t avail_frames) {
  bf_cap_plan_t p;
  p.resync = false;
  p.packet_frames = BF_CAP_NOMINAL;
  if (avail_frames > BF_CAP_TARGET + BF_CAP_RESYNC) {
    /* Reader stalled (or the ring wrapped): caller jumps to target, then nominal. */
    p.resync = true;
    p.take_frames = BF_CAP_NOMINAL;
    bf_capture_reset(st);
    return p;
  }

  /* avg += (x - avg) / 32, in unsigned arithmetic */
  st->avg_q = st->avg_q - (st->avg_q >> BF_CAP_AVG_SHIFT) + ((avail_frames << BF_CAP_AVG_Q) >> BF_CAP_AVG_SHIFT);
  const uint32_t avg = (st->avg_q + (1u << (BF_CAP_AVG_Q - 1u))) >> BF_CAP_AVG_Q;

  if (avg > BF_CAP_TARGET + BF_CAP_HYST || avail_frames > BF_CAP_TARGET + BF_CAP_GUARD) {
    p.packet_frames = BF_CAP_NOMINAL + 1u;
  } else if (avg + BF_CAP_HYST < BF_CAP_TARGET || avail_frames + BF_CAP_GUARD < BF_CAP_TARGET) {
    p.packet_frames = BF_CAP_NOMINAL - 1u;
  }
  p.take_frames = (avail_frames >= p.packet_frames) ? p.packet_frames : avail_frames;
  return p;
}

/* ---- playback (USB OUT -> DAC) ------------------------------------------- */

/* The elastic buffer for playback is TinyUSB's EP OUT FIFO: the host is
 * steered by the explicit feedback endpoint so that the FIFO stays near
 * BF_PB_FIFO_TARGET_BYTES (TinyUSB's AUDIO_FEEDBACK_METHOD_FIFO_COUNT). The
 * firmware drains exactly as many frames as the DAC has consumed and writes
 * them BF_PB_LEAD frames ahead of the DAC read position. */
#define BF_PB_FRAME_BYTES        6u                       /* 2 ch * 3 bytes       */
#define BF_PB_FIFO_FRAMES        576u                     /* 12 ms of room        */
#define BF_PB_FIFO_BYTES         (BF_PB_FIFO_FRAMES * BF_PB_FRAME_BYTES)
#define BF_PB_FIFO_TARGET_BYTES  (144u * BF_PB_FRAME_BYTES)  /* regulated level: 3 ms */
#define BF_PB_LEAD               144u                     /* 3 ms                 */

typedef enum {
  BF_PB_IDLE = 0,     /* no playback stream: DAC muted (XSMT low), ring holds silence */
  BF_PB_PREFILL,      /* stream open, waiting for the FIFO to reach its target        */
  BF_PB_RUN           /* stream running                                               */
} bf_pb_state_t;

/* How many frames must be written to the DAC ring now so that the write
 * position is BF_PB_LEAD frames ahead of the DAC. If the DAC has overtaken
 * the write position (the main loop was blocked for longer than the lead),
 * *restart is set and the caller moves its write position to the DAC
 * position first. */
static inline uint32_t bf_playback_frames_due(uint32_t dac_pos, uint32_t write_pos, bool *restart) {
  uint32_t ahead = bf_ring_dist(dac_pos, write_pos);   /* 0 .. RING-1 */
  *restart = false;
  if (ahead > BF_PB_LEAD) {
    /* Either we are (impossibly) too far ahead or the DAC has lapped us. */
    *restart = true;
    return BF_PB_LEAD;
  }
  return BF_PB_LEAD - ahead;
}

#endif
