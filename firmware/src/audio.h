/*
 * bass-(inter)face · prototype v1 — USB audio <-> I2S glue
 *
 * SPDX-License-Identifier: MIT
 */
#ifndef BF_AUDIO_H
#define BF_AUDIO_H

#include <stdbool.h>
#include <stdint.h>

void bf_audio_init(void);

/* Main-loop work: feed the DAC ring from the USB playback FIFO, drive XSMT. */
void bf_audio_task(void);

/* Stop both streams and forget the host's stream selection (firmware
 * update). Bus reset, unconfiguration and suspend are followed by
 * bf_audio_task() itself. */
void bf_audio_stop_all(void);

/* Main loop, once per pass: "I am alive". */
void bf_audio_alive(void);

/* Periodic timer interrupt: mutes the DAC if the main loop has stopped. */
#define BF_ALIVE_CHECK_MS  5u
#define BF_ALIVE_LIMIT_MS  40u
bool bf_audio_alive_check(void);

/* Drive XSMT low now. Safe in any context (hard-fault handler). */
void bf_audio_panic_mute(void);

/* Counters for the bring-up log. */
typedef struct {
  uint32_t playback_underruns;
  uint32_t playback_restarts;
  uint32_t capture_resyncs;
  uint32_t capture_short_packets;
  uint32_t main_loop_stalls;
} bf_audio_stats_t;
extern volatile bf_audio_stats_t bf_audio_stats;

#endif
