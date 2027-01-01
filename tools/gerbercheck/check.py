#!/usr/bin/env python3
"""Compare a set of factory files with the board file and the routed file.
usage: check.py <name.board.json> <name.routed.json> <gerber dir> [--png out.png] [--parts dir]"""
import sys, os, json, math, glob
from reader import Gerber, Drill
from raster import Raster, Regions, png

EPS = 0.002      # mm, same place / same size
PPM = 40         # pixels per mm for connectivity (pictures use 20)
LAYERS = {"F_Cu.gtl": ("Copper,L1,Top", "Positive"), "B_Cu.gbl": ("Copper,L2,Bot", "Positive"),
          "F_Mask.gts": ("Soldermask,Top", "Negative"), "B_Mask.gbs": ("Soldermask,Bot", "Negative"),
          "F_Paste.gtp": ("Paste,Top", "Positive"), "B_Paste.gbp": ("Paste,Bot", "Positive"),
          "F_Silkscreen.gto": ("Legend,Top", "Positive"), "B_Silkscreen.gbo": ("Legend,Bot", "Positive"),
          "Edge_Cuts.gm1": ("Profile,NP", "Positive"),
          "PTH.drl": ("Plated,1,2,PTH", None), "NPTH.drl": ("NonPlated,1,2,NPTH", None)}

def load(d):
    out, errs = {}, []
    for path in sorted(glob.glob(os.path.join(d, "*"))):
        for suf in LAYERS:
            if path.endswith("-" + suf):
                f = (Drill if suf.endswith("drl") else Gerber)(open(path).read(), os.path.basename(path))
                out[suf] = f; errs += f.errors
    return out, errs

def size_of(a):
    return (a[1], a[1]) if a[0] in "CP" else (a[1], a[2]) if a[0] in "RO" else (0, 0)

def near(a, b, t=EPS):
    return abs(a[0] - b[0]) <= t and abs(a[1] - b[1]) <= t

class Index:
    """Objects by their 1 mm cell."""
    def __init__(self): self.g = {}
    def add(self, p, item): self.g.setdefault((int(p[0]), int(p[1])), []).append((p, item))
    def around(self, p, far=1):
        for i in range(-far, far + 1):
            for j in range(-far, far + 1):
                yield from self.g.get((int(p[0]) + i, int(p[1]) + j), [])

def flashes(g):
    ix = Index()
    for o in g.objs:
        if o[0] == "flash" and o[1]: ix.add(o[2], g.apertures[o[3]])
    return ix

def seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    l = dx * dx + dy * dy
    t = max(0, min(1, ((p[0]-a[0])*dx + (p[1]-a[1])*dy) / l)) if l else 0
    return math.hypot(p[0] - a[0] - t*dx, p[1] - a[1] - t*dy)

def route_points(piece, step=0.05):
    k = piece["kind"]
    a, b = (piece["x0"], piece["y0"]), (piece["x1"], piece["y1"])
    if k == "arc":
        c, r = (piece["cx"], piece["cy"]), piece["r"]
        a0, sw = math.radians(piece["a0"]), math.radians(piece["sweep"])
        n = max(2, int(abs(sw) * r / step) + 1)
        return [(c[0] + r*math.cos(a0 + sw*i/n), c[1] + r*math.sin(a0 + sw*i/n)) for i in range(n + 1)]
    if k == "bezier":
        p1, p2 = (piece["p1x"], piece["p1y"]), (piece["p2x"], piece["p2y"])
        n = max(2, int((math.dist(a, p1) + math.dist(p1, p2) + math.dist(p2, b)) / step) + 1)
        return [tuple((1-t)**3*a[i] + 3*(1-t)**2*t*p1[i] + 3*(1-t)*t*t*p2[i] + t**3*b[i] for i in (0, 1))
                for t in (j / n for j in range(n + 1))]
    n = max(1, int(math.dist(a, b) / step) + 1)
    return [(a[0] + (b[0]-a[0])*i/n, a[1] + (b[1]-a[1])*i/n) for i in range(n + 1)]

