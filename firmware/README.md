# bass-(inter)face · prototype v1 — Firmware

| | |
|---|---|
| Product | bass-(inter)face |
| Version | prototype v1 (hardware) · firmware 1.0.0 |
| Document | Firmware: source, build, flash, update, test (SPEC 15, 16, 17, deliverable 7) |
| Phase / date | firmware · 2026-11-18 |
| Target | RP2040 (U605) with W25Q16JV flash, PCM1865 ADC (U603), PCM5102A DAC (U604) |

The firmware turns the RP2040 into a driverless USB Audio Class 2.0 device: 2 channels from the computer,
4 channels to the computer, 24 bit, 48 kHz. It is built on the Raspberry Pi **pico-sdk 2.3.1** and
**TinyUSB 0.21.0** (existing, proven stacks; decision D-101), the latter with a small checked-in patch
(`patches/`, decision D-116).

**The firmware is not in the monitoring path.** Bass to headphones and line outputs, the meter, all muting and the
power sequencing are analog circuits. They work with a blank flash, with a crashed firmware, in the boot loader
and on a USB charger without a computer (SPEC 6, 7). The only analog-side signal the firmware drives is the
DAC's un-mute pin, and the DAC only feeds the "USB" end of the Mix pot.

Nothing in this document has been run on hardware yet: there is no board. Section 9 lists exactly what was
verified by build and tests and what remains to be checked on the bench.

## 1. Quick start

A built firmware is in `release/`:

| File | What |
|---|---|
| `release/bass-interface-prototype-v1-fw1.0.0.uf2` | normal firmware: 4 capture channels (plus a 2-channel format), 2 playback channels |
| `release/bass-interface-prototype-v1-fw1.0.0-2in2out.uf2` | fallback firmware: 2 capture + 2 playback channels only (section 10) |
| `release/bass-interface-prototype-v1-fw1.0.0-fb1014.uf2` | fallback firmware: playback feedback always in the macOS format (10.14, 3 bytes), section 6 |
| `release/bass-interface-prototype-v1-fw1.0.0-fb1616.uf2` | fallback firmware: playback feedback always in the Windows format (16.16, 4 bytes) |
| `release/SHA256SUMS` | checksums of all four |
| `LICENSE`, `THIRD_PARTY_NOTICES.md` | licence of the firmware (MIT) and of the pico-sdk / TinyUSB code inside the UF2 files |

First flash of a new board: section 4. Later updates over USB with the case closed: section 5.

## 2. What is in this folder

| Path | Content |
|---|---|
| `build.sh` | fetches the pinned SDK/compiler, runs the host tests, applies the TinyUSB patch, builds all variants, checks the images |
| `CMakeLists.txt`, `pico_sdk_import.cmake` | CMake project (the import file is the unmodified one from the pico-sdk) |
| `boards/bass_interface.h` | pico-sdk board definition (flash, crystal, UART pins) |
| `src/board.h` | pin map and audio constants |
| `src/main.c` | start-up, main loop, DFU detach, watchdog |
| `src/usb_descriptors.c/.h`, `src/tusb_config.h` | USB descriptors (UAC2 + DFU runtime + Microsoft OS 2.0) and TinyUSB configuration |
| `src/audio.c/.h` | USB audio callbacks, capture packet assembly, playback buffer, DAC un-mute |
| `src/audio_core.h` | hardware-independent sample conversion and rate-matching rules (also compiled into the host tests) |
| `src/i2s.pio`, `src/i2s.c/.h` | I²S slave in PIO, DMA ring buffers |
| `src/pcm1865.c/.h`, `src/pcm1865_regs.h` | ADC register plan, bring-up state machine, clock supervision |
| `third_party/quirk_os_guessing.c/.h` | host OS guess from the descriptor request order (unmodified from TinyUSB 0.18.0, MIT) |
| `patches/` | patch to TinyUSB 0.21.0 (feedback format hook, re-arm after an empty packet) and its description |
| `tests/` | host tests (section 9) |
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

