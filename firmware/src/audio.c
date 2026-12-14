/*
 * bass-(inter)face · prototype v1 — USB audio <-> I2S glue
 *
 * Capture (2 x PCM1808 -> computer)
 *   The two receive rings are filled by DMA at the converter rate. Each time
 *   a capture packet has gone out (TinyUSB calls tud_audio_tx_done_isr from
 *   the USB interrupt), the next packet is assembled: 47, 48 or 49 frames,
 *   chosen from the ring fill level (audio_core.h, bf_capture_plan). This is
 *   what makes the IN endpoint "asynchronous": the packet rate follows the
 *   device's own sample clock, not the USB frame clock of the host.
 *
 * Playback (computer -> PCM5102A)
 *   Packets from the host land in TinyUSB's EP OUT FIFO; the main loop moves
 *   exactly as many frames into the DAC ring as the DAC has consumed. The
 *   FIFO level therefore shows whether the host sends too fast or too slow,
 *   and TinyUSB turns it into the value of the explicit feedback endpoint
 *   (FIFO-count method). No sample is ever dropped or repeated to match the
 *   rates: the host is steered instead.
 *
 * Samples are copied bit-exactly. No volume, no mixing, no filtering.
 *
 * DAC un-mute (XSMT, GPIO15) is driven by a push-pull output at all times:
 * low from the first instruction of main(), high only while the host has a
 * playback stream open, the bus is configured and not suspended, and the
 * converter clocks run. It is raised while the
 * DAC still receives digital silence and dropped BF_XSMT_HOLD_MS after the
 * stream has ended, when the DAC has been playing silence for a while, so
 * both edges happen at zero signal. A timer interrupt drops it at once if the
 * main loop stops (bf_audio_alive_check), the hard-fault handler does the
 * same (main.c). The analog
 * supervisor (MUTE_N) pulls the same DAC pin low in hardware during power-up
 * and power faults regardless of this output.
 *
 * SPDX-License-Identifier: MIT
 */
#include "audio.h"

#include <string.h>

#include "hardware/gpio.h"
#include "hardware/sync.h"
#include "pico/stdlib.h"
#include "tusb.h"

#include "audio_core.h"
#include "board.h"
#include "i2s.h"
#include "usb_descriptors.h"

_Static_assert(CFG_TUD_AUDIO_FUNC_1_EP_OUT_SW_BUF_SZ == BF_PB_FIFO_BYTES, "playback FIFO size: tusb_config.h vs audio_core.h");
_Static_assert(BF_PB_FRAME_BYTES == BF_CH_PLAYBACK * BF_BYTES_PER_SAMPLE, "playback frame size");
_Static_assert(BF_CAP_NOMINAL == BF_FRAMES_PER_MS, "capture nominal packet");
_Static_assert(BF_ALT2_FIRST_CHANNEL == 0 || BF_ALT2_FIRST_CHANNEL == 2, "BF_ALT2_FIRST_CHANNEL must be 0 or 2");

volatile bf_audio_stats_t bf_audio_stats;

/* ---- capture state (owned by the USB interrupt while a stream is open) ---- */
static volatile uint8_t cap_channels;        /* 0 = no capture stream             */
static uint8_t cap_first_channel;            /* first ADC channel of the format   */
static uint32_t cap_rd;                      /* read position on the rx rings     */
static uint32_t cap_generation;              /* bf_i2s_rx_generation() cap_rd belongs to */
static bf_cap_state_t cap_state;
static uint8_t cap_buf[BF_EP_IN_SIZE];

/* ---- playback state (owned by the main loop) ------------------------------ */
#define BF_XSMT_HOLD_MS  20u                  /* > playback lead (3 ms) + DAC group delay */

static volatile bool stall_muted;            /* set by the timer interrupt, cleared by the main loop */
static volatile uint32_t alive_at_us;        /* last pass of the main loop */

static bf_pb_state_t pb_state = BF_PB_IDLE;

/* What the host has selected with SET_INTERFACE (main-loop context). The
 * selection survives a bus suspend; the streams themselves run only while
 * the device is configured and not suspended (streams_follow_usb). */
static bool pb_alt_open;                     /* playback interface is in alternate setting 1 */
static uint8_t cap_alt_channels;             /* capture: channels of the selected format, 0 = alternate 0 */
static uint8_t cap_alt_first;                /* capture: first ADC channel of that format */
static absolute_time_t xsmt_release_at;      /* XSMT goes low when this time is reached */
static uint32_t pb_wr;                       /* write position on the tx ring        */
static volatile bool pb_fifo_flushed;        /* set by the USB interrupt             */

