/*
 * bass-(inter)face · prototype v1 — non-blocking bring-up log on UART0 (test pads TP606 / TP607)
 *
 * SPDX-License-Identifier: MIT
 */
#ifndef BF_LOG_H
#define BF_LOG_H

#include <stdint.h>

/* UART0, 115 200 baud 8N1, FIFO on. The SDK's stdio is not used at all. */
void bf_log_init(void);

/* Format one line into the RAM ring. Never touches the UART and never
 * waits; a line that does not fit is dropped and counted. Main-loop context
 * only (not from interrupt handlers). A trailing "\n" becomes CR LF. */
void bf_log(const char *fmt, ...) __attribute__((format(printf, 1, 2)));

/* Main loop, every pass: move up to BF_LOG_DRAIN_MAX characters into the
 * UART FIFO, only while it has room. Returns at once otherwise. */
void bf_log_task(void);

/* Lines lost because the ring was full. */
uint32_t bf_log_dropped(void);

#endif
