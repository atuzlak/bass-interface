/*
 * bass-(inter)face · prototype v1 — log ring (hardware-independent part)
 *
 * The bring-up log goes to UART0 on the test pads. No log call may ever wait
 * for the UART: the main loop feeds the DAC ring only BF_PB_LEAD frames
 * (3 ms) ahead, and one 93-character line at 115 200 baud takes 5 ms longer
 * than the 32-character UART FIFO absorbs (review finding B-1 of the firmware
 * phase). So a log line is formatted into this RAM ring, which never blocks
 * (a line that does not fit is dropped whole and counted), and the main loop
 * moves at most BF_LOG_DRAIN_MAX characters per pass into the UART FIFO, and
 * only while the FIFO has room.
 *
 * Pure C without SDK dependencies: compiled into the firmware (log.c) and
 * into tests/test_log.c.
 *
 * SPDX-License-Identifier: MIT
 */
#ifndef BF_LOG_CORE_H
#define BF_LOG_CORE_H

#include <stdbool.h>
#include <stdint.h>

#define BF_LOG_RING_BYTES     2048u               /* power of two; the start-up lines and a burst of events fit */
#define BF_LOG_RING_MASK      (BF_LOG_RING_BYTES - 1u)
#define BF_LOG_LINE_MAX       192u                /* longest formatted line, including CR LF                   */
#define BF_LOG_DRAIN_MAX      32u                 /* characters per main-loop pass = depth of the UART FIFO    */

/* Time one log call may take away from the main loop (formatting one line
 * into the ring; no UART access). Estimated at about 0.2 ms for the longest
 * line; the budget is what the playback path is tested against
 * (tests/test_log.c) and what the bench has to confirm with the "loop max"
 * figure of the statistics line. */
#define BF_LOG_PAUSE_BUDGET_US  500u

typedef struct {
  uint8_t  buf[BF_LOG_RING_BYTES];
  uint32_t wr, rd;            /* free-running; index = value & mask */
  uint32_t dropped_lines;
} bf_log_ring_t;

static inline uint32_t bf_log_used(const bf_log_ring_t *r) {
  return r->wr - r->rd;
}

static inline uint32_t bf_log_free(const bf_log_ring_t *r) {
  return BF_LOG_RING_BYTES - bf_log_used(r);
}

/* Append a whole line (len bytes) or nothing. Never waits. */
static inline bool bf_log_put(bf_log_ring_t *r, const char *s, uint32_t len) {
  if (len > bf_log_free(r)) {
    r->dropped_lines++;
    return false;
  }
  for (uint32_t i = 0; i < len; i++) {
    r->buf[(r->wr + i) & BF_LOG_RING_MASK] = (uint8_t) s[i];
  }
  r->wr += len;
  return true;
}

/* Next character to send, without removing it. */
static inline bool bf_log_peek(const bf_log_ring_t *r, uint8_t *c) {
  if (r->wr == r->rd) {
    return false;
  }
  *c = r->buf[r->rd & BF_LOG_RING_MASK];
  return true;
}

static inline void bf_log_pop(bf_log_ring_t *r) {
  r->rd++;
}

#endif
