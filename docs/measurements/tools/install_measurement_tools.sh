#!/usr/bin/env bash
# bass-(inter)face · measurement tools for docs/measurements (Ubuntu / Xubuntu)
#   - REW (Room EQ Wizard), official Linux AMD64 installer with its own Java runtime,
#     installed for your user in ~/REW (no root needed for this part)
#   - Audacity (multichannel recording, quick listening checks)
#   - alsa-scarlett-gui (Focusrite control panel: MSD mode, direct monitor, routing), optional
#
# Usage:  bash ~/bass-interface/docs/measurements/tools/install_measurement_tools.sh
# apt asks for your password once.
set -euo pipefail

echo "== 1/3  Audacity and the Focusrite control panel (apt)"
sudo apt-get update -qq
sudo apt-get install -y audacity
sudo apt-get install -y alsa-scarlett-gui \
  || echo "   note: alsa-scarlett-gui is not in your package sources; it is optional"

echo "== 2/3  REW (Room EQ Wizard)"
if [ -x "$HOME/REW/roomeqwizard" ] || command -v roomeqwizard >/dev/null 2>&1; then
  echo "   already installed"
else
  # newest Linux AMD64 installer linked on the REW home page; fall back to 5.31.3
  rel="$(curl -fsSL http://www.roomeqwizard.com/ 2>/dev/null \
        | grep -oE 'installers/REW_linux_AMD64_[0-9_]+\.sh' | head -1 || true)"
  url="http://www.roomeqwizard.com/${rel:-installers/REW_linux_AMD64_5_31_3.sh}"
  tmp="$(mktemp -d)"
  echo "   downloading $url"
  curl -fL --retry 2 -o "$tmp/rew_installer.sh" "$url"
  chmod +x "$tmp/rew_installer.sh"
  "$tmp/rew_installer.sh" -q -dir "$HOME/REW"          # unattended install4j installer
  rm -rf "$tmp"
  mkdir -p "$HOME/.local/bin" "$HOME/.local/share/applications"
  ln -sf "$HOME/REW/roomeqwizard" "$HOME/.local/bin/roomeqwizard"
  if ! ls "$HOME"/.local/share/applications/*[Rr][Ee][Ww]*.desktop >/dev/null 2>&1; then
    cat > "$HOME/.local/share/applications/rew.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=REW (Room EQ Wizard)
Exec=$HOME/REW/roomeqwizard
Icon=audio-card
Categories=AudioVideo;Audio;
EOF
  fi
fi

echo "== 3/3  Check"
[ -x "$HOME/REW/roomeqwizard" ] && echo "   REW:      $HOME/REW/roomeqwizard  (start: roomeqwizard, or REW in the menu)"
command -v audacity >/dev/null 2>&1 && echo "   Audacity: $(command -v audacity)"
command -v alsa-scarlett-gui >/dev/null 2>&1 && echo "   Focusrite panel: alsa-scarlett-gui"
echo "   Audio interfaces seen right now (plug the Scarlett in to see it):"
arecord -l 2>/dev/null | grep '^card' | sed 's/^/     /' || echo "     (none)"
