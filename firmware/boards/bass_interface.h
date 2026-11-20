/*
 * bass-(inter)face · prototype v1 — pico-sdk board definition
 *
 * RP2040 (U605) + W25Q16JV 2 MB QSPI flash + 12 MHz crystal.
 * Pin assignment: docs/04_schematic_notes.md §8 / §13 and hardware/gen/design.py.
 *
 * SPDX-License-Identifier: BSD-3-Clause
 */

// pico_cmake_set PICO_PLATFORM=rp2040

#ifndef _BOARDS_BASS_INTERFACE_H
#define _BOARDS_BASS_INTERFACE_H

pico_board_cmake_set(PICO_PLATFORM, rp2040)

#define BASS_INTERFACE_PROTOTYPE_V1

// --- UART0 on the test pads TX / RX (bring-up log, 115200 8N1) ---
#ifndef PICO_DEFAULT_UART
#define PICO_DEFAULT_UART 0
#endif
#ifndef PICO_DEFAULT_UART_TX_PIN
#define PICO_DEFAULT_UART_TX_PIN 0
#endif
#ifndef PICO_DEFAULT_UART_RX_PIN
#define PICO_DEFAULT_UART_RX_PIN 1
#endif

// --- I2C0 to the PCM1865 (2.2 kOhm pull-ups on the board) ---
#ifndef PICO_DEFAULT_I2C
#define PICO_DEFAULT_I2C 0
#endif
#ifndef PICO_DEFAULT_I2C_SDA_PIN
#define PICO_DEFAULT_I2C_SDA_PIN 4
#endif
#ifndef PICO_DEFAULT_I2C_SCL_PIN
#define PICO_DEFAULT_I2C_SCL_PIN 5
#endif

// --- Flash ---
// The most conservative second-stage boot loader: plain 03h serial read.
// It works with every SPI NOR flash and does not depend on the QE bit of the
// fitted W25Q16JV variant. Speed does not matter because the firmware is
// built as "copy_to_ram" (see CMakeLists.txt): nothing executes from flash
// after start-up.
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
