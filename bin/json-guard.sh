#!/usr/bin/env bash
# Refusals of each command with --json, in an empty HOME: stdout is one JSON
# value. Also the refusal of a route in a read-only folder. And each command
# once with a waiting note of the person: one JSON value, and the note is read
# only when stdout holds its words. A board without the library hears of it
# only for a missing part. Last: with the kicad source off and no
# libraries, no search answer names "parts fetch".
# Usage: bin/json-guard.sh [veins program]   (default: bin/veins)
set -uo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
bin=${1:-$root/bin/veins}
case "$bin" in /*) ;; *) bin=$PWD/$bin ;; esac
# Build before HOME changes: the compiler is in the home of the person.
"$bin" version >/dev/null 2>&1 || { echo "json-guard: $bin does not run" >&2; exit 1; }
work="$HOME/tmp/veins-json-guard-$$"
mkdir -p "$work/home" "$work/ro"
trap 'chmod -R u+w "$work"; rm -rf "$work"' EXIT
export BLOOD="${BLOOD:-$HOME/.blood/bin/blood}" HOME="$work/home" VEINS_NO_OPEN=1
cd "$work" || exit 1
failed=0
refused() {
    local out code
    out=$("$bin" "$@" --json 2>/dev/null)
    code=$?
    if [ "$code" = 0 ] || ! printf '%s' "$out" | python3 -I -c 'import json,sys; json.load(sys.stdin)' 2>/dev/null; then
        echo "json-guard: veins $* --json: exit $code, stdout: ${out:0:200}" >&2
        failed=1
    fi
}
for c in check test place route finish bend optimize export stop clear history; do
    refused "$c" no-such.board.json
done
refused probe no-such.board.json J1.1 J1.2
refused lock no-such.board.json GND
refused unlock no-such.board.json GND
# Without the library: 0 when the built-in parts answer each need.
"$bin" parts find "resistor 330" --json 2>/dev/null | python3 -I -c 'import json,sys; json.load(sys.stdin)' 2>/dev/null || { echo "json-guard: veins parts find with a built-in part --json: exit or JSON" >&2; failed=1; }
refused parts find "resistor 330" "xyzzy qqq"
refused parts find ""
refused parts pins NE555

printf '{"name":"t","width":30,"height":20,"parts":[{"ref":"R1","type":"R-7.62","x":8,"y":6},{"ref":"R2","type":"R-7.62","x":8,"y":14}],"nets":[{"name":"A","pins":["R1.1","R2.1"]},{"name":"B","pins":["R1.2","R2.2"]}]}' >t.board.json
"$bin" try t.board.json --json 2>/dev/null | python3 -I -c 'import json,sys; json.load(sys.stdin)' 2>/dev/null || { echo "json-guard: veins try --json: stdout is not one JSON value" >&2; failed=1; }

refused try t.board.json '[{"ref":"R1","dx":-2}]'

printf '{"name":"r","width":30,"height":20,"parts":[{"ref":"R1","type":"R-7.62","x":8,"y":6},{"ref":"R2","type":"R-7.62","x":8,"y":14}],"nets":[{"name":"A","pins":["R1.1","R2.1"]},{"name":"B","pins":["R1.2","R2.2"]}]}' >ro/r.board.json
chmod a-w ro
# root can write anywhere: nothing to see then.
if [ "$(id -u)" != 0 ]; then
    refused route ro/r.board.json
    said=$("$bin" route ro/r.board.json 2>&1)
    case "$said" in
        *"cannot write in the folder of the board"*) ;;
        *) echo "json-guard: a route in a read-only folder says: ${said:0:200}" >&2; failed=1 ;;
    esac
fi
# The commands that must show the note, then some that must leave it waiting.
printf 'board{name="n",width=30,height=20}\npart("R1","R-7.62",{x=8,y=6})\npart("R2","R-7.62",{x=8,y=14})\nnet("A",{"R1.1","R2.1"})\nnet("B",{"R1.2","R2.2"})\n' >n.lua
noted() {
    local want=$1 out state=waits shown=no
    shift
    cp t.board.json n.board.json
    rm -f n.routed.json
    printf '{"notes":[{"id":1,"time":0,"block":"","text":"NOTE-WORDS","read":false,"answer":""}]}' >n.notes.json
    out=$("$bin" "$@" --json 2>/dev/null)
    printf '%s' "$out" | python3 -I -c 'import json,sys; json.load(sys.stdin)' 2>/dev/null || { echo "json-guard: veins $* --json with a note: stdout: ${out:0:200}" >&2; failed=1; }
    case "$out" in *NOTE-WORDS*) shown=yes ;; esac
    grep -q '"read":true' n.notes.json && state="read"
    case "$want $shown $state" in
        "show yes read" | "wait no waits") ;;
        *) echo "json-guard: veins $* --json with a note: shown $shown, note $state, expected to $want" >&2; failed=1 ;;
    esac
}
for c in check route finish bend optimize show place; do
    noted show "$c" n.board.json
done
noted show build n.lua --out n.board.json
for c in test export clear stop history review manual try; do
    noted wait "$c" n.board.json
done
noted wait probe n.board.json R1.1 R2.1
noted wait lock n.board.json A
noted wait unlock n.board.json A
noted wait parts buy n.board.json
# A shown note without an answer comes again; with an answer it does not.
noted show check n.board.json
case "$("$bin" check n.board.json 2>/dev/null)" in *"veins answer n.board.json 1"*) ;; *) echo "json-guard: a note without an answer is not named again" >&2; failed=1 ;; esac
refused answer n.board.json 9 words
refused answer n.board.json 1 ""
refused answer no-such.board.json 1 words
"$bin" answer n.board.json 1 "done" --json | python3 -I -c 'import json,sys; assert json.load(sys.stdin)["answered"]' || { echo "json-guard: veins answer --json failed" >&2; failed=1; }
case "$("$bin" check n.board.json 2>/dev/null)" in *NOTE-WORDS*) echo "json-guard: an answered note is named again" >&2; failed=1 ;; esac
echo 'junk(' >bad.lua
refused build bad.lua
refused build no-such.lua
refused build
# Without the library: a board with all its parts in parts/ hears nothing of
# it; a part that is missing is named, with the way to get it (issue 167).
cp -R "$root/examples/clock" all
cp -R "$root/examples/clock" lost
rm lost/parts/lib.Crystal.part.json
for c in check export; do
    said=$("$bin" "$c" all/clock.board.json 2>&1)
    case "$said" in
        *"part library"*) echo "json-guard: $c, all parts there: speaks of the library: ${said:0:200}" >&2; failed=1 ;;
    esac
    said=$("$bin" "$c" lost/clock.board.json 2>&1)
    case "$said" in
        *"part Y1 (lib:Crystal). The part library"*"veins parts fetch"*) ;;
        *) echo "json-guard: $c, a part missing: does not name it: ${said:0:200}" >&2; failed=1 ;;
    esac
done
# The source off and no libraries: a download is refused, so no answer of the
# search asks for it; it names the command that switches the source on.
"$bin" providers off kicad >/dev/null 2>&1
off() {
    local out=$1
    shift
    case "$out" in
        *"parts fetch"*) echo "json-guard: source off, $*: names parts fetch" >&2; failed=1 ;;
        *"veins providers on kicad"*) ;;
        *) echo "json-guard: source off, $*: does not say how to switch it on: ${out:0:200}" >&2; failed=1 ;;
    esac
}
off "$("$bin" parts find "battery holder" 2>&1)" "parts find"
off "$("$bin" parts find "battery holder" "coin cell" --json 2>&1)" "parts find --json"
off "$("$bin" parts find "battery holder" --all 2>&1)" "parts find --all"
off "$("$bin" parts pins "battery holder" 2>&1)" "parts pins"
for c in '"words":"battery holder"' '"needs":["battery holder","coin cell"]' '"words":"battery","all":true'; do
    # A file, not a pipe in "$(...)": bash 3.2 expands the braces there.
    {
        echo '{"jsonrpc":"2.0","id":0,"method":"initialize","params":{}}'
        printf '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"part_search","arguments":{%s}}}\n' "$c"
    } >mcp.in
    said=$("$bin" mcp <mcp.in 2>&1)
    off "$said" "MCP part_search $c"
done
# The source off: a request for a download is refused, and nothing is written.
{
    echo '{"jsonrpc":"2.0","id":0,"method":"initialize","params":{}}'
    echo '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"library_request","arguments":{"name":"all-footprints"}}}'
} >mcp.in
said=$("$bin" mcp <mcp.in 2>&1)
off "$said" "MCP library_request"
case "$said" in *'"isError":true'*) ;; *) echo "json-guard: source off, library_request is accepted" >&2; failed=1 ;; esac
# The source off: no KiCad part is offered, also when its file is here.
no_kicad() {
    local said
    said=$("$bin" parts find "3mm led" "coin cell" 2>&1)
    case "$said" in
        *'"from": "kicad:'* | *'"from": "lib:'*) echo "json-guard: source off, $1: a KiCad part is offered: ${said:0:300}" >&2; failed=1 ;;
    esac
    case "$("$bin" parts find "cr2032" 2>&1)" in
        *"ready module"*) echo "json-guard: source off, $1: a battery holder is called a module" >&2; failed=1 ;;
    esac
}
no_kicad "no library"
leds="$work/libs/LED_THT.pretty"
mkdir -p "$leds"
echo '(footprint "LED_D3.0mm" (fp_rect (start -2 -2) (end 4 2) (layer "F.CrtYd")) (pad "1" thru_hole rect (at 0 0) (size 1.8 1.8) (drill 0.9)) (pad "2" thru_hole circle (at 2.54 0) (size 1.8 1.8) (drill 0.9)))' >"$leds/LED_D3.0mm.kicad_mod"
VEINS_LIBRARIES="$work/libs" no_kicad "with a library"
# The source on, no library: the pins of a KiCad part are not known yet.
"$bin" providers on kicad >/dev/null 2>&1
said=$("$bin" parts find "3mm led" "coin cell" 2>&1)
case "$said" in
    *" 0 pins"*) echo "json-guard: no library: says 0 pins" >&2; failed=1 ;;
    *"pins: not known yet; to get them: veins parts fetch"*) ;;
    *) echo "json-guard: no library: does not say how to get the pins: ${said:0:300}" >&2; failed=1 ;;
esac

[ "$failed" = 0 ] && echo "json-guard: ok"
exit "$failed"
