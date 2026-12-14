/*
 * bass-(inter)face · prototype v1 — firmware pin map and audio constants
 *
 * Single source of truth for everything the firmware knows about the board.
 * Pin numbers are RP2040 GPIO numbers and come from the schematic
 * (hardware/usb_audio.kicad_sch, generated from hardware/gen/design.py;
 * docs/04_schematic_notes.md section 8). docs/06_firmware_notes.md section 5
 * lists the nets and reference designators they were checked against.
 *
 * SPDX-License-Identifier: MIT
 */
#ifndef BF_BOARD_H
#define BF_BOARD_H

#define BF_PRODUCT_NAME        "bass-(inter)face"
#define BF_HW_VERSION          "prototype v1"
#define BF_FW_VERSION          "2.0.0"
#define BF_FW_BCD              0x0200      /* bcdDevice */

/* ---- pins --------------------------------------------------------------- */
#define BF_PIN_UART_TX         0           /* test pad TX (TP606), UART0                                  */
#define BF_PIN_UART_RX         1           /* test pad RX (TP607), UART0                                  */
#define BF_PIN_I2S_BCK         10          /* out: 3.072 MHz bit clock  -> R624 33R -> U601, U602, U603   */
#define BF_PIN_I2S_LRCK        11          /* out: 48 kHz word clock    -> R625 33R -> U601, U602, U603   */
#define BF_PIN_I2S_ADC_DO1     12          /* in : U601 PCM1808 DOUT (R612 33R): capture channels 1/2     */
#define BF_PIN_I2S_ADC_DO2     13          /* in : U602 PCM1808 DOUT (R613 33R): capture channels 3/4     */
#define BF_PIN_I2S_DAC_DIN     14          /* out: U603 PCM5102A DIN (R626 33R)                           */
#define BF_PIN_DAC_XSMT        15          /* out: U603 PCM5102A XSMT through R616 1k; high = un-muted    */
#define BF_PIN_MCLK            21          /* out: 12.288 MHz (clock output GPOUT0) -> R623 33R -> U601, U602 SCKI */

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
 * layout; built as bass-interface-...-2in2out.uf2. */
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

/* Level reference (docs/04_schematic_notes.md section 8, hardware/gen/design.py):
 *   capture 1 (BASS), 3, 4 (MIX_L, MIX_R): 0 dBFS = 2.345 V RMS (+9.6 dBu) at the analog node
 *   capture 2 (BUF_OUT, before pad and Gain): 0 dBFS = 4.17 V RMS (+14.6 dBu)
 *   playback: 0 dBFS = 2.1 V RMS at the DAC output
 * The firmware applies no gain, no digital volume and no mixing. */

#endif
