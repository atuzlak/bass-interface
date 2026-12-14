/*
 * bass-(inter)face · prototype v1 — host test of src/clock_plan.h
 *
 * Recomputes the audio clock tree from the crystal frequency with integer
 * arithmetic that does not use the macros' own results, checks it against
 * the RP2040 PLL limits and the converter requirements, and searches all
 * legal PLL settings (reference dividers 1 and 2) to show that the chosen one
 * has the highest VCO and reference frequency among those that give exactly
 * 61.44 MHz.
 *
 * It checks numbers, not silicon: that the PLL locks and what its jitter is
 * are bench items (README.md section 9).
 *
 * SPDX-License-Identifier: MIT
 */
#include <stdint.h>
#include <stdio.h>

#include "clock_plan.h"

static int failures;
#define CHECK(cond, ...)                                  \
  do {                                                    \
    if (!(cond)) {                                        \
      failures++;                                         \
      printf("FAIL %s:%d: ", __FILE__, __LINE__);         \
      printf(__VA_ARGS__);                                \
      printf("\n");                                       \
    }                                                     \
  } while (0)

int main(void) {
  /* independent recomputation */
  const uint64_t xosc = 12000000ull;
  const uint64_t vco = xosc * 128ull;
  const uint64_t sys = vco / 25ull;
  CHECK(vco == 1536000000ull && vco % 25ull == 0, "VCO");
  CHECK(sys == 61440000ull, "clk_sys");
  CHECK(sys % 5ull == 0 && sys / 5ull == 12288000ull, "MCLK = clk_sys / 5");
  CHECK(sys % 20ull == 0 && sys / 20ull == 3072000ull, "BCK = clk_sys / 20");
  CHECK((sys / 20ull) % 64ull == 0 && sys / 20ull / 64ull == 48000ull, "LRCK = BCK / 64");
  CHECK(sys == 1280ull * 48000ull, "1280 system clocks per sample");

  /* the macros the firmware uses */
  CHECK(BF_XOSC_HZ == xosc && BF_PLL_VCO_HZ == vco && BF_SYS_CLK_HZ == sys, "clock_plan.h PLL values");
  CHECK(BF_MCLK_HZ == 12288000u && BF_BCK_HZ == 3072000u && BF_LRCK_HZ == 48000u, "clock_plan.h converter clocks");
  CHECK(BF_MCLK_HZ == 256u * BF_LRCK_HZ, "PCM1808 slave mode needs 256, 384 or 512 fs; 256 fs chosen");
  CHECK(BF_BCK_HZ == 64u * BF_LRCK_HZ, "64 bit clocks per frame (PCM1808 slave: 64 or 48; PCM5102A PLL mode: 64)");
  CHECK(BF_PIO_CLKDIV * BF_PIO_CYCLES_PER_BIT * BF_BITS_PER_FRAME == 1280u, "PIO divider chain");

  /* PCM1808 (SLES177B, 6.6): BCK high and low >= 1.5 SCKI periods; SCKI 2.048 ... 49.152 MHz */
  const double t_scki_ns = 1e9 / BF_MCLK_HZ, t_bck_half_ns = 0.5e9 / BF_BCK_HZ;
  CHECK(t_bck_half_ns >= 1.5 * t_scki_ns, "BCK pulse %.1f ns >= 1.5 x SCKI period %.1f ns", t_bck_half_ns, t_scki_ns);
  CHECK(BF_MCLK_HZ >= 2048000u && BF_MCLK_HZ <= 49152000u, "SCKI within the PCM1808 range");
  /* PCM5102A (SLAS859, PLL from BCK, SCK grounded): BCK = 64 fs at 48 kHz is a supported ratio; BCK >= 1 MHz */
  CHECK(BF_BCK_HZ >= 1000000u, "BCK fast enough for the PCM5102A PLL");

  /* Search every legal RP2040 PLL setting for a 12 MHz crystal: every
   * reference divider that leaves a reference of at least 5 MHz (1 and 2),
   * every feedback divider, every post-divider pair. Preference among the
   * exact ones: highest VCO frequency, then highest reference (phase
   * detector) frequency, which is the RP2040 datasheet's advice for low jitter. */
  unsigned n_exact = 0, n_exact_ref1 = 0;
  uint64_t best_vco = 0, best_ref = 0;
  unsigned best_rd = 0, best_fb = 0, best_p1 = 0, best_p2 = 0;
  for (unsigned rd = 1; rd <= 63; rd++) {
    if (xosc % rd != 0 || xosc / rd < BF_PLL_REF_MIN_HZ) continue;
    const uint64_t ref = xosc / rd;
    for (unsigned fb = BF_PLL_FBDIV_MIN; fb <= BF_PLL_FBDIV_MAX; fb++) {
      const uint64_t v = ref * fb;
      if (v < BF_PLL_VCO_MIN_HZ || v > BF_PLL_VCO_MAX_HZ) continue;
      for (unsigned p1 = 1; p1 <= 7; p1++) {
        for (unsigned p2 = 1; p2 <= p1; p2++) {
          if (v % (p1 * p2) == 0 && v / (p1 * p2) == 61440000ull) {
            n_exact++;
            if (rd == 1) n_exact_ref1++;
            if (v > best_vco || (v == best_vco && ref > best_ref)) {
              best_vco = v; best_ref = ref; best_rd = rd; best_fb = fb; best_p1 = p1; best_p2 = p2;
            }
          }
        }
      }
    }
  }
  CHECK(n_exact >= 1, "at least one exact PLL setting for 61.44 MHz");
  CHECK(n_exact_ref1 == 1, "exactly one exact setting with reference divider 1 (found %u)", n_exact_ref1);
  CHECK(best_rd == BF_PLL_REFDIV && best_fb == BF_PLL_FBDIV && best_p1 == BF_PLL_POSTDIV1 && best_p2 == BF_PLL_POSTDIV2,
        "the chosen setting is the exact one with the highest VCO and reference frequency (found %u / %u / %u / %u)",
        best_rd, best_fb, best_p1, best_p2);

  printf("  crystal %u Hz x %u = VCO %u Hz, / %u / %u = clk_sys %u Hz (%u exact PLL setting%s for 61.44 MHz, %u with reference divider 1)\n",
         BF_XOSC_HZ, BF_PLL_FBDIV, BF_PLL_VCO_HZ, BF_PLL_POSTDIV1, BF_PLL_POSTDIV2, BF_SYS_CLK_HZ, n_exact, n_exact == 1 ? "" : "s",
         n_exact_ref1);
  printf("  MCLK = clk_sys / %u = %u Hz (256 fs), BCK = clk_sys / %u = %u Hz (64 fs), LRCK = %u Hz: all integer dividers\n",
         BF_MCLK_DIV, BF_MCLK_HZ, BF_PIO_CLKDIV * BF_PIO_CYCLES_PER_BIT, BF_BCK_HZ, BF_LRCK_HZ);

  if (failures) {
    printf("test_clock_plan: %d FAILED\n", failures);
    return 1;
  }
  printf("test_clock_plan: all checks passed\n");
  return 0;
}
