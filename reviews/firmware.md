# bass-(inter)face · prototype v1 — Review: firmware phase (attempt 2)

| | |
|---|---|
| Product | bass-(inter)face |
| Version | prototype v1 (hardware) · firmware 1.0.0 |
| Document | Independent review of the firmware phase, second attempt (replaces the attempt-1 review, verdict FAIL) |
| Reviewer / date | independent reviewer · 2026-11-19 |
| Scope | `firmware/` against SPEC 15, 16, 17, 6, 7, 18–20, deliverable 7; DECISIONS D-101…D-120; assumptions A01, A02, A10, A33, A50–A57; risks F-R1…F-R12 |

## 1. Summary

The blocking finding of attempt 1 (B1: full-speed UAC2 feedback in the one format macOS rejects) is fixed in a
sound way. The macOS path sends a correct 10.14 value in 3 bytes on a 3-byte endpoint, every other host gets
16.16 in 4 bytes, and the descriptor the host was given is always the one the firmware acts on. The guess is
available at the first configuration-descriptor request for macOS, and Windows, Linux and unknown hosts fall
on the default. The TinyUSB patch is small, hash-verified and fails honestly. N1, N2, N4 and N5 are done, N6 is
handed over.

What remains is bench-only: whether the request-order heuristic holds on the real computers, and whether the
PCM1865 pads its I²S slots with zeros. Both are documented as risks with a fallback (F-R10 with two prebuilt
images, F-R12 with a self-disabling check). I found four minor points and no blocker or major finding.

No schematic or PCB change follows from this review.

## 2. What I ran and checked myself

| Check | Result |
|---|---|
| `.venv/bin/python scripts/phase.py check firmware` (log: `out/review_fw2_check.log`) | 3/3 passed, exit 0; four variants built; all four UF2 and `SHA256SUMS` "unchanged" (the committed images are reproduced) |
| `sha256sum -c firmware/release/SHA256SUMS` | 4 × OK |
| Host tests run directly (`firmware/build/host/test_*`) | `test_audio_core`, `test_pcm1865_regs`, `test_descriptors` in the variants 0/0, 1/0, 0/1, 0/2: all pass |
| `scripts/`, `sim/limits.json`, `SPEC.md`, `CLAUDE.md`, `state/` against HEAD | no modification |
| TinyUSB checkout: HEAD, pristine and patched hashes of `audio_device.c/.h` | HEAD `dae3f9a3…`; `git show HEAD:` hashes equal `TUSB_C_ORIG` / `TUSB_H_ORIG` in `build.sh:42-43`; working-tree hashes equal `TUSB_C_PATCHED` / `TUSB_H_PATCHED`; `git diff` is byte-identical to `patches/tinyusb-0.21.0-bass-interface.patch` |
| `third_party/quirk_os_guessing.c/.h` against the TinyUSB 0.18.0 tag (downloaded from GitHub) | byte-identical; prerequisites of the header (bcdUSB ≥ 2.01, BOS present) are met (`usb_descriptors.c:31`, `:226`) |
| picotool commit in `.deps/picotool/picotool-src` | `2041936…`, equals `build.sh:46` |
| Firmware ELF (`arm-none-eabi-nm`, `objdump`) | the application's `tud_audio_feedback_format_cb` is linked (strong symbol at 0x200008cc) and contains both encodings; the weak default is not used |
| TinyUSB 0.21.0 `usbd.c` and `audio_device.c` read for the points the fix relies on | section 4 |
| Own scratch harness: the real `usb_descriptors.c` + `quirk_os_guessing.c` driven with eleven request orders | section 4, table |
| PCM186x datasheet SLAS831D (downloaded from ti.com, text extracted) for the I²S slot padding | section 5 |

## 3. Resolution of the attempt-1 findings

