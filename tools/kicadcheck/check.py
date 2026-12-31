#!/usr/bin/env python3
"""Make a KiCad board, run the KiCad DRC on a machine with kicad-cli, group the report.
usage: check.py <name.board.json> <name.routed.json> --out <dir> [--filled routed-with-fill.json]
       [--host user@host] [--remote dir] [--fault track|open|drill|fill] [--render]"""
import argparse, json, math, os, subprocess, sys
import kicad

def seg_point(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)

def plant(m, fault):
    """One deliberate fault; returns what and where."""
    if fault == "track":        # a track of another net 0.1 mm beside the longest track
        a, b, w, layer, net = max((t for t in m["tracks"]), key=lambda t: math.dist(t[0], t[1]))
        other = next(x["name"] for x in m["B"]["nets"] if x["name"] != net)
        l = math.dist(a, b); off = w / 2 + 0.1 + 0.1
        nx, ny = -(b[1] - a[1]) / l * off, (b[0] - a[0]) / l * off
        p, r = seg_point(a, b, 0.25), seg_point(a, b, 0.75)
        m["tracks"].append([(p[0]+nx, p[1]+ny), (r[0]+nx, r[1]+ny), 0.2, layer, other])
        return f"{other} 0.1 mm from {net} at {p[0]+nx:.2f},{p[1]+ny:.2f}"
    if fault == "open":         # remove all copper of one net with two pads
        net = next(x for x in m["B"]["nets"] if len(x["pins"]) == 2)["name"]
        m["tracks"] = [t for t in m["tracks"] if t[4] != net]
        m["vias"] = [v for v in m["vias"] if v["net"] != net]
        m["fills"] = [f for f in m["fills"] if f["net"] != net]
        return f"net {net} has no copper"
    if fault == "fill":         # fill copper over a pad of another net
        f = m["fills"][0]
        p = next(p for p in m["pads"] if p["side"] == "through" and p["net"] not in ("", f["net"]))
        x, y = p["x"], p["y"]
        m["fills"].append({"net": f["net"], "side": f["side"], "holes": [],
                           "outline": [(x + 0.9, y - 1), (x + 2.5, y - 1), (x + 2.5, y + 1), (x + 0.9, y + 1)]})
        return f"{f['net']} fill near {p['id']} ({p['net']}) at {x:.2f},{y:.2f}"
    p = next(p for p in m["pads"] if p["side"] == "through")
    d = p["hole"] / 2 + 0.5 + 0.1
    m["holes"].append({"ref": "FAULT", "x": p["x"] + d, "y": p["y"], "drill": 1.0})
    return f"a 1 mm hole 0.1 mm from the hole of {p['id']} at {p['x']:.2f},{p['y']:.2f}"

def sh(*cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: sys.exit(f"{' '.join(cmd)}\n{r.stdout}{r.stderr}")
    return r.stdout

def groups(report):
    out = {}
    for kind in ("violations", "unconnected_items"):
        for v in report.get(kind, []):
            key = (v["severity"], v["type"], v["description"].split(";")[0].split("(")[0].strip())
            out.setdefault(key, []).append(v)
    return out

def main():
    a = argparse.ArgumentParser()
    a.add_argument("board"); a.add_argument("routed"); a.add_argument("--out", required=True); a.add_argument("--filled")
    a.add_argument("--host", default=os.environ.get("VEINS_KICAD_HOST"), required="VEINS_KICAD_HOST" not in os.environ); a.add_argument("--remote", default="tmp/veins-run/kicad")
    a.add_argument("--fault"); a.add_argument("--render", action="store_true")
    o = a.parse_args()
    name = os.path.basename(o.board).split(".")[0] + (f"-{o.fault}" if o.fault else "")
    m = kicad.model(o.board, o.routed, o.filled)
    what = plant(m, o.fault) if o.fault else None
    os.makedirs(o.out, exist_ok=True)
    base = os.path.join(o.out, name)
    kicad.write(m, base)
    there = f"{o.remote}/{name}"
    sh("ssh", o.host, f"mkdir -p {there}")
    sh("scp", "-q", base + ".kicad_pcb", base + ".kicad_pro", base + ".kicad_dru", f"{o.host}:{there}/")
    cmd = f"cd {there} && kicad-cli pcb drc --format json --severity-all --all-track-errors -o drc.json {name}.kicad_pcb"
    if o.render:
        cmd += (f" && kicad-cli pcb render --side top --width 1600 --height 1200 -o top.png {name}.kicad_pcb"
                f" && kicad-cli pcb export svg --mode-single --fit-page-to-board --exclude-drawing-sheet "
                f"--layers F.Cu,B.Cu,F.SilkS,Edge.Cuts -o layers.svg {name}.kicad_pcb")
    sh("ssh", o.host, cmd)
    sh("scp", "-q", f"{o.host}:{there}/drc.json", base + ".drc.json")
    if o.render:
        sh("scp", "-q", f"{o.host}:{there}/top.png", base + ".png")
        sh("scp", "-q", f"{o.host}:{there}/layers.svg", base + ".svg")
    print(f"{name}: {len(m['pads'])} pads, {len(m['tracks'])} track segments, {len(m['vias'])} vias, {len(m['fills'])} fill areas"
          + (f"; planted: {what}" if what else ""))
    for key, vs in sorted(groups(json.load(open(base + ".drc.json"))).items()):
        first = vs[0]["items"]
        print(f"  {len(vs):5} {key[0]:7} {key[1]:22} {vs[0]['description'][:90]}")
        print("        " + " | ".join(f"{i['description'][:60]} @{i['pos']['x']:.2f},{i['pos']['y']:.2f}" for i in first))

if __name__ == "__main__":
    main()
