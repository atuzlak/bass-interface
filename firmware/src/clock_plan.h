/*
 * bass-(inter)face · prototype v1 — the audio clock tree, as numbers
 *
 * The RP2040 is the I2S clock master of the board (decision C-006). All
 * converter clocks are integer divisions of one system clock:
 *
 *   12 MHz crystal (Y601)
 *     x 128               system PLL, VCO 1536 MHz
 *     / 5 / 5             PLL post dividers       -> clk_sys  61.440 MHz
 *       / 5               clock output GPOUT0     -> MCLK     12.288 MHz = 256 fs  (GPIO21, both PCM1808 SCKI)
 *       / 10              PIO clock divider       -> PIO clock 6.144 MHz
 *         / 2             PIO cycles per bit      -> BCK       3.072 MHz =  64 fs  (GPIO10)
 *           / 64          bits per frame          -> LRCK     48 000 Hz            (GPIO11)
 *
 * No fractional divider anywhere: every edge of every converter clock sits
 * on the same PLL output grid, and the sample rate is exactly 48 000 Hz
 * times the crystal's relative error.
 *
 * Pure C, no SDK dependency: compiled into the firmware and into
 * tests/test_clock_plan.c.
 *
 * SPDX-License-Identifier: MIT
 */
#ifndef BF_CLOCK_PLAN_H
#define BF_CLOCK_PLAN_H

#define BF_XOSC_HZ               12000000u
#define BF_PLL_REFDIV            1u
#define BF_PLL_FBDIV             128u
#define BF_PLL_POSTDIV1          5u
#define BF_PLL_POSTDIV2          5u
#define BF_PLL_VCO_HZ            (BF_XOSC_HZ / BF_PLL_REFDIV * BF_PLL_FBDIV)                 /* 1 536 000 000 */
#define BF_SYS_CLK_HZ            (BF_PLL_VCO_HZ / (BF_PLL_POSTDIV1 * BF_PLL_POSTDIV2))       /*    61 440 000 */

#define BF_MCLK_DIV              5u                                  /* GPOUT0 integer divider       */
#define BF_MCLK_HZ               (BF_SYS_CLK_HZ / BF_MCLK_DIV)       /* 12 288 000                   */
#define BF_PIO_CLKDIV            10u                                 /* integer, no fractional part  */
#define BF_PIO_CYCLES_PER_BIT    2u                                  /* i2s_master program           */
#define BF_BCK_HZ                (BF_SYS_CLK_HZ / (BF_PIO_CLKDIV * BF_PIO_CYCLES_PER_BIT))  /* 3 072 000 */
#define BF_BITS_PER_FRAME        64u                                 /* 2 slots of 32 bit clocks     */
#define BF_LRCK_HZ               (BF_BCK_HZ / BF_BITS_PER_FRAME)     /* 48 000                       */

/* RP2040 datasheet 2.18 (PLL): limits of the settings above. */
#define BF_PLL_VCO_MIN_HZ        750000000u
#define BF_PLL_VCO_MAX_HZ        1600000000u
#define BF_PLL_FBDIV_MIN         16u
#define BF_PLL_FBDIV_MAX         320u
#define BF_PLL_POSTDIV_MIN       1u
#define BF_PLL_POSTDIV_MAX       7u
#define BF_PLL_REF_MIN_HZ        5000000u

_Static_assert(BF_XOSC_HZ % BF_PLL_REFDIV == 0, "reference divider");
_Static_assert(BF_XOSC_HZ / BF_PLL_REFDIV >= BF_PLL_REF_MIN_HZ, "PLL reference too slow");
_Static_assert(BF_PLL_FBDIV >= BF_PLL_FBDIV_MIN && BF_PLL_FBDIV <= BF_PLL_FBDIV_MAX, "PLL feedback divider out of range");
_Static_assert(BF_PLL_VCO_HZ >= BF_PLL_VCO_MIN_HZ && BF_PLL_VCO_HZ <= BF_PLL_VCO_MAX_HZ, "PLL VCO out of range");
_Static_assert(BF_PLL_POSTDIV1 >= BF_PLL_POSTDIV2 && BF_PLL_POSTDIV1 <= BF_PLL_POSTDIV_MAX && BF_PLL_POSTDIV2 >= BF_PLL_POSTDIV_MIN,
               "PLL post dividers out of range (POSTDIV1 >= POSTDIV2)");
_Static_assert(BF_PLL_VCO_HZ % (BF_PLL_POSTDIV1 * BF_PLL_POSTDIV2) == 0, "system clock is not an integer division of the VCO");
_Static_assert(BF_SYS_CLK_HZ == 61440000u, "system clock must be 61.44 MHz");
_Static_assert(BF_SYS_CLK_HZ % BF_MCLK_DIV == 0 && BF_MCLK_HZ == 12288000u, "MCLK must be exactly 12.288 MHz");
_Static_assert(BF_SYS_CLK_HZ % (BF_PIO_CLKDIV * BF_PIO_CYCLES_PER_BIT) == 0 && BF_BCK_HZ == 3072000u, "BCK must be exactly 3.072 MHz");
_Static_assert(BF_BCK_HZ % BF_BITS_PER_FRAME == 0 && BF_LRCK_HZ == 48000u, "LRCK must be exactly 48 kHz");
_Static_assert(BF_MCLK_HZ == 256u * BF_LRCK_HZ, "PCM1808 slave mode: SCKI = 256 fs");
_Static_assert(BF_BCK_HZ == 64u * BF_LRCK_HZ, "PCM1808 and PCM5102A: BCK = 64 fs");

#endif
