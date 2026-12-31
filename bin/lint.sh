#!/usr/bin/env bash
# Run all static checks. --fix applies the fixes of `blood lint` first.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
export PATH="$HOME/.blood/bin:$PATH"
failed=()

step() {
    local name="$1"; shift
    echo "==> $name"
    "$@" || failed+=("$name")
}

[ "${1:-}" = "--fix" ] && blood lint --fix

step "blood check" blood check
step "blood lint" blood lint
step "shellcheck" shellcheck bin/veins bin/bench bin/*.sh
# Only a syntax check for Python: ruff is a follow-up task.
step "python syntax" python3 -c 'import ast, pathlib; [ast.parse(p.read_text(), str(p)) for p in pathlib.Path("tools").rglob("*.py")]'

if [ "${#failed[@]}" -gt 0 ]; then
    echo "lint failed: ${failed[*]}" >&2
    exit 1
fi