# Pin names of the built-in parts that have names: a diode has its cathode at pad 1.
BUILT_IN = {"K": "1", "A": "2", "+": "1", "-": "2"}

def numbered(pin, parts, pads, parts_dir):
    """The pad ids of one pin of a net: "D1.A" is pad D1.2, "U1.GND" can be many pads."""
    if pin in pads: return [pin]
    ref, name = pin.split(".", 1)
    part = parts.get(ref, {})
    path = definition(part, parts_dir)
    if path:
        found = [f"{ref}.{d['number']}" for d in json.load(open(path)).get("pins", []) if d.get("name") == name]
    else: found = [f"{ref}.{BUILT_IN[name]}"] if name in BUILT_IN else []
    return found or [pin]

def definition(part, parts_dir):
    """The file of a library part, or None for a built-in part."""
    if not parts_dir or "type" not in part and "from" not in part: return None
    path = os.path.join(parts_dir, part.get("type", "").replace(":", ".") + ".part.json")
    src = part.get("from", "")
    if src.startswith("lib:"): path = os.path.join(parts_dir, "lib." + src[4:] + ".part.json")
    elif src.startswith("kicad:"): path = os.path.join(parts_dir, src[6:].replace(":", ".") + ".part.json")
    elif src.startswith("file:"): path = os.path.join(parts_dir, os.path.basename(src[5:]))
    return path if os.path.exists(path) else None

def on_flash(p, at, ap):
    """Is the point on the copper of this pad? A rectangle reaches into its corners."""
    w, h = size_of(ap)
    if ap[0] == "R": return abs(p[0] - at[0]) <= w / 2 and abs(p[1] - at[1]) <= h / 2
    d = min(w, h) / 2
    half = (max(w - h, 0) / 2, max(h - w, 0) / 2)   # an oval is a line with round ends
    return seg_dist(p, (at[0] - half[0], at[1] - half[1]), (at[0] + half[0], at[1] + half[1])) <= d

