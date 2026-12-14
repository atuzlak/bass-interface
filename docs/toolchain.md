# bass-(inter)face · prototype v1 — Toolchain

| | |
|---|---|
| Product | bass-(inter)face |
| Version | prototype v1 (cost-first revision) |
| Document | Toolchain (SPEC "Software and tools") |
| Phase / date | architecture · 2026-11-20, revision 2 |
| Host | Ubuntu, x86-64, commands run inside the Claude Code sandbox |

Every version below was read from the installed tool on 2026-11-20 (`--version`, package metadata or the git commit), not from memory.
"Existing" = an off-the-shelf tool or plugin. "Own" = written for this project, with the reason.
The toolchain of the premium design is in `git show premium-v1:docs/toolchain.md`; what changed since then is in §5. Later phases append what they add.

## 1. Installed and verified

| Tool | Installed version | Newest stable? | Used for | Phase | Existing / own | Verified today |
|---|---|---|---|---|---|---|
| **KiCad** (`kicad-cli`) | **10.0.8** | yes (10.0 release series) | schematic, PCB; ERC, DRC, Gerber, drill, position, BOM, STEP export, `pcb render` | schematic, pcb, jlcpcb, enclosure, docs | existing | `kicad-cli version` |
| KiCad Python API (`pcbnew`) | 10.0.8 | – | scripted board work, panel PCBs, reading positions for the enclosure | pcb, enclosure | existing | `import pcbnew` from the project venv |
| **ngspice** | **45.2** | distribution package; newer upstream release not checked (project site is not on the network allow-list) | simulation of input buffer, gain stage, meter detector, headphone amplifier, LF response, mute timing | schematic | existing | `ngspice -b sim/input_buffer.cir` ran and printed its `.meas` results inside the sandbox, without the preload shim of the earlier run |
| **kicad-splitplane** | **0.6.0** (pip, in `.venv/bin/`; source clone `tools/kicad-splitplane` at 9d68583 of 2026-11-19, same version) | yes (PyPI 0.6.0) | split power plane on In2.Cu [25] | pcb | existing | `kicad-splitplane --version`, `--help` |
| kicad-splitplane **MCP server** | `.venv/bin/kicad-splitplane-mcp`, registered in `.mcp.json`; tools `list_power_nets`, `split_plane`; agent skill `.claude/skills/kicad-splitplane` | – | preferred way to run the split [25] | pcb | existing | server and skill are registered in this session |
| **kicad-jlcpcb-tools** | git 97d8ce3 (2026-11-17), updated today from 431b660 | yes (upstream HEAD) | BOM/CPL in JLCPCB format (its `Fabrication` class, driven headless), rotation corrections, JLCPCB stack-up and impedance calculator client | pcb, jlcpcb | existing | clone updated; its parts database is not bundled (note N2) |
| **easyeda2kicad** | **1.0.1** | yes (PyPI) | symbols, footprints, 3D models of LCSC parts (jacks, pots, switches, XLR) | schematic, pcb | existing | `easyeda2kicad --version` |
| **KiKit** | **1.8.1** | yes (PyPI) | combining the front and rear panel PCBs into one fabrication panel if that is cheaper than two designs; not needed for the main board any more (it is a single board now) | enclosure | existing (awesome-kicad › Panelization) | `kikit --version` |
| kicad-skip / kiutils | 0.2.5 / 1.4.8 | – | reading and editing KiCad files from Python | schematic, pcb | existing | pip metadata |
| kinet2pcb | 1.1.4 | – | installed, **not used**: produced no board with KiCad 10 in the earlier run | – | existing | – |
| **FreeRouting** | **2.5.0** (`tools/freerouting/freerouting-2.5.0.jar`) | yes (GitHub latest release v2.5.0) | autorouting of non-critical nets | pcb | existing (awesome-kicad › PCB Design) | jar present, OpenJDK 25.0.5 |
| gerbonara / CairoSVG | 1.6.3 / 2.9.1 | yes (PyPI 1.6.3) | reading exported Gerbers back for inspection pictures | jlcpcb | existing | pip metadata |
| InteractiveHtmlBom | 2.12.0 | – | optional assembly aid (needs a display; `kicad-cli` renders are the fallback) | docs | existing | pip metadata |
| **CadQuery** | **2.8.0** (OCP 7.9.3.1.1) | yes (PyPI) | model of the standard box from its drawing, fit check of board and panels [32] | enclosure | existing | import |
| build123d | 0.12.0 | **no**: 0.13.0 exists | secondary CAD front end | enclosure | existing | not upgraded: 0.13.0 replaces the OCP kernel (8.0.1) that CadQuery 2.8.0 is built on (`pip install --dry-run` shows it), and CadQuery is the tool actually used |
| ezdxf | 1.4.5 | – | panel drawings if needed | enclosure | existing | pip metadata |
| **Blender** | **5.3.0** (`/snap/blender/current/blender`) | yes | PCB and product renders [deliverable 12] | docs | existing | `--version` |
| **pcb2blender** | 2.17.5 (git 2a2ac82 = upstream HEAD; newest release is tagged for KiCad 9.0 / Blender 5.1) | yes, but not released for KiCad 10 | PCB import into Blender | docs | existing (SPEC-preferred) | **compatibility with KiCad 10.0.8 / Blender 5.3 must be tested by the docs phase**; fallback `kicad-cli pcb export glb` + Blender, or `kicad-cli pcb render` (note N4) |
| OpenSCAD | 2021.01 | yes (latest stable release) | not planned (CadQuery chosen) | – | existing | `openscad --version` |
| Python | 3.14.4 (project venv `.venv`) | – | all scripting | all | existing | – |
| matplotlib / Pillow / numpy | 3.11.2 / 13.0.0 / 2.5.4 | – | concept mock-up, plots | architecture, docs | existing | used for `enclosure/out/mockup_concept.png` |
| poppler (`pdftotext`) | 26.01.0 | – | reading datasheets | all | existing | – |
| gcc / CMake / git / OpenJDK | 15.2.0 / 4.2.3 / 2.53.0 / 25.0.5 | – | firmware host tools, version control, FreeRouting | firmware, all | existing | – |
| Firmware toolchain in `firmware/.deps/` (fetched by `firmware/build.sh` in the earlier run): xPack arm-none-eabi-gcc 15.2.1-1.1, pico-sdk 2.3.1, TinyUSB 0.21.0, picotool 2.3.1 | as pinned in `firmware/build.sh` | yes: pico-sdk 2.3.1 and TinyUSB 0.21.0 are the newest release tags on 2026-11-20 (checked with `git ls-remote` by the firmware phase, section "Firmware phase") | RP2040 firmware (UAC2, DFU detach) | firmware | existing | directory present |
| `support/jlc_parts.py` | – | – | stock, Basic/Extended and price from the JLCPCB assembly library | architecture, schematic, jlcpcb | **own** (kept from premium-v1) | produced `docs/02_parts_availability.csv` today; reason in note N2 |
| `support/power_budget.py` | – | – | typical and worst-case USB power budget, with the closed line mute in every headphone case (`docs/02_architecture.md` §8.3) | architecture, schematic | **own**, rewritten for this revision | output matches the document; project arithmetic, no existing tool does it |
| `support/cost_estimate.py` | – | – | per-unit cost estimate with Swiss import, worst case and fallback box (`docs/02_architecture.md` §13) | architecture | **own**, new | output matches the document; no existing tool knows JLCPCB's fee table together with Swiss VAT rules |
| `enclosure/concept/concept_params.py`, `mockup_concept.py` | – | – | concept dimensions and to-scale mock-up | architecture | **own**, new (matplotlib) | project geometry; the old CNC concept scripts were removed |
| `enclosure/panels/make_panels.py`, `check_panels.py`, `check_copper.py`, `run_panels.sh` | – | – | panel PCBs from `params.py` (zones filled in the saved file), own checks of netlist / positions / keep-outs, and copper checks of the saved files and order zips (DRC without refill, zone areas, Gerber regions) | enclosure | **own** (pcbnew API, kicad-cli; C-E04, C-E13) | no existing tool draws a parametric panel or checks a saved file's pours |

