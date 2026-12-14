/*
 * bass-(inter)face · prototype v1 — host test of the log ring and of the
 * main-loop pause that logging may cause (review finding B-1)
 *
 * 1. src/log_core.h: the ring never blocks, keeps lines whole and in order,
 *    drops and counts what does not fit.
 * 2. The drain rule of log.c against a model of the UART (32-character FIFO,
 *    115 200 baud): a main-loop pass never waits and never moves more than
 *    BF_LOG_DRAIN_MAX characters, and the longest line still arrives complete.
 * 3. The playback path of src/audio_core.h (bf_playback_frames_due) with a
 *    main loop that is paused by a log call every 10 s:
 *      - a pause of 5.2 ms (what the blocking UART line of the first firmware
 *        version took) makes the DAC overtake the write position every time:
 *        this is the defect, and the test must see it
 *      - a pause of BF_LOG_PAUSE_BUDGET_US (the budget of one log call now)
 *        never does
 *      - the longest pause without a restart is measured and must be at least
 *        four times the budget
 *
 * The budget itself is an estimate of the formatting time on the RP2040; the
 * firmware reports the longest main-loop pass it has seen ("loop max") so
 * that the first unit can confirm it. This test bounds what the playback
 * path tolerates, not what the hardware does.
 *
 * SPDX-License-Identifier: MIT
 */
#include <stdio.h>
#include <string.h>

#include "audio_core.h"
#include "log_core.h"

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

static bf_log_ring_t ring;

static void test_ring(void) {
  memset(&ring, 0, sizeof(ring));
  uint8_t c = 0;
  CHECK(!bf_log_peek(&ring, &c), "empty ring has nothing to send");
  CHECK(bf_log_put(&ring, "abc\r\n", 5) && bf_log_used(&ring) == 5, "put");
  CHECK(bf_log_peek(&ring, &c) && c == 'a', "peek does not remove");
  CHECK(bf_log_peek(&ring, &c) && c == 'a', "peek twice");
  bf_log_pop(&ring);
  CHECK(bf_log_peek(&ring, &c) && c == 'b' && bf_log_used(&ring) == 4, "pop");

  /* fill up with whole lines across the wrap, read back in order */
  memset(&ring, 0, sizeof(ring));
  ring.wr = ring.rd = 0xFFFFFF00u;                 /* indices are free-running: start just before the 32-bit wrap */
  char line[64];
  unsigned put = 0;
  for (;;) {
    int n = snprintf(line, sizeof(line), "line %04u of the fill test\r\n", put);
    if (!bf_log_put(&ring, line, (uint32_t) n)) break;
    put++;
  }
  CHECK(put == BF_LOG_RING_BYTES / 28u, "ring takes %u lines of 28 bytes (got %u)", BF_LOG_RING_BYTES / 28u, put);
  CHECK(ring.dropped_lines == 1, "the line that did not fit is dropped whole and counted");
  CHECK(bf_log_used(&ring) == put * 28u && bf_log_free(&ring) < 28u, "nothing partial was stored");
  CHECK(!bf_log_put(&ring, line, BF_LOG_RING_BYTES + 1u) && ring.dropped_lines == 2, "oversized line is refused");
  for (unsigned k = 0; k < put; k++) {
    char want[64], got[64];
    int n = snprintf(want, sizeof(want), "line %04u of the fill test\r\n", k);
    for (int i = 0; i < n; i++) {
      CHECK(bf_log_peek(&ring, &c), "data present");
      got[i] = (char) c;
      bf_log_pop(&ring);
    }
    if (memcmp(want, got, (size_t) n) != 0) {
      CHECK(0, "line %u comes back intact and in order", k);
      break;
    }
  }
  CHECK(bf_log_used(&ring) == 0, "ring empty after reading everything");
  CHECK(BF_LOG_LINE_MAX <= BF_LOG_RING_BYTES / 4u, "several longest lines fit the ring");
}

/* ---- 2. drain rule against a UART model ------------------------------------ */

#define UART_FIFO_DEPTH  32u
#define UART_CHAR_US     (1e6 * 10.0 / 115200.0)   /* 8N1: 86.8 us per character */

typedef struct {
  double   t_us;            /* model time                                         */
  double   next_out_us;     /* when the character in the shifter is finished      */
  unsigned fifo;            /* characters waiting in the FIFO (including shifter) */
  char     out[4096];
  unsigned n_out;
  char     pending[UART_FIFO_DEPTH + 1];
} uart_model_t;

static void uart_advance(uart_model_t *u, double t_us) {
  while (u->fifo > 0 && u->next_out_us <= t_us) {
    u->out[u->n_out++] = u->pending[0];
    memmove(u->pending, u->pending + 1, UART_FIFO_DEPTH);
    u->fifo--;
    u->next_out_us += UART_CHAR_US;
  }
  u->t_us = t_us;
}

/* The loop of bf_log_task() in log.c, with the model's "is writable". Returns the characters moved. */
static unsigned log_task_model(uart_model_t *u) {
  uint8_t c;
  unsigned moved = 0;
  for (unsigned i = 0; i < BF_LOG_DRAIN_MAX; i++) {
    if (u->fifo >= UART_FIFO_DEPTH || !bf_log_peek(&ring, &c)) {
      break;                                       /* never waits */
    }
    if (u->fifo == 0) u->next_out_us = u->t_us + UART_CHAR_US;
    u->pending[u->fifo++] = (char) c;
    bf_log_pop(&ring);
    moved++;
  }
  return moved;
}

