/*
 * bass-(inter)face · prototype v1 — TinyUSB configuration
 *
 * Full-speed device: USB Audio Class 2.0 (2 playback / 4 capture channels,
 * 24 bit, 48 kHz, asynchronous with explicit feedback) + DFU runtime.
 *
 * SPDX-License-Identifier: MIT
 */
#ifndef TUSB_CONFIG_H_
#define TUSB_CONFIG_H_

#ifdef __cplusplus
extern "C" {
#endif

#include "board.h"

/* CFG_TUSB_MCU and CFG_TUSB_OS are set by the pico-sdk (tinyusb_device). The
 * host-side descriptor test compiles this file without the SDK. */
#ifndef CFG_TUSB_MCU
#define CFG_TUSB_MCU              OPT_MCU_NONE
#endif
#ifndef CFG_TUSB_OS
#define CFG_TUSB_OS               OPT_OS_NONE
#endif
#ifndef CFG_TUSB_DEBUG
#define CFG_TUSB_DEBUG            0
#endif

#define CFG_TUD_ENABLED           1
#define CFG_TUD_MAX_SPEED         OPT_MODE_FULL_SPEED
#define CFG_TUSB_RHPORT0_MODE     (OPT_MODE_DEVICE | OPT_MODE_FULL_SPEED)

#ifndef CFG_TUSB_MEM_SECTION
#define CFG_TUSB_MEM_SECTION
#endif
#ifndef CFG_TUSB_MEM_ALIGN
#define CFG_TUSB_MEM_ALIGN        __attribute__((aligned(4)))
#endif

#define CFG_TUD_ENDPOINT0_SIZE    64

/* ---- classes ------------------------------------------------------------- */
#define CFG_TUD_AUDIO             1
#define CFG_TUD_DFU_RUNTIME       1
#define CFG_TUD_CDC               0
#define CFG_TUD_MSC               0
#define CFG_TUD_HID               0
#define CFG_TUD_MIDI              0
#define CFG_TUD_VENDOR            0

/* ---- audio class driver -------------------------------------------------- */
#define CFG_TUD_AUDIO_ENABLE_EP_OUT        1
#define CFG_TUD_AUDIO_ENABLE_EP_IN         1
#define CFG_TUD_AUDIO_ENABLE_FEEDBACK_EP   1
#define CFG_TUD_AUDIO_ENABLE_INTERRUPT_EP  0

/* Capture packets are sized by the firmware itself (audio.c, 47/48/49 frames
 * from the ADC ring fill level). TinyUSB's own IN flow control needs the
 * host to SET the sample rate, which never happens with a fixed clock. */
#define CFG_TUD_AUDIO_EP_IN_FLOW_CONTROL   0

/* wMaxPacketSize: one sample frame more than nominal (asynchronous). */
#define BF_EP_SIZE(_channels)     (((BF_SAMPLE_RATE / 1000u) + 1u) * BF_BYTES_PER_SAMPLE * (_channels))
#define BF_EP_OUT_SIZE            BF_EP_SIZE(BF_CH_PLAYBACK)        /* 294 */
#define BF_EP_IN_SIZE             BF_EP_SIZE(BF_CH_CAPTURE)         /* 588 */
#define BF_EP_IN_SIZE_ALT2        BF_EP_SIZE(BF_CH_CAPTURE_ALT2)    /* 294 */
#define BF_EP_FB_SIZE_16_16       4u          /* Windows, Linux, unknown hosts            */
#define BF_EP_FB_SIZE_10_14       3u          /* macOS (USB 2.0 5.12.4.2, full speed)     */

#define CFG_TUD_AUDIO_FUNC_1_EP_OUT_SZ_MAX      BF_EP_OUT_SIZE
#define CFG_TUD_AUDIO_FUNC_1_EP_IN_SZ_MAX       BF_EP_IN_SIZE

/* Playback elastic buffer: room for 12 ms, regulated to 3 ms by the feedback
 * endpoint (see audio_core.h, BF_PB_FIFO_BYTES must match). */
#define CFG_TUD_AUDIO_FUNC_1_EP_OUT_SW_BUF_SZ   3456
/* Capture: holds exactly the next packet. */
#define CFG_TUD_AUDIO_FUNC_1_EP_IN_SW_BUF_SZ    (2 * BF_EP_IN_SIZE)

#ifdef __cplusplus
}
#endif

#endif
