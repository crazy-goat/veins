#!/bin/sh
# Builds one program with its version and commit: tools/build.sh <entry> <out>
# VEINS_VERSION: the published version ("v" in front is taken away); empty: a local build.
# VEINS_COMMIT: default the commit of this checkout.
set -eu
[ $# -eq 2 ] || { echo "usage: tools/build.sh <entry> <out>" >&2; exit 2; }
case "$2" in /*) out=$2 ;; *) out=$PWD/$2 ;; esac
cd "$(dirname "$0")/.."
PATH="$HOME/.blood/bin:$PATH"
file=pkg/mcp/version.blood
version=${VEINS_VERSION:-}
version=${version#v}
commit=${VEINS_COMMIT:-$(git rev-parse --short HEAD 2>/dev/null || true)}
commit=$(printf %.7s "$commit")
case "$version$commit" in *[!A-Za-z0-9.+-]*) echo "build: bad version or commit" >&2; exit 2 ;; esac
# The old file comes back with its old time, so nothing looks changed.
cp -p "$file" "$file.orig"
trap 'mv -f "$file.orig" "$file"' EXIT
trap 'exit 130' HUP INT TERM
sed -e "s/^pub const BUILD_VERSION: str = .*/pub const BUILD_VERSION: str = \"$version\"/" \
    -e "s/^pub const BUILD_COMMIT: str = .*/pub const BUILD_COMMIT: str = \"$commit\"/" "$file.orig" > "$file"
blood build --release "$1" -o "$out"
