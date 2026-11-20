#!/usr/bin/env python3
"""Claude Code Stop hook: blocks the orchestrator from ending the run before all phases are done.

Exit code 2 + message on stderr = Claude continues working with that message.
Gives up after MAX_BLOCKS consecutive blocks so a stuck run can't loop forever.
Create the file state/gate_disabled to turn the gate off (e.g. for normal chats in this folder later).
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX_BLOCKS = 8
counter = ROOT / "state/.stop_blocks"

if (ROOT / "state/gate_disabled").exists():
    sys.exit(0)
try:
    sys.stdin.read()  # hook input (unused)
except Exception:
    pass

phases = json.loads((ROOT / "state/phases.json").read_text())
pending = [n for n, p in phases.items() if p["status"] != "done"]
if not pending:
    counter.unlink(missing_ok=True)
    sys.exit(0)

n = int(counter.read_text()) + 1 if counter.exists() else 1
if n > MAX_BLOCKS:
    counter.unlink(missing_ok=True)
    print(f"Stop gate gave up after {MAX_BLOCKS} attempts. Pending phases: {pending}", file=sys.stderr)
    sys.exit(0)
counter.write_text(str(n))
print(
    f"The run is not finished. Pending phases: {', '.join(pending)}. "
    "Continue with the loop in CLAUDE.md (.venv/bin/python scripts/phase.py ready). "
    "If a phase is still failing after 5 attempts, follow step 4 in CLAUDE.md: document it as OPEN in "
    "docs/11_risks.md, finish all phases that don't depend on it, then end with a clear report. "
    f"(stop-gate {n}/{MAX_BLOCKS})",
    file=sys.stderr,
)
sys.exit(2)
