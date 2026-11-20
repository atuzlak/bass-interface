#!/usr/bin/env python3
"""PreToolUse hook: pauses the run while the 5-hour usage is at or above LIMIT percent,
until that 5-hour window resets. Reads state/usage.json (written by the status line).
Create state/guard_disabled to turn it off."""
import json, sys, time
from pathlib import Path

LIMIT = 75.0
ROOT = Path(__file__).resolve().parent.parent
try:
    sys.stdin.read()
except Exception:
    pass
if (ROOT / "state/guard_disabled").exists():
    sys.exit(0)
try:
    five = json.loads((ROOT / "state/usage.json").read_text())["five_hour"]
    used, resets_at = float(five["used_percentage"]), float(five["resets_at"])
except Exception:
    sys.exit(0)  # no data yet: don't block

now = time.time()
if used >= LIMIT and resets_at > now:
    wait = resets_at - now + 60
    print(f"[usage guard] 5h usage at {used:.0f}% (limit {LIMIT:.0f}%). Pausing {wait/60:.0f} min until "
          f"{time.strftime('%H:%M', time.localtime(resets_at))}.", file=sys.stderr)
    time.sleep(wait)
sys.exit(0)
