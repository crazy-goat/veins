"""Pixel pictures without libraries: one bytearray per layer, runs for the connected areas, PNG output."""
import math, struct, zlib

class Raster:
    def __init__(self, box, ppm):
        self.x0, self.y0, x1, y1 = box
        self.ppm = ppm
        self.w, self.h = int(math.ceil((x1 - self.x0) * ppm)), int(math.ceil((y1 - self.y0) * ppm))
        self.d = bytearray(self.w * self.h)
        self.outside = 0

    # pixel row r has its centre at y = y0 + (h - r - 0.5) / ppm  (y up, as in Gerber)
    def rows(self, ya, yb):
        r0 = math.ceil(self.h - 0.5 - (yb - self.y0) * self.ppm)
        r1 = math.floor(self.h - 0.5 - (ya - self.y0) * self.ppm)
        for r in range(max(r0, 0), min(r1, self.h - 1) + 1):
            yield r, self.y0 + (self.h - r - 0.5) / self.ppm

    def span(self, r, xa, xb, v):
        a = max(math.ceil((xa - self.x0) * self.ppm - 0.5), 0)
        b = min(math.floor((xb - self.x0) * self.ppm - 0.5), self.w - 1)
        if b >= a: self.d[r * self.w + a:r * self.w + b + 1] = bytes([v]) * (b - a + 1)

    def poly(self, contours, v=1):
        edges = [(p, q) for c in contours for p, q in zip(c, c[1:] + c[:1]) if p[1] != q[1]]
        if not edges: return
        ys = [p[1] for e in edges for p in e]
        for r, y in self.rows(min(ys), max(ys)):
            xs = sorted(p[0] + (y - p[1]) * (q[0] - p[0]) / (q[1] - p[1])
                        for p, q in edges if (p[1] <= y) != (q[1] <= y))
            for a, b in zip(xs[::2], xs[1::2]): self.span(r, a, b, v)

    def capsule(self, p, q, rad, v=1):
        """A line with round ends; p == q gives a disc. It is convex, so each row is one span."""
        dx, dy = q[0] - p[0], q[1] - p[1]
        l = math.hypot(dx, dy)
        quad = []
        if l:
            nx, ny = -dy / l * rad, dx / l * rad
            quad = [(p[0]+nx, p[1]+ny), (q[0]+nx, q[1]+ny), (q[0]-nx, q[1]-ny), (p[0]-nx, p[1]-ny)]
        for r, y in self.rows(min(p[1], q[1]) - rad, max(p[1], q[1]) + rad):
            xs = []
            for c in (p, q):
                t = rad * rad - (y - c[1]) ** 2
                if t >= 0: xs += [c[0] - math.sqrt(t), c[0] + math.sqrt(t)]
            for a, b in zip(quad, quad[1:] + quad[:1]):
                if a[1] != b[1] and min(a[1], b[1]) <= y <= max(a[1], b[1]):
                    xs.append(a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1]))
            if xs: self.span(r, min(xs), max(xs), v)

    def flash(self, p, ap, v=1):
        x, y = p
        t = ap[0]
        if t == "C":
            self.capsule(p, p, ap[1] / 2, v); hole = ap[2]
        elif t == "R":
            w, h = ap[1] / 2, ap[2] / 2; hole = ap[3]
            self.poly([[(x-w, y-h), (x+w, y-h), (x+w, y+h), (x-w, y+h)]], v)
        elif t == "O":
            w, h = ap[1], ap[2]; hole = ap[3]
            d = (w - h) / 2
            if d >= 0: self.capsule((x-d, y), (x+d, y), h / 2, v)
            else: self.capsule((x, y+d), (x, y-d), w / 2, v)
        elif t == "P":
            hole = ap[4]
            self.poly([[(x + ap[1]/2 * math.cos(math.radians(ap[3]) + 2*math.pi*i/ap[2]),
                         y + ap[1]/2 * math.sin(math.radians(ap[3]) + 2*math.pi*i/ap[2])) for i in range(ap[2])]], v)
        else:
            hole = 0
            for ex, kind, data in ap[1]:
                vv = v if ex else 0
                if kind == "disc": c = (x + data[0][0], y + data[0][1]); self.capsule(c, c, data[1], vv)
                else: self.poly([[(x + a, y + b) for a, b in data]], vv)
        if hole: self.capsule(p, p, hole / 2, 0)

    def draw(self, g):
        for o in g.objs:
            v = 1 if o[1] else 0
            if o[0] == "flash": self.flash(o[2], g.apertures[o[3]], v)
            elif o[0] == "stroke":
                a = g.apertures.get(o[4])
                if a and a[0] == "C": self.capsule(o[2], o[3], a[1] / 2, v)
            else:
                for c in o[2]: self.poly([c], v)
        return self

    def at(self, p):
        c = int((p[0] - self.x0) * self.ppm)
        r = self.h - 1 - int((p[1] - self.y0) * self.ppm)
        return r * self.w + c if 0 <= c < self.w and 0 <= r < self.h else None

    def area_mm2(self):
        return self.d.count(1) / self.ppm ** 2


class Regions:
    """4-connected areas of pixels with value `v`, built from the runs of each row."""
    def __init__(self, ras, v=1):
        self.ras, self.parent, self.rows = ras, [], []
        w, d, par = ras.w, ras.d, self.parent
        other = 1 - v
        prev = []
        for r in range(ras.h):
            base, end, cur, i = r * w, r * w + w, [], r * w
            while True:
                a = d.find(v, i, end)
                if a < 0: break
                b = d.find(other, a, end)
                if b < 0: b = end
                cur.append((a - base, b - base, len(par))); par.append(len(par)); i = b
            k = 0
            for a, b, n in cur:
                while k < len(prev) and prev[k][1] <= a: k += 1
                j = k
                while j < len(prev) and prev[j][0] < b:
                    self.union(n, prev[j][2]); j += 1
            self.rows.append(cur); prev = cur

    def find(self, n):
        p = self.parent
        while p[n] != n:
            p[n] = p[p[n]]; n = p[n]
        return n

    def union(self, a, b):
        a, b = self.find(a), self.find(b)
        if a != b: self.parent[b] = a

    def label(self, p):
        i = self.ras.at(p)
        if i is None: return None
        r, c = divmod(i, self.ras.w)
        for a, b, n in self.rows[r]:
            if a <= c < b: return self.find(n)
        return None

    def areas(self):
        """id -> (pixel count, one sample point, touches the picture border)"""
        out, ras = {}, self.ras
        for r, runs in enumerate(self.rows):
            for a, b, n in runs:
                k = self.find(n)
                cnt, pt, edge = out.get(k, (0, None, False))
                pt = pt or (ras.x0 + (a + .5) / ras.ppm, ras.y0 + (ras.h - r - .5) / ras.ppm)
                out[k] = (cnt + b - a, pt, edge or a == 0 or b == ras.w or r == 0 or r == ras.h - 1)
        return out


def png(path, w, h, rgb):
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    raw = b"".join(b"\0" + bytes(rgb[r * w * 3:(r + 1) * w * 3]) for r in range(h))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))
