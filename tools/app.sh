#!/bin/sh
# Makes out/Veins.app from the built programs. Installs nothing.
# Needs rsvg-convert and iconutil.
set -eu
cd "$(dirname "$0")/.."
PATH="$HOME/.blood/bin:$PATH"
app=out/Veins.app/Contents
mkdir -p "$app/MacOS" "$app/Resources" "$app/rules" out/veins.iconset
tools/build.sh desktop.main "$app/MacOS/veins-desktop"
tools/build.sh veins.main "$app/MacOS/veins"
cp rules/*.json "$app/rules/"
for s in 16 32 128 256 512; do
    d=$((s * 2))
    one=assets/icon.svg; two=assets/icon.svg
    [ "$s" -le 32 ] && one=assets/icon-small.svg
    [ "$d" -le 32 ] && two=assets/icon-small.svg
    rsvg-convert -w "$s" -h "$s" "$one" -o "out/veins.iconset/icon_${s}x${s}.png"
    rsvg-convert -w "$d" -h "$d" "$two" -o "out/veins.iconset/icon_${s}x${s}@2x.png"
done
iconutil -c icns out/veins.iconset -o "$app/Resources/veins.icns"
cat > "$app/Info.plist" <<'P'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleName</key><string>Veins</string>
<key>CFBundleIdentifier</key><string>io.github.crazy-goat.veins</string>
<key>CFBundleExecutable</key><string>veins-desktop</string>
<key>CFBundleIconFile</key><string>veins</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>NSHighResolutionCapable</key><true/>
<key>NSDocumentsFolderUsageDescription</key><string>Veins keeps your projects in Documents/Veins.</string>
</dict></plist>
P
# Ad-hoc: no Apple identity, but the bundle is whole and signed.
codesign --force --deep --sign - out/Veins.app
echo "made out/Veins.app"
