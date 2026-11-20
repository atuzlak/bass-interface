#!/usr/bin/env python3
"""Claude Code status line: model · 5h/7d usage · current phase.
Also saves the rate-limit data to state/usage.json for the usage guard hook."""
import json, os, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
try:
    data = json.load(sys.stdin)
except Exception:
    data = {}

rl = data.get("rate_limits") or {}
five, week = rl.get("five_hour") or {}, rl.get("seven_day") or {}
if five:
    try:
        (ROOT / "state/usage.json").write_text(json.dumps({"five_hour": five, "seven_day": week, "saved_at": time.time()}))
    except OSError:
        pass

parts = [(data.get("model") or {}).get("display_name", "?")]
if five.get("used_percentage") is not None:
    p = five["used_percentage"]
    reset = time.strftime("%H:%M", time.localtime(five.get("resets_at", 0))) if five.get("resets_at") else "?"
    parts.append(f"5h: {p:.0f}% (reset {reset}){' ⏸ guard' if p >= 75 else ''}")
if week.get("used_percentage") is not None:
    parts.append(f"7d: {week['used_percentage']:.0f}%")
try:
    phases = json.loads((ROOT / "state/phases.json").read_text())
    done = sum(p["status"] == "done" for p in phases.values())
    cur = next((n for n, p in phases.items() if p["status"] != "done"), "all done")
    parts.append(f"phase: {cur} ({done}/{len(phases)} done)")
except Exception:
    pass
print(" · ".join(parts))
