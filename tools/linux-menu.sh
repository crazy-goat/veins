#!/bin/sh
# Puts Veins with its icon into the menu of a Linux desktop. The Dock also
# takes the icon of the open window from here. Only for this user, no sudo.
# Needs ~/.local/bin/veins-desktop.
set -eu
cd "$(dirname "$0")/.."
program="$HOME/.local/bin/veins-desktop"
[ -x "$program" ] || { echo "linux-menu: $program is missing; build the window first" >&2; exit 1; }
data="${XDG_DATA_HOME:-$HOME/.local/share}"
mkdir -p "$data/applications" "$data/icons/hicolor/scalable/apps"
cp assets/icon.svg "$data/icons/hicolor/scalable/apps/veins-desktop.svg"
# An old cache hides a new icon. Without the tool, the new time of the
# directory makes the cache invalid.
if [ -f "$data/icons/hicolor/icon-theme.cache" ] && command -v gtk-update-icon-cache >/dev/null; then
    gtk-update-icon-cache -q -f -t "$data/icons/hicolor" || true
fi
touch "$data/icons/hicolor"
# The file name and StartupWMClass are the class of the window.
cat > "$data/applications/veins-desktop.desktop" <<D
[Desktop Entry]
Type=Application
Name=Veins
Comment=Two-layer circuit boards from plain words
Exec="$program" "$HOME" --front
Icon=veins-desktop
Terminal=false
Categories=Development;Electronics;
StartupWMClass=veins-desktop
D
command -v update-desktop-database >/dev/null && update-desktop-database "$data/applications" || true
echo "linux-menu: done: $data/applications/veins-desktop.desktop"
