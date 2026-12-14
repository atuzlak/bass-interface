/*
 * bass-(inter)face · prototype v1 — I2S clock master and data interface (clock output + PIO + DMA)
 *
 * The RP2040 generates all converter clocks (clock_plan.h):
 *
 *   clk_sys 61.44 MHz / 5  -> GPOUT0 (GPIO21) -> MCLK 12.288 MHz -> both PCM1808 SCKI
 *   clk_sys / 10 -> PIO0 SM2 "i2s_master"     -> BCK (GPIO10), LRCK (GPIO11), DAC data (GPIO14)
 *   PIO0 SM0, SM1 "i2s_rx" (full system clock) <- PCM1808 data (GPIO12, GPIO13)
 *
 * Each state machine is served by a pair of DMA channels that chain to each
 * other and wrap on a 4 KiB ring, so data moves between the converters and
 * RAM without any interrupt and without any software in the timing path:
 *
 *   U601 DOUT      -> SM0 -> DMA 0a/0b -> bf_i2s_rx_ring[0]
 *   U602 DOUT      -> SM1 -> DMA 1a/1b -> bf_i2s_rx_ring[1]
 *   bf_i2s_tx_ring -> DMA 2a/2b -> SM2 -> U603 DIN
 *
 * Why two chained channels per stream: the RP2040 DMA has no endless mode.
 * A channel runs for BF_DMA_BLOCK_WORDS words (a whole number of ring
 * lengths, so it ends exactly where it started) and then triggers its twin,
 * which is programmed identically. The hand-over is done by hardware.
 *
 * Once started, the clocks never stop and never change: not when a stream
 * opens or closes, not on USB suspend, not when the host goes away. The
 * converters therefore never see a clock transient after power-up.
 *
 * SPDX-License-Identifier: MIT
 */
#include "i2s.h"

#include <string.h>

#include "hardware/clocks.h"
#include "hardware/dma.h"
#include "hardware/gpio.h"
#include "hardware/pio.h"
#include "hardware/structs/clocks.h"
#include "pico/stdlib.h"

#include "board.h"
#include "clock_plan.h"
#include "i2s.pio.h"
#include "log.h"

_Static_assert(BF_PIO_BCK_GPIO == BF_PIN_I2S_BCK, "i2s.pio BF_PIO_BCK_GPIO must match board.h");
_Static_assert(BF_PIO_LRCK_GPIO == BF_PIN_I2S_LRCK, "i2s.pio BF_PIO_LRCK_GPIO must match board.h");
_Static_assert(BF_PIN_I2S_LRCK == BF_PIN_I2S_BCK + 1, "side-set: LRCK must be the pin after BCK");
_Static_assert((BF_RING_WORDS * 4u) == (1u << BF_RING_BYTES_LOG2), "ring size / log2 mismatch");
_Static_assert(BF_PIN_MCLK == 21, "MCLK must be on a clock output pin: GPIO21 = GPOUT0");

/* The SDK's clock set-up (boards/bass_interface.h) and clock_plan.h must agree. */
_Static_assert(SYS_CLK_HZ == BF_SYS_CLK_HZ, "boards/bass_interface.h SYS_CLK_HZ vs clock_plan.h");
_Static_assert(PLL_SYS_VCO_FREQ_HZ == BF_PLL_VCO_HZ, "boards/bass_interface.h PLL VCO vs clock_plan.h");
_Static_assert(PLL_SYS_REFDIV == BF_PLL_REFDIV, "boards/bass_interface.h PLL reference divider vs clock_plan.h");
_Static_assert(PLL_SYS_POSTDIV1 == BF_PLL_POSTDIV1 && PLL_SYS_POSTDIV2 == BF_PLL_POSTDIV2,
               "boards/bass_interface.h PLL post dividers vs clock_plan.h");
_Static_assert(XOSC_HZ == BF_XOSC_HZ, "crystal frequency vs clock_plan.h");
_Static_assert(BF_SAMPLE_RATE == BF_LRCK_HZ, "sample rate vs clock_plan.h");

#define BF_PIO               pio0
#define SM_RX0               0u
#define SM_RX1               1u
#define SM_TX                2u     /* i2s_master: clocks + DAC data */
#define SM_RX_MASK           ((1u << SM_RX0) | (1u << SM_RX1))
#define SM_MASK              (SM_RX_MASK | (1u << SM_TX))

