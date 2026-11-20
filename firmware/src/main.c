/*
 * bass-(inter)face · prototype v1 — firmware for the RP2040 USB audio bridge
 *
 * What this firmware does:
 *   - configures the PCM1865 ADC over I2C as I2S clock master (48 kHz, from
 *     its own crystal), as soon as it answers, with or without a USB host
 *   - moves samples between the converters and USB (UAC2, 2 out / 4 in)
 *   - releases the DAC mute (XSMT) only while a playback stream is running
 *   - reboots into the RP2040 ROM USB boot loader on DFU_DETACH
 *
 * What it deliberately does not do: anything in the analog path. Monitoring,
 * metering, muting and power sequencing are analog circuits and work with a
 * blank flash, with a crashed firmware and without a computer (SPEC 6, 7).
 *
 * SPDX-License-Identifier: MIT
 */
#include <stdio.h>

#include "hardware/clocks.h"
#include "hardware/gpio.h"
#include "hardware/watchdog.h"
#include "pico/bootrom.h"
#include "pico/stdlib.h"
#include "pico/unique_id.h"
#include "tusb.h"

#include "audio.h"
#include "board.h"
#include "i2s.h"
#include "pcm1865.h"
#include "usb_descriptors.h"

#ifndef BF_SYS_CLOCK_KHZ
#define BF_SYS_CLOCK_KHZ 48000
#endif

#define WATCHDOG_MS        2000u
#define DFU_DETACH_DELAY_MS  50u   /* status stage of DFU_DETACH reaches the host; DAC mutes on silence */
#define STATS_INTERVAL_MS  10000u

static char usb_serial[2 * PICO_UNIQUE_BOARD_ID_SIZE_BYTES + 1];
static bool detach_requested;
static absolute_time_t detach_at;

const char *bf_usb_serial(void) {
  return usb_serial;
}

/* ---- TinyUSB device callbacks --------------------------------------------- */

void tud_mount_cb(void) {
  printf("usb: configured\n");
}

void tud_umount_cb(void) {
  bf_audio_stop_all();
  printf("usb: unconfigured\n");
}

/* Bus suspend: stop streaming and mute the DAC. Nothing else is switched
 * off; the analog path stays on by design (assumption A33). */
void tud_suspend_cb(bool remote_wakeup_en) {
  (void) remote_wakeup_en;
  bf_audio_stop_all();
}

void tud_resume_cb(void) {
}

/* DFU runtime: the host sent DFU_DETACH (e.g. "dfu-util -e"). */
void tud_dfu_runtime_reboot_to_dfu_cb(void) {
  bf_audio_stop_all();            /* silence now; XSMT drops 20 ms later, before the reboot */
  detach_requested = true;
  detach_at = make_timeout_time_ms(DFU_DETACH_DELAY_MS);
}

static void enter_bootloader(void) {
  printf("dfu: detach, entering the ROM USB boot loader\n");
  bf_audio_stop_all();
  gpio_put(BF_PIN_DAC_XSMT, 0);   /* DAC muted (the pin also falls back to its pull-down on reset) */
  bf_i2s_stop();
  tud_disconnect();
  sleep_ms(20);
  /* Mass-storage drive "RPI-RP2" and PICOBOOT both enabled, no activity LED. */
  reset_usb_boot(0, 0);
  for (;;) {
  }
}

/* ---- main ----------------------------------------------------------------- */

static void print_stats(void) {
  static bf_audio_stats_t last;
  bf_audio_stats_t s = bf_audio_stats;
  /* Only when something happened: UART output blocks the main loop for a few
   * milliseconds, which is itself audible on a running playback stream. */
  if (s.playback_underruns != last.playback_underruns || s.playback_restarts != last.playback_restarts
      || s.capture_resyncs != last.capture_resyncs || s.capture_short_packets != last.capture_short_packets) {
    printf("audio: pb underruns=%lu restarts=%lu, cap resyncs=%lu short=%lu\n", (unsigned long) s.playback_underruns,
           (unsigned long) s.playback_restarts, (unsigned long) s.capture_resyncs,
           (unsigned long) s.capture_short_packets);
    last = s;
  }
}

int main(void) {
  /* First of all: DAC muted. (The pin is an input with pull-down after
   * reset and the board has its own 100 kOhm pull-down, so it already is.) */
  bf_audio_init();

  /* 48 MHz from the USB PLL; the system PLL is switched off. This is the
   * lowest-power clock setup that still runs USB, and the audio clock does
   * not come from the RP2040 at all. */
#if BF_SYS_CLOCK_KHZ == 48000
  set_sys_clock_48mhz();
#else
  set_sys_clock_khz(BF_SYS_CLOCK_KHZ, true);
#endif

  stdio_init_all();               /* UART0 on the TX/RX test pads, 115200 baud */
  printf("\n" BF_PRODUCT_NAME " " BF_HW_VERSION " - firmware " BF_FW_VERSION "%s, clk_sys %lu kHz\n",
         BF_CAPTURE_2CH_ONLY ? " (2-in/2-out variant)" : "", (unsigned long) (clock_get_hz(clk_sys) / 1000u));
  if (watchdog_caused_reboot()) {
    printf("note: restarted by the watchdog\n");
  }

  pico_get_unique_board_id_string(usb_serial, sizeof(usb_serial));

  bf_i2s_init();
  bf_adc_init();

  tusb_rhport_init_t dev_init = {.role = TUSB_ROLE_DEVICE, .speed = TUSB_SPEED_FULL};
  tusb_init(0, &dev_init);

  watchdog_enable(WATCHDOG_MS, true);

  absolute_time_t stats_at = make_timeout_time_ms(STATS_INTERVAL_MS);
  for (;;) {
    watchdog_update();
    tud_task();
    bf_adc_task();                /* independent of USB: also runs on a charger */
    bf_audio_task();

    if (detach_requested && time_reached(detach_at)) {
      enter_bootloader();
    }
    if (time_reached(stats_at)) {
      stats_at = make_timeout_time_ms(STATS_INTERVAL_MS);
      print_stats();
    }
  }
}
