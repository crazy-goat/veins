#!/usr/bin/env bash
# Called by bin/worktree.sh. Blood needs no dependency install: check that it is there.
set -euo pipefail
cd "$(dirname "$0")/.."
"$HOME/.blood/bin/blood" pkg fetch
