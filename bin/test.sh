#!/usr/bin/env bash
# The full test run of a merge. The tests that route a whole board through the
# MCP need about 30 s alone and more on a busy computer: they get 120 s, so
# that a timeout is a real sign. Other tests keep the default limit.
# Usage: bin/test.sh [arguments of `blood test`]
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
export PATH="$HOME/.blood/bin:$PATH"
# The tests have their own registry, tabs, theme and projects (mcp.user_home);
# a run of this script starts with an empty set.
rm -rf "$HOME/tmp/veins-test-run"
slow=(
    "mcp.a change sends the design back: the rows of the table"
    "mcp.a robot that only follows next reaches ALL DONE"
    "mcp.the robot also repairs three planted faults"
    "mcp.schematic to factory files without an approval, also with an old one; open pins stop"
)
args=()
for t in "${slow[@]}"; do
    args+=("--timeout=$t=120")
done
blood test "${args[@]}" "$@"
