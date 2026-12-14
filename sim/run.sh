#!/bin/bash
# run one or all decks in batch mode and show the measurement lines (the sandbox needs the tmpfile shim, see docs/toolchain.md N1)
cd "$(dirname "$0")"
SHIM="$PWD/../support/ngspice-sandbox-shim/tmpfile_shim.so"
[ -f "$SHIM" ] && export LD_PRELOAD="$SHIM"
for f in "${@:-*.cir}"; do echo "== $f"; ngspice -b "$f" 2>&1 | grep -E "^\s*[A-Za-z_][A-Za-z0-9_.]*\s+=|rror|failed|singular|Timestep"; done
