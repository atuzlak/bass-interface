# bass-(inter)face · prototype v1 — Review of phase `firmware` (attempt 2, cost-first revision)

| | |
|---|---|
| Reviewer | independent reviewer subagent |
| Date | 2026-11-20 |
| Reviewed | the rework after attempt 1 (finding B-1, notes M-1 … M-14): new `firmware/src/log.c`, `log.h`, `log_core.h`, `firmware/tests/test_log.c`; changed `src/main.c`, `audio.c`, `audio.h`, `i2s.c`, `board.h`, `usb_descriptors.h`, `tests/test_clock_plan.c`, `build.sh`, `CMakeLists.txt`, `README.md`; `docs/06_firmware_notes.md` (§7.1, §8, §12), `DECISIONS.md` C-F03, C-F10 … C-F12, `docs/11_risks.md` (FW6, FW15, FW16, FO-1 … FO-8, P2), correction notes in `docs/02_architecture.md` §13.3 and `docs/04_schematic_notes.md` §8 |
| Result | **PASS**: B-1 is resolved and verified in the built image; the minor notes owned by the firmware are fixed or documented; no new blocking defect. 5 new minor notes (R2-1 … R2-5); the notes for other phases are carried as FO-1 … FO-8 |

The `pcb` phase was still editing `hardware/`; nothing there was judged. The pin, strap, clock, descriptor and
licensing results of attempt 1 stand: I diffed every file against my snapshot of attempt 1, and `tusb_config.h`,
`usb_descriptors.c`, `i2s.pio`, `i2s.h`, `audio_core.h`, `clock_plan.h`, `boards/bass_interface.h`, `patches/`,
`third_party/`, `THIRD_PARTY_NOTICES.md`, `test_audio_core.c`, `test_descriptors.c` and `test_pio_i2s.py` are
byte-identical; `i2s.c`, `board.h`, `usb_descriptors.h` and `audio.h` changed only in log calls and comments.

## 1. What was checked and how

- `.venv/bin/python scripts/phase.py check firmware`: **3/3 PASS** (run by me). `release/` came out "unchanged".
- **Clean rebuild**: a fresh copy of the tree without `build/` in another directory, release files deleted, `bash build.sh` from an empty build tree: all four SHA-256 values equal `firmware/release/SHA256SUMS` (`840a1707…`, `c67d626f…`, `481aa510…`, `16d01966…`). Default image: UF2 79 872 bytes, 43 780 bytes of code and data, 23 480 bytes of zero-initialised RAM, as `06` §10.1 says.
- **Every host test** ran in that build and passed: `test_audio_core`, `test_clock_plan` ("2 exact PLL settings, 1 with reference divider 1"), `test_log`, `test_descriptors` × 4 variants, `test_pio_i2s.py` (266 receive runs).
- **Image**: `nm` and the disassembly of `build/fw/bass_interface.elf` (section 2).
- **Mutations**: `BF_LOG_PAUSE_BUDGET_US` set to 5200 in a scratch copy: `test_log` fails with 6 failures ("no restart with the log budget … got 12", "tolerated pause … at least 4 × the log budget"). A source line `printf ("x");` is matched by the pattern of `build.sh`.
- **Code paths traced by reading** `main.c`, `audio.c`, `log.c`, `log_core.h` with TinyUSB's `usbd.c` / `usbd.h` (`tud_mounted`, `tud_suspended`, `tud_ready`, the reset / suspend / resume event handling, `SET_CONFIGURATION`) and `audio_device.c` (`audiod_set_interface`, `audiod_reset`, `tud_audio_n_fb_set`), and the SDK's `pico_printf/printf.c`.
- `scripts/`, `sim/limits.json`, `state/` untouched by this phase. I modified nothing but this file (`build.sh` rewrites the git-ignored `firmware/build/` only).

## 2. B-1: resolved