/* =========================================================================== */
/* Capture                                                                     */
/* =========================================================================== */

/* Assemble the next capture packet and hand it to TinyUSB.
 * Context: USB interrupt (or interrupts disabled). */
static void capture_load_packet(void) {
  const uint32_t ch = cap_channels;
  if (ch == 0) {
    return;
  }

  uint32_t frames = BF_CAP_NOMINAL;
  uint32_t take = 0;

  if (bf_i2s_rx_valid()) {
    uint32_t wr = bf_i2s_rx_pos();
    if (cap_generation != bf_i2s_rx_generation()) {
      /* The receivers were (re)started since the last packet: the rings
       * started again from zero. Place the reader behind the writer. */
      cap_generation = bf_i2s_rx_generation();
      cap_rd = (wr - BF_CAP_TARGET) & BF_RING_FRAME_MASK;
      bf_capture_reset(&cap_state);
    }
    bf_cap_plan_t plan = bf_capture_plan(&cap_state, bf_ring_dist(cap_rd, wr));
    if (plan.resync) {
      cap_rd = (wr - BF_CAP_TARGET) & BF_RING_FRAME_MASK;
      bf_audio_stats.capture_resyncs++;
    }
    frames = plan.packet_frames;
    take = plan.take_frames;
    if (take < frames) {
      bf_audio_stats.capture_short_packets++;
    }
  }
  /* else: the converter clocks have not started yet (first 0.55 s after
   * reset) or the receivers are re-locking: digital silence at the nominal rate. */

  uint8_t *p = cap_buf;
  for (uint32_t i = 0; i < take; i++) {
    const uint32_t idx = ((cap_rd + i) & BF_RING_FRAME_MASK) * 2u;
    for (uint32_t c = 0; c < ch; c++) {
      const uint32_t adc_ch = cap_first_channel + c;          /* 0..3 */
      const uint32_t word = bf_i2s_rx_ring[adc_ch >> 1][idx + (adc_ch & 1u)];
      bf_put_s24le(p, bf_s24_from_i2s_rx(word));
      p += BF_BYTES_PER_SAMPLE;
    }
  }
  cap_rd = (cap_rd + take) & BF_RING_FRAME_MASK;

  const uint32_t bytes = frames * ch * BF_BYTES_PER_SAMPLE;
  const uint32_t filled = (uint32_t) (p - cap_buf);
  if (filled < bytes) {
    memset(p, 0, bytes - filled);
  }
  tud_audio_write(cap_buf, (uint16_t) bytes);
}

static void capture_start(uint8_t channels, uint8_t first_channel) {
  uint32_t irq = save_and_disable_interrupts();
  cap_first_channel = first_channel;
  cap_generation = bf_i2s_rx_generation();
  cap_rd = (bf_i2s_rx_pos() - BF_CAP_TARGET) & BF_RING_FRAME_MASK;
  bf_capture_reset(&cap_state);
  cap_channels = channels;
  tud_audio_clear_ep_in_ff();
  capture_load_packet();          /* first packet; the following ones are loaded from the ISR */
  restore_interrupts(irq);
}

static void capture_stop(void) {
  uint32_t irq = save_and_disable_interrupts();
  cap_channels = 0;
  restore_interrupts(irq);
}

/* TinyUSB: the previous capture packet is on its way and the FIFO content has
 * been taken as the packet after it. Refill the (now empty) FIFO. */
bool tud_audio_tx_done_isr(uint8_t rhport, uint16_t n_bytes_sent, uint8_t func_id, uint8_t ep_in,
                           uint8_t cur_alt_setting) {
  (void) rhport;
  (void) n_bytes_sent;
  (void) func_id;
  (void) ep_in;
  (void) cur_alt_setting;
  capture_load_packet();
  return true;
}

/* =========================================================================== */
/* Playback                                                                    */
/* =========================================================================== */

static void playback_set_state(bf_pb_state_t s) {
  pb_state = s;
}

/* TinyUSB: a playback packet has been copied into the EP OUT FIFO.
 * If the main loop did not drain the FIFO in time, empty it here, before a
 * later packet could be stored only in part (which would shift the byte
 * alignment of the sample frames). The reader side takes the same lock. */
bool tud_audio_rx_done_isr(uint8_t rhport, uint16_t n_bytes_received, uint8_t func_id, uint8_t ep_out,
                           uint8_t cur_alt_setting) {
  (void) rhport;
  (void) n_bytes_received;
  (void) func_id;
  (void) ep_out;
  (void) cur_alt_setting;
  tu_fifo_t *ff = tud_audio_get_ep_out_ff();
  if (ff != NULL && tu_fifo_remaining(ff) < BF_EP_OUT_SIZE) {
    tu_fifo_clear(ff);
    pb_fifo_flushed = true;
  }
  return true;
}

