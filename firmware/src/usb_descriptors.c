/*
 * bass-(inter)face · prototype v1 — USB descriptors
 *
 * Composite full-speed device:
 *   interface 0  AudioControl   (UAC2)   clock source + four terminals, no units
 *   interface 1  AudioStreaming (UAC2)   playback  2 ch, 24 bit, 48 kHz, asynchronous + explicit feedback
 *                                        (feedback endpoint 4 bytes / 16.16, or 3 bytes / 10.14 for macOS)
 *   interface 2  AudioStreaming (UAC2)   capture   alt 1: 4 ch, alt 2: 2 ch (fallback), 24 bit, 48 kHz
 *   interface 3  DFU runtime             DFU_DETACH -> RP2040 ROM USB boot loader
 *
 * There is no feature unit on purpose: no digital volume, mute or mixing
 * exists in this product (SPEC 16, design philosophy). Hosts then apply
 * their own software volume or none.
 *
 * Built from TinyUSB's descriptor templates (src/device/usbd.h).
 *
 * SPDX-License-Identifier: MIT
 */
#include "tusb.h"

#include "board.h"
#include "quirk_os_guessing.h"
#include "usb_descriptors.h"

/* --------------------------------------------------------------------------- */
/* Device descriptor                                                           */
/* --------------------------------------------------------------------------- */

const uint8_t bf_desc_device[18] = {
    18, TUSB_DESC_DEVICE,
    U16_TO_U8S_LE(0x0201),            /* bcdUSB 2.01: the host asks for the BOS descriptor     */
    TUSB_CLASS_MISC, MISC_SUBCLASS_COMMON, MISC_PROTOCOL_IAD,   /* composite with IAD        */
    CFG_TUD_ENDPOINT0_SIZE,
    U16_TO_U8S_LE(BF_USB_VID),
    U16_TO_U8S_LE(BF_USB_PID),
    U16_TO_U8S_LE(BF_FW_BCD),
    BF_STR_MANUFACTURER, BF_STR_PRODUCT, BF_STR_SERIAL,
    1                                 /* bNumConfigurations */
};

uint8_t const *tud_descriptor_device_cb(void) {
  quirk_os_guessing_desc_device_cb();   /* a new enumeration starts */
  return bf_desc_device;
}

/* --------------------------------------------------------------------------- */
/* Configuration descriptor                                                    */
/* --------------------------------------------------------------------------- */

#if BF_CAPTURE_2CH_ONLY
#define BF_TERMINAL_CAPTURE_CHANNELS   BF_CH_CAPTURE_ALT2
#else
#define BF_TERMINAL_CAPTURE_CHANNELS   BF_CH_CAPTURE
#endif

/* Asynchronous isochronous data endpoint. */
#define BF_EP_ATTR_ASYNC_DATA \
  ((uint8_t) ((uint8_t) TUSB_XFER_ISOCHRONOUS | (uint8_t) TUSB_ISO_EP_ATT_ASYNCHRONOUS | (uint8_t) TUSB_ISO_EP_ATT_DATA))

/* Class-specific AudioControl descriptors after the header. */
#define BF_AC_ENTITIES_LEN (TUD_AUDIO20_DESC_CLK_SRC_LEN       \
                            + TUD_AUDIO20_DESC_INPUT_TERM_LEN  \
                            + TUD_AUDIO20_DESC_OUTPUT_TERM_LEN \
                            + TUD_AUDIO20_DESC_INPUT_TERM_LEN  \
                            + TUD_AUDIO20_DESC_OUTPUT_TERM_LEN)

/* One non-zero alternate setting of the capture interface. */
#define BF_CAPTURE_ALT_LEN (TUD_AUDIO20_DESC_STD_AS_LEN          \
                            + TUD_AUDIO20_DESC_CS_AS_INT_LEN      \
                            + TUD_AUDIO20_DESC_TYPE_I_FORMAT_LEN  \
                            + TUD_AUDIO20_DESC_STD_AS_ISO_EP_LEN  \
                            + TUD_AUDIO20_DESC_CS_AS_ISO_EP_LEN)

