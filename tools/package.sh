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
cp -R rules skills LICENSE NOTICE.md README.md "out/$root/"
tar czf "dist/$root.tar.gz" -C out "$root"
echo "made dist/$root.tar.gz"
