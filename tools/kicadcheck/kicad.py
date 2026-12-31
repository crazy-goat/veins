"""Make a KiCad 9 board from a Veins board file and its routed file. Format as KiCad 9.0 writes it."""
import json, math, uuid

LAYERS = [(0, "F.Cu", "signal"), (2, "B.Cu", "signal"), (13, "F.Paste", "user"), (15, "B.Paste", "user"),
          (5, "F.SilkS", "user"), (7, "B.SilkS", "user"), (1, "F.Mask", "user"), (3, "B.Mask", "user"),
          (25, "Edge.Cuts", "user"), (27, "Margin", "user"), (31, "F.CrtYd", "user"), (29, "B.CrtYd", "user"),
          (35, "F.Fab", "user"), (33, "B.Fab", "user")]
SIDE = {"top": "F.Cu", "bottom": "B.Cu"}

def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'

def n(v):
    return f"{round(v, 6):g}" if abs(v) < 1000 else f"{v:.6f}"

def uid():
    return f"(uuid {q(uuid.uuid4())})"

def flatten(pc, tol=0.004):
    """Points of one route piece; a chord is at most tol mm from the curve."""
    a, b = (pc["x0"], pc["y0"]), (pc["x1"], pc["y1"])
    if pc["kind"] == "arc":
        cx, cy, r = pc["cx"], pc["cy"], pc["r"]
        a0, sw = math.radians(pc["a0"]), math.radians(pc["sweep"])
        k = max(1, int(abs(sw) / (2 * math.acos(max(-1, 1 - tol / r)))) + 1) if r > 0 else 1
        return [(cx + r * math.cos(a0 + sw * i / k), cy + r * math.sin(a0 + sw * i / k)) for i in range(k + 1)]
    if pc["kind"] == "bezier":
        p1, p2 = (pc["p1x"], pc["p1y"]), (pc["p2x"], pc["p2y"])
        d = max(math.hypot(a[i] - 2 * p1[i] + p2[i] for i in (0,)) if False else
                math.hypot(a[0] - 2*p1[0] + p2[0], a[1] - 2*p1[1] + p2[1]),
                math.hypot(p1[0] - 2*p2[0] + b[0], p1[1] - 2*p2[1] + b[1]))
        k = max(1, int(math.sqrt(0.75 * d / tol)) + 1)
        return [tuple((1-t)**3*a[i] + 3*(1-t)**2*t*p1[i] + 3*(1-t)*t*t*p2[i] + t**3*b[i] for i in (0, 1))
                for t in (j / k for j in range(k + 1))]
    return [a, b]

