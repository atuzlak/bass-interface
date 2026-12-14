/*
 * bass-(inter)face · prototype v1 — non-blocking bring-up log on UART0
 *
 * See log_core.h for why this exists. No formatted output goes to a blocking
 * UART anywhere in the firmware: the SDK's stdio drivers are switched off in
 * CMakeLists.txt and build.sh refuses an image that contains them.
 *
 * SPDX-License-Identifier: MIT
 */
#include "log.h"

#include <stdarg.h>
#include <stdio.h>

#include "hardware/gpio.h"
#include "hardware/uart.h"

#include "board.h"
#include "log_core.h"

#define BF_UART       uart0
#define BF_UART_BAUD  115200u

static bf_log_ring_t ring;

void bf_log_init(void) {
  uart_init(BF_UART, BF_UART_BAUD);            /* 8N1, FIFOs enabled */
  gpio_set_function(BF_PIN_UART_TX, GPIO_FUNC_UART);
  gpio_set_function(BF_PIN_UART_RX, GPIO_FUNC_UART);
  gpio_pull_up(BF_PIN_UART_RX);                /* test pad, normally open */
}

void bf_log(const char *fmt, ...) {
  char line[BF_LOG_LINE_MAX];
  va_list ap;
  va_start(ap, fmt);
  int n = vsnprintf(line, sizeof(line) - 1u, fmt, ap);
  va_end(ap);
  if (n <= 0) {
    return;
  }
  if ((unsigned) n > sizeof(line) - 2u) {
    n = (int) sizeof(line) - 2;                /* truncated */
  }
  if (line[n - 1] == '\n') {                   /* "\n" -> CR LF */
    line[n - 1] = '\r';
    line[n++] = '\n';
  }
  bf_log_put(&ring, line, (uint32_t) n);
}

void bf_log_task(void) {
  uint8_t c;
  for (unsigned i = 0; i < BF_LOG_DRAIN_MAX; i++) {
    if (!uart_is_writable(BF_UART) || !bf_log_peek(&ring, &c)) {
      return;
    }
    uart_get_hw(BF_UART)->dr = c;              /* FIFO has room: a plain register write */
    bf_log_pop(&ring);
  }
}

uint32_t bf_log_dropped(void) {
  return ring.dropped_lines;
}
