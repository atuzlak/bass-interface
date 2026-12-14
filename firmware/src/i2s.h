/*
 * bass-(inter)face · prototype v1 — I2S clock master and data interface (clock output + PIO + DMA)
 *
 * SPDX-License-Identifier: MIT
 */
#ifndef BF_I2S_H
#define BF_I2S_H

#include <stdbool.h>
#include <stdint.h>

#include "audio_core.h"

/* Ring buffers, written/read by DMA without any interrupt.
 * Even word index = left slot, odd = right slot.
 *   bf_i2s_rx_ring[0] : U601 PCM1808 DOUT  (capture channels 1/2: bass, bass pre-gain)
 *   bf_i2s_rx_ring[1] : U602 PCM1808 DOUT  (capture channels 3/4: loopback L/R)
 *   bf_i2s_tx_ring    : U603 PCM5102A DIN  (playback L/R)                       */
extern uint32_t bf_i2s_rx_ring[2][BF_RING_WORDS];
extern uint32_t bf_i2s_tx_ring[BF_RING_WORDS];

/* Claim PIO0 and six DMA channels, load the programs and drive MCLK, BCK,
 * LRCK and the DAC data line low. Starts nothing: bf_i2s_task() starts the
 * clocks BF_I2S_START_DELAY_MS later, when the analog supply of the ADCs is up. */
void bf_i2s_init(void);

/* Call from the main loop: delayed start, then supervision of the running
 * interface (receiver bit alignment, transmit DMA alive). Never blocks. */
void bf_i2s_task(void);

/* Stop all clocks and DMA; MCLK, BCK, LRCK and the DAC data line low.
 * Used before the reboot into the boot loader. */
void bf_i2s_stop(void);

/* True while MCLK, BCK and LRCK are running and the DAC is being fed from
 * bf_i2s_tx_ring. */
bool bf_i2s_running(void);

/* True while, in addition, both receivers are locked to the word clock, i.e.
 * the receive rings are being filled with aligned samples. */
bool bf_i2s_rx_valid(void);

/* Counts every (re)start of the receivers; a reader of the rings re-centres
 * itself when the value has changed. */
uint32_t bf_i2s_rx_generation(void);

/* Number of complete frames received so far, modulo BF_RING_FRAMES
 * (the smaller of the two receive rings). */
uint32_t bf_i2s_rx_pos(void);

/* Frame the DAC state machine is currently fetching, modulo BF_RING_FRAMES. */
uint32_t bf_i2s_tx_pos(void);

/* Counters for the bring-up log. */
typedef struct {
  uint32_t rx_relocks;        /* receivers restarted because the bit alignment was lost */
  uint32_t full_restarts;     /* clocks restarted because the transmit DMA had stopped  */
  bool     align_check_off;   /* the alignment check has switched itself off            */
} bf_i2s_stats_t;
extern bf_i2s_stats_t bf_i2s_stats;

#define BF_I2S_START_DELAY_MS  500u

#endif
