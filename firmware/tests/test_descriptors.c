/*
 * bass-(inter)face · prototype v1 — host test of the USB descriptors
 *
 * Compiles src/usb_descriptors.c on the build host (TinyUSB headers only, no
 * MCU code) and walks the descriptors the way a host does. It checks the
 * structure against USB 2.0, the Audio Class 2.0 specification and the
 * documented requirements of the Windows usbaudio2.sys class driver
 * (learn.microsoft.com "USB Audio 2.0 Drivers"), plus the project
 * requirements (channel counts, 24 bit, 48 kHz, bMaxPower, DFU runtime).
 *
 * It cannot prove that a given operating system accepts the device: that is
 * a hardware test (README.md, "Host-side test procedure").
 *
 * Build variants: -DBF_CAPTURE_2CH_ONLY=0 (default firmware) or =1.
 *
 * SPDX-License-Identifier: MIT
 */
#include <stdio.h>
#include <string.h>

#include "tusb.h"

#include "board.h"
#include "usb_descriptors.h"

static int failures;
#define CHECK(cond, ...)                                  \
  do {                                                    \
    if (!(cond)) {                                        \
      failures++;                                         \
      printf("FAIL %s:%d: ", __FILE__, __LINE__);         \
      printf(__VA_ARGS__);                                \
      printf("\n");                                       \
    }                                                     \
  } while (0)

const char *bf_usb_serial(void) {
  return "E660C0D1C7654321";
}

/* Stub: is the device configured? Controlled by the tests. */
static bool mounted;
bool tud_mounted(void) {
  return mounted;
}

/* Stub for the one TinyUSB function the descriptor file calls: records what
 * the firmware would send in answer to a vendor control request. */
static const void *xfer_buf;
static uint16_t xfer_len;
bool tud_control_xfer(uint8_t rhport, tusb_control_request_t const *request, void *buffer, uint16_t len) {
  (void) rhport;
  (void) request;
  xfer_buf = buffer;
  xfer_len = len;
  return true;
}

static uint16_t le16(const uint8_t *p) { return (uint16_t) (p[0] | (p[1] << 8)); }
static uint32_t le32(const uint8_t *p) { return (uint32_t) p[0] | ((uint32_t) p[1] << 8) | ((uint32_t) p[2] << 16) | ((uint32_t) p[3] << 24); }

/* ---- what the walk collects ---------------------------------------------- */
typedef struct {
  int itf, alt, num_eps;
  int cls, sub, proto;
  int eps_seen;
  /* AS general + format */
  int terminal_link, format_type, nr_channels, subslot, bits;
  uint32_t formats, channel_config;
  int i_channel_names;
  /* endpoints */
  int data_ep, data_attr, data_maxpkt, data_interval, cs_ep_seen;
  int fb_ep, fb_attr, fb_maxpkt, fb_interval;
} altset_t;

static altset_t alts[16];
static int n_alts;

typedef struct { int id, type, clock, channels, source; uint32_t chcfg; int i_names; } entity_t;
static entity_t clocks[4], in_terms[4], out_terms[4];
static int n_clocks, n_in, n_out;
static int clock_attr, clock_ctrl;

static const uint8_t *cfg_under_test;
static int want_fb_size;

static void reset_walk(void) {
  n_alts = n_clocks = n_in = n_out = 0;
  clock_attr = clock_ctrl = 0;
}

