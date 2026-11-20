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

/* Stop both streams (bus reset, suspend, unmount, firmware update). */
void bf_audio_stop_all(void);

/* Counters for the bring-up log. */
typedef struct {
  uint32_t playback_underruns;
  uint32_t playback_restarts;
  uint32_t capture_resyncs;
  uint32_t capture_short_packets;
} bf_audio_stats_t;
extern volatile bf_audio_stats_t bf_audio_stats;

#endif