1. Fetches into `firmware/.deps/` (about 1.5 GB, git-ignored), each verified against a pinned commit or checksum:

   | Component | Version | Verified by |
   |---|---|---|
   | pico-sdk | 2.3.1 | commit `079c6f39023649b154152db30f1d781e884879bc` |
   | TinyUSB | 0.21.0 (used instead of the 0.18.0 inside the SDK) | commit `dae3f9a366bfcddbf9dcf1b48d7500286a849539` |
   | TinyUSB patch | `patches/tinyusb-0.21.0-bass-interface.patch` | SHA-256 of the two touched files before and after; the build stops if it does not apply |
   | picotool | 2.3.1, fetched and built by the pico-sdk (UF2 conversion) | commit `2041936441b48a3cc53ae3da9e805229fe8f4e18` |
   | xPack GNU Arm Embedded GCC | 15.2.1-1.1 (GCC 15.2.1, newlib) | SHA-256 of the archive |

   The pinned compiler is always used, because only it reproduces `release/SHA256SUMS`.
   `BF_SYSTEM_TOOLCHAIN=1 bash build.sh` builds with an installed `arm-none-eabi-gcc` instead; the files in
   `release/` are then left untouched.
2. Compiles and runs the host tests (section 9). A failing test stops the build.
3. Builds the four firmware variants (`build/fw/`, `build/fw-2in2out/`, `build/fw-fb1616/`, `build/fw-fb1014/`).
   Compiler warnings in `src/`, `third_party/` or the patched TinyUSB audio driver stop the build.
4. Runs the PIO programs in an emulator (needs the project's Python venv `../.venv`; skipped with a clear
   message if it does not exist).
5. Checks the UF2 files (block structure, RP2040 family ID, flash range) and copies them to `release/`.

A first run takes a few minutes (downloads), later runs about 2 minutes. `bash build.sh clean` removes the build
trees, `bash build.sh distclean` also the downloads. The build is reproducible: a fixed `SOURCE_DATE_EPOCH`, no
absolute paths in the image; with the pinned compiler the checksums in `release/SHA256SUMS` are reproduced.

Build options (CMake cache variables; edit the `build_variant` calls in `build.sh` or call CMake yourself):

| Option | Default | Meaning |
|---|---|---|
| `BF_CAPTURE_2CH_ONLY` | `OFF` | `ON` builds the 2-in/2-out fallback firmware |
| `BF_ALT2_FIRST_CHANNEL` | `0` | which ADC channels the 2-channel capture format carries: `0` = bass + bass pre-gain, `2` = loopback L/R |
| `BF_SYS_CLOCK_KHZ` | `48000` | RP2040 system clock; raise only if the bench shows I²S timing problems (section 8) |
| `BF_FEEDBACK_FORMAT` | `0` | playback feedback endpoint: `0` = chosen by host (section 6), `1` = always 16.16 / 4 bytes, `2` = always 10.14 / 3 bytes |

## 4. First flash (blank board)

A blank RP2040 with an empty flash starts its mask-ROM USB boot loader by itself. Nothing has to be opened or
bridged for the first flash, and no programmer is needed.

1. Assemble nothing special; connect the board (or the finished unit) to a computer with a USB-C data cable.
2. A drive named **`RPI-RP2`** appears (Windows, macOS and Linux; no driver).
3. Copy `release/bass-interface-prototype-v1-fw1.0.0.uf2` onto that drive.
4. The drive disappears, the unit restarts and shows up as the audio device **bass-(inter)face**.

The analog path works before, during and after this (the bass is audible in the headphones the whole time).

If no drive appears on a blank board: check the 12 MHz crystal, +3V3, the USB series resistors and the flash;
`picotool info` (below) tells whether the boot loader is reachable.

Alternative with `picotool` (built by `build.sh` in `.deps/picotool/picotool/`, needs libusb to talk to a
device, which the SDK-built copy does not have; use a distribution package such as `apt install picotool`
or the binary from the Raspberry Pi "pico-sdk-tools" releases): `picotool load -x release/…fw1.0.0.uf2`.

## 5. Firmware update over USB, case closed (SPEC 17)

The running firmware has a standard **DFU runtime interface**. The DFU request `DFU_DETACH` makes it mute the
DAC and restart into the RP2040 ROM boot loader; the new firmware is then written as a UF2 file exactly as in
section 4. The download itself therefore uses the boot loader's drive, not the DFU download protocol
(assumption A02): the boot loader is in mask ROM and cannot be damaged by a failed update.