## 2. awesome-kicad review

`tools/awesome-kicad` was updated today (376c59d, 2026-11-17; before: f776638). The whole list was read again; the entries added since the earlier review are tutorials and two viewers, none of which changes the selection.

| Category | Adopted for this revision | Considered, not adopted (reason) |
|---|---|---|
| API | KiCad's own `pcbnew` module, headless | `kicad-python`, `kicad-rs`: the IPC API needs a running KiCad GUI |
| Panelization | **KiKit** (panel PCBs only) | panelize-plugin (GUI), ReplicateLayout (no repeated blocks) |
| Manufacturing BOM and Gerbers | **kicad-jlcpcb-tools**; `kicad-cli` for the plots | JLCKicadTools (its rotation database is already used through kicad-jlcpcb-tools), KiZip, kicad-gerberzipper, gerber_to_order (GUI wrappers around `kicad-cli` + `zip`), KiBoM, KiCost, KiABOM, Better BOM, BOM2Md (`kicad-cli sch export bom` plus the JLCPCB lookup cover it), wokwi JLCPCB BOM plugin (older duplicate), Copper Thief (planes on both inner layers), Salitronic Gerber Analyzer and Wave Fixture AI (browser or cloud tools; nothing may leave this machine) |
| PCB Design | **FreeRouting** | SKiDL / typeCAD (produce netlists, not the `.kicad_sch` deliverable), KiBuzzard and Gingerbread (plain silkscreen text is enough; the panels' symbols are drawn as footprints), PcbDraw (breaks build123d's dependencies, see premium-v1 note), NCCM, RF tools, svg2mod, the listed AI design services (would send the design outside this machine) |
| Presentations | InteractiveHtmlBom (optional) | – |
| Reviewing | `kicad-cli` ERC and DRC as the gates | KiCad-Diff, kiri (no revisions to compare inside one run), kicanvas and hosted viewers, the Loft viewers added to the list this month (browser tools), kicad-happy and other AI reviewers (the run has its own reviewer and gate checks) |
| Simulation | **ngspice** in batch mode | gerber2ems and other field solvers (the only controlled-impedance net is the USB pair, calculated with JLCPCB's calculator [28]) |
| 3D / rendering | **pcb2blender** + Blender; `kicad-cli pcb render` as fallback | gerber2blend (pcb2blender is the SPEC-preferred route) |
| Symbols / footprints / 3D | official KiCad 10 libraries | – |
| Tutorials (new entries: export exercises, Gerber teaching packs) | none | learning material, not tools |
| Not in the list, adopted anyway | **kicad-splitplane** (SPEC 25), **easyeda2kicad** (only practical source of footprints for LCSC-specific jacks, pots and switches), **CadQuery** | – |

## 3. Tools per phase

| Phase | Tools |
|---|---|
| architecture | `support/jlc_parts.py`, `support/power_budget.py`, `support/cost_estimate.py`, matplotlib |
| schematic | KiCad 10 (`kicad-cli sch erc`), ngspice, easyeda2kicad, kicad-skip / kiutils, the schematic generator scripts kept from premium-v1 in `hardware/gen/` (own; reason: no existing tool writes complete hierarchical KiCad 10 schematics headless) |
| pcb | KiCad 10 `pcbnew` API and `kicad-cli pcb drc`, **kicad-splitplane via its MCP server**, FreeRouting, JLCPCB impedance calculator through kicad-jlcpcb-tools |
| firmware | pinned GNU Arm toolchain, pico-sdk, TinyUSB, picotool |
| jlcpcb | `kicad-cli` plots, kicad-jlcpcb-tools, `support/jlc_parts.py`, gerbonara |
| enclosure | CadQuery, KiCad (panel PCBs), KiKit if the panels are combined, `kicad-cli pcb export step` |
| docs | Blender + pcb2blender (or the fallback), `kicad-cli pcb render` |

## 4. Notes and limits

**N1 — ngspice `.meas` in AC analysis.** In ngspice 45.2 a plain `v(node)` inside an AC `.meas` is the real part, not the magnitude; `vm()` and `vdb()` work (measured in the earlier run on an RC deck: 159.2 Hz with `vm`, 102 Hz with `v`). Use `vm()` / `vdb()`. The preload shim in `support/ngspice-sandbox-shim/` is not needed today (ngspice ran in the sandbox without it); it stays in the repository in case the sandbox's `/tmp` is read-only again.

**N2 — JLCPCB parts data.** The kicad-jlcpcb-tools plugin is a GUI and downloads its parts database from a host that is not on the run's network allow-list; no database file is in `tools/`. `support/jlc_parts.py` asks the same public JLCPCB parts-search endpoint that the plugin's own search uses (jlcpcb.com, no login) and returns stock, library type and price. That is the only reason for an own script. LCSC's catalogue search (for parts that are not in the assembly library, such as enclosures) refuses scripted requests; LCSC-only parts therefore have to be looked up in a browser.

**N3 — easyeda2kicad network.** It talks to `easyeda.com`; the allow-list has `*.easyeda.com`. If a download is refused, footprints are drawn from the datasheet drawings (the Neutrik ones exist from premium-v1 in `hardware/lib/`).

**N4 — Blender and pcb2blender.** Call `/snap/blender/current/blender -b` directly (the snap wrapper does not start in the sandbox). pcb2blender's newest release targets KiCad 9.0 / Blender 5.1; the docs phase tests it against KiCad 10.0.8 / Blender 5.3.0 first and records the result.

**N5 — Venv and KiCad bindings.** A path file in the venv exposes the system `pcbnew` module (`.venv/lib/python3.14/site-packages/zz_kicad_system_site.pth`); venv packages keep priority.

**N6 — Versions that are not the newest.** build123d 0.12.0 (reason in §1). ngspice 45.2: newest upstream release not checked. Everything else was compared with PyPI, the GitHub "latest release" or the upstream HEAD today.

**N7 — JLCMC box data, and the rule for web sources.** The box was chosen from JLCMC's public product pages: title, cross-section, finishes, the list of orderable part numbers and their unit prices are in the page as delivered to any browser. The dimensioned drawing and the STEP model are not; they come from the site's CAD download. Binding rule of this run: **only ordinary public web pages are used; no request goes to jlcmc.com's internal interface or to any endpoint that has refused scripted access or that the permission system has denied.** What cannot be read from a public page is recorded as an unverified assumption with a risk (`docs/03_enclosure_concept.md` §5, risk E1). Other public sources used in revision 2: Bopla's Filotec catalogue PDF (bopla.de) and web search results for distributor prices.

**N8 — Limits of the parts data.** `support/jlc_parts.py` posts a search to JLCPCB's parts-search endpoint (the one the kicad-jlcpcb-tools plugin uses) with a browser User-Agent; it is not a documented interface. The public part pages confirm part number, package and library type but show no stock or price, so those two columns are not independently confirmed (A48); the JLCPCB quote before ordering is the binding figure.

## 5. Changes against the premium-v1 toolchain

- kicad-splitplane 0.4.1 → 0.6.0, now with MCP server and agent skill.
- kicad-jlcpcb-tools and awesome-kicad clones updated to upstream HEAD.
- KiKit is no longer needed for the main board (single board, no mouse-bite sections).
- No JLCCNC / CNC tooling: the enclosure is a catalogue profile with PCB panels.
- The old concept scripts (`enclosure/concept/concept_model.py`, `render_concept.py`, `make_mockup.sh`) were removed; the new concept mock-up is a to-scale drawing. Rendered mock-ups are made by the enclosure and docs phases.

## 6. Schematic phase (2026-11-20)

- Used: KiCad 10.0.8 (`kicad-cli sch upgrade`, `sch erc`, `sch export netlist`), ngspice 45.2 (14 decks, batch mode, no preload shim needed), the generator in `hardware/gen/` (own, C-049), poppler (`pdftotext`, `pdftoppm`) for data sheets.
- Own scripts added: `hardware/gen/make_footprints.py` (two footprints from manufacturer drawings, C-052); `hardware/gen/make_bom.py` rewritten (assembly classes, Extended count). `support/power_budget.py` and `support/cost_estimate.py` updated.
- Not used in this phase: `support/jlc_parts.py`, easyeda2kicad (C-050).
- ngspice note: a `>` inside a `let` expression in a `.control` block is taken as output redirection and creates a file; comparisons are written arithmetically (`sim/startup.cir`).

## Firmware phase (2026-11-20)

Built and tested with `bash firmware/build.sh` on this machine (Linux x86-64). Everything firmware-specific is in `firmware/.deps/` (git-ignored, about 1.4 GB), nothing is installed system-wide.

| Tool | Version | Newest stable? | Used for | Existing / own | Verified |
|---|---|---|---|---|---|
| Raspberry Pi pico-sdk | 2.3.1 (commit `079c6f39`) | yes (newest tag) | RP2040 start-up, clocks, PIO / DMA / watchdog libraries, boot stage 2 | existing | commit checked by `build.sh`; tag re-checked online |
| TinyUSB | 0.21.0 (commit `dae3f9a3`) + `firmware/patches/tinyusb-0.21.0-bass-interface.patch` | yes (newest tag) | USB device stack, UAC2 and DFU-runtime class drivers | existing; small patch kept from premium-v1 (C-F06) | commit and SHA-256 of the patched files checked by `build.sh` |
| xPack GNU Arm Embedded GCC | 15.2.1-1.1 (`arm-none-eabi-gcc` 15.2.1 20251203, newlib) | as pinned by the earlier run | cross compiler | existing | archive SHA-256 checked by `build.sh` |
| picotool | 2.3.1 (commit `20419364`), built by the pico-sdk | matches the SDK | ELF → UF2 | existing | commit checked by `build.sh` |
| pioasm | from pico-sdk 2.3.1, built by the SDK | – | assembles `firmware/src/i2s.pio` | existing | – |
| CMake / GNU Make / host gcc | 4.2.3 / 4.4.1 / 15.2.0 | – | build system, host tests | existing | – |
| rp2040-pio-emulator (`pioemu`) | 0.88.0, in the project venv | as pinned in `build.sh` (not re-checked) | runs the assembled PIO programs (`firmware/tests/test_pio_i2s.py`) | existing | test fails on deliberately broken programs |
| kicad-cli | 10.0.8 | – | netlist export of the schematic to check the firmware's pin map (`sch export netlist`) | existing | – |
| poppler `pdftotext` | 26.01.0 | – | reading the PCM1808 datasheet (SLES177B, ti.com) for the timing values | existing | – |
| dfu-util (on the user's computer) | any 0.9 or newer | – | sends DFU_DETACH for updates | existing | **not available and not needed in this run; never tried against the device** |

- Own code of this phase: the firmware sources in `firmware/src/` (reworked from premium-v1), two PIO programs and three host tests (C-F04, C-F09). No own build tool, no own USB stack, no own emulator.
- Network: the dependencies were present from the earlier run and passed the commit / checksum checks, so `build.sh` downloaded nothing in this run. A clean checkout needs github.com (risk FW12).
- Not used: pico-extras (its I²S program is 16-bit and playback-only; C-F04), Renode / Wokwi (C-F09), a hardware debugger (no board).

## 6. Added by the PCB phase (2026-11-21)

| Tool | Version | Used for | Existing / own |
|---|---|---|---|
| kicad-splitplane MCP server (`list_power_nets`, `split_plane`) + skill | 0.6.0 | split of In2.Cu; its Python module also read-only in `hardware/layout/necks.py` to locate the pockets behind its neck warnings | existing |
| KiCad `pcbnew` Python API, `kicad-cli pcb drc / render / export step` | 10.0.8 | board build, zone fill, DRC gate, STEP | existing |
| `hardware/layout/*.py`, `router_core.c` (gcc 15.2.0), numpy 2.3.5, scipy 1.16.3, matplotlib | – | placement, routing plan and grid search, silkscreen, panel positions (C-109: no headless placement or interactive routing tool exists; Freerouting 2.5.0 is installed and was not used) | **own** |
| CadQuery | 2.8.0 | envelope STEP models of pot, PJ-611C, DIN-327 (`models3d.py`); check of the exported board STEP | existing |

Note N9: kicad-splitplane 0.6.0 stops with a shapely `TopologyException` in its outline smoothing on this board at `res` 0.5 / 0.4 / 0.3 mm; `res=0.55` works. Worth reporting upstream.

## Added by the JLCPCB phase (2026-11-23)

| Tool | Version | Used for | Note |
|---|---|---|---|
| **kicad-jlcpcb-tools parts database** (`parts-fts5.db`) | build 2026-11-22 14:29 UTC, 7 173 603 parts | stock, price breaks, Basic / Extended of every BOM line and loose part | Downloaded from the plugin's documented public location (`https://bouni.github.io/kicad-jlcpcb-tools/`, 12 zip parts, the files the plugin's own downloader fetches); 5.4 GB in `out/jlcpcb_partsdb/` (not in git). **Replaces note N2**: the host is reachable; `support/jlc_parts.py` is no longer needed and was not run. No "Preferred Extended" flag, no attrition figures, no footprints |
| **kicad-jlcpcb-tools** `Fabrication` class | git 97d8ce3 | `bom.csv`, `cpl.csv` with rotation corrections and DNP handling, run without the window (`jlcpcb/src/make_bom_cpl.py`) | its `jlcfootprint` rotation solver was not usable: it needs EasyEDA's answers (vendor interface) |
| JLCKicadTools `cpl_rotations_db.csv` | copy of 2026-11-20 | rotation rules by footprint pattern | the file the plugin downloads |
| **kicad-cli** | 10.0.8 | `pcb export gerbers` (`--no-x2 --no-netlist --subtract-soldermask --check-zones --use-drill-file-origin`), `pcb export drill` (Excellon, mm, decimal, PTH / NPTH separate, `--drill-origin plot`) | `jlcpcb/src/export_gerbers.sh` |
| gerbonara / CairoSVG | 1.6.3 / 2.9.1 | reading the Gerbers back: layer count, outline, drill counts, pictures in `jlcpcb/inspection/` | |
| pdftotext (poppler) | system | reading the UTC 78LXX data sheet | |
| own scripts in `jlcpcb/src/` | – | `partsdb.py`, `stock_check.py`, `cost_estimate.py`, `rotation_check.py`, `rotation_report.py` | reasons: `jlcpcb/src/README.md` ("Why scripts of our own"), decisions C-J01, C-J05 |

Installed into the project venv and then not needed (the plugin's downloader pulls in its GUI package): `split-file-reader`, `tqdm`. Not used in this phase by rule: `support/jlc_parts.py`, easyeda2kicad, the plugin's EasyEDA fetcher, JLCPCB's quote page (no upload), LCSC product pages and data-sheet files (they refuse scripted access).

## 7. Added by the enclosure phase (2026-11-23)

| Tool | Version | Used for | Existing / own |
|---|---|---|---|
| KiCad `pcbnew` Python API, `kicad-cli pcb drc / export gerbers / export drill / export pdf / render`, `kicad-cli sch export netlist` | 10.0.8 | the two panel boards, DRC, Gerber zips, legend plots for the mock-ups, netlist to compare the front panel with the schematic | existing |
| CadQuery (OpenCascade `BRepExtrema`) | 2.8.0 | model of the JLCMC profile from its drawing, panels, hardware; placed board; intersection volume and part-to-box distances | existing |
| Blender (Cycles, CPU, headless: `/snap/blender/current/blender -b`) | 5.3.0 | mock-up renders from STL meshes | existing |
| poppler `pdftoppm`, Pillow 13.0.0, numpy | 26.01.0 | rasterising the legend plots; reading line positions in the manufacturer's cross-section picture | existing |
| `enclosure/params.py`, `panels/make_panels.py`, `panels/check_panels.py`, `model.py`, `fit.py`, `export_meshes.py`, `render_mockup.py` | – | parametric panels and checks (C-E04: no existing tool draws a panel from a position file; KiKit panelises existing boards) | **own** |

Not used: KiKit, OpenSCAD / FreeCAD (CadQuery covers the model), pcb2blender (docs phase), the premium-v1 enclosure scripts (machined case; removed). Web: the JLCMC product page and its product pictures, public shop pages (RS search results, Musikding); no vendor interface was queried.

## 8. Added by the docs phase (2026-11-23)

| Tool | Version | Used for | Existing / own |
|---|---|---|---|
| **pcb2blender** exporter + importer | 2.17.5 (`tools/pcb2blender`, git 2a2ac82); importer submodules at the pinned commits: mat4cad 3fd5b05 (+ custom_node_utils 2250096), io_scene_x3d 90cf40f | PCB renders `renders/pcb_*.png` [deliverable 12] | existing (SPEC-preferred). **Works with KiCad 10.0.8 and Blender 5.3.0 through a headless wrapper** (`renders/src/export_pcb3d.py`, decision C-D02): the exporter is a GUI action plugin (needs `pcbnew.GetBoard()` and an editor frame for `ExportVRML`); the wrapper loads the board, calls the plugin's own `export_pcb3d()`, and makes the VRML with `kicad-cli pcb export vrml --units m --user-origin 0x0mm --models-dir … --models-relative --no-dnp` when `pcbnew.ExportVRML` refuses. The importer's manifest says Blender ≤ 5.2; it registers and imports in 5.3.0 without change. Warnings seen: "unknown drill shape '2'", "unknown pad fabrication attribute '2'" (KiCad 10 enum values the plugin does not know; harmless for rendering) and "unsupported shape CUSTOM" for the solder joint of U705's tab |
| skia-python / Pillow / error-helper (importer dependencies, Blender's Python 3.13) | 138.0 / 11.3.0 / 1.4 | rasterising the layer SVGs inside the importer | existing; wheels from PyPI, unpacked into `out/pcb2blender/site` (Blender's own Python is not modified) |
| Blender (Cycles, CPU, OIDN denoiser, headless) | 5.3.0 | PCB and product renders, 2400 px wide | existing |
| `kicad-cli pcb export vrml / pdf / svg` | 10.0.8 | VRML for pcb2blender; assembly drawing from F.Fab + Edge.Cuts (`--sketch-pads-on-fab-layers`, `--crossout-DNP-footprints-on-fab-layers`) | existing |
| **InteractiveHtmlBom** | 2.12.0 | `docs/assembly/bass-interface-prototype-v1-ibom.html`: run headless (`INTERACTIVE_HTML_BOM_NO_DISPLAY=1`) with the system Python that has `pcbnew` and the venv's package on `PYTHONPATH` | existing |
| poppler `pdftoppm` | 26.01.0 | PNG of the assembly drawing (1 500 dpi) | existing |
| `docs/src/cost_summary.py` | – | adds the two phase estimates, recomputes the shared parcel's VAT / clearance, writes `docs/cost_summary.json` | own (a sum of two documents; no tool for it) |
| `renders/src/render_pcb.py`, `render_product.py`, `make_renders.sh` | – | camera, light and material set-up; `render_product.py` is the enclosure phase's `render_mockup.py` with more views and an XLR insert | own (scene scripts; the import is pcb2blender's) |

Not used: `kicad-cli pcb render` (fallback, not needed since pcb2blender works), the GLB route (`kicad-cli pcb export glb` + Blender's glTF importer, kept as the documented fallback), gerber2blend.

## 9. Added by the measurement_kit phase (2026-11-24)

| Tool | Version | Used for | Existing / own |
|---|---|---|---|
| pandas | 3.1.1 (installed into `.venv` in this phase) | reading REW text exports (`read_csv`) and RMAA HTML reports (`read_html`), result tables | existing |
| lxml | 6.0.2 | HTML parser behind `pandas.read_html` | existing |
| numpy / matplotlib | 2.5.4 / 3.11.2 | metrics, PNG plots | existing |
| tomllib | Python 3.14.4 standard library | `device.toml` | existing |
| REW (Room EQ Wizard), RMAA (RightMark Audio Analyzer 6.x) | on the user's measuring computer; not installed here | measurements; their text / HTML exports are the tools' input | existing |
| `docs/measurements/tools/bifmeas` + `unit_report.py`, `compare_devices.py`, `new_device.py`, `make_templates.py`, `selftest.py` | 1.0.0 | importers, metrics, unit reports, comparison, templates, self-test | **own** (C-M03: no library reads these formats; own code is the format mapping and the metrics) |

## 10. Added by the sim_validation phase (2026-11-24)

| Tool | Version | Used for | Existing / own |
|---|---|---|---|
| **ngspice** | **45.2** (unchanged) | every deck of `sim/validation/`, batch mode `ngspice -b`, one process per deck run; `wrdata` with `set wr_singlescale` for curves and waveforms | existing |
| Python `concurrent.futures.ProcessPoolExecutor` | Python 3.14.4 standard library | runs the ngspice processes of the Monte Carlo units in parallel (8 processes here) | existing |
| numpy / pandas / matplotlib | 2.5.4 / 3.1.1 / 3.11.2 | FFT (THD), noise integration, CSV tables, PNG plots | existing |
| `docs/measurements/tools/bifmeas` | 1.0.0 | REW / RMAA readers and metric definitions shared by simulation and measurement (`fr_relative`, `fr_peak`, `noise_level`, `a_weighting_db`, `targets.compute_metric`, `path_gain_db`, `evaluate`); synthetic REW / RMAA writers for the self-test | existing (measurement_kit phase) |
| spicelib | 1.6.4 on PyPI, **not installed / not used** | considered for netlist editing and Monte Carlo (`SimRunner`, `Montecarlo` toolkit) | C-V01 |
| InSpice (PySpice fork) | 1.7.0.7 (present in `.venv`), **not used** | considered: drives ngspice as a shared library, not in batch mode as CLAUDE.md requires | C-V01 |
| `sim/validation/run_all.py`, `compare.py`, `selftest.py`, `simval/` | – | deck templates, tolerance draws, simulation tasks, comparison, self-test | **own** (C-V01) |