static void walk_configuration(void) {
  const uint8_t *d = cfg_under_test;
  const size_t total = bf_desc_configuration_len;
  size_t pos = 0;
  altset_t *cur = NULL;
  int iad_first = -1, iad_count = 0;
  int ac_header_total = 0, ac_cs_bytes = 0, in_ac = 0;
  int dfu_func_seen = 0;

  /* configuration header */
  CHECK(d[0] == 9 && d[1] == TUSB_DESC_CONFIGURATION, "configuration descriptor header");
  CHECK(le16(d + 2) == total, "wTotalLength %u != %zu", le16(d + 2), total);
  CHECK(d[4] == BF_ITF_TOTAL && d[4] == 4, "bNumInterfaces = %u", d[4]);
  CHECK(d[5] == 1, "bConfigurationValue");
  CHECK((d[7] & 0x80) && !(d[7] & 0x40), "bmAttributes: bus powered, not self powered (0x%02x)", d[7]);
  CHECK(!(d[7] & 0x20), "no remote wake-up");
  CHECK(d[8] == 250, "bMaxPower = %u mA, must be 500 mA (A35 / C-015)", d[8] * 2);
  printf("  configuration: %zu bytes, %u interfaces, bMaxPower %u mA\n", total, d[4], d[8] * 2);

  while (pos < total) {
    const uint8_t *p = d + pos;
    const uint8_t len = p[0], type = p[1];
    CHECK(len >= 2 && pos + len <= total, "descriptor length at offset %zu", pos);
    if (len < 2) break;

    switch (type) {
      case TUSB_DESC_INTERFACE_ASSOCIATION:
        CHECK(len == 8, "IAD length");
        iad_first = p[2];
        iad_count = p[3];
        CHECK(p[4] == TUSB_CLASS_AUDIO && p[6] == 0x20, "IAD: audio function, protocol IP_VERSION_02_00");
        break;

      case TUSB_DESC_INTERFACE:
        CHECK(len == 9, "interface descriptor length");
        CHECK(n_alts < 16, "too many alternate settings");
        cur = &alts[n_alts++];
        memset(cur, 0, sizeof(*cur));
        cur->itf = p[2]; cur->alt = p[3]; cur->num_eps = p[4];
        cur->cls = p[5]; cur->sub = p[6]; cur->proto = p[7];
        cur->terminal_link = -1; cur->data_ep = -1; cur->fb_ep = -1;
        in_ac = (cur->cls == TUSB_CLASS_AUDIO && cur->sub == 0x01);
        CHECK(p[8] < BF_STR_COUNT, "iInterface string index %u exists", p[8]);
        break;

      case TUSB_DESC_CS_INTERFACE:   /* 0x24; the DFU functional descriptor uses 0x21 */
        if (in_ac) {
          ac_cs_bytes += len;
          switch (p[2]) {
            case 0x01:  /* HEADER */
              CHECK(len == 9 && le16(p + 3) == 0x0200, "AC header: bcdADC 2.00");
              ac_header_total = le16(p + 6);
              break;
            case 0x0A:  /* CLOCK_SOURCE */
              CHECK(len == 8, "clock source length");
              clocks[n_clocks++].id = p[3];
              clock_attr = p[4]; clock_ctrl = p[5];
              break;
            case 0x02:  /* INPUT_TERMINAL */
              CHECK(len == 17, "input terminal length");
              in_terms[n_in] = (entity_t) {.id = p[3], .type = le16(p + 4), .clock = p[7], .channels = p[8],
                                           .chcfg = le32(p + 9), .i_names = p[13]};
              n_in++;
              break;
            case 0x03:  /* OUTPUT_TERMINAL */
              CHECK(len == 12, "output terminal length");
              out_terms[n_out] = (entity_t) {.id = p[3], .type = le16(p + 4), .source = p[7], .clock = p[8]};
              n_out++;
              break;
            default:
              CHECK(0, "unexpected AudioControl descriptor subtype 0x%02x (no units are allowed: no DSP)", p[2]);
          }
        } else if (cur && cur->cls == TUSB_CLASS_AUDIO && cur->sub == 0x02) {
          if (p[2] == 0x01) {          /* AS_GENERAL */
            CHECK(len == 16, "AS general length");
            cur->terminal_link = p[3];
            cur->format_type = p[5];
            cur->formats = le32(p + 6);
            cur->nr_channels = p[10];
            cur->channel_config = le32(p + 11);
            cur->i_channel_names = p[15];
          } else if (p[2] == 0x02) {   /* FORMAT_TYPE */
            CHECK(len == 6, "format type length");
            CHECK(p[3] == cur->format_type, "bFormatType identical in AS general and format descriptor");
            cur->subslot = p[4];
            cur->bits = p[5];
          } else {
            CHECK(0, "unexpected AS descriptor subtype 0x%02x", p[2]);
          }
        }
        break;

      case TUSB_DESC_ENDPOINT:
        CHECK(len == 7, "endpoint descriptor length");
        CHECK(cur != NULL, "endpoint outside an interface");
        if (!cur) break;
        cur->eps_seen++;
        CHECK((p[3] & 0x03) == TUSB_XFER_ISOCHRONOUS, "only isochronous endpoints are expected");
        if (((p[3] >> 4) & 0x03) == 1) {    /* usage: feedback */
          cur->fb_ep = p[2]; cur->fb_attr = p[3]; cur->fb_maxpkt = le16(p + 4); cur->fb_interval = p[6];
        } else {
          CHECK(cur->data_ep < 0, "one data endpoint per alternate setting");
          cur->data_ep = p[2]; cur->data_attr = p[3]; cur->data_maxpkt = le16(p + 4); cur->data_interval = p[6];
        }
        break;

      case TUSB_DESC_CS_ENDPOINT:
        CHECK(len == 8 && p[2] == 0x01, "class-specific AS data endpoint");
        if (cur) cur->cs_ep_seen++;
        break;

      case 0x21:   /* DFU functional */
        CHECK(cur && cur->cls == 0xFE && cur->sub == 0x01, "DFU functional descriptor follows the DFU interface");
        CHECK(len == 9, "DFU functional length");
        CHECK(p[2] & 0x08, "DFU bmAttributes: bitWillDetach set");
        CHECK(le16(p + 7) == 0x0110 || le16(p + 7) == 0x0101, "bcdDFUVersion");
        dfu_func_seen = 1;
        break;

      case TUSB_DESC_CONFIGURATION:
        CHECK(pos == 0, "configuration descriptor only at the start");
        break;

      default:
        CHECK(0, "unexpected descriptor type 0x%02x at offset %zu", type, pos);
    }
    pos += len;
  }
  CHECK(pos == total, "descriptors end exactly at wTotalLength");

  /* IAD covers AC + both AS interfaces, contiguous from 0 */
  CHECK(iad_first == BF_ITF_AUDIO_CONTROL && iad_count == 3, "IAD covers interfaces 0..2");
  CHECK(ac_header_total == ac_cs_bytes, "AC header wTotalLength %d == class-specific bytes %d", ac_header_total, ac_cs_bytes);
  CHECK(dfu_func_seen, "DFU functional descriptor present");
}