#define CLOCK_PIN_MASK       ((1u << BF_PIN_I2S_BCK) | (1u << BF_PIN_I2S_LRCK) | (1u << BF_PIN_I2S_DAC_DIN))

/* 1024 ring lengths per DMA block: about 10.9 s at 96 000 words per second. */
#define BF_DMA_BLOCK_WORDS   (BF_RING_WORDS * 1024u)

#define RING_ALIGN           __attribute__((aligned(1u << BF_RING_BYTES_LOG2)))

uint32_t bf_i2s_rx_ring[2][BF_RING_WORDS] RING_ALIGN;
uint32_t bf_i2s_tx_ring[BF_RING_WORDS] RING_ALIGN;

bf_i2s_stats_t bf_i2s_stats;

typedef struct {
  uint a, b;            /* the two chained DMA channels */
  uint32_t *ring;
  uint sm;
  bool is_tx;
} stream_t;

static stream_t streams[3];
static uint offset_master, offset_rx;

/* ---- supervisor ----------------------------------------------------------- */
#define RELOCK_MS            50u       /* receivers armed -> first frames in the ring           */
#define SUPERVISE_MS         100u
#define MISALIGN_LIMIT       2u        /* consecutive periods with non-zero padding bits        */
#define RELOCK_LIMIT         3u        /* re-locks in a row before the alignment check gives up */
#define ALIGNED_OK_PERIODS   100u      /* 10 s of good alignment clears the re-lock count       */
#define FAULT_MUTE_MS        50u       /* > XSMT hold time of audio.c, before the clocks restart */

typedef enum {
  I2S_OFF,          /* waiting BF_I2S_START_DELAY_MS after reset                */
  I2S_RELOCK,       /* clocks running, receivers just (re)started               */
  I2S_RUN,          /* everything running; supervise                            */
  I2S_FAULT         /* transmit DMA stopped: DAC muted by audio.c, then restart */
} i2s_state_t;

static i2s_state_t state = I2S_OFF;
static absolute_time_t deadline;
static volatile bool running;
static volatile bool rx_valid;
static volatile uint32_t rx_generation;
static uint32_t last_tx_activity;
static unsigned misaligned, relocks, aligned_ok;

/* --------------------------------------------------------------------------- */

static void stream_arm(const stream_t *s) {
  for (int i = 0; i < 2; i++) {
    uint ch = i ? s->b : s->a;
    uint other = i ? s->a : s->b;
    dma_channel_config c = dma_channel_get_default_config(ch);
    channel_config_set_transfer_data_size(&c, DMA_SIZE_32);
    channel_config_set_dreq(&c, pio_get_dreq(BF_PIO, s->sm, s->is_tx));
    channel_config_set_chain_to(&c, other);
    if (s->is_tx) {
      channel_config_set_read_increment(&c, true);
      channel_config_set_write_increment(&c, false);
      channel_config_set_ring(&c, false, BF_RING_BYTES_LOG2);     /* wrap the read address */
      dma_channel_configure(ch, &c, &BF_PIO->txf[s->sm], s->ring, BF_DMA_BLOCK_WORDS, false);
    } else {
      channel_config_set_read_increment(&c, false);
      channel_config_set_write_increment(&c, true);
      channel_config_set_ring(&c, true, BF_RING_BYTES_LOG2);      /* wrap the write address */
      dma_channel_configure(ch, &c, s->ring, &BF_PIO->rxf[s->sm], BF_DMA_BLOCK_WORDS, false);
    }
  }
  dma_channel_start(s->a);
}

static void stream_disarm(const stream_t *s) {
  /* Break the chain first, otherwise aborting one channel can start the other. */
  for (int i = 0; i < 2; i++) {
    uint ch = i ? s->b : s->a;
    dma_channel_config c = dma_get_channel_config(ch);
    channel_config_set_chain_to(&c, ch);
    channel_config_set_enable(&c, false);
    dma_channel_set_config(ch, &c, false);
  }
  dma_channel_abort(s->a);
  dma_channel_abort(s->b);
}

/* Current ring position (in words) of a stream. */
static inline uint32_t stream_pos_words(const stream_t *s) {
  uint ch = dma_channel_is_busy(s->a) ? s->a : s->b;
  uint32_t addr = s->is_tx ? dma_hw->ch[ch].read_addr : dma_hw->ch[ch].write_addr;
  return ((addr - (uint32_t) (uintptr_t) s->ring) >> 2) & (BF_RING_WORDS - 1u);
}

