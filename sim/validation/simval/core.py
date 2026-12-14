"""bass-(inter)face prototype v1 - sim/validation core: component tolerances, deck templating, ngspice runner.

Every deck under sim/validation is a *template*: the netlist text of the existing decks in sim/ with component
values written as tokens, e.g. ``{R:R101:10meg}``.  ``render()`` replaces each token by the nominal value (run 0)
or by a Monte Carlo draw (run >= 1).  The draw is deterministic per (seed, run, draw key of the part), so run k is the
same "virtual unit" in every deck (the same R101 in the AC, noise and THD decks).  Token names are the
designators of hardware/bass-interface.kicad_sch; merged / stand-in elements are named 'lump.*' / 'model.*'.

Tolerance classes (DECISIONS.md C-V03):
    R     resistors                          +/- 1 %   uniform
    C     film / C0G / X7R capacitors        +/- 10 %  uniform
    CX    100 uF X5R 1206 (C15008, code "M") +/- 20 %  uniform   (the part's own tolerance, wider than 10 %)
    CE    aluminium electrolytics            +/- 20 %  uniform
    POT   potentiometer track (RK09L)        +/- 20 %  uniform
    VOS   op-amp / comparator input offset   Gaussian, sigma = typical, clipped at the data-sheet maximum
    UNI   any other spread                   uniform between two stated limits
    FIX   set-up parts (generator, cable, loads, reference input): never varied
"""
from __future__ import annotations

import hashlib
import math
import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
VALDIR = HERE.parent
SIMDIR = VALDIR.parent
ROOT = SIMDIR.parent
MODELS = SIMDIR / "models.inc"          # unchanged shared models of the schematic phase
SHIM = ROOT / "support/ngspice-sandbox-shim/tmpfile_shim.so"

TOL = {"R": 0.01, "C": 0.10, "CX": 0.20, "CE": 0.20, "POT": 0.20}

_SUFFIX = {"t": 1e12, "g": 1e9, "meg": 1e6, "k": 1e3, "m": 1e-3, "u": 1e-6, "n": 1e-9, "p": 1e-12, "f": 1e-15}


def spice_num(s: str | float) -> float:
    """'4.7u' -> 4.7e-6, '10meg' -> 1e7, 1.5 -> 1.5."""
    if isinstance(s, (int, float)):
        return float(s)
    m = re.fullmatch(r"\s*([-+]?[\d.]+(?:[eE][-+]?\d+)?)\s*(meg|[tgkmunpf])?[a-zA-Z]*\s*", s.lower())
    if not m:
        raise ValueError(f"not a SPICE number: {s!r}")
    return float(m.group(1)) * _SUFFIX.get(m.group(2) or "", 1.0)


def fmt(x: float) -> str:
    return f"{x:.6g}"


# Hash key of each draw (DECISIONS.md C-V11).  Names are schematic designators (or 'lump.' / 'model.' names for
# merged and stand-in elements); the random number of a draw is keyed by DRAW_KEYS.get(name, name).  decks.py fills
# DRAW_KEYS with the names the attempt-1 full run used, so the renamed decks simulate the same 100 units.
DRAW_KEYS: dict[str, str] = {}


class NameClash(ValueError):
    pass