static const altset_t *find_alt(int itf, int alt) {
  for (int i = 0; i < n_alts; i++) if (alts[i].itf == itf && alts[i].alt == alt) return &alts[i];
  return NULL;
}
static int count_alts(int itf) {
  int n = 0;
  for (int i = 0; i < n_alts; i++) if (alts[i].itf == itf) n++;
  return n;
}
static const entity_t *find_ent(const entity_t *list, int n, int id) {
  for (int i = 0; i < n; i++) if (list[i].id == id) return &list[i];
  return NULL;
}

static void check_streaming_alt(const altset_t *a, const char *name, int dir_in, int channels, int want_fb) {
  const int nominal = 48 * channels * 3;
  CHECK(a != NULL, "%s exists", name);
  if (!a) return;
  CHECK(a->cls == TUSB_CLASS_AUDIO && a->sub == 0x02 && a->proto == 0x20, "%s: AudioStreaming, UAC2", name);
  CHECK(a->num_eps == a->eps_seen, "%s: bNumEndpoints %d == endpoints found %d", name, a->num_eps, a->eps_seen);
  CHECK(a->num_eps == (want_fb ? 2 : 1), "%s: endpoint count", name);
  CHECK(a->format_type == 0x01, "%s: FORMAT_TYPE_I", name);
  CHECK(a->formats == 0x00000001, "%s: bmFormats = PCM only, exactly one bit (Windows requirement)", name);
  CHECK(a->nr_channels == channels, "%s: %d channels (want %d)", name, a->nr_channels, channels);
  CHECK(a->subslot == 3 && a->bits == 24, "%s: 24 bit in 3-byte subslots (%d/%d)", name, a->bits, a->subslot);
  CHECK(a->cs_ep_seen == 1, "%s: class-specific endpoint descriptor", name);
  CHECK(a->data_ep >= 0 && ((a->data_ep & 0x80) != 0) == (dir_in != 0), "%s: data endpoint direction", name);
  CHECK((a->data_attr & 0x0F) == 0x05, "%s: isochronous asynchronous data endpoint (0x%02x)", name, a->data_attr);
  CHECK(a->data_interval == 1, "%s: bInterval 1 (every frame)", name);
  /* asynchronous: must be able to carry one frame more than nominal; full speed limit 1023 */
  CHECK(a->data_maxpkt >= nominal + channels * 3, "%s: wMaxPacketSize %d >= %d", name, a->data_maxpkt, nominal + channels * 3);
  CHECK(a->data_maxpkt <= 1023, "%s: wMaxPacketSize %d fits a full-speed isochronous packet", name, a->data_maxpkt);
  CHECK(a->data_maxpkt % (channels * 3) == 0, "%s: wMaxPacketSize is a whole number of sample frames", name);
  if (want_fb) {
    CHECK(a->fb_ep >= 0 && (a->fb_ep & 0x80), "%s: explicit feedback endpoint (IN) in the same alternate setting", name);
    CHECK((a->fb_attr & 0x3F) == 0x11, "%s: feedback endpoint attributes 0x%02x (iso, no sync, feedback)", name, a->fb_attr);
    CHECK(a->fb_maxpkt == want_fb_size, "%s: feedback endpoint %d bytes, want %d", name, a->fb_maxpkt, want_fb_size);
    CHECK(a->fb_interval == 1, "%s: feedback bInterval 1", name);
  } else {
    CHECK(a->fb_ep < 0, "%s: no feedback endpoint", name);
  }
  printf("  %-22s itf %d alt %d: %d ch, %d bit / %d bytes, EP 0x%02x max %d bytes", name, a->itf, a->alt,
         a->nr_channels, a->bits, a->subslot, a->data_ep, a->data_maxpkt);
  if (want_fb) printf(", feedback EP 0x%02x %d bytes", a->fb_ep, a->fb_maxpkt);
  printf("\n");
}

