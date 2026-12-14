# bass-(inter)face · prototype v1 — Firmware design note

| | |
|---|---|
| Product | bass-(inter)face |
| Version | prototype v1 (cost-first revision) · firmware 2.0.0 |
| Document | 06 – Firmware design note (SPEC 6, 7, 14–18, 21; deliverable 7) |
| Phase / date | firmware · 2026-11-20, attempt 2 (after the firmware review: B-1 fixed, §7.1 new; M-1 … M-4, M-12 … M-14 fixed; open items for other phases in §12) |
| Build, flash, update, test procedure | `firmware/README.md` |
| Decisions | `DECISIONS.md` C-F01 … C-F12 · assumptions `docs/00_assumptions.md` AF1 … AF6 · risks `docs/11_risks.md` FW1 … FW16, open items for other phases FO-1 … FO-8 |

**Status in one sentence: the firmware compiles and its logic passes the tests that can run on a computer; it has
never run on a board, because none exists.** Section 10 separates what was compiled, what was tested and how, and
what the first unit has to show.

## 1. What the firmware is, and what it is not

The RP2040 (U604) is a USB Audio Class 2.0 bridge between the computer and three pin-strapped converters: two
PCM1808 ADCs (U601, U602) and one PCM5102A DAC (U603). The firmware

- generates the converter clocks from the 12 MHz crystal, from 0.5 s after reset, with or without a USB host,
- copies samples bit-exactly between the converters and USB: no gain, no mixing, no filtering, no resampling,
- holds the DAC muted except while the computer plays,
- restarts into the RP2040's ROM boot loader when the computer sends the DFU detach request.

It is **not in the monitoring path** [6, 7]. Bass → headphones / line outputs / DI, the meter, the Mix and Volume
controls, the mute switches and the supply sequencing are analog. With a blank flash, a crashed firmware, in the
boot loader or on a charger the unit works as an analog device; the "computer" end of the Mix pot is then silent
(DAC muted by R617 and the supervisor, defined by R618 / R619 to ground). The firmware reads no front-panel
control and drives no LED: the digital part is invisible to the user (design philosophy).

### Reused, rewritten, removed (against the premium-v1 firmware, `git show premium-v1:firmware/`)

| Part | Status | Remark |
|---|---|---|
| USB descriptors, TinyUSB configuration, Microsoft OS 2.0 set, DFU runtime | reused | product string now carries "prototype v1"; comments and references updated |
| Capture packet sizing, playback FIFO and feedback, sample formats (`audio_core.h`, most of `audio.c`) | reused | clock-presence test replaced by the state of the I²S interface |
| TinyUSB 0.21.0 patch, OS guess (`third_party/`) | reused unchanged | |
| DMA ring buffers, receive PIO program | reused | the receive program now reads back the clocks the RP2040 itself drives |
| Build script, host tests for audio core and descriptors | reused | version, strings, test list |
| I²S transmit program | **rewritten** as clock master: generates BCK and LRCK and shifts out the DAC data |
| Clocking | **new**: system PLL at 61.44 MHz, MCLK on a clock output pin, `clock_plan.h`, `test_clock_plan.c` |
| I²S supervisor | **rewritten** (`i2s.c`): delayed start, receiver re-lock without touching the clocks |
| DAC mute | **extended**: stall timer, hard-fault handler, shorter watchdog; stream state follows the bus state (reset, suspend, resume) |
| Log | **new** (`log.c`, `log_core.h`, `test_log.c`): RAM ring, never waits for the UART; the SDK's blocking stdio is not linked (§7.1) |
| PIO emulation test | **rewritten** for master mode and the PCM1808 |
| PCM1865 driver, register table and its test, I²C, ADC interrupt pin, 48 MHz clock option, old binaries | **removed** | `build.sh` fails if the strings "pcm1865" or "i2c" are found in the image |

## 2. USB device and channel map [15, 16]

Full-speed composite device, VID:PID `1209:0001` (pid.codes test ID), `bcdUSB` 2.01, `bcdDevice` 2.00, bus powered,
**bMaxPower 500 mA** (A35, C-015). Strings: manufacturer "bass-(inter)face project", product
**"bass-(inter)face prototype v1"**, serial number = unique ID of the flash chip.

| Interface | Class | Function |
|---|---|---|
| 0 | Audio 2.0, AudioControl | clock source `0x10` (internal, fixed, 48 000 Hz, frequency and validity readable); input terminal `0x01` (USB streaming, 2 ch, front left / right) → output terminal `0x02` (speaker); input terminal `0x03` (line connector, 4 ch, named) → output terminal `0x04` (USB streaming). **No feature unit, no mixer, no selector** |
| 1 | Audio 2.0, AudioStreaming | playback: alt 0 = idle; alt 1 = 2 channels, 24 bit in 3-byte subslots, isochronous OUT `0x01`, asynchronous, 294 bytes, + explicit feedback IN `0x81` every frame (4 bytes 16.16, or 3 bytes 10.14 for macOS; section 6) |
| 2 | Audio 2.0, AudioStreaming | capture, isochronous IN `0x82`, asynchronous: alt 0 = idle; alt 1 = 4 channels (588 bytes); alt 2 = 2 channels (294 bytes) |
| 3 | DFU 1.1 runtime | `DFU_DETACH` → ROM boot loader (will-detach); WinUSB binding through Microsoft OS 2.0 descriptors |

Type I PCM, 24 bit, one sample rate. The configuration descriptor is 282 bytes. Worst-case bus load: 1061 of the
1350 byte times a full-speed frame offers to periodic transfers. That is why 96 kHz is not offered (A01).

### Capture channels: four, not three (C-003, A03, C-F02)

