#!/usr/bin/env bash
# May this version go out? Only when its last candidate passed the end to end
# tests, and nothing but the texts of the release changed after it.
# The release workflow publishes a candidate only after its tests: so a
# candidate with a GitHub release is a candidate that passed.
# Usage: bin/release-gate.sh vX.Y.Z   (needs gh and the tags)
set -euo pipefail
tag=${1:?usage: bin/release-gate.sh vX.Y.Z}
case "$tag" in *-*) echo "release-gate: $tag is a candidate, nothing to ask"; exit 0 ;; esac
last=$(git tag --list "$tag-rc.*" | grep -E -- '-rc\.[0-9]+$' | sort -t. -k4,4n | tail -n 1 || true)
if [ -z "$last" ]; then
    echo "release-gate: $tag has no candidate. Tag $tag-rc.1 first, see docs/release-workflow.md" >&2
    exit 1
fi
if ! gh release view "$last" --json tagName >/dev/null 2>&1; then
    echo "release-gate: $last is not published: its tests failed or still run. Repair, then tag the next candidate" >&2
    exit 1
fi
changed=$(git diff --name-only "$last" "$tag" -- . ':!CHANGELOG.md' ':!README.md' ':!docs' ':!pkg/mcp/version.blood')
if [ -n "$changed" ]; then
    echo "release-gate: these files changed after $last, which nobody tested. Tag the next candidate:" >&2
    echo "$changed" >&2
    exit 1
fi
echo "release-gate: $last passed, and $tag is the same program"
