#!/usr/bin/env bash
# Installs the toolchain for the bass-(inter)face workflow on Ubuntu/Xubuntu 24.04 or newer.
# Run from the project root:  bash scripts/setup_tools.sh
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== System packages"
sudo apt-get update
sudo apt-get install -y software-properties-common git curl unzip python3-venv python3-pip ngspice openscad tmux bubblewrap socat

echo "== Sandbox support for Claude Code (bubblewrap AppArmor profile)"
sudo tee /etc/apparmor.d/bwrap > /dev/null <<'APPARMOR'
abi <abi/4.0>,
include <tunables/global>

profile bwrap /usr/bin/bwrap flags=(unconfined) {
  userns,
  include if exists <local/bwrap>
}
APPARMOR
sudo apparmor_parser -r /etc/apparmor.d/bwrap || echo "!! Could not load the AppArmor profile – check with /sandbox in Claude Code"
mkdir -p ~/.claude && { [ -f ~/.claude.json ] || echo '{}' > ~/.claude.json; }

echo "== KiCad (newest stable release PPA)"
# Check https://www.kicad.org/download/linux/ for the current PPA name if this fails.
sudo add-apt-repository -y ppa:kicad/kicad-10.0-releases || echo "!! KiCad 10 PPA not available for this Ubuntu version – install KiCad 10 manually (see kicad.org/download/linux)"
sudo apt-get update
sudo apt-get install -y --install-recommends kicad
kicad-cli version

echo "== Blender (current stable via snap)"
sudo snap install blender --classic || echo "!! Install Blender manually from blender.org"

echo "== Python venv with CAD and splitplane tools"
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install cadquery build123d "git+https://github.com/atuzlak/kicad-splitplane"

echo "== Plugins (cloned for headless use; the agents install/configure them as needed)"
mkdir -p tools
[ -d tools/kicad-jlcpcb-tools ] || git clone --depth 1 https://github.com/Bouni/kicad-jlcpcb-tools tools/kicad-jlcpcb-tools
[ -d tools/pcb2blender ]        || git clone --depth 1 https://github.com/30350n/pcb2blender tools/pcb2blender
[ -d tools/awesome-kicad ]      || git clone --depth 1 https://github.com/joanbono/awesome-kicad tools/awesome-kicad
[ -d tools/kicad-splitplane ]   || git clone --depth 1 https://github.com/atuzlak/kicad-splitplane tools/kicad-splitplane

echo "== Claude Code"
command -v claude >/dev/null || curl -fsSL https://claude.ai/install.sh | bash

echo "== Git repository"
[ -d .git ] || { git init -q && git add -A && git commit -qm "Initial workflow setup"; }

echo
echo "Done. Versions:"
kicad-cli version; ngspice --version 2>/dev/null | head -2 || true; openscad --version 2>&1 | head -1
blender --version 2>/dev/null | head -1 || true; .venv/bin/python -c "import cadquery; print('cadquery', cadquery.__version__)"
echo "Next: run 'claude' once to log in, then start the run as described in README.md."
