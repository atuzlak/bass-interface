"""A measured device = one folder.

    <device folder>/
        device.toml     what was measured and with which set-up (machine-readable)
        setup.md        the filled-in set-up sheet (human-readable, photo)
        manual.csv      values read from meters / scope / REW screens: id,measured,status,notes
        raw/            REW and RMAA exports, named <TEST>__<path>__<condition>__<kind>.<ext>

File names (see README "Naming files"):  ``A7__line-l__gain-max__fr.txt``

    TEST       target group of results.md (A4, A7, N5, RMAA, ...)
    path       signal path: line-l, line-r, hp-l, hp-r, xlr, rec-ch1 ... rec-ch4, loopback
    condition  free text in lower case with '-' (gain-max, 32r-low, 1khz-p4dbu, silence, tone)
    kind       fr | spectrum | dist  (REW text export, .txt)  or  rmaa  (RMAA HTML report)
"""
from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

FILENAME_RE = re.compile(
    r"^(?P<test>[A-Za-z0-9][A-Za-z0-9.\-]*)__(?P<path>[A-Za-z0-9.\-]+)__"
    r"(?P<cond>[A-Za-z0-9.\-+]+)__(?P<kind>fr|spectrum|dist|rmaa)\.(?P<ext>txt|csv|htm|html)$",
    re.IGNORECASE)

MANUAL_COLUMNS = ["id", "measured", "status", "notes"]


@dataclass
class RawFile:
    path: Path
    test: str
    signal_path: str
    condition: str
    kind: str

    @property
    def label(self) -> str:
        return f"{self.signal_path} · {self.condition}"


def parse_filename(path: str | Path) -> RawFile | None:
    p = Path(path)
    m = FILENAME_RE.match(p.name)
    if not m:
        return None
    return RawFile(p, m["test"], m["path"].lower(), m["cond"].lower(), m["kind"].lower())


def make_filename(test: str, signal_path: str, condition: str, kind: str) -> str:
    ext = "htm" if kind == "rmaa" else "txt"
    name = f"{test}__{signal_path}__{condition}__{kind}.{ext}"
    if not FILENAME_RE.match(name):
        raise ValueError(f"not a valid file name: {name}")
    return name


@dataclass
class Device:
    root: Path
    info: dict
    manual: pd.DataFrame
    files: list[RawFile]
    warnings: list[str] = field(default_factory=list)

    # -- convenience accessors -------------------------------------------
    @property
    def name(self) -> str:
        d = self.info.get("device", {})
        return d.get("name", self.root.name)

    @property
    def label(self) -> str:
        d = self.info.get("device", {})
        parts = [d.get("name", self.root.name)]
        if d.get("model"):
            parts.append(str(d["model"]))
        if d.get("unit"):
            parts.append(f"unit {d['unit']}")
        return " · ".join(parts)

    @property
    def synthetic(self) -> bool:
        return bool(self.info.get("device", {}).get("synthetic", False))

    @property
    def external(self) -> bool:
        return self.info.get("device", {}).get("source", "measured") == "external"

    def setup(self, key: str, default=None):
        return self.info.get("setup", {}).get(key, default)

    def param(self, key: str, default=None):
        return self.info.get("params", {}).get(key, default)

    def analysis(self, key: str, default=None):
        return self.info.get("analysis", {}).get(key, default)

    def files_for(self, spec: str, kinds: tuple[str, ...] | None = None) -> list[RawFile]:
        """Files selected by a targets.csv 'files' entry: GROUP[:path-prefix[:condition-substring]]."""
        parts = (spec.split(":") + ["", ""])[:3]
        group, pfx, cond = parts[0], parts[1].lower(), parts[2].lower()
        out = []
        for f in self.files:
            if f.test.lower() != group.lower():
                continue
            if pfx and not f.signal_path.startswith(pfx):
                continue
            if cond and cond not in f.condition:
                continue
            if kinds and f.kind not in kinds:
                continue
            out.append(f)
        return sorted(out, key=lambda f: f.path.name)

    def manual_entry(self, tid: str) -> dict | None:
        m = self.manual[self.manual["id"] == tid]
        if m.empty:
            return None
        row = m.iloc[-1].to_dict()
        if not str(row.get("measured", "")).strip() and not str(row.get("status", "")).strip():
            return None
        return row


def load_device(root: str | Path) -> Device:
    root = Path(root)
    toml = root / "device.toml"
    if not toml.is_file():
        raise FileNotFoundError(f"{toml} missing (create the folder with new_device.py)")
    with toml.open("rb") as fh:
        info = tomllib.load(fh)
    manual_path = root / "manual.csv"
    if manual_path.is_file():
        manual = pd.read_csv(manual_path, dtype=str, keep_default_na=False, comment="#")
        for c in MANUAL_COLUMNS:
            if c not in manual.columns:
                manual[c] = ""
        manual["id"] = manual["id"].str.strip()
    else:
        manual = pd.DataFrame(columns=MANUAL_COLUMNS)
    files, warnings = [], []
    raw = root / "raw"
    if raw.is_dir():
        for p in sorted(raw.iterdir()):
            if p.is_file() and not p.name.startswith(".") and not p.name.upper().startswith("README"):
                rf = parse_filename(p)
                if rf is None:
                    if p.suffix.lower() in (".txt", ".htm", ".html", ".csv"):
                        warnings.append(f"raw/{p.name}: name does not follow "
                                        "<TEST>__<path>__<condition>__<kind>.<ext>; ignored")
                    continue
                files.append(rf)
    return Device(root, info, manual, files, warnings)
