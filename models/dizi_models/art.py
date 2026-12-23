"""Engraving artwork as flat outlines in mm: x along the flute, y round it (y = 0 is the front line).

The drawings are made here from curves; nothing is traced or copied. The writing uses outlines of
Ma Shan Zheng (SIL Open Font License, fonts/OFL.txt).
Poem: 谁家玉笛暗飞声, Li Bai (701-762), first line of 春夜洛城闻笛.
"""
from functools import lru_cache
import numpy as np
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, MultiPolygon, box
from shapely.ops import unary_union
from .layout import ROOT

POEM = "谁家玉笛暗飞声"
LINE = 0.66                       # line width, wide enough for a 0.4 mm nozzle
FONT = ROOT / "fonts" / "MaShanZheng-subset.ttf"


def spline(pts, n=14):
    """Smooth curve through points (centripetal Catmull-Rom)."""
    P = np.asarray(pts, float)
    if len(P) < 3:
        return P
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for a, b, c, d in zip(P, P[1:], P[2:], P[3:]):
        t0 = 0; t1 = t0 + np.linalg.norm(b - a) ** .5; t2 = t1 + np.linalg.norm(c - b) ** .5; t3 = t2 + np.linalg.norm(d - c) ** .5
        t = np.linspace(t1, t2, n, endpoint=False)[:, None]
        A1 = (t1 - t) / (t1 - t0) * a + (t - t0) / (t1 - t0) * b
        A2 = (t2 - t) / (t2 - t1) * b + (t - t1) / (t2 - t1) * c
        A3 = (t3 - t) / (t3 - t2) * c + (t - t2) / (t3 - t2) * d
        B1 = (t2 - t) / (t2 - t0) * A1 + (t - t0) / (t2 - t0) * A2
        B2 = (t3 - t) / (t3 - t1) * A2 + (t - t1) / (t3 - t1) * A3
        out.append((t2 - t) / (t2 - t1) * B1 + (t - t1) / (t2 - t1) * B2)
    return np.vstack(out + [P[-2:-1]])


def brush(pts, w0, w1=None, n=14):
    """Stroke whose width runs from w0 to w1."""
    c = spline(pts, n); w1 = w0 if w1 is None else w1
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]); s = s / s[-1]
    w = w0 + (w1 - w0) * s
    disks = [Point(p).buffer(v / 2, 10) for p, v in zip(c, w)]
    return unary_union([unary_union([a, b]).convex_hull for a, b in zip(disks, disks[1:])])


def place(g, x, y, rot=0.0, s=1.0, flip=False):
    if flip:
        g = affinity.scale(g, 1, -1, origin=(0, 0))
    return affinity.translate(affinity.rotate(affinity.scale(g, s, s, origin=(0, 0)), rot, origin=(0, 0)), x, y)


# ------------------------------------------------------------------ writing

@lru_cache
def _font():
    f = TTFont(FONT); return f, f.getGlyphSet(), f.getBestCmap(), f["head"].unitsPerEm


def glyph(ch):
    """Outline of one character in em units, centred on its own box."""
    f, gs, cmap, em = _font()
    pen = DecomposingRecordingPen(gs); gs[cmap[ord(ch)]].draw(pen)
    loops, cur = [], []
    for op, a in pen.value:
        if op == "moveTo": cur = [a[0]]
        elif op == "lineTo": cur.append(a[0])
        elif op == "qCurveTo":
            p0 = cur[-1]; q = list(a)
            for i in range(len(q) - 1):
                c = q[i]; e = q[i + 1] if i == len(q) - 2 else ((q[i][0] + q[i + 1][0]) / 2, (q[i][1] + q[i + 1][1]) / 2)
                cur += [((1 - t) ** 2 * p0[0] + 2 * t * (1 - t) * c[0] + t * t * e[0],
                         (1 - t) ** 2 * p0[1] + 2 * t * (1 - t) * c[1] + t * t * e[1]) for t in np.linspace(0, 1, 6)[1:]]
                p0 = e
        elif op == "curveTo":
            p0, (c1, c2, e) = cur[-1], a
            cur += [tuple((1 - t) ** 3 * np.array(p0) + 3 * t * (1 - t) ** 2 * np.array(c1) + 3 * t * t * (1 - t) * np.array(c2) + t ** 3 * np.array(e))
                    for t in np.linspace(0, 1, 8)[1:]]
        elif op in ("closePath", "endPath") and len(cur) > 2: loops.append(np.array(cur))
    area = lambda p: 0.5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
    main = np.sign(max((area(p) for p in loops), key=abs))
    solid = unary_union([Polygon(p).buffer(0) for p in loops if np.sign(area(p)) == main])
    holes = [Polygon(p).buffer(0) for p in loops if np.sign(area(p)) != main]
    g = affinity.scale(solid.difference(unary_union(holes)) if holes else solid, 1 / em, 1 / em, origin=(0, 0))
    x0, y0, x1, y1 = g.bounds
    return affinity.translate(g, -(x0 + x1) / 2, -(y0 + y1) / 2)