Tool: `dfu-util` (existing tool; Linux `apt install dfu-util`, macOS `brew install dfu-util`,
Windows: the `dfu-util` binary release from dfu-util.sourceforge.net).

```bash
# 1. detach: the unit leaves the bus and comes back as the drive RPI-RP2
dfu-util -d 1209:0001 -e          # 1209:0002 if the 2-in/2-out fallback firmware is running
# 2. copy the new firmware (path of the drive depends on the system)
cp release/bass-interface-prototype-v1-fw1.0.0.uf2 /media/$USER/RPI-RP2/      # Linux
cp release/bass-interface-prototype-v1-fw1.0.0.uf2 /Volumes/RPI-RP2/          # macOS
copy release\bass-interface-prototype-v1-fw1.0.0.uf2 E:\                      # Windows (drive letter of RPI-RP2)
```

- **Linux:** `dfu-util` needs access to the device: run step 1 with `sudo`, or install `99-bass-interface.rules`.
- **macOS:** works as is.
- **Windows 10/11:** the firmware carries Microsoft OS 2.0 descriptors that make Windows load its WinUSB
  driver for the DFU interface automatically, so `dfu-util.exe` works without Zadig. If it reports
  "Cannot open DFU device" nevertheless, update from a Mac or Linux computer, or use Zadig once to assign
  WinUSB to "bass-(inter)face … (DFU runtime)" (interface 3).
- Stop audio applications first; the audio device disappears during the update.
- If the update is interrupted, the unit simply stays in the boot loader (drive `RPI-RP2`): copy the file again.

**Recovery when the firmware no longer enumerates** (should never be needed; risk A4): open the case, bridge
the test pads **TP601 (BOOT)** and **TP602 (GND)** with tweezers while plugging in USB. The boot loader starts
regardless of the flash content. Then continue with section 4.

## 6. The USB device

Full-speed composite device, VID:PID `1209:0001` (pid.codes test ID, see section 11), strings
manufacturer "bass-(inter)face project", product **"bass-(inter)face"**, audio function
"bass-(inter)face prototype v1", serial number = unique ID of the flash chip, `bcdDevice` 1.00,
**bMaxPower 500 mA** (assumption A33), bus powered.

| Interface | Class | Function |
|---|---|---|
| 0 | Audio 2.0, AudioControl | one clock source (internal, fixed 48 000 Hz), four terminals, **no feature unit** |
| 1 | Audio 2.0, AudioStreaming | playback: alt 1 = 2 channels, 24 bit in 3-byte subslots, isochronous OUT `0x01` (asynchronous, 294 bytes) + explicit feedback IN `0x81` (every frame; **4 bytes in 16.16 format, or 3 bytes in 10.14 format for macOS**, see below) |
| 2 | Audio 2.0, AudioStreaming | capture, isochronous IN `0x82` (asynchronous): alt 1 = 4 channels (588 bytes), alt 2 = 2 channels (294 bytes) |
| 3 | DFU 1.1 runtime | `DFU_DETACH` → ROM boot loader; WinUSB via Microsoft OS 2.0 descriptors |

**Feedback endpoint format depends on the host (review B1, decision D-117).** The playback direction is
asynchronous: the device tells the host through the feedback endpoint how many samples per millisecond it wants.
For a full-speed device the hosts disagree about the format of that value:

| Host | Expects | Source |
|---|---|---|
| macOS | 10.14 fixed point in a **3-byte** endpoint | USB 2.0 §5.12.4.2; a 4-byte 16.16 value is misread (48 becomes 192) and playback fails: TinyUSB issue #4264 |
| Windows 10/11 (`usbaudio2.sys`) | 16.16 in a **4-byte** endpoint at every speed | TinyUSB 0.18.0 driver notes |
| Linux | accepts both | – |

The firmware therefore has two configuration descriptors that differ in one byte (the feedback endpoint's
`wMaxPacketSize`, 4 or 3) and picks one during enumeration by guessing the host from the order in which it
requests descriptors (`third_party/quirk_os_guessing.c`: Windows asks device → configuration → BOS, Linux device →
BOS → configuration, macOS device → strings → configuration/BOS). **macOS gets 3 bytes / 10.14; Windows, Linux and
every host that is not recognised get 4 bytes / 16.16.** The choice is frozen while the device is configured and
made again after a bus reset. The feedback value itself is the same number in both cases; only its encoding
differs (`audio_core.h`, `bf_feedback_10_14`).

