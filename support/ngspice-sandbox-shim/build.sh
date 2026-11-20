#!/usr/bin/env bash
# Builds the tmpfile() shim next to this script (see tmpfile_shim.c for the reason).
set -euo pipefail
cd "$(dirname "$0")"
gcc -shared -fPIC -O2 -o tmpfile_shim.so tmpfile_shim.c
echo "built $(pwd)/tmpfile_shim.so"
