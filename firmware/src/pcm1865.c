/*
 * bass-(inter)face · prototype v1 — PCM1865 bring-up and clock supervision
 *
 * The PCM1865 powers up as an I2S slave without clocks. This module makes it
 * the clock master (crystal, 48 kHz) with the channel routing of the board.
 * It runs from the main loop, never blocks for more than one short I2C
 * transfer, never waits for USB, and retries for ever: the analog monitoring
 * path does not depend on any of this (SPEC 6/7), only USB audio does.
 *
 * SPDX-License-Identifier: MIT
 */
#include "pcm1865.h"

#include <stdio.h>

#include "hardware/gpio.h"
#include "hardware/i2c.h"
#include "pico/stdlib.h"

#include "board.h"
#include "i2s.h"
#include "pcm1865_regs.h"

#define BF_I2C               i2c0
#define I2C_TIMEOUT_US       3000u     /* one 2-byte write at 100 kHz takes 0.3 ms */

#define PROBE_INTERVAL_MS    100u
#define RESET_SETTLE_MS      10u
#define CLOCK_WAIT_MS        500u
#define SUPERVISE_MS         100u
#define STALL_LIMIT          2u        /* consecutive supervision periods without I2S activity */
#define RELOCK_MS            50u
#define MISALIGN_LIMIT       2u        /* consecutive periods with non-zero padding bits        */
#define RESYNC_LIMIT         3u        /* re-locks in a row before the alignment check gives up */
#define ALIGNED_OK_PERIODS   100u      /* 10 s of good alignment clears the re-lock count       */

typedef enum {
  ADC_PROBE,        /* wait for the PCM1865 to answer, then reset it      */
  ADC_SETTLE,       /* wait after the software reset                      */
  ADC_CONFIGURE,    /* write the register table, one register per call    */
  ADC_WAIT_CLOCK,   /* wait for BCK/LRCK to appear at the RP2040          */
  ADC_RELOCK,       /* receivers restarted on the running clock           */
  ADC_RUN           /* running; watch the clocks                          */
} adc_state_t;

static adc_state_t state = ADC_PROBE;
static absolute_time_t deadline;
static unsigned table_idx;
static unsigned attempt;            /* odd attempts use the automatic clock detector */
static uint32_t last_activity;
static unsigned stalled;
static unsigned misaligned, resyncs, aligned_ok;
static bool align_check = true;
static bool running;

/* --------------------------------------------------------------------------- */

static bool reg_write(uint8_t reg, uint8_t val) {
  uint8_t buf[2] = {reg, val};
  return i2c_write_timeout_us(BF_I2C, BF_PCM1865_ADDR, buf, 2, false, I2C_TIMEOUT_US) == 2;
}

static bool reg_read(uint8_t reg, uint8_t *val) {
  if (i2c_write_timeout_us(BF_I2C, BF_PCM1865_ADDR, &reg, 1, true, I2C_TIMEOUT_US) != 1) {
    return false;
  }
  return i2c_read_timeout_us(BF_I2C, BF_PCM1865_ADDR, val, 1, false, I2C_TIMEOUT_US) == 1;
}

static void go(adc_state_t s, uint32_t delay_ms) {
  state = s;
  deadline = make_timeout_time_ms(delay_ms);
}

static void restart(const char *why) {
  printf("adc: %s, restarting\n", why);
  running = false;
  attempt++;
  go(ADC_PROBE, PROBE_INTERVAL_MS);
}

static void log_status(void) {
  uint8_t st = 0xFF, fs = 0xFF, ratio = 0xFF, err = 0xFF, sup = 0xFF;
  reg_read(PCM1865_DEVICE_STATUS, &st);
  reg_read(PCM1865_FS_INFO, &fs);
  reg_read(PCM1865_CURR_TRIM_CTRL, &ratio);
  reg_read(PCM1865_CLK_ERR_STAT, &err);
  reg_read(PCM1865_SUPPLY_STATUS, &sup);
  printf("adc: state=0x%02x (0x0f=run) fs=0x%02x (3=48k) ratio=0x%02x (0x34=64/512) clkerr=0x%02x supply=0x%02x (7=good)\n",
         st, fs, ratio, err, sup);
}

/* --------------------------------------------------------------------------- */

