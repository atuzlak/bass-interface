/*
 * bass-(inter)face · prototype v1 — I2S slave interface (PIO + DMA)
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
 *   bf_i2s_rx_ring[0] : PCM1865 DOUT   (capture channels 1/2)
 *   bf_i2s_rx_ring[1] : PCM1865 DOUT2  (capture channels 3/4)
 *   bf_i2s_tx_ring    : PCM5102A DIN   (playback L/R)                       */
extern uint32_t bf_i2s_rx_ring[2][BF_RING_WORDS];
extern uint32_t bf_i2s_tx_ring[BF_RING_WORDS];

/* Claim PIO0 and six DMA channels, load the programs, configure the pins.
 * Does not start anything. */
void bf_i2s_init(void);

/* (Re)start all three state machines: they block until the next falling
 * LRCK edge and then run in lock. Safe to call at any time, also while the
 * clocks are absent. Clears the rings. */
void bf_i2s_start(void);

/* Stop the state machines and DMA; DAC data line low. */
void bf_i2s_stop(void);

/* Number of complete frames received so far, modulo BF_RING_FRAMES
 * (the smaller of the two receive rings). */
uint32_t bf_i2s_rx_pos(void);

/* Frame the DAC state machine is currently fetching, modulo BF_RING_FRAMES. */
uint32_t bf_i2s_tx_pos(void);

/* Free-running counter of received words (not wrapped to the ring), used by
 * the clock supervisor to see whether BCK/LRCK are alive. */
uint32_t bf_i2s_rx_activity(void);

/* True if the most recent words of both receive rings have zero delay and
 * padding bits, i.e. the receivers are bit-aligned to the I2S frame. */
bool bf_i2s_rx_aligned(void);

#endif
