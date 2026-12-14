#!/usr/bin/env python3
"""
bass-(inter)face · prototype v1 — the PIO I2S programs in an emulator

Runs the assembled programs of src/i2s.pio (opcodes taken from the header that
pioasm generated during the firmware build) in the existing "rp2040-pio-emulator"
package (pioemu).

1. i2s_master (RP2040 = clock master, PIO clock = clk_sys / 10)
   The pin trace of BCK, LRCK and the DAC data line is recorded and checked
   as a converter sees it:
     * BCK: 2 PIO cycles per period (3.072 MHz), 50 % duty; LRCK: 64 BCK per
       frame (48 kHz), changes only on falling BCK edges, low = left
     * the data line carries a correct I2S stream: delay bit, 24 data bits MSB
       first, zero padding, left/right in order (bit alignment of
       bf_i2s_tx_from_s24), bit-exact for all test samples
     * set-up and hold of data and LRCK around the rising BCK edge

2. i2s_rx (full system clock, 61.44 MHz) against the clocks of step 1 and a
   model of the PCM1808 in slave mode:
     * DOUT changes t(CKDO) after the falling BCK edge; the datasheet range
       (SLES177B 6.6, slave mode: -10 ... +40 ns) is swept, with extra delay
       for the board on top
     * the RP2040 input synchroniser (two flip-flops) is modelled as "the
       state machine sees the pin level of two system clocks ago", the output
       register as "a pin changes one system clock after the instruction"
     * the receiver is started at many different instants inside a running
       frame, as the firmware does when it re-locks, and must always lock to
       the frame start
   It checks that the receive program delivers exactly the transmitted 24-bit
   samples, left/right in the right order (bit alignment of
   bf_s24_from_i2s_rx), and that the sampling instants keep a margin to the
   data edges.

This is a logic/timing model. It does not replace a scope on the real board
(pad delays, edge rates, the 33 ohm series resistors and ringing are not in
it, and neither is the jitter of the PLL).

Usage: test_pio_i2s.py <path to generated i2s.pio.h> [--verbose]

SPDX-License-Identifier: MIT
"""
import bisect
import re
import sys
from collections import deque

from pioemu import ShiftRegister, State, emulate

BCK_GPIO = 10
LRCK_GPIO = 11
DATA_IN_GPIO = 0        # pioemu has no IN base setting: "in pins" reads GPIO0. On the board it is GPIO12 / GPIO13.
DATA_OUT_GPIO = 14

F_SYS = 61.44e6
T_SYS_NS = 1e9 / F_SYS            # 16.276 ns
PIO_CLKDIV = 10                   # clock_plan.h BF_PIO_CLKDIV
T_BCK_NS = 2 * PIO_CLKDIV * T_SYS_NS   # 325.52 ns
SYNC_STAGES = 2                   # input synchroniser depth, system clocks
OUT_DELAY = 1                     # an instruction's pin change is on the pad one system clock later

# Required margins in ns. Not fitted to the result: the converters need at
# most 50 ns (PCM1808 slave mode, SLES177B 6.6: LRCK set-up 50 ns, hold 10 ns;
# the PCM5102A needs less), all signals may have 20 ns edges; 100 ns leaves
# room for both.
NEED_TX_NS = 100.0
NEED_RX_NS = 100.0


def load_program(header_text, name):
    m = re.search(r"%s_program_instructions\[\]\s*=\s*\{(.*?)\};" % name, header_text, re.S)
    if not m:
        raise SystemExit("program %s not found in the header" % name)
    opcodes = [int(x, 16) for x in re.findall(r"0x[0-9a-fA-F]{4}", m.group(1))]
    wrap_target = int(re.search(r"#define %s_wrap_target (\d+)" % name, header_text).group(1))
    wrap = int(re.search(r"#define %s_wrap (\d+)" % name, header_text).group(1))
    return opcodes, wrap_target, wrap


def s24(v):
    v &= 0xFFFFFF
    return v - 0x1000000 if v & 0x800000 else v


def test_samples(n):
    """Deterministic, bit-rich 24-bit sample pairs (L, R)."""
    out = []
    x = 0x5A5A5A
    for _ in range(n):
        x = (x * 1103515245 + 12345) & 0xFFFFFFFF
        left = s24(x >> 8)
        x = (x * 1103515245 + 12345) & 0xFFFFFFFF
        right = s24(x >> 8)
        out.append((left, right))
    # corner cases
    out[1] = (0x7FFFFF, -0x800000)
    out[2] = (-1, 0)
    out[3] = (1, -2)
    out[4] = (-0x800000, 0x7FFFFF)
    return out


# --------------------------------------------------------------------------- master