The guess is a heuristic and has not been tried on hardware (risk F-R10). If playback on a Mac clicks or does not
start, flash `…-fb1014.uf2` (always 10.14 / 3 bytes: right for macOS and Linux, wrong for Windows); if Windows
playback fails after a wrong guess, `…-fb1616.uf2` (always 16.16 / 4 bytes: right for Windows and Linux, wrong
for macOS). Capture is not affected by any of this.

Capture channels (names are in the descriptors; macOS shows them):

| USB channel | Signal | ADC input | Notes |
|---|---|---|---|
| 1 | **Bass**, after the gain stage: the recording channel | ADC1L, differential | ≈ 109 dB dynamic range |
| 2 | Bass pre-gain (safety track, fixed 0 dB) | ADC1R, single-ended | for takes that clipped on channel 1 |
| 3 | Loopback L: the analog monitor mix bus | ADC2L, single-ended | exactly what is heard (SPEC 16) |
| 4 | Loopback R | ADC2R, single-ended | |

- Level reference on all four channels: **0 dBFS = +10.0 dBu** (2.453 V RMS at the BASS node). ADC PGA 0 dB.
- The 2-channel format (alt 2) carries channels 1/2. Hosts offer it as a second format ("2 ch, 24 bit, 48 kHz").
- No digital volume, mute, mixing or filtering exists (SPEC 16, design philosophy). Samples are copied bit-exactly;
  operating systems apply their own software volume to playback. The only digital filter in the path is the
  PCM1865's own 1 Hz DC-blocking high-pass (−0.04 dB at 10 Hz), which is part of the converter.
- 96 kHz is not offered (assumption A01): 4-in/2-out at 24 bit does not fit a full-speed USB frame at 96 kHz.
  Worst-case bus load of this device: 1061 of the 1350 byte times a full-speed frame offers to periodic transfers.

## 7. Pin map (RP2040 GPIO)

| GPIO | Net | Direction | Use |
|---|---|---|---|
| 0 / 1 | UART_TX / UART_RX | out / in | log on the test pads, 115 200 baud 8N1 |
| 4 / 5 | I2C_SDA / I2C_SCL | I²C0 | PCM1865, address 0x4A, 100 kHz |
| 10 | I2S_BCK | **in** | 3.072 MHz bit clock from the PCM1865 |
| 11 | I2S_LRCK | **in** | 48 kHz word clock from the PCM1865 |
| 12 | I2S_DO1 | in | PCM1865 DOUT, capture channels 1/2 |
| 13 | I2S_DO2 | in | PCM1865 DOUT2 (its GPIO0), capture channels 3/4 |
| 14 | MCU_DIN → I2S_DIN | out | PCM5102A data |
| 15 | MCU_XSMT → DAC_XSMT | out | DAC un-mute, high only while a playback stream is open |
| 16 | ADC_INT | in | PCM1865 interrupt, not used |

GPIO10/11 are inputs at all times (review item F2): they are never driven by the RP2040, so there is no
contention when the ADC becomes clock master, and the 100 kΩ pull-downs keep them low before that.
Source: `docs/04_schematic_notes.md` §8 and §13, `hardware/gen/design.py`; single definition in `src/board.h`
(`src/i2s.pio` repeats the two clock pins and the build fails if they differ).

## 8. How it works

**Clocking.** The PCM1865 is the I²S master from its own 24.576 MHz crystal; DAC and RP2040 are slaves
(decision D-006). The RP2040 runs at 48 MHz taken from its USB PLL (the system PLL is switched off: lowest
current), and no audio clock passes through it. Both USB directions are *asynchronous*: the device, not the
host, defines the sample rate.

**ADC bring-up** (`pcm1865.c`, review items F1, F3). A non-blocking state machine in the main loop probes the ADC
on I²C every 100 ms from power-up, **without waiting for USB** (it also runs on a charger), resets it, writes the
register table below, checks that the bit clock arrives, and then watches it. If the clocks ever stop (for
example after a supply dip that reset the ADC), everything is configured again. On every second attempt the
ADC's automatic clock detector is used instead of the divider values of the table, in case the manual values
do not start it.