/* Read whole frames from the playback FIFO; returns the number of frames. */
static uint32_t playback_fifo_read(uint8_t *buf, uint32_t frames) {
  uint32_t irq = save_and_disable_interrupts();
  uint32_t avail = tud_audio_available() / BF_PB_FRAME_BYTES;
  if (frames > avail) {
    frames = avail;
  }
  if (frames) {
    tud_audio_read(buf, (uint16_t) (frames * BF_PB_FRAME_BYTES));
  }
  restore_interrupts(irq);
  return frames;
}

/* Make the stream state follow the state of the bus, every main-loop pass:
 *   - bus reset or SET_CONFIGURATION 0 (not mounted): the host's selection is
 *     gone; TinyUSB calls no callback for a bus reset, so it is detected here
 *   - suspend: streams stop, DAC muted; the selection is kept
 *   - resume: a host may continue without sending SET_INTERFACE again (the
 *     alternate setting legally survives suspend): streams start again,
 *     playback through PREFILL, so XSMT rises on silence */
static void streams_follow_usb(void) {
  if (!tud_mounted()) {
    pb_alt_open = false;
    cap_alt_channels = 0;
  }
  const bool ready = tud_ready();

  if (pb_alt_open && ready) {
    if (pb_state == BF_PB_IDLE) {
      playback_set_state(BF_PB_PREFILL);
    }
  } else if (pb_state != BF_PB_IDLE) {
    playback_set_state(BF_PB_IDLE);
  }

  if (cap_alt_channels != 0 && ready) {
    if (cap_channels == 0) {
      capture_start(cap_alt_channels, cap_alt_first);
    }
  } else if (cap_channels != 0) {
    capture_stop();
  }
}

void bf_audio_task(void) {
  streams_follow_usb();

  /* ---- housekeeping ---- */
  if (pb_fifo_flushed) {
    pb_fifo_flushed = false;
    if (pb_state == BF_PB_RUN) {
      bf_audio_stats.playback_underruns++;
      playback_set_state(BF_PB_PREFILL);
    }
  }
  if (pb_state != BF_PB_IDLE && !bf_i2s_running()) {
    /* No converter clock (first 0.5 s after reset): the DAC ring does not
     * move. Keep the FIFO from filling up by discarding what arrives; start
     * again when the clocks run. */
    uint8_t drop[32 * BF_PB_FRAME_BYTES];
    while (playback_fifo_read(drop, 32) == 32) {
    }
    pb_state = BF_PB_PREFILL;
  }

  /* DAC un-mute: only while a playback stream is open and the clock runs;
   * released BF_XSMT_HOLD_MS after that is no longer the case. */
  if (pb_state != BF_PB_IDLE && bf_i2s_running() && !stall_muted) {
    xsmt_release_at = make_timeout_time_ms(BF_XSMT_HOLD_MS);
    gpio_put(BF_PIN_DAC_XSMT, 1);
  } else if (time_reached(xsmt_release_at)) {
    gpio_put(BF_PIN_DAC_XSMT, 0);
  }

  /* ---- keep the DAC ring BF_PB_LEAD frames ahead of the DAC ---- */
  bool restart;
  uint32_t due = bf_playback_frames_due(bf_i2s_tx_pos(), pb_wr, &restart);
  if (restart) {
    pb_wr = bf_i2s_tx_pos();
    if (pb_state == BF_PB_RUN) {
      bf_audio_stats.playback_restarts++;
    }
  }

  while (due) {
    uint8_t buf[32 * BF_PB_FRAME_BYTES];
    const uint32_t chunk = due < 32u ? due : 32u;
    uint32_t got = 0;

    if (pb_state == BF_PB_PREFILL && tud_audio_available() >= BF_PB_FIFO_TARGET_BYTES && bf_i2s_running()) {
      playback_set_state(BF_PB_RUN);
    }
    if (pb_state == BF_PB_RUN) {
      got = playback_fifo_read(buf, chunk);
      if (got < chunk) {
        bf_audio_stats.playback_underruns++;
        playback_set_state(BF_PB_PREFILL);
      }
    }

    const uint8_t *p = buf;
    for (uint32_t i = 0; i < chunk; i++) {
      const uint32_t idx = ((pb_wr + i) & BF_RING_FRAME_MASK) * 2u;
      if (i < got) {
        bf_i2s_tx_ring[idx] = bf_i2s_tx_from_s24(bf_get_s24le(p));
        bf_i2s_tx_ring[idx + 1u] = bf_i2s_tx_from_s24(bf_get_s24le(p + BF_BYTES_PER_SAMPLE));
        p += BF_PB_FRAME_BYTES;
      } else {
        bf_i2s_tx_ring[idx] = 0;
        bf_i2s_tx_ring[idx + 1u] = 0;
      }
    }
    pb_wr = (pb_wr + chunk) & BF_RING_FRAME_MASK;
    due -= chunk;
  }
}