/* Remaining transfer counts of the transmit pair: change with every word the DAC is sent. */
static uint32_t tx_activity(void) {
  return dma_hw->ch[streams[2].a].transfer_count + dma_hw->ch[streams[2].b].transfer_count;
}

/* --------------------------------------------------------------------------- */
/* MCLK: clock output GPOUT0 on GPIO21, clk_sys / 5 with duty-cycle correction */
/* --------------------------------------------------------------------------- */

static void mclk_start(void) {
  clock_gpio_init(BF_PIN_MCLK, CLOCKS_CLK_GPOUT0_CTRL_AUXSRC_VALUE_CLK_SYS, BF_MCLK_DIV);
  /* An odd divider gives 40 % / 60 % without correction, which is exactly the
   * limit of the PCM1808 (system clock duty cycle 40 ... 60 %). DC50 moves
   * one edge to the other clock phase: 50 %. */
  hw_set_bits(&clocks_hw->clk[clk_gpout0].ctrl, CLOCKS_CLK_GPOUT0_CTRL_DC50_BITS);
}

static void mclk_stop(void) {
  gpio_init(BF_PIN_MCLK);
  gpio_put(BF_PIN_MCLK, 0);
  gpio_set_dir(BF_PIN_MCLK, GPIO_OUT);
  hw_clear_bits(&clocks_hw->clk[clk_gpout0].ctrl, CLOCKS_CLK_GPOUT0_CTRL_ENABLE_BITS);
}

/* --------------------------------------------------------------------------- */
/* Receivers                                                                   */
/* --------------------------------------------------------------------------- */

static void rx_stop(void) {
  rx_valid = false;
  pio_set_sm_mask_enabled(BF_PIO, SM_RX_MASK, false);
  stream_disarm(&streams[0]);
  stream_disarm(&streams[1]);
}

/* (Re)start both receive state machines. They block until the next falling
 * LRCK edge and then run in lock with the master program. Does not touch the
 * clocks or the DAC. Clears the receive rings. */
static void rx_start(void) {
  rx_stop();
  memset(bf_i2s_rx_ring, 0, sizeof(bf_i2s_rx_ring));

  const uint rx_pin[2] = {BF_PIN_I2S_ADC_DO1, BF_PIN_I2S_ADC_DO2};
  for (uint i = 0; i < 2; i++) {
    uint sm = i ? SM_RX1 : SM_RX0;
    pio_sm_config c = i2s_rx_program_get_default_config(offset_rx);
    sm_config_set_in_pins(&c, rx_pin[i]);
    sm_config_set_in_shift(&c, false, true, 32);          /* shift left, autopush at 32 */
    sm_config_set_fifo_join(&c, PIO_FIFO_JOIN_RX);
    sm_config_set_clkdiv_int_frac(&c, 1, 0);
    pio_sm_init(BF_PIO, sm, offset_rx, &c);               /* also clears FIFOs, restarts */
  }
  stream_arm(&streams[0]);
  stream_arm(&streams[1]);
  rx_generation++;
  pio_enable_sm_mask_in_sync(BF_PIO, SM_RX_MASK);
}

/* --------------------------------------------------------------------------- */
/* Everything                                                                  */
/* --------------------------------------------------------------------------- */

void bf_i2s_stop(void) {
  running = false;
  rx_stop();
  pio_set_sm_mask_enabled(BF_PIO, 1u << SM_TX, false);
  stream_disarm(&streams[2]);
  /* BCK, LRCK and DAC data low (the pins stay PIO outputs). */
  pio_sm_set_pins_with_mask(BF_PIO, SM_TX, 0u, CLOCK_PIN_MASK);
  mclk_stop();
  state = I2S_OFF;
  deadline = at_the_end_of_time;
}