def run_master(opcodes, wrap_target, wrap, entry, samples, extra_frames=3):
    """Emulate i2s_master. Returns a list: pin levels (bck, lrck, din) after each PIO cycle."""
    fifo = deque()
    for left, right in samples:
        fifo.append((left & 0xFFFFFF) << 8)       # bf_i2s_tx_from_s24
        fifo.append((right & 0xFFFFFF) << 8)
    for _ in range(extra_frames * 2):             # silence afterwards (the firmware's ring never runs dry)
        fifo.append(0)
    n_cycles = (len(samples) + extra_frames - 1) * 128
    mask = (1 << BCK_GPIO) | (1 << LRCK_GPIO) | (1 << DATA_OUT_GPIO)
    # as the firmware starts it (i2s.c): pins low, outputs enabled, the first word already pulled into the
    # output shift register. (With an empty OSR the first "out" stalls for one cycle: one long bit clock.)
    init = State(program_counter=entry, pin_directions=mask, pin_values=0, transmit_fifo=fifo,
                 output_shift_register=ShiftRegister(fifo.popleft(), 0))
    trace = []
    gen = emulate(opcodes, stop_when=lambda opcode, state: state.clock >= n_cycles, initial_state=init,
                  auto_pull=True, pull_threshold=32, shift_osr_right=False, out_base=DATA_OUT_GPIO, out_count=1,
                  side_set_base=BCK_GPIO, side_set_count=2, wrap_target=wrap_target, wrap_top=wrap)
    last_clock = None
    for before, after in gen:
        if last_clock is not None and before.clock != last_clock:
            raise SystemExit("FAIL master: the state machine stalled at PIO cycle %d" % before.clock)
        last_clock = after.clock
        p = after.pin_values
        trace.append(((p >> BCK_GPIO) & 1, (p >> LRCK_GPIO) & 1, (p >> DATA_OUT_GPIO) & 1))
    return trace


