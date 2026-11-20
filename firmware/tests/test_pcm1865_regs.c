/*
 * bass-(inter)face · prototype v1 — host test of the PCM1865 register plan
 *
 * Decodes the init table field by field, using the bit positions of the
 * datasheet (SLAS831D section 13.3), and checks the resulting configuration
 * against what the board needs. Catches typing errors in the table; it cannot
 * prove that the ADC behaves as the datasheet says (bench item).
 *
 * SPDX-License-Identifier: MIT
 */
#include <stdio.h>

#include "pcm1865_regs.h"

static int failures;
#define CHECK(cond, msg)                                      \
  do {                                                        \
    if (!(cond)) {                                            \
      failures++;                                             \
      printf("FAIL %s:%d: %s\n", __FILE__, __LINE__, msg);    \
    }                                                         \
  } while (0)

static int reg_get(uint8_t reg) {   /* last value written, -1 if never */
  int v = -1;
  for (unsigned i = 0; i < PCM1865_INIT_TABLE_LEN; i++) {
    if (pcm1865_init_table[i].reg == reg) v = pcm1865_init_table[i].val;
  }
  return v;
}

int main(void) {
  /* page 0 selected first, clock control written last */
  CHECK(pcm1865_init_table[0].reg == 0x00 && pcm1865_init_table[0].val == 0x00, "first write selects page 0");
  CHECK(pcm1865_init_table[PCM1865_INIT_TABLE_LEN - 1].reg == 0x20, "clock control register is written last");
  /* every register once, except the clock control register: "manual, slave" before the
   * dividers, "master" at the end */
  int first_clk = -1, first_div = -1;
  for (unsigned i = 0; i < PCM1865_INIT_TABLE_LEN; i++) {
    uint8_t r = pcm1865_init_table[i].reg;
    if (r == 0x20 && first_clk < 0) first_clk = (int) i;
    if ((r >= 0x21 && r <= 0x28) && first_div < 0) first_div = (int) i;
    for (unsigned j = i + 1; j < PCM1865_INIT_TABLE_LEN; j++) {
      if (r == 0x20) continue;
      CHECK(r != pcm1865_init_table[j].reg, "no register written twice");
    }
  }
  CHECK(first_clk >= 0 && first_clk < first_div, "CLKDET_EN is cleared before the divider registers are written");
  CHECK(pcm1865_init_table[first_clk].val == 0x80, "first clock write: crystal, manual, still slave (no clock outputs yet)");
  CHECK((unsigned) first_clk != PCM1865_INIT_TABLE_LEN - 1, "two writes to the clock control register");

  /* 0x06 ADC1L: POL[7]=0, RSV[6]=1, SEL[5:0]=01 0000b {VIN1P,VIN1M} differential */
  CHECK(reg_get(0x06) == 0x50, "ADC1L = differential VIN1P/VIN1M (bass)");
  /* 0x07 ADC1R: SEL=00 0001b VINR1 single-ended */
  CHECK(reg_get(0x07) == 0x41, "ADC1R = VINR1 single-ended (bass pre-gain)");
  /* 0x08 ADC2L: SEL=00 0100b VINL3 */
  CHECK(reg_get(0x08) == 0x44, "ADC2L = VINL3 (monitor L)");
  /* 0x09 ADC2R: SEL=00 0100b VINR3 */
  CHECK(reg_get(0x09) == 0x44, "ADC2R = VINR3 (monitor R)");
  for (int r = 0x06; r <= 0x09; r++) {
    CHECK((reg_get((uint8_t) r) & 0x80) == 0, "polarity not inverted");
    CHECK((reg_get((uint8_t) r) & 0x40) != 0, "reserved bit 6 written as 1");
  }

  /* PGA 0 dB, no automatic gain */
  for (int r = 0x01; r <= 0x04; r++) CHECK(reg_get((uint8_t) r) == 0x00, "PGA 0 dB");
  CHECK((reg_get(0x05) & 0x01) == 0, "automatic clipping suppression off");
  CHECK((reg_get(0x05) & 0x40) == 0, "PGA link off");

  /* 0x0B: RX_WLEN[7:6]=01, TDM_LRCK_MODE[4]=0, TX_WLEN[3:2]=01 (24 bit), FMT[1:0]=00 (I2S) */
  int pcm = reg_get(0x0B);
  CHECK(((pcm >> 2) & 3) == 1, "transmit word length 24 bit");
  CHECK((pcm & 3) == 0, "format I2S");

  /* 0x10: GPIO0_FUNC[2:0]=101b DOUT2, GPIO0_POL[3]=0 */
  CHECK((reg_get(0x10) & 0x0F) == 0x05, "GPIO0 = DOUT2, not inverted");

  /* 0x20: SCK_XI_SEL[7:6]=10 crystal, MST_SCK_SRC[5]=0, MST_MODE[4]=1, clock sources [3:1]=SCK */
  int clk = reg_get(0x20);
  CHECK(((clk >> 6) & 3) == 2, "clock source: crystal");
  CHECK(((clk >> 5) & 1) == 0, "master clock from crystal, not PLL");
  CHECK(((clk >> 4) & 1) == 1, "I2S master");
  CHECK(((clk >> 1) & 7) == 0, "ADC/DSP clocks from SCK");
  CHECK((clk & 1) == 0, "manual clock dividers (auto detector off)");
  CHECK(PCM1865_CLK_CLKDET_EN == 0x01 && PCM1865_CLK_MST_MODE == 0x10, "bit masks");

  /* Clock arithmetic: crystal 24.576 MHz */
  const unsigned long xtal = 24576000ul;
  unsigned long dsp1 = xtal / (unsigned) (reg_get(0x21) + 1);
  unsigned long dsp2 = xtal / (unsigned) (reg_get(0x22) + 1);
  unsigned long adc = xtal / (unsigned) (reg_get(0x23) + 1);
  unsigned long bck = xtal / (unsigned) (reg_get(0x26) + 1);
  unsigned long lrck = bck / (unsigned) (reg_get(0x27) + 1);
  printf("  PCM1865 clocks: DSP1 %lu Hz, DSP2 %lu Hz, ADC %lu Hz, BCK %lu Hz, LRCK %lu Hz\n", dsp1, dsp2, adc, bck, lrck);
  CHECK(lrck == 48000, "LRCK = 48 kHz");
  CHECK(bck == 3072000, "BCK = 64 fs");
  CHECK(dsp1 == 512ul * 48000, "DSP1 = 512 fs (4-channel device, datasheet Table 8/10)");
  CHECK(dsp2 == 256ul * 48000, "DSP2 = 256 fs");
  CHECK(adc == 128ul * 48000, "ADC = 128 fs");
  CHECK((reg_get(0x28) & 1) == 0, "PLL off");

  /* 0x70: reserved bits 7:3 = 01110b, no power-down/sleep/standby */
  CHECK(reg_get(0x70) == 0x70, "power control: run");
  /* 0x71: 2CH[7]=0, RSV[6]=0, mutes [3:0]=0 */
  CHECK((reg_get(0x71) & 0xCF) == 0x00, "four channels, nothing muted");

  if (failures) {
    printf("test_pcm1865_regs: %d FAILED\n", failures);
    return 1;
  }
  printf("test_pcm1865_regs: all checks passed\n");
  return 0;
}
