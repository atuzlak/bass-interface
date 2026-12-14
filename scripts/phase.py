#!/usr/bin/env python3
"""Phase state for the bass-(inter)face workflow.

  phase.py status          show all phases
  phase.py ready           phases whose dependencies are done and that aren't done yet
  phase.py check <phase>   run the automatic checks for a phase
  phase.py done <phase>    mark done: requires deps done, checks passing and reviews/<phase>.md with VERDICT: PASS
"""
import datetime
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "state/phases.json"


def load():
    return json.loads(STATE.read_text())


def save(s):
    STATE.write_text(json.dumps(s, indent=2) + "\n")


def verdict(phase):
    p = ROOT / "reviews" / f"{phase}.md"
    if not p.is_file():
        return None
    lines = [l.strip() for l in p.read_text().splitlines() if l.strip()]
    return lines[-1] if lines else None


def run_check(phase):
    return subprocess.run([sys.executable, str(ROOT / "scripts/check.py"), phase]).returncode


def main():
    s = load()
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "status":
        for name, p in s.items():
            extra = f"  ({p.get('done_at', '')})" if p["status"] == "done" else ""
            print(f"{p['status']:8} {name:13} deps: {', '.join(p['deps']) or '-'}{extra}")
        return 0 if all(p["status"] == "done" for p in s.values()) else 1
    if cmd == "ready":
        r = [n for n, p in s.items() if p["status"] != "done" and all(s[d]["status"] == "done" for d in p["deps"])]
        print("\n".join(r) if r else "(nothing ready – all done)" if all(p["status"] == "done" for p in s.values()) else "(none)")
        return 0
    if cmd in ("check", "done") and len(sys.argv) == 3 and sys.argv[2] in s:
        phase = sys.argv[2]
        if cmd == "check":
            return run_check(phase)
        missing = [d for d in s[phase]["deps"] if s[d]["status"] != "done"]
        if missing:
            print(f"Cannot finish '{phase}': dependencies not done: {missing}")
            return 1
        if run_check(phase) != 0:
            print(f"\nCannot finish '{phase}': checks fail.")
            return 1
        v = verdict(phase)
        if v != "VERDICT: PASS":
            print(f"\nCannot finish '{phase}': reviews/{phase}.md must end with 'VERDICT: PASS' (found: {v}).")
            return 1
        s[phase]["status"] = "done"
        s[phase]["done_at"] = datetime.datetime.now().isoformat(timespec="minutes")
        save(s)
        (ROOT / "state/.stop_blocks").unlink(missing_ok=True)  # progress resets the stop-gate counter
        print(f"\nPhase '{phase}' marked done.")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
