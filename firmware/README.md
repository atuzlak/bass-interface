# bass-(inter)face · prototype v1 — Firmware

| | |
|---|---|
| Product | bass-(inter)face |
| Version | prototype v1 (hardware, cost-first revision) · firmware 2.0.0 |
| Document | Firmware: source, build, first flash, update over USB, test procedure (SPEC 15, 16, 17, deliverable 7) |
| Phase / date | firmware · 2026-11-20 |
| Target | RP2040 (U604), Puya P25Q16SH flash (U605), 12 MHz crystal (Y601), 2 × PCM1808 ADC (U601, U602), PCM5102A DAC (U603) |
| Design note | `docs/06_firmware_notes.md`: descriptors, clock tree, PIO/I²S, pin map check, rate matching, buffers, mute sequencing, what was tested and what was not |

The firmware turns the RP2040 into a driverless USB Audio Class 2.0 device: 2 channels from the computer,
4 channels to the computer, 24 bit, 48 kHz. It is built on the Raspberry Pi **pico-sdk 2.3.1** and
**TinyUSB 0.21.0** (existing, proven stacks), the latter with a small checked-in patch (`patches/`).

**The firmware is not in the monitoring path.** Bass to headphones and line outputs, the meter, all muting and the
power sequencing are analog circuits. They work with a blank flash, with a crashed firmware, in the boot loader
and on a USB charger without a computer (SPEC 6, 7). The converters are strapped by pins and need no set-up. The
only analog-side signal the firmware drives is the DAC's un-mute pin, and the DAC only feeds the "computer" end of
the Mix pot.

**Nothing in this document has been run on hardware: there is no board yet.** The firmware has been compiled and
its logic tested on the build computer; `docs/06_firmware_notes.md` §10 separates exactly what was compiled, what was
tested by which means, and what has to be checked on the first unit.

## 1. Quick start

Built firmware is in `release/`:

| File | What |
|---|---|
| `release/bass-interface-prototype-v1-fw2.0.0.uf2` | **the firmware**: 4 capture channels (plus a 2-channel format), 2 playback channels |
| `release/bass-interface-prototype-v1-fw2.0.0-2in2out.uf2` | fallback: 2 capture + 2 playback channels only (section 8) |
| `release/bass-interface-prototype-v1-fw2.0.0-fb1014.uf2` | fallback: playback feedback always in the macOS format (10.14, 3 bytes) |
| `release/bass-interface-prototype-v1-fw2.0.0-fb1616.uf2` | fallback: playback feedback always in the Windows format (16.16, 4 bytes) |
| `release/SHA256SUMS` | checksums of all four |
| `LICENSE`, `THIRD_PARTY_NOTICES.md` | licence of the firmware (MIT) and of the pico-sdk / TinyUSB code inside the UF2 files |

The three fallback files exist because no host could be tried: each removes one assumption about how an operating
system treats the device. You only need them if the test procedure in section 8 says so.

First flash of a new board: section 4. Later updates over USB with the case closed: section 5.

## 2. What is in this folder

| Path | Content |
|---|---|
| `build.sh` | fetches the pinned SDK and compiler, applies the TinyUSB patch, runs the host tests, builds all variants, runs the PIO programs in an emulator, checks the images |
| `CMakeLists.txt`, `pico_sdk_import.cmake` | CMake project (the import file is the unmodified one from the pico-sdk) |
| `boards/bass_interface.h` | pico-sdk board definition: flash, crystal, UART pins, **system PLL settings** |
| `src/board.h` | pin map, audio format, version strings |
| `src/clock_plan.h` | the audio clock tree as numbers, checked at compile time |
| `src/main.c` | start-up, main loop, DFU detach, watchdog, fault handler |
| `src/usb_descriptors.c/.h`, `src/tusb_config.h` | USB descriptors (UAC2 + DFU runtime + Microsoft OS 2.0) and TinyUSB configuration |
| `src/audio.c/.h` | USB audio callbacks, capture packet assembly, playback buffer, DAC un-mute |
| `src/audio_core.h` | hardware-independent sample conversion and rate-matching rules (also compiled into the host tests) |
| `src/i2s.pio`, `src/i2s.c/.h` | I²S clock master and data interface: clock output, PIO programs, DMA ring buffers, supervisor |
| `src/log.c/.h`, `src/log_core.h` | bring-up log on UART0 that never waits for the UART (RAM ring, drained by the main loop) |
| `third_party/quirk_os_guessing.c/.h` | host OS guess from the descriptor request order (unmodified from TinyUSB 0.18.0, MIT) |
| `patches/` | patch to TinyUSB 0.21.0 (feedback format hook, re-arm after an empty packet) and its description |
| `tests/` | host tests and the PIO emulation (section 7) |
| `99-bass-interface.rules` | optional Linux udev rule for updates without `sudo` |
| `release/` | built UF2 files |
| `.deps/`, `build/` | downloads and build trees, created by `build.sh`, git-ignored |