@dataclass
class Unit:
    """One simulated unit: run 0 = nominal, run >= 1 = Monte Carlo draw."""
    run: int = 0
    seed: int = 20261124
    drawn: dict = field(default_factory=dict)
    nominals: dict = field(default_factory=dict)

    @property
    def mc(self) -> bool:
        return self.run > 0

    def _u01(self, name: str, k: int = 0) -> float:
        key = DRAW_KEYS.get(name, name)
        h = hashlib.sha256(f"{self.seed}:{self.run}:{key}:{k}".encode()).digest()
        return (int.from_bytes(h[:8], "big") + 0.5) / 2.0 ** 64

    def _register(self, name: str, nominal: float):
        """One name = one part: the same name with two different nominal values is an error (review M1)."""
        old = self.nominals.setdefault(name, nominal)
        if abs(old - nominal) > 1e-9 * max(abs(old), abs(nominal), 1e-30):
            raise NameClash(f"{name} used with two nominal values: {old:g} and {nominal:g}")

    def uniform(self, name: str, lo: float, hi: float, nominal: float) -> float:
        self._register(name, nominal)
        val = lo + (hi - lo) * self._u01(name) if self.mc else nominal
        self.drawn[name] = val
        return val

    def tol(self, cls: str, name: str, nominal: float) -> float:
        self._register(name, nominal)
        t = TOL[cls]
        val = nominal * (1.0 + t * (2.0 * self._u01(name) - 1.0)) if self.mc else nominal
        self.drawn[name] = val
        return val

    def gauss(self, name: str, sigma: float, limit: float, nominal: float = 0.0) -> float:
        self._register(name, nominal)
        if not self.mc:
            self.drawn[name] = nominal
            return nominal
        u1, u2 = self._u01(name, 1), self._u01(name, 2)
        z = math.sqrt(-2.0 * math.log(u1)) * math.cos(2 * math.pi * u2)
        val = float(np.clip(nominal + sigma * z, nominal - limit, nominal + limit))
        self.drawn[name] = val
        return val


_TOKEN = re.compile(r"\{(R|C|CX|CE|POT|VOS|UNI|FIX):([A-Za-z0-9_.]+)(?::([^{}]*))?\}")


def render(template: str, unit: Unit, **params) -> str:
    """Replace value tokens and {{name}} parameters.

    {R:R101:10meg}            resistor, +/-1 %
    {C|CX|CE|POT:ref:value}   capacitors / pots
    {VOS:U101A:0.5m:2m}       Gaussian offset, sigma 0.5 mV, clipped at 2 mV (value in V)
    {UNI:name:lo:hi:nom}      uniform spread
    {FIX:name:value}          fixed set-up value (never varied)
    [[key]]                   keyword parameter given to render()
    """
    def rep(m):
        cls, name, rest = m.group(1), m.group(2), m.group(3) or ""
        args = rest.split(":") if rest else []
        if cls in TOL:
            return fmt(unit.tol(cls, name, spice_num(args[0])))
        if cls == "VOS":
            return fmt(unit.gauss(name, spice_num(args[0]), spice_num(args[1])))
        if cls == "UNI":
            lo, hi, nom = (spice_num(a) for a in args[:3])
            return fmt(unit.uniform(name, lo, hi, nom))
        if cls == "FIX":
            return fmt(spice_num(args[0]))
        raise ValueError(cls)
    text = _TOKEN.sub(rep, template)
    for k, v in params.items():
        text = text.replace(f"[[{k}]]", fmt(v) if isinstance(v, (int, float)) else str(v))
    left = re.findall(r"\[\[\w+\]\]", text)
    if left:
        raise ValueError(f"unfilled parameters {left}")
    return text.replace("@MODELS@", str(MODELS))


# ---------------------------------------------------------------------------------------- ngspice
_RESULT = re.compile(r"^\s*([A-Za-z_][\w.]*)\s*=\s*([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)")


class SpiceError(RuntimeError):
    pass


def ngspice_version() -> str:
    try:
        out = subprocess.run(["ngspice", "--version"], capture_output=True, text=True, timeout=30).stdout
        m = re.search(r"ngspice-?\s*([\d.]+)", out)
        return m.group(1) if m else out.strip()[:40]
    except Exception as e:                       # pragma: no cover
        return f"unknown ({e})"


# Convergence fallbacks (DECISIONS.md C-V09): a run that stops with "timestep too small" is repeated once with
# Gear integration, then with a tighter relative tolerance.  Every retry is counted in RETRIES (reported per run).
FALLBACK_OPTIONS = (".option method=gear", ".option method=gear reltol=0.0005")
RETRIES: list[str] = []


