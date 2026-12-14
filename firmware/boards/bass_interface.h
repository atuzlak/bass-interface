/*
 * bass-(inter)face · prototype v1 — pico-sdk board definition
 *
 * RP2040 (U604) + Puya P25Q16SH 2 MB QSPI flash (U605) + 12 MHz crystal (Y601).
 * Pin assignment: hardware/usb_audio.kicad_sch (generated from hardware/gen/design.py),
 * docs/04_schematic_notes.md section 8.
 *
 * SPDX-License-Identifier: BSD-3-Clause
 */

// pico_cmake_set PICO_PLATFORM=rp2040

#ifndef _BOARDS_BASS_INTERFACE_H
#define _BOARDS_BASS_INTERFACE_H

pico_board_cmake_set(PICO_PLATFORM, rp2040)

#define BASS_INTERFACE_PROTOTYPE_V1

// --- UART0 on the test pads TX (TP606) / RX (TP607): bring-up log, 115200 8N1 ---
#ifndef PICO_DEFAULT_UART
#define PICO_DEFAULT_UART 0
#endif
#ifndef PICO_DEFAULT_UART_TX_PIN
#define PICO_DEFAULT_UART_TX_PIN 0
#endif
#ifndef PICO_DEFAULT_UART_RX_PIN
#define PICO_DEFAULT_UART_RX_PIN 1
#endif

// --- System clock: 61.44 MHz = 5 x 12.288 MHz, straight from the SDK's clock set-up ---
// 12 MHz crystal x 128 = 1536 MHz (VCO), / 5 / 5 = 61.44 MHz. The SDK's
// runtime_init_clocks() programs the system PLL with these values before
// main() runs, so the clock never changes afterwards. The same numbers are
// in src/clock_plan.h, which checks them at compile time and in a host test.
// (pico-sdk/src/rp2_common/hardware_clocks/scripts/vcocalc.py 61.44 gives
// exactly this setting.)
#ifndef SYS_CLK_HZ
#define SYS_CLK_HZ 61440000
#endif
#ifndef PLL_SYS_REFDIV
#define PLL_SYS_REFDIV 1
#endif
#ifndef PLL_SYS_VCO_FREQ_HZ
#define PLL_SYS_VCO_FREQ_HZ 1536000000
#endif
#ifndef PLL_SYS_POSTDIV1
#define PLL_SYS_POSTDIV1 5
#endif
#ifndef PLL_SYS_POSTDIV2
#define PLL_SYS_POSTDIV2 5
#endif

// --- Flash ---
// The most conservative second-stage boot loader: plain 03h serial read.
// It works with every SPI NOR flash, including the Puya P25Q16SH fitted here,
// and does not depend on a quad-enable bit. Speed does not matter because
// the firmware is built as "copy_to_ram" (see CMakeLists.txt): nothing
// executes from flash after start-up.
#define PICO_BOOT_STAGE2_CHOOSE_GENERIC_03H 1

#ifndef PICO_FLASH_SPI_CLKDIV
#define PICO_FLASH_SPI_CLKDIV 4
#endif

pico_board_cmake_set_default(PICO_FLASH_SIZE_BYTES, (2 * 1024 * 1024))
#ifndef PICO_FLASH_SIZE_BYTES
#define PICO_FLASH_SIZE_BYTES (2 * 1024 * 1024)
#endif

// Give the 12 MHz crystal more time to start than the Pico default
// (custom board, crystal with 1 kOhm series resistor).
#ifndef PICO_XOSC_STARTUP_DELAY_MULTIPLIER
#define PICO_XOSC_STARTUP_DELAY_MULTIPLIER 64
#endif

// All RP2040 on this board are B2 silicon.
#ifndef PICO_RP2040_B0_SUPPORTED
#define PICO_RP2040_B0_SUPPORTED 0
#endif

#endif