/* Start MCLK, then BCK/LRCK/DAC data and the receivers. */
static void i2s_start(void) {
  bf_i2s_stop();
  memset(bf_i2s_tx_ring, 0, sizeof(bf_i2s_tx_ring));

  mclk_start();

  /* Master state machine: clk_sys / 10, two cycles per bit. */
  pio_sm_config c = i2s_master_program_get_default_config(offset_master);
  sm_config_set_out_pins(&c, BF_PIN_I2S_DAC_DIN, 1);
  sm_config_set_sideset_pins(&c, BF_PIN_I2S_BCK);        /* bit 0 = BCK, bit 1 = LRCK */
  sm_config_set_out_shift(&c, false, true, 32);          /* shift left, autopull at 32 */
  sm_config_set_fifo_join(&c, PIO_FIFO_JOIN_TX);
  sm_config_set_clkdiv_int_frac(&c, BF_PIO_CLKDIV, 0);
  pio_sm_init(BF_PIO, SM_TX, offset_master + i2s_master_offset_entry_point, &c);
  pio_sm_set_pins_with_mask(BF_PIO, SM_TX, 0u, CLOCK_PIN_MASK);
  pio_sm_set_pindirs_with_mask(BF_PIO, SM_TX, CLOCK_PIN_MASK, CLOCK_PIN_MASK);

  /* DMA first (the TX FIFO is filled with silence before the state machine
   * can ask for a word), then the clocks. */
  stream_arm(&streams[2]);
  /* The output shift register is empty after pio_sm_init(), and the first
   * "out" of a program stalls for one PIO cycle while it pulls. Pull the
   * first word now, so that the very first bit clock already has its
   * nominal length (tests/test_pio_i2s.py starts the same way). */
  for (unsigned i = 0; i < 1000u && pio_sm_is_tx_fifo_empty(BF_PIO, SM_TX); i++) {
    tight_loop_contents();
  }
  pio_sm_exec(BF_PIO, SM_TX, pio_encode_pull(false, false));
  last_tx_activity = tx_activity();
  pio_enable_sm_mask_in_sync(BF_PIO, 1u << SM_TX);
  running = true;

  rx_start();
}

void bf_i2s_init(void) {
  /* MCLK low until the start. */
  gpio_init(BF_PIN_MCLK);
  gpio_put(BF_PIN_MCLK, 0);
  gpio_set_dir(BF_PIN_MCLK, GPIO_OUT);

  /* ADC data inputs; the internal pull-downs keep them defined while the
   * ADCs are still without supply. */
  const uint in_pins[] = {BF_PIN_I2S_ADC_DO1, BF_PIN_I2S_ADC_DO2};
  for (unsigned i = 0; i < count_of(in_pins); i++) {
    gpio_init(in_pins[i]);
    gpio_set_dir(in_pins[i], GPIO_IN);
    gpio_set_pulls(in_pins[i], false, true);
  }

  offset_master = pio_add_program(BF_PIO, &i2s_master_program);
  offset_rx = pio_add_program(BF_PIO, &i2s_rx_program);
  pio_claim_sm_mask(BF_PIO, SM_MASK);

  /* BCK, LRCK, DAC data: PIO outputs, low. The receive programs read BCK and
   * LRCK back from these pads (the input buffers stay enabled). */
  pio_sm_set_pins_with_mask(BF_PIO, SM_TX, 0u, CLOCK_PIN_MASK);
  pio_sm_set_pindirs_with_mask(BF_PIO, SM_TX, CLOCK_PIN_MASK, CLOCK_PIN_MASK);
  pio_gpio_init(BF_PIO, BF_PIN_I2S_BCK);
  pio_gpio_init(BF_PIO, BF_PIN_I2S_LRCK);
  pio_gpio_init(BF_PIO, BF_PIN_I2S_DAC_DIN);

  streams[0] = (stream_t) {.ring = bf_i2s_rx_ring[0], .sm = SM_RX0, .is_tx = false};
  streams[1] = (stream_t) {.ring = bf_i2s_rx_ring[1], .sm = SM_RX1, .is_tx = false};
  streams[2] = (stream_t) {.ring = bf_i2s_tx_ring, .sm = SM_TX, .is_tx = true};
  for (unsigned i = 0; i < count_of(streams); i++) {
    streams[i].a = (uint) dma_claim_unused_channel(true);
    streams[i].b = (uint) dma_claim_unused_channel(true);
  }

  state = I2S_OFF;
  deadline = make_timeout_time_ms(BF_I2S_START_DELAY_MS);
}

bool bf_i2s_running(void) {
  return running;
}

bool bf_i2s_rx_valid(void) {
  return rx_valid;
}

uint32_t bf_i2s_rx_generation(void) {
  return rx_generation;
}