def run_deck(netlist: str, workdir: Path, name: str = "deck", timeout: float = 600.0,
             keep: bool = False) -> tuple[dict[str, float], Path, str]:
    """Run ``ngspice -b`` on the netlist; on a convergence failure retry with FALLBACK_OPTIONS.

    Returns (printed results 'name = value', the folder (data files written by wrdata), stdout).
    The caller reads wrdata files from the folder and must call cleanup(folder) when done."""
    try:
        return _run_once(netlist, workdir, name, timeout, keep)
    except SpiceError as first:
        if "timestep too small" not in str(first).lower() and "singular" not in str(first).lower():
            raise
        err = first
        for opt in FALLBACK_OPTIONS:
            try:
                res = _run_once(netlist.replace("\n.control\n", f"\n{opt}\n.control\n", 1), workdir, name,
                                timeout, keep)
                RETRIES.append(f"{name}: '{opt}' after: {str(first)[:160]}")
                cleanup(Path(str(first).rsplit("log in ", 1)[-1]))
                return res
            except SpiceError as e:
                err = e
        raise err


def _run_once(netlist: str, workdir: Path, name: str, timeout: float, keep: bool):
    workdir.mkdir(parents=True, exist_ok=True)
    d = Path(tempfile.mkdtemp(prefix=name + "_", dir=workdir))
    (d / f"{name}.cir").write_text(netlist, encoding="utf-8")
    env = dict(os.environ)
    if SHIM.is_file() and os.environ.get("SIMVAL_SHIM") == "1":
        env["LD_PRELOAD"] = str(SHIM)
    try:
        r = subprocess.run(["ngspice", "-b", f"{name}.cir"], cwd=d, capture_output=True, text=True,
                           timeout=timeout, env=env)
    except subprocess.TimeoutExpired as e:
        raise SpiceError(f"{name}: ngspice timeout after {timeout} s") from e
    out = r.stdout + r.stderr
    vals: dict[str, float] = {}
    for line in out.splitlines():
        m = _RESULT.match(line)
        if m:
            vals[m.group(1).lower()] = float(m.group(2))
    bad = [l for l in out.splitlines() if re.search(r"(?i)\berror\b|singular matrix|timestep too small|"
                                                     r"no such vector|can't find", l)
           and "warning" not in l.lower()]
    if r.returncode != 0 or bad:
        (d / "ngspice.log").write_text(out, encoding="utf-8")
        raise SpiceError(f"{name}: ngspice failed (rc {r.returncode}): " + "; ".join(bad[:5]) +
                         f" - log in {d}")
    if keep:
        (d / "ngspice.log").write_text(out, encoding="utf-8")
    return vals, d, out


def cleanup(d: Path):
    shutil.rmtree(d, ignore_errors=True)


def read_wrdata(path: Path) -> np.ndarray:
    """wrdata file written with 'set wr_singlescale': column 0 = scale, then one column per vector."""
    with open(path) as fh:
        first = fh.readline()
    skip = 0 if re.match(r"^\s*[-+0-9.]", first) else 1
    return np.loadtxt(path, ndmin=2, skiprows=skip)


# ---------------------------------------------------------------------------------------- signal helpers
def harmonic_analysis(y: np.ndarray, periods: int, nharm: int = 9) -> dict:
    """Rectangular-window FFT of exactly `periods` periods (coherent, as the decks in sim/ do).

    Returns rms of the fundamental, THD (H2..H9) in %, rms of the whole record."""
    y = np.asarray(y, float)
    n = len(y)
    spec = np.fft.rfft(y - y.mean()) / n * 2.0
    mag = np.abs(spec)
    fund = mag[periods]
    harm = [mag[k * periods] for k in range(2, nharm + 1) if k * periods < len(mag)]
    thd = 100.0 * math.sqrt(sum(h * h for h in harm)) / fund if fund > 0 else float("nan")
    return {"fund_rms": fund / math.sqrt(2.0), "thd_pct": thd, "rms": float(np.sqrt(np.mean(y ** 2)))}


def bisect_level(f, lo: float, hi: float, target: float, steps: int, log: bool = True):
    """Find x in [lo, hi] where the monotonic function f(x) crosses target (f(lo) < target <= f(hi)).

    f returns (value, extra).  Returns (x, extra at x) of the last point with f <= target and all evaluations."""
    evals = []
    best = None
    for _ in range(steps):
        x = math.sqrt(lo * hi) if log else 0.5 * (lo + hi)
        val, extra = f(x)
        evals.append((x, val, extra))
        if val <= target:
            lo, best = x, (x, extra)
        else:
            hi = x
    return lo, hi, best, evals