void bf_audio_stop_all(void) {
  pb_alt_open = false;              /* forget the host's selection: nothing restarts by itself */
  cap_alt_channels = 0;
  capture_stop();
  playback_set_state(BF_PB_IDLE);   /* bf_audio_task() feeds silence, then drops XSMT */
}

void bf_audio_init(void) {
  /* Push-pull output, low: the DAC is muted actively, not only by the 22 kOhm
   * pull-down (R617) that holds the pin while the RP2040 is in reset. */
  gpio_init(BF_PIN_DAC_XSMT);
  gpio_put(BF_PIN_DAC_XSMT, 0);
  gpio_set_dir(BF_PIN_DAC_XSMT, GPIO_OUT);
  gpio_disable_pulls(BF_PIN_DAC_XSMT);
  xsmt_release_at = get_absolute_time();
}

/* ---- main-loop watchdog for the DAC mute ---------------------------------- */

/* Main loop, once per pass. */
void bf_audio_alive(void) {
  alive_at_us = time_us_32();
  if (stall_muted) {
    /* The main loop is back after a stall: un-mute through the normal path
     * (prefill, XSMT up on silence), not in the middle of a signal. */
    stall_muted = false;
    bf_audio_stats.main_loop_stalls++;
    if (pb_state == BF_PB_RUN) {
      playback_set_state(BF_PB_PREFILL);
    }
  }
}

/* Timer interrupt, every BF_ALIVE_CHECK_MS: if the main loop has not come
 * round for BF_ALIVE_LIMIT_MS, nobody refills the DAC ring and the DAC would
 * repeat the last 10.7 ms of audio until the hardware watchdog resets the
 * chip. Mute at once. */
bool bf_audio_alive_check(void) {
  if (!stall_muted && (uint32_t) (time_us_32() - alive_at_us) > BF_ALIVE_LIMIT_MS * 1000u) {
    stall_muted = true;
    bf_audio_panic_mute();
  }
  return true;
}

/* XSMT low, now. Callable from any context, including the hard-fault handler. */
void bf_audio_panic_mute(void) {
  sio_hw->gpio_clr = 1u << BF_PIN_DAC_XSMT;
}

/* =========================================================================== */
/* TinyUSB audio class callbacks                                               */
/* =========================================================================== */

/* SET_INTERFACE on a streaming interface (also called for alternate 0). */
bool tud_audio_set_itf_cb(uint8_t rhport, tusb_control_request_t const *p_request) {
  (void) rhport;
  const uint8_t itf = tu_u16_low(tu_le16toh(p_request->wIndex));
  const uint8_t alt = tu_u16_low(tu_le16toh(p_request->wValue));

  if (itf == BF_ITF_AUDIO_PLAYBACK) {
    pb_alt_open = (alt != 0);
    playback_set_state(alt ? BF_PB_PREFILL : BF_PB_IDLE);
    if (alt) {
      /* Feedback value until the first packets have arrived: nominal, 48.0 in 16.16. */
      tud_audio_fb_set(BF_FRAMES_PER_MS << 16);
    }
  } else if (itf == BF_ITF_AUDIO_CAPTURE) {
    switch (alt) {
#if !BF_CAPTURE_2CH_ONLY
      case BF_CAPTURE_ALT_4CH:
        cap_alt_channels = BF_CH_CAPTURE;
        cap_alt_first = 0;
        capture_start(BF_CH_CAPTURE, 0);
        break;
#endif
      case BF_CAPTURE_ALT_2CH:
        cap_alt_channels = BF_CH_CAPTURE_ALT2;
        cap_alt_first = BF_ALT2_FIRST_CHANNEL;
        capture_start(BF_CH_CAPTURE_ALT2, BF_ALT2_FIRST_CHANNEL);
        break;
      default:
        cap_alt_channels = 0;
        capture_stop();
        break;
    }
  }
  return true;
}