#define BF_CAPTURE_ALT(_alt, _channels, _epsize, _stridx_names)                                             \
  /* Standard AS interface (4.9.1) */                                                                        \
  TUD_AUDIO20_DESC_STD_AS_INT(BF_ITF_AUDIO_CAPTURE, _alt, 0x01, BF_STR_CAPTURE),                             \
  /* Class-specific AS interface (4.9.2) */                                                                  \
  TUD_AUDIO20_DESC_CS_AS_INT(BF_ENT_OT_USB, AUDIO20_CTRL_NONE, AUDIO20_FORMAT_TYPE_I,                        \
                             AUDIO20_DATA_FORMAT_TYPE_I_PCM, _channels,                                      \
                             AUDIO20_CHANNEL_CONFIG_NON_PREDEFINED, _stridx_names),                          \
  /* Type I format (FMT-2 2.3.1.6): 3-byte subslots, 24 bit */                                               \
  TUD_AUDIO20_DESC_TYPE_I_FORMAT(BF_BYTES_PER_SAMPLE, BF_BITS_PER_SAMPLE),                                   \
  /* Standard isochronous data endpoint (4.10.1.1) */                                                        \
  TUD_AUDIO20_DESC_STD_AS_ISO_EP(BF_EP_AUDIO_IN, BF_EP_ATTR_ASYNC_DATA, _epsize, 0x01),                      \
  /* Class-specific isochronous data endpoint (4.10.1.2) */                                                  \
  TUD_AUDIO20_DESC_CS_AS_ISO_EP(AUDIO20_CS_AS_ISO_DATA_EP_ATT_NON_MAX_PACKETS_OK, AUDIO20_CTRL_NONE,         \
                                AUDIO20_CS_AS_ISO_DATA_EP_LOCK_DELAY_UNIT_UNDEFINED, 0x0000)

#define BF_AUDIO_DESC_LEN (TUD_AUDIO20_DESC_IAD_LEN                                   \
                           + TUD_AUDIO20_DESC_STD_AC_LEN                              \
                           + TUD_AUDIO20_DESC_CS_AC_LEN                               \
                           + BF_AC_ENTITIES_LEN                                       \
                           /* playback: alt 0, alt 1 */                               \
                           + TUD_AUDIO20_DESC_STD_AS_LEN                              \
                           + TUD_AUDIO20_DESC_STD_AS_LEN                              \
                           + TUD_AUDIO20_DESC_CS_AS_INT_LEN                           \
                           + TUD_AUDIO20_DESC_TYPE_I_FORMAT_LEN                       \
                           + TUD_AUDIO20_DESC_STD_AS_ISO_EP_LEN                       \
                           + TUD_AUDIO20_DESC_CS_AS_ISO_EP_LEN                        \
                           + TUD_AUDIO20_DESC_STD_AS_ISO_FB_EP_LEN                    \
                           /* capture: alt 0 + the streaming alternates */            \
                           + TUD_AUDIO20_DESC_STD_AS_LEN                              \
                           + (BF_CAPTURE_ALT_COUNT - 1) * BF_CAPTURE_ALT_LEN)

#define BF_CONFIG_TOTAL_LEN (TUD_CONFIG_DESC_LEN + BF_AUDIO_DESC_LEN + TUD_DFU_RT_DESC_LEN)

#if BF_CAPTURE_2CH_ONLY
#define BF_CAPTURE_ALTS \
  BF_CAPTURE_ALT(BF_CAPTURE_ALT_2CH, BF_CH_CAPTURE_ALT2, BF_EP_IN_SIZE_ALT2, BF_STR_CH1 + BF_ALT2_FIRST_CHANNEL)
#else
#define BF_CAPTURE_ALTS \
  BF_CAPTURE_ALT(BF_CAPTURE_ALT_4CH, BF_CH_CAPTURE, BF_EP_IN_SIZE, BF_STR_CH1), \
  BF_CAPTURE_ALT(BF_CAPTURE_ALT_2CH, BF_CH_CAPTURE_ALT2, BF_EP_IN_SIZE_ALT2, BF_STR_CH1 + BF_ALT2_FIRST_CHANNEL)
