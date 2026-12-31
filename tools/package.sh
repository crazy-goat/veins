#!/bin/sh
# Makes dist/veins_<name>.tar.gz: tools/package.sh linux_amd64
# The environment of tools/build.sh sets the version and the commit.
set -eu
cd "$(dirname "$0")/.."
name=${1:?usage: tools/package.sh linux_amd64}
root="veins_$name"
rm -rf "out/$root"
mkdir -p "out/$root/bin" dist
tools/build.sh veins.main "out/$root/bin/veins"
tools/build.sh mcp.main "out/$root/bin/veins-mcp"
# The window: it needs wgpu-native (tools/wgpu.sh), which goes beside it.
wgpu=${WGPU_PREFIX:-/usr/local}
tools/build.sh desktop.main "out/$root/bin/veins-desktop"
# Without the headers of a library the build leaves it out and there is no window.
needed=$(readelf -d "out/$root/bin/veins-desktop")
for lib in libwgpu_native libwayland-client libxkbcommon libxcb libharfbuzz libfreetype libfontconfig; do
    echo "$needed" | grep -q "NEEDED.*$lib" || { echo "package: veins-desktop does not link $lib" >&2; exit 1; }
done
patchelf --set-rpath '$ORIGIN' "out/$root/bin/veins-desktop"
cp "$wgpu/lib/libwgpu_native.so" "out/$root/bin/"
# The menu entry: tools/linux-menu.sh in the unpacked archive.
if [ -f tools/linux-menu.sh ]; then
    mkdir -p "out/$root/tools" "out/$root/assets"
    cp tools/linux-menu.sh "out/$root/tools/"
    cp assets/icon.svg "out/$root/assets/"
fi
for l in MIT APACHE; do cp "$wgpu/share/wgpu-native/LICENSE.$l" "out/$root/LICENSE-wgpu-native.$l"; done
cp -R rules skills LICENSE NOTICE.md README.md "out/$root/"
tar czf "dist/$root.tar.gz" -C out "$root"
echo "made dist/$root.tar.gz"
