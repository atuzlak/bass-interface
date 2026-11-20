/*
 * bass-(inter)face · prototype v1 — PCM1865 register plan
 *
 * Every value below was taken from the TI datasheet "PCM186x" SLAS831D
 * (March 2018), section 13.3 "Page 0 Registers" and Table 10 (clock dividers
 * of the 4-channel devices), and cross-checked against the register names of
 * the Linux driver sound/soc/codecs/pcm186x.h. The table is plain data so
 * that tests/test_pcm1865_regs.c can check it on the build host.
 *
 * Board facts (docs/04_schematic_notes.md §8):
 *   pin 3 / pin 1  VINL1/VIN1P, VINL2/VIN1M : BASS and BASS_INV (differential)
 *   pin 4          VINR1/VIN2P              : BUF_OUT, bass before the gain stage
 *   pin 29         VINL3/VIN4P              : MON_L, monitor bus left
 *   pin 30         VINR3/VIN3P              : MON_R, monitor bus right
 *   pin 22         GPIO0                    : second data output DOUT2
 *   XI/XO          24.576 MHz crystal (= 512 fs), SCKI grounded
 *   MD0 = GND (I2C), AD = GND (address 0x4A)
 *
 * SPDX-License-Identifier: MIT
 */
#ifndef BF_PCM1865_REGS_H
#define BF_PCM1865_REGS_H

#include <stdint.h>

/* ---- register addresses (page 0) ---------------------------------------- */
#define PCM1865_PAGE              0x00  /* page select; writing 0xFE resets all registers */
#define PCM1865_PGA_VAL_CH1_L     0x01
#define PCM1865_PGA_VAL_CH1_R     0x02
#define PCM1865_PGA_VAL_CH2_L     0x03
#define PCM1865_PGA_VAL_CH2_R     0x04
#define PCM1865_PGA_CTRL          0x05
#define PCM1865_ADC1_INPUT_SEL_L  0x06
#define PCM1865_ADC1_INPUT_SEL_R  0x07
#define PCM1865_ADC2_INPUT_SEL_L  0x08
#define PCM1865_ADC2_INPUT_SEL_R  0x09
#define PCM1865_PCM_CFG           0x0B
#define PCM1865_GPIO1_0_CTRL      0x10
#define PCM1865_CLK_CTRL          0x20
#define PCM1865_DSP1_CLK_DIV      0x21
#define PCM1865_DSP2_CLK_DIV      0x22
#define PCM1865_ADC_CLK_DIV       0x23
#define PCM1865_PLL_SCK_DIV       0x25
#define PCM1865_SCK_BCK_DIV       0x26
#define PCM1865_BCK_LRCK_DIV      0x27
#define PCM1865_PLL_CTRL          0x28
#define PCM1865_PWRDN_CTRL        0x70
#define PCM1865_DSP_CTRL          0x71
#define PCM1865_DEVICE_STATUS     0x72  /* [3:0] STATE, 0x0F = run                        */
#define PCM1865_FS_INFO           0x73  /* [2:0] 011b = 32..48 kHz                        */
#define PCM1865_CURR_TRIM_CTRL    0x74  /* [6:4] BCK ratio (011b = 64), [2:0] SCK ratio (100b = 512) */
#define PCM1865_CLK_ERR_STAT      0x75
#define PCM1865_SUPPLY_STATUS     0x78  /* [2] DVDD, [1] AVDD, [0] LDO good               */

#define PCM1865_RESET_CMD         0xFE

/* ---- field values -------------------------------------------------------- */
/* 0x06..0x09: bit 7 POL = 0, bit 6 reserved = 1 ("always write 1"), bits 5:0 select */
#define PCM1865_SEL_RSV           0x40
#define PCM1865_SEL_SE_VIN1       0x01  /* VINL1 or VINR1, single-ended                   */
#define PCM1865_SEL_SE_VIN3       0x04  /* VINL3 or VINR3, single-ended                   */
#define PCM1865_SEL_DIFF_VIN1     0x10  /* {VIN1P, VIN1M} differential (left selectors)   */

/* 0x0B: RX_WLEN[7:6] = 01b 24 bit, TX_WLEN[3:2] = 01b 24 bit, FMT[1:0] = 00b I2S */
#define PCM1865_PCM_CFG_I2S_24    0x44

/* 0x10: GPIO1_FUNC[6:4] = 000b GPIO, GPIO0_FUNC[2:0] = 101b DOUT2 */
#define PCM1865_GPIO0_DOUT2       0x05

/* 0x20: SCK_XI_SEL[7:6] = 10b crystal, MST_SCK_SRC[5] = 0 (SCK/XI, not PLL),
 *       MST_MODE[4] = 1 master, ADC/DSP2/DSP1 clock source [3:1] = 0 (SCK),
 *       CLKDET_EN[0] = auto clock detector */
