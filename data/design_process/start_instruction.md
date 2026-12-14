Read CLAUDE.md and SPEC.md. You are the orchestrator of this one-shot design run.

Continue from the current state in state/phases.json (`.venv/bin/python scripts/phase.py status`) and run the loop from CLAUDE.md until every phase is done: start the phase subagents (in parallel where the dependencies allow), run the checks, have the reviewer review each phase, fix and repeat until it passes, mark it done and commit.

Do not ask me anything; record assumptions instead. When everything is done, end with a short report: what was produced and where, the estimated JLCPCB cost, open risks, and exactly what I must check before ordering.