The SPEC asks for bass (dry, mono) plus the stereo loopback: three channels. The hardware has two stereo ADCs, so
four inputs exist, and the fourth carries a second, gain-independent tap of the dry bass. A host sees:

| USB channel | Name in the descriptor | Signal | ADC | 0 dBFS at the analog node |
|---|---|---|---|---|
| 1 | Bass | dry bass **after** pad and Gain: the recording channel, same level the meter shows | U601 left | 2.345 V RMS (+9.6 dBu) at `BASS` |
| 2 | Bass pre-gain (safety) | dry bass at the input buffer, **before** pad and Gain: fixed sensitivity, cannot be clipped by a wrong Gain or pad setting | U601 right | 4.17 V RMS (+14.6 dBu) at `BUF_OUT` |
| 3 | Loopback L | analog monitor mix bus, left: exactly what is heard (bass + computer) | U602 left | 2.345 V RMS at `MIX_L` |
| 4 | Loopback R | analog monitor mix bus, right | U602 right | 2.345 V RMS at `MIX_R` |

- Channels 1, 3 and 4 are the three channels of requirement [16]. Channel 2 is extra and costs nothing in the
  firmware; a user who does not want it ignores it.
- **Nothing is mixed digitally.** The loopback is the analog bus digitised by the second ADC; the firmware only
  interleaves the four ADC channels into the packet.
- Alternate setting 2 offers a plain 2-channel capture format (channels 1 / 2) for software that cannot open a
  4-channel input. A build option moves it to channels 3 / 4 (`BF_ALT2_FIRST_CHANNEL=2`).
- If a host refuses the 4-channel format altogether, the 2-in/2-out fallback firmware describes only the 2-channel
  format (own PID). Not expected; kept because no host could be tried (risk FW4).
- Playback: 2 channels, 0 dBFS = 2.1 V RMS at the DAC output, to the "computer" end of the Mix pot.

The only digital filters in the signal path are the converters' own: the PCM1808 decimation filter with its
0.91 Hz high-pass, and the PCM5102A interpolation filter (FLT low: normal latency FIR).

## 3. Clock tree [15, 21] (C-006, C-F03)

### 3.1 Settings

| Stage | Setting | Result |
|---|---|---|
| Crystal Y601 | – | 12.000 MHz |
| System PLL: reference divider | 1 | 12 MHz |
| System PLL: feedback divider | **128** | VCO **1536 MHz** (allowed 750 … 1600 MHz) |
| System PLL: post dividers | **5 and 5** | `clk_sys` **61.440 MHz** |
| Clock output GPOUT0 on GPIO21: integer divider, duty-cycle correction on | **÷ 5** | **MCLK 12.288 MHz** = 256 fs → SCKI of both PCM1808 |
| PIO clock divider of the master program | **÷ 10**, no fractional part | 6.144 MHz |
| Master program: 2 PIO cycles per bit | ÷ 2 | **BCK 3.072 MHz** = 64 fs (GPIO10) |
| Master program: 64 bits per frame | ÷ 64 | **LRCK 48 000 Hz** (GPIO11) |
| USB PLL (unchanged SDK default) | 12 MHz × 100 ÷ 5 ÷ 5 | `clk_usb` 48 MHz |