#endif

/* The whole configuration; the only parameter is wMaxPacketSize of the
 * explicit feedback endpoint (4: 16.16 format, 3: 10.14 format, see below). */
#define BF_CONFIGURATION(_fb_size)                                                                                     \
  /* bMaxPower = 500 mA (assumption A35, decision C-015), bus powered, no remote wake-up */                            \
  TUD_CONFIG_DESCRIPTOR(1, BF_ITF_TOTAL, 0, BF_CONFIG_TOTAL_LEN, 0x00, 500),                                           \
                                                                                                                       \
  /* ---------------- audio function ---------------- */                                                               \
  TUD_AUDIO20_DESC_IAD(BF_ITF_AUDIO_CONTROL, 0x03, BF_STR_AUDIO_FUNCTION),                                             \
  TUD_AUDIO20_DESC_STD_AC(BF_ITF_AUDIO_CONTROL, 0x00, BF_STR_AUDIO_FUNCTION),                                          \
  TUD_AUDIO20_DESC_CS_AC(0x0200, AUDIO20_FUNC_IO_BOX, BF_AC_ENTITIES_LEN, AUDIO20_CTRL_NONE),                          \
                                                                                                                       \
  /* Clock source: internal, fixed frequency. Frequency and validity are readable. */                                  \
  TUD_AUDIO20_DESC_CLK_SRC(BF_ENT_CLOCK, AUDIO20_CLOCK_SOURCE_ATT_INT_FIX_CLK,                                         \
                           (AUDIO20_CTRL_R << AUDIO20_CLOCK_SOURCE_CTRL_CLK_FRQ_POS)                                   \
                               | (AUDIO20_CTRL_R << AUDIO20_CLOCK_SOURCE_CTRL_CLK_VAL_POS),                            \
                           0x00, 0x00),                                                                                \
                                                                                                                       \
  /* Playback path: USB streaming -> "speaker" (DAC, feeds the Mix pot). */                                            \
  TUD_AUDIO20_DESC_INPUT_TERM(BF_ENT_IT_USB, AUDIO_TERM_TYPE_USB_STREAMING, 0x00, BF_ENT_CLOCK, BF_CH_PLAYBACK,        \
                              AUDIO20_CHANNEL_CONFIG_FRONT_LEFT | AUDIO20_CHANNEL_CONFIG_FRONT_RIGHT, 0x00, 0x0000,    \
                              0x00),                                                                                   \
  TUD_AUDIO20_DESC_OUTPUT_TERM(BF_ENT_OT_SPEAKER, AUDIO_TERM_TYPE_OUT_GENERIC_SPEAKER, 0x00, BF_ENT_IT_USB,            \
                               BF_ENT_CLOCK, 0x0000, BF_STR_PLAYBACK),                                                 \
                                                                                                                       \
  /* Capture path: the four PCM1808 channels (terminal type 0x0603, line connector) -> USB streaming. */                        \
  TUD_AUDIO20_DESC_INPUT_TERM(BF_ENT_IT_LINE, 0x0603, 0x00, BF_ENT_CLOCK, BF_TERMINAL_CAPTURE_CHANNELS,                \
                              AUDIO20_CHANNEL_CONFIG_NON_PREDEFINED,                                                   \
                              BF_STR_CH1 + BF_ALT2_FIRST_CHANNEL * BF_CAPTURE_2CH_ONLY, 0x0000, BF_STR_CAPTURE),       \
  TUD_AUDIO20_DESC_OUTPUT_TERM(BF_ENT_OT_USB, AUDIO_TERM_TYPE_USB_STREAMING, 0x00, BF_ENT_IT_LINE, BF_ENT_CLOCK,       \
                               0x0000, 0x00),                                                                          \
                                                                                                                       \
  /* ---------------- playback streaming interface ---------------- */                                                 \
  TUD_AUDIO20_DESC_STD_AS_INT(BF_ITF_AUDIO_PLAYBACK, 0x00, 0x00, BF_STR_PLAYBACK),                                     \
  TUD_AUDIO20_DESC_STD_AS_INT(BF_ITF_AUDIO_PLAYBACK, 0x01, 0x02, BF_STR_PLAYBACK),                                     \
  TUD_AUDIO20_DESC_CS_AS_INT(BF_ENT_IT_USB, AUDIO20_CTRL_NONE, AUDIO20_FORMAT_TYPE_I, AUDIO20_DATA_FORMAT_TYPE_I_PCM,  \
                             BF_CH_PLAYBACK,                                                                           \
                             AUDIO20_CHANNEL_CONFIG_FRONT_LEFT | AUDIO20_CHANNEL_CONFIG_FRONT_RIGHT, 0x00),            \
  TUD_AUDIO20_DESC_TYPE_I_FORMAT(BF_BYTES_PER_SAMPLE, BF_BITS_PER_SAMPLE),                                             \
  TUD_AUDIO20_DESC_STD_AS_ISO_EP(BF_EP_AUDIO_OUT, BF_EP_ATTR_ASYNC_DATA, BF_EP_OUT_SIZE, 0x01),                        \
  TUD_AUDIO20_DESC_CS_AS_ISO_EP(AUDIO20_CS_AS_ISO_DATA_EP_ATT_NON_MAX_PACKETS_OK, AUDIO20_CTRL_NONE,                   \
                                AUDIO20_CS_AS_ISO_DATA_EP_LOCK_DELAY_UNIT_MILLISEC, 0x0001),                           \
  /* Explicit feedback endpoint, every frame */                                                                        \
  TUD_AUDIO20_DESC_STD_AS_ISO_FB_EP(BF_EP_AUDIO_FB, _fb_size, 0x01),                                                   \
                                                                                                                       \
  /* ---------------- capture streaming interface ---------------- */                                                  \
  TUD_AUDIO20_DESC_STD_AS_INT(BF_ITF_AUDIO_CAPTURE, 0x00, 0x00, BF_STR_CAPTURE),                                       \
  BF_CAPTURE_ALTS,                                                                                                     \
                                                                                                                       \
  /* ---------------- DFU runtime ---------------- */                                                                  \
  /* bitWillDetach: the device leaves the bus by itself after DFU_DETACH. */                                           \
  TUD_DFU_RT_DESCRIPTOR(BF_ITF_DFU_RT, BF_STR_DFU, DFU_ATTR_WILL_DETACH, 1000, 4096)