| Finding | Status | Evidence |
|---|---|---|
| **B1** feedback format on macOS | ✅ resolved (bench confirmation open, F-R10) | Two descriptors differing in one byte (`usb_descriptors.c:180-181`, test asserts exactly one difference, 4 vs 3). 10.14 encoding `audio_core.h:71-78`: 48.0 → `00 00 0C`, recomputed (48 × 2¹⁴ = 0x0C0000). Sent with length 3 through the patched `audiod_fb_send()`. Format follows the latched descriptor (`audio.c:329-332`). Build option and two prebuilt fallback images. D-116…D-118, A56, F-R10, README §6, §9, §10 |
| **N1** bit sync taken once | ✅ resolved | second lock on a running clock (`pcm1865.c:162-168`), supervision of delay and padding bits with self-disable (`pcm1865.c:200-221`, `i2s.c:200-210`); D-119, A57, F-R12. See M2 |
| **N2** zero-length OUT packet | ✅ resolved | patch hunk 2: the FIFO write is skipped for 0 bytes, the re-arm below is reached |
| **N3** XSMT edge | ✅ recorded | F-R3 carries the review conclusion and both scope items; R627 stays 10 kΩ |
| **N4** licence files | ✅ resolved | `firmware/LICENSE` (MIT), `firmware/THIRD_PARTY_NOTICES.md` (pico-sdk, TinyUSB + patch, quirk file, newlib/libgcc) |
| **N5** reproducibility | ✅ resolved | pinned compiler is the default (`build.sh:138-171`), `BF_SYSTEM_TOOLCHAIN=1` leaves `release/` untouched; picotool commit checked (`build.sh:211-212`) |
| **N6** register addresses in `docs/04_schematic_notes.md` §8 | ➡ handed to the docs phase | README §12; repeated in section 8 below |
| **N7** declared bench risks | unchanged | F-R1, F-R2, F-R4, F-R5, F-R6, A4 |

## 4. B1 in detail

**Encoding and packet length.** TinyUSB keeps the value as 16.16 frames per USB frame, clamped to 47.0…49.0 at
full speed (`audio_device.c:1574-1575`). `bf_feedback_10_14` shifts right by 2 and writes three bytes little
endian; that is the USB 2.0 §5.12.4.2 format. The patched driver sends exactly the length the hook returns. The
endpoint buffer is allocated for 4 bytes (`audio_device.c:982`) and activated with the descriptor's
`wMaxPacketSize`, so 3 bytes on a 3-byte endpoint and 4 on a 4-byte endpoint are both legal.

**The descriptor served is the one acted on.** `usbd.c:1002` sets `cfg_num` before `process_set_config()`
calls `tud_descriptor_configuration_cb()`, so `tud_mounted()` is already true there and the internal call
returns the variant latched at the host's last read. The audio driver then parses that same variant. A host
that sets the configuration after a reset without reading descriptors again also keeps the previous variant.

**When the guess is available.** `quirk_os_guessing_get()` needs two recorded request types after the last
device-descriptor request. The firmware records the configuration request before it asks.

| Host order after the device descriptor | Result at the first configuration read | At SET_CONFIGURATION |
|---|---|---|
| Windows: configuration → BOS → strings | 4 bytes (guess "unknown", the default) | 4 / 16.16 |
| Linux: BOS → configuration → strings | 4 bytes | 4 / 16.16 |
| macOS: strings → configuration (9 bytes, then full) → BOS | 3 bytes on both reads | 3 / 10.14 |
| macOS: strings → BOS → configuration | 3 bytes | 3 / 10.14 |
| macOS, device descriptor read twice before the strings | 3 bytes | 3 / 10.14 |
| any host: configuration before any string | 4 bytes | 4 / 16.16 |
| SET_CONFIGURATION without any descriptor read | – | 4 / 16.16 |
| macOS, device descriptor read again between configuration read and SET_CONFIGURATION | 3 bytes | 3 / 10.14 (frozen value is used) |
| macOS, then bus reset, then SET_CONFIGURATION without reads | – | 3 / 10.14 kept |
| macOS, then bus reset, then device → configuration **without strings** | **4 bytes** | **4 / 16.16** (M1) |
| macOS, device descriptor read again **between the 9-byte and the full read** | 3, then **4** | **4 / 16.16** (M1) |