/* The endpoints of a streaming interface are about to be closed. */
bool tud_audio_set_itf_close_ep_cb(uint8_t rhport, tusb_control_request_t const *p_request) {
  (void) rhport;
  const uint8_t itf = tu_u16_low(tu_le16toh(p_request->wIndex));
  if (itf == BF_ITF_AUDIO_PLAYBACK) {
    pb_alt_open = false;
    playback_set_state(BF_PB_IDLE);
  } else if (itf == BF_ITF_AUDIO_CAPTURE) {
    cap_alt_channels = 0;
    capture_stop();
  }
  return true;
}

/* Explicit feedback: let TinyUSB derive it from the playback FIFO level. */
void tud_audio_feedback_params_cb(uint8_t func_id, uint8_t alt_itf, audio_feedback_params_t *feedback_param) {
  (void) func_id;
  (void) alt_itf;
  feedback_param->method = AUDIO_FEEDBACK_METHOD_FIFO_COUNT;
  feedback_param->sample_freq = BF_SAMPLE_RATE;
  feedback_param->fifo_count.fifo_threshold = BF_PB_FIFO_TARGET_BYTES;
}

/* Format of each feedback packet (hook added to TinyUSB by
 * patches/tinyusb-0.21.0-bass-interface.patch): 10.14 in 3 bytes if the host
 * was given the 3-byte feedback endpoint (macOS), else 16.16 in 4 bytes. */
uint8_t tud_audio_feedback_format_cb(uint8_t func_id, uint32_t feedback_16_16, uint8_t buf[4]) {
  (void) func_id;
  return bf_usb_feedback_is_10_14() ? bf_feedback_10_14(feedback_16_16, buf) : bf_feedback_16_16(feedback_16_16, buf);
}

/* GET requests to an entity: only the clock source has controls. */
bool tud_audio_get_req_entity_cb(uint8_t rhport, tusb_control_request_t const *p_request) {
  const uint8_t entity = tu_u16_high(tu_le16toh(p_request->wIndex));
  const uint8_t ctrl_sel = tu_u16_high(tu_le16toh(p_request->wValue));

  if (entity != BF_ENT_CLOCK) {
    return false;
  }

  if (ctrl_sel == AUDIO20_CS_CTRL_SAM_FREQ) {
    if (p_request->bRequest == AUDIO20_CS_REQ_CUR) {
      audio20_control_cur_4_t cur = {.bCur = (int32_t) tu_htole32(BF_SAMPLE_RATE)};
      return tud_audio_buffer_and_schedule_control_xfer(rhport, p_request, &cur, sizeof(cur));
    }
    if (p_request->bRequest == AUDIO20_CS_REQ_RANGE) {
      /* one discrete frequency */
      audio20_control_range_4_n_t(1) range = {
          .wNumSubRanges = tu_htole16(1),
          .subrange[0] = {.bMin = (int32_t) tu_htole32(BF_SAMPLE_RATE),
                          .bMax = (int32_t) tu_htole32(BF_SAMPLE_RATE),
                          .bRes = 0},
      };
      return tud_audio_buffer_and_schedule_control_xfer(rhport, p_request, &range, sizeof(range));
    }
  } else if (ctrl_sel == AUDIO20_CS_CTRL_CLK_VALID && p_request->bRequest == AUDIO20_CS_REQ_CUR) {
    /* Always reported valid: the clock is the RP2040's own and runs from
     * 0.5 s after reset; hosts read this once during enumeration, which can
     * be earlier, and there is no interrupt endpoint to announce a change. */
    audio20_control_cur_1_t valid = {.bCur = 1};
    return tud_audio_buffer_and_schedule_control_xfer(rhport, p_request, &valid, sizeof(valid));
  }
  return false;
}

/* SET requests to an entity: the clock is fixed; accept a redundant
 * "set 48000 Hz" (some hosts send it), refuse everything else. */
bool tud_audio_set_req_entity_cb(uint8_t rhport, tusb_control_request_t const *p_request, uint8_t *buf) {
  (void) rhport;
  const uint8_t entity = tu_u16_high(tu_le16toh(p_request->wIndex));
  const uint8_t ctrl_sel = tu_u16_high(tu_le16toh(p_request->wValue));

  if (entity == BF_ENT_CLOCK && ctrl_sel == AUDIO20_CS_CTRL_SAM_FREQ && p_request->bRequest == AUDIO20_CS_REQ_CUR
      && tu_le16toh(p_request->wLength) == sizeof(audio20_control_cur_4_t)) {
    return tu_unaligned_read32(buf) == BF_SAMPLE_RATE;
  }
  return false;
}
