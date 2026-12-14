/*
 * bass-(inter)face · prototype v1 — host test of src/audio_core.h
 *
 * Checks the sample format conversions bit-exactly and runs the capture
 * packet-size rule against simulated clock offsets between the device's
 * sample clock and the USB frame clock of the host.
 *
 * SPDX-License-Identifier: MIT
 */
#include <stdio.h>
#include <stdlib.h>

#include "audio_core.h"

static int failures;
#define CHECK(cond, ...)                                  \
  do {                                                    \
    if (!(cond)) {                                        \
      failures++;                                         \
      printf("FAIL %s:%d: ", __FILE__, __LINE__);         \
      printf(__VA_ARGS__);                                \
      printf("\n");                                       \
    }                                                     \
  } while (0)

/* What the PIO receive program pushes for a given 24-bit sample: delay bit,
 * 24 data bits MSB first, 7 padding bits (see i2s.pio). */
static uint32_t rx_word_of(int32_t s24) {
  return ((uint32_t) s24 & 0xFFFFFFu) << 7;
}

static void test_formats(void) {
  const int32_t samples[] = {0, 1, -1, 2, -2, 0x7FFFFF, -0x800000, 0x123456, -0x123456, 0x000100, -0x000100, 0x400000};
  for (unsigned i = 0; i < sizeof(samples) / sizeof(samples[0]); i++) {
    int32_t s = samples[i];
    /* ADC word -> sample */
    CHECK(bf_s24_from_i2s_rx(rx_word_of(s)) == s, "rx word of %d", s);
    /* padding and delay bit must not matter */
    CHECK(bf_s24_from_i2s_rx(rx_word_of(s) | 0x80000000u) == s, "rx delay bit ignored, %d", s);
    CHECK(bf_s24_from_i2s_rx(rx_word_of(s) | 0x7Fu) == s, "rx padding ignored, %d", s);
    /* sample -> USB bytes -> sample */
    uint8_t b[3];
    bf_put_s24le(b, s);
    CHECK(b[0] == ((uint32_t) s & 0xFF) && b[1] == (((uint32_t) s >> 8) & 0xFF) && b[2] == (((uint32_t) s >> 16) & 0xFF),
          "s24le bytes of %d", s);
    CHECK(bf_get_s24le(b) == s, "s24le round trip of %d", s);
    /* sample -> DAC word: MSB of the sample in bit 31, low 8 bits zero */
    uint32_t w = bf_i2s_tx_from_s24(s);
    CHECK((w & 0xFFu) == 0, "tx padding of %d", s);
    CHECK((int32_t) w >> 8 == s, "tx word of %d", s);
  }
  /* Exhaustive bit-exactness over a coarse sweep of the whole 24-bit range. */
  for (int32_t s = -0x800000; s <= 0x7FFFFF; s += 257) {
    uint8_t b[3];
    bf_put_s24le(b, bf_s24_from_i2s_rx(rx_word_of(s)));
    if ((int32_t) bf_i2s_tx_from_s24(bf_get_s24le(b)) >> 8 != s) {
      CHECK(0, "ADC -> USB -> DAC not bit exact at %d", s);
      break;
    }
  }
}

/* Explicit feedback value: 16.16 (TinyUSB internal, Windows) and 10.14 in 3 bytes
 * (USB 2.0 5.12.4.2 for full speed, macOS). */
