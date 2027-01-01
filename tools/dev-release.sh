#!/bin/sh
# Publishes one dev build as a prerelease and keeps the last 10 dev builds.
# Needs gh with GH_TOKEN. Environment: TAG (vX.Y.Z-dev.N), SHA (full commit), DIST.
set -eu
: "${TAG:?}" "${SHA:?}"
DIST=${DIST:-dist}
KEEP=10
DEV='^v[0-9]+\.[0-9]+\.[0-9]+-dev\.[0-9]+$'
printf '%s\n' "$TAG" | grep -Eq "$DEV" || { echo "dev-release: $TAG is not a dev tag" >&2; exit 2; }
[ -f "$DIST/veins_linux_amd64.tar.gz" ] || { echo "dev-release: no Linux archive; nothing published" >&2; exit 1; }
(cd "$DIST" && if command -v sha256sum >/dev/null; then sha256sum veins_*.tar.gz; else shasum -a 256 veins_*.tar.gz; fi > checksums.txt)
notes="$DIST/notes.md"
# The "~" lines are for the reader to paste.
# shellcheck disable=SC2088
{
    echo "Automatic build of main, commit $SHA. It can have faults."
    echo
    echo "Linux (x86_64), commands only:"
    echo
    echo '```sh'
    echo "tar xzf veins_linux_amd64.tar.gz"
    echo "mkdir -p ~/.local/bin && cp --remove-destination veins_linux_amd64/bin/* ~/.local/bin/"
    echo "~/.local/bin/veins version"
    echo '```'
    echo
    echo "On a Mac, build it from the source: see README.md."
} > "$notes"
gh release create "$TAG" --target "$SHA" --title "$TAG" --notes-file "$notes" --prerelease --latest=false \
    "$DIST"/veins_*.tar.gz "$DIST/checksums.txt"
# Older dev builds only: a prerelease whose tag is exactly a dev tag.
gh release list --limit 200 --json tagName,isPrerelease --jq '.[] | select(.isPrerelease) | .tagName' |
    { grep -E "$DEV" || true; } | sort -t. -k4,4nr | tail -n +$((KEEP + 1)) |
    while read -r old; do
        gh release delete "$old" --yes --cleanup-tag
    done
