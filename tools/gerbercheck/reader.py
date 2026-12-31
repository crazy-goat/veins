"""Strict reader for Gerber RS-274X/X2 and Excellon drill files. Written from the format rules only."""
import math, re

class Gerber:
    def __init__(self, text, name=""):
        self.name, self.errors, self.attrs = name, [], {}
        self.apertures, self.macros = {}, {}
        self.objs = []  # (kind, dark, data...)  flash:(x,y,dcode) stroke:(p0,p1,dcode,arc) region:[contours]
        self._parse(text)

    def err(self, msg):
        self.errors.append(f"{self.name}: {msg}")

    def _parse(self, text):
        self.unit = self.fmt = None
        self.pos, self.interp, self.quad, self.dcode = None, None, False, None
        self.dark, self.region, self.contour, self.ended = True, None, [], False
        i, n = 0, len(text)
        while i < n:
            c = text[i]
            if c in "\r\n \t":
                i += 1; continue
            if self.ended:
                self.err("data after M02"); break
            if c == "%":
                j = text.find("%", i + 1)
                if j < 0: self.err("open % command"); break
                body = text[i + 1:j].replace("\n", "").replace("\r", "")
                if not body.endswith("*"): self.err(f"extended command without *: {body[:30]}")
                self._extended(body.split("*")[:-1])
                i = j + 1
            else:
                j = text.find("*", i)
                if j < 0: self.err(f"word without *: {text[i:i+30]!r}"); break
                self._word(text[i:j].replace("\n", "").replace("\r", "")); i = j + 1
        if not self.ended: self.err("M02 missing")
        if self.region is not None: self.err("G36 region not closed by G37")
        if not self.unit: self.err("unit (%MO) missing")
        if not self.fmt: self.err("format (%FS) missing")

    def _extended(self, parts):
        if not parts: self.err("empty % command"); return
        p = parts[0]
        if p.startswith("AM"):
            self.macros[p[2:]] = parts[1:]; return
        for p in parts:
            if p.startswith("FS"):
                m = re.fullmatch(r"FSLAX([1-6])([4-6])Y([1-6])([4-6])", p)
                if not m or m[1] != m[3] or m[2] != m[4]: self.err(f"bad or deprecated format {p}"); continue
                if self.fmt: self.err("second %FS")
                self.fmt = (int(m[1]), int(m[2]))
            elif p.startswith("MO"):
                if p not in ("MOMM", "MOIN"): self.err(f"bad unit {p}"); continue
                if self.unit: self.err("second %MO")
                self.unit = 1.0 if p == "MOMM" else 25.4
            elif p.startswith("AD"):
                self._aperture(p)
            elif p in ("LPD", "LPC"):
                self.dark = p == "LPD"
            elif p[:2] in ("TF", "TA", "TO", "TD"):
                if p[:2] != "TD" and not re.fullmatch(r"T[FAO][._$A-Za-z][._$A-Za-z0-9]*(,[^%*]*)*", p):
                    self.err(f"bad attribute {p}")
                if p.startswith("TF"):
                    f = p[2:].split(",")
                    if f[0] in self.attrs: self.err(f"file attribute twice {f[0]}")
                    self.attrs[f[0]] = f[1:]
            else:
                self.err(f"unknown or unsupported extended command {p[:30]}")

    def _aperture(self, p):
        m = re.fullmatch(r"ADD(\d+)([._$A-Za-z][._$A-Za-z0-9]*)(?:,(.*))?", p)
        if not m: self.err(f"bad AD {p}"); return
        d, t, args = int(m[1]), m[2], m[3]
        try:
            a = [float(v) for v in args.split("X")] if args else []
        except ValueError:
            self.err(f"bad aperture numbers {p}"); return
        if d < 10: self.err(f"aperture code below 10: D{d}")
        if d in self.apertures: self.err(f"aperture D{d} defined twice")
        if not self.unit: self.err("aperture before %MO")
        u = self.unit or 1.0
        if t in "CROP" and len(t) == 1:
            need = {"C": (1, 2), "R": (2, 3), "O": (2, 3), "P": (2, 4)}[t]
            if not need[0] <= len(a) <= need[1]: self.err(f"wrong parameter count {p}"); return
            if t == "C":
                if a[0] < 0: self.err(f"negative diameter {p}")
                shape = ("C", a[0] * u, (a[1] if len(a) > 1 else 0) * u)
            elif t in "RO":
                if min(a[:2]) <= 0: self.err(f"zero size {p}")
                shape = (t, a[0] * u, a[1] * u, (a[2] if len(a) > 2 else 0) * u)
            else:
                shape = ("P", a[0] * u, int(a[1]), a[2] if len(a) > 2 else 0, (a[3] if len(a) > 3 else 0) * u)
        elif t in self.macros:
            shape = ("M", self._macro(t, a, u))
        else:
            self.err(f"undefined aperture template {t}"); return
        self.apertures[d] = shape

    def _macro(self, name, args, u):
        """Return a list of (exposure, kind, data) in mm."""
        var = {i + 1: v for i, v in enumerate(args)}
        def ev(e):
            e2 = re.sub(r"\$(\d+)", lambda m: f"({var.get(int(m[1]), 0)})", e).replace("x", "*").replace("X", "*")
            if not re.fullmatch(r"[0-9.+\-*/() ]+", e2): self.err(f"bad macro expression {e}"); return 0.0
            return float(eval(e2))
        out = []
        for line in self.macros[name]:
            line = line.strip()
            if line.startswith("0"): continue
            if line.startswith("$"):
                k, e = line.split("=", 1); var[int(k[1:])] = ev(e); continue
            f = [ev(x) for x in line.split(",")]
            code = int(f[0])
            def rot(x, y, ang):
                r = math.radians(ang)
                return ((x * math.cos(r) - y * math.sin(r)) * u, (x * math.sin(r) + y * math.cos(r)) * u)
            if code == 1:
                out.append((f[1], "disc", (rot(f[3], f[4], f[5] if len(f) > 5 else 0), f[2] * u / 2)))
            elif code == 4:
                k = int(f[2]); pts = [(f[3 + 2 * i], f[4 + 2 * i]) for i in range(k + 1)]
                if pts[0] != pts[-1]: self.err("macro outline not closed")
                out.append((f[1], "poly", [rot(x, y, f[3 + 2 * (k + 1)]) for x, y in pts]))
            elif code == 20:
                _, ex, w, x0, y0, x1, y1, ang = f
                l = math.hypot(x1 - x0, y1 - y0) or 1
                nx, ny = -(y1 - y0) / l * w / 2, (x1 - x0) / l * w / 2
                out.append((ex, "poly", [rot(x, y, ang) for x, y in ((x0+nx, y0+ny), (x1+nx, y1+ny), (x1-nx, y1-ny), (x0-nx, y0-ny))]))
            elif code == 21:
                _, ex, w, h, x, y, ang = f
                out.append((ex, "poly", [rot(x + sx * w / 2, y + sy * h / 2, ang) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]))
            else:
                self.err(f"unsupported macro primitive {code}")
        return out

    def _word(self, w):
        if w.startswith("G04"): return
        if w == "M02":
            self.ended = True; return
        m = re.fullmatch(r"(G\d+)?((?:[XYIJ][+-]?\d+)*)(D\d+)?", w)
        if not w or not m: self.err(f"unknown word {w!r}"); return
        g, coords, d = m[1], m[2], m[3]
        if g:
            gn = int(g[1:])
            if gn in (1, 2, 3):
                self.interp = gn
                if coords or d: self.err(f"deprecated combined word {w}")
            else:
                if coords or d: self.err(f"G code with data {w}"); return
                if gn == 75: self.quad = True
                elif gn == 36:
                    if self.region is not None: self.err("G36 inside region")
                    self.region, self.contour = [], []
                elif gn == 37:
                    if self.region is None: self.err("G37 without G36"); return
                    self._close()
                    if not self.region: self.err("empty region")
                    self.objs.append(("region", self.dark, self.region)); self.region = None
                else: self.err(f"unknown or deprecated code {g}")
                return
            if not coords and not d: return
        dn = int(d[1:]) if d else None
        if dn is not None and dn >= 10:
            if coords: self.err(f"coordinates with aperture select {w}")
            if self.region is not None: self.err("aperture change inside region")
            if dn not in self.apertures: self.err(f"undefined aperture D{dn}")
            self.dcode = dn; return
        if dn not in (1, 2, 3): self.err(f"operation without D01/D02/D03: {w}"); return
        if not self.fmt or not self.unit: self.err("coordinates before format or unit"); return
        val = {}
        for k, v in re.findall(r"([XYIJ])([+-]?\d+)", coords):
            if k in val: self.err(f"{k} twice in {w}")
            if len(v.lstrip("+-")) > sum(self.fmt): self.err(f"too many digits {w}")
            val[k] = int(v) / 10 ** self.fmt[1] * self.unit
        if self.pos is None and ("X" not in val or "Y" not in val) and dn != 3:
            self.err(f"first point incomplete {w}")
        p0 = self.pos or (0.0, 0.0)
        p1 = (val.get("X", p0[0]), val.get("Y", p0[1]))
        if ("I" in val or "J" in val) and not (dn == 1 and self.interp in (2, 3)):
            self.err(f"I/J without arc {w}")
        if dn == 2:
            if self.region is not None: self._close(); self.contour = [p1]
        elif dn == 1:
            if self.pos is None: self.err("D01 without current point")
            if self.interp is None: self.err("D01 before G01/G02/G03"); self.interp = 1
            pts = [p0, p1]
            if self.interp != 1:
                if not self.quad: self.err("arc without G75")
                if "I" not in val and "J" not in val: self.err("arc without I/J")
                pts = self._arc(p0, p1, val.get("I", 0), val.get("J", 0), self.interp == 3)
            if self.region is not None:
                if not self.contour: self.contour = [p0]
                self.contour += pts[1:]
            else:
                a = self.apertures.get(self.dcode)
                if not a: self.err("D01 without aperture")
                elif a[0] != "C": self.err(f"stroke with a non-circle aperture D{self.dcode}")
                elif a[2]: self.err("stroke with a holed aperture")
                for q0, q1 in zip(pts, pts[1:]):
                    self.objs.append(("stroke", self.dark, q0, q1, self.dcode))
        else:
            if self.region is not None: self.err("D03 inside region")
            elif self.dcode not in self.apertures: self.err("flash without aperture")
            else: self.objs.append(("flash", self.dark, p1, self.dcode))
        self.pos = None if (dn == 3 and False) else p1

    def _arc(self, p0, p1, i, j, ccw):
        cx, cy = p0[0] + i, p0[1] + j
        r0, r1 = math.hypot(p0[0] - cx, p0[1] - cy), math.hypot(p1[0] - cx, p1[1] - cy)
        if abs(r0 - r1) > 0.005: self.err(f"arc radius differs {r0:.4f}/{r1:.4f}")
        a0, a1 = math.atan2(p0[1] - cy, p0[0] - cx), math.atan2(p1[1] - cy, p1[0] - cx)
        sw = (a1 - a0) % (2 * math.pi) if ccw else -((a0 - a1) % (2 * math.pi))
        if p0 == p1: sw = 2 * math.pi if ccw else -2 * math.pi
        k = max(2, int(abs(sw) * r0 / 0.05) + 1)
        return [p0] + [(cx + r0 * math.cos(a0 + sw * t / k), cy + r0 * math.sin(a0 + sw * t / k)) for t in range(1, k)] + [p1]

    def _close(self):
        c = self.contour
        if c:
            if len(c) < 4: self.err(f"region contour with {len(c)} points")
            elif math.dist(c[0], c[-1]) > 1e-6: self.err(f"open region contour at {c[0]} / {c[-1]}")
            self.region.append(c)
        self.contour = []