static void check_topology(void) {
  CHECK(n_clocks == 1, "exactly one clock source (Windows supports a single clock only)");
  CHECK(clocks[0].id == BF_ENT_CLOCK, "clock ID");
  CHECK((clock_attr & 0x03) == 0x01, "clock: internal fixed");
  CHECK((clock_ctrl & 0x03) == 0x01, "clock frequency control: read only");
  CHECK(((clock_ctrl >> 2) & 0x03) == 0x01, "clock validity control: read only");
  CHECK(n_in == 2 && n_out == 2, "two input and two output terminals");

  const entity_t *it_usb = find_ent(in_terms, n_in, BF_ENT_IT_USB);
  const entity_t *ot_spk = find_ent(out_terms, n_out, BF_ENT_OT_SPEAKER);
  const entity_t *it_line = find_ent(in_terms, n_in, BF_ENT_IT_LINE);
  const entity_t *ot_usb = find_ent(out_terms, n_out, BF_ENT_OT_USB);
  CHECK(it_usb && ot_spk && it_line && ot_usb, "all four terminals present");
  if (!(it_usb && ot_spk && it_line && ot_usb)) return;

  CHECK(it_usb->type == 0x0101 && ot_usb->type == 0x0101, "USB streaming terminals");
  CHECK(ot_spk->source == it_usb->id, "playback path: USB streaming -> speaker terminal, no unit in between");
  CHECK(ot_usb->source == it_line->id, "capture path: line terminal -> USB streaming, no unit in between");
  CHECK(it_usb->clock == BF_ENT_CLOCK && ot_spk->clock == BF_ENT_CLOCK && it_line->clock == BF_ENT_CLOCK
            && ot_usb->clock == BF_ENT_CLOCK, "every terminal is connected to the clock source");
  CHECK(it_usb->channels == 2 && it_usb->chcfg == 0x3, "playback cluster: 2 channels, front left/right");
#if BF_CAPTURE_2CH_ONLY
  CHECK(it_line->channels == 2, "capture cluster: 2 channels (fallback firmware)");
#else
  CHECK(it_line->channels == 4, "capture cluster: 4 channels");
  CHECK(it_line->i_names == BF_STR_CH1, "capture channel names start at string %d", BF_STR_CH1);
#endif
  /* unique entity IDs, none zero */
  int ids[5] = {clocks[0].id, it_usb->id, ot_spk->id, it_line->id, ot_usb->id};
  for (int i = 0; i < 5; i++) {
    CHECK(ids[i] != 0, "entity ID 0 is not allowed");
    for (int j = i + 1; j < 5; j++) CHECK(ids[i] != ids[j], "entity IDs unique");
  }
}

