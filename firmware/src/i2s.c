/*
 * bass-(inter)face · prototype v1 — I2S slave interface (PIO + DMA)
 *
 * Three PIO state machines listen to the bit and word clock of the PCM1865
 * (see i2s.pio). Each is served by a pair of DMA channels that chain to each
 * other and wrap on a 4 KiB ring, so data moves between the converters and
 * RAM without any interrupt and without any software in the timing path:
 *
 *   PCM1865 DOUT   -> SM0 -> DMA 0a/0b -> bf_i2s_rx_ring[0]
 *   PCM1865 DOUT2  -> SM1 -> DMA 1a/1b -> bf_i2s_rx_ring[1]
 *   bf_i2s_tx_ring -> DMA 2a/2b -> SM2 -> PCM5102A DIN
 *
 * Why two chained channels per stream: the RP2040 DMA has no endless mode.
 * A channel runs for BF_DMA_BLOCK_WORDS words (a whole number of ring
 * lengths, so it ends exactly where it started) and then triggers its twin,
 * which is programmed identically. The hand-over is done by hardware.
 *
 * SPDX-License-Identifier: MIT
 */
#include "i2s.h"

#include <string.h>

#include "hardware/dma.h"
#include "hardware/gpio.h"
#include "hardware/pio.h"
#include "pico/stdlib.h"

#include "board.h"
#include "i2s.pio.h"

_Static_assert(BF_PIO_BCK_GPIO == BF_PIN_I2S_BCK, "i2s.pio BF_PIO_BCK_GPIO must match board.h");
_Static_assert(BF_PIO_LRCK_GPIO == BF_PIN_I2S_LRCK, "i2s.pio BF_PIO_LRCK_GPIO must match board.h");
_Static_assert((BF_RING_WORDS * 4u) == (1u << BF_RING_BYTES_LOG2), "ring size / log2 mismatch");

#define BF_PIO               pio0
#define SM_RX0               0u
#define SM_RX1               1u
#define SM_TX                2u
#define SM_MASK              ((1u << SM_RX0) | (1u << SM_RX1) | (1u << SM_TX))

/* 1024 ring lengths per DMA block: about 10.9 s at 96 000 words per second. */
#define BF_DMA_BLOCK_WORDS   (BF_RING_WORDS * 1024u)

#define RING_ALIGN           __attribute__((aligned(1u << BF_RING_BYTES_LOG2)))

uint32_t bf_i2s_rx_ring[2][BF_RING_WORDS] RING_ALIGN;
uint32_t bf_i2s_tx_ring[BF_RING_WORDS] RING_ALIGN;

typedef struct {
  uint a, b;            /* the two chained DMA channels */
  uint32_t *ring;
  uint sm;
  bool is_tx;
} stream_t;

static stream_t streams[3];
static uint offset_rx, offset_tx;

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

/* --------------------------------------------------------------------------- */

void bf_i2s_init(void) {
  /* Clock and data inputs. BCK/LRCK have 100 kOhm pull-downs on the board
   * (they float until the PCM1865 has been made clock master); the internal
   * pull-downs are left on as well, also for the two data lines. */
  const uint in_pins[] = {BF_PIN_I2S_BCK, BF_PIN_I2S_LRCK, BF_PIN_I2S_ADC_DO1, BF_PIN_I2S_ADC_DO2};
  for (unsigned i = 0; i < count_of(in_pins); i++) {
    gpio_init(in_pins[i]);
    gpio_set_dir(in_pins[i], GPIO_IN);
    gpio_set_pulls(in_pins[i], false, true);
  }

  offset_rx = pio_add_program(BF_PIO, &i2s_slave_rx_program);
  offset_tx = pio_add_program(BF_PIO, &i2s_slave_tx_program);
  pio_claim_sm_mask(BF_PIO, SM_MASK);

  /* DAC data line: PIO output, idle low. */
  pio_gpio_init(BF_PIO, BF_PIN_I2S_DAC_DIN);
  pio_sm_set_pins_with_mask(BF_PIO, SM_TX, 0u, 1u << BF_PIN_I2S_DAC_DIN);
  pio_sm_set_consecutive_pindirs(BF_PIO, SM_TX, BF_PIN_I2S_DAC_DIN, 1, true);

  streams[0] = (stream_t) {.ring = bf_i2s_rx_ring[0], .sm = SM_RX0, .is_tx = false};
  streams[1] = (stream_t) {.ring = bf_i2s_rx_ring[1], .sm = SM_RX1, .is_tx = false};
  streams[2] = (stream_t) {.ring = bf_i2s_tx_ring, .sm = SM_TX, .is_tx = true};
  for (unsigned i = 0; i < count_of(streams); i++) {
    streams[i].a = (uint) dma_claim_unused_channel(true);
    streams[i].b = (uint) dma_claim_unused_channel(true);
  }
}

void bf_i2s_stop(void) {
  pio_set_sm_mask_enabled(BF_PIO, SM_MASK, false);
  for (unsigned i = 0; i < count_of(streams); i++) {
    stream_disarm(&streams[i]);
  }
  pio_sm_set_pins_with_mask(BF_PIO, SM_TX, 0u, 1u << BF_PIN_I2S_DAC_DIN);
}

void bf_i2s_start(void) {
  bf_i2s_stop();

  memset(bf_i2s_rx_ring, 0, sizeof(bf_i2s_rx_ring));
  memset(bf_i2s_tx_ring, 0, sizeof(bf_i2s_tx_ring));

  /* Receive state machines: identical except for the data pin. */
  const uint rx_pin[2] = {BF_PIN_I2S_ADC_DO1, BF_PIN_I2S_ADC_DO2};
  for (uint i = 0; i < 2; i++) {
    uint sm = i ? SM_RX1 : SM_RX0;
    pio_sm_config c = i2s_slave_rx_program_get_default_config(offset_rx);
    sm_config_set_in_pins(&c, rx_pin[i]);
    sm_config_set_in_shift(&c, false, true, 32);          /* shift left, autopush at 32 */
    sm_config_set_fifo_join(&c, PIO_FIFO_JOIN_RX);
    sm_config_set_clkdiv_int_frac(&c, 1, 0);
    pio_sm_init(BF_PIO, sm, offset_rx, &c);               /* also clears FIFOs, restarts */
  }

  /* Transmit state machine. */
  {
    pio_sm_config c = i2s_slave_tx_program_get_default_config(offset_tx);
    sm_config_set_out_pins(&c, BF_PIN_I2S_DAC_DIN, 1);
    sm_config_set_out_shift(&c, false, true, 32);         /* shift left, autopull at 32 */
    sm_config_set_fifo_join(&c, PIO_FIFO_JOIN_TX);
    sm_config_set_clkdiv_int_frac(&c, 1, 0);
    pio_sm_init(BF_PIO, SM_TX, offset_tx, &c);
  }

  /* DMA first (the TX FIFO is filled with silence before the state machine
   * can ask for a word), then all three state machines in the same cycle. */
  for (unsigned i = 0; i < count_of(streams); i++) {
    stream_arm(&streams[i]);
  }
  pio_enable_sm_mask_in_sync(BF_PIO, SM_MASK);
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

uint32_t bf_i2s_rx_activity(void) {
  /* Remaining transfer counts change with every received word. */
  return dma_hw->ch[streams[0].a].transfer_count + dma_hw->ch[streams[0].b].transfer_count;
}

bool bf_i2s_rx_aligned(void) {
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