class Drill:
    def __init__(self, text, name=""):
        self.name, self.errors, self.attrs = name, [], {}
        self.tools, self.holes = {}, []  # holes: (p0, p1, diameter)  p0 == p1 for a round hole
        self._parse(text)

    def err(self, msg):
        self.errors.append(f"{self.name}: {msg}")

    def _parse(self, text):
        unit = None
        header, started, ended, tool = False, False, False, None
        x = y = None
        num = r"[+-]?(?:\d+\.\d*|\.\d+|\d+)"
        for raw in text.splitlines():
            s = raw.strip()
            if not s: continue
            if ended: self.err(f"data after M30: {s}"); break
            if s.startswith(";"):
                m = re.match(r";\s*#@!\s*TF(\.\w+),?(.*)", s)
                if m: self.attrs[m[1]] = m[2].rstrip("*").split(",")
                continue
            if s == "M48":
                if header or started: self.err("second M48")
                header = started = True
            elif header:
                m = re.fullmatch(rf"T(\d+)(?:F\d+)?(?:S\d+)?C({num})", s)
                if re.fullmatch(r"(METRIC|INCH)(,(LZ|TZ))?(,0+\.0+)?", s):
                    if unit: self.err("unit twice")
                    unit = 1.0 if s.startswith("METRIC") else 25.4
                elif s == "FMAT,2": pass
                elif m:
                    if not unit: self.err("tool before unit")
                    if int(m[1]) in self.tools: self.err(f"tool T{m[1]} twice")
                    self.tools[int(m[1])] = float(m[2]) * (unit or 1)
                elif s in ("%", "M95"): header = False
                else: self.err(f"unknown header line {s!r}")
            else:
                if not started: self.err(f"line before M48: {s!r}")
                if s in ("G90", "G05"): continue
                if s == "M30": ended = True; continue
                m = re.fullmatch(r"T(\d+)", s)
                if m:
                    tool = int(m[1])
                    if tool and tool not in self.tools: self.err(f"undefined tool T{tool}")
                    continue
                m = re.fullmatch(rf"(?:X({num}))?(?:Y({num}))?(?:G85(?:X({num}))?(?:Y({num}))?)?", s)
                if m and (m[1] or m[2]):
                    g = m.groups()
                    for v in g:
                        if v and "." not in v: self.err(f"coordinate without decimal point {s!r} (format unknown)")
                    u = unit or 1
                    x = float(g[0]) * u if g[0] else x
                    y = float(g[1]) * u if g[1] else y
                    if x is None or y is None: self.err(f"incomplete first hole {s!r}"); continue
                    if tool not in self.tools: self.err(f"hole without tool {s!r}"); continue
                    p0 = (x, y)
                    if "G85" in s:
                        x = float(g[2]) * u if g[2] else x
                        y = float(g[3]) * u if g[3] else y
                    self.holes.append((p0, (x, y), self.tools[tool]))
                else:
                    self.err(f"unknown line {s!r}")
        if not started: self.err("M48 missing")
        if header: self.err("header not closed")
        if not unit: self.err("unit (METRIC/INCH) missing")
        if not ended: self.err("M30 missing")