static void check_interfaces(void) {
  /* AudioControl */
  const altset_t *ac = find_alt(BF_ITF_AUDIO_CONTROL, 0);
  CHECK(ac && ac->cls == TUSB_CLASS_AUDIO && ac->sub == 0x01 && ac->proto == 0x20 && ac->num_eps == 0,
        "interface 0: AudioControl, UAC2, no interrupt endpoint");
  CHECK(count_alts(BF_ITF_AUDIO_CONTROL) == 1, "AudioControl has one setting");

  /* Playback */
  const altset_t *p0 = find_alt(BF_ITF_AUDIO_PLAYBACK, 0);
  CHECK(p0 && p0->num_eps == 0 && p0->eps_seen == 0, "playback alt 0: zero bandwidth");
  CHECK(count_alts(BF_ITF_AUDIO_PLAYBACK) == 2, "playback: alt 0 and alt 1");
  const altset_t *p1 = find_alt(BF_ITF_AUDIO_PLAYBACK, 1);
  check_streaming_alt(p1, "playback", 0, 2, 1);
  if (p1) {
    CHECK(p1->terminal_link == BF_ENT_IT_USB, "playback bTerminalLink -> USB input terminal");
    CHECK(p1->channel_config == 0x3, "playback channel config front left/right");
    CHECK(p1->data_ep == BF_EP_AUDIO_OUT && p1->fb_ep == BF_EP_AUDIO_FB, "playback endpoint addresses");
    CHECK(p1->data_maxpkt == BF_EP_OUT_SIZE && BF_EP_OUT_SIZE == 294, "playback wMaxPacketSize = 294");
    CHECK((int) CFG_TUD_AUDIO_FUNC_1_EP_OUT_SZ_MAX >= p1->data_maxpkt, "TinyUSB OUT buffer covers the endpoint");
    CHECK((int) CFG_TUD_AUDIO_FUNC_1_EP_OUT_SW_BUF_SZ >= 2 * p1->data_maxpkt, "TinyUSB OUT FIFO size");
  }

  /* Capture */
  const altset_t *c0 = find_alt(BF_ITF_AUDIO_CAPTURE, 0);
  CHECK(c0 && c0->num_eps == 0 && c0->eps_seen == 0, "capture alt 0: zero bandwidth");
  CHECK(count_alts(BF_ITF_AUDIO_CAPTURE) == BF_CAPTURE_ALT_COUNT, "capture alternate setting count");
#if !BF_CAPTURE_2CH_ONLY
  const altset_t *c4 = find_alt(BF_ITF_AUDIO_CAPTURE, BF_CAPTURE_ALT_4CH);
  check_streaming_alt(c4, "capture (4 channels)", 1, 4, 0);
  if (c4) {
    CHECK(c4->data_maxpkt == BF_EP_IN_SIZE && BF_EP_IN_SIZE == 588, "capture wMaxPacketSize = 588");
    CHECK(c4->i_channel_names == BF_STR_CH1, "4-channel names");
    CHECK(c4->terminal_link == BF_ENT_OT_USB, "capture bTerminalLink");
    CHECK(c4->data_ep == BF_EP_AUDIO_IN, "capture endpoint address");
  }
#endif
  const altset_t *c2 = find_alt(BF_ITF_AUDIO_CAPTURE, BF_CAPTURE_ALT_2CH);
  check_streaming_alt(c2, "capture (2 channels)", 1, 2, 0);
  if (c2) {
    CHECK(c2->data_maxpkt == BF_EP_IN_SIZE_ALT2 && BF_EP_IN_SIZE_ALT2 == 294, "2-channel capture wMaxPacketSize = 294");
    CHECK(c2->terminal_link == BF_ENT_OT_USB, "bTerminalLink identical in all alternate settings (Windows requirement)");
    CHECK(c2->data_ep == BF_EP_AUDIO_IN, "capture endpoint address");
    CHECK(c2->i_channel_names == BF_STR_CH1 + BF_ALT2_FIRST_CHANNEL, "2-channel names");
  }
  CHECK(CFG_TUD_AUDIO_FUNC_1_EP_IN_SZ_MAX >= BF_EP_IN_SIZE, "TinyUSB IN buffer covers the largest packet");
  CHECK(CFG_TUD_AUDIO_FUNC_1_EP_IN_SW_BUF_SZ >= BF_EP_IN_SIZE, "TinyUSB IN FIFO holds one packet");

  /* alternate settings in ascending order (Windows requirement), starting at 0 */
  int last_itf = -1, last_alt = -1;
  for (int i = 0; i < n_alts; i++) {
    if (alts[i].itf != last_itf) {
      CHECK(alts[i].itf == last_itf + 1, "interface numbers ascending without gaps");
      CHECK(alts[i].alt == 0, "interface %d starts with alternate setting 0", alts[i].itf);
    } else {
      CHECK(alts[i].alt == last_alt + 1, "interface %d: alternate settings ascending", alts[i].itf);
    }
    last_itf = alts[i].itf;
    last_alt = alts[i].alt;
  }

  /* Bandwidth: all streams open at once must fit one full-speed frame.
   * Isochronous: 9 bytes protocol overhead per transaction, bit stuffing 7/6,
   * budget 90 % of 1500 bytes = 1350 bytes (USB 2.0 5.6.3/5.11.3). */
  if (p1) {
    const int in_max = BF_CAPTURE_2CH_ONLY ? BF_EP_IN_SIZE_ALT2 : BF_EP_IN_SIZE;
    const int payload[3] = {p1->data_maxpkt, p1->fb_maxpkt, in_max};
    double bytes = 0;
    for (int i = 0; i < 3; i++) bytes += 9 + payload[i] * 7.0 / 6.0;
    printf("  worst-case bus time per frame: %.0f of 1350 byte times available for periodic transfers\n", bytes);
    CHECK(bytes <= 1350.0, "all streams fit a full-speed frame");
  }

  /* DFU runtime */
  const altset_t *dfu = find_alt(BF_ITF_DFU_RT, 0);
  CHECK(dfu && dfu->cls == 0xFE && dfu->sub == 0x01 && dfu->proto == 0x01 && dfu->num_eps == 0,
        "interface 3: DFU, run-time protocol, no endpoints");

  /* endpoint numbers: the RP2040 has endpoints 1..15 */
  for (int i = 0; i < n_alts; i++) {
    if (alts[i].data_ep >= 0) CHECK((alts[i].data_ep & 0x0F) >= 1 && (alts[i].data_ep & 0x0F) <= 15, "endpoint number");
  }
  CHECK((BF_EP_AUDIO_FB & 0x7F) != (BF_EP_AUDIO_IN & 0x7F), "feedback and capture use different IN endpoints");
}

static void check_device(void) {
  const uint8_t *d = bf_desc_device;
  CHECK(d[0] == 18 && d[1] == TUSB_DESC_DEVICE, "device descriptor");
  CHECK(le16(d + 2) >= 0x0201, "bcdUSB >= 2.01 so that the BOS descriptor is requested");
  CHECK(d[4] == 0xEF && d[5] == 0x02 && d[6] == 0x01, "device class: miscellaneous / IAD");
  CHECK(d[7] == 64, "bMaxPacketSize0");
  CHECK(le16(d + 8) == BF_USB_VID && le16(d + 10) == BF_USB_PID, "VID/PID");
  CHECK(d[14] == BF_STR_MANUFACTURER && d[15] == BF_STR_PRODUCT && d[16] == BF_STR_SERIAL, "string indices");
  CHECK(d[17] == 1, "one configuration");
  CHECK(tud_descriptor_device_cb() == bf_desc_device, "device callback");
  printf("  device: VID 0x%04x PID 0x%04x, bcdUSB %x.%02x, bcdDevice %x.%02x\n", le16(d + 8), le16(d + 10), d[3], d[2],
         d[13], d[12]);
}

