/*
 * bass-(inter)face · prototype v1 — firmware pin map and audio constants
 *
 * Single source of truth for everything the firmware knows about the board.
 * Pin numbers are RP2040 GPIO numbers and come from the schematic
 * (docs/04_schematic_notes.md §8 and §13, hardware/gen/design.py).
 *
 * SPDX-License-Identifier: MIT
 */
#ifndef BF_BOARD_H
#define BF_BOARD_H

#define BF_PRODUCT_NAME        "bass-(inter)face"
#define BF_HW_VERSION          "prototype v1"
#define BF_FW_VERSION          "1.0.0"
#define BF_FW_BCD              0x0100      /* bcdDevice */

/* ---- pins --------------------------------------------------------------- */
#define BF_PIN_UART_TX         0           /* test pad TX  (UART0)                         */
#define BF_PIN_UART_RX         1           /* test pad RX  (UART0)                         */
#define BF_PIN_I2C_SDA         4           /* I2C0 SDA  -> PCM1865                         */
#define BF_PIN_I2C_SCL         5           /* I2C0 SCL  -> PCM1865                         */
#define BF_PIN_I2S_BCK         10          /* in : 3.072 MHz bit clock from the PCM1865    */
#define BF_PIN_I2S_LRCK        11          /* in : 48 kHz word clock from the PCM1865      */
#define BF_PIN_I2S_ADC_DO1     12          /* in : PCM1865 DOUT   (capture channels 1/2)   */
#define BF_PIN_I2S_ADC_DO2     13          /* in : PCM1865 DOUT2  (capture channels 3/4)   */
#define BF_PIN_I2S_DAC_DIN     14          /* out: PCM5102A DIN (33 Ohm in series)         */
#define BF_PIN_DAC_XSMT        15          /* out: PCM5102A soft un-mute (high = playing)  */
#define BF_PIN_ADC_INT         16          /* in : PCM1865 interrupt (not used)            */

/* ---- PCM1865 ------------------------------------------------------------ */
#define BF_I2C_BAUD            100000u     /* standard mode; bus has one device            */
#define BF_PCM1865_ADDR        0x4A        /* AD pin = GND                                 */

/* ---- audio format (fixed; assumption A01) ------------------------------- */
#define BF_SAMPLE_RATE         48000u
#define BF_FRAMES_PER_MS       48u
#define BF_BYTES_PER_SAMPLE    3u          /* 24-bit samples in 3-byte subslots            */
#define BF_BITS_PER_SAMPLE     24u
#define BF_CH_PLAYBACK         2u
#define BF_CH_CAPTURE          4u          /* 1 bass, 2 bass pre-gain, 3/4 loopback L/R    */
#define BF_CH_CAPTURE_ALT2     2u          /* fallback alternate setting                   */

/* ---- build variants ------------------------------------------------------ */
/* 1: describe only a 2-channel capture device (no 4-channel alternate
 * setting at all). Fallback firmware for hosts that reject the 4-channel
 * layout (risk A1); built as bass-interface-...-2in2out.uf2. */
#ifndef BF_CAPTURE_2CH_ONLY
#define BF_CAPTURE_2CH_ONLY    0
#endif
/* Which two ADC channels the 2-channel capture format carries:
 * 0 = channels 1/2 (bass, bass pre-gain), 2 = channels 3/4 (loopback L/R). */
#ifndef BF_ALT2_FIRST_CHANNEL
#define BF_ALT2_FIRST_CHANNEL  0
#endif

/* Format of the explicit feedback endpoint (see usb_descriptors.c):
 * AUTO guesses the host: macOS gets 10.14 in 3 bytes, all others 16.16 in 4 bytes.
 * The two FORCE values are the way out if the guess is wrong on the bench. */
#define BF_FEEDBACK_AUTO         0
#define BF_FEEDBACK_FORCE_16_16  1
#define BF_FEEDBACK_FORCE_10_14  2
#ifndef BF_FEEDBACK_FORMAT
#define BF_FEEDBACK_FORMAT     BF_FEEDBACK_AUTO
#endif

/* Level reference (docs/04_schematic_notes.md §13): 0 dBFS = +10.0 dBu
 * (2.453 V RMS at the BASS node) on all four capture channels. The firmware
 * applies no gain: PGA 0 dB, no digital volume, no mixing. */

#endif
