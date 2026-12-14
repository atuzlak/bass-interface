/*
 * bass-(inter)face · prototype v1 — firmware for the RP2040 USB audio bridge
 *
 * What this firmware does:
 *   - generates the converter clocks (MCLK 12.288 MHz, BCK 3.072 MHz,
 *     LRCK 48 kHz) from the 12 MHz crystal, with or without a USB host
 *   - moves samples between the converters and USB (UAC2, 2 out / 4 in)
 *   - releases the DAC mute (XSMT) only while a playback stream is running
 *   - reboots into the RP2040 ROM USB boot loader on DFU_DETACH
 *
 * What it deliberately does not do: anything in the analog path. Monitoring,
 * metering, muting and power sequencing are analog circuits and work with a
 * blank flash, with a crashed firmware and without a computer (SPEC 6, 7).
 * The converters are strapped by pins: there is nothing to configure.
 *
 * SPDX-License-Identifier: MIT
 */
#include "hardware/clocks.h"
#include "hardware/gpio.h"
#include "hardware/irq.h"
#include "hardware/timer.h"
#include "hardware/watchdog.h"
#include "pico/bootrom.h"
#include "pico/stdlib.h"
#include "pico/unique_id.h"
#include "tusb.h"

#include "audio.h"
#include "board.h"
#include "clock_plan.h"
#include "i2s.h"
#include "log.h"
#include "log_core.h"
#include "usb_descriptors.h"

#define WATCHDOG_MS          500u
#define DFU_DETACH_DELAY_MS  50u    /* status stage of DFU_DETACH reaches the host; DAC mutes on silence */
#define STATS_INTERVAL_MS    10000u
#define LOOP_REPORT_US       1500u  /* a main-loop pass longer than half the playback lead is reported */

_Static_assert(4u * BF_LOG_PAUSE_BUDGET_US <= BF_PB_LEAD * 1000000u / BF_SAMPLE_RATE,
               "a log call must stay below a quarter of the playback lead");

static char usb_serial[2 * PICO_UNIQUE_BOARD_ID_SIZE_BYTES + 1];
static bool detach_requested;
static absolute_time_t detach_at;
static repeating_timer_t alive_timer;

const char *bf_usb_serial(void) {
  return usb_serial;
}

/* ---- faults ----------------------------------------------------------------- */

/* Hard fault (replaces the SDK's weak handler, which only stops at a
 * breakpoint): mute the DAC, then wait for the watchdog to reset the chip.
 * After the reset GPIO15 is an input and R617 keeps XSMT low. */
void isr_hardfault(void) {
  bf_audio_panic_mute();
  for (;;) {
  }
}

static bool alive_timer_cb(repeating_timer_t *t) {
  (void) t;
  return bf_audio_alive_check();
}

/* ---- TinyUSB device callbacks --------------------------------------------- */

void tud_mount_cb(void) {
  /* Value of the first feedback packet of the first stream after a reset
   * (TinyUSB sends it before the stream callback has run): nominal, 48.0. */
  tud_audio_fb_set(BF_FRAMES_PER_MS << 16);
  bf_log("usb: configured\n");
}

void tud_umount_cb(void) {
  bf_log("usb: unconfigured\n");
}

/* Bus reset, unconfiguration, suspend and resume need no code here:
 * bf_audio_task() looks at tud_mounted() / tud_ready() on every pass, stops
 * the streams and mutes the DAC when the bus is not ready, and restarts the
 * streams the host had selected when it resumes (audio.c,
 * streams_follow_usb). Nothing else is switched off in suspend: the
 * converter clocks keep running and the analog path stays on by design (the
 * device has no standby, SPEC 18). */
void tud_suspend_cb(bool remote_wakeup_en) {
  (void) remote_wakeup_en;
  bf_log("usb: suspended\n");
}

void tud_resume_cb(void) {
  bf_log("usb: resumed\n");
}

/* DFU runtime: the host sent DFU_DETACH (e.g. "dfu-util -e"). */
void tud_dfu_runtime_reboot_to_dfu_cb(void) {
  bf_audio_stop_all();            /* silence now; XSMT drops 20 ms later, before the reboot */
  detach_requested = true;
  detach_at = make_timeout_time_ms(DFU_DETACH_DELAY_MS);
}

/* Wait while sending what is left in the log ring. Only used on the way
 * into the boot loader, when no stream runs any more. */
static void wait_ms_draining_log(uint32_t ms) {
  const absolute_time_t until = make_timeout_time_ms(ms);
  while (!time_reached(until)) {
    bf_log_task();
  }
}

static void enter_bootloader(void) {
  bf_log("dfu: detach, entering the ROM USB boot loader\n");
  bf_audio_stop_all();
  gpio_put(BF_PIN_DAC_XSMT, 0);   /* DAC muted (the pin also falls back to its pull-down on reset) */
  wait_ms_draining_log(5);        /* soft mute of the PCM5102A completes while its clocks still run */
  bf_i2s_stop();                  /* clocks low */
  tud_disconnect();
  wait_ms_draining_log(20);
  cancel_repeating_timer(&alive_timer);
  watchdog_disable();             /* the boot ROM sets up its own reboot; ours must not fire inside it */
  /* Mass-storage drive "RPI-RP2" and PICOBOOT both enabled, no activity LED. */
  reset_usb_boot(0, 0);
  for (;;) {
  }
}