void bf_adc_init(void) {
  i2c_init(BF_I2C, BF_I2C_BAUD);
  gpio_set_function(BF_PIN_I2C_SDA, GPIO_FUNC_I2C);
  gpio_set_function(BF_PIN_I2C_SCL, GPIO_FUNC_I2C);
  /* 2.2 kOhm pull-ups are on the board; the weak internal ones do not hurt. */
  gpio_pull_up(BF_PIN_I2C_SDA);
  gpio_pull_up(BF_PIN_I2C_SCL);

  gpio_init(BF_PIN_ADC_INT);
  gpio_set_dir(BF_PIN_ADC_INT, GPIO_IN);
  gpio_set_pulls(BF_PIN_ADC_INT, false, true);

  go(ADC_PROBE, 0);
}

bool bf_adc_running(void) {
  return running;
}

void bf_adc_task(void) {
  if (!time_reached(deadline)) {
    return;
  }

  switch (state) {
    case ADC_PROBE:
      /* The I2S pins stay inputs all the time; stop the receivers so that
       * they re-synchronise to the word clock once it restarts. */
      bf_i2s_stop();
      if (reg_write(PCM1865_PAGE, 0x00) && reg_write(PCM1865_PAGE, PCM1865_RESET_CMD)) {
        table_idx = 0;
        go(ADC_SETTLE, RESET_SETTLE_MS);
      } else {
        go(ADC_PROBE, PROBE_INTERVAL_MS);   /* not powered yet, or no ADC: keep trying */
      }
      break;

    case ADC_SETTLE:
      /* Arm the I2S state machines before the clocks start: they wait for
       * the first falling LRCK edge. */
      bf_i2s_start();
      last_activity = bf_i2s_rx_activity();
      go(ADC_CONFIGURE, 0);
      break;

    case ADC_CONFIGURE: {
      pcm1865_regval_t rv = pcm1865_init_table[table_idx];
      if (rv.reg == PCM1865_CLK_CTRL && (attempt & 1u)) {
        /* Every second attempt lets the PCM1865 pick its internal dividers
         * itself (auto clock detector) instead of using the table values. */
        rv.val |= PCM1865_CLK_CLKDET_EN;
      }
      if (!reg_write(rv.reg, rv.val)) {
        restart("I2C write failed");
        break;
      }
      if (++table_idx >= PCM1865_INIT_TABLE_LEN) {
        uint8_t clk = 0;
        if (!reg_read(PCM1865_CLK_CTRL, &clk) || !(clk & PCM1865_CLK_MST_MODE)) {
          restart("clock register read-back mismatch");
          break;
        }
        go(ADC_WAIT_CLOCK, CLOCK_WAIT_MS);
      }
      break;
    }

    case ADC_WAIT_CLOCK:
      if (bf_i2s_rx_activity() != last_activity) {
        /* The receivers were armed before the dividers started and locked to
         * the very first LRCK edge. Lock them again, now to a running clock. */
        bf_i2s_start();
        last_activity = bf_i2s_rx_activity();
        go(ADC_RELOCK, RELOCK_MS);
      } else {
        log_status();
        restart("no bit/word clock after configuration");
      }
      break;

    case ADC_RELOCK:
      if (bf_i2s_rx_activity() != last_activity) {
        running = true;
        stalled = 0;
        misaligned = 0;
        aligned_ok = 0;
        last_activity = bf_i2s_rx_activity();
        printf("adc: configured (%s clock dividers), I2S clocks present\n", (attempt & 1u) ? "automatic" : "table");
        log_status();
        go(ADC_RUN, SUPERVISE_MS);
      } else {
        restart("clocks stopped right after start");
      }
      break;

    case ADC_RUN: {
      uint32_t a = bf_i2s_rx_activity();
      if (a == last_activity) {
        if (++stalled >= STALL_LIMIT) {
          restart("I2S clocks stopped");
          break;
        }
      } else {
        stalled = 0;
        last_activity = a;
        /* Bit alignment: delay bit and padding bits of the received words must be zero. */
        if (align_check) {
          if (bf_i2s_rx_aligned()) {
            misaligned = 0;
            if (++aligned_ok >= ALIGNED_OK_PERIODS) {
              resyncs = 0;
            }
          } else if (++misaligned >= MISALIGN_LIMIT) {
            misaligned = 0;
            aligned_ok = 0;
            if (++resyncs > RESYNC_LIMIT) {
              /* Re-locking does not help: the assumption about the padding
               * bits does not hold for this ADC. Stop checking, keep running. */
              align_check = false;
              printf("adc: padding bits not zero after %u re-locks, alignment check switched off\n", RESYNC_LIMIT);
            } else {
              printf("adc: I2S bit alignment lost, re-locking (%u)\n", resyncs);
              bf_i2s_start();
              last_activity = bf_i2s_rx_activity();
            }
          }
        }
      }
      go(ADC_RUN, SUPERVISE_MS);
      break;
    }
  }
}