The decision is "macOS" only for the order device → string → configuration/BOS. Windows cannot be recognised
before its first configuration read, and the design correctly makes its format the default (D-117). The first
9 bytes are identical in both variants, so a change of guess between the short and the full read cannot give
an inconsistent descriptor; the full read and the format always agree. A hub does not change the order (the
host issues the requests). A virtual machine or KVM switch can; that is in F-R10.

**Patch handling in `build.sh:118-132`.** Already patched (both hashes) → skip. Pristine (both hashes) → `git
apply`, then both hashes checked again. Anything else, including one file patched and one not → stop with the
instruction to run `distclean`. A failed `git apply` stops the build. I confirmed the four hashes and that
the checked-in patch is exactly the diff of the working tree. A stale clone is replaced only when HEAD differs
from the pinned commit, which is the intended behaviour.

## 5. N1 / N2 checked for regressions

- **Can the padding check fire with a healthy ADC?** Only if the PCM1865 does not send zeros after the 24th
  bit. SLAS831D does not say: Figure 45 (I²S) shows nothing after the LSB; "8 bits of padding (zero)" is stated
  only for the 32-bit TDM mode, and Hi-Z only for TDM while not transmitting. A57 says so honestly. If the bits
  are zero, the check cannot fire on any audio content (full scale, −1 and silence are covered by the test).
  If they are not, the check fails in every period and switches itself off after three re-locks, about 0.8 s
  after the ADC has started, normally before a host has opened a stream. See M2 for the one gap.
- **Does a re-lock disturb a running stream?** Yes, by design: `bf_i2s_start()` restarts all three state
  machines and clears the rings, which costs a few milliseconds of silence, one capture resync and one
  playback restart. It only happens when the data is already misaligned (noise), so it is an improvement. The
  second lock at start-up happens before `running` becomes true and cannot touch a stream.
- **Ring access.** The check reads the 16 completed words behind the DMA write position; after a restart the
  rings are zero. No race that could produce a false positive.
- **N2.** With zero bytes the driver now skips the write, re-arms, updates the FIFO-count feedback and calls
  the application callback, whose flush test is harmless for 0 bytes.

## 6. Requirement table

| Req. | Subject | Status | Evidence |
|---|---|---|---|
| 15 | UAC2 descriptor structure: IAD, AC header 2.00, one fixed internal clock source, four terminals, AS interfaces with alt 0 zero-bandwidth, Type I PCM, 3-byte subslot / 24 bit, 48 kHz only | ✅ | `usb_descriptors.c:118-166`, `audio.c:335-380`, `tests/test_descriptors.c` on both descriptor variants |
| 15 | Endpoint sizes inside full-speed limits (OUT 294, IN 588 / 294, feedback 4 or 3; bInterval 1) | ✅ | `tusb_config.h:64-69`; test output: 1061 / 1060 of 1350 byte times |
| 15 | Asynchronous OUT with explicit feedback endpoint, format per host | ✅ | section 4 |
| 15 | Driverless on **Linux** | ✅ plausible | accepts both formats; gets 4 bytes; bench item |
| 15 | Driverless on **Windows 10+** | ✅ plausible, bench risk | 16.16 / 4 bytes is the default and what Windows gets for its request order; 4-channel cluster risk unchanged (F-R2, fallback UF2) |
| 15 | Driverless on **macOS** | ✅ plausible, bench risk | 10.14 / 3 bytes for the documented macOS request order; heuristic and macOS behaviour unproven on hardware (F-R10, fallback `…-fb1014.uf2`); M1 |
| 15 | 96 kHz "preferred" | – | accepted deviation A01 |
| 16 | 2 channels from the computer; to the computer: bass + stereo loopback + documented 4th channel (A10) | ✅ | unchanged from attempt 1: `audio.c:100-104`, register table, channel names |
| 16 / Phil. | No digital mixing or DSP: no feature unit, bit-exact copies, PGA 0 dB | ✅ | descriptor test rejects any unit; `audio_core.h` conversions are shifts; the feedback hook only re-encodes a rate value, not audio |
| 17 | Update over USB without opening the case | ✅ plausible, bench item | unchanged: DFU runtime, bitWillDetach, `main.c:71-87`, Microsoft OS 2.0 set (test passes) |
| 17 | First flash on a blank board | ✅ | README §4; TP601/TP602 recovery |
| 6, 7 | Monitoring independent of firmware; standalone works | ✅ | firmware drives only GPIO14/15; `bf_adc_task()` runs in the main loop without USB (`main.c:141`); the new re-lock state does not depend on USB |
| 18 | No standby logic | ✅ | `main.c:62-65` unchanged |
| 19, 20 | bMaxPower 500 mA; lowest-power clocking | ✅ | test output "bMaxPower 500 mA" in all variants; clk_sys 48 MHz |
| Deliv. 7 | Source with build and flash instructions | ✅ | `build.sh`, README §3–§5; README §9 separates verified from bench items |
| CLAUDE.md | Decisions, assumptions, risks in files; version marking; existing tools first; newest versions; venv; checks not weakened | ✅ | D-116…D-120, A56, A57, F-R10…F-R12, `docs/toolchain.md` N9b; existing `quirk_os_guessing` reused unmodified; TinyUSB stays at the newest release; tests extended, none relaxed (the 4-byte assertion became a per-variant assertion) |

