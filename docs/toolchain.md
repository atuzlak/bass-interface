# bass-(inter)face · prototype v1 — Toolchain

| | |
|---|---|
| Product | bass-(inter)face |
| Version | prototype v1 |
| Document | Toolchain (SPEC "Software and tools") |
| Phase / date | architecture · 2026-11-12 |
| Host | Ubuntu 26.04.1 LTS, x86-64, commands run inside the Claude Code sandbox |

Every version below was read from the installed tool on 2026-11-12 (`--version` or the package metadata), not from memory.
"Existing" means an off-the-shelf tool or plugin; "own" means something written for this project, with the reason.

## 1. Installed and verified

| Tool | Installed version | Used for | Phase | Existing / own | Verified how |
|---|---|---|---|---|---|
| **KiCad** (`kicad-cli`) | **10.0.8** | Schematic, PCB; ERC, DRC, Gerber, drill, position, BOM export, STEP export, `pcb render` | schematic, pcb, jlcpcb, enclosure, docs | existing | `kicad-cli version`; DRC run on a test board |
| KiCad Python API (`pcbnew`) | 10.0.8 | Scripted board edits (outline, placement, zones), reading positions for the enclosure | pcb, enclosure | existing | `import pcbnew` from the project venv, wrote and reloaded a board |
| KiCad standard libraries | 10.0 (224 symbol libs, 155 footprint libs, 3D models) | Symbols, footprints, STEP models | schematic, pcb | existing | present in `/usr/share/kicad` |
| **ngspice** | **45.2** | Simulation of input buffer, gain stage, meter detector, headphone amp, LF response, pop/mute timing | schematic | existing | batch run with `.meas`, see note N1 |
| **kicad-splitplane** | **0.4.1** (pip, also in `tools/kicad-splitplane`, commit f13bfc1) | Split power plane on In2.Cu [25] | pcb | existing | `kicad-splitplane --version`, `--help` |
| **KiKit** | **1.8.1** | Joining main board and front board with mouse-bite bridges in one design; JLCPCB fab export as cross-check | pcb, jlcpcb | existing (awesome-kicad › Panelization) | built a 2-up mouse-bite panel from a KiCad 10.0.8 board, DRC ran on the result |
| **kicad-jlcpcb-tools** | git 431b660 (2026-11-05, `VERSION` = dev) | Rotation-correction data, JLCPCB BOM/CPL column conventions, JLCPCB stack-up and impedance tables (`impedance/`) | pcb, jlcpcb | existing (awesome-kicad › Manufacturing) | code present; GUI part not usable headless, see note N2 |
| **easyeda2kicad** | **1.0.1** | Symbol, footprint and 3D model for LCSC parts that are not in the KiCad libraries (jacks, pots, toggles, XLR) | schematic, pcb | existing | downloaded symbol + footprint + STEP for C192421, see note N3 |
| kicad-skip | 0.2.5 | Reading/editing `.kicad_sch` from Python | schematic | existing | import |
| kiutils | 1.4.8 | Reading/writing KiCad s-expression files from Python | schematic, pcb | existing | import |
| **CadQuery** | **2.8.0** (OCP 7.9.3.1.1) | Parametric enclosure model, STEP per part, fit check against the PCB STEP | architecture (concept), enclosure | existing | concept model built and exported |
| build123d | 0.12.0 | Alternative CAD kernel front-end (drawings/projections if CadQuery falls short) | enclosure | existing | import |
| ezdxf | 1.4.5 | Panel DXF drawings and laser-marking artwork | enclosure | existing | import |
| **Blender** | **5.3.0** | Product and PCB renders (Cycles, CPU) | architecture (mock-up), docs | existing | rendered `enclosure/out/mockup_concept*.png` headless, see note N4 |
| pcb2blender | 2.17.5 (git 2a2ac82) | PCB import into Blender | docs | existing (SPEC-preferred) | not yet verified against KiCad 10 / Blender 5.3, see note N5 |
| OpenSCAD | 2021.01 | Not planned (CadQuery chosen); kept as a fallback viewer/exporter | – | existing | `openscad --version` |
| Python | 3.14.4 (project venv `.venv`) | All scripting | all | existing | – |
| Pillow / matplotlib / numpy | 13.0.0 / 3.11.2 / 2.5.4 | Image composition, plots of simulation results | docs, schematic | existing | used for the mock-up sheet |
| poppler (`pdftotext`, `pdftoppm`) | 26.01.0 | Reading datasheets (dimensions, register maps) | all | existing | used on Neutrik/Amphenol/TI datasheets |
| gcc / g++ | 15.2.0 | Host compiler (pico-sdk host tools, the ngspice shim) | firmware | existing | – |
| CMake | 4.2.3 | Firmware build system | firmware | existing | – |
| OpenJDK | 25.0.5 | Runs FreeRouting if the layout phase uses it | pcb | existing | `java -version` |
| git | 2.53.0 | Version control, fetching tool sources | all | existing | – |
| `support/jlc_parts.py` | – | Stock, Basic/Extended status and price from the JLCPCB parts library | architecture, schematic, jlcpcb | **own** | produced `docs/02_parts_availability.csv`; reason in note N2 |
| `support/ngspice-sandbox-shim/` | – | Lets `ngspice -b` run inside the sandbox | schematic, final | **own** | reason and test in note N1 |
| `support/power_budget.py` | – | Typical and worst-case power budget, limiter thresholds, headphone power (`docs/02_architecture.md` §8.3) | architecture, schematic | **own** | project-specific arithmetic; no existing tool does it. Output matches the document |
| `enclosure/concept/*.py` | – | Concept model and mock-up render | architecture | **own** (uses CadQuery + Blender) | project-specific geometry, no tool can know it |

