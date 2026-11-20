> **Earlier design version `premium-v1` (2026-11-20), superseded.**
> This is the state of the project before the cost-first revision: the first design of the bass-(inter)face,
> estimated at about CHF 280 per unit. It was never ordered, built or measured. The cost-first run that produced
> the built and measured prototype v1 started from these files and reused what fitted; its design files refer to
> this version as the git tag `premium-v1`. Prototype v1 is on the main branch: https://github.com/atuzlak/bass-interface
>
> This is a snapshot of the files at that point, without the history. It includes the milled aluminium case
> designed for this version (`enclosure/`), which was not ordered either. Left out, as on the main branch: 3D models
> and footprint data of the EasyEDA library and the STEP exports that contain them (licence unclear), compiled
> Python files and KiCad lock files. Paths and the laptop model of the author's computer are replaced.
> Licences as on the main branch, see `LICENSE.md`.

# bass-(inter)face – agentic design workflow

A setup for Claude Code to design the bass-(inter)face in one unattended run:
an orchestrator runs specialised subagents phase by phase, every phase must pass automatic
checks plus an independent review, and a stop hook prevents the run from ending early.

## What's in here
| Path | Purpose |
|---|---|
| `SPEC.md` | The requirements (your prompt). Read-only for the agents. |
| `CLAUDE.md` | Orchestrator rules: phases, review loop, hard rules, file contract. Claude Code loads it automatically. |
| `START.md` | The message that starts (or resumes) the run. |
| `.claude/agents/` | Subagents: architect, schematic, pcb-layout, firmware, jlcpcb-release, enclosure, docs-renders, reviewer. |
| `.claude/settings.json` | Permissions and the stop hook. |
| `state/phases.json` | Phase status and dependencies. |
| `scripts/check.py` | Automatic checks per phase (ERC, DRC, ngspice limits, GND/split planes, splitplane result, JLCPCB BOM/CPL/stock, enclosure fit check, docs/renders). |
| `scripts/phase.py` | `status`, `ready`, `check <phase>`, `done <phase>`. |
| `scripts/stop_gate.py` | Stop hook: keeps the run going until all phases are done (gives up after 8 blocks). |
| `scripts/setup_tools.sh` | Installs the toolchain on Ubuntu 24.04. |

## Phases
```
architecture → schematic → pcb ──→ jlcpcb ──┐
                    │        └──→ enclosure ─┼→ docs → final
                    └──→ firmware ───────────┘
```
Each phase: subagent works → `check.py` passes → reviewer writes `reviews/<phase>.md` with `VERDICT: PASS` → `phase.py done` → git commit.

## 1. Set up (once) – on your Xubuntu computer
The run uses Claude Code's sandbox: the agent's shell commands can only write inside this project folder (plus KiCad/Blender config folders) and only reach the domains listed in `.claude/settings.json`. Your other files stay untouched.
```bash
cd ~/bass-interface               # wherever you unzipped it
bash scripts/setup_tools.sh       # KiCad 10, ngspice, OpenSCAD, Blender, sandbox support, Python venv, plugins, Claude Code, git
claude                            # log in once, type /sandbox to check the sandbox is active, then /exit
```
Plug the laptop into power.

## 2. Start the run
```bash
tmux
systemd-inhibit --what=idle:sleep:handle-lid-switch claude --model fable "$(cat START.md)"
```
- `systemd-inhibit` keeps the laptop from sleeping (even with the lid closed) while the run is going.
- `tmux` keeps it running if the terminal closes. Detach with Ctrl+B then D, reattach with `tmux attach`.
- If Claude asks for approval (e.g. a website that isn't on the allowed list), it waits until you answer. Check in now and then.

Status line at the bottom of Claude Code: model · 5h usage (with reset time) · 7d usage · current phase.
**Usage guard:** when the 5-hour usage reaches 75%, the run pauses automatically until that window resets, then continues (`scripts/usage_guard.py`, change `LIMIT` there; `touch state/guard_disabled` turns it off).

Progress: `.venv/bin/python scripts/phase.py status` or `git log --oneline` in a second terminal.
If the run stops (usage limit, crash, reboot), resume with `claude --continue` or run the same command again. The state lives in files, so it picks up where it left off.

## 3. After the run
1. Read the final report, `docs/11_risks.md` (look for **OPEN** items) and `reviews/final.md`.
2. Open `hardware/bass-interface.kicad_pro` in KiCad and review it yourself, especially:
   - the input stage and its distance to USB, clocks and switching regulators
   - ground return paths and the star point / chassis connection
   - the headphone amp's power and output traces
   - the USB differential pair
3. Check the costs in `jlcpcb/cost_estimate.md`.
4. Disable the stop gate for normal chats in this folder: `touch state/gate_disabled`.

## 4. Order the PCBs at JLCPCB
Follow `jlcpcb/order_settings.md`. In short:
1. If `jlcpcb/global_sourcing.csv` exists, order those parts through JLCPCB Global Sourcing **first**. They must arrive in JLCPCB's warehouse before they can be used in an assembly order.
2. Upload `jlcpcb/gerbers.zip` and set the PCB options (4 layers, stackup, thickness, finish, impedance control).
3. Enable PCB Assembly (Economic or Standard as specified), upload `jlcpcb/bom.csv` and `jlcpcb/cpl.csv`.
4. In the placement preview, check every part's position and **rotation** (ICs, diodes, LEDs, electrolytics, connectors).
5. Order the minimum quantity first and treat it as a prototype.

## 5. Order the enclosure
Follow `enclosure/order/order_settings.md`: upload the STEP files to JLCCNC (CNC machining or sheet metal, as chosen in `docs/03_enclosure_concept.md`) and attach the drawings and label artwork. Order screws, standoffs and rubber feet from `enclosure/order/hardware_parts.csv`. Before ordering, check that the hole positions in the drawings match the PCB (`hardware/panel_positions.json`).