def check(board_file, routed_file, gdir, parts_dir=None, pic=None):
    B, R = json.load(open(board_file)), json.load(open(routed_file))
    W, H = R["width"], R["height"]
    files, errs = load(gdir)
    res = {}
    def report(name, problems, info=""):
        res[name] = (problems, info)
    report("format rules", errs, f"{len(files)} files")
    missing = [s for s in ("F_Cu.gtl", "B_Cu.gbl", "F_Mask.gts", "B_Mask.gbs", "Edge_Cuts.gm1", "PTH.drl") if s not in files]
    bad = [f"missing file {s}" for s in missing]
    for s, f in files.items():
        fn, pol = LAYERS[s]
        if ",".join(f.attrs.get(".FileFunction", [])) != fn: bad.append(f"{s}: FileFunction {f.attrs.get('.FileFunction')} not {fn}")
        if pol and f.attrs.get(".FilePolarity") != [pol]: bad.append(f"{s}: FilePolarity {f.attrs.get('.FilePolarity')}")
    report("names and X2", bad)
    if missing: return res

    y = lambda p: (p[0], H - p[1])   # board y is down, Gerber y is up
    pads = R["pads"] + R.get("nonet_pads", [])
    for p in pads:   # "J1.S1#2" is one more pad of pin J1.S1
        p["pin"] = p["id"].split("#")[0]
    vias, holes = R.get("vias", []), R.get("holes", [])
    smd = lambda p: p["side"] != "through"

    # outline: closed loop, size and origin
    edge = [o for o in files["Edge_Cuts.gm1"].objs if o[0] == "stroke"]
    ends = [p for o in edge for p in (o[2], o[3])]
    bad = [f"outline open at {p}" for p in ends if sum(near(p, q) for q in ends) != 2]
    xs, ys = [p[0] for p in ends] or [0], [p[1] for p in ends] or [0]
    box = (min(xs), min(ys), max(xs), max(ys))
    if not (near(box[:2], (0, 0)) and near(box[2:], (W, H))): bad.append(f"outline box {box}, board {W} x {H}")
    for k, v in (("width", W), ("height", H)):
        if k in B and abs(B[k] - v) > EPS: bad.append(f"board file {k} {B[k]} != routed {v}")
    report("outline", bad, f"{box[2]-box[0]:g} x {box[3]-box[1]:g} mm")

    # everything inside the outline
    bad = []
    for s, f in files.items():
        if s.endswith("drl"):
            pts = [(p, d / 2) for p0, p1, d in f.holes for p in (p0, p1)]
        else:
            pts = []
            for o in f.objs:
                if o[0] == "flash": w, h = size_of(f.apertures[o[3]]); pts.append((o[2], min(w, h) / 2))
                elif o[0] == "stroke":
                    r = f.apertures[o[4]][1] / 2; pts += [(o[2], r), (o[3], r)]
                else: pts += [(p, 0) for c in o[2] for p in c]
        lim = {"F_Cu.gtl": R["edge_clearance"], "B_Cu.gbl": R["edge_clearance"]}.get(s, 0)
        if s == "Edge_Cuts.gm1": continue
        out = [(p, round(min(p[0]-r, p[1]-r, W-p[0]-r, H-p[1]-r), 3)) for p, r in pts
               if min(p[0]-r, p[1]-r, W-p[0]-r, H-p[1]-r) < lim - 0.001]
        if out: bad.append(f"{s}: {len(out)} objects nearer to the edge than {lim} mm, e.g. {out[0]}")
    report("inside outline", bad)

    # nets come from the BOARD file
    parts, ids = {p["ref"]: p for p in B.get("parts", [])}, {p["pin"] for p in pads}
    for n in B["nets"]:
        n["pins"] = [i for pin in n["pins"] for i in numbered(pin, parts, ids, parts_dir)]
    want = {pin: n["name"] for n in B["nets"] for pin in n["pins"]}
    bad = [f"pin {pin} of net {n} has no pad" for pin, n in want.items() if pin not in {p["pin"] for p in pads}]
    bad += [f"pad {p['id']}: routed net {p['net']!r}, board net {want.get(p['id'], '')!r}" for p in pads if p["net"] != want.get(p["pin"], "")]
    report("nets board=routed", bad, f"{len(B['nets'])} nets, {len(want)} pins")

    # pads: a flash of the right shape and size at the right place on each copper side; no other flash
    cu = {"top": flashes(files["F_Cu.gtl"]), "bottom": flashes(files["B_Cu.gbl"])}
    shapes = {"round": "CO", "oval": "OC", "rect": "R"}
    bad = []
    for p in pads:
        at = y((p["x"], p["y"]))
        for side in ("top", "bottom"):
            here = [a for q, a in cu[side].around(at) if near(q, at)]
            expected = p["side"] in ("through", side)
            ok = [a for a in here if a[0] in shapes[p["shape"]] and near(size_of(a), (p["w"], p["h"]))]
            if expected and not ok: bad.append(f"{p['id']} {side}: no {p['shape']} {p['w']}x{p['h']} at {at}, found {here}")
            if not expected and any(near(size_of(a), (p["w"], p["h"])) for a in here): bad.append(f"{p['id']}: also on {side}")
    spots = [y((p["x"], p["y"])) for p in pads] + [y((v["x"], v["y"])) for v in vias]
    for side, ix in cu.items():
        for cell in ix.g.values():
            bad += [f"{side}: flash at {q} is no pad and no via" for q, a in cell if not any(near(q, s) for s in spots)]
    report("pads on copper", bad, f"{len(pads)} pads")

    # drill
    pth, npth = files["PTH.drl"].holes, files["NPTH.drl"].holes if "NPTH.drl" in files else []
    exp_p = [(y((p["x"], p["y"])), p["hole"], p["id"], p.get("slot")) for p in pads if p["side"] == "through"]
    exp_p += [(y((v["x"], v["y"])), v["drill"], "via " + v["net"], None) for v in vias]
    exp_n = [(y((h["x"], h["y"])), h["drill"], h["ref"], None) for h in holes]
    bad, slots = [], 0
    for exp, got, label in ((exp_p, pth, "PTH"), (exp_n, npth, "NPTH")):
        left = list(got)
        for at, d, who, slot in exp:
            hit = None
            for h in left:
                mid = ((h[0][0]+h[1][0]) / 2, (h[0][1]+h[1][1]) / 2)
                if near(mid, at): hit = h; break
            if not hit: bad.append(f"{label}: no hole at {who} {at}"); continue
            left.remove(hit)
            length = math.dist(hit[0], hit[1])
            if length > EPS: slots += 1
            if not slot and (abs(hit[2] - d) > 0.001 or length > EPS): bad.append(f"{label} {who}: drill {hit[2]} len {length:.3f}, expected {d}")
            if slot:
                pad = next(p for p in pads if p["id"] == who)
                if length < EPS: bad.append(f"{who}: slot {slot} drilled as round hole")
                if hit[2] + length > max(pad["w"], pad["h"]) or hit[2] >= min(pad["w"], pad["h"]): bad.append(f"{who}: slot larger than pad")
                if (abs(hit[0][0]-hit[1][0]) > abs(hit[0][1]-hit[1][1])) != (pad["w"] > pad["h"]): bad.append(f"{who}: slot across the pad")
        bad += [f"{label}: extra hole {h}" for h in left]
    table = {}
    for n, f in (("plated", pth), ("not plated", npth)):
        for p0, p1, d in f:
            k = f"{n} {d:g}" + (f" slot {math.dist(p0, p1):.2f}" if p0 != p1 else "")
            table[k] = table.get(k, 0) + 1
    report("drill", bad, f"{len(pth)} PTH, {len(npth)} NPTH, {slots} slots; " + ", ".join(f"{k}: {v}" for k, v in sorted(table.items())))

    # mask and paste
    bad, exps = [], []
    for side, suf in (("top", "F_Mask.gts"), ("bottom", "B_Mask.gbs")):
        ix, used = flashes(files[suf]), []
        need = [(y((p["x"], p["y"])), (p["w"], p["h"]), p["id"]) for p in pads if p["side"] in ("through", side)]
        need += [(y((h["x"], h["y"])), (h["drill"], h["drill"]), h["ref"]) for h in holes]
        for at, (w, h), who in need:
            here = [a for q, a in ix.around(at) if near(q, at)]
            if not here: bad.append(f"{side}: no mask opening at {who}"); continue
            used.append(at)
            mw, mh = size_of(here[0])
            if mw < w - EPS or mh < h - EPS: bad.append(f"{side} {who}: opening {mw}x{mh} smaller than {w}x{h}")
            elif who[0] != "H": exps += [(mw - w) / 2, (mh - h) / 2]
        for o in files[suf].objs:
            if o[0] != "flash": bad.append(f"{side}: mask has a {o[0]}")
            elif not any(near(o[2], a) for a in used): bad.append(f"{side}: extra mask opening at {o[2]}")
        for v in vias:
            at = y((v["x"], v["y"]))
            if any(near(q, at) for q, a in ix.around(at)): bad.append(f"{side}: via at {at} has an opening")
    report("solder mask", bad, f"expansion {min(exps, default=0):.3f}..{max(exps, default=0):.3f} mm, vias tented")
    bad, got_any = [], 0
    for side, suf in (("top", "F_Paste.gtp"), ("bottom", "B_Paste.gbp")):
        mine = [p for p in pads if p["side"] == side]
        if suf not in files:
            if mine: bad.append(f"{side}: SMD pads but no paste file")
            continue
        g, hit = files[suf], set()
        for o in g.objs:
            if o[0] != "flash": bad.append(f"{side}: paste has a {o[0]}"); continue
            got_any += 1
            w, h = size_of(g.apertures[o[3]])
            inside = [p["id"] for p in mine for c in [y((p["x"], p["y"]))]
                      if abs(o[2][0]-c[0]) + w/2 <= p["w"]/2 + EPS and abs(o[2][1]-c[1]) + h/2 <= p["h"]/2 + EPS]
            if inside: hit.update(inside)
            else: bad.append(f"{side}: paste {w}x{h} at {o[2]} not inside an SMD pad")
        bad += [f"{side}: SMD pad {p['id']} without paste" for p in mine if p["id"] not in hit]
    report("paste", bad, f"{got_any} openings")

    # tracks in the file = routes of the routed file
    bad, n_strokes = [], 0
    for side, suf in (("top", "F_Cu.gtl"), ("bottom", "B_Cu.gbl")):
        g = files[suf]
        strokes = [(o[2], o[3], g.apertures[o[4]][1]) for o in g.objs if o[0] == "stroke"]
        n_strokes += len(strokes)
        route = Index()
        samples = []
        for r in R["routes"]:
            if r.get("layer", "top") != side: continue
            for pc in r["pieces"]:
                pts = [y(p) for p in route_points(pc)]
                for p in pts: route.add(p, r["width"]); samples.append((p, r["width"]))
        sx = Index()
        for a, b, w in strokes:
            n = int(math.dist(a, b) / 0.5) + 1
            for i in range(n + 1): sx.add((a[0] + (b[0]-a[0])*i/n, a[1] + (b[1]-a[1])*i/n), (a, b, w))
        miss = [p for p, w in samples if not any(abs(s[2]-w) < EPS and seg_dist(p, s[0], s[1]) < 0.02 for _, s in sx.around(p))]
        if miss: bad.append(f"{side}: {len(miss)} of {len(samples)} route points without a track, e.g. {miss[0]}")
        extra = [m for a, b, w in strokes for m in [((a[0]+b[0])/2, (a[1]+b[1])/2)]
                 if not any(abs(rw-w) < EPS and math.dist(m, q) < 0.05 for q, rw in route.around(m))]
        if extra: bad.append(f"{side}: {len(extra)} strokes without a route, e.g. {extra[0]}")
    report("tracks=routes", bad, f"{n_strokes} strokes")

    # connectivity from the pictures alone
    full = (-1, -1, W + 1, H + 1)
    ras = {s: Raster(full, PPM).draw(files[s]) for s in ("F_Cu.gtl", "B_Cu.gbl")}
    reg = {s: Regions(ras[s]) for s in ras}
    parent = {}
    def find(k):
        while parent.setdefault(k, k) != k:
            parent[k] = parent[parent[k]]; k = parent[k]
        return k
    bad = []
    for p0, p1, d in pth:
        mid = ((p0[0]+p1[0]) / 2, (p0[1]+p1[1]) / 2)
        ks = []
        for s in reg:
            # the barrel touches the copper around the hole; look on the hole wall too (slots, rings)
            pts = [mid, p0, p1] + [(c[0] + dx*(d/2 + 0.05), c[1] + dy*(d/2 + 0.05)) for c in (p0, p1) for dx, dy in ((1,0),(-1,0),(0,1),(0,-1))]
            found = {l for l in (reg[s].label(q) for q in pts) if l is not None}
            if not found: bad.append(f"plated hole at {mid} has no copper on {s}")
            ks += [(s, l) for l in found]
        for k in ks[1:]: parent[find(k)] = find(ks[0])
    island = {}
    for p in pads:
        at = y((p["x"], p["y"]))
        s = "B_Cu.gbl" if p["side"] == "bottom" else "F_Cu.gtl"
        l = reg[s].label(at)
        if l is None: bad.append(f"no copper at pad {p['id']} on {s}"); continue
        island[p["id"]] = find((s, l))
    owners = {}
    for pid, k in island.items():
        pin = pid.split("#")[0]
        owners.setdefault(k, {}).setdefault(want.get(pin) or f"NC {pin}", []).append(pid)
    shorts = [o for o in owners.values() if len(o) > 1]
    bad = [f"SHORT: {' + '.join(f'{n} ({v[0]})' for n, v in o.items())} are one island" for o in shorts] + bad
    for net in B["nets"]:
        parts = {}
        for pin in net["pins"]:
            for pid, k in island.items():
                if pid.split("#")[0] == pin: parts.setdefault(k, []).append(pid)
        if len(parts) > 1: bad.append(f"OPEN: net {net['name']} is {len(parts)} islands: {[v[:3] for v in parts.values()]}")
    orphans = []
    for s, rg in reg.items():
        for l, (cnt, pt, _) in rg.areas().items():
            if find((s, l)) not in owners: orphans.append((s, pt, cnt / PPM ** 2))
    if orphans: bad.append(f"{len(orphans)} copper islands without a pad, e.g. {orphans[0]}")
    report("CONNECTIVITY", bad, f"{len(B['nets'])} nets, {len(owners)} islands with pads")

    # smallest copper gap between different islands on one layer (pixel measure)
    best = (9.0, None)
    K = int(0.3 * PPM)
    offs = sorted((math.hypot(dx, dy), dx, dy) for dy in range(0, K + 1) for dx in range(-K, K + 1))
    for s, rg in reg.items():
        rows = [[(a, b, find((s, rg.find(n)))) for a, b, n in runs] for runs in rg.rows]
        for r, runs in enumerate(rows):
            for dr in range(0, K + 1):
                if r + dr >= len(rows) or dr / PPM >= best[0]: break
                other, j = rows[r + dr], 0
                for a, b, k in runs:
                    while j < len(other) and other[j][1] < a - K: j += 1
                    for a2, b2, k2 in other[j:]:
                        if a2 > b + K: break
                        if k2 == k: continue
                        dx = max(a2 - (b - 1), a - (b2 - 1), 0)
                        g = max(math.hypot(dx, dr) - 1, 0) / PPM
                        if g < best[0]: best = (g, (s, (a / PPM - 1, H + 1 - (r + 1) / PPM)))
    cl = R.get("clearance", 0.2)
    low = min([cl, 0.127])
    report("copper gap", [f"gap {best[0]:.3f} mm < {low} at {best[1]}"] if best[0] < low - 1 / PPM else [],
           f"smallest about {best[0]:.3f} mm (step {1/PPM} mm, rule {cl})")

    # seams: pinholes in copper, track ends that almost meet, loose ends
    bad, worst = [], 0.0
    for s, rr in ras.items():
        holes_bg = Regions(rr, 0).areas()
        tiny = [(pt, cnt / PPM ** 2) for cnt, pt, edge_ in holes_bg.values() if not edge_ and cnt / PPM ** 2 < 0.03]
        if tiny: bad.append(f"{s}: {len(tiny)} pinholes under 0.03 mm2, e.g. {tiny[0]}")
        g = files[s]
        st = [(o[2], o[3], g.apertures[o[4]][1]) for o in g.objs if o[0] == "stroke"]
        fl, sx = flashes(g), Index()
        for i, (a, b, w) in enumerate(st):
            n = int(math.dist(a, b) / 0.5) + 1
            for k in range(n + 1): sx.add((a[0] + (b[0]-a[0])*k/n, a[1] + (b[1]-a[1])*k/n), i)
        loose, depth = [], 0.0
        for i, (a, b, w) in enumerate(st):
            for p in (a, b):
                if any(on_flash(p, q, ap) for q, ap in fl.around(p, 4)): continue
                # distance to the nearest other centre line, and how deep the end is in that copper
                # (a wide end on a narrow line counts too: the narrow line lies in the wide copper)
                others = [(seg_dist(p, st[j][0], st[j][1]), st[j][2]) for _, j in sx.around(p) if j != i]
                if not any(d < max(w, ow) / 2 for d, ow in others): loose.append(p); continue
                depth = max(depth, min(d for d, ow in others))
        if loose: bad.append(f"{s}: {len(loose)} track ends in free copper-less space, e.g. {loose[0]}")
        worst = max(worst, depth)
    report("seams", bad, f"no pinholes and no free ends; an end is at most {worst:.3f} mm beside the next centre line")

    # silkscreen: not on mask openings, not over the edge, not mirrored by rule (see picture)
    bad, info = [], "no silkscreen file"
    for suf, mask in (("F_Silkscreen.gto", "F_Mask.gts"), ("B_Silkscreen.gbo", "B_Mask.gbs")):
        if suf not in files: continue
        a, m = Raster(full, PPM).draw(files[suf]), Raster(full, PPM).draw(files[mask])
        both = (int.from_bytes(a.d, "big") & int.from_bytes(m.d, "big")).to_bytes(len(a.d), "big")
        n = both.count(1)
        info = f"{suf}: {len(files[suf].objs)} strokes, {n / PPM**2:.3f} mm2 on openings"
        if n:
            i = both.find(1); r, c = divmod(i, a.w)
            bad.append(f"{suf}: {n / PPM**2:.3f} mm2 of print over open pads, e.g. at ({c/PPM-1:.2f}, {H+1-r/PPM:.2f})")
    report("silkscreen", bad, info)

    if parts_dir: part_check(B, pads, parts_dir, report)
    res["_info"] = {"apertures": {s: sorted({f"{a[0]} {size_of(a)[0]:g}x{size_of(a)[1]:g}" for a in f.apertures.values()}) for s, f in files.items() if not s.endswith("drl")},
                    "copper_mm2": {s: round(ras[s].area_mm2(), 1) for s in ras}}
    if pic: picture(files, W, H, pic)
    return res

