#!/usr/bin/env python3
"""Extra checks of a board with a GND fill: thermal spokes, rule areas, holes.
usage: fillcheck.py <name.board.json> <filled routed.json> <gerber dir>"""
import sys, json, math
from check import load
from raster import Raster

def ring(p, H, d=0.15, step=0.02):
    """Points d mm outside the pad edge, in order."""
    x, y, hw, hh = p["x"], H - p["y"], p["w"] / 2, p["h"] / 2
    if p["shape"] == "rect":
        c = [(-hw-d, -hh-d), (hw+d, -hh-d), (hw+d, hh+d), (-hw-d, hh+d)]
        return [(x + a[0] + (b[0]-a[0])*i/n, y + a[1] + (b[1]-a[1])*i/n) for a, b in zip(c, c[1:] + c[:1])
                for n in [int(math.dist(a, b) / step) + 1] for i in range(n)]
    r = min(hw, hh); ex, ey = hw - r, hh - r; n = int(2 * math.pi * (r + d) / step) + 8
    return [(x + (r+d)*math.cos(t) + math.copysign(ex, math.cos(t)), y + (r+d)*math.sin(t) + math.copysign(ey, math.sin(t)))
            for t in (2 * math.pi * i / n for i in range(n))]

class Part:
    def __init__(self, objs, apertures): self.objs, self.apertures = objs, apertures

def main(board, routed, gdir):
    B, R = json.load(open(board)), json.load(open(routed))
    W, H = R["width"], R["height"]
    files, _ = load(gdir)
    nets = {f["net"] for f in R.get("fills", [])}
    print("fills:", len(R.get("fills", [])), "net", sorted(nets))
    zones = [(z["name"], [(p[0], H - p[1]) for p in z["points"]]) for z in B.get("zones", [])]
    keep = [[(p["x"], H - p["y"]) for p in k] for k in R.get("keepouts", [])]
    for suf, side in (("F_Cu.gtl", "top"), ("B_Cu.gbl", "bottom")):
        g = files[suf]
        box = (-1, -1, W + 1, H + 1)
        only = Raster(box, 40).draw(Part([o for o in g.objs if o[0] == "region" or not o[1]], g.apertures))
        full = int.from_bytes(only.d, "big")
        for name, poly in zones + [(f"keepout {i}", k) for i, k in enumerate(keep)]:
            z = Raster(box, 40); z.poly([poly])
            n = (int.from_bytes(z.d, "big") & full).to_bytes(len(z.d), "big").count(1) / 1600
            if n > 0.05 or not name.startswith("keepout"): print(f"  {side} fill inside {name}: {n:.2f} mm2")
        def on(q):
            i = only.at(q)
            return i is not None and only.d[i] == 1
        for h in R.get("holes", []):
            c, r0 = (h["x"], H - h["y"]), h["drill"] / 2
            gap = next((k * 0.05 for k in range(8) if any(on((c[0] + (r0 + k*0.05)*math.cos(a/90*math.pi),
                        c[1] + (r0 + k*0.05)*math.sin(a/90*math.pi))) for a in range(180))), None)
            if gap is not None and gap < 0.3: print(f"  {side} fill {gap:.2f} mm from hole {h['ref']}")
        count, solid = {}, []
        for p in R["pads"]:
            if p["net"] not in nets or p["side"] not in ("through", side): continue
            v = [on(q) for q in ring(p, H)]
            if not any(v): count["no fill"] = count.get("no fill", 0) + 1; continue
            arcs = sum(v[i] and not v[i-1] for i in range(len(v))) or 1
            frac = sum(v) / len(v)
            if frac > 0.75: solid.append((p["id"], round(frac, 2)))
            else: count[f"{arcs} arcs"] = count.get(f"{arcs} arcs", 0) + 1
        print(f"  {side} pads of the fill net: {dict(sorted(count.items()))}; solid (no thermal) {len(solid)} {solid[:4]}")

if __name__ == "__main__":
    main(*sys.argv[1:4])
