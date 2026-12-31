#!/bin/sh
# Puts wgpu-native, which the window on Linux draws with, into <prefix>:
# tools/wgpu.sh <prefix>   (include/webgpu, lib, share/wgpu-native)
# The version and the checksum are fixed here.
set -eu
prefix=${1:?usage: tools/wgpu.sh <prefix>}
version=v29.0.1.1
sum=95a4d90c071005a98d03eab348beaa6b07e16eb00d1dcdb9f8348f75eb97ec5a
work=$(mktemp -d "${RUNNER_TEMP:-$HOME}/wgpu.XXXXXX")
trap 'rm -rf "$work"' EXIT
curl -fsSL -o "$work/wgpu.zip" "https://github.com/gfx-rs/wgpu-native/releases/download/$version/wgpu-linux-x86_64-release.zip"
echo "$sum  $work/wgpu.zip" | sha256sum -c -
unzip -q "$work/wgpu.zip" -d "$work/out"
install -d "$prefix/include/webgpu" "$prefix/lib" "$prefix/share/wgpu-native"
install -m 644 "$work"/out/include/webgpu/*.h "$prefix/include/webgpu/"
install -m 755 "$work/out/lib/libwgpu_native.so" "$prefix/lib/"
for l in MIT APACHE; do
    curl -fsSL -o "$prefix/share/wgpu-native/LICENSE.$l" "https://raw.githubusercontent.com/gfx-rs/wgpu-native/$version/LICENSE.$l"
done
echo "$version" > "$prefix/share/wgpu-native/VERSION"