/*
 * Two variants that differ in one byte, the size of the feedback endpoint.
 *
 * USB 2.0 5.12.4.2 defines the feedback value of a full-speed device as 10.14
 * in 3 bytes; macOS implements exactly that. The Windows class driver expects
 * 16.16 in a 4-byte endpoint at every speed. Linux accepts both. The device
 * therefore guesses the host from the order of its descriptor requests
 * (third_party/quirk_os_guessing.c, from TinyUSB 0.18.0) and answers macOS
 * with the 3-byte variant, everybody else with the 4-byte one. The choice is
 * latched here and used by audio.c for the packet format.
 * BF_FEEDBACK_FORMAT forces one variant (board.h).
 */
const uint8_t bf_desc_configuration[] = {BF_CONFIGURATION(BF_EP_FB_SIZE_16_16)};
const uint8_t bf_desc_configuration_fb3[] = {BF_CONFIGURATION(BF_EP_FB_SIZE_10_14)};

const size_t bf_desc_configuration_len = sizeof(bf_desc_configuration);

TU_VERIFY_STATIC(sizeof(bf_desc_configuration) == BF_CONFIG_TOTAL_LEN, "configuration descriptor length");
TU_VERIFY_STATIC(sizeof(bf_desc_configuration_fb3) == BF_CONFIG_TOTAL_LEN, "configuration descriptor length");

static bool fb_10_14;

bool bf_usb_feedback_is_10_14(void) {
  return fb_10_14;
}