def column(text, x0, pitch, size, y=0.0):
    """Characters one below the other from the head downwards, read with the head end up."""
    out = []
    for i, ch in enumerate(text):
        g = affinity.scale(glyph(ch), size, size, origin=(0, 0)).buffer(0.03)
        out.append(affinity.translate(affinity.rotate(g, 90, origin=(0, 0)), x0 + (i + .5) * pitch, y))
    return unary_union(out)


# ------------------------------------------------------------------ plum blossom

def blossom(r=3.0, turn=0.0):
    petals = unary_union([Point(r * .56 * np.cos(t), r * .56 * np.sin(t)).buffer(r * .47, 24)
                          for t in np.radians(turn) + np.arange(5) * 2 * np.pi / 5])
    ring = petals.buffer(-0.02).exterior.buffer(LINE / 2)
    t = np.radians(turn + 36) + np.arange(5) * 2 * np.pi / 5
    stamens = [Point(r * .36 * np.cos(q), r * .36 * np.sin(q)).buffer(.27) for q in t]
    return unary_union([ring, Point(0, 0).buffer(.42)] + stamens)


def bud(p, q, r=1.15):
    """Closed bud at q on a short stem from p."""
    return unary_union([Point(q).buffer(r, 20), brush([p, q], .95, .7)])


def plum(L, W, keep_out):
    """A branch that climbs beside the writing and reaches the front above it."""
    f = L / 110; P = lambda x, y: (x * f, y * W / 38); s = min(1, f + .12)
    g = [brush([P(106, 28), P(90, 22.5), P(76, 24), P(60, 18), P(44, 19), P(30, 14.5), P(17, 15.5), P(8, 11)], 2.4, .9),
         brush([P(76, 23.8), P(66, 29), P(54, 28.5), P(43, 32)], 1.5, .7),
         brush([P(60, 18), P(53, 13), P(46, 12)], 1.2, .7),
         brush([P(17, 15.5), P(11, 21), P(3.5, 22)], 1.0, .7),
         brush([P(92, 23), P(86, 16.5), P(79, 15)], 1.2, .7),
         brush([P(98, 25.5), P(92, 31), P(84, 33)], 1.2, .7)]
    fl = [(15.5, 5.5, 3.3, 10), (6, 11, 3.0, 40), (44.5, 11.6, 3.0, 25), (41, 32.2, 3.0, 60), (57, 28.6, 2.9, 5), (77.5, 14.8, 3.0, 50), (33, 17.4, 2.8, 20), (82, 33.2, 2.9, 30)]
    front = Point(*P(15.5, 5.5)).buffer(3.6 * s).intersects(keep_out)
    if not front:
        g.append(brush([P(30, 14.5), P(24, 8.5), P(16, 6), P(9, 0)], 1.25, .7))
    clear, flowers = [], []
    for x, y, r, t in fl:
        c = Point(*P(x, y)); d = c.buffer(r * s * 1.10)
        if not d.intersects(keep_out):
            clear.append(d); flowers.append(place(blossom(r * s, t), *P(x, y)))
    buds = [bud(P(*p), P(*q), 1.15 * s) for p, q in ([] if front else [((9.5, .5), (7, -2.6))]) + [((4.5, 22), (2.4, 22)), ((69, 21.6), (66, 17.6)), ((50, 18.6), (47, 22.6)), ((22, 15.2), (19.5, 11.8)), ((70, 27), (68, 31.6)), ((88, 18.5), (84.5, 20.4))]]
    return unary_union([unary_union(g + buds).difference(unary_union(clear))] + flowers)


# ------------------------------------------------------------------ bamboo