static void test_feedback_formats(void) {
  uint8_t b[4];
  /* 48.0 frames per frame */
  CHECK(bf_feedback_16_16(48u << 16, b) == 4 && b[0] == 0x00 && b[1] == 0x00 && b[2] == 0x30 && b[3] == 0x00, "16.16 of 48.0");
  CHECK(bf_feedback_10_14(48u << 16, b) == 3 && b[0] == 0x00 && b[1] == 0x00 && b[2] == 0x0C, "10.14 of 48.0 = 0x0C0000");
  /* limits used by the stack: 47.0 and 49.0 */
  bf_feedback_10_14(47u << 16, b);
  CHECK(b[0] == 0x00 && b[1] == 0xC0 && b[2] == 0x0B, "10.14 of 47.0 = 0x0BC000");
  bf_feedback_10_14(49u << 16, b);
  CHECK(b[0] == 0x00 && b[1] == 0x40 && b[2] == 0x0C, "10.14 of 49.0 = 0x0C4000");
  /* 48.0005 (about +10 ppm): 16.16 = 0x00300021 -> 10.14 = 0x0C0008 */
  bf_feedback_10_14(0x00300021u, b);
  CHECK(b[0] == 0x08 && b[1] == 0x00 && b[2] == 0x0C, "10.14 keeps 14 fractional bits");
  /* every value in the legal range: decoded 10.14 equals the 16.16 value within one 10.14 step (61 micro-frames) */
  for (uint32_t v = 47u << 16; v <= 49u << 16; v += 37) {
    uint8_t n = bf_feedback_10_14(v, b);
    uint32_t dec = (uint32_t) b[0] | ((uint32_t) b[1] << 8) | ((uint32_t) b[2] << 16);
    if (n != 3 || dec != (v >> 2) || (dec << 2) > v || v - (dec << 2) > 3 || (dec >> 14) < 47 || (dec >> 14) > 49) {
      CHECK(0, "10.14 conversion of 0x%08x", v);
      break;
    }
    bf_feedback_16_16(v, b);
    if (((uint32_t) b[0] | ((uint32_t) b[1] << 8) | ((uint32_t) b[2] << 16) | ((uint32_t) b[3] << 24)) != v) {
      CHECK(0, "16.16 little endian of 0x%08x", v);
      break;
    }
  }
  /* The known macOS failure: a host that reads the low three bytes of a 16.16 packet as
   * 10.14 sees 192 frames per frame. The 10.14 packet must not have that property. */
  bf_feedback_16_16(48u << 16, b);
  CHECK((((uint32_t) b[0] | ((uint32_t) b[1] << 8) | ((uint32_t) b[2] << 16)) >> 14) == 192, "16.16 misread as 10.14 gives 192");
  bf_feedback_10_14(48u << 16, b);
  CHECK((((uint32_t) b[0] | ((uint32_t) b[1] << 8) | ((uint32_t) b[2] << 16)) >> 14) == 48, "10.14 read as 10.14 gives 48");
}

static void test_rx_alignment(void) {
  CHECK(bf_i2s_rx_word_aligned(0), "silence is aligned");
  CHECK(bf_i2s_rx_word_aligned(rx_word_of(0x7FFFFF)) && bf_i2s_rx_word_aligned(rx_word_of(-0x800000))
            && bf_i2s_rx_word_aligned(rx_word_of(-1)), "full-scale and -1 words are aligned");
  /* the same words shifted by one bit either way (a bit slip) are detected for typical data */
  CHECK(!bf_i2s_rx_word_aligned(rx_word_of(-1) << 1), "slip by one bit early sets the delay bit");
  CHECK(!bf_i2s_rx_word_aligned(rx_word_of(-1) >> 1), "slip by one bit late sets a padding bit");
  CHECK(!bf_i2s_rx_word_aligned(rx_word_of(1) >> 3), "small positive sample, slip by three bits");
}

static void test_ring(void) {
  CHECK(bf_ring_dist(0, 0) == 0, "dist 0");
  CHECK(bf_ring_dist(10, 15) == 5, "dist 5");
  CHECK(bf_ring_dist(BF_RING_FRAMES - 2, 3) == 5, "dist across wrap");
  CHECK(bf_ring_dist(3, BF_RING_FRAMES - 2) == BF_RING_FRAMES - 5, "dist backwards");
  CHECK(BF_RING_WORDS * 4u == (1u << BF_RING_BYTES_LOG2), "ring bytes log2");
  CHECK(BF_CAP_TARGET + BF_CAP_RESYNC + 64u < BF_RING_FRAMES, "capture window fits the ring");
  CHECK(BF_PB_LEAD + 64u < BF_RING_FRAMES, "playback lead fits the ring");
}

static bf_cap_plan_t plan_fresh(uint32_t fill) {
  bf_cap_state_t st;
  bf_capture_reset(&st);
  return bf_capture_plan(&st, fill);
}