uint8_t const *tud_descriptor_configuration_cb(uint8_t index) {
  (void) index;
  quirk_os_guessing_desc_configuration_cb();
#if BF_FEEDBACK_FORMAT == BF_FEEDBACK_FORCE_16_16
  fb_10_14 = false;
#elif BF_FEEDBACK_FORMAT == BF_FEEDBACK_FORCE_10_14
  fb_10_14 = true;
#else
  /* Decide only while enumerating. Once the device is configured the choice
   * is frozen (a tool that re-reads descriptors later must get the same
   * answer and must not change the running format); a bus reset clears the
   * configuration and allows a new decision. */
  if (!tud_mounted()) {
    fb_10_14 = (quirk_os_guessing_get() == QUIRK_OS_GUESSING_OSX);
  }
#endif
  return fb_10_14 ? bf_desc_configuration_fb3 : bf_desc_configuration;
}

/* --------------------------------------------------------------------------- */
/* BOS + Microsoft OS 2.0 descriptors                                          */
/*                                                                             */
/* Tell Windows to bind WinUSB to the DFU runtime interface, so that dfu-util  */
/* can send DFU_DETACH without installing a driver (no Zadig). Same scheme as  */
/* the pico-sdk uses for its reset interface (pico_usb_reset). macOS and Linux */
/* do not need or use these descriptors.                                       */
/* --------------------------------------------------------------------------- */

#define BF_MS_OS_20_FUNCTION_LEN  (0x08 + 0x14 + 0x80)
#define BF_MS_OS_20_DESC_LEN      (0x0A + BF_MS_OS_20_FUNCTION_LEN)
#define BF_BOS_TOTAL_LEN          (TUD_BOS_DESC_LEN + TUD_BOS_MICROSOFT_OS_DESC_LEN)

const uint8_t bf_desc_bos[] = {
    TUD_BOS_DESCRIPTOR(BF_BOS_TOTAL_LEN, 1),
    TUD_BOS_MS_OS_20_DESCRIPTOR(BF_MS_OS_20_DESC_LEN, BF_MS_OS_20_VENDOR_CODE),
};
const size_t bf_desc_bos_len = sizeof(bf_desc_bos);
TU_VERIFY_STATIC(sizeof(bf_desc_bos) == BF_BOS_TOTAL_LEN, "BOS descriptor length");

const uint8_t bf_desc_ms_os_20[] = {
    /* Set header: length, type, Windows version (8.1), total length */
    U16_TO_U8S_LE(0x000A), U16_TO_U8S_LE(MS_OS_20_SET_HEADER_DESCRIPTOR), U32_TO_U8S_LE(0x06030000),
    U16_TO_U8S_LE(BF_MS_OS_20_DESC_LEN),

    /* Function subset header: length, type, first interface, reserved, subset length */
    U16_TO_U8S_LE(0x0008), U16_TO_U8S_LE(MS_OS_20_SUBSET_HEADER_FUNCTION), BF_ITF_DFU_RT, 0,
    U16_TO_U8S_LE(BF_MS_OS_20_FUNCTION_LEN),

    /* Compatible ID: WINUSB */
    U16_TO_U8S_LE(0x0014), U16_TO_U8S_LE(MS_OS_20_FEATURE_COMPATBLE_ID), 'W', 'I', 'N', 'U', 'S', 'B', 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,

    /* Registry property: DeviceInterfaceGUID (REG_SZ) = {94a88b03-399e-4698-ae8b-f6e1fc4c0b01} */
    U16_TO_U8S_LE(0x0080), U16_TO_U8S_LE(MS_OS_20_FEATURE_REG_PROPERTY), U16_TO_U8S_LE(0x0001),
    U16_TO_U8S_LE(0x0028),
    'D', 0, 'e', 0, 'v', 0, 'i', 0, 'c', 0, 'e', 0, 'I', 0, 'n', 0, 't', 0, 'e', 0,
    'r', 0, 'f', 0, 'a', 0, 'c', 0, 'e', 0, 'G', 0, 'U', 0, 'I', 0, 'D', 0, 0, 0,
    U16_TO_U8S_LE(0x004E),
    '{', 0, '9', 0, '4', 0, 'a', 0, '8', 0, '8', 0, 'b', 0, '0', 0, '3', 0, '-', 0,
    '3', 0, '9', 0, '9', 0, 'e', 0, '-', 0, '4', 0, '6', 0, '9', 0, '8', 0, '-', 0,
    'a', 0, 'e', 0, '8', 0, 'b', 0, '-', 0, 'f', 0, '6', 0, 'e', 0, '1', 0, 'f', 0,
    'c', 0, '4', 0, 'c', 0, '0', 0, 'b', 0, '0', 0, '1', 0, '}', 0, 0, 0,
};
const size_t bf_desc_ms_os_20_len = sizeof(bf_desc_ms_os_20);
TU_VERIFY_STATIC(sizeof(bf_desc_ms_os_20) == BF_MS_OS_20_DESC_LEN, "MS OS 2.0 descriptor length");