#define PCM1865_CLK_XTAL_SLAVE_MANUAL   0x80   /* dividers take effect, BCK/LRCK still inputs */
#define PCM1865_CLK_XTAL_MASTER_MANUAL  0x90
#define PCM1865_CLK_MST_MODE            0x10
#define PCM1865_CLK_CLKDET_EN           0x01   /* OR-ed in on "automatic" attempts            */

/* 0x70: bits 7:3 "always write 01110b", PWRDN/SLEEP/STBY = 0 */
#define PCM1865_PWRDN_RUN         0x70

/* 0x71: 2CH[7] = 0 (four channels), FLT[5] = 0 (normal decimation filter),
 *       HPF_EN[4] = 1 (the converter's 1 Hz DC-blocking filter), no mutes */
#define PCM1865_DSP_4CH_HPF       0x10

typedef struct {
  uint8_t reg;
  uint8_t val;
} pcm1865_regval_t;

/*
 * Written in this order after the software reset. The clock control
 * register is written twice: first "manual dividers" while still slave (the
 * divider and PLL registers are documented as "ignored if CLKDET_EN = 1"),
 * and at the very end "master", so BCK/LRCK start only when everything else
 * is set.
 *
 * Clock tree for fs = 48 kHz from a 24.576 MHz crystal (512 fs), datasheet
 * Table 10, row "48 kHz / 512": PLL off, DSP1 = SCK / 1 (24.576 MHz),
 * DSP2 = SCK / 2 (12.288 MHz), ADC = SCK / 4 (6.144 MHz).
 * Master mode: BCK = SCK / 8 = 3.072 MHz (64 fs), LRCK = BCK / 64 = 48 kHz.
 * Divider registers hold (divider - 1).
 */
static const pcm1865_regval_t pcm1865_init_table[] = {
    {PCM1865_PAGE, 0x00},
    /* analog PGA 0 dB on all four channels (0.5 dB steps, 0x00 = 0 dB) */
    {PCM1865_PGA_VAL_CH1_L, 0x00},
    {PCM1865_PGA_VAL_CH1_R, 0x00},
    {PCM1865_PGA_VAL_CH2_L, 0x00},
    {PCM1865_PGA_VAL_CH2_R, 0x00},
    /* SMOOTH = 1, LINK = 0, clip detection off, automatic clipping suppression (AGC_EN) off */
    {PCM1865_PGA_CTRL, 0x86},
    /* channel routing */
    {PCM1865_ADC1_INPUT_SEL_L, PCM1865_SEL_RSV | PCM1865_SEL_DIFF_VIN1}, /* ch 1: bass, differential   */
    {PCM1865_ADC1_INPUT_SEL_R, PCM1865_SEL_RSV | PCM1865_SEL_SE_VIN1},   /* ch 2: bass before gain     */
    {PCM1865_ADC2_INPUT_SEL_L, PCM1865_SEL_RSV | PCM1865_SEL_SE_VIN3},   /* ch 3: monitor bus left     */
    {PCM1865_ADC2_INPUT_SEL_R, PCM1865_SEL_RSV | PCM1865_SEL_SE_VIN3},   /* ch 4: monitor bus right    */
    {PCM1865_PCM_CFG, PCM1865_PCM_CFG_I2S_24},
    {PCM1865_GPIO1_0_CTRL, PCM1865_GPIO0_DOUT2},
    {PCM1865_DSP_CTRL, PCM1865_DSP_4CH_HPF},
    {PCM1865_PWRDN_CTRL, PCM1865_PWRDN_RUN},
    /* crystal as clock source, automatic clock detector off, still I2S slave */
    {PCM1865_CLK_CTRL, PCM1865_CLK_XTAL_SLAVE_MANUAL},
    /* clock dividers (used as written when CLKDET_EN = 0) */
    {PCM1865_DSP1_CLK_DIV, 0x00},  /* 1/1  */
    {PCM1865_DSP2_CLK_DIV, 0x01},  /* 1/2  */
    {PCM1865_ADC_CLK_DIV, 0x03},   /* 1/4  */
    {PCM1865_SCK_BCK_DIV, 0x07},   /* 1/8  */
    {PCM1865_BCK_LRCK_DIV, 0x3F},  /* 1/64 */
    {PCM1865_PLL_CTRL, 0x00},      /* PLL off */
    /* last: I2S master, BCK and LRCK become outputs */
    {PCM1865_CLK_CTRL, PCM1865_CLK_XTAL_MASTER_MANUAL},
};

#define PCM1865_INIT_TABLE_LEN (sizeof(pcm1865_init_table) / sizeof(pcm1865_init_table[0]))

#endif