static void test_capture_plan_static(void) {
  bf_cap_plan_t p;
  bf_cap_state_t st;

  p = plan_fresh(BF_CAP_TARGET);
  CHECK(p.packet_frames == 48 && p.take_frames == 48 && !p.resync, "at target");
  /* one noisy reading inside the guard band does not change the packet size */
  p = plan_fresh(BF_CAP_TARGET + BF_CAP_GUARD);
  CHECK(p.packet_frames == 48, "single high reading is filtered");
  p = plan_fresh(BF_CAP_TARGET - BF_CAP_GUARD);
  CHECK(p.packet_frames == 48, "single low reading is filtered");
  /* outside the guard band the reaction is immediate */
  p = plan_fresh(BF_CAP_TARGET + BF_CAP_GUARD + 1);
  CHECK(p.packet_frames == 49 && p.take_frames == 49, "guard: long packet");
  p = plan_fresh(BF_CAP_TARGET - BF_CAP_GUARD - 1);
  CHECK(p.packet_frames == 47 && p.take_frames == 47, "guard: short packet");
  /* a persistent offset beyond the dead band is corrected */
  bf_capture_reset(&st);
  for (int i = 0; i < 200; i++) p = bf_capture_plan(&st, BF_CAP_TARGET + BF_CAP_HYST + 2);
  CHECK(p.packet_frames == 49, "persistent +5 frames -> long packets");
  bf_capture_reset(&st);
  for (int i = 0; i < 200; i++) p = bf_capture_plan(&st, BF_CAP_TARGET - BF_CAP_HYST - 2);
  CHECK(p.packet_frames == 47, "persistent -5 frames -> short packets");
  bf_capture_reset(&st);
  for (int i = 0; i < 200; i++) p = bf_capture_plan(&st, BF_CAP_TARGET + BF_CAP_HYST - 1);
  CHECK(p.packet_frames == 48, "persistent offset inside the dead band -> nominal");
  /* starved */
  p = plan_fresh(10);
  CHECK(p.packet_frames == 47 && p.take_frames == 10 && !p.resync, "starved: legal size, padded");
  p = plan_fresh(0);
  CHECK(p.packet_frames == 47 && p.take_frames == 0, "empty");
  /* far off */
  bf_capture_reset(&st);
  st.avg_q = 5;
  p = bf_capture_plan(&st, BF_CAP_TARGET + BF_CAP_RESYNC + 1);
  CHECK(p.resync && p.packet_frames == 48, "far off: resync");
  CHECK(st.avg_q == BF_CAP_TARGET << BF_CAP_AVG_Q, "resync resets the filter");
  /* legality for every possible reading and filter state */
  for (uint32_t a = 0; a < BF_RING_FRAMES; a++) {
    for (uint32_t avg = 0; avg < BF_RING_FRAMES; avg += 7) {
      st.avg_q = avg << BF_CAP_AVG_Q;
      p = bf_capture_plan(&st, a);
      CHECK(p.packet_frames >= 47 && p.packet_frames <= 49, "packet size within +/-1 frame at fill %u", a);
      CHECK(p.take_frames <= p.packet_frames, "take <= packet at fill %u", a);
    }
  }
}

/* Closed loop: the ADC writes fs_adc frames per second, the USB interrupt
 * asks for one packet per millisecond with some timing jitter. */
static void sim_capture(double ppm, double jitter_ms, unsigned seed) {
  srand(seed);
  const double fs = 48000.0 * (1.0 + ppm * 1e-6);
  const int frames_ms = 60000;                       /* 60 s */
  uint32_t rd = 0;
  uint64_t rd_total = 0;
  unsigned n47 = 0, n48 = 0, n49 = 0, resync = 0, shortp = 0;
  uint32_t min_fill = 1u << 30, max_fill = 0;
  bf_cap_state_t st;

  /* start exactly like capture_start(): reader BF_CAP_TARGET behind the writer */
  double t0 = 0.5;
  uint64_t wr_total0 = (uint64_t) (fs * t0);
  rd_total = wr_total0 - BF_CAP_TARGET;
  rd = (uint32_t) rd_total & BF_RING_FRAME_MASK;
  bf_capture_reset(&st);

  for (int k = 0; k < frames_ms; k++) {
    double t = t0 + k * 1e-3 + jitter_ms * 1e-3 * ((double) rand() / RAND_MAX);
    uint64_t wr_total = (uint64_t) (fs * t);
    uint32_t wr = (uint32_t) wr_total & BF_RING_FRAME_MASK;
    uint32_t fill = bf_ring_dist(rd, wr);
    CHECK((uint64_t) fill == wr_total - rd_total, "ring fill is unambiguous (ppm %.0f)", ppm);
    if (fill < min_fill) min_fill = fill;
    if (fill > max_fill) max_fill = fill;
    bf_cap_plan_t p = bf_capture_plan(&st, fill);
    if (p.resync) resync++;
    if (p.take_frames < p.packet_frames) shortp++;
    if (p.packet_frames == 47) n47++;
    if (p.packet_frames == 48) n48++;
    if (p.packet_frames == 49) n49++;
    rd = (rd + p.take_frames) & BF_RING_FRAME_MASK;
    rd_total += p.take_frames;
  }
  double sent = 47.0 * n47 + 48.0 * n48 + 49.0 * n49;
  double expect = fs * frames_ms * 1e-3;
  /* corrections needed for the drift alone */
  double need = (ppm < 0 ? -ppm : ppm) * 1e-6 * 48000.0 * frames_ms * 1e-3;
  printf("  capture %+6.0f ppm, latency jitter %.2f ms: 47:%-5u 48:%-5u 49:%-5u (drift alone needs %.0f)  fill %u..%u frames\n",
         ppm, jitter_ms, n47, n48, n49, need, min_fill, max_fill);
  CHECK(resync == 0, "no resync at %.0f ppm", ppm);
  CHECK(shortp == 0, "no padded packet at %.0f ppm", ppm);
  CHECK(n47 + n48 + n49 == (unsigned) frames_ms, "all packets 47..49");
  CHECK(min_fill >= 49, "always a full packet available (min fill %u) at %.0f ppm", min_fill, ppm);
  CHECK(max_fill <= BF_CAP_TARGET + 60, "fill bounded (max %u) at %.0f ppm", max_fill, ppm);
  CHECK(sent > expect - 60 && sent < expect + 60, "long-term rate follows the ADC at %.0f ppm", ppm);
  /* Not more than a small number of corrections beyond what the drift needs:
   * the filter keeps interrupt-latency jitter out of the packet sizes. */
  CHECK(n47 + n49 <= need + 0.02 * frames_ms, "few unnecessary corrections at %.0f ppm (%u)", ppm, n47 + n49);
}