uint8_t const *tud_descriptor_bos_cb(void) {
  quirk_os_guessing_desc_bos_cb();
  return bf_desc_bos;
}

bool tud_vendor_control_xfer_cb(uint8_t rhport, uint8_t stage, tusb_control_request_t const *request) {
  if (stage != CONTROL_STAGE_SETUP) {
    return true;
  }
  /* GET_MS_OS_20_DESCRIPTOR: bRequest = our vendor code, wIndex = 7 (MS_OS_20_DESCRIPTOR_INDEX) */
  if (request->bmRequestType_bit.direction == TUSB_DIR_IN && request->bRequest == BF_MS_OS_20_VENDOR_CODE
      && request->wIndex == 7) {
    return tud_control_xfer(rhport, request, (void *) (uintptr_t) bf_desc_ms_os_20, (uint16_t) sizeof(bf_desc_ms_os_20));
  }
  return false;   /* stall everything else */
}

/* --------------------------------------------------------------------------- */
/* String descriptors                                                          */
/* --------------------------------------------------------------------------- */

const char *const bf_desc_strings[BF_STR_COUNT] = {
    [BF_STR_LANGID] = "",                                   /* handled below: 0x0409 */
    [BF_STR_MANUFACTURER] = BF_PRODUCT_NAME " project",
    [BF_STR_PRODUCT] = BF_PRODUCT_NAME " " BF_HW_VERSION,
    [BF_STR_SERIAL] = "",                                   /* handled below: flash unique ID */
    [BF_STR_AUDIO_FUNCTION] = BF_PRODUCT_NAME " " BF_HW_VERSION " audio",
    [BF_STR_DFU] = BF_PRODUCT_NAME " " BF_HW_VERSION " firmware " BF_FW_VERSION " (DFU runtime)",
    [BF_STR_PLAYBACK] = BF_PRODUCT_NAME " playback",
    [BF_STR_CAPTURE] = BF_PRODUCT_NAME " capture",
    [BF_STR_CH1] = "Bass",
    [BF_STR_CH2] = "Bass pre-gain (safety)",
    [BF_STR_CH3] = "Loopback L",
    [BF_STR_CH4] = "Loopback R",
};

#define BF_STR_MAX_CHARS 63
static uint16_t desc_str_buf[1 + BF_STR_MAX_CHARS];

uint16_t const *tud_descriptor_string_cb(uint8_t index, uint16_t langid) {
  (void) langid;
  size_t n = 0;
  quirk_os_guessing_desc_string_cb();

  if (index == BF_STR_LANGID) {
    desc_str_buf[1] = 0x0409;   /* English (United States) */
    n = 1;
  } else if (index < BF_STR_COUNT) {
    const char *s = (index == BF_STR_SERIAL) ? bf_usb_serial() : bf_desc_strings[index];
    while (s[n] != '\0' && n < BF_STR_MAX_CHARS) {
      desc_str_buf[1 + n] = (uint8_t) s[n];
      n++;
    }
  } else {
    return NULL;                /* e.g. 0xEE (MS OS 1.0): not supported */
  }

  desc_str_buf[0] = (uint16_t) ((TUSB_DESC_STRING << 8) | (2 * n + 2));
  return desc_str_buf;
}