def part_check(B, pads, parts_dir, report):
    """Pads of library parts against the part definition: same shape of the group after a turn by n*90, no mirror."""
    by_id, bad, n = {p["id"]: p for p in pads}, [], 0
    for part in B["parts"]:
        path = definition(part, parts_dir)
        if not path: continue
        defs = json.load(open(path))["pads"]
        n += 1
        groups = {}
        for d in defs: groups.setdefault(str(d["number"]), []).append(d)
        got = [p for i, p in by_id.items() if i.split(".")[0] == part["ref"]]
        if len(got) != len(defs): bad.append(f"{part['ref']}: {len(got)} pads, definition {len(defs)}"); continue
        back = part.get("side") == "back"       # seen from above, a part on the back is mirrored
        def turned(d, k):
            x, yy = -d["x"] if back else d["x"], d["y"]
            for _ in range(k): x, yy = yy, -x          # counterclockwise on a screen with y down
            w, h = (d["w"], d["h"]) if k % 2 == 0 else (d["h"], d["w"])
            return (x, yy, w, h)
        have = sorted((p["x"], p["y"], p["w"], p["h"], p["pin"].split(".")[1]) for p in got)
        def fits(k):
            want = sorted(turned(d, k) + (str(d["number"]),) for d in defs)
            ox, oy = min(w[0] for w in want), min(w[1] for w in want)
            px, py = min(h[0] for h in have), min(h[1] for h in have)
            left = list(have)
            for w in want:
                m = next((h for h in left if h[4] == w[4] and abs(h[0]-px - (w[0]-ox)) < EPS and abs(h[1]-py - (w[1]-oy)) < EPS
                          and abs(h[2]-w[2]) < EPS and abs(h[3]-w[3]) < EPS), None)
                if not m: return False
                left.remove(m)
            return True
        if not any(fits(k) for k in range(4)): bad.append(f"{part['ref']} ({part['type']}): pads do not match the definition at any turn ({'on the back: must be mirrored' if back else 'mirrored or wrong'})")
    report("part definitions", bad, f"{n} parts from their own definition")

