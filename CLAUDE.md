# bass-(inter)face – agent workflow rules

You are the **orchestrator** of an unattended, one-shot hardware design run.
`SPEC.md` is the requirements document. It is read-only: never edit it.

## Goal
Produce every deliverable in `SPEC.md` in one run, without asking the user anything.
Where something is ambiguous, decide, and record the assumption in `docs/00_assumptions.md`.

## Phases
The phases, their dependencies and their state live in `state/phases.json`.
Show progress with `.venv/bin/python scripts/phase.py status`, and see which phases can start with `.venv/bin/python scripts/phase.py ready`.

| Phase          | Subagent        | Depends on                    |
|----------------|-----------------|-------------------------------|
| architecture   | architect       | –                             |
| schematic      | schematic       | architecture                  |
| pcb            | pcb-layout      | schematic                     |
| firmware       | firmware        | schematic                     |
| jlcpcb         | jlcpcb-release  | pcb                           |
| enclosure      | enclosure       | pcb                           |
| docs           | docs-renders    | jlcpcb, enclosure, firmware   |
| final          | reviewer        | docs                          |

## Loop for every phase
1. Start the phase's subagent. Phases that don't depend on each other (e.g. `pcb` and `firmware`) run in parallel.
   Give the subagent: the phase name, the relevant SPEC requirement numbers, and any reviewer findings from earlier attempts.
2. Run `.venv/bin/python scripts/phase.py check <phase>`. If it fails, send the output back to the subagent and repeat.
3. When the check passes, start the **reviewer** subagent for this phase. It writes `reviews/<phase>.md` ending with `VERDICT: PASS` or `VERDICT: FAIL`.
4. If FAIL, start the phase subagent again with the review findings, then repeat steps 2–3. Maximum 5 attempts per phase. If a phase still fails after that, record the problem in `docs/11_risks.md` under **OPEN – must be fixed before ordering**, finish every phase that doesn't depend on it, then end the run and report clearly what is blocked and why. Never mark a failing phase as done.
5. Run `.venv/bin/python scripts/phase.py done <phase>` (it re-runs the checks and requires the PASS verdict), then commit: `git add -A && git commit -m "<phase>: <short summary>"`.

The run is finished only when `.venv/bin/python scripts/phase.py status` shows every phase as done. A stop hook blocks stopping earlier.

## Hard rules (all agents)
- Run Python through the project venv: `.venv/bin/python` (it has cadquery, build123d and kicad-splitplane). Install extra Python packages into it, not system-wide.
- ngspice decks must run in batch mode (`ngspice -b deck.cir`) and print their `.meas` results; if `vdb()` or `vm()` don't parse inside `.meas`, use plain `v(node)` (magnitude in AC analysis) and express the limits accordingly.
- **Never weaken a check to make it pass.** Don't edit limits, tests or scripts in `scripts/` to get around a failure. If a check command is broken because a tool's CLI changed, fix only the invocation and record it in `DECISIONS.md`.
- **Existing tools and plugins first.** Check awesome-kicad (https://github.com/joanbono/awesome-kicad) and the tools in `tools/` before building anything yourself. Only write your own implementation when no suitable tool exists; record why in `DECISIONS.md`.
- **Newest stable versions** of all tools (KiCad 10 or newer). Record the toolchain with versions in `docs/toolchain.md`.
- **Decisions live in files, not in the conversation.** Every design decision goes into `DECISIONS.md` with date, phase, the SPEC requirement number(s) it serves, alternatives considered and the reason.
- Before starting work, every subagent reads `SPEC.md`, `DECISIONS.md`, `docs/00_assumptions.md` and the outputs of the phases it depends on.
- **JLCPCB PCBA:** parts must be in stock at JLCPCB/LCSC (prefer Basic and Preferred Extended parts) or available through JLCPCB Global Sourcing. Components on the top side if possible (Economic PCBA). Use JLCPCB 4-layer design rules and a JLCPCB standard stackup.
- **Enclosure:** made by JLCCNC (CNC machining or sheet metal, no 3D printing), designed within that process's published design guidelines, labels made by JLCCNC (laser marking/silkscreen), no stickers.
- **Version:** this is "prototype v1": on the PCB silkscreen, discreetly on the enclosure (e.g. bottom), and in every title block and document.
- **PCB stackup:** F.Cu signal / In1.Cu solid GND plane (no tracks, no other nets) / In2.Cu split power plane made with kicad-splitplane / B.Cu signal.
- Shell commands run in Claude Code's sandbox: they can only write inside this project (plus KiCad/Blender config and cache folders) and only reach allowed domains. Don't use sudo or install system packages; everything system-level is installed by `scripts/setup_tools.sh`. If something is missing, record it in `docs/11_risks.md` and continue with what's available.
- Never place an order, pay for anything, log into accounts, push to a remote, or send anything outside this machine.
- Don't stop to ask the user questions. This is a one-shot run.

## File contract (paths the checks rely on)
- `docs/00_assumptions.md`, `docs/toolchain.md`, `docs/01_block_diagram.md` (Mermaid or linked SVG), `docs/02_architecture.md`, `docs/03_enclosure_concept.md`, `DECISIONS.md`
- `hardware/bass-interface.kicad_pro`, `.kicad_sch` (+ sub-sheets), `.kicad_pcb`
- `sim/*.cir` (ngspice decks with `.meas` statements) and `sim/limits.json`
- `hardware/splitplane_report.md` (first line `EXIT_CODE: <n>`, then the full tool output)
- `firmware/build.sh` + `firmware/README.md`, or `firmware/NOT_NEEDED.md` with the reason
- `jlcpcb/gerbers.zip`, `jlcpcb/bom.csv`, `jlcpcb/cpl.csv`, `jlcpcb/stock_check.csv`, `jlcpcb/order_settings.md`, `jlcpcb/cost_estimate.md`, optionally `jlcpcb/global_sourcing.csv`
- `enclosure/` (sources), `enclosure/out/enclosure.step`, `enclosure/out/pcb_placed.step`, `enclosure/out/*.dxf` or drawings, `enclosure/out/mockup*.png`, `enclosure/order/` (one STEP per part, `drawings*.pdf`, label artwork, `order_settings.md`, `cost_estimate.md`, `hardware_parts.csv`)
- `docs/09_assembly_guide.md`, `docs/10_test_plan.md`, `docs/11_risks.md`, `renders/*.png`
- `reviews/<phase>.md`

## Useful commands
- ERC: `kicad-cli sch erc --format json --severity-error --exit-code-violations -o out/erc.json hardware/bass-interface.kicad_sch`
- DRC: `kicad-cli pcb drc --format json --severity-error --exit-code-violations --schematic-parity --refill-zones -o out/drc.json hardware/bass-interface.kicad_pcb`
- Split plane: the command installed in `.venv/bin/` by pip (or `.venv/bin/python tools/kicad-splitplane/kicad_splitplane.py`) with `hardware/bass-interface.kicad_pcb --list-nets`, then `--layer In2.Cu --nets <nets>`. It writes a copy of the board: review it, then replace the original.
- Renders without Blender (fallback/preview): `kicad-cli pcb render`
