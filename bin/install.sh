#!/bin/sh
# Builds Veins from this checkout and puts it into ~/.local/bin: veins,
# veins-mcp and the window (veins-desktop). No sudo. Run it again after
# `git pull` to update. On Linux the window needs some packages and
# wgpu-native, see README.md; without them only the commands are built.
set -eu
cd "$(dirname "$0")/.."
PATH="$HOME/.blood/bin:$PATH"
# A new Mac has no C compiler and no git until the Apple tools are there.
if [ "$(uname -s)" = Darwin ] && ! xcode-select -p >/dev/null 2>&1; then
    echo "install: the Apple command line tools are missing. Install them with:" >&2
    echo "  xcode-select --install" >&2
    echo "Then run bin/install.sh again." >&2
    exit 1
fi
command -v blood >/dev/null || {
    echo "install: the Blood compiler is missing. Install it with:" >&2
    echo "  curl -fsSL https://raw.githubusercontent.com/anomalyco/blood/v0.0.25/tools/install/install.sh | sh -s -- --version 0.0.25" >&2
    exit 1
}
programs="veins.main:veins mcp.main:veins-mcp"
window="$programs desktop.main:veins-desktop"
missing=""
if [ "$(uname -s)" = Darwin ]; then
    programs=$window
else
    for lib in wayland-client xcb xcb-randr xkbcommon freetype2 harfbuzz fontconfig; do
        pkg-config --exists "$lib" 2>/dev/null || missing="$missing $lib"
    done
    wgpu=${WGPU_NATIVE:-$HOME/.local/wgpu-native}
    if [ -n "${BLOOD_CC:-}" ] || [ -f /usr/local/include/webgpu/webgpu.h ]; then
        : # The person has a compiler for it, or it is in the system.
    elif [ -f "$wgpu/include/webgpu/webgpu.h" ] && [ -f "$wgpu/lib/libwgpu_native.so" ]; then
        # Blood reads the headers beside its C compiler only: <dir>/bin and
        # <dir>/include. Thus the compiler is a small script in this directory.
        mkdir -p "$wgpu/bin"
        cat >"$wgpu/bin/wgpu-clang" <<'C'
#!/bin/sh
prefix=$(dirname "$(dirname "$(readlink -f "$0")")")
exec clang -DUI_LINUX_HAS_WGPU=1 -I"$prefix/include" -L"$prefix/lib" -Wl,-rpath,"$prefix/lib" "$@"
C
        chmod +x "$wgpu/bin/wgpu-clang"
        BLOOD_CC="$wgpu/bin/wgpu-clang"
        export BLOOD_CC
    else
        missing="$missing wgpu-native"
    fi
    [ -n "$missing" ] || programs=$window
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
if [ -n "$missing" ]; then
    echo "install: no window, these are missing:$missing. See \"On Linux\" in README.md"
elif [ "$(uname -s)" = Linux ]; then
    tools/linux-menu.sh
fi
echo "install: done: $("$dest/veins" version), in $dest"
case ":$PATH:" in
    *":$dest:"*) ;;
    *) echo "install: add this line to your shell profile: export PATH=\"\$HOME/.local/bin:\$PATH\"" ;;
esac