## 3. Building

```bash
cd firmware
bash build.sh
```

Requirements on the build computer (Linux or macOS; on Windows use WSL2): `bash`, `git`, `curl`, `tar`,
`sha256sum` or `shasum`, `cmake` ≥ 3.13, `make` or `ninja`, a native C/C++ compiler (`gcc`/`clang`), `python3`.
On Debian/Ubuntu: `sudo apt install git curl cmake make gcc g++ python3`. Nothing else is installed system-wide.

What the script does:

1. Fetches into `firmware/.deps/` (about 1.4 GB, git-ignored), each verified against a pinned commit or checksum.
   A complete `.deps/` from an earlier run is used as it is, without network access.

   | Component | Version | Verified by |
   |---|---|---|
   | pico-sdk | 2.3.1 | commit `079c6f39023649b154152db30f1d781e884879bc` |
   | TinyUSB | 0.21.0 (used instead of the older copy inside the SDK) | commit `dae3f9a366bfcddbf9dcf1b48d7500286a849539` |
   | TinyUSB patch | `patches/tinyusb-0.21.0-bass-interface.patch` | SHA-256 of the two touched files before and after; the build stops if it does not apply |
   | picotool | 2.3.1, fetched and built by the pico-sdk (UF2 conversion) | commit `2041936441b48a3cc53ae3da9e805229fe8f4e18` |
   | xPack GNU Arm Embedded GCC | 15.2.1-1.1 (GCC 15.2.1, newlib) | SHA-256 of the archive |

   The pinned compiler is always used, because only it reproduces `release/SHA256SUMS`.
   `BF_SYSTEM_TOOLCHAIN=1 bash build.sh` builds with an installed `arm-none-eabi-gcc` instead; the files in
   `release/` are then left untouched.
2. Compiles and runs the host tests (section 7). A failing test stops the build.
3. Builds the four firmware variants (`build/fw/`, `build/fw-2in2out/`, `build/fw-fb1616/`, `build/fw-fb1014/`).
   Compiler warnings in `src/`, `third_party/` or the patched TinyUSB audio driver stop the build.
4. Runs the PIO programs in an emulator (needs the project's Python venv `../.venv`; skipped with a clear
   message if it does not exist).
5. Checks the UF2 files (block structure, RP2040 family ID, flash range, version strings) and copies them to
   `release/`.

A first run takes a few minutes (downloads), later runs about one minute. `bash build.sh clean` removes the build
trees, `bash build.sh distclean` also the downloads. The build is reproducible: a fixed `SOURCE_DATE_EPOCH`, no
absolute paths in the image; with the pinned compiler the checksums in `release/SHA256SUMS` are reproduced.

Build options (CMake cache variables; edit the `build_variant` calls in `build.sh` or call CMake yourself):

| Option | Default | Meaning |
|---|---|---|
| `BF_CAPTURE_2CH_ONLY` | `OFF` | `ON` builds the 2-in/2-out fallback firmware |
| `BF_ALT2_FIRST_CHANNEL` | `0` | which ADC channels the 2-channel capture format carries: `0` = bass + bass pre-gain, `2` = loopback L/R |
| `BF_FEEDBACK_FORMAT` | `0` | playback feedback endpoint: `0` = chosen by host, `1` = always 16.16 / 4 bytes, `2` = always 10.14 / 3 bytes |

The system clock is not an option: 61.44 MHz is what makes the converter clocks exact (`src/clock_plan.h`).

## 4. First flash (blank board)

A blank RP2040 with an empty flash starts its mask-ROM USB boot loader by itself. Nothing has to be opened or
bridged for the first flash, and no programmer is needed.

1. Connect the board (or the finished unit) to a computer with a USB-C **data** cable.
2. A drive named **`RPI-RP2`** appears (Windows, macOS and Linux; no driver).
3. Copy `release/bass-interface-prototype-v1-fw2.0.0.uf2` onto that drive.
4. The drive disappears, the unit restarts and shows up as the audio device **bass-(inter)face prototype v1**.

The analog path works before, during and after this: the bass is audible in the headphones the whole time.

