#!/usr/bin/env python3
"""
bass-(inter)face · prototype v1 — PIO I2S slave programs in an emulator

Runs the assembled programs of src/i2s.pio (opcodes taken from the header that
pioasm generated during the firmware build) in the existing "rp2040-pio-emulator"
package (pioemu), against a model of the PCM1865 as I2S clock master:

  * BCK 3.072 MHz, LRCK 48 kHz, 64 bit clocks per frame, I2S format
  * LRCK and DOUT change after the falling BCK edge with the delays of the
    PCM186x datasheet (SLAS831D, master mode: tCKLR and tCKDO -10 ... +20 ns)
  * the RP2040 input synchroniser (two flip-flops) is modelled as "the state
    machine sees the pin level of two system clocks ago"
  * the phase between the ADC crystal and the RP2040 clock is swept, and the
    two crystals are detuned against each other

It checks that
  * the receive program delivers exactly the transmitted 24-bit samples,
    left/right in the right order (bit alignment of bf_s24_from_i2s_rx)
  * the transmit program produces a correct I2S stream as a DAC reads it
    (bit alignment of bf_i2s_tx_from_s24)
  * the sampling instants keep a margin to the data edges (review item FW1,
    risk A21), at 48 MHz and at other system clock frequencies

This is a logic/timing model. It does not replace a scope on the real board
(pad delays, edge rates, the 33 Ohm series resistors and ringing are not in it).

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
DATA_IN_GPIO = 0       # pioemu has no IN base setting: "in pins" reads GPIO0. On the board it is GPIO12/13.
DATA_OUT_GPIO = 14

T_BCK_NS = 1e9 / 3.072e6          # 325.52 ns
SYNC_STAGES = 2                   # input synchroniser depth, system clocks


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
    for i in range(n):
        x = (x * 1103515245 + 12345) & 0xFFFFFFFF
        left = s24(x >> 8)
        x = (x * 1103515245 + 12345) & 0xFFFFFFFF
        right = s24(x >> 8)
        out.append((left, right))
    # corner cases
    out[1] = (0x7FFFFF, -0x800000)
    out[2] = (-1, 0)
    out[3] = (1, -2)
    return out


class Adc:
    """PCM1865 as I2S master. Time in ns. The frame starts (LRCK falls) at t = t0 + k * 64 * T_BCK.

    BCK is high in the first half of each period counted from a rising edge; here a bit period
    starts with the FALLING edge:  falling at n*T, rising at n*T + T/2.
    """

    def __init__(self, samples, t0, t_bck, t_cklr, t_ckdo):
        self.samples = samples
        self.t0 = t0
        self.t = t_bck
        self.t_cklr = t_cklr
        self.t_ckdo = t_ckdo

    def bck(self, t):
        ph = ((t - self.t0) / self.t) % 1.0
        return 1 if ph >= 0.5 else 0

    def lrck(self, t):
        # low during the left slot (bit periods 0..31 of a frame), high during the right slot
        n = int(((t - self.t0 - self.t_cklr) / self.t) // 1)
        return 1 if (n % 64) >= 32 else 0

    def slot_bits(self, frame, right):
        """The 32 bits of one slot in I2S format: delay bit, 24 data bits MSB first, 7 zeros."""
        if frame < 0 or frame >= len(self.samples):
            return [0] * 32
        v = self.samples[frame][1 if right else 0] & 0xFFFFFF
        return [0] + [(v >> (23 - i)) & 1 for i in range(24)] + [0] * 7

    def dout(self, t):
        n = int(((t - self.t0 - self.t_ckdo) / self.t) // 1)     # bit period index, changes t_ckdo after the falling edge
        frame, bit = divmod(n, 64)
        return self.slot_bits(frame, bit >= 32)[bit % 32]

    def data_edge_distance(self, t):
        """Distance in ns from t to the nearest possible DOUT transition."""
        ph = ((t - self.t0 - self.t_ckdo) / self.t) % 1.0
        return min(ph, 1.0 - ph) * self.t


def run_rx(opcodes, wrap_target, wrap, f_sys, phase_ns, t_cklr, t_ckdo, bck_ppm, frames=24):
    t_sys = 1e9 / f_sys
    samples = test_samples(frames)
    adc = Adc(samples, t0=40 * T_BCK_NS + phase_ns, t_bck=T_BCK_NS * (1 + bck_ppm * 1e-6), t_cklr=t_cklr, t_ckdo=t_ckdo)

    def pins(state: State) -> int:
        t = (state.clock - SYNC_STAGES) * t_sys
        return (adc.bck(t) << BCK_GPIO) | (adc.lrck(t) << LRCK_GPIO) | (adc.dout(t) << DATA_IN_GPIO)

    words = []
    margin = [1e9]
    end_clock = int((adc.t0 + (frames + 2) * 64 * adc.t) / t_sys)
    gen = emulate(opcodes, stop_when=lambda opcode, state: state.clock >= end_clock, input_source=pins,
                  auto_push=True, push_threshold=32, shift_isr_right=False, wrap_target=wrap_target, wrap_top=wrap)
    for before, after in gen:
        # "DMA": take every word out of the FIFO at once
        while after.receive_fifo:
            words.append(after.receive_fifo.popleft())
        opcode = opcodes[before.program_counter]
        if (opcode & 0xE000) == 0x4000 and after.program_counter != before.program_counter:
            # an IN was executed in this cycle; it saw the pin of SYNC_STAGES clocks ago
            t_sample = (before.clock - SYNC_STAGES) * t_sys
            margin[0] = min(margin[0], adc.data_edge_distance(t_sample))

    got = [((s24((w << 1) >> 8)), ) for w in words]
    got = [g[0] for g in got]
    # Firmware view: even word index = left, odd = right, first word = first complete left slot
    pairs = list(zip(got[0::2], got[1::2]))
    # the state machine starts at the first falling LRCK edge it sees: frame 0 of the model
    # (t0 is 40 bit clocks after the start, LRCK is low before t0 -> it waits for high, then low: frame 1)
    return pairs, samples, margin[0]


def find_alignment(pairs, samples):
    """Index k such that pairs[i] == samples[i + k] for all i (None if there is none)."""
    for k in range(0, 4):
        n = min(len(pairs), len(samples) - k)
        if n >= 8 and all(pairs[i] == samples[i + k] for i in range(n)):
            return k
    return None


def run_tx(opcodes, wrap_target, wrap, f_sys, phase_ns, t_cklr, bck_ppm, frames=24):
    t_sys = 1e9 / f_sys
    samples = test_samples(frames)
    adc = Adc(samples, t0=40 * T_BCK_NS + phase_ns, t_bck=T_BCK_NS * (1 + bck_ppm * 1e-6), t_cklr=t_cklr, t_ckdo=0.0)

    fifo = deque()
    for left, right in samples:
        fifo.append((left & 0xFFFFFF) << 8)
        fifo.append((right & 0xFFFFFF) << 8)

    def pins(state: State) -> int:
        t = (state.clock - SYNC_STAGES) * t_sys
        return (adc.bck(t) << BCK_GPIO) | (adc.lrck(t) << LRCK_GPIO)

    # OSR starts empty (shift count 32), as after pio_sm_init()/restart on the chip
    init = State(pin_directions=1 << DATA_OUT_GPIO, transmit_fifo=fifo, output_shift_register=ShiftRegister(0, 32))
    end_clock = int((adc.t0 + (frames + 1) * 64 * adc.t) / t_sys)
    changes = [(0.0, 0)]            # (time the new level is on the pin, level)
    gen = emulate(opcodes, stop_when=lambda opcode, state: state.clock >= end_clock or not state.transmit_fifo,
                  initial_state=init, input_source=pins, auto_pull=True, pull_threshold=32, shift_osr_right=False,
                  out_base=DATA_OUT_GPIO, out_count=1, wrap_target=wrap_target, wrap_top=wrap)
    last_clock = 0
    for before, after in gen:
        level = (after.pin_values >> DATA_OUT_GPIO) & 1
        if level != changes[-1][1]:
            # a register written in cycle n drives the pin from the next clock edge
            changes.append(((before.clock + 1) * t_sys, level))
        last_clock = after.clock

    change_times = [c[0] for c in changes]

    def din(t):
        return changes[bisect.bisect_right(change_times, t) - 1][1]

    # The DAC: samples DIN on every rising BCK edge; a slot starts at the LRCK edge,
    # its first rising edge carries the delay bit, the next 24 the sample.
    t_end = last_clock * t_sys
    n = 0
    dac = []
    setup = hold = 1e9
    while True:
        t_fall = adc.t0 + n * adc.t                # start of bit period n (falling edge), frame-aligned
        if t_fall + 64 * adc.t > t_end:
            break
        words = []
        for slot in range(2):
            bits = []
            for b in range(32):
                t_rise = t_fall + (slot * 32 + b + 0.5) * adc.t
                bits.append(din(t_rise))
                i = bisect.bisect_right(change_times, t_rise)
                if i > 1:                           # entry 0 is the initial level, not a transition
                    setup = min(setup, t_rise - change_times[i - 1])
                if i < len(change_times):
                    hold = min(hold, change_times[i] - t_rise)
            v = 0
            for bit in bits[1:25]:
                v = (v << 1) | bit
            words.append((s24(v), bits[0], bits[25:]))
        dac.append(words)
        n += 64
    return dac, samples, setup, hold


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    verbose = "--verbose" in sys.argv
    header = open(sys.argv[1]).read()
    rx, rx_wt, rx_w = load_program(header, "i2s_slave_rx")
    tx, tx_wt, tx_w = load_program(header, "i2s_slave_tx")
    print("  programs: rx %s, tx %s" % (" ".join("%04x" % o for o in rx), " ".join("%04x" % o for o in tx)))
    assert len(rx) + len(tx) <= 32, "both programs must fit the 32-instruction PIO memory"

    failures = 0
    # Corners of the PCM1865 master-mode output delays (datasheet: -10 ... +20 ns).
    corners = ((-10.0, -10.0), (-10.0, 20.0), (20.0, -10.0), (20.0, 20.0), (0.0, 0.0))
    phases = 8
    # (system clock, required margins in ns: rx sampling point, tx setup, tx hold).
    # 48 MHz is what the firmware uses; 76.8 MHz is the clock of the documented fallback.
    for f_sys, need_rx, need_su, need_ho in ((48e6, 60.0, 40.0, 60.0), (76.8e6, 60.0, 40.0, 60.0)):
        t_sys = 1e9 / f_sys
        worst_rx = worst_setup = worst_hold = 1e9
        runs = 0
        for t_cklr, t_ckdo in corners:
            for step in range(phases):
                phase = step * t_sys / phases
                for ppm in (-150.0, 150.0):
                    pairs, samples, margin = run_rx(rx, rx_wt, rx_w, f_sys, phase, t_cklr, t_ckdo, ppm, frames=10)
                    k = find_alignment(pairs, samples)
                    runs += 1
                    if k != 0:
                        failures += 1
                        if failures < 5:
                            print("  FAIL rx: f_sys %.1f MHz phase %.1f ns tCKLR %+.0f tCKDO %+.0f %+.0f ppm: %s"
                                  % (f_sys / 1e6, phase, t_cklr, t_ckdo, ppm,
                                     "data mismatch" if k is None else "frame offset %d" % k))
                            print("       got", pairs[:3], "want", samples[:3])
                    worst_rx = min(worst_rx, margin)
        # transmit direction: only the LRCK delay of the ADC matters
        for t_cklr in (-10.0, 0.0, 20.0):
            for step in range(phases):
                phase = step * t_sys / phases
                for ppm in (-150.0, 150.0):
                    dac, samples, setup, hold = run_tx(tx, tx_wt, tx_w, f_sys, phase, t_cklr, ppm, frames=10)
                    runs += 1
                    seq = [(w[0][0], w[1][0]) for w in dac]
                    ok = len(seq) >= 8 and all(seq[i] == samples[i] for i in range(len(seq) - 1))
                    pad_ok = all(w[0][1] == 0 and w[1][1] == 0 and not any(w[0][2]) and not any(w[1][2]) for w in dac)
                    if not ok or not pad_ok:
                        failures += 1
                        if failures < 5:
                            print("  FAIL tx: f_sys %.1f MHz phase %.1f ns tCKLR %+.0f %+.0f ppm: %s"
                                  % (f_sys / 1e6, phase, t_cklr, ppm, "data mismatch" if not ok else "delay/padding bits not zero"))
                            print("       got", seq[:4], "want", samples[:3])
                    worst_setup = min(worst_setup, setup)
                    worst_hold = min(worst_hold, hold)
        print("  f_sys %5.1f MHz (%4.1f clocks per BCK), %d runs, all samples bit-exact and L/R in order:" % (f_sys / 1e6, T_BCK_NS / t_sys, runs))
        print("      rx: sampling point at least %.0f ns away from a data edge (half a bit is %.0f ns)" % (worst_rx, T_BCK_NS / 2))
        print("      tx: DAC data set-up >= %.0f ns before, hold >= %.0f ns after the rising BCK edge" % (worst_setup, worst_hold))
        for name, val, need in (("rx margin", worst_rx, need_rx), ("tx setup", worst_setup, need_su), ("tx hold", worst_hold, need_ho)):
            if val < need:
                failures += 1
                print("  FAIL %s %.1f ns < %.1f ns at %.1f MHz" % (name, val, need, f_sys / 1e6))

    if failures:
        print("test_pio_i2s: %d FAILED" % failures)
        return 1
    print("test_pio_i2s: all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