def leaf(l=9.0, w=1.7, bend=0.0):
    """Lance-shaped leaf from the origin along +x with a fine tip."""
    t = np.linspace(0, 1, 30); e = w / 2 * np.sin(np.pi * t ** .7) ** .9 * (1 - .15 * t); m = bend * l * t * t
    return Polygon(np.vstack([np.c_[t * l, m + e + .05], np.c_[t[::-1] * l, (m - e)[::-1] - .05]])).buffer(.13)


def spray(base, tip, kinds, s=1.0):
    """A twig from a node of the culm; leaves hang from its end, down the flute (+x)."""
    b, t = np.array(base, float), np.array(tip, float); out = [brush([b, (b + t) / 2 + [-.5, 0], t], .8, .6)]
    d = (t - b) / np.linalg.norm(t - b)
    for i, (ang, l, bend) in enumerate(kinds):
        out.append(place(leaf(l * s, 1.7 * s ** .5, bend), *(t - d * i * 1.9 + [.4, 0]), ang))
    return unary_union(out)


HANG = ((14, 12.5, .06), (-24, 12, .06), (40, 9.5, -.1))
FAN = ((-4, 12, .08), (30, 11, -.06))
PAIR = ((8, 11, .05), (-34, 8.5, .1))


def culm(pts, w, nodes):
    """A bamboo stem in short strokes with a gap and a small ridge at every node."""
    c = LineString(spline(pts, 30)); cut = [0] + list(nodes) + [1]; out = []
    for i, (u, v) in enumerate(zip(cut, cut[1:])):
        a, b = u * c.length + .4, v * c.length - .4
        p = [c.interpolate(q) for q in np.linspace(a, b, 24)]
        width = w * (1 - .3 * (1 - (u + v) / 2))
        seg = LineString(p).buffer(width / 2, cap_style="flat")
        out.append(seg)
        for q in ((a, b) if 0 < i < len(cut) - 2 else (a,) if i else (b,)):       # flare at the nodes
            m = c.interpolate(q); out.append(m.buffer(width / 2 + .4).intersection(seg.buffer(.4)))
    return unary_union(out)


def bamboo(L, W, keep_out):
    f = L / 110; P = lambda x, y: (x * f, y * W / 38); s = max(.8, min(1, f + .1))
    A = [P(109, 21), P(74, 18.5), P(38, 20.5), P(2, 16.5)]; B = [P(109, -25), P(80, -23), P(50, -25), P(22, -22)]
    na, nb = (.22, .46, .68, .87), (.25, .52, .78)
    ca, cb = LineString(spline(A, 30)), LineString(spline(B, 30))
    at = lambda c, u: np.array(c.interpolate(u, normalized=True).coords[0])
    sp = [(ca, na[3], (-6.5, -7.5), HANG), (ca, na[3], (-1, 7), FAN), (ca, na[2], (-6, 7.5), PAIR), (ca, na[1], (-6.5, -7), FAN),
          (ca, na[1], (-3, 7.5), HANG), (ca, na[0], (-6, -7), PAIR), (cb, nb[2], (-7, 7), HANG), (cb, nb[2], (-2, -7), PAIR),
          (cb, nb[1], (-6, 7), FAN), (cb, nb[1], (-3, -7), HANG), (cb, nb[0], (-6, 7), PAIR)]
    sprays = []
    for c, u, d, k in sp:
        b = at(c, u + .012); g = spray(b, b + np.array(d) * s, k, s)
        if not g.intersects(keep_out):
            sprays.append(g)
    leaves = unary_union(sprays)
    return unary_union([unary_union([culm(A, 1.9, na), culm(B, 1.7, nb)]).difference(leaves.difference(unary_union([culm(A, 1.9, na), culm(B, 1.7, nb)]).buffer(.9)).buffer(.5)), leaves])


# ------------------------------------------------------------------ cloud

def curl(cx, cy, r, turns, start, hand):
    t = np.linspace(0, 1, 70); a = np.radians(start) + hand * 2 * np.pi * turns * t; q = r * (1 - .84 * t ** .8)
    return np.c_[cx + q * np.cos(a), cy + q * np.sin(a)]