If no drive appears on a blank board: check +3V3, the 12 MHz crystal (Y601), the USB series resistors (R621, R622)
and the flash (U605). The boot loader needs none of the audio parts.

Alternative with `picotool` (a distribution package such as `apt install picotool`, or the binary from the
Raspberry Pi "pico-sdk-tools" releases; the copy that `build.sh` builds has no USB support):
`picotool load -x release/bass-interface-prototype-v1-fw2.0.0.uf2`.

## 5. Firmware update over USB, case closed (SPEC 17)

The running firmware has a standard **DFU runtime interface**. The DFU request `DFU_DETACH` makes it mute the
DAC, stop the converter clocks and restart into the RP2040 ROM boot loader; the new firmware is then written as a
UF2 file exactly as in section 4. The download itself therefore uses the boot loader's drive, not the DFU download
protocol (assumption A02): the boot loader is in mask ROM and cannot be damaged by a failed update.

Tool: `dfu-util` (existing tool; Linux `apt install dfu-util`, macOS `brew install dfu-util`,
Windows: the `dfu-util` binary release from dfu-util.sourceforge.net).

```bash
# 1. detach: the unit leaves the bus and comes back as the drive RPI-RP2
dfu-util -d 1209:0001 -e          # 1209:0002 if the 2-in/2-out fallback firmware is running
# 2. copy the new firmware (path of the drive depends on the system)
cp release/bass-interface-prototype-v1-fw2.0.0.uf2 /media/$USER/RPI-RP2/      # Linux
cp release/bass-interface-prototype-v1-fw2.0.0.uf2 /Volumes/RPI-RP2/          # macOS
copy release\bass-interface-prototype-v1-fw2.0.0.uf2 E:\                      # Windows (drive letter of RPI-RP2)
```

| System | What is needed |
|---|---|
| **Linux** | `dfu-util` needs access to the device: run step 1 with `sudo`, or install `99-bass-interface.rules` once |
| **macOS** | works as it is |
| **Windows 10 / 11** | the firmware carries Microsoft OS 2.0 descriptors that make Windows load its WinUSB driver for the DFU interface by itself, so `dfu-util.exe` works without Zadig. If it reports "Cannot open DFU device" nevertheless: update from a Mac or Linux computer, or use Zadig once to assign WinUSB to "bass-(inter)face prototype v1 firmware … (DFU runtime)" (interface 3) |

- Stop audio applications first; the audio device disappears from the computer during the update. The bass stays
  audible in the headphones; the computer's playback is muted.
- If the update is interrupted, the unit simply stays in the boot loader (drive `RPI-RP2`): copy the file again.
- After the update, check the version: the DFU interface string and the UART start-up line carry
  `firmware <version>`; `bcdDevice` is the same number (`lsusb -v -d 1209:0001 | grep -e bcdDevice -e iInterface`).

**Recovery when the firmware no longer enumerates** (should not be needed): open the case, bridge the test pads
**TP601 (BOOT)** and **TP602 (GND)** with tweezers while plugging in USB. The boot loader starts regardless of the
flash content. Then continue with section 4. TP603 (RUN) to ground resets the RP2040.

## 6. Versions

| What | Value | Where it shows |
|---|---|---|
| Hardware | `prototype v1` | USB product string "bass-(inter)face prototype v1", UART start-up line, PCB silkscreen |
| Firmware | `2.0.0` | file name, DFU interface string "bass-(inter)face prototype v1 firmware 2.0.0 (DFU runtime)", UART start-up line, `bcdDevice` 2.00, `picotool info` |

Firmware 1.0.0 was written for the earlier premium design (PCM1865 codec with I²C set-up; git tag `premium-v1`)
and was never flashed to a board. 2.0.0 is the first firmware for the cost-first board of prototype v1; the major
number changed because the two do not run on each other's hardware. To make a new version, change `BF_FW_VERSION`
and `BF_FW_BCD` in `src/board.h`, `FW_NAME` and `SOURCE_DATE_EPOCH` in `build.sh` and the version in
`CMakeLists.txt`; `build.sh` checks that the version string is in the image.

USB IDs: `1209:0001` (`1209:0002` for the 2-in/2-out variant) are the pid.codes *test* IDs. They are fine on the
bench; before a unit is given to anyone else, request a PID (pid.codes is free for open hardware) and change
`BF_USB_VID/PID` in `src/usb_descriptors.h`.

## 7. Tests that run on the build computer

All of them run in `build.sh`; none needs hardware.