- Two legal PLL settings give exactly 61.44 MHz from a 12 MHz crystal: this one, and reference divider 2 with
  feedback divider 256 (same VCO, 6 MHz reference). The one used has the higher reference frequency and is the
  only one with reference divider 1 (`test_clock_plan.c` searches every reference, feedback and post divider; the
  SDK's `vcocalc.py 61.44` returns the same). 61.44 MHz is 1280 × 48 kHz.
- The PLL is programmed by the SDK's own start-up code before `main()` runs, from the values in
  `firmware/boards/bass_interface.h`. The firmware never switches the system clock afterwards. `clock_plan.h`
  holds the same numbers and the build fails if the two files disagree. Verified in the disassembly:
  `pll_init(pll_sys, 1, 1536000000, 5, 5)`.
- Every divider is an integer. No fractional divider is used anywhere, so no clock edge is ever placed one system
  clock early or late: there is no periodic jitter and no tone from the divider.
- The sample rate is 48 000 Hz × (1 + crystal error). The crystal's error does not matter: both USB directions
  are asynchronous (section 6).
- The PCM5102A gets no MCLK (SCK grounded): it makes its own from BCK with its internal PLL.
- MCLK duty cycle: an odd divider gives 40 % / 60 %, which is exactly the PCM1808's limit (40 … 60 %); the
  clock generator's duty-cycle correction bit (`DC50`) is therefore set, which gives 50 %. To be confirmed with a
  scope (FW2).

### 3.2 Jitter consideration

The ADC samples with MCLK, which is the PLL's output divided by 5 in a synchronous divider and driven through an
I/O pad. The RP2040 datasheet gives no jitter figure for this path; the architecture assumed 100 … 200 ps RMS
(`docs/02_architecture.md` §3.3). What is done to keep it low: the highest VCO frequency that is possible (the
datasheet's recommendation for low jitter), integer dividers only, and 33 Ω at the pin.

Sampling jitter limits the signal-to-noise ratio of a full-scale tone of frequency *f* to −20·log₁₀(2π·f·t_j):

| Tone at full scale | 100 ps RMS | 200 ps RMS | 500 ps RMS |
|---|---:|---:|---:|
| 100 Hz (bass fundamental) | 144 dB | 138 dB | 130 dB |
| 1 kHz | 124 dB | 118 dB | 110 dB |
| 10 kHz | 104 dB | 98 dB | 90 dB |

Against the PCM1808's 99 dB dynamic range the jitter contribution is below the converter noise for everything a
bass produces, and reaches it only for a full-scale 10 kHz tone at 200 ps. The DAC is less exposed: its PLL
filters BCK. **None of this is measured** (risk P2 / FW1): the test plan measures the capture noise floor with and
without a −1 dBFS 10 kHz tone at the bass input.

### 3.3 Start, stop, suspend [14, 18]

- **Start:** 0.5 s after reset, from the main loop, independent of USB. By then the +5VA supply of the ADCs is up
  (estimate from the supply ramps of `sim/startup.cir`: +5VA regulates about 0.3 s after plug-in, the RP2040
  leaves reset about 0.2 s after plug-in, so the clocks start about 0.4 s after +5VA; AF4),
  so each PCM1808 sees its first system clock with both supplies present and runs its power-on sequence once
  (1024 clocks, 187 ms of zero data, fade-in). Order: MCLK, then BCK / LRCK / data. Until then MCLK, BCK, LRCK and
  the DAC data line are driven low.
- **Once started the clocks never stop and never change**: not when a stream opens or closes, not on USB suspend,
  not when the host goes away. The converters therefore never see a clock transient in normal use, and there is no
  sample-rate change (one rate). The DAC plays digital silence whenever no playback stream runs.
- **USB suspend** (computer asleep): streams stopped, DAC muted, clocks keep running; on resume the streams the
  host had selected start again (§8). Stopping them would save
  roughly 0.1 W of 1.2 W (the converters' own power-down) and would add clock transients; the unit has no standby by design (AF3).
- **Stop:** only before the jump into the boot loader (clocks low after the DAC has been muted) and by a reset.
- If the transmit DMA ever stopped, the master program would stall and stretch the clocks. The supervisor checks
  every 100 ms that it is moving; if not, it mutes the DAC, waits 50 ms and starts everything again.

### 3.4 The optional oscillator X601 is not usable with this firmware (C-F08)

The board has an unpopulated 12.288 MHz oscillator (X601 + R629) on the MCLK net. With it fitted, MCLK and the
BCK / LRCK from the RP2040 come from two different crystals. The PCM1808 in slave mode needs LRCK synchronous to
its system clock; with two crystals they drift apart and the ADC drops or repeats samples, or re-synchronises
with a mute, at a rate set by the frequency difference. A firmware for that option has to derive BCK and LRCK
from the oscillator, for which the RP2040 needs the oscillator on one of its clock *input* pins (GPIO20 or
GPIO22), or has to count MCLK edges on GPIO21 in a PIO program. Neither is implemented or tested. **Hardware
note for the next board revision:** route `OSC_OUT` to GPIO20 or GPIO22 as well. Until then the footprint stays
empty, and risk P2 is settled by measurement of the PLL-clocked board alone.

## 4. PIO and I²S design (C-F04)

```
clk_sys 61.44 MHz ──÷5 (GPOUT0)────────────────────────► GPIO21 MCLK ─R623─► U601, U602 SCKI
        │
        ├─÷10─► PIO0 SM2 "i2s_master" ── side-set ──────► GPIO10 BCK  ─R624─► U601, U602, U603
        │            ▲                   side-set ──────► GPIO11 LRCK ─R625─► U601, U602, U603
        │            │ DMA 2a/2b         out ───────────► GPIO14 DIN  ─R626─► U603
        │       bf_i2s_tx_ring (512 frames)
        │
        └─÷1──► PIO0 SM0 "i2s_rx" ◄── GPIO12 ◄─R612── U601 DOUT   ──DMA 0a/0b──► bf_i2s_rx_ring[0]
                PIO0 SM1 "i2s_rx" ◄── GPIO13 ◄─R613── U602 DOUT   ──DMA 1a/1b──► bf_i2s_rx_ring[1]
                (both read BCK / LRCK back from the pads GPIO10 / GPIO11)
```

- **`i2s_master`** (8 instructions): two instructions per bit; BCK and LRCK are side-set outputs, the DAC data bit
  is shifted out in the same instruction that drives BCK low. Data and LRCK therefore change on the falling BCK
  edge and are stable for half a bit (163 ns) before and after the rising edge the converters use. Standard I²S:
  LRCK low = left, MSB one bit clock after the LRCK edge, 32 bit clocks per slot. A FIFO word is
  `sample24 << 8`. The pattern (clocks on side-set, two instructions per bit) is that of the `audio_i2s` program in
  Raspberry Pi's pico-extras; that program is 16-bit, playback-only and tied to its own buffer library, so the
  program here is written for this board rather than taken over (C-F04).
- **`i2s_rx`** (5 instructions, reused): runs at the full system clock and follows the clock *pins*. It waits for
  a falling LRCK edge once and then samples the data pin after every rising BCK edge. Because it locks to the pins
  and not to the instant at which the master was started, it can be restarted at any time without touching the
  clocks.
- **DMA:** each state machine is served by two DMA channels that chain to each other and wrap on a 4 KiB ring
  (512 frames). No interrupt and no code is in the sample path; the CPU only reads and writes the rings.
- **Supervisor** (`bf_i2s_task`, every 100 ms): (1) the transmit DMA is moving; (2) the last 16 received words of
  both ADCs have zero delay and padding bits (24-bit words in 32-bit slots). If the second check fails twice in a
  row, only the receivers are re-locked (50 ms of digital silence on the capture channels; the DAC is not
  touched). If three re-locks in a row do not help, the check switches itself off with a log line: then the
  assumption that the PCM1808 sends zeros after the 24th bit does not hold (its datasheet does not say; AF5).

Timing in the emulation (`tests/test_pio_i2s.py`, logic model, section 10):

| Path | Requirement of the converter | Result |
|---|---|---|
| DAC data and LRCK around the rising BCK edge | PCM5102A: a few ns set-up and hold; PCM1808 LRCK: 50 ns set-up, 10 ns hold | 163 ns set-up, 163 ns hold |
| BCK high / low time | PCM1808: ≥ 1.5 MCLK periods = 122 ns | 163 ns |
| RP2040 sampling point of the ADC data | data changes −10 … +40 ns after the falling BCK edge (PCM1808, slave mode); swept to +60 ns for the board | at least 119 ns away from any data edge (half a bit is 163 ns) |

## 5. Pin map, checked against the schematic

Checked on 2026-11-20 against the netlist exported from `hardware/bass-interface.kicad_sch` with `kicad-cli sch
export netlist` (sheet `usb_audio`) and against `hardware/gen/design.py`. Single definition in
`firmware/src/board.h`; `i2s.pio` repeats the two clock pins and the build fails if they differ.

| GPIO (RP2040 pin) | Net at the pin | Goes to | Direction | Use in the firmware | Check |
|---|---|---|---|---|---|
| 0 (2) | `UART_TX` | TP606 | out | log, 115 200 baud 8N1 | ok |
| 1 (3) | `UART_RX` | TP607 | in | unused | ok |
| 10 (13) | `MCU_BCK` | R624 33 Ω → `I2S_BCK`: U601.8, U602.8, U603.13; R627 100 kΩ to ground | **out** | BCK 3.072 MHz (PIO side-set bit 0) | ok |
| 11 (14) | `MCU_LRCK` | R625 33 Ω → `I2S_LRCK`: U601.7, U602.7, U603.15; R628 100 kΩ to ground | **out** | LRCK 48 kHz (PIO side-set bit 1) | ok |
| 12 (15) | `I2S_DO1` | R612 33 Ω ← U601.9 DOUT | in | capture channels 1 / 2 | ok |
| 13 (16) | `I2S_DO2` | R613 33 Ω ← U602.9 DOUT | in | capture channels 3 / 4 | ok |
| 14 (17) | `MCU_DIN` | R626 33 Ω → `I2S_DIN`: U603.14 | out | playback data | ok |
| 15 (18) | `MCU_XSMT` | R616 1 kΩ → `DAC_XSMT`: U603.17, R617 22 kΩ to ground, D802 to `MUTE_N` | out, push-pull | DAC un-mute, high only while a playback stream runs | ok |
| 21 (32) | `MCU_MCLK` | R623 33 Ω → `I2S_MCLK`: U601.6, U602.6 (and R629, not fitted) | out | MCLK 12.288 MHz; GPIO21 is the pin of clock output GPOUT0 | ok |
| – (20, 21) | `XIN`, `XOUT` | Y601 12 MHz, 1 kΩ in series with XOUT | – | PLL reference | ok |
| – (26) | `RUN` | R632 10 kΩ to +3V3, TP603 | – | reset (recovery) | ok |
| – (56) | `QSPI_SS` | U605.1, R630 10 kΩ to +3V3, R631 1 kΩ → TP601 `BOOT` | – | TP601 to ground at power-up = ROM boot loader | ok |
| – (51 … 56) | `QSPI_*` | U605 P25Q16SH (SD0 pin 5, SD1 pin 2, SD2 pin 3, SD3 pin 7, SCLK pin 6) | – | boot with the generic `03h` read command | ok |

All other GPIOs are unconnected and are left as inputs with their reset pull-downs.

Converter straps the firmware relies on, from the same netlist:

| Part | Strap | Meaning | Firmware consequence |
|---|---|---|---|
| U601, U602 PCM1808 | MD0 (10) = MD1 (11) = GND | slave mode, system clock 256 / 384 / 512 fs detected automatically | RP2040 supplies SCKI, BCK, LRCK |
| | FMT (12) = GND | I²S, 24 bit | word format of `bf_s24_from_i2s_rx` |
| U603 PCM5102A | SCK (12) = GND | system clock from BCK by the internal PLL | BCK must be 64 fs and continuous |
| | FMT (16) = GND | I²S | word format of `bf_i2s_tx_from_s24` |
| | DEMP (10) = GND, FLT (11) = GND | no de-emphasis, normal-latency FIR filter | – |
| | XSMT (17) = `DAC_XSMT` | low = soft mute | section 8 |

No pin of the schematic has to change for this firmware. One addition is suggested for a later revision (§3.4).

## 6. Rate matching: no dropped or repeated samples [21]

The device's sample clock comes from its own crystal, the USB frame clock from the computer's. They differ by up
to a few hundred ppm. Both directions are therefore **asynchronous** endpoints: the device defines the rate and
the host follows. No sample is ever dropped, repeated or interpolated, which is what would otherwise produce
periodic clicks.

**Capture (device → host).** After each packet the USB interrupt assembles the next one from the receive rings:
48 frames, or 47 / 49 when the low-pass filtered distance between the ADC's write position and the read position
leaves a ±3-frame band around its 2 ms target. A packet never deviates by more than one frame from nominal, as
the Audio Class and the Windows driver require. The rule is hardware-independent code (`bf_capture_plan`) and is
simulated closed-loop in `test_audio_core.c`.

**Playback (host → device): explicit feedback endpoint.** Packets go into TinyUSB's endpoint FIFO; the main loop
moves exactly as many frames to the DAC ring as the DAC has consumed. The FIFO level therefore integrates the
rate difference, and TinyUSB's FIFO-count method turns it into the feedback value "frames per millisecond", sent
every frame on endpoint `0x81`; the host then sends 47, 48 or 49 frames. The control law is TinyUSB's, used
unchanged (and therefore not re-tested here); the firmware supplies the target level (144 frames) and the packet
encoding.

**Feedback packet format depends on the host** (kept from premium-v1, C-F06). For a full-speed device the hosts
disagree:

| Host | Expects | Source |
|---|---|---|
| macOS | 10.14 fixed point in a **3-byte** endpoint | USB 2.0 §5.12.4.2; a 4-byte 16.16 value is misread (48 becomes 192) and playback fails: TinyUSB issue #4264 |
| Windows 10 / 11 (`usbaudio2.sys`) | 16.16 in a **4-byte** endpoint at every speed | TinyUSB 0.18.0 driver notes |
| Linux | accepts both | – |

The firmware has two configuration descriptors that differ in one byte and picks one during enumeration by
guessing the host from the order of its descriptor requests (`third_party/quirk_os_guessing.c`, from TinyUSB).
macOS gets 3 bytes / 10.14; Windows, Linux and every unrecognised host get 4 bytes / 16.16. The choice is frozen
while the device is configured. TinyUSB 0.21.0 can only send 16.16; the checked-in patch adds a hook for the
packet format. The guess is a heuristic and has not met a real computer (risk FW3): two fallback images with a
fixed format exist.

Implicit feedback (the host deriving the playback rate from the capture stream) was not chosen: it needs the
capture stream to be running, and Windows' class driver does not support it.

## 7. Buffers and latency

| Buffer | Size | Regulated level | Purpose |
|---|---|---|---|
| Receive ring per ADC (DMA) | 512 frames = 10.7 ms | reader 96 frames = 2.0 ms behind the ADC | absorbs USB interrupt latency; ±3-frame dead band, immediate correction at ±36, resync at +144 |
| Capture packet buffer | 1 packet (≤ 588 bytes) | – | next IN packet |
| Playback endpoint FIFO (TinyUSB) | 576 frames = 12 ms | 144 frames = 3.0 ms by the feedback endpoint | elastic buffer between the host's packets and the DAC |
| Transmit ring (DMA) | 512 frames | written 144 frames = 3.0 ms ahead of the DAC | covers main-loop pauses up to 3 ms |
| PIO FIFOs | 8 words each | – | 4 frames |

| Path | Design value | Composition |
|---|---|---|
| Analog monitoring, bass → headphones | **0 ms** | analog; the firmware is not involved |
| Analog input → USB packet on the bus | about 4 ms | ADC filter 17.4 / fs = 0.4 ms + 2.0 ms ring + up to 1 ms packet + 1 ms frame |
| USB packet → DAC output | about 6.5 ms | 3.0 ms FIFO + 3.0 ms ring lead + 0.1 ms PIO FIFO + DAC filter 0.4 ms |

Design values, not measured (FW8). The computer's own buffers come on top.

### 7.1 Longest main-loop pause and its margin (review B-1, C-F10)

**What must hold.** The DAC ring is refilled by the main loop and written 144 frames = **3.0 ms** ahead of the DAC.
If one main-loop pass takes longer than 3.0 ms minus the loop period, the DAC plays stale ring content (audio from
10.7 ms earlier) until the loop returns: an audible repeat, counted as "restart". `tests/test_log.c` measures the
tolerated pause on the real `bf_playback_frames_due()`: **2.95 / 2.80 / 2.50 ms** for a main-loop period of
0.05 / 0.2 / 0.5 ms. The capture direction does not depend on the main loop at all: capture packets are assembled
in the USB interrupt; its tolerance is to interrupt latency (reader 2.0 ms behind the ADC, immediate correction at
±0.75 ms, tested with 0.25 ms of jitter).

**The defect that was found.** Firmware 2.0.0 as first submitted printed its statistics line with the SDK's
blocking UART `printf`: 93 characters, of which the UART FIFO takes 33 at once; the rest held the main loop for
(93 − 33) × 86.8 µs = 5.2 ms, whether or not anything was connected. The resulting restart changed a counter, which
made the line print again 10 s later: a repeat every 10 s during playback. `test_log.c` reproduces this (12 restarts
in 125 s with a 5.2 ms pause).

**The fix.** No log call touches the UART. `bf_log()` formats the line into a 2 KiB RAM ring and returns;
`bf_log_task()` moves at most 32 characters per main-loop pass into the UART FIFO and only while the FIFO has room
(a register write each). A full ring drops whole lines and counts them. The SDK's stdio drivers are not linked;
`build.sh` stops if `src/` contains `printf`, `puts`, `uart_putc`, `uart_puts`, `uart_write_blocking` or
`stdio_init_all`, or if an image contains the SDK's UART stdio. The cost of a log call is now the formatting only.

**Audit of everything the main loop executes while a stream runs** (read from the code; times are estimates from
instruction counts at 61.44 MHz, **not measured**):

| Path | When | Estimated time | Remark |
|---|---|---:|---|
| `bf_log()` formatting of the longest line (187 characters) | on events; statistics at most every 10 s | 0.2 ms; **budget 0.5 ms** | budget asserted against the lead at compile time (≤ a quarter) and in `test_log.c` (17 … 20 % of the tolerated pause) |
| `bf_log_task()` | every pass | < 0.02 ms | ≤ 32 register writes, never waits |
| `tud_task()`: control requests, descriptor and class callbacks | enumeration, stream open / close | < 0.1 ms per event | no blocking call; the stream callbacks only set state and copy at most one packet |
| USB interrupt: capture packet assembly (≤ 196 samples), playback packet into the FIFO, feedback | every 1 ms | 0.15 … 0.2 ms | pre-empts the main loop; included in every figure |
| `bf_audio_task()`: copy of the frames due (≤ 144), FIFO read with interrupts off (≤ 32 frames at a time) | every pass | < 0.1 ms | the "discard" loop runs only while the clocks are off (no stream audible) |
| `bf_i2s_task()` supervision (32 words compared) | every 100 ms | < 0.02 ms | |
| `bf_i2s_task()` receiver re-lock: clears 8 KiB, sets up two state machines | only after a detected bit slip | about 0.3 ms | rare fault path; playback continues |
| `bf_i2s_task()` clock start: clears 12 KiB, sets up PIO and DMA | 0.5 s after reset; after a transmit-DMA fault | about 0.5 ms | DAC muted, no playback at that moment |
| Stall timer interrupt, watchdog update, time-outs | 5 ms / every pass | < 0.01 ms | |
| Flash unique-ID read (interrupts off) | once, before `main()` | – | before USB and clocks exist |
| `DFU_DETACH` path: 5 ms + 20 ms waits, then the boot loader | firmware update | 25 ms | streams closed and DAC muted first; deliberate |
| SDK `panic()` / hard fault | never in normal operation | – | ends in the fault handler: DAC muted, watchdog reset |

Worst case for one pass while playing: about **0.6 ms** in normal operation (USB interrupts + copy + one log line at
its estimate), about **1.2 ms** if a log line at its full budget, a receiver re-lock and a control request fall
into the same pass. Margin to the tolerated pause (2.5 … 2.95 ms): a factor of 2 at least. Nothing else in the
main loop waits for hardware.

**Because these are estimates, the firmware measures it:** it records the longest time between two main-loop
passes and reports it in the statistics line (`loop max=<µs>`) whenever it exceeded 1.5 ms. Bench item FW15.

RAM: 264 kB available; the image is 44 kB of code and data plus 21 kB of zero-initialised memory and runs entirely
from RAM (`copy_to_ram`), so the flash is not accessed after start-up and its interface speed does not matter.

## 8. DAC mute sequencing [14]

Hardware (`docs/04_schematic_notes.md` §7, §8): `DAC_XSMT` is high, and the DAC un-muted, only if GPIO15 drives
high (through R616 1 kΩ) **and** the supervisor's `MUTE_N` is not low (D802). R617 22 kΩ holds it low whenever
GPIO15 is not driving. The PCM5102A ramps its output down and up by itself when XSMT changes (soft mute).

The firmware drives GPIO15 as a **push-pull output at all times** (review note M-5 of the schematic phase): low
from the first instruction of `main()`, never left floating while the firmware runs.

| Event | What happens | Why there is no pop |
|---|---|---|
| Power-up, reset, blank flash, boot loader | GPIO15 is an input: R617 holds XSMT low; the supervisor holds `MUTE_N` low for 1 s as well | DAC muted before it has clocks; its ground-centred outputs have no coupling capacitors to charge |
| Firmware start | first instruction: GPIO15 output, low. Clocks start 0.5 s later, DAC still muted | clock start happens under mute |
| Playback stream opens (SET_INTERFACE alt 1, bus configured and awake) | XSMT high at once, while the DAC still receives digital silence; audio follows when the FIFO has reached 3 ms | un-mute ramp runs on silence |
| Playback stream closes (alt 0), computer stops playing | the DAC ring is fed silence; XSMT low 20 ms later | mute happens on silence (20 ms > 3 ms ring lead + filter delay) |
| Sample-rate or format change | does not exist: one rate, one format; hosts close and reopen the stream, as above | – |
| Playback underrun (host too slow) | silence is inserted, the stream re-fills to 3 ms; XSMT stays high | a gap, not a click from the DAC: the signal goes to zero and returns, as with any USB interface |
| USB suspend | as "stream closes"; the host's stream selection is remembered | – |
| USB resume | streams the host had selected restart without waiting for a new SET_INTERFACE: playback through prefill, XSMT up on silence | as "stream opens"; untried (FW16) |
| Bus reset, SET_CONFIGURATION 0 | TinyUSB gives no callback for a bus reset; the main loop sees "not configured" on its next pass, closes both streams and forgets the selection; XSMT low 20 ms later | as "stream closes" |
| Cable pulled / power fails | the supervisor pulls `MUTE_N` low below 3.9 V and closes the analog mutes; the firmware plays no part | hardware |
| `DFU_DETACH` | streams stopped, XSMT low, 5 ms later clocks low, USB disconnect, jump to the boot loader, where GPIO15 is an input again | muted before the clocks stop |
| Main loop stalls (bug, endless loop), also inside another interrupt handler | a 5 ms timer interrupt with the highest interrupt priority sees that the main loop has not come round for 40 ms and drives XSMT low at once; the watchdog resets the chip after 0.5 s | otherwise the DAC would repeat the last 10.7 ms of the ring until the watchdog fires |
| Hang with interrupts disabled | not covered by the timer: the DAC repeats the ring for up to 0.5 s until the watchdog resets the chip | backstop only; accepted |
| Hard fault | the fault handler drives XSMT low, then waits for the watchdog | same |
| Watchdog or any other reset | all pins become inputs: R617 pulls XSMT low, clocks stop; the PCM5102A also mutes by itself when its clocks disappear | muted by hardware |
| Supervisor mutes while the computer plays (brown-out) | `MUTE_N` pulls XSMT low regardless of GPIO15 (0.6 … 0.7 V at the pin with GPIO15 high) | hardware, soft mute of the DAC |

Two properties of the PCM5102A shape what is heard and are bench items (FW6): (1) XSMT low means soft mute and
then standby, and the datasheet specifies XSMT edges of 20 ns or faster for that mode; through R616 (1 kΩ) and the
capacitance of D802 the edge is roughly 0.1 … 0.2 µs, between the specified soft-mute case and the slow-ramp
(undervoltage) case, where the behaviour is not specified. (2) The DAC mutes its analog output by itself after
1024 zero samples (21 ms of digital silence), even with XSMT high, and un-mutes with the first non-zero sample.
Muting needs 150 samples + 0.2 ms = 3.3 ms; every wait in the firmware before clocks stop is longer (5, 20, 50 ms).

Limits: a mute by XSMT is a ramp of a few milliseconds, not an instant cut; if the main loop stalls while music
plays, up to 40 ms of the ring can repeat before the mute starts. Whether any of these events is audible is a
bench item (FW6); the analog mute switches on the outputs act in parallel on power events.

## 9. Firmware update flow [17] (C-004, A02)

`dfu-util -e` (DFU_DETACH on interface 3) → firmware mutes the DAC, stops the clocks, disconnects, calls the ROM's
`reset_usb_boot` → the unit appears as the drive `RPI-RP2` → copy the UF2 file → the ROM writes it and restarts.
The case stays closed. Commands and the per-system notes (Linux udev rule, macOS, Windows WinUSB binding through
the Microsoft OS 2.0 descriptors) are in `firmware/README.md` §5; recovery through the `BOOT` test pad in the same
section. The first flash of a blank board needs nothing: an empty flash starts the boot loader by itself.

## 10. What was verified, and how

### 10.1 Compiled (build computer, 2026-11-20)

`bash firmware/build.sh` with xPack GNU Arm Embedded GCC 15.2.1-1.1, pico-sdk 2.3.1, TinyUSB 0.21.0 + patch,
picotool 2.3.1, CMake 4.2.3: four images, no warnings in `src/`, `third_party/` or the patched TinyUSB audio
driver. Default image: UF2 79 872 bytes (39 936 bytes of the 2 MB flash), 43 780 bytes of code and data,
23 480 bytes of zero-initialised RAM. `build.sh` also checks the UF2 structure, the RP2040 family ID, the flash
range, the presence of the version strings, the absence of PCM1865 / I²C remnants and the absence of blocking
output calls (sources and linked symbols). The dependencies were
already in `firmware/.deps/` from the earlier run; that the pinned tags are still reachable and still point at the
pinned commits was checked with `git ls-remote`, but the complete download was not repeated (FW12).

Checked by reading the disassembly: the system PLL is initialised with (1, 1 536 000 000, 5, 5); the hard-fault
vector points to the firmware's handler.

### 10.2 Tested on the build computer (logic, no hardware)

| What | How | Result |
|---|---|---|
| Sample formats ADC → USB → DAC bit-exact; ring arithmetic; bit-slip detection rule | `tests/test_audio_core.c` | pass |
| Feedback value encodings: 16.16; 10.14 in 3 bytes over the legal range 47.0 … 49.0; the misreading that breaks macOS is reproduced and absent with the 10.14 packet | `tests/test_audio_core.c` | pass |
| Capture packet sizing: only 47 / 48 / 49 frames, follows clock offsets of 0, ±1, ±50, ±200, ±1000 ppm over 60 s with interrupt-latency jitter of 0.05 and 0.25 ms, no padded packet, no resync, ring level 84 … 108 frames | `tests/test_audio_core.c`, closed-loop simulation | pass |
| Playback write position tracks the DAC for main-loop periods of 0.1 … 2.5 ms | `tests/test_audio_core.c` | pass |
| Log ring: never blocks, lines whole and in order, drops counted; drain rule against a UART model (32-character FIFO, 115 200 baud): at most 32 characters per pass, the longest line (187 characters) arrives complete | `tests/test_log.c` | pass |
| Main-loop pause against the playback lead: the old blocking line (5.2 ms every 10 s) gives 12 restarts in 125 s; the log budget (0.5 ms) gives none; tolerated pause 2.95 / 2.80 / 2.50 ms at loop periods of 0.05 / 0.2 / 0.5 ms | `tests/test_log.c` on the real `bf_playback_frames_due()` | pass |
| Clock tree: exact 61.44 MHz / 12.288 MHz / 3.072 MHz / 48 kHz, PLL limits, search over reference dividers 1 and 2 (2 exact settings, the chosen one has the highest reference frequency), converter clock requirements | `tests/test_clock_plan.c` + compile-time checks | pass |
| Descriptors: structure, lengths, endpoints, 2 / 4 / 2 channels, 24 bit in 3 bytes, topology without units, bMaxPower 500 mA, strings ("bass-(inter)face prototype v1", firmware version), DFU descriptor, BOS and Microsoft OS 2.0 set, bus-time budget; both feedback variants; the 2-in/2-out variant; the documented static rules of the Windows class driver | `tests/test_descriptors.c` compiles the real `usb_descriptors.c` | pass |
| Host-dependent feedback endpoint: the request orders of Windows, Linux and macOS select 4 / 4 / 3 bytes; frozen while configured | `tests/test_descriptors.c` with the real `quirk_os_guessing.c` | pass |
| PIO master program: BCK 2 PIO cycles per period at 50 %, LRCK every 64 bits and only on falling BCK edges, I²S framing and bit alignment as a DAC reads it, 163 ns set-up and hold | `tests/test_pio_i2s.py`: assembled opcodes in `rp2040-pio-emulator` 0.88.0 | pass |
| PIO receive program: bit-exact samples, left / right order, zero delay and padding bits, for PCM1808 output delays −10 … +60 ns and for a start before the clocks and at 37 instants inside a running frame (266 runs); sampling point ≥ 119 ns from a data edge | same | pass |

The PIO test was checked to fail when a program is wrong (a changed side-set value and a changed loop count were tried).

**Not covered by any test:** `i2s.c` (DMA, clock output, supervisor), `main.c`, `log.c` (the UART side) and the
TinyUSB callbacks in `audio.c`, including the bus-state handling, are compiled but not executed anywhere; the
times in §7.1 are estimates; no RP2040 emulator with USB and DMA was used. TinyUSB's
feedback control law is not simulated. The PIO emulation is a logic model without analog effects.

### 10.3 Not verified: needs the first unit

Each item is in `docs/11_risks.md` (FW1 … FW16) for the test plan.

- The firmware boots at all on this board: crystal start-up, Puya flash with the generic `03h` boot stage,
  61.44 MHz PLL lock, flash unique-ID command for the serial number.
- MCLK, BCK and LRCK frequency, duty cycle and edge quality at the converters; real set-up and hold.
- Both PCM1808 start cleanly with the 0.5 s delay and deliver data; the DAC locks to BCK.
- Zero padding of the PCM1808 output (alignment check).
- Enumeration and driverless operation on macOS, Linux and Windows 10 / 11; acceptance of the 4-channel format.
- The host guess for the feedback format, and macOS playback over 10 minutes.
- Feedback loop behaviour with real hosts: no underruns, no drift.
- Absence of clicks at every event of section 8.
- Noise: capture noise floor with the PLL-derived MCLK, with and without a 10 kHz tone; no USB-frame-rate (1 kHz)
  or clock-related tones in the analog outputs.
- DFU detach on each operating system; the WinUSB binding on Windows.
- Supply current of the digital section (budget 38 mA typical on +3V3) and its effect on idle power.
- Latency figures of section 7.
- The longest main-loop pass (`loop max` in the UART log) against the 3.0 ms lead (FW15).
- Sleep / wake of the computer with open streams; a bus reset during playback (FW16, FW6).

## 11. Requirements check

| SPEC | Met by | Status |
|---|---|---|
| Philosophy: digital invisible, no digital mixing or DSP | no control, LED or setting depends on the firmware; no feature unit; bit-exact copying | by design |
| 6, 7 analog monitoring without computer, enumeration or firmware | firmware drives only the converter clocks, the DAC data and XSMT; none is in the analog path | by design; standalone test in the test plan |
| 14 no pops | section 8 | logic implemented; audibility is a bench item |
| 21 / 15 clean playback | no log call can pause the main loop beyond the DAC ring lead, section 7.1 | host-tested model; pass times estimated, measured by the firmware itself on the first unit (FW15) |
| 15 UAC2, driverless, 24 bit, ≥ 48 kHz | section 2; 48 kHz only (A01) | descriptors tested statically; hosts not tried |
| 16 2 channels from, bass + stereo loopback to the computer | section 2 | implemented; fourth channel documented |
| 17 update over USB without opening the case | section 9 | implemented; not tried |
| 18 on whenever powered, idle power | no standby logic; clocks always on; suspend changes nothing but the DAC mute | digital current to be measured |
| 21 no USB whine, no periodic sample drops | integer clock dividers, asynchronous endpoints with explicit feedback, section 6 | by design; noise measurement in the test plan |

## 12. Hand-over

- **docs phase / test plan:** `firmware/README.md` §8 is the firmware part of the bring-up plan; §10.3 above is the
  list of bench items. First USB test on Linux (most diagnostic output), then macOS, then Windows. Scope items:
  the three clocks; `DAC_XSMT` and the DAC output at stream start / stop, at a supervisor mute with signal
  playing and at a forced reset (TP603 to ground) while music plays; BCK against DOUT / DIN at the RP2040 pins.
- **Assembly guide:** first flash = `firmware/README.md` §4 (no tools). State that the unit works as an analog
  device before flashing. Do not fit X601 / R629.
- **User manual:** 48 kHz only; channel list of section 2; update procedure; the audio device disappears from the
  computer while an update runs, the bass stays audible.
- **Hardware (next revision, not needed for prototype v1):** `OSC_OUT` also to GPIO20 or GPIO22 (§3.4).

### Open items for other phases (from the firmware review; the same list is in `docs/11_risks.md`)

| ID | Owner | Item |
|---|---|---|
| FO-1 | pcb (only if routing allows) | optional unpopulated 0603 link from `OSC_OUT` to GPIO20 (RP2040 pin 31, clock input); otherwise next board revision |
| FO-2 | jlcpcb | X601 and R629 are do-not-place: absent from BOM and CPL |
| FO-3 | docs, assembly guide | "do not fit X601 / R629", with the reason (FW10) |
| FO-4 | docs, `docs/12_compliance.md` | (a) replace the pid.codes test IDs 1209:0001 / 0002 before a unit is sold or given away: a line of the "Before selling or giving away a unit" checklist; (b) about 0.24 A in USB suspend against the 2.5 mA USB 2.0 allows (AF3): known deviation |
| FO-5 | docs, test plan | bass level step and click at **stream open / close**, Mix at centre, bass playing (the DAC is muted whenever no playback stream is open); remedy to evaluate if a step is found: XSMT high whenever the clocks run |
| FO-6 | docs, test plan | DAC-side noise: line output spectrum with a −1 dBFS 10 kHz tone and with digital silence; 1 kHz and 48 kHz-related tones |
| FO-7 | docs, test plan | behind a high-speed hub, directly on a USB 3 port, bus reset during playback |
| FO-8 | docs, user manual | the loopback is on capture channels 3 / 4, not on the first two; channel list and how to select them |