def fracture(outline, holes):
    """One ring without holes: each hole is joined by a cut of zero width (KiCad keeps fills so)."""
    ring = list(outline)
    for h in sorted(holes, key=lambda h: -max(p[0] for p in h)):
        i = max(range(len(h)), key=lambda i: h[i][0])
        m = h[i]
        best = None
        for j, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1])):
            if (a[1] > m[1]) != (b[1] > m[1]):
                x = a[0] + (m[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
                if x >= m[0] - 1e-9 and (best is None or x < best[0]): best = (x, j)
        if best is None: continue
        c = (best[0], m[1])
        ring[best[1] + 1:best[1] + 1] = [c] + h[i:] + h[:i + 1] + [c]
    return ring

def split_joins(tracks):
    """A track that ends on the middle of another one: KiCad wants a node there, so cut the other track."""
    ends = {}
    for a, b, w, layer, net in tracks:
        for p in (a, b):
            ends.setdefault((layer, net, round(p[0], 4), round(p[1], 4)), [p, 0])[1] += 1
    free = {}
    for (layer, net, _, _), (p, count) in ends.items():
        if count == 1: free.setdefault((layer, net), []).append(p)
    out = []
    for a, b, w, layer, net in tracks:
        dx, dy = b[0] - a[0], b[1] - a[1]
        l = dx * dx + dy * dy
        cuts = []
        for p in free.get((layer, net), []):
            t = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l
            if 1e-4 < t < 1 - 1e-4 and math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy) < 1e-3: cuts.append((t, p))
        chain = [a] + [p for _, p in sorted(cuts)] + [b]
        out += [[u, v, w, layer, net] for u, v in zip(chain, chain[1:])]
    return out

def model(board_file, routed_file, filled_file=None):
    """The data of the board; nets of the pads come from the BOARD file."""
    B, R = json.load(open(board_file)), json.load(open(routed_file))
    want = {pin: net["name"] for net in B["nets"] for pin in net["pins"]}
    pads = [dict(p, pin=p["id"].split("#")[0]) for p in R["pads"] + R.get("nonet_pads", [])]
    for p in pads: p["net"] = want.get(p["pin"], "")
    tracks = []
    for r in R["routes"]:
        for pc in r["pieces"]:
            pts = flatten(pc)
            tracks += [[a, b, r["width"], SIDE[r.get("layer", "top")], r["net"]]
                       for a, b in zip(pts, pts[1:]) if math.dist(a, b) > 1e-4]
    F = json.load(open(filled_file)) if filled_file else R
    return {"B": B, "R": R, "pads": pads, "tracks": split_joins(tracks), "vias": list(R.get("vias", [])),
            "holes": list(R.get("holes", [])), "fills": F.get("fills") or []}

def pad_text(p, ox, oy, nets):
    through = p["side"] == "through"
    shape = "rect" if p["shape"] == "rect" else "circle" if abs(p["w"] - p["h"]) < 1e-6 else "oval"
    out = [f'(pad {q(p["pin"].split(".", 1)[1])} {"thru_hole" if through else "smd"} {shape}',
           f'(at {n(p["x"] - ox)} {n(p["y"] - oy)}) (size {n(p["w"])} {n(p["h"])})']
    if through:
        if p.get("slot"):
            long_x = p["w"] > p["h"]
            a, b = (p["slot"], p["hole"]) if long_x else (p["hole"], p["slot"])
            out.append(f"(drill oval {n(a)} {n(b)})")
        else:
            out.append(f'(drill {n(p["hole"])})')
        out.append('(layers "*.Cu" "*.Mask") (remove_unused_layers no)')
    else:
        s = "F" if p["side"] == "top" else "B"
        out.append(f'(layers "{s}.Cu" "{s}.Mask" "{s}.Paste")')
    if p["net"]: out.append(f'(net {nets[p["net"]]} {q(p["net"])})')
    out.append(uid() + ")")
    return " ".join(out)

def footprint(ref, x, y, value, body):
    text = lambda kind, val, layer, hide: (f'(property {q(kind)} {q(val)} (at 0 0 0) (layer "{layer}") {"(hide yes)" if hide else ""} {uid()} '
                                           '(effects (font (size 0.8 0.8) (thickness 0.12))))')
    return (f'(footprint {q("veins:" + ref)} (layer "F.Cu") {uid()} (at {n(x)} {n(y)})\n'
            + text("Reference", ref, "F.SilkS", False) + "\n" + text("Value", value, "F.Fab", True) + "\n"
            + "\n".join(body) + ")")

def board_text(m):
    B, R = m["B"], m["R"]
    names = sorted({x["name"] for x in B["nets"]} | {t[4] for t in m["tracks"]} | {v["net"] for v in m["vias"]} - {""})
    nets = {name: i + 1 for i, name in enumerate(names)}
    out = ['(kicad_pcb (version 20241229) (generator "pcbnew") (generator_version "9.0")',
           '(general (thickness 1.6) (legacy_teardrops no)) (paper "A4")',
           "(layers " + " ".join(f'({i} "{a}" {t})' for i, a, t in LAYERS) + ")",
           "(setup (pad_to_mask_clearance 0.05) (allow_soldermask_bridges_in_footprints no) (tenting front back))",
           '(net 0 "")'] + [f"(net {i} {q(a)})" for a, i in nets.items()]
    values = {p["ref"]: p.get("value", p["type"]) for p in B["parts"]}
    parts = {}
    for p in m["pads"]: parts.setdefault(p["pin"].split(".")[0], []).append(p)
    holes = {}
    for h in m["holes"]: holes.setdefault(h["ref"], []).append(h)
    for ref in sorted(set(parts) | set(holes)):
        ps, hs = parts.get(ref, []), holes.get(ref, [])
        ox, oy = (ps[0]["x"], ps[0]["y"]) if ps else (hs[0]["x"], hs[0]["y"])
        body = [pad_text(p, ox, oy, nets) for p in ps]
        body += [f'(pad "" np_thru_hole circle (at {n(h["x"]-ox)} {n(h["y"]-oy)}) (size {n(h["drill"])} {n(h["drill"])}) '
                 f'(drill {n(h["drill"])}) (layers "*.Cu" "*.Mask") {uid()})' for h in hs]
        out.append(footprint(ref, ox, oy, values.get(ref, ""), body))
    out.append(f'(gr_rect (start 0 0) (end {n(R["width"])} {n(R["height"])}) (stroke (width 0.05) (type default)) (fill no) (layer "Edge.Cuts") {uid()})')
    for a, b, w, layer, net in m["tracks"]:
        out.append(f'(segment (start {n(a[0])} {n(a[1])}) (end {n(b[0])} {n(b[1])}) (width {n(w)}) (layer "{layer}") (net {nets[net]}) {uid()})')
    for v in m["vias"]:
        out.append(f'(via (at {n(v["x"])} {n(v["y"])}) (size {n(v["d"])}) (drill {n(v["drill"])}) (layers "F.Cu" "B.Cu") (net {nets[v["net"]]}) {uid()})')
    xy = lambda pts: " ".join(f"(xy {n(x)} {n(y)})" for x, y in pts)
    pt = lambda ring: [(p["x"], p["y"]) if isinstance(p, dict) else tuple(p) for p in ring]
    board = [(0, 0), (R["width"], 0), (R["width"], R["height"]), (0, R["height"])]
    for net, side in sorted({(f["net"], f["side"]) for f in m["fills"]}):     # one zone for each net and side
        layer = SIDE[side]
        areas = " ".join(f'(filled_polygon (layer "{layer}") (pts {xy(fracture(pt(f["outline"]), [pt(h) for h in f["holes"]]))}))'
                         for f in m["fills"] if (f["net"], f["side"]) == (net, side))
        out.append(f'(zone (net {nets[net]}) (net_name {q(net)}) (layer "{layer}") {uid()} (hatch edge 0.5) '
                   f'(connect_pads (clearance 0.2)) (min_thickness 0.2) (filled_areas_thickness no) '
                   f'(fill yes (thermal_gap 0.3) (thermal_bridge_width 0.5) (island_removal_mode 1) (island_area_min 0)) '
                   f'(polygon (pts {xy(board)})) {areas})')
    return "\n".join(out) + ")\n"

def project(m):
    """Design rules: the clearance and edge of the board, the factory limits of rules/jlcpcb-2layer.json."""
    R = m["R"]
    sev = {k: "ignore" for k in ("lib_footprint_issues", "lib_footprint_mismatch", "missing_courtyard")}
    rules = {"min_clearance": 0.1, "min_track_width": 0.1, "min_copper_edge_clearance": R["edge_clearance"],
             "min_through_hole_diameter": 0.15, "min_via_annular_width": 0.05, "min_via_diameter": 0.25,
             "min_hole_clearance": 0.2, "min_hole_to_hole": 0.2, "max_error": 0.005}
    pro = {"meta": {"filename": "x.kicad_pro", "version": 3},
           "board": {"design_settings": {"rules": rules, "rule_severities": sev}},
           "net_settings": {"meta": {"version": 4}, "classes": [{"name": "Default", "clearance": R["clearance"],
                            "track_width": R["track_width"], "via_diameter": R["via_d"], "via_drill": R["via_drill"]}]}}
    dru = """(version 1)
(rule "JLCPCB pad ring" (constraint annular_width (min 0.18mm)) (condition "A.Type == 'Pad'"))
(rule "JLCPCB pad hole to pad hole" (constraint hole_to_hole (min 0.45mm)) (condition "A.Type == 'Pad' && B.Type == 'Pad'"))
(rule "JLCPCB plated hole to track" (constraint hole_clearance (min 0.28mm)) (condition "A.Type == 'Pad' && A.Pad_Type == 'Through-hole' && B.Type == 'Track'"))
(rule "JLCPCB copper to NPTH" (constraint hole_clearance (min 0.2mm)) (condition "A.Type == 'Pad' && A.Pad_Type == 'NPTH, mechanical'"))
"""
    return json.dumps(pro, indent=1), dru

def write(m, base):
    pro, dru = project(m)
    for suffix, text in ((".kicad_pcb", board_text(m)), (".kicad_pro", pro), (".kicad_dru", dru)):
        open(base + suffix, "w").write(text)
