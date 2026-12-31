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
if [ "$(uname -s)" = Darwin ]; then programs="$programs desktop.main:veins-desktop"; fi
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