The pin map and the PCM1865 register table were verified pin by pin and bit by bit in attempt 1 and found
correct. `board.h`, `i2s.pio` and `pcm1865_regs.h` pin and register content is unchanged (the register test and
the PIO emulation pass again), so those tables remain valid and are not repeated here.

## 7. Findings

### Blocking

None.

### Non-blocking

**M1 (minor) — A Mac can lose the 3-byte variant on a re-enumeration that does not read strings.**
`firmware/src/usb_descriptors.c:206-208`. The choice is made again on every configuration read while the device
is not configured. If macOS, after a bus reset (wake from sleep, a driver-requested re-enumeration, the return
from the boot loader is a power-up and not affected), reads device → configuration without the string
requests in between, or re-reads the device descriptor between the 9-byte and the full configuration read, the
device answers with 4 bytes / 16.16 (section 4, last two rows; reproduced with the real sources). Whether
macOS ever does this is unknown; the first enumeration after plugging in is the documented order. Covered in
general by F-R10 and the `…-fb1014.uf2` fallback, hence minor.
Fix: (a) docs phase: add "Mac sleep and wake, then repeat the playback test and the `wMaxPacketSize` check" to
the macOS test item. (b) firmware, if the bench shows it: make a "macOS" decision sticky until power-down (a
bus-powered device cannot change its host without losing power; the static variable is then cleared), that is,
after the first SET_CONFIGURATION only switch away from 10.14 when a later enumeration is positively recognised
as Linux or Windows by `quirk_os_guessing_get()`.

**M2 (minor) — The alignment check's self-disable can be defeated by rare false alarms.**
`firmware/src/pcm1865.c:202-213`. `resyncs` is cleared after 100 good periods, and `aligned_ok` is not reset
by a single bad period. If the padding assumption (A57, not confirmed by the datasheet) were violated only
occasionally, re-locks more than 10 s apart would continue for ever, each one a short drop-out, and the
"switched off" line would never appear. A constant violation is handled correctly.
Fix: do not clear `resyncs` while the ADC keeps running (count re-locks since the last ADC start and give up
after three), or require a longer clean interval (minutes). Bench: any `adc: I2S bit alignment lost` line in
the UART log during normal operation is a finding. If the first bring-up shows `alignment check switched
off`, reduce the mask to what the ADC really sends, as F-R12 says.