| Register | Value | Meaning (PCM186x datasheet SLAS831D, section 13.3) |
|---|---|---|
| 0x00 | 0x00, then 0xFE, then 0x00 | page 0, software reset, page 0 |
| 0x01–0x04 | 0x00 | PGA 0 dB on all four channels |
| 0x05 | 0x86 | smooth PGA changes; automatic clipping suppression off |
| 0x06 | 0x50 | ADC1L = {VIN1P, VIN1M} differential (pins 3/1: BASS, BASS_INV) |
| 0x07 | 0x41 | ADC1R = VINR1 single-ended (pin 4: BUF_OUT) |
| 0x08 | 0x44 | ADC2L = VINL3 (pin 29: MON_L) |
| 0x09 | 0x44 | ADC2R = VINR3 (pin 30: MON_R) |
| 0x0B | 0x44 | I²S, 24-bit words |
| 0x10 | 0x05 | GPIO0 = DOUT2 (channels 3/4) |
| 0x71 | 0x10 | four channels, normal decimation filter, 1 Hz DC-blocking filter on |
| 0x70 | 0x70 | run |
| 0x20 | 0x80 | crystal as clock source, manual dividers, still slave |
| 0x21 / 0x22 / 0x23 | 0x00 / 0x01 / 0x03 | DSP1 = 24.576 MHz (512 fs), DSP2 = 12.288 MHz, ADC = 6.144 MHz (datasheet Table 10) |
| 0x26 / 0x27 | 0x07 / 0x3F | BCK = crystal / 8 = 3.072 MHz, LRCK = BCK / 64 = 48 kHz |
| 0x28 | 0x00 | PLL off |
| 0x20 | 0x90 | **I²S master** (written last: clocks start here) |

Bits 6 of 0x06–0x09 are the datasheet's "reserved, always write 1". The values were read from the datasheet
text and are decoded and checked by `tests/test_pcm1865_regs.c`.

**I²S** (`i2s.pio`, `i2s.c`). Three PIO state machines (two receive, one transmit) synchronise once to the falling
LRCK edge and then count bit clocks. Each is served by a pair of DMA channels that chain to each other over a
ring buffer of 512 frames, so the converters are served by hardware only; no interrupt and no code is in that
timing path.

*Bit alignment is supervised* (review N1). The state machines are armed before the ADC's clocks start, and
locked a second time 50 ms after the clocks have been seen, so the lock that is used is taken on a running
clock. After that the supervisor looks at the last 16 received words of both data lines every 100 ms: with
24-bit words in 32-bit slots the I²S delay bit and the 7 padding bits must be zero. If they are not for two
periods in a row, all three state machines are re-locked and the UART log says `adc: I2S bit alignment lost`.
If three re-locks in a row do not help, the check switches itself off with a log line (then the assumption
about the padding bits does not hold for this ADC, and audio keeps running as before).

*PIO timing margin at 48 MHz* (review item FW1, risk A21): one bit clock is 15.6 system clocks; the loops need 3,
the input synchroniser 2. Emulated over all clock phases and the ADC's output-delay corners (−10 … +20 ns):
the receive sampling point is at least 111 ns away from any data edge (half a bit is 163 ns); the DAC data
has at least 59 ns set-up and 246 ns hold around the rising bit-clock edge. The system clock therefore stays
at 48 MHz. At 76.8 MHz the figures are 127 / 98 / 215 ns.

**Capture** (`audio.c`). After each capture packet the USB interrupt assembles the next one from the receive
rings: 48 frames, or 47/49 when the (low-pass filtered) fill level of the ring leaves a ±3-frame band around
its 2 ms target. A packet never deviates by more than one frame from nominal, as USB Audio and the Windows
driver require. Latency ADC → USB about 4 ms (design value, not measured).