uint32_t bf_i2s_rx_pos(void) {
  /* Both receive state machines run in lock; take the one that is behind. */
  uint32_t a = stream_pos_words(&streams[0]) >> 1;
  uint32_t b = stream_pos_words(&streams[1]) >> 1;
  /* a and b differ by at most one frame; "behind" on a ring: */
  return (bf_ring_dist(a, b) <= 1u) ? a : b;
}

uint32_t bf_i2s_tx_pos(void) {
  /* The read address is where DMA will fetch next; the 8-word FIFO and the
   * output shift register hold up to 4.5 frames that have not been played
   * yet. That constant offset is irrelevant for the callers. */
  return stream_pos_words(&streams[2]) >> 1;
}

/* True if the most recent words of both receive rings have zero delay and
 * padding bits, i.e. the receivers are bit-aligned to the I2S frame. */
static bool rx_aligned(void) {
  for (unsigned r = 0; r < 2; r++) {
    const uint32_t pos = stream_pos_words(&streams[r]);
    for (uint32_t k = 1; k <= 16; k++) {      /* the 16 words (8 frames) before the write position */
      if (!bf_i2s_rx_word_aligned(streams[r].ring[(pos - k) & (BF_RING_WORDS - 1u)])) {
        return false;
      }
    }
  }
  return true;
}

void bf_i2s_task(void) {
  if (!time_reached(deadline)) {
    return;
  }

  switch (state) {
    case I2S_OFF:
      /* BF_I2S_START_DELAY_MS after reset: the +5VA supply of the ADCs has
       * come up with the boost converter by now, so the PCM1808 see their
       * first system clock with both supplies present and run their
       * power-on sequence (1024 clocks reset, 187 ms of zero data, fade-in)
       * exactly once. Also the way back from I2S_FAULT. */
      i2s_start();
      bf_log("i2s: clocks started (MCLK %lu Hz, BCK %lu Hz, LRCK %lu Hz)\n", (unsigned long) BF_MCLK_HZ,
             (unsigned long) BF_BCK_HZ, (unsigned long) BF_LRCK_HZ);
      state = I2S_RELOCK;
      deadline = make_timeout_time_ms(RELOCK_MS);
      break;

    case I2S_RELOCK:
      misaligned = 0;
      aligned_ok = 0;
      last_tx_activity = tx_activity();
      rx_valid = true;
      state = I2S_RUN;
      deadline = make_timeout_time_ms(SUPERVISE_MS);
      break;

    case I2S_RUN: {
      /* 1. The transmit DMA must be moving: if it ever stopped, the master
       *    program would stall on its empty FIFO and stretch the clocks. */
      const uint32_t a = tx_activity();
      if (a == last_tx_activity) {
        bf_log("i2s: transmit DMA stopped, restarting the clocks\n");
        bf_i2s_stats.full_restarts++;
        running = false;              /* audio.c mutes the DAC (XSMT) within its hold time */
        rx_valid = false;
        state = I2S_FAULT;
        deadline = make_timeout_time_ms(FAULT_MUTE_MS);
        break;
      }
      last_tx_activity = a;

      /* 2. Bit alignment of the receivers: delay bit and padding bits of the
       *    received words must be zero. */
      if (!bf_i2s_stats.align_check_off) {
        if (rx_aligned()) {
          misaligned = 0;
          if (++aligned_ok >= ALIGNED_OK_PERIODS) {
            relocks = 0;
          }
        } else if (++misaligned >= MISALIGN_LIMIT) {
          misaligned = 0;
          aligned_ok = 0;
          if (++relocks > RELOCK_LIMIT) {
            /* Re-locking does not help: the assumption about the padding
             * bits does not hold for these ADCs. Stop checking, keep running. */
            bf_i2s_stats.align_check_off = true;
            bf_log("i2s: padding bits not zero after %u re-locks, alignment check switched off\n", RELOCK_LIMIT);
          } else {
            bf_log("i2s: receive bit alignment lost, re-locking (%u)\n", relocks);
            bf_i2s_stats.rx_relocks++;
            rx_start();               /* the clocks and the DAC are not touched */
            state = I2S_RELOCK;
            deadline = make_timeout_time_ms(RELOCK_MS);
            break;
          }
        }
      }
      deadline = make_timeout_time_ms(SUPERVISE_MS);
      break;
    }

    case I2S_FAULT:
      /* The DAC has been muted for FAULT_MUTE_MS; start from scratch. */
      state = I2S_OFF;
      deadline = get_absolute_time();
      break;
  }
}