static void test_drain(void) {
  memset(&ring, 0, sizeof(ring));
  static uart_model_t u;
  memset(&u, 0, sizeof(u));

  /* the statistics line with every counter at its largest value, as main.c formats it */
  char line[BF_LOG_LINE_MAX + 64];
  int n = snprintf(line, sizeof(line),
                   "audio: pb under=%lu restart=%lu cap resync=%lu short=%lu stall=%lu i2s relock=%lu restart=%lu loop max=%lu us log drop=%lu\r\n",
                   4294967295ul, 4294967295ul, 4294967295ul, 4294967295ul, 4294967295ul, 4294967295ul, 4294967295ul,
                   4294967295ul, 4294967295ul);
  CHECK(n > 0 && (unsigned) n <= BF_LOG_LINE_MAX, "longest statistics line (%d characters) fits BF_LOG_LINE_MAX", n);
  CHECK(bf_log_put(&ring, line, (uint32_t) n), "line stored");

  unsigned max_moved = 0, passes = 0;
  const double pass_us = 100.0;                    /* main-loop period */
  while (bf_log_used(&ring) > 0 || u.fifo > 0) {
    uart_advance(&u, u.t_us + pass_us);
    unsigned moved = log_task_model(&u);
    if (moved > max_moved) max_moved = moved;
    CHECK(u.fifo <= UART_FIFO_DEPTH, "FIFO never overfilled");
    if (++passes > 100000) {
      CHECK(0, "line never drained");
      break;
    }
  }
  CHECK(max_moved <= BF_LOG_DRAIN_MAX, "at most %u characters per pass (saw %u)", BF_LOG_DRAIN_MAX, max_moved);
  CHECK(u.n_out == (unsigned) n && memcmp(u.out, line, (size_t) n) == 0, "the line arrives complete and in order");
  printf("  log: longest line %d characters, on the wire after %.1f ms, at most %u characters per main-loop pass, no pass waits\n",
         n, u.t_us / 1000.0, max_moved);
}

/* ---- 3. playback path with a main loop paused by logging -------------------- */

/* Main loop every loop_us; every 10 s one pass is longer by pause_us. Returns the number of
 * passes in which the DAC had overtaken the write position (bf_playback_frames_due: restart). */
static unsigned playback_restarts(double loop_us, double pause_us, double seconds) {
  uint32_t w = BF_PB_LEAD;                         /* write position, frames (ring) */
  unsigned restarts = 0;
  bool restart;
  double t_us = 0, next_log_us = 10e6;
  while (t_us < seconds * 1e6) {
    t_us += loop_us;
    if (t_us >= next_log_us) {
      t_us += pause_us;                            /* the log call of this pass */
      next_log_us += 10e6;
    }
    const uint64_t dac_total = (uint64_t) (48000.0 * t_us * 1e-6);
    const uint32_t dac = (uint32_t) dac_total & BF_RING_FRAME_MASK;
    const uint32_t due = bf_playback_frames_due(dac, w, &restart);
    if (restart) {
      restarts++;
      w = dac;
    }
    w = (w + due) & BF_RING_FRAME_MASK;
  }
  return restarts;
}

static void test_playback_pause(void) {
  const double lead_ms = 1000.0 * BF_PB_LEAD / 48000.0;
  const double loops_us[] = {50.0, 200.0, 500.0};  /* main-loop period: idle, typical with USB work, pessimistic */

  for (unsigned k = 0; k < sizeof(loops_us) / sizeof(loops_us[0]); k++) {
    const double loop_us = loops_us[k];
    /* the defect: 93-character line through a blocking UART = (93 - 33) x 86.8 us = 5.2 ms */
    unsigned bad = playback_restarts(loop_us, 5200.0, 125.0);
    CHECK(bad == 12, "model reproduces B-1: a 5.2 ms pause every 10 s gives 12 restarts in 125 s (got %u, loop %.0f us)", bad, loop_us);
    /* now: one log call costs at most the budget */
    unsigned good = playback_restarts(loop_us, (double) BF_LOG_PAUSE_BUDGET_US, 125.0);
    CHECK(good == 0, "no restart with the log budget of %u us (got %u, loop %.0f us)", BF_LOG_PAUSE_BUDGET_US, good, loop_us);

    /* longest pause the playback path tolerates */
    double max_ok_us = 0;
    for (double p = 100.0; p <= 6000.0; p += 50.0) {
      if (playback_restarts(loop_us, p, 35.0) != 0) break;
      max_ok_us = p;
    }
    printf("  playback: lead %.1f ms, main loop %.2f ms: no restart for a pause up to %.2f ms; log budget %.2f ms = %.0f %% of that\n",
           lead_ms, loop_us / 1000.0, max_ok_us / 1000.0, BF_LOG_PAUSE_BUDGET_US / 1000.0, 100.0 * BF_LOG_PAUSE_BUDGET_US / max_ok_us);
    CHECK(max_ok_us + loop_us >= lead_ms * 1000.0 - 100.0 && max_ok_us + loop_us <= lead_ms * 1000.0 + 50.0,
          "the tolerated pause plus the loop period equals the lead (%.0f + %.0f us vs %.0f us)", max_ok_us, loop_us, lead_ms * 1000.0);
    CHECK(max_ok_us >= 4.0 * BF_LOG_PAUSE_BUDGET_US, "tolerated pause %.0f us is at least 4 x the log budget", max_ok_us);
  }
}

int main(void) {
  test_ring();
  test_drain();
  test_playback_pause();
  if (failures) {
    printf("test_log: %d FAILED\n", failures);
    return 1;
  }
  printf("test_log: all checks passed\n");
  return 0;
}
