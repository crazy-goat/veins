#!/usr/bin/env bash
# The full test run of a merge. The tests that route a whole board through the
# MCP need about 30 s alone and more on a busy computer: they get 120 s, so
# that a timeout is a real sign. Other tests keep the default limit.
# Usage: bin/test.sh [arguments of `blood test`]
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
export PATH="$HOME/.blood/bin:$PATH"
# Each work tree has its own registry, tabs, theme and projects for its tests
# (mcp.user_home). Only old files go: a test run of another tree can be active.
find "$HOME/tmp/veins-test-run" -type f -mmin +30 -delete 2>/dev/null
# A test that fails leaves its folder. Only folders of our pattern go
# (name-<process number>), and only when that process does not live.
for d in "$HOME/tmp/veins-tests"/*; do
    if [ ! -d "$d" ] || [ -L "$d" ]; then continue; fi
    [[ ${d##*/} =~ ^[a-z][a-z0-9]*(-[a-z0-9]+)*-([0-9]+)$ ]] || continue
    ps -p "${BASH_REMATCH[2]}" >/dev/null 2>&1 || rm -rf "$d"
done
slow=(
    "mcp.a change sends the design back: the rows of the table"
    "mcp.a robot that only follows next reaches ALL DONE"
    "mcp.the robot also repairs three planted faults"
    "mcp.each call of the lamp example and of the first help page is right and runs"
    "mcp.each call of the help topics, the first third, is right and runs"
    "mcp.each call of the help topics, the second third, is right and runs"
    "mcp.each call of the help topics, the last third, is right and runs"
    "mcp.schematic to factory files without an approval, also with an old one; open pins stop"
    "mcp.the smallest board is much smaller than a large wish, all pins connect, and it is the same twice"
)
# `blood test` refuses a timeout for a test that is not selected: with packages
# on the command line, only a run with mcp gets them.
packages=0
mcp=0
for a in "$@"; do
    case "$a" in
        -*) ;;
        mcp|*pkg/mcp|*pkg/mcp/) packages=1; mcp=1 ;;
        *) packages=1 ;;
    esac
done
args=()
if [ "$packages" = 0 ] || [ "$mcp" = 1 ]; then
    for t in "${slow[@]}"; do
        args+=("--timeout=$t=120")
    done
fi
blood test ${args[@]+"${args[@]}"} "$@"
code=$?
# The --json refusals and the read-only folder, with the built program.
if [ "$packages" = 0 ] || [ "$mcp" = 1 ]; then
    bin/json-guard.sh || code=1
fi
exit "$code"