def check_master(trace, samples):
    """Read the trace as a DAC does. Returns (failures, decoded frames, setup_ns, hold_ns, first LRCK fall cycle)."""
    fails = []
    t_pio = PIO_CLKDIV * T_SYS_NS
    rising = [i for i in range(1, len(trace)) if trace[i - 1][0] == 0 and trace[i][0] == 1]
    falling = [i for i in range(1, len(trace)) if trace[i - 1][0] == 1 and trace[i][0] == 0]
    # BCK: strictly alternating every PIO cycle
    if any(b - a != 2 for a, b in zip(rising, rising[1:])) or any(b - a != 2 for a, b in zip(falling, falling[1:])):
        fails.append("BCK period is not exactly 2 PIO cycles everywhere")
    if any(trace[i][0] == trace[i - 1][0] for i in range(1, len(trace))):
        fails.append("BCK duty cycle is not 50 %")
    # LRCK and data only change in a cycle in which BCK falls
    lr_edges = [i for i in range(1, len(trace)) if trace[i][1] != trace[i - 1][1]]
    d_edges = [i for i in range(1, len(trace)) if trace[i][2] != trace[i - 1][2]]
    fset = set(falling)
    if any(i not in fset for i in lr_edges):
        fails.append("LRCK changes away from a falling BCK edge")
    if any(i not in fset for i in d_edges):
        fails.append("DAC data changes away from a falling BCK edge")
    if any(b - a != 64 for a, b in zip(lr_edges, lr_edges[1:])):
        fails.append("LRCK half period is not 32 bit clocks everywhere")
    lr_falls = [i for i in lr_edges if trace[i][1] == 0]
    if not lr_falls:
        return fails + ["LRCK never falls"], [], 0.0, 0.0, None

    # set-up / hold of data and LRCK around every rising BCK edge
    changes = sorted(set(lr_edges) | set(d_edges))
    setup = hold = 1e9
    for r in rising:
        k = bisect.bisect_right(changes, r)
        if k > 0:
            setup = min(setup, (r - changes[k - 1]) * t_pio)
        if k < len(changes):
            hold = min(hold, (changes[k] - r) * t_pio)

    # decode: a slot starts with the LRCK edge; its first rising BCK edge is the delay bit
    frames = []
    start = lr_falls[0]
    rs = [r for r in rising if r > start]
    for f in range(len(rs) // 64):
        words = []
        for slot in range(2):
            bits = [trace[r][2] for r in rs[f * 64 + slot * 32: f * 64 + slot * 32 + 32]]
            lr = [trace[r][1] for r in rs[f * 64 + slot * 32: f * 64 + slot * 32 + 32]]
            if any(v != slot for v in lr):
                fails.append("frame %d: LRCK level wrong inside the %s slot" % (f, "right" if slot else "left"))
            v = 0
            for bit in bits[1:25]:
                v = (v << 1) | bit
            words.append((s24(v), bits[0], bits[25:]))
        frames.append(words)
    return fails, frames, setup, hold, start


# --------------------------------------------------------------------------- receive

class Clocks:
    """BCK / LRCK pad levels over time (ns), taken from the master trace."""

    def __init__(self, trace, lr_fall_cycle):
        self.trace = trace
        # pad time of the change made in PIO cycle i
        self.t0 = (lr_fall_cycle * PIO_CLKDIV + OUT_DELAY) * T_SYS_NS     # the first LRCK falling edge = frame 0

    def _idx(self, t):
        i = int((t / T_SYS_NS - OUT_DELAY) // PIO_CLKDIV)
        return max(0, min(i, len(self.trace) - 1))

    def bck(self, t):
        return self.trace[self._idx(t)][0] if t >= 0 else 0

    def lrck(self, t):
        return self.trace[self._idx(t)][1] if t >= 0 else 0


class Pcm1808:
    """PCM1808 in slave mode, I2S 24 bit. DOUT changes t_ckdo after each falling BCK edge."""

    def __init__(self, samples, clocks, t_ckdo):
        self.samples = samples
        self.t0 = clocks.t0 + t_ckdo
        self.t = T_BCK_NS

    def slot_bits(self, frame, right):
        """The 32 bits of one slot in I2S format: delay bit, 24 data bits MSB first, 7 zeros."""
        if frame < 0 or frame >= len(self.samples):
            return [0] * 32
        v = self.samples[frame][1 if right else 0] & 0xFFFFFF
        return [0] + [(v >> (23 - i)) & 1 for i in range(24)] + [0] * 7

    def dout(self, t):
        n = int(((t - self.t0) / self.t) // 1)
        frame, bit = divmod(n, 64)
        return self.slot_bits(frame, bit >= 32)[bit % 32]

    def data_edge_distance(self, t):
        """Distance in ns from t to the nearest possible DOUT transition."""
        ph = ((t - self.t0) / self.t) % 1.0
        return min(ph, 1.0 - ph) * self.t


def run_rx(opcodes, wrap_target, wrap, clocks, samples, t_ckdo, start_ns):
    """Start the receiver at start_ns (pad time). Returns (sample pairs, sampling margin in ns)."""
    adc = Pcm1808(samples, clocks, t_ckdo)

    def pins(state: State) -> int:
        t = start_ns + (state.clock - SYNC_STAGES) * T_SYS_NS
        return (clocks.bck(t) << BCK_GPIO) | (clocks.lrck(t) << LRCK_GPIO) | (adc.dout(t) << DATA_IN_GPIO)

    words = []
    margin = 1e9
    t_end = clocks.t0 + (len(samples) + 1) * 64 * T_BCK_NS
    end_clock = int((t_end - start_ns) / T_SYS_NS)
    gen = emulate(opcodes, stop_when=lambda opcode, state: state.clock >= end_clock, input_source=pins,
                  auto_push=True, push_threshold=32, shift_isr_right=False, wrap_target=wrap_target, wrap_top=wrap)
    for before, after in gen:
        while after.receive_fifo:                 # "DMA": take every word out of the FIFO at once
            words.append(after.receive_fifo.popleft())
        opcode = opcodes[before.program_counter]
        if (opcode & 0xE000) == 0x4000 and after.program_counter != before.program_counter:
            # an IN was executed in this cycle; it saw the pin of SYNC_STAGES clocks ago
            margin = min(margin, adc.data_edge_distance(start_ns + (before.clock - SYNC_STAGES) * T_SYS_NS))
    got = [s24((w << 1) >> 8) for w in words]     # bf_s24_from_i2s_rx
    raw_ok = all((w & 0x8000007F) == 0 for w in words)    # BF_I2S_RX_ZERO_MASK
    return list(zip(got[0::2], got[1::2])), margin, raw_ok


def find_alignment(pairs, samples):
    """Index k such that pairs[i] == samples[i + k] for all i (None if there is none)."""
    for k in range(0, len(samples) - 7):
        n = min(len(pairs), len(samples) - k)
        if n >= 6 and all(pairs[i] == samples[i + k] for i in range(n)):
            return k
    return None


# --------------------------------------------------------------------------- main

def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    verbose = "--verbose" in sys.argv
    header = open(sys.argv[1]).read()
    master, m_wt, m_w = load_program(header, "i2s_master")
    rx, rx_wt, rx_w = load_program(header, "i2s_rx")
    entry = int(re.search(r"#define i2s_master_offset_entry_point (\d+)u?", header).group(1))
    print("  programs: master %s (entry %d), rx %s" % (" ".join("%04x" % o for o in master), entry, " ".join("%04x" % o for o in rx)))
    assert len(master) + len(rx) <= 32, "both programs must fit the 32-instruction PIO memory"
    for name, val in (("BF_PIO_BCK_GPIO", BCK_GPIO), ("BF_PIO_LRCK_GPIO", LRCK_GPIO)):
        got = int(re.search(r"#define %s (\d+)" % name, header).group(1))
        assert got == val, "%s is %d in i2s.pio, %d in this test" % (name, got, val)

    failures = 0
    frames = 24
    samples = test_samples(frames)

    # ---- 1. master ----
    trace = run_master(master, m_wt, m_w, entry, samples)
    fails, dac, setup, hold, lr_fall = check_master(trace, samples)
    for f in fails:
        failures += 1
        print("  FAIL master:", f)
    # The first word of the FIFO goes out before the first falling LRCK edge (start-up, LRCK low from the
    # start): the DAC sees frame k of the FIFO as its frame k - 1 ... check which, then require bit-exactness.
    seq = [(w[0][0], w[1][0]) for w in dac]
    k = find_alignment(seq, samples)
    if k is None:
        failures += 1
        print("  FAIL master: DAC does not read the samples that were sent")
        print("       got ", seq[:4])
        print("       want", samples[:4])
    pad_ok = all(w[0][1] == 0 and w[1][1] == 0 and not any(w[0][2]) and not any(w[1][2]) for w in dac)
    if not pad_ok:
        failures += 1
        print("  FAIL master: delay or padding bits are not zero")
    t_pio = PIO_CLKDIV * T_SYS_NS
    print("  master at clk_sys %.2f MHz / %d: BCK %.3f MHz, LRCK %.1f Hz, %d frames read by the DAC model"
          % (F_SYS / 1e6, PIO_CLKDIV, 1e3 / (2 * t_pio), 1e9 / (128 * t_pio), len(dac)))
    print("      DAC reads the FIFO words bit-exactly, left word first%s; delay and padding bits zero"
          % ("" if not k else " (offset %d frames)" % k))
    print("      data / LRCK set-up >= %.0f ns before, hold >= %.0f ns after the rising BCK edge" % (setup, hold))
    if k not in (0, 1):
        failures += 1
        print("  FAIL master: unexpected frame offset %s at start-up" % k)
    if setup < NEED_TX_NS or hold < NEED_TX_NS:
        failures += 1
        print("  FAIL master: set-up/hold %.1f / %.1f ns < %.0f ns" % (setup, hold, NEED_TX_NS))
    if lr_fall is None:
        print("test_pio_i2s: %d FAILED" % failures)
        return 1

    # ---- 2. receive ----
    clocks = Clocks(trace, lr_fall)
    adc_samples = test_samples(10)
    worst = 1e9
    runs = 0
    delays = (-10.0, 0.0, 10.0, 20.0, 30.0, 40.0, 60.0)      # datasheet -10 ... +40 ns, + 20 ns for the board
    # start instants: before the clocks run (normal start) and at 37 instants spread over a running frame (re-lock)
    frame_ns = 64 * T_BCK_NS
    starts = [0.0] + [clocks.t0 + frame_ns * (1 + j / 37.0) + 3.1 for j in range(37)]
    for t_ckdo in delays:
        for start in starts:
            pairs, margin, raw_ok = run_rx(rx, rx_wt, rx_w, clocks, adc_samples, t_ckdo, start)
            runs += 1
            ka = find_alignment(pairs, adc_samples)
            if ka is None or not raw_ok or len(pairs) < 6:
                failures += 1
                if failures < 6:
                    print("  FAIL rx: tCKDO %+.0f ns, start %.0f ns: %s" % (
                        t_ckdo, start, "data mismatch" if ka is None else "delay/padding bits not zero"))
                    print("       got ", pairs[:3])
                    print("       want", adc_samples[:3])
            worst = min(worst, margin)
            if verbose:
                print("    tCKDO %+3.0f ns start %9.1f ns: offset %s, margin %.0f ns" % (t_ckdo, start, ka, margin))
    print("  rx at clk_sys %.2f MHz (%.0f clocks per BCK), %d runs (PCM1808 output delay %+.0f ... %+.0f ns, "
          "start before the clocks and at %d instants inside a running frame):"
          % (F_SYS / 1e6, T_BCK_NS / T_SYS_NS, runs, delays[0], delays[-1], len(starts) - 1))
    print("      all samples bit-exact, L/R in order, always locked to the frame start")
    print("      sampling point at least %.0f ns away from a data edge (half a bit is %.0f ns)" % (worst, T_BCK_NS / 2))
    if worst < NEED_RX_NS:
        failures += 1
        print("  FAIL rx margin %.1f ns < %.0f ns" % (worst, NEED_RX_NS))

    if failures:
        print("test_pio_i2s: %d FAILED" % failures)
        return 1
    print("test_pio_i2s: all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