## 2. Not installed yet — fetched by the phase that needs them (all hosted on allowed domains)

| Tool | Newest stable (checked 2026-11-12) | Used for | Phase | Note |
|---|---|---|---|---|
| xPack GNU Arm Embedded GCC | 15.2.1-1.1 (`xpack-arm-none-eabi-gcc-15.2.1-1.1-linux-x64.tar.gz`, 307 MB, GitHub release, download URL answers 200) | Compiling the RP2040 firmware | firmware | unpack into `firmware/toolchain/` (no system install needed) |
| Raspberry Pi pico-sdk | 2.3.1 (GitHub) | RP2040 SDK, boot stage 2, UF2 generation (builds its own `picotool` and `pioasm` with the host gcc) | firmware | – |
| TinyUSB | 0.21.0 (GitHub; also vendored by pico-sdk) | UAC2 + DFU-runtime device stack | firmware | – |
| FreeRouting | 2.5.0 (GitHub, Java) | Optional autorouting of non-critical nets; critical analog, USB and power nets are routed by script/hand rules | pcb | optional |
| KiBot | 1.9.1 (GitHub/pip) | Optional one-file automation of fab outputs; `kicad-cli` already covers all required exports | jlcpcb | optional, not needed |

## 3. awesome-kicad review (`tools/awesome-kicad`, commit f776638, 2026-11-11)

The list was read completely. Selection per phase:

