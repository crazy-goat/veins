#!/bin/sh
# Builds Veins from this checkout and puts it into ~/.local/bin: veins,
# veins-mcp and, on macOS, the window (veins-desktop). No sudo. Run it again
# after `git pull` to update.
set -eu
cd "$(dirname "$0")/.."
PATH="$HOME/.blood/bin:$PATH"
command -v blood >/dev/null || {
    echo "install: the Blood compiler is missing. Install it with:" >&2
    echo "  curl -fsSL https://raw.githubusercontent.com/anomalyco/blood/v0.0.25/tools/install/install.sh | sh -s -- --version 0.0.25" >&2
    exit 1
}
programs="veins.main:veins mcp.main:veins-mcp"
window="sudo apt-get install clang-19 libwayland-dev libfreetype-dev libharfbuzz-dev libfontconfig-dev libxkbcommon-dev libxcb1-dev libxcb-randr0-dev && sudo tools/wgpu.sh /usr/local"
if [ "$(uname -s)" = Darwin ]; then
    programs="$programs desktop.main:veins-desktop"
elif [ -e /usr/local/include/webgpu/webgpu.h ] && [ -e /usr/include/wayland-client.h ] && [ -e /usr/include/xcb/xcb.h ]; then
    programs="$programs desktop.main:veins-desktop"
    # The drawing code of the window needs #embed: clang 19 or newer.
    if command -v clang-19 >/dev/null; then export BLOOD_CC="${BLOOD_CC:-clang-19}" BLOOD_RELEASE_CC="${BLOOD_RELEASE_CC:-clang-19}"; fi
else
    echo "install: the window is left out, its libraries are missing. For the window run, then this script again:"
    echo "  $window"
fi
dest="$HOME/.local/bin"
mkdir -p out/install "$dest"
echo "install: fetching the Blood packages"
blood pkg fetch >out/install/fetch.log 2>&1 || { cat out/install/fetch.log >&2; exit 1; }
# Build all first: a failed build leaves the installed version as it is.
for p in $programs; do
    echo "install: building ${p##*:} (some minutes)"
    tools/build.sh "${p%%:*}" "out/install/${p##*:}" >"out/install/${p##*:}.log" 2>&1 || {
        cat "out/install/${p##*:}.log" >&2
        exit 1
    }
done
# A new file, then a rename: a running program keeps its old file.
for p in $programs; do
    cp "out/install/${p##*:}" "$dest/.${p##*:}.new"
    mv -f "$dest/.${p##*:}.new" "$dest/${p##*:}"
done
echo "install: done: $("$dest/veins" version), in $dest"
case ":$PATH:" in
    *":$dest:"*) ;;
    *) echo "install: add this line to your shell profile: export PATH=\"\$HOME/.local/bin:\$PATH\"" ;;
esac