static void test_playback_due(void) {
  bool restart;
  /* in step: write position exactly LEAD ahead */
  CHECK(bf_playback_frames_due(100, 100 + BF_PB_LEAD, &restart) == 0 && !restart, "nothing due");
  /* DAC advanced by 7 frames */
  CHECK(bf_playback_frames_due(107, 100 + BF_PB_LEAD, &restart) == 7 && !restart, "7 due");
  /* across the ring wrap */
  uint32_t dac = BF_RING_FRAMES - 3, wr = (dac + BF_PB_LEAD - 5) & BF_RING_FRAME_MASK;
  CHECK(bf_playback_frames_due(dac, wr, &restart) == 5 && !restart, "5 due across wrap");
  /* DAC has just reached the write position */
  CHECK(bf_playback_frames_due(200, 200, &restart) == BF_PB_LEAD && !restart, "caught up exactly");
  /* DAC has overtaken the write position: restart */
  CHECK(bf_playback_frames_due(201, 200, &restart) == BF_PB_LEAD && restart, "overtaken -> restart");
  CHECK(bf_playback_frames_due(300, 10, &restart) == BF_PB_LEAD && restart, "far off -> restart");

  /* A main loop that polls every 0.1 .. 2.5 ms never restarts and writes
   * exactly as many frames as the DAC consumes. */
  srand(7);
  uint32_t w = 0;
  uint64_t dac_total = 0, written = 0;
  double t = 0;
  unsigned restarts = 0;
  (void) bf_playback_frames_due(0, w, &restart);
  w = BF_PB_LEAD;                /* initial fill */
  written = BF_PB_LEAD;
  for (int i = 0; i < 20000; i++) {
    t += 0.0001 + 0.0024 * ((double) rand() / RAND_MAX);
    dac_total = (uint64_t) (48000.0 * t);
    uint32_t due = bf_playback_frames_due((uint32_t) dac_total & BF_RING_FRAME_MASK, w, &restart);
    if (restart) restarts++;
    w = (w + due) & BF_RING_FRAME_MASK;
    written += due;
    CHECK(written == dac_total + BF_PB_LEAD, "write position tracks the DAC");
  }
  CHECK(restarts == 0, "no restart with a 2.5 ms worst-case main loop (lead %u frames)", BF_PB_LEAD);
  CHECK(BF_PB_FIFO_TARGET_BYTES % BF_PB_FRAME_BYTES == 0, "FIFO target is whole frames");
  CHECK(BF_PB_FIFO_BYTES >= 4 * BF_PB_FIFO_TARGET_BYTES, "FIFO has 4x the regulated level");
}

int main(void) {
  test_formats();
  test_feedback_formats();
  test_rx_alignment();
  test_ring();
  test_capture_plan_static();
  printf("capture packet sizing, 60 s each:\n");
  const double ppms[] = {0, 1, -1, 50, -50, 200, -200, 1000, -1000};
  for (unsigned i = 0; i < sizeof(ppms) / sizeof(ppms[0]); i++) {
    sim_capture(ppms[i], 0.05, 1234 + i);   /* typical interrupt latency jitter */
    sim_capture(ppms[i], 0.25, 4321 + i);   /* pessimistic                       */
  }
  test_playback_due();

  if (failures) {
    printf("test_audio_core: %d FAILED\n", failures);
    return 1;
  }
  printf("test_audio_core: all checks passed\n");
  return 0;
}