| Test | What it checks |
|---|---|
| `tests/test_audio_core.c` | sample formats ADC → USB → DAC bit-exact; feedback value encodings (16.16, and 10.14 in 3 bytes over the whole legal range); bit-slip detection rule; ring arithmetic; capture packet sizing in a closed-loop simulation (clock offsets 0 … ±1000 ppm, 60 s each, with interrupt-latency jitter); playback write position against main-loop periods of 0.1 … 2.5 ms |
| `tests/test_clock_plan.c` | the clock tree: 12 MHz × 128 ÷ 25 = 61.44 MHz inside the RP2040 PLL limits, MCLK / BCK / LRCK exact integer divisions, converter requirements (256 fs, 64 fs, BCK pulse width); searches every legal PLL setting (reference dividers 1 and 2) |
| `tests/test_log.c` | the log ring (never blocks, whole lines, drops counted), the drain rule against a UART model, and the main-loop pause a log call may cause against the 3 ms the DAC ring is written ahead: reproduces the fault of a blocking log line (12 playback restarts in 125 s) and shows none with the log budget |
| `tests/test_descriptors.c` | compiles the real `usb_descriptors.c` and walks the descriptors as a host does: lengths, interface and alternate-setting order, endpoints, channel counts, 24 bit in 3 bytes, clock and terminal topology, bMaxPower, strings, DFU descriptor, BOS and Microsoft OS 2.0 set, bus-time budget; both feedback-endpoint variants, the 2-in/2-out variant and the host-dependent choice with the real `quirk_os_guessing.c` |
| `tests/test_pio_i2s.py` | the assembled PIO programs in the existing `rp2040-pio-emulator`: clock generation (BCK, LRCK, 50 % duty, edges), I²S framing as a DAC reads it, set-up and hold; the receive program against a PCM1808 model over the datasheet's output-delay range and for starts at 37 instants inside a running frame |

## 8. Test procedure on the first unit

Connect a UART adapter (3.3 V, 115 200 baud 8N1) to the test pads TP606 (TX) and TP602 (GND) if possible. Expected
at power-up:

```
bass-(inter)face prototype v1 - firmware 2.0.0, clk_sys 61440000 Hz
i2s: clocks started (MCLK 12288000 Hz, BCK 3072000 Hz, LRCK 48000 Hz)
usb: configured
```

`usb: suspended` / `usb: resumed` follow the computer's sleep state. Other lines appear only when something went
wrong (`i2s: receive bit alignment lost`, or the statistics line, at most every 10 s):

```
audio: pb under=0 restart=0 cap resync=0 short=0 stall=0 i2s relock=0 restart=0 loop max=1830 us log drop=0
```

`loop max` is the longest main-loop pass since the last line; the line is printed when it exceeded 1500 µs or a
counter changed. It must stay well below 3000 µs (`docs/06_firmware_notes.md` §7.1). The log never delays the audio:
lines are buffered in RAM and sent as the UART has room; if the buffer overflows, lines are dropped and counted
(`log drop`).

**Before any computer test: scope and counter (5 minutes).** GPIO21 / R623: 12.288 MHz, about 50 % duty.
GPIO10 / R624: 3.072 MHz. GPIO11 / R625: 48.000 kHz. `DAC_XSMT` (R616 / R617): 0 V; about 3.2 V only while the
computer plays.

**Signals:** play a bass, or feed a 1 kHz sine of 0 dBu (0.775 V RMS) into the input with Gain at minimum and the
pad off: channel 1 then shows about −9.6 dBFS, channel 2 about −14.6 dBFS.

**All systems**
1. Plug in. The bass must be audible in the headphones immediately and independently of everything below.
2. The device appears as "bass-(inter)face prototype v1" with one output (2 channels) and one input (4 channels),
   48 kHz, 24 bit.
3. Record all four inputs for 10 minutes while playing a 1 kHz tone to the output, Mix at centre. Check:
   no clicks or drop-outs; channel 1 = bass after Gain, 2 = bass before pad and Gain, 3/4 = what is heard
   (bass + tone); the UART shows no `i2s:` error line, and in the `audio:` statistics no `restart`, `resync`,
   `short` or `stall` count and no rising `under` count while audio runs (one `under` when playback is stopped
   is normal: the host stops sending before it closes the stream).
4. Play a 1 kHz tone at 0 dBFS, Mix fully at "computer": measure the line output; start and stop playback ten
   times, unplug and re-plug USB, put the computer to sleep and wake it: listen for clicks (DAC mute).
   With a DAW project open and playing, sleep and wake the computer: playback and recording must continue (or
   resume when the application reopens the device); note which.
   Play for 10 minutes and listen for a repeating click; `restart` must stay 0 and `loop max` below 1500 µs.