static void utf16_to_ascii(const uint16_t *desc, char *out, size_t outlen) {
  size_t n = ((desc[0] & 0xFF) - 2) / 2, i;
  for (i = 0; i < n && i + 1 < outlen; i++) out[i] = (char) desc[1 + i];
  out[i] = 0;
}

static void check_strings(void) {
  char s[80];
  const uint16_t *d = tud_descriptor_string_cb(0, 0);
  CHECK(d && d[0] == ((TUSB_DESC_STRING << 8) | 4) && d[1] == 0x0409, "language ID 0x0409");
  for (int i = 1; i < BF_STR_COUNT; i++) {
    d = tud_descriptor_string_cb((uint8_t) i, 0x0409);
    CHECK(d != NULL, "string %d exists", i);
    if (!d) continue;
    CHECK((d[0] >> 8) == TUSB_DESC_STRING, "string %d type", i);
    utf16_to_ascii(d, s, sizeof(s));
    CHECK(strlen(s) > 0, "string %d not empty", i);
    if (i != BF_STR_SERIAL) CHECK(strcmp(s, bf_desc_strings[i]) == 0, "string %d not truncated: \"%s\"", i, s);
  }
  utf16_to_ascii(tud_descriptor_string_cb(BF_STR_PRODUCT, 0x0409), s, sizeof(s));
  CHECK(strcmp(s, "bass-(inter)face prototype v1") == 0, "product string is \"bass-(inter)face prototype v1\" (got \"%s\")", s);
  printf("  product \"%s\"", s);
  utf16_to_ascii(tud_descriptor_string_cb(BF_STR_AUDIO_FUNCTION, 0x0409), s, sizeof(s));
  CHECK(strstr(s, "prototype v1") != NULL, "audio function string carries \"prototype v1\" (got \"%s\")", s);
  printf(", function \"%s\"", s);
  utf16_to_ascii(tud_descriptor_string_cb(BF_STR_SERIAL, 0x0409), s, sizeof(s));
  CHECK(strcmp(s, bf_usb_serial()) == 0, "serial number string");
  utf16_to_ascii(tud_descriptor_string_cb(BF_STR_DFU, 0x0409), s, sizeof(s));
  CHECK(strstr(s, "prototype v1") && strstr(s, BF_FW_VERSION), "DFU string carries hardware and firmware version");
  printf(", DFU \"%s\"\n", s);
  CHECK(tud_descriptor_string_cb(BF_STR_COUNT, 0x0409) == NULL, "unknown string index is refused");
  CHECK(tud_descriptor_string_cb(0xEE, 0x0409) == NULL, "MS OS 1.0 string 0xEE is refused");
}

