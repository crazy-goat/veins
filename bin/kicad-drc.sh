#!/bin/sh
# Compare verify with the KiCad 9 DRC for one routed board.
#
# Usage:
#   VEINS_KICAD_HOST=user@host bin/kicad-drc.sh <original.kicad_pcb> <routed.json>
#
# Steps:
#   1. Export the routed board to a .kicad_pcb (kicad_out) and run verify.
#   2. Copy the board and its .kicad_pro (same base name, next to the original)
#      to the KiCad host, refill the zones with pcbnew, run kicad-cli DRC.
#   3. Remove the remote work directory and print a short summary.
#
# Environment:
#   VEINS_KICAD_HOST   ssh target of the machine with KiCad 9 (required)
#   VEINS_DRC_WORK     local scratch directory (default: ~/tmp/veins-parity/kicad-drc)
#   BLOOD              blood compiler (default: ~/.blood/bin/blood)
# The summary counts an error once per pair of items, with tracks by net.
# Exit status: 0 when the check ran, 1 when a step failed. The summary holds the findings.
set -eu

if [ $# -ne 2 ]; then
    echo "usage: VEINS_KICAD_HOST=user@host bin/kicad-drc.sh <original.kicad_pcb> <routed.json>" >&2
    exit 2
fi
HOST="${VEINS_KICAD_HOST:-}"
if [ -z "$HOST" ]; then
    echo "kicad-drc: set VEINS_KICAD_HOST to the ssh target of the KiCad machine" >&2
    exit 2
fi

ROOT=$(cd "$(dirname "$0")/.." && pwd)
BLOOD="${BLOOD:-$HOME/.blood/bin/blood}"
ORIG=$1
ROUTED=$2
case "$ORIG" in
    *.kicad_pcb) ;;
    *) echo "kicad-drc: the first argument must be a .kicad_pcb file" >&2; exit 2 ;;
esac
if [ ! -f "$ORIG" ] || [ ! -f "$ROUTED" ]; then
    echo "kicad-drc: missing input file" >&2
    exit 2
fi
ORIG_DIR=$(cd "$(dirname "$ORIG")" && pwd)
BASE=$(basename "$ORIG" .kicad_pcb)
PRO="$ORIG_DIR/$BASE.kicad_pro"
if [ ! -f "$PRO" ]; then
    echo "kicad-drc: no $PRO next to the original board" >&2
    exit 2
fi

NAME=$(basename "$ROUTED" .json)
WORK="${VEINS_DRC_WORK:-$HOME/tmp/veins-parity/kicad-drc}/$NAME"
mkdir -p "$WORK"
cd "$ROOT"

# 1. Export and verify.
"$BLOOD" run --release kicad_out.main -- "$ORIG" "$ROUTED" "$WORK/$NAME.kicad_pcb" >"$WORK/export.log"
cp "$PRO" "$WORK/$NAME.kicad_pro"
VERIFY_STATUS=0
"$BLOOD" run --release verify.main -- "$ROUTED" >"$WORK/verify.json" 2>"$WORK/verify.err" || VERIFY_STATUS=$?
if [ ! -s "$WORK/verify.json" ]; then
    echo "kicad-drc: verify printed no report" >&2
    cat "$WORK/verify.err" >&2
    exit 1
fi

# 2. Refill zones and run the KiCad DRC on the remote host.
REMOTE="tmp/veins-run/parity/$NAME.$$"
ssh -o BatchMode=yes "$HOST" "mkdir -p ~/$REMOTE"
scp -q "$WORK/$NAME.kicad_pcb" "$WORK/$NAME.kicad_pro" "$HOST:$REMOTE/"
DRC_STATUS=0
ssh -o BatchMode=yes "$HOST" "cd ~/$REMOTE && python3 -I -c 'import pcbnew; p=\"$NAME.kicad_pcb\"; b=pcbnew.LoadBoard(p); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(p)' && kicad-cli pcb drc --format json --severity-all -o drc.json $NAME.kicad_pcb >/dev/null 2>&1; test -s drc.json" || DRC_STATUS=$?
scp -q "$HOST:$REMOTE/drc.json" "$WORK/kicad-drc.json" || DRC_STATUS=1
ssh -o BatchMode=yes "$HOST" "rm -rf ~/$REMOTE" || true
if [ "$DRC_STATUS" -ne 0 ]; then
    echo "kicad-drc: the KiCad step failed (status $DRC_STATUS)" >&2
    exit 1
fi

# 3. Summary.
VERIFY_OK=$(grep -o '"ok":[a-z]*' "$WORK/verify.json" | head -n 1 | cut -d: -f2)
VERIFY_RULES=$(grep -o '"rule":"[a-z_]*"' "$WORK/verify.json" | sort | uniq -c | awk '{ sub(/"rule":"/, "", $2); sub(/"/, "", $2); printf "%s %s, ", $2, $1 }')
# One line per error: type, then its items. A track, arc or via counts as its
# net, so many segments of one net near one pad are one finding.
KICAD_ERRORS=$(awk '
    /^        \{/ { t = ""; s = ""; n = 0 }
    /^                    "description":/ {
        d = $0
        sub(/^ *"description": "/, "", d)
        sub(/",?$/, "", d)
        if (d ~ /^(Track|Arc|Via|Blind|Micro)[^[]*\[/) {
            sub(/^[^[]*\[/, "", d)
            sub(/\].*/, "", d)
            d = "net " d
        }
        item[++n] = d
    }
    /^            "type":/ { t = $2; gsub(/[",]/, "", t) }
    /^            "severity":/ { s = $2; gsub(/[",]/, "", s) }
    /^        \}/ {
        if (s != "error") next
        for (i = 2; i <= n; i++)
            for (j = i; j > 1 && item[j] < item[j - 1]; j--) { x = item[j]; item[j] = item[j - 1]; item[j - 1] = x }
        key = t
        for (i = 1; i <= n; i++) key = key "\t" item[i]
        print key
    }
' "$WORK/kicad-drc.json" | sort -u | cut -f1 | uniq -c | awk '{ printf "%s %s, ", $2, $1 }')
KICAD_VERSION=$(grep -o '"kicad_version": "[^"]*"' "$WORK/kicad-drc.json" | head -n 1 | cut -d'"' -f4)
echo "kicad-drc: $NAME"
echo "  verify ok=$VERIFY_OK (exit $VERIFY_STATUS): ${VERIFY_RULES:-no violations}"
echo "  KiCad $KICAD_VERSION errors (pairs of items; tracks and vias by net): ${KICAD_ERRORS:-none}"
echo "  details: $WORK/verify.json  $WORK/kicad-drc.json"