5. Latency (optional): loop the line output back into the bass input and measure the round trip in a DAW.
6. Update test: section 5, then check that the audio device comes back.

**Linux**
```bash
lsusb -v -d 1209:0001 | less                 # descriptors as the host sees them
cat /proc/asound/cards; cat /proc/asound/card*/stream0     # formats; "Momentary freq = 48000 Hz" while playing
arecord -D hw:CARD=<name> -c 4 -r 48000 -f S24_3LE -d 30 test.wav
speaker-test -D hw:CARD=<name> -c 2 -r 48000 -F S24_3LE -t sine -f 1000
dmesg | tail                                  # no "clock source ... is not valid", no feedback warnings
```
(The ALSA card name is derived from the product string; take the actual one from `aplay -l`.)

**macOS**: *Audio MIDI Setup* → the device shows "4 ch 24-bit Integer 48,0 kHz" (and a 2-channel format) for
input, "2 ch 24-bit" for output, with the channel names. Record in any DAW or QuickTime.

*macOS playback is its own test item:*
1. Play music or a 1 kHz tone to the device for **10 minutes**, Mix at "computer".
2. Pass: no clicks or drop-outs; in the UART statistics `under` and `restart` do not rise while playing.
3. Check what the Mac was given: `ioreg -p IOUSB -l -w0 | grep -i -A40 "bass-(inter)face"` or `lsusb -v`
   (Homebrew `usbutils`): endpoint `0x81` must have `wMaxPacketSize` **3**.
4. If it shows 4, or playback fails: the host guess was wrong on this macOS version. Flash `…-fb1014.uf2` and
   repeat; note the macOS version.

On **Linux** and **Windows** the same endpoint must show `wMaxPacketSize` 4 (`lsusb -v -d 1209:0001`, *USB Device
Tree Viewer*); if Windows shows 3, flash `…-fb1616.uf2`.

**Windows 10 / 11** (expected, not seen): *Device Manager* → "bass-(inter)face prototype v1" under *Sound, video
and game controllers* with the driver `usbaudio2.sys`, no warning sign; a WinUSB device entry for the DFU
interface. *Sound settings* → input format "4 channel, 24 bit, 48000 Hz". Record with a DAW through WASAPI.
If the device shows a warning sign (Code 10) or no input: note the event log entry of `usbaudio2`, then flash the
**2-in/2-out fallback firmware** (`…-2in2out.uf2`; it uses PID 0002 so Windows does not reuse cached descriptors)
and repeat. If the fallback works and the normal firmware does not, the 4-channel format is the cause; the
loopback channels are then unavailable on Windows until a firmware fix, bass recording works. Building the
fallback with `BF_ALT2_FIRST_CHANNEL=2` gives loopback L/R instead of the two bass channels.

**Standalone (charger or power bank, no computer):** bass in the headphones and line outputs as usual; on the UART
the `i2s: clocks started` line appears although USB never enumerates; `DAC_XSMT` stays at 0 V.

## 9. Known limitations

- **48 kHz only** (assumption A01). Projects at other rates are resampled by the operating system.
- **No volume control from the computer**, by design: there is no feature unit, because the product has no digital
  volume, mute or mixing (SPEC 16). macOS shows a fixed output level.
- **The playback feedback format is chosen by guessing the host** (`docs/06_firmware_notes.md` §6). The guess is a
  heuristic outside the USB specification; two fallback firmwares with a fixed format exist.
- **The optional 12.288 MHz oscillator X601 is not supported by firmware 2.0.0.** With X601 and R629 fitted, MCLK
  would come from the oscillator while BCK and LRCK still come from the RP2040's crystal: the two are not
  synchronous, and the PCM1808 would drop or repeat samples or re-synchronise with a mute, periodically. Do not fit X601 without a firmware
  that derives BCK and LRCK from it (`docs/06_firmware_notes.md` §3.4).
- **USB suspend does not reduce the supply current** (about 0.24 A, almost all of it analog): the unit has no
  standby by design (SPEC 18). On suspend the firmware stops the streams and mutes the DAC, nothing else.
- The UART log cannot delay the audio: lines are formatted into a RAM buffer and sent as the UART has room
  (`src/log.c`). The price: under a burst of events lines can be dropped (counted as `log drop`), and the last
  lines before a watchdog reset may not reach the UART.