static void check_bos_msos(void) {
  const uint8_t *b = tud_descriptor_bos_cb();
  CHECK(b == bf_desc_bos, "BOS callback");
  CHECK(b[0] == 5 && b[1] == TUSB_DESC_BOS, "BOS header");
  CHECK(le16(b + 2) == bf_desc_bos_len && bf_desc_bos_len == 5 + 28, "BOS wTotalLength");
  CHECK(b[4] == 1, "one device capability");
  const uint8_t *c = b + 5;
  static const uint8_t ms_os_20_uuid[16] = {0xDF, 0x60, 0xDD, 0xD8, 0x89, 0x45, 0xC7, 0x4C,
                                            0x9C, 0xD2, 0x65, 0x9D, 0x9E, 0x64, 0x8A, 0x9F};
  CHECK(c[0] == 28 && c[1] == TUSB_DESC_DEVICE_CAPABILITY && c[2] == DEVICE_CAPABILITY_PLATFORM && c[3] == 0, "platform capability");
  CHECK(memcmp(c + 4, ms_os_20_uuid, 16) == 0, "Microsoft OS 2.0 platform capability UUID");
  CHECK(le32(c + 20) == 0x06030000, "dwWindowsVersion 8.1");
  CHECK(le16(c + 24) == bf_desc_ms_os_20_len, "wMSOSDescriptorSetTotalLength");
  CHECK(c[26] == BF_MS_OS_20_VENDOR_CODE && c[27] == 0, "vendor code, no alternate enumeration");

  /* descriptor set */
  const uint8_t *m = bf_desc_ms_os_20;
  size_t pos = 0;
  int have_set = 0, have_func = 0, have_compat = 0, have_guid = 0;
  while (pos + 4 <= bf_desc_ms_os_20_len) {
    uint16_t len = le16(m + pos), type = le16(m + pos + 2);
    CHECK(len >= 4 && pos + len <= bf_desc_ms_os_20_len, "MS OS 2.0 descriptor length at %zu", pos);
    if (len < 4) break;
    switch (type) {
      case 0x00:
        CHECK(pos == 0 && len == 10, "set header first");
        CHECK(le32(m + 4) == 0x06030000, "set header Windows version");
        CHECK(le16(m + 8) == bf_desc_ms_os_20_len, "set header wTotalLength");
        have_set = 1;
        break;
      case 0x02:
        CHECK(len == 8, "function subset header");
        CHECK(m[pos + 4] == BF_ITF_DFU_RT, "function subset: first interface = DFU runtime (%d)", m[pos + 4]);
        CHECK(le16(m + pos + 6) == bf_desc_ms_os_20_len - pos, "function subset length");
        have_func = 1;
        break;
      case 0x03:
        CHECK(len == 20 && memcmp(m + pos + 4, "WINUSB\0\0", 8) == 0, "compatible ID WINUSB");
        have_compat = 1;
        break;
      case 0x04: {
        CHECK(le16(m + pos + 4) == 1, "registry property type REG_SZ");
        uint16_t name_len = le16(m + pos + 6);
        char name[40], guid[48];
        size_t i;
        for (i = 0; i < name_len / 2u && i < sizeof(name) - 1; i++) name[i] = (char) m[pos + 8 + 2 * i];
        name[i] = 0;
        CHECK(strcmp(name, "DeviceInterfaceGUID") == 0, "property name \"%s\"", name);
        uint16_t data_len = le16(m + pos + 8 + name_len);
        for (i = 0; i < data_len / 2u && i < sizeof(guid) - 1; i++) guid[i] = (char) m[pos + 10 + name_len + 2 * i];
        guid[i] = 0;
        CHECK(strcmp(guid, "{94a88b03-399e-4698-ae8b-f6e1fc4c0b01}") == 0, "GUID \"%s\"", guid);
        CHECK(data_len == 2 * (38 + 1), "GUID length incl. terminator");
        CHECK(len == 10 + name_len + data_len, "registry property length");
        have_guid = 1;
        break;
      }
      default:
        CHECK(0, "unexpected MS OS 2.0 descriptor type %u", type);
    }
    /* the function subset header is a container: step into it */
    pos += (type == 0x00 || type == 0x02) ? (type == 0x00 ? 10u : 8u) : len;
  }
  CHECK(pos == bf_desc_ms_os_20_len, "MS OS 2.0 set ends exactly at its total length");
  CHECK(have_set && have_func && have_compat && have_guid, "MS OS 2.0 set complete");

  /* the vendor request Windows sends: bmRequestType 0xC0, bRequest = vendor code, wIndex = 7 */
  tusb_control_request_t rq;
  memset(&rq, 0, sizeof(rq));
  rq.bmRequestType = 0xC0;
  rq.bRequest = BF_MS_OS_20_VENDOR_CODE;
  rq.wIndex = 7;
  rq.wLength = (uint16_t) bf_desc_ms_os_20_len;
  xfer_buf = NULL;
  CHECK(tud_vendor_control_xfer_cb(0, CONTROL_STAGE_SETUP, &rq) && xfer_buf == bf_desc_ms_os_20
            && xfer_len == bf_desc_ms_os_20_len, "GET_MS_OS_20_DESCRIPTOR returns the descriptor set");
  rq.wIndex = 8;
  CHECK(!tud_vendor_control_xfer_cb(0, CONTROL_STAGE_SETUP, &rq), "other vendor requests are stalled");
  rq.wIndex = 7;
  rq.bRequest = 0x22;
  CHECK(!tud_vendor_control_xfer_cb(0, CONTROL_STAGE_SETUP, &rq), "unknown vendor code is stalled");
  printf("  BOS %zu bytes, MS OS 2.0 set %zu bytes: WinUSB on interface %d\n", bf_desc_bos_len, bf_desc_ms_os_20_len, BF_ITF_DFU_RT);
}

/* The host-dependent feedback endpoint: which configuration descriptor does the
 * device return for the descriptor request order of each operating system
 * (third_party/quirk_os_guessing.c), and is the choice stable afterwards. */