**M3 (note) — First feedback packet of a stream.** TinyUSB queues the first feedback packet when the
endpoint is opened (`audio_device.c:1248-1252`), before `tud_audio_set_itf_cb()` sets the nominal value
(`:1268`, `audio.c:285`); the value was cleared when the previous stream closed (`:1153`). The first packet can
therefore carry 0. This is upstream behaviour, unchanged from attempt 1 and independent of the format; hosts
ignore out-of-range values. Bench: if the macOS Console shows one feedback warning at each stream start, this is
the cause; a fix would be one more line in the patch (send only when the value is non-zero, or initialise it
to nominal in `audiod_fb_params_prepare`).

**M4 (minor) — README title block date.** `firmware/README.md:8` still says "2026-11-18" although the
document was revised on 2026-11-19 (revision 2 content throughout). Fix: update the date and add "revision 2".

**Carried over, unchanged:** N3 (XSMT edge, F-R3, two scope items), N7 (bench risks F-R1, F-R2, F-R4, F-R5,
F-R6, A4).

## 8. Hand-over

### PCB phase
- No schematic change results from this review. R627 stays 10 kΩ.
- Keep TP601 (BOOT) and TP602 (GND) next to each other and reachable with tweezers when the lid is off; keep
  TP606 (UART TX) and a ground pad reachable for the bring-up log; label them on the silkscreen. The UART log
  matters more now: it is where the alignment check and the stream statistics report.
- Series resistors R619–R622 close to the ADC, R633 close to the RP2040; BCK/LRCK as short point-to-point runs
  to both the RP2040 and the DAC (the timing margins of F-R4 assume clean edges).

### Docs phase (test plan, assembly guide, user documentation)
- First flash needs no tools: a blank board appears as the drive `RPI-RP2`; the unit works as an analog
  device before flashing.
- Four images exist; describe when to use each: normal, `…-2in2out` (Windows rejects the 4-channel format),
  `…-fb1014` (Mac playback fails or clicks; right for macOS and Linux, wrong for Windows), `…-fb1616` (Windows
  shows a 3-byte feedback endpoint; wrong for macOS).
- Test order Linux → macOS → Windows. macOS playback for 10 minutes without drop-outs is its own item
  (README §10), including the check that endpoint `0x81` has `wMaxPacketSize` 3 on the Mac and 4 on Linux and
  Windows. Add: repeat after Mac sleep/wake (M1), and once through a USB hub.
- iPadOS/iOS and Android hosts are not covered by SPEC 15 and are untested; say so if they are mentioned.
- UART log items: `adc: configured …` on a charger (standalone); no `adc: I2S bit alignment lost` and no
  `alignment check switched off` line (F-R12, M2); no `underruns` / `restarts` / `resyncs` lines during the
  10-minute tests.
- Scope items: XSMT and DAC output at stream start/stop and at a supervisor mute (Q627) with signal playing;
  BCK against DOUT/DIN at the RP2040 pins.
- Windows: if the device shows Code 10 or no input, flash the 2-in/2-out UF2 (README §10).
- **N6:** `docs/04_schematic_notes.md` §8 names the divider registers "0x25–0x27"; correct are 0x21–0x23
  (DSP1, DSP2, ADC dividers), 0x26, 0x27 (BCK, LRCK) and 0x28 (PLL). Cite the table in `firmware/README.md` §8.
- Risks document: F-R10 (host guess), F-R11 (local TinyUSB patch), F-R12 (padding assumption) belong in the
  "verify on the bench" list, not in "must be fixed before ordering": all three are firmware-only and can be
  changed after the boards exist.
- User documentation: 48 kHz only; no volume control from the computer; channel list; update needs
  `dfu-util`; recovery of a firmware that no longer enumerates needs the case opened once (A4); USB IDs are
  test IDs (F-R6); licences in `firmware/LICENSE` and `firmware/THIRD_PARTY_NOTICES.md`.

### Firmware (no further attempt required)
- M1 (b), M2 and M3 are small changes to make when the board is on the bench and the logs show what the
  hosts and the ADC really do. M4 is a one-line edit.

## 9. Verdict

B1 is resolved; N1, N2, N4, N5 are done and N3, N6, N7 are recorded or handed over. No blocker and no major
finding. The remaining uncertainties need the assembled board and each has a documented fallback.

VERDICT: PASS