def cloud(s=1.0, tail=1.0):
    """Ruyi cloud: two large curls turned towards each other under a small one, and a long tail."""
    st = lambda p: LineString(np.asarray(p) * s).buffer(LINE / 2, 8)
    tl = lambda p, a, b: brush(np.asarray(p, float) * s, a, b)
    parts = [st(curl(-3.3, 2.9, 2.9, 1.45, -90, -1)), st(curl(3.3, 2.9, 2.9, 1.45, -90, 1)),
             st(curl(.2, 6.6, 2.1, 1.35, 215, -1)),
             tl([(-3.3, 0), (0, .25), (3.3, 0)] + [(3.3 + (x - 3.3) * tail, y) for x, y in ((8, -.2), (13, 1.2), (19, .4), (24, 1.6))], LINE, .5),
             tl([(-4.5, -1.6), (1, -1.55)] + [(1 + (x - 1) * tail, y) for x, y in ((7, -1.9), (12, -.7), (17, -1.4))], .5, .5),
             tl([(-13, 1.3), (-9.5, .1), (-6.5, 1.2)], .5, LINE)]
    return unary_union(parts)


def clouds(L, W, keep_out):
    f = L / 110; P = lambda x, y: (x * f, y * W / 38); s = max(.95, min(1.06, f + .06))
    pos = [(17, 12.5, 1, 1), (66, 13.5, .95, 1), (40, 26, .8, .9), (88, 27, .85, .7),
           (30, -12.5, .95, 1), (80, -13.5, .95, .8), (15, -25, .8, .8), (57, -26, .85, .9)]
    if f < .7:                                     # short flute: fewer clouds instead of smaller ones
        pos = [(20, 12.5, .95, .75), (77, 13, .9, .7), (48, 27.5, .9, .8), (48, -13, .95, .8), (17, -26, .9, .7), (82, -26.5, .9, .6)]
    return unary_union([place(cloud(s * q, t), *P(x, y), flip=y < 0) for x, y, q, t in pos])


# ------------------------------------------------------------------ key fret

def fret_band(x0, C, h=6.2):
    """Interlocking square spirals between two border lines, a whole number round the flute."""
    n = int(round(C / 7.4)); p = C / n; u = (h - 2 * 1.35) / 4
    out = [box(x0, -C / 2, x0 + LINE, C / 2), box(x0 + h - LINE, -C / 2, x0 + h, C / 2)]
    v = p / 6.0
    for i in range(n):
        y = -C / 2 + i * p; b = x0 + 1.35
        # square spiral: up the left side, across, down, back in
        q = [(0, 0), (4, 0), (4, 4.6), (1, 4.6), (1, 1.75), (2.55, 1.75), (2.55, 3.1)]
        out.append(LineString([(b + s * u, y + .7 * v + t * v) for s, t in q]).buffer(LINE / 2, cap_style="square", join_style="mitre"))
    return unary_union(out)


# ------------------------------------------------------------------

def head_art(L, pattern):
    """All engraving on the head section of layout L, in flute coordinates (x, y)."""
    if pattern == "plain":
        return None
    x0, x1 = L.canvas; C = 2 * np.pi * L.R; W = C / 2 - .8; Lc = x1 - x0
    pitch = min(10.8, (Lc - (15 if pattern == "fret" else 6)) / 7); size = min(pitch * .93, 9.7)
    tx = (x0 + x1) / 2 - 3.5 * pitch + (0 if pattern == "fret" else min(4 * Lc / 110 + 5, Lc / 2 - 3.5 * pitch))
    text = column(POEM, tx, pitch, size)
    if pattern == "fret":
        art = unary_union([fret_band(x0, C), fret_band(x1 - 6.2, C)])
    else:
        free = text.convex_hull.buffer(.9)
        draw = {"plum": plum, "bamboo": bamboo, "cloud": clouds}[pattern]
        art = affinity.translate(draw(Lc, W, affinity.translate(free, -x0, 0)), x0, 0)
        art = art.intersection(box(x0, -W, x1, W)).difference(free)
    g = unary_union([art, text])
    return tidy(g)


def key_art(L):
    """Key letter on the lower section, readable with the head end up."""
    s = 6.4
    return tidy(column(L.key, L.letter_x - s / 2, s, 6.6))


def tidy(g):
    """Drop specks and slivers a printer cannot make."""
    g = g.buffer(-.12).buffer(.12).simplify(.012)
    gs = g.geoms if isinstance(g, MultiPolygon) else [g]
    return MultiPolygon([Polygon(p.exterior, [r for r in p.interiors if Polygon(r).area > .05]) for p in gs if p.area > .15])