static void check_feedback_selection(void) {
#if BF_FEEDBACK_FORMAT == BF_FEEDBACK_AUTO
  const uint8_t *c;
  /* the two variants differ in exactly one byte: wMaxPacketSize of the feedback endpoint */
  int diffs = 0;
  size_t where = 0;
  for (size_t i = 0; i < bf_desc_configuration_len; i++) {
    if (bf_desc_configuration[i] != bf_desc_configuration_fb3[i]) { diffs++; where = i; }
  }
  CHECK(diffs == 1 && bf_desc_configuration[where] == 4 && bf_desc_configuration_fb3[where] == 3,
        "the two configuration descriptors differ only in the feedback endpoint size (%d differences)", diffs);

  mounted = false;
  /* Windows 10/11: device, configuration, BOS, strings */
  tud_descriptor_device_cb();
  c = tud_descriptor_configuration_cb(0);
  CHECK(c == bf_desc_configuration && !bf_usb_feedback_is_10_14(), "Windows order: 4-byte feedback endpoint, 16.16");
  tud_descriptor_bos_cb();
  tud_descriptor_string_cb(BF_STR_PRODUCT, 0x0409);
  c = tud_descriptor_configuration_cb(0);
  CHECK(c == bf_desc_configuration && !bf_usb_feedback_is_10_14(), "Windows order, second configuration request: unchanged");

  /* Linux: device, BOS, configuration, strings */
  tud_descriptor_device_cb();
  tud_descriptor_bos_cb();
  c = tud_descriptor_configuration_cb(0);
  CHECK(c == bf_desc_configuration && !bf_usb_feedback_is_10_14(), "Linux order: 4-byte feedback endpoint, 16.16");

  /* macOS: device, strings, then configuration or BOS in either order */
  tud_descriptor_device_cb();
  tud_descriptor_string_cb(0, 0);
  tud_descriptor_string_cb(BF_STR_PRODUCT, 0x0409);
  c = tud_descriptor_configuration_cb(0);
  CHECK(c == bf_desc_configuration_fb3 && bf_usb_feedback_is_10_14(), "macOS order: 3-byte feedback endpoint, 10.14");
  tud_descriptor_bos_cb();
  c = tud_descriptor_configuration_cb(0);
  CHECK(c == bf_desc_configuration_fb3 && bf_usb_feedback_is_10_14(), "macOS order, second configuration request: unchanged");
  tud_descriptor_device_cb();
  tud_descriptor_string_cb(BF_STR_PRODUCT, 0x0409);
  tud_descriptor_bos_cb();
  c = tud_descriptor_configuration_cb(0);
  CHECK(c == bf_desc_configuration_fb3 && bf_usb_feedback_is_10_14(), "macOS order with BOS first: 3-byte feedback endpoint");

  /* Once configured, a tool that re-reads descriptors in another order must not change the format */
  mounted = true;
  tud_descriptor_device_cb();
  tud_descriptor_bos_cb();
  c = tud_descriptor_configuration_cb(0);
  CHECK(c == bf_desc_configuration_fb3 && bf_usb_feedback_is_10_14(), "choice is frozen while the device is configured");
  /* after a bus reset (not configured) a different host gets its own answer */
  mounted = false;
  tud_descriptor_device_cb();
  tud_descriptor_bos_cb();
  c = tud_descriptor_configuration_cb(0);
  CHECK(c == bf_desc_configuration && !bf_usb_feedback_is_10_14(), "new enumeration after a bus reset decides again");
  printf("  feedback endpoint by host: Windows / Linux / unknown -> 4 bytes (16.16), macOS -> 3 bytes (10.14)\n");
#elif BF_FEEDBACK_FORMAT == BF_FEEDBACK_FORCE_16_16
  tud_descriptor_device_cb();
  tud_descriptor_string_cb(BF_STR_PRODUCT, 0x0409);
  CHECK(tud_descriptor_configuration_cb(0) == bf_desc_configuration && !bf_usb_feedback_is_10_14(),
        "forced 16.16: 4-byte endpoint even for the macOS request order");
  printf("  feedback endpoint forced: 4 bytes (16.16)\n");
#else
  tud_descriptor_device_cb();
  tud_descriptor_bos_cb();
  CHECK(tud_descriptor_configuration_cb(0) == bf_desc_configuration_fb3 && bf_usb_feedback_is_10_14(),
        "forced 10.14: 3-byte endpoint even for the Linux request order");
  printf("  feedback endpoint forced: 3 bytes (10.14)\n");
#endif
}

int main(void) {
  printf("descriptor check (%s):\n", BF_CAPTURE_2CH_ONLY ? "2-in/2-out fallback firmware" : "default firmware");
  check_device();
  for (int v = 0; v < 2; v++) {
    cfg_under_test = v ? bf_desc_configuration_fb3 : bf_desc_configuration;
    want_fb_size = v ? 3 : 4;
    printf(" configuration descriptor with %d-byte feedback endpoint (%s):\n", want_fb_size, v ? "10.14, macOS" : "16.16, Windows/Linux");
    reset_walk();
    walk_configuration();
    check_topology();
    check_interfaces();
  }
  check_feedback_selection();
  check_strings();
  check_bos_msos();
  if (failures) {
    printf("test_descriptors: %d FAILED\n", failures);
    return 1;
  }
  printf("test_descriptors: all checks passed\n");
  return 0;
}