/* ---- main ----------------------------------------------------------------- */

static uint32_t loop_max_us;          /* longest main-loop pass since the last statistics line */

/* Every STATS_INTERVAL_MS, and only if something happened. The line goes
 * into the RAM log ring (log.c): formatting it takes a fraction of a
 * millisecond and never waits for the UART, so reporting a playback restart
 * cannot cause the next one. */
static void print_stats(void) {
  static bf_audio_stats_t last;
  static bf_i2s_stats_t last_i2s;
  static uint32_t last_dropped;
  bf_audio_stats_t s = bf_audio_stats;
  bf_i2s_stats_t i = bf_i2s_stats;
  const uint32_t dropped = bf_log_dropped();
  if (s.playback_underruns != last.playback_underruns || s.playback_restarts != last.playback_restarts
      || s.capture_resyncs != last.capture_resyncs || s.capture_short_packets != last.capture_short_packets
      || s.main_loop_stalls != last.main_loop_stalls || i.rx_relocks != last_i2s.rx_relocks
      || i.full_restarts != last_i2s.full_restarts || dropped != last_dropped || loop_max_us > LOOP_REPORT_US) {
    bf_log("audio: pb under=%lu restart=%lu cap resync=%lu short=%lu stall=%lu i2s relock=%lu restart=%lu loop max=%lu us log drop=%lu\n",
           (unsigned long) s.playback_underruns, (unsigned long) s.playback_restarts, (unsigned long) s.capture_resyncs,
           (unsigned long) s.capture_short_packets, (unsigned long) s.main_loop_stalls, (unsigned long) i.rx_relocks,
           (unsigned long) i.full_restarts, (unsigned long) loop_max_us, (unsigned long) dropped);
    last = s;
    last_i2s = i;
    last_dropped = dropped;
  }
  loop_max_us = 0;
}

int main(void) {
  /* First of all: DAC muted, actively (push-pull low on GPIO15). Until here
   * the pin was an input and the 22 kOhm pull-down R617 held XSMT low. */
  bf_audio_init();

  /* The clocks are already final: the SDK's runtime initialisation has set
   * the system PLL to 12 MHz x 128 / 5 / 5 = 61.44 MHz (boards/bass_interface.h,
   * clock_plan.h) and the USB PLL to 48 MHz. Nothing is switched here. */

  bf_log_init();                  /* UART0 on the TX/RX test pads, 115200 baud; all output is non-blocking */
  bf_log("\n" BF_PRODUCT_NAME " " BF_HW_VERSION " - firmware " BF_FW_VERSION "%s, clk_sys %lu Hz\n",
         BF_CAPTURE_2CH_ONLY ? " (2-in/2-out variant)" : "", (unsigned long) clock_get_hz(clk_sys));
  if (clock_get_hz(clk_sys) != BF_SYS_CLK_HZ) {
    bf_log("ERROR: clk_sys is not %lu Hz, the sample rate will be wrong\n", (unsigned long) BF_SYS_CLK_HZ);
  }
  if (watchdog_caused_reboot()) {
    bf_log("note: restarted by the watchdog\n");
  }

  pico_get_unique_board_id_string(usb_serial, sizeof(usb_serial));

  bf_i2s_init();                  /* clock pins low; the clocks start 0.5 s later from bf_i2s_task() */

  tusb_rhport_init_t dev_init = {.role = TUSB_ROLE_DEVICE, .speed = TUSB_SPEED_FULL};
  tusb_init(0, &dev_init);

  bf_audio_alive();
  add_repeating_timer_ms(-(int32_t) BF_ALIVE_CHECK_MS, alive_timer_cb, NULL, &alive_timer);
  /* The alive check must be able to interrupt every other handler (USB), so
   * that a hang inside one of them is muted as well. Only a hang with
   * interrupts disabled is left to the hardware watchdog. */
  irq_set_priority(TIMER_ALARM_IRQ_NUM(timer_hw, PICO_TIME_DEFAULT_ALARM_POOL_HARDWARE_ALARM_NUM), PICO_HIGHEST_IRQ_PRIORITY);
  watchdog_enable(WATCHDOG_MS, true);

  absolute_time_t stats_at = make_timeout_time_ms(STATS_INTERVAL_MS);
  uint32_t pass_at_us = time_us_32();
  for (;;) {
    /* Longest time between two passes: the figure that must stay below the
     * playback lead of 3 ms (docs/06_firmware_notes.md section 7). */
    const uint32_t now_us = time_us_32();
    if (now_us - pass_at_us > loop_max_us) {
      loop_max_us = now_us - pass_at_us;
    }
    pass_at_us = now_us;

    watchdog_update();
    bf_audio_alive();
    tud_task();
    bf_i2s_task();                /* independent of USB: also runs on a charger */
    bf_audio_task();
    bf_log_task();                /* at most 32 characters into the UART FIFO, never waits */

    if (detach_requested && time_reached(detach_at)) {
      enter_bootloader();
    }
    if (time_reached(stats_at)) {
      stats_at = make_timeout_time_ms(STATS_INTERVAL_MS);
      print_stats();
    }
  }
}