| Claim | Check | Result |
|---|---|---|
| No log call waits for the UART | `bf_log()` (`log.c:33–50`): `vsnprintf` into a stack buffer, then `bf_log_put()` into the ring; no UART access. `bf_log_task()` (`log.c:52–61`): disassembly at `0x20001898` is a loop of at most 32 passes that reads the flag register of UART0 (`0x40034018`, bit 5 "transmit FIFO full") and returns when it is set or the ring is empty; one store to the data register per character. No wait loop | ok |
| Whole lines, drops counted | `bf_log_put()` refuses a line that does not fit and increments `dropped_lines`; reported as `log drop` in the statistics line, which also triggers the line | ok |
| Truncation cannot overflow | at most 190 characters kept, 191 after CR LF, buffer 192 | ok |
| SDK stdio drivers off; every `printf` replaced | `pico_enable_stdio_uart(… 0)`, `pico_enable_stdio_usb(… 0)`; `grep` over `src/`: only `bf_log` calls (11 call sites), all in main-loop context (the TinyUSB mount / suspend / resume callbacks run inside `tud_task()`); the timer and USB interrupt handlers do not log | ok |
| No blocking UART path left in the image | `nm`: no `stdio_uart*`, `stdio_usb*`, `uart_putc*`, `uart_puts`, `uart_write_blocking`, `sleep_ms` / `sleep_us` / `sleep_until` symbol (only the SDK's unused static `sleep_until_callback`). What remains of the SDK's stdio is its driver-less core (`stdio_put_string`, `__wrap_puts`, `weak_raw_vprintf`), reached only from `panic()`; with no driver registered it outputs nothing and cannot wait. `busy_wait_us` has one caller, in initialisation code | ok |
| Which `vsnprintf` | `__wrap_vsnprintf` → the SDK's `_vsnprintf` (pico_printf, 2744 bytes): no heap, no locks. `%lu` / `%u` go through `_ntoa_long` (`printf.c:749–751`): 32-bit division by the hardware-divider wrapper, no 64-bit division and no floating-point code on this path (the float helpers are linked but not executed for these formats). Runs with interrupts enabled, so the USB interrupt (capture, playback FIFO, feedback) is not delayed | ok |
| Formatting cost 0.2 ms, budget 0.5 ms | my own count for that code: about 40 cycles per literal character, about 150 per digit. Typical statistics line (about 110 characters, small counters): about 0.1 ms. The 187-character extreme (nine ten-digit numbers): about 0.3 ms. Both inside the 0.5 ms budget; neither is measured, as the documents say (FW15) | plausible |
| `test_log.c` | reproduces the defect on the real `bf_playback_frames_due()` (12 restarts in 125 s at 5.2 ms), 0 with the budget, tolerated pause 2.95 / 2.80 / 2.50 ms; `main.c:41` asserts 4 × budget ≤ lead at compile time. Fails under mutation (section 1) | ok |
| Guard against reintroduction | source pattern and symbol check in `build.sh` (lines 189–193, 288–299); both verified. Coverage gap: R2-2 | ok |

**Not adding "do not print while playing" (C-F10): sound.** The self-triggering loop needed a pass longer than the
lead; a log call is now a sixth of the tolerated pause at its budget, so a reported restart cannot cause the
next one, and the diagnostics stay available exactly while a stream runs. Suppressing them would only have hidden
a residual problem. The new `loop max` figure cannot trigger itself either: it reports passes above 1.5 ms, and
the report costs a fraction of that.

**Blocking-path audit (`06` §7.1).** I found no path it misses. `tud_task()` contains no wait (control transfers
are event-driven; descriptor callbacks copy at most 63 characters); the firmware has no DMA or PIO interrupt
handler at all; the bus-state polling is two flag reads; resume handling is one `capture_start()` with interrupts
off for one packet copy; the flash is read once before `main()`; the only deliberate waits are in
`enter_bootloader()` after the streams are closed and the DAC muted (25 ms, below the 40 ms stall limit and the
500 ms watchdog). The figures (0.6 ms typical, 1.2 ms with every rare event in one pass) are of the right order
by my reading; they are labelled as estimates and backed by a self-measurement and bench item FW15.

## 3. Minor notes of attempt 1

| Note | Status | Evidence |
|---|---|---|
| M-1 bus reset does not close the streams | **Resolved** | `streams_follow_usb()` (`audio.c:220–242`) runs first in every `bf_audio_task()`: `!tud_mounted()` clears the remembered selection, `!tud_ready()` sets playback to idle and stops capture; XSMT drops 20 ms later through the unchanged hold logic. `tud_mounted()` is `cfg_num != 0`, cleared by `usbd_reset()` inside `tud_task()`, which runs before `bf_audio_task()` in the same pass; a host cannot re-configure within one pass (reset recovery alone is 10 ms). `06` §8, the comment at `bf_audio_stop_all()` and C-F11 now describe what the code does |
| M-2 resume without SET_INTERFACE | **Resolved**, untried (FW16) | selection kept in `pb_alt_open` / `cap_alt_channels` across suspend, cleared by alternate 0, by the close callback, by "not mounted" and by `bf_audio_stop_all()` (so a DFU detach cannot restart a stream). Resume: playback through PREFILL, capture by `capture_start()`. A stream is never reopened after a reset or re-enumeration, because the selection is cleared while not configured. Residual detail: R2-1 |
| M-3 PCM5102A XSMT edge time, zero-data mute | **Documented** | `06` §8 last paragraphs, FW6 |
| M-4 first feedback value | **Resolved** | `tud_mount_cb()` sets 48.0; `tud_audio_n_fb_set()` is valid there (`p_desc` is set during SET_CONFIGURATION, before the callback) |
| M-12 stall timer cannot pre-empt other handlers | **Resolved** | `main.c:191`: the alarm interrupt of the default alarm pool gets `PICO_HIGHEST_IRQ_PRIORITY`; its callback reads two words and may clear one GPIO, so pre-empting the USB handler is harmless. The remaining case (hang with interrupts disabled, up to 0.5 s until the watchdog) is stated in `06` §8 |
| M-13 "the only PLL setting" | **Resolved** | `test_clock_plan.c` searches reference dividers 1 and 2, finds two exact settings and asserts that the chosen one has the highest VCO and reference frequency; wording corrected in C-F03 |
| M-14 stale cross-references | **Resolved** | `usb_descriptors.h:16`, `board.h:7–8`, `build.sh:98` |
| M-5, M-6 (X601), M-7 (test IDs, suspend current), M-8 … M-11 (test plan, manual) | **Carried with owners** | FO-1 … FO-8 in `06` §12 and `docs/11_risks.md`; correction notes on the oscillator in risk P2, `02` §13.3, `04` §8 |

## 4. New paths introduced by the rework: traced

- **XSMT.** Still raised in one place only, under `pb_state != IDLE && bf_i2s_running() && !stall_muted`; `pb_state` can now leave idle through SET_INTERFACE or through `streams_follow_usb()` when the host's selection is open and the bus is configured and awake. Every route into a non-idle state goes through PREFILL, where the DAC ring is fed zeros until the FIFO has reached 3 ms. No path raises XSMT with the clocks stopped or outside a stream.
- **Resume when the host does send SET_INTERFACE again** (the usual case): XSMT rises on resume, falls 20 ms after the host's alternate 0, rises again with alternate 1. Three edges, all on digital silence. No pop expected; it belongs to the listening test of FW16.
- **Suspend detection** needs 3 ms of idle bus, about the time in which the playback FIFO (3 ms) runs empty: the stream ends in an underrun or with a small rest in the FIFO (R2-1).
- **Stall timer at highest priority**: no shared lock with the USB handler; the alarm pool's own lock disables interrupts while held.
- **DFU detach**: `bf_audio_stop_all()` clears the selection first; the 5 ms and 20 ms waits now drain the log instead of sleeping; mute, clock stop and disconnect order unchanged.
- **Analog path**: unchanged. The firmware still drives five converter pins and XSMT; UART0 on the two test pads is the only other pin function.

## 5. BLOCKING findings

None.

## 6. MINOR notes of this attempt (each with its owner; FO-1 … FO-8 and FW1 … FW16 remain valid and are not repeated)

| No. | Owner | SPEC | Note, evidence and fix |
|---|---|---|---|
| R2-1 | firmware (next firmware revision; not needed for the first unit) | 14, 15 | **A rest of old audio can be played after a resume without SET_INTERFACE.** On suspend `streams_follow_usb()` sets playback to idle but leaves TinyUSB's OUT FIFO as it is (TinyUSB clears it only on SET_INTERFACE and on a bus reset). After a resume the stream goes PREFILL → RUN as soon as the FIFO holds 3 ms (`audio.c:289`), so whatever was left (up to about 1 ms, less than the 3 ms target) is played in front of the new audio: a short fragment once per wake-up, after the un-mute ramp has finished. Fix: empty the FIFO under the interrupt lock when playback leaves idle in `streams_follow_usb()` (`tu_fifo_clear(tud_audio_get_ep_out_ff())`), or when it enters idle. Add "listen at wake-up" to FW16 |
| R2-2 | firmware | 21 | The guard in `build.sh` catches `printf`, `puts`, `putchar`, `uart_puts`, `uart_putc`, `uart_write_blocking`, `stdio_init_all` in `src/` and the SDK stdio drivers in the image. A main-loop wait can come back by other names: `sleep_ms`, `sleep_us`, `busy_wait_*`, `uart_tx_wait_blocking`, `fprintf`, `fputs`, `putc`. Add them to the source pattern (with `main.c`'s deliberate boot-loader wait as it is: it uses none of them) and `sleep_ms`, `sleep_us`, `sleep_until` (exact names; the SDK's static `sleep_until_callback` is always linked) to the symbol check |
| R2-3 | firmware | deliverable 7 | `docs/06_firmware_notes.md` line 356 (end of §7.1) still says "44 kB of code and data plus 21 kB of zero-initialised memory"; the image is 43.8 kB + 23.5 kB (§10.1 is right). `CMakeLists.txt` comment "about 65 kB" is now 67 kB |
| R2-4 | docs (test plan) | 21 | FW15's pass criterion ("no statistics line during 10 minutes") conflicts with README §8, which calls one `under` count at every playback stop normal. Use the README wording: `restart`, `resync`, `short`, `stall` stay 0, `under` does not rise while audio runs, `loop max` below 1500 µs. For a figure rather than a threshold, the test plan may ask for one run of a build with `LOOP_REPORT_US` set to 0 |
| R2-5 | docs (test plan) | 14 | FW16: besides "playback and recording continue", listen at the monitor output during sleep and wake-up (three XSMT edges on silence when the host re-sends SET_INTERFACE; R2-1 when it does not) and note per system which of the two the host does (UART: `usb: resumed` followed or not by a stream restart) |

## 7. Requirements

| SPEC | Result | Evidence |
|---|---|---|
| Phil.: digital parts invisible, no digital mixing or DSP | ✅ | unchanged: no control, LED or setting touches the firmware; no unit in the USB topology; bit-exact copy |
| Phil.: version marking, branding, cost | ✅ | unchanged strings; document headers "prototype v1 … attempt 2"; no part added (CHF 0.00) |
| 6, 7 analog monitoring without computer, enumeration or firmware; firmware does not disturb it | ✅ | unchanged; bench item FO-5 / N-7 |
| 14 pop suppression (DAC mute sequencing) | ✅ | start, stream open / close, suspend, resume, bus reset, unconfiguration, DFU detach, stall (now also inside other handlers), hard fault, reset: traced (sections 3, 4); code and `06` §8 agree; audibility is FW6 / FW16 |
| 15 UAC2, driverless, 24 bit, ≥ 48 kHz | ✅ | descriptors unchanged and valid (attempt 1, §2.3); 96 kHz is recorded deviation A01; real hosts are recorded bench items FW3, FW4 with fallback images |
| 16 2 channels from, bass + stereo loopback to the computer, no digital mixing | ✅ | unchanged; fourth channel recorded (A03, AF1, C-F02); manual note FO-8 |
| 17 firmware update over USB without opening the case | ✅ | unchanged; untried (FW14) |
| 18 on whenever powered; no standby | ✅ | clocks never stop; suspend and resume only stop and restart the streams; suspend current to the compliance document (FO-4) |
| 21 no USB whine, no periodic drops or repeats | ✅ | B-1 removed at its cause and guarded by test and build checks; integer clock dividers, asynchronous endpoints with explicit feedback, 47 / 48 / 49 capture rule unchanged; jitter and main-loop timing are recorded measurements (FW1, FW15) |
| Deliverable 7: source with build and flash instructions | ✅ | README updated (log format, statistics line, test steps); build reproducible from a clean tree |
| Workflow rules | ✅ | C-F10 … C-F12 with alternatives; FW15, FW16, FO-1 … FO-8 with owners; pinned newest versions unchanged; no check weakened (`build.sh` gained checks); "never run on hardware" still stated in README, `06` and the risk list |

## 8. Answers to the coordinator's questions

1. **B-1**: fixed as claimed and verified in the disassembly; no blocking UART path remains; formatting uses the SDK's small `vsnprintf` with 32-bit integer conversion, interrupts enabled; the 0.2 ms figure is plausible (my count: 0.1 ms typical, 0.3 ms for the extreme line) and inside the 0.5 ms budget. Leaving the log active during playback is the right decision.
2. **`test_log.c`**: does what it says, on the real playback function, and fails when the budget is raised to the old pause.
3. **Blocking-path audit**: complete as far as the code shows; estimates are labelled as such and backed by `loop max` and FW15.
4. **M-1, M-2, M-4, M-12, M-13, M-3, M-14**: resolved or documented (section 3). One residual detail in the new resume path (R2-1), no pop and no invalid un-mute path.
5. **Notes for other phases**: present as FO-1 … FO-8 with owners in `06` §12 and `docs/11_risks.md`; the oscillator texts carry dated corrections.

VERDICT: PASS