| Category in the list | Adopted | Considered, not adopted (reason) |
|---|---|---|
| API | KiCad's own `pcbnew` Python module (headless) | `kicad-python` / `kicad-rs` (IPC API needs a running KiCad GUI, not available in an unattended run) |
| Panelization | **KiKit** | panelize-plugin (GUI), ReplicateLayout (no repeated sheets in this design) |
| Manufacturing BOM and Gerbers | **kicad-jlcpcb-tools** (data and conventions), `kicad-cli` for the exports themselves | JLCKicadTools (its rotation database is already consumed by kicad-jlcpcb-tools), KiZip / kicad-gerberzipper / gerber_to_order (GUI wrappers around what `kicad-cli` + `zip` do), KiBoM / KiCost / KiABOM / Better BOM / BOM2Md (KiCad 10's `kicad-cli sch export bom` plus the JLCPCB stock lookup cover it), wokwi JLCPCB BOM plugin (older duplicate), Copper Thief (not needed on a 4-layer board with planes) |
| PCB Design | **FreeRouting** (optional) | SKiDL (generates netlists, not the `.kicad_sch` deliverable [4]; it also wants to write outside the project), KiBuzzard (silkscreen text is plain), RF tools, NCCM (net-class clearances are set directly in the project file), uConfig, typeCAD, and the recently listed AI design services (Circuitron, Koppar, CircuitAgent, calligraphy plugin): third-party or cloud tools that would send the design outside this machine, which the run forbids |
| Presentations | InteractiveHtmlBom 2.12.0 is installed, but it needs an X display and no Xvfb is available, so it is **optional**; the assembly guide uses `kicad-cli` renders instead | – |
| Reviewing | `kicad-cli` ERC/DRC as the gate (existing, part of KiCad) | KiCad-Diff / kiri (no revisions to diff in a one-shot run), kicanvas and the hosted viewers (browser/cloud), KiCadStepUp (needs FreeCAD; CadQuery reads the KiCad STEP directly), gerber2blend (pcb2blender is the SPEC-preferred route), kicad-happy / akcli / BoardRepo (AI review layers; the run has its own reviewer agent and gate checks), kicad-irdrop / kisi (interesting for the split plane, but new and unvetted; rail currents here are < 0.4 A on planes) |
| Simulation | **ngspice** (built into KiCad, used directly in batch mode) | gerber2ems / RFsim (field solvers; the only controlled-impedance net is the USB D± pair, done with JLCPCB's calculator [28]) |
| 3D / rendering | **pcb2blender** + Blender; `kicad-cli pcb render` as fallback | – |
| Symbols / Footprints / 3D | Official KiCad libraries (installed) | Arduino library (irrelevant) |
| Not in the list, adopted anyway | **easyeda2kicad** (the only practical way to get accurate footprints and 3D models for the LCSC-specific jacks, pots and switches), **CadQuery** | – |

## 4. Notes and known limitations

**N1 — ngspice in the sandbox.** `ngspice -b deck.cir` aborts with `tmpfile(): Read-only file system`, because glibc's `tmpfile()` always
writes to `/tmp` and ignores `$TMPDIR`, and `/tmp` is read-only in this sandbox. Nothing is wrong with ngspice or the decks.
`support/ngspice-sandbox-shim/tmpfile_shim.c` is a 20-line `LD_PRELOAD` library that makes `tmpfile()` use `$TMPDIR`. Build it with
`bash support/ngspice-sandbox-shim/build.sh`, then run checks and decks as

```bash
LD_PRELOAD=$PWD/support/ngspice-sandbox-shim/tmpfile_shim.so .venv/bin/python scripts/phase.py check schematic
LD_PRELOAD=$PWD/support/ngspice-sandbox-shim/tmpfile_shim.so ngspice -b sim/deck.cir
```

No check script, limit or deck is changed; only the environment of the invocation. Verified: the same deck fails without and passes with the shim.
Outside the sandbox (the user's normal terminal) the shim is not needed.

**N1b — `.meas` in AC analysis (ngspice 45.2).** Tested on an RC low-pass with fc = 159.2 Hz: `vm(out)` and `vdb(out)` work inside `.meas` and give
159.2 Hz for the −3 dB point; plain `v(out)` evaluates the **real part** and gives 102 Hz. So for this ngspice version use `vdb()`/`vm()`; the
fallback hint in `CLAUDE.md` (plain `v(node)` = magnitude) does not hold here and would produce wrong limits.

**N2 — kicad-jlcpcb-tools headless.** The plugin is a wxPython dialog and downloads its parts database from `bouni.github.io`, which is not on the
run's network allow-list. Its rotation corrections, BOM/CPL conventions and JLCPCB stack-up/impedance tables are plain Python/data and are used.
For stock, Basic/Extended status and price, `support/jlc_parts.py` queries the same public JLCPCB parts-search endpoint the plugin uses
(`jlcpcb.com`, allowed, no login). That is the only reason for an own script here.

**N3 — easyeda2kicad network.** It talks to the apex domain `easyeda.com`; the allow-list has `*.easyeda.com`. The download worked when the Bash
call declared `allowed_domains: ["easyeda.com"]`. If a later phase is refused, footprints must be drawn from the datasheet drawings instead
(the Neutrik, Amphenol and Hooya drawings were already retrieved and are dimensioned).

**N4 — Blender start.** The snap wrapper `blender` fails in the sandbox (`snap-confine … cap_dac_override`). Call the binary directly:
`/snap/blender/current/blender -b --python script.py`. Cycles on CPU works (the mock-up took about 3 minutes per 1600×900 frame at 128 samples); EEVEE needs a GPU context and is not used.

**N5 — pcb2blender compatibility.** Its newest release is tagged for KiCad 9.0 / Blender 5.1; installed are KiCad 10.0.8 / Blender 5.3.0. The docs phase must test it first.
Fallback, already working: `kicad-cli pcb export step/glb` → Blender import → Cycles, or `kicad-cli pcb render`. Recorded in `docs/11_risks.md`.

**N6 — venv and KiCad bindings.** The venv was created without system site-packages, so `pcbnew` was invisible to it. A one-line path file
(`.venv/lib/python3.14/site-packages/zz_kicad_system_site.pth` → `/usr/lib/python3/dist-packages`) appends the system packages after the venv's own, so venv packages still win.
`pcbdraw` and `skidl` were tried and removed again (pcbdraw pins an old `svgpathtools` that breaks build123d; skidl writes to `~/.local/share`).

**N7 — Versions that are not the very newest.** OpenSCAD 2021.01 is still the latest stable release (unused anyway). ngspice 45.2 is the distribution package; **whether it is the newest stable release is not verified** (the project site, sourceforge, is not on the allow-list). This is an explicit open item: risk T8 in `docs/11_risks.md`. Everything else is the newest stable release found on 2026-11-12.

**N8 — Schematic phase additions (2026-11-18).**
- The command sandbox was switched off by the user on 2026-11-18. `ngspice -b` now runs without the preload shim (verified: `.venv/bin/python scripts/phase.py check schematic` passes without `LD_PRELOAD`); notes N1 and N3 describe the sandboxed situation and still hold if the checks are run inside the sandbox. `sim/run.sh` uses the shim only if it exists.
- New own code, with the reason (decision D-055): `hardware/gen/kisch.py`, `core.py`, `design.py` (schematic writer and circuit description), `parts.py` + `resolve_parts.py` (part table, JLCPCB library snapshot through `support/jlc_parts.py`), `verify_netlist.py` (compares KiCad's netlist with the description), `make_bom.py`, `erc.sh`; `sim/models.inc` (behavioural SPICE models, D-072), `sim/results_table.py`. No existing tool creates complete hierarchical KiCad 10 schematics headless; kicad-skip and kiutils were evaluated and only edit existing sheets.
- easyeda2kicad 1.0.1 delivered symbols, footprints and 3D models for the LCSC-specific parts into `hardware/lib/bassface_ee.*`; it has no data for C4991596 (Amphenol ACJS-MHOM), whose footprint is drawn in `hardware/lib/bassface.pretty`.
- `kicad-cli sch erc`, `sch export netlist` and `sch export pdf` (KiCad 10.0.8) are used for checking; the generator writes the 20250114 s-expression format and `hardware/gen/erc.sh` re-saves every sheet with `kicad-cli sch upgrade --force`, so the files in the repository are native KiCad 10 files (format 20260306, generator version 10.0); the netlist is identical before and after.
- Datasheets were read from ti.com and LCSC with `curl` + `pdftotext` / `pdftoppm`.

**N9 — Firmware phase additions (2026-11-18).** The tools of section 2 were fetched by `firmware/build.sh` into `firmware/.deps/` (git-ignored, nothing installed system-wide); all are the newest stable releases according to the GitHub "latest release" of each project on 2026-11-18.

| Tool | Version used | Verified how | For |
|---|---|---|---|
| xPack GNU Arm Embedded GCC | 15.2.1-1.1 (`arm-none-eabi-gcc` 15.2.1 20251203, newlib), linux-x64 archive SHA-256 `da6a49ad…9b1ff6` | checksum pinned in `build.sh`, compared with the release's `.sha` file | compiling the firmware |
| Raspberry Pi pico-sdk | 2.3.1, commit `079c6f39` | commit pinned in `build.sh` | RP2040 SDK, boot stage 2, pioasm |
| TinyUSB | 0.21.0, commit `dae3f9a3` (replaces the 0.18.0 inside the SDK through `PICO_TINYUSB_PATH`) | commit pinned in `build.sh` | UAC2 and DFU-runtime device stack |
| picotool | 2.3.1, commit `20419364` (fetched and built by the pico-sdk, without libusb) | `picotool info` on the built UF2 | ELF → UF2, image inspection |
| pioasm | from pico-sdk 2.3.1 (built by the SDK with the host compiler) | – | assembling `src/i2s.pio` |
| rp2040-pio-emulator (`pioemu`) | 0.88.0 (pip, project venv) | ran the assembled programs; mutated programs are detected | existing tool for `tests/test_pio_i2s.py` (D-113) |
| host gcc / CMake / GNU make | 15.2.0 / 4.2.3 / distribution | – | host tests, build system |
| dfu-util | not installed here (user-side tool for updates; distribution package) | not run: no device | DFU detach (D-110) |

Own code of this phase, with the reason: the firmware application itself (`firmware/src/`, about 1 900 lines including comments, on top of the two stacks) and its host tests (`firmware/tests/`): project-specific, no existing tool or example covers a 4-in/2-out PCM1865/PCM5102A bridge. Datasheets read for it: TI PCM186x SLAS831D and PCM510xA SLAS859C (`curl` from ti.com + `pdftotext`), the register names cross-checked with the Linux driver `sound/soc/codecs/pcm186x.h`, and Microsoft's "USB Audio 2.0 Drivers" page for the class-driver rules.

**N9b — Firmware revision 2 (2026-11-19).** No new tools. TinyUSB 0.21.0 is now built with `firmware/patches/tinyusb-0.21.0-bass-interface.patch` (applied and hash-verified by `build.sh`, D-116); `firmware/third_party/quirk_os_guessing.c/.h` is an unmodified file from the TinyUSB 0.18.0 tag (existing code reused for the host guess, D-117). The pinned xPack compiler is the default for every build (D-120); picotool's commit `2041936441b48a3cc53ae3da9e805229fe8f4e18` is checked by `build.sh`. Sources consulted for the fix: USB 2.0 §5.12.4.2 as cited in the review, TinyUSB 0.18.0 and 0.21.0 sources.

**N9 — PCB phase additions (2026-11-18 … 2026-11-19).**
- `kinet2pcb` 1.1.4 (already in the venv; needs `kinparse`, installed into the venv) was tried for netlist → board and produced no output with KiCad 10.0.8. The board is therefore built by `hardware/layout/build.py` through KiCad's own `pcbnew` Python API (footprints, nets, fields, outline); schematic parity is checked by `kicad-cli pcb drc --schematic-parity`.
- New own code, with the reason (decision D-083): `hardware/layout/config.py` (mechanical frame and floor plan), `place.py` (placement), `route.py` + `router_core.c` (scripted routing; the C file is compiled with the host gcc into `out/pcb/router_core.so`), `project.py` (design rules, net classes, stack-up), `finish.py` (ground plane, kicad-splitplane call, silkscreen), `panel.py` (panel positions), `view.py` (copper preview). Added later in the attempt: `fixup.py` (last routing stage at fine geometry) and `freeroute.py` (hand-over to Freerouting). KiCad's interactive router needs a display, which this run does not have. **Freerouting 2.5.0** (jar from the GitHub release, `tools/freerouting/`, run with OpenJDK 25 headless) was tried through `pcbnew.ExportSpecctraDSN` / `ImportSpecctraSES`: it starts and reads the board, but treated 1355 items as unrouted and finished no pass in 20 minutes; nothing of it is on the board (D-083). Note: Freerouting sends usage telemetry by default; three runs happened before it was switched off in `~/.config/freerouting/freerouting.json` (`disable_analytics`, `allow_telemetry`).
- **JLCPCB impedance calculator**: queried on 2026-11-18 through the calculator client that ships with kicad-jlcpcb-tools (`tools/kicad-jlcpcb-tools/impedance/`, needs the `websockets` package, installed into the venv). Only the anonymous cross-section is sent (stack-up id, layer, target impedance, gap); no project data.
- `kicad-splitplane` 0.4.1 from the venv, called by `finish.py split`; its full output is in `hardware/splitplane_report.md`.
- `easyeda2kicad` 1.0.1 delivered footprint and STEP model of the FFC connector C262726.
- Order of the layout scripts: `place.py` → `build.py` → `project.py` → `route.py` → `finish.py gnd` → `finish.py split` → `panel.py`; then `kicad-cli pcb drc` and `kicad-cli pcb export step`.

## 6. PCB phase, attempt 2 (2026-11-20) — what was used

| Tool | Version | Used for | Existing / own |
|---|---|---|---|
| KiCad `pcbnew` Python API, `kicad-cli` | 10.0.8 | board build from the netlist, zones, DRC (the gate's command), STEP export | existing |
| **kicad-splitplane** | 0.4.1 | In2.Cu split, eight rails, exit code 0; its library functions also locate the necks it reports (`hardware/layout/necks.py`) | existing |
| **Freerouting** | 2.5.0 (`tools/freerouting/`, OpenJDK 25.0.5) | all nets except the script-routed critical ones; headless, `-mt 1`, fan-out off, telemetry off and verified by `fr2.py` before and after every run | existing |
| CadQuery | 2.8.0 | fitting the EasyEDA STEP models to the KiCad footprints, ACJS-MHOM envelope model, reading back the exported STEP | existing |
| JLCPCB impedance calculator | web, through kicad-jlcpcb-tools' client | 90 Ω pair on JLC04161H-7628 | existing |
| `support/jlc_parts.py` | – | stock of the FFC connector and cable on 2026-11-20 | own (schematic phase) |
| `hardware/layout/*.py`, `router_core.c`, `chain.sh`, `drc.sh`, `finalize.sh` | – | placement plan and cluster placer, drawn USB pair, supply fan-out into planned plane territories, grid path search for the critical nets, Freerouting import / export glue, ground fan-out, closing of open connections, measurements | **own**: no existing tool places by hand-over rules, plans via positions for a split plane or drives Freerouting around its plane handling without a GUI (decisions D-121, D-125, D-132) |

Tried and not used: KiCad's interactive router (needs the GUI); `kinet2pcb` (no output with KiCad 10); Freerouting with the planes as KiCad exports them (it does not credit plane connections and, without a plane, routes on the inner layers).

## 7. JLCPCB phase (2026-11-20) — what was used

| Tool | Version | Used for | Existing / own |
|---|---|---|---|
| `kicad-cli` | 10.0.8 | Gerber export (`--check-zones`), Excellon drill export, board statistics | existing |
| **kicad-jlcpcb-tools** | git 431b660 (2026-11-05) | its `Fabrication` class produces `bom.csv` and `cpl.csv` (BOM grouping, pad-centre positions, bottom-side angle rule, corrections); run headless by `jlcpcb/src/make_bom_cpl.py`. The dialog itself and its parts database download were not used: stock, library type and prices come live from JLCPCB's parts endpoints instead (same data, current to the minute) | existing, driven by an own script |
| JLCKicadTools `cpl_rotations_db.csv` | master, fetched 2026-11-20 | the rotation database the plugin downloads; base rules of the CPL | existing |
| **easyeda2kicad** | 1.0.1 | its API client fetches the JLCPCB / EasyEDA footprint and symbol pin names of every LCSC part for the rotation check (only part numbers are sent; the server throttles, see risk J-R11) | existing |
| **gerbonara** | 1.6.3 (venv) | reading the exported Gerbers back and rendering them to SVG for inspection (planes, outline, silkscreen "·") | existing, new in this phase |
| **CairoSVG** | venv | SVG → PNG for the inspection pictures | existing, new in this phase |
| `support/jlc_parts.py` + JLCPCB part-detail endpoint | – | live stock, Basic / Preferred / Extended, price breaks, attrition and minimum quantities, SMT / THT hand-solder flag | own (schematic phase), extended by `jlcpcb/src/stock_check.py` |
| `jlcpcb/src/*.py`, `export_gerbers.sh` | – | headless driver, rotation check against library footprints, stock check, rotation table | own: no existing tool does these (decision D-169) |

Tried and not used: gerbv and KiCad's GerbView for the inspection (not installed; `kicad-cli` 10 has no Gerber viewer command); KiKit `fab jlcpcb` (no correction database; kept as panel tool of the PCB phase only); the plugin's own Gerber routine (same plotter as `kicad-cli`, but tied to its window). JLCPCB's order pages were only read (price page, capabilities page, help articles); nothing was uploaded.
