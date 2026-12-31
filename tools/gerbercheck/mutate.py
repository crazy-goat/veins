#!/usr/bin/env python3
"""Put four faults into copies of a good set of files. The check must find each of them.
usage: mutate.py <name.board.json> <name.routed.json> <gerber dir> <work dir>"""
import sys, os, re, json, shutil, glob
from check import check

def one(d, suf):
    return glob.glob(os.path.join(d, "*-" + suf))[0]

def edit(path, fn):
    s = open(path).read(); t = fn(s)
    assert t != s, "the fault changed nothing"
    open(path, "w").write(t)

def moved_drill(d, R):
    edit(one(d, "PTH.drl"), lambda s: re.sub(r"\nX([0-9.]+)Y", lambda m: f"\nX{float(m[1]) + 0.3:.6f}Y", s, count=1))

def missing_pad(d, R):
    edit(one(d, "F_Cu.gtl"), lambda s: re.sub(r"\nX\d+Y\d+D03\*", "", s, count=1))

def joined_nets(d, R):
    a = R["pads"][0]
    b = next(p for p in R["pads"] if p["net"] != a["net"] and p["side"] == a["side"])
    xy = lambda p: f"X{round(p['x'] * 1e6)}Y{round((R['height'] - p['y']) * 1e6)}"
    edit(one(d, "F_Cu.gtl"), lambda s: s.replace("M02*", f"%ADD999C,0.200000*%\nD999*\nG01*\n{xy(a)}D02*\n{xy(b)}D01*\nM02*"))

def inch(d, R):
    edit(one(d, "F_Cu.gtl"), lambda s: s.replace("%MOMM*%", "%MOIN*%"))

board, routed, gdir, work = sys.argv[1:5]
R = json.load(open(routed))
ok = True
base = {k for k, v in check(board, routed, gdir).items() if k != "_info" and v[0]}
for fault in (moved_drill, missing_pad, joined_nets, inch):
    d = os.path.join(work, fault.__name__)
    shutil.rmtree(d, ignore_errors=True); shutil.copytree(gdir, d)
    fault(d, R)
    res = check(board, routed, d)
    res.pop("_info", None)
    new = {k: v[0] for k, v in res.items() if v[0] and k not in base}
    ok &= bool(new)
    print(f"{'found ' if new else 'MISSED'} {fault.__name__}: {', '.join(new)} | {next(iter(new.values()))[0][:110] if new else ''}")
sys.exit(0 if ok else 1)
