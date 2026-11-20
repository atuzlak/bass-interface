/*
 * bass-(inter)face · prototype v1 — PCM1865 bring-up and clock supervision
 *
 * SPDX-License-Identifier: MIT
 */
#ifndef BF_PCM1865_H
#define BF_PCM1865_H

#include <stdbool.h>

/* Set up I2C0. Does not talk to the ADC yet. */
void bf_adc_init(void);

/* Non-blocking state machine, call from the main loop. It configures the
 * PCM1865 as soon as it answers on I2C (independently of USB: the ADC is
 * also configured when the unit is powered from a charger), starts the I2S
 * receivers, and reconfigures everything if the clocks ever stop. */
void bf_adc_task(void);

/* True while BCK/LRCK are running and the I2S state machines are in lock. */
bool bf_adc_running(void);

#endif
