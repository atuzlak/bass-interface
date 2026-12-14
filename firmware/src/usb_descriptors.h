/*
 * bass-(inter)face · prototype v1 — USB identifiers shared by the descriptors,
 * the audio callbacks and the host-side descriptor test
 *
 * SPDX-License-Identifier: MIT
 */
#ifndef BF_USB_DESCRIPTORS_H
#define BF_USB_DESCRIPTORS_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* VID 0x1209 is pid.codes; 0x0001/0x0002 are its "test only" product IDs.
 * They are fine for a private prototype and must be replaced by an assigned
 * VID/PID before a device leaves the bench (README.md section 6, docs/11_risks.md FW9). */
#define BF_USB_VID                0x1209
#if BF_CAPTURE_2CH_ONLY
#define BF_USB_PID                0x0002      /* a different layout needs a different ID: hosts cache descriptors */
#else
#define BF_USB_PID                0x0001
#endif

/* ---- interfaces ---------------------------------------------------------- */
enum {
  BF_ITF_AUDIO_CONTROL = 0,
  BF_ITF_AUDIO_PLAYBACK,      /* AudioStreaming, host -> device */
  BF_ITF_AUDIO_CAPTURE,       /* AudioStreaming, device -> host */
  BF_ITF_DFU_RT,
  BF_ITF_TOTAL
};

/* ---- endpoints ----------------------------------------------------------- */
#define BF_EP_AUDIO_OUT           0x01        /* isochronous OUT, asynchronous           */
#define BF_EP_AUDIO_FB            0x81        /* isochronous IN, explicit feedback       */
#define BF_EP_AUDIO_IN            0x82        /* isochronous IN, asynchronous            */

/* ---- UAC2 entities ------------------------------------------------------- */
#define BF_ENT_CLOCK              0x10        /* clock source: RP2040 PLL, fixed 48 kHz  */
#define BF_ENT_IT_USB             0x01        /* input terminal, USB streaming (playback)*/
#define BF_ENT_OT_SPEAKER         0x02        /* output terminal, to the Mix pot         */
#define BF_ENT_IT_LINE            0x03        /* input terminal, the four ADC channels   */
#define BF_ENT_OT_USB             0x04        /* output terminal, USB streaming (capture)*/

/* ---- alternate settings of the capture interface ------------------------- */
#if BF_CAPTURE_2CH_ONLY
#define BF_CAPTURE_ALT_2CH        1
#define BF_CAPTURE_ALT_COUNT      2
#else
#define BF_CAPTURE_ALT_4CH        1
#define BF_CAPTURE_ALT_2CH        2
#define BF_CAPTURE_ALT_COUNT      3
#endif

/* ---- strings ------------------------------------------------------------- */
enum {
  BF_STR_LANGID = 0,
  BF_STR_MANUFACTURER,
  BF_STR_PRODUCT,
  BF_STR_SERIAL,
  BF_STR_AUDIO_FUNCTION,
  BF_STR_DFU,
  BF_STR_PLAYBACK,
  BF_STR_CAPTURE,
  BF_STR_CH1,                     /* four consecutive channel names (iChannelNames) */
  BF_STR_CH2,
  BF_STR_CH3,
  BF_STR_CH4,
  BF_STR_COUNT
};

/* Vendor request code used for the Microsoft OS 2.0 descriptor set. */
#define BF_MS_OS_20_VENDOR_CODE   0x01

/* Accessors for tests and callbacks. */
extern const uint8_t bf_desc_device[18];
extern const uint8_t bf_desc_configuration[];        /* feedback endpoint 4 bytes (16.16) */
extern const uint8_t bf_desc_configuration_fb3[];    /* feedback endpoint 3 bytes (10.14) */
extern const size_t bf_desc_configuration_len;
extern const uint8_t bf_desc_bos[];
extern const size_t bf_desc_bos_len;
extern const uint8_t bf_desc_ms_os_20[];
extern const size_t bf_desc_ms_os_20_len;
extern const char *const bf_desc_strings[BF_STR_COUNT];

/* Which feedback format belongs to the configuration descriptor that was
 * last sent to the host (latched in tud_descriptor_configuration_cb). */
bool bf_usb_feedback_is_10_14(void);

/* Provided by main.c (flash unique ID); a stub in the host test. */
const char *bf_usb_serial(void);

#endif