COLORS = [("F_Cu.gtl", (200, 60, 40)), ("B_Cu.gbl", (40, 90, 200)), ("F_Mask.gts", (150, 60, 170)), ("B_Mask.gbs", (90, 60, 170)),
          ("F_Paste.gtp", (110, 110, 110)), ("F_Silkscreen.gto", (20, 20, 20)), ("Edge_Cuts.gm1", (30, 130, 30)),
          ("PTH.drl", (200, 140, 0)), ("NPTH.drl", (0, 140, 140))]
FONT = {"A": "25755", "B": "65656", "C": "34443", "D": "65556", "E": "74647", "F": "74644", "G": "34553", "H": "55755",
        "I": "72227", "K": "55655", "L": "44447", "M": "57755", "N": "65555", "O": "25552", "P": "65644", "R": "65655",
        "S": "34216", "T": "72222", "U": "55557", "Y": "55222", "_": "00007", ".": "00002", " ": "00000"}

def picture(files, W, H, path, ppm=20):
    """All layers side by side, the name above each."""
    layers = [(s, c) for s, c in COLORS if s in files]
    pw, ph, top, gap = int((W + 2) * ppm), int((H + 2) * ppm), 40, 16
    cols = min(len(layers), 5)
    rows = math.ceil(len(layers) / cols)
    tw, th = cols * (pw + gap), rows * (ph + top + gap)
    img = bytearray(b"\xff" * (tw * th * 3))
    def put(x, yy, c, n=1):
        for j in range(n):
            o = ((yy + j) * tw + x) * 3
            img[o:o + 3 * n] = bytes(c) * n
    for i, (s, col) in enumerate(layers):
        ox, oy = (i % cols) * (pw + gap), (i // cols) * (ph + top + gap)
        for k, ch in enumerate(s.upper().replace("_SILKSCREEN", "_SILK")):
            for r, bits in enumerate(FONT.get(ch, "00000")):
                for b in range(3):
                    if int(bits) & (4 >> b): put(ox + 20 + k * 20 + b * 5, oy + 8 + r * 5, (0, 0, 0), 5)
        ras = Raster((-1, -1, W + 1, H + 1), ppm)
        if s.endswith("drl"):
            for p0, p1, d in files[s].holes: ras.capsule(p0, p1, d / 2)
        else: ras.draw(files[s])
        edge = Raster((-1, -1, W + 1, H + 1), ppm).draw(files["Edge_Cuts.gm1"])
        for r in range(ph):
            o = ((oy + top + r) * tw + ox) * 3
            line = bytearray(bytes((244, 244, 240)) * pw)
            for src, c in ((edge, (30, 130, 30)), (ras, col)):
                a = src.d[r * src.w:r * src.w + min(src.w, pw)]
                j = a.find(1)
                while j >= 0: line[j*3:j*3+3] = bytes(c); j = a.find(1, j + 1)
            img[o:o + pw * 3] = line
    png(path, tw, th, img)

def main(argv):
    opt = {}
    for k in ("--png", "--parts"):
        if k in argv: i = argv.index(k); opt[k] = argv[i + 1]; del argv[i:i + 2]
    res = check(argv[0], argv[1], argv[2], opt.get("--parts"), opt.get("--png"))
    info = res.pop("_info", None)
    fails = 0
    for name, (bad, note) in res.items():
        fails += bool(bad)
        print(f"{'FAIL' if bad else 'ok  '} {name}: {note}")
        for b in bad[:6]: print("       " + b)
        if len(bad) > 6: print(f"       ... {len(bad)} lines")
    if info and "-v" in argv: print(json.dumps(info))
    elif info: print("copper mm2:", info["copper_mm2"], "| apertures:", {s.split(".")[0]: len(a) for s, a in info["apertures"].items()})
    return 1 if fails else 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