**Playback.** Packets from the host go into a FIFO that the main loop empties at exactly the rate at which the
DAC consumes samples, 3 ms ahead of the DAC. The FIFO level is regulated to 3 ms by the **explicit feedback
endpoint** (TinyUSB's FIFO-count method; packet format per host, section 6), which tells the host to send 47,
48 or 49 frames. An empty packet from the host is ignored (patched TinyUSB, review N2). Latency USB → DAC
about 6 ms (design value, not measured). (Monitoring of the bass itself is analog and has no latency.)

**DAC un-mute (XSMT, GPIO15).** High only while the host has the playback stream open and the converter clock
runs (review item F2). It is raised while the DAC still receives digital silence and released 20 ms after the
stream has ended, so both edges happen at zero signal. On reset, in the boot loader and with a blank flash the
pin is an input and the 100 kΩ pull-down keeps the DAC muted; the supervisor's `MUTE_PWR_C` overrides the pin
in hardware.

**Suspend / no host.** On bus suspend or unmount the streams stop and the DAC is muted; nothing else changes
(no standby logic, SPEC 18; assumption A33). A 2 s watchdog restarts the firmware if the main loop hangs; the
analog path is unaffected by such a restart.

## 9. What is verified, and how

### Verified in this phase (build and tests, no hardware)

| What | How | Result |
|---|---|---|
| Firmware compiles and links for the RP2040, four variants, no warnings in `src/`, `third_party/` and the patched TinyUSB audio driver | `build.sh` with GCC 15.2.1, pico-sdk 2.3.1, TinyUSB 0.21.0 + patch | UF2 83 968 bytes (default variant; 42 kB of the 2 MB flash, 21 kB zero-initialised RAM; runs entirely from RAM) |
| TinyUSB patch applies to the pinned release and gives exactly the expected files | `build.sh`, SHA-256 before and after | pass |
| UF2 structure, RP2040 family ID, flash range, product and version strings in the image | `build.sh` "Checking the images" | pass |
| Descriptors: lengths, interface/alternate-setting order, endpoint types and sizes, 2/4/2 channels, 24 bit in 3 bytes, explicit feedback endpoint, clock and terminal topology without units, bMaxPower 500 mA, strings, DFU functional descriptor, BOS and Microsoft OS 2.0 set, bus-time budget; the documented rules of the Windows class driver that can be checked statically | `tests/test_descriptors.c` (compiles the real `usb_descriptors.c` on the host): **both configuration descriptors (4-byte and 3-byte feedback endpoint)**, 4-channel and 2-channel firmware, and both forced feedback formats | pass |
| Host-dependent feedback endpoint: the descriptor request orders of Windows, Linux and macOS select the 4/4/3-byte variant; the two descriptors differ in exactly one byte; the choice does not change while configured and is made again after a bus reset | `tests/test_descriptors.c` with the real `quirk_os_guessing.c` | pass |
| Feedback value encodings: 16.16 little endian; 10.14 in 3 bytes over the whole legal range 47.0 … 49.0 (48.0 = `00 00 0C`); the misreading that breaks macOS (16.16 read as 10.14 = 192) is reproduced and absent with the 10.14 packet | `tests/test_audio_core.c` | pass |
| Bit-slip detection rule (delay and padding bits zero) accepts aligned words and rejects shifted ones | `tests/test_audio_core.c` | pass |
| Sample formats ADC → USB → DAC are bit-exact; ring arithmetic | `tests/test_audio_core.c` | pass |
| Capture packet sizing: only 47/48/49 frames, follows ADC clock offsets of 0, ±1, ±50, ±200, ±1000 ppm over 60 s with interrupt-latency jitter of 0.05 and 0.25 ms, no padded packet, no resync, almost no unnecessary size changes | `tests/test_audio_core.c` (closed-loop simulation) | pass |
| Playback write position tracks the DAC for main-loop periods of 0.1 … 2.5 ms | `tests/test_audio_core.c` | pass |
| PCM1865 register table decodes to the intended routing and to 48 000 Hz / 64 fs / 512 fs clocks | `tests/test_pcm1865_regs.c` | pass |
| PIO programs: bit alignment, left/right order, I²S delay bit, padding, sampling margins at 48 and 76.8 MHz | `tests/test_pio_i2s.py`: the assembled opcodes in the existing `rp2040-pio-emulator`, against a model of the PCM1865 as master | pass (figures in section 8) |
| Build is reproducible | two builds from clean trees | identical checksums |

The first version of the capture rule used the unfiltered fill level; the simulation showed that interrupt
jitter then changes the packet size in a quarter of all packets. The filter was added because of that test.

### Not verified: needs the assembled board

Nothing below could be tested. Each item is in the test plan hand-over (section 12).

- Enumeration and driverless operation on macOS, Linux and Windows 10/11 (risk A1); acceptance of the
  4-channel format and of the two capture formats by the Windows class driver.
- **That the host guess is right on real computers** (macOS versions, Windows, Linux, USB hubs, virtual machines)
  and that macOS playback then runs without drop-outs with the 3-byte / 10.14 feedback endpoint (risk F-R10).
  The request orders are those documented in TinyUSB 0.18.0 for Windows 10–11, Linux 3.16–6.8 and macOS
  Ventura–Sonoma; nothing newer has been observed by this project.
- That the PCM1865 really sends zeros in the delay and padding bits (the alignment check assumes it and
  switches itself off if not).
- That the PCM1865 starts as clock master with this register table (risk A3). The datasheet values are
  followed; the firmware alternates between manual and automatic clock dividers if no clock appears.
- Real I²S signal integrity (edge rates, 33 Ω series resistors, pad delays): the emulation is a logic model.
- Behaviour of the feedback loop with real hosts (the control law is TinyUSB's, used unchanged).
- Click-free DAC mute/un-mute (see F-R3 in `docs/11_risks.md`: the XSMT edge on this board is slower than the
  20 ns the PCM5102A datasheet asks for; the firmware only toggles the pin on digital silence). A mute by the
  supervisor (Q627) while signal is playing is outside the firmware's control: scope item.
- DFU detach from each operating system, the WinUSB binding on Windows.
- Current consumption of the digital section at 48 MHz (budgeted ≤ 136 mA for the whole digital branch).

## 10. Host-side test procedure

With the assembled unit. Connect a UART adapter (3.3 V, 115 200 baud) to the TX/GND test pads if possible; the
log shows the ADC state (`adc: configured … state=0x0f (0x0f=run) fs=0x03 … ratio=0x34`) and any stream errors.

**Signals:** play a bass, or feed a 1 kHz sine of +4 dBu into the input: with Gain at minimum that is −6 dBFS
on channels 1 and 2.

**All systems**
1. Plug in. The bass must be audible in the headphones immediately and independently of everything below.
2. The device appears as "bass-(inter)face" with one output (2 channels) and one input (4 channels), 48 kHz, 24 bit.
3. Record all four inputs for 10 minutes while playing a 1 kHz tone to the output, Mix at centre. Check:
   no clicks or drop-outs; channel 1 = bass post-gain, 2 = bass pre-gain, 3/4 = what is heard (bass + tone);
   the UART log shows no `underruns`, `restarts` or `resyncs` lines.
4. Play a 1 kHz tone at 0 dBFS, Mix fully at USB: measure the line output; start/stop playback ten times and
   listen for clicks (DAC mute).
5. Latency (optional): loop the line output back into the bass input and measure the round trip in a DAW.
6. Update test: section 5, then check that the audio device comes back.

**Linux**
```bash
lsusb -v -d 1209:0001 | less                 # descriptors as the host sees them
cat /proc/asound/cards; cat /proc/asound/card*/stream0     # formats; "Momentary freq = 48000 Hz" while playing
arecord -D hw:CARD=bassinterface -c 4 -r 48000 -f S24_3LE -d 30 test.wav
speaker-test -D hw:CARD=bassinterface -c 2 -r 48000 -F S24_3LE -t sine -f 1000
dmesg | tail                                  # no "clock source ... is not valid", no feedback warnings
```
(The ALSA card name is derived from the product string; take the actual one from `aplay -l`.)

**macOS**: *Audio MIDI Setup* → the device shows "4 ch 24-bit Integer 48,0 kHz" (and a 2-channel format) for
input, "2 ch 24-bit" for output, with the channel names. Record in any DAW or QuickTime; `system_profiler SPUSBDataType`
shows 500 mA required.

*macOS playback test (its own test item, review B1):*
1. Open *Console*, filter for `usbaudiod` (and "feedback"), start streaming.
2. Play music or a 1 kHz tone to the device for **10 minutes**, Mix at USB.
3. Pass: no clicks or drop-outs; no feedback or packet-size messages from `usbaudiod`; the UART log shows no
   `underruns` / `restarts` lines.
4. Check what the Mac was given: `ioreg -p IOUSB -l -w0 | grep -i -A40 "bass-(inter)face"` or *USB Prober* /
   `lsusb -v` (Homebrew `usbutils`): endpoint `0x81` must have `wMaxPacketSize` **3**.
5. If it shows 4, or playback fails: the host guess was wrong on this macOS version. Flash `…-fb1014.uf2` and
   repeat; report the macOS version (risk F-R10).

On **Linux** and **Windows** the same endpoint must show `wMaxPacketSize` 4 (`lsusb -v -d 1209:0001`, *USB Device
Tree Viewer*); if Windows shows 3, flash `…-fb1616.uf2`.

**Windows 10/11** (expected, not yet seen): *Device Manager* → "bass-(inter)face" under *Sound, video and game
controllers* with the driver `usbaudio2.sys`, no warning sign; a WinUSB device entry for the DFU interface.
*Sound settings* → input format "4 channel, 24 bit, 48000 Hz". Record with a DAW through WASAPI.
If the device shows a warning sign (Code 10) or no input: note the event log entry of `usbaudio2`, then flash
the **2-in/2-out fallback firmware** (`…-2in2out.uf2`, it uses PID 0002 so Windows does not reuse cached
descriptors) and repeat. If the fallback works and the normal firmware does not, the 4-channel format is the
cause (risk A1); the loopback channels are then unavailable on Windows until a firmware fix, bass recording
works. Building the fallback with `BF_ALT2_FIRST_CHANNEL=2` gives loopback L/R instead of the two bass channels.

**Standalone (charger or power bank, no computer):** bass in the headphones and line outputs as usual;
on the UART `adc: configured …` appears although USB never enumerates (review item F3).

## 11. Known limitations and open points

- **USB IDs:** `1209:0001` / `1209:0002` are the pid.codes *test* IDs. Fine on the bench; before a unit is given
  to anyone else, request a PID (pid.codes is free for open hardware) and change `BF_USB_VID/PID` in
  `src/usb_descriptors.h`.
- **48 kHz only** (A01). Projects at other rates are resampled by the operating system.
- **No volume control from the computer** by design: there is no feature unit. macOS shows a fixed output level.
- **The playback feedback format is chosen by guessing the host** (section 6). The guess is a heuristic
  outside the USB specification; two fallback firmwares with a fixed format exist. A computer that is neither
  Windows, Linux nor macOS (or a hub/virtual machine that changes the request order) gets 16.16 / 4 bytes.
- **Clock validity** is always reported as valid, because hosts read it once during enumeration, possibly
  before the analog supplies and the ADC crystal are up. If the ADC is not running, capture delivers digital
  silence at the nominal rate and playback data is discarded.
- **Clock-master fallback is not implemented.** If the PCM1865 cannot be brought up as master on the bench,
  the architecture's fallback is a firmware change: run the RP2040 at 76.8 MHz (`BF_SYS_CLOCK_KHZ=76800`,
  an exact multiple of 3.072 MHz), generate BCK/LRCK with a fourth PIO state machine on GPIO10/11, and leave
  the PCM1865 in its default slave mode, where it locks its PLL to BCK by itself (datasheet 9.3.9.4.4);
  the I²S programs here were emulated at 76.8 MHz as well. The R617/R618 pull-downs and the 33 Ω resistors
  allow it. This costs crystal-grade jitter on the converter clock and was therefore not made the default.
- UART log lines block the main loop for a few milliseconds; they are only printed on events, never periodically.

## 12. Hand-over

- **docs phase / test plan:** section 10 is the firmware part of the bring-up plan; section 9 "not verified" is the
  list of bench items. First USB test should be on Linux (most diagnostic output), then macOS, then Windows.
  macOS playback for 10 minutes is its own test item (section 10). Scope items: XSMT and the DAC output at stream
  start/stop **and at a supervisor mute (Q627) with signal playing**; BCK against DOUT/DIN at the RP2040 pins.
- **PCM1865 register addresses:** cite the table in section 8 of this file. `docs/04_schematic_notes.md` §8 names
  the divider registers "0x25–0x27"; correct are 0x21–0x23 (DSP1, DSP2, ADC dividers), 0x26, 0x27 (BCK, LRCK) and
  0x28 (PLL), as used here and checked against the datasheet (review N6).
- **Assembly guide:** first flash = section 4 (no tools); state that the unit works as an analog device before flashing.
- **User documentation:** 48 kHz only; channel list of section 6; update procedure of section 5; the audio device
  disappears from the computer while an update runs, the bass stays audible.
