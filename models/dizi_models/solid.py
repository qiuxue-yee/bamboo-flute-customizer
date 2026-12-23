"""Printable solids, built with the Manifold kernel (its booleans always return a closed, valid mesh)."""
from dataclasses import replace
import numpy as np
from manifold3d import CrossSection, Manifold, Mesh64, OpType
from shapely.geometry import MultiPolygon, box
from shapely.geometry.polygon import orient
from shapely.affinity import translate
from shapely.ops import unary_union
from . import art
from .layout import (CLEAR, END_GAP, LAP, ENGRAVE, ROUND, PLUG_LEN, PLUG_CLEAR, ORING, Hole, layout)
from .surface import height, stations

NT = 216          # facets round the tube
TOL = 0.010       # mm, flat areas are merged within this distance
LIP = 0.5         # flat ring left at the tip of a tenon


def mesh(v, f):
    m = Manifold(Mesh64(np.asarray(v, np.float64), np.asarray(f, np.uint64)))
    assert m.status().name == "NoError", m.status()
    return m


def tube_of_rings(P):
    """Closed solid from rings of points P[i, j] ordered along the axis; fan caps at both ends."""
    n, m = P.shape[:2]; i, j = np.meshgrid(np.arange(n - 1), np.arange(m), indexing="ij"); k = (j + 1) % m
    a, b, c, d = i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j
    f = np.concatenate([np.stack([a, c, b], -1).reshape(-1, 3), np.stack([a, d, c], -1).reshape(-1, 3)])
    v = np.vstack([P.reshape(-1, 3), P[0].mean(0), P[-1].mean(0)]); j = np.arange(m); k = (j + 1) % m
    f = np.concatenate([f, np.stack([np.full(m, n * m), j, k], -1), np.stack([np.full(m, n * m + 1), (n - 1) * m + k, (n - 1) * m + j], -1)])
    vol = np.einsum("ij,ij->i", v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])).sum()
    return mesh(v, f if vol > 0 else f[:, ::-1])


def cyl_points(x, r, th):
    return np.stack([np.broadcast_to(x, np.shape(r)), -np.sin(th) * r, np.cos(th) * r], -1)


def outside(L, x0, x1, step=0.6, nt=NT):
    x = stations(L, x0, x1, step); th = np.arange(nt) * 2 * np.pi / nt
    X, T = np.meshgrid(x, th, indexing="ij")
    return tube_of_rings(cyl_points(X, L.R + height(L, X, T), T))


def turned(profile, nt=NT):
    """Solid of revolution about the x axis from (x, r) points."""
    p = np.array(profile, float); th = np.arange(nt) * 2 * np.pi / nt
    X, T = np.meshgrid(p[:, 0], th, indexing="ij")
    return tube_of_rings(cyl_points(X, np.broadcast_to(p[:, 1:2], X.shape), T))


def ring_cut(x0, x1, r_in, r_out, side=0.0):
    """Material to take away for a groove; side is the axial run of its flanks."""
    return turned([(x0 - side, r_out), (x1 + side, r_out)]) - turned([(x0 - side - 1, r_out), (x0 - side, r_out), (x0, r_in), (x1, r_in), (x1 + side, r_out), (x1 + side + 1, r_out)])


def tenon(L, x0, d):
    """Tenon from its shoulder x0, with a 45 degree nose and a groove for thread or PTFE tape."""
    r, t = L.tenon_r, x0 + d; c = r - L.a - LIP
    w = min(5.0, 0.32 * d); g1 = t - c - 1.8; g0 = g1 - w
    # starts one millimetre inside the shoulder so that the union is solid
    return turned([(x0 - 1, r), (g0, r), (g0 + LAP, r - LAP), (g1 - LAP, r - LAP), (g1, r), (t - c, r), (t, L.a + LIP)])


def bore(L, x0, x1):
    return turned([(x0, L.a), (x1, L.a)])


def socket(L, x0, d):
    r, t = L.socket_r, x0 + d + END_GAP; c = r - L.a - LIP
    return turned([(x0 - 1, r + .5), (x0, r + .5), (x0 + .5, r), (t - c, r), (t, L.a + LIP), (t + .001, L.a - .5)])


def rim(L, x0):
    """Small chamfer on the outer edge that stands on the print bed."""
    r = L.R + 2.2
    return turned([(x0 - 1, r + 3), (x0 + 2.2, r + 3)]) - turned([(x0 - 2, L.R + .05), (x0, L.R + .05), (x0 + 2.15, L.R + 2.2), (x0 + 3, L.R + 2.2)])


def hole(L, h, n=128):
    """Radial cutter for one hole; its outer edge is rounded with the radius given in ROUND."""
    p = ROUND[h.kind]; t = np.arange(n) * 2 * np.pi / n
    nx, ny = np.cos(t) / h.ax, np.sin(t) / h.ar; q = np.hypot(nx, ny); nx, ny = nx / q, ny / q
    rows = [(0.0, None)]
    s = np.linspace(0, 1, 7) if p else [0.0]
    rows += [(p * (1 - np.cos(v * np.pi / 2)), p * (1 - np.sin(v * np.pi / 2))) for v in s]
    P = []
    for off, down in rows:
        u, w = h.ax * np.cos(t) + off * nx, h.ar * np.sin(t) + off * ny
        z = np.full(n, 0.0) if down is None else np.sqrt(L.R ** 2 - w ** 2) - down
        P.append(np.stack([u, w, z], -1))
    top = P[-1].copy(); top[:, 2] = L.R + 6; P.append(top)
    P = np.array(P); a = np.radians(h.angle)
    # local z -> radial direction at angle a, local y -> tangential
    Y = -np.sin(a) * P[..., 2] - np.cos(a) * P[..., 1] * -1
    Z = np.cos(a) * P[..., 2] + np.sin(a) * P[..., 1]
    return tube_of_rings(np.stack([P[..., 0] + h.x, Y, Z], -1))


def engrave(L, g, depth=ENGRAVE):
    """Solid that removes the flat drawing g (x, y) to a constant depth below the local surface."""
    C = 2 * np.pi * L.R; x0, y0, x1, y1 = g.bounds
    if y1 - y0 > .97 * C:                                # runs all round: two halves that overlap at front and back
        g = unary_union([g, translate(g, 0, C), translate(g, 0, -C)])
        return Manifold.batch_boolean([engrave(L, g.intersection(box(x0, a, x1, b)), depth) for a, b in ((-C / 2 - .05, .05), (-.05, C / 2 + .05))], OpType.Add)
    polys = g.geoms if isinstance(g, MultiPolygon) else [g]
    loops = [np.array(r.coords)[:-1] for p in polys for q in [orient(p)] for r in [q.exterior, *q.interiors]]
    m = CrossSection(loops).extrude(depth + 0.9).refine_to_length(0.8)
    def bend(v):
        th = -v[:, 1] / L.R; r = L.R + height(L, v[:, 0], th) + v[:, 2] - depth
        return cyl_points(v[:, 0], r, th)
    return m.warp_batch(bend)


def tick(L, x0, x1, y=None, w=0.6, depth=0.35):
    """Alignment mark on the back of the flute."""
    if L.threaded:                                      # not drawn on the display model
        return Manifold()
    y = np.pi * L.R if y is None else y
    return engrave(L, box(x0, y - w / 2, x1, y + w / 2), depth)


def distinct(m):
    """True if all points stay different in the 32-bit numbers of an STL file."""
    v = arrays(m)[0].astype(np.float32)
    return len(np.unique(v, axis=0)) == len(v)


def finish(m, tol=TOL, engraving=()):
    """Merge flat areas, then engrave. The engraving comes last because merging triangles between
    its thin strokes can make slivers that cross; crumbs below 0.01 mm3 are dropped."""
    plain = m = m.simplify(tol)
    for dx in ((0, .003, -.004, .007, -.009) if engraving else ()):
        m = cut(plain, [e.translate((dx, 0, 0)) for e in engraving]).simplify(2e-4)
        big = [p for p in m.decompose() if p.volume() > .01]
        m = big[0] if len(big) == 1 else m
        if distinct(m): break                             # otherwise move the tool by a few micrometres and cut again
    assert not engraving or distinct(m)
    assert m.status().name == "NoError" and len(m.decompose()) == 1
    return m


def holes_in(L, x0, x1):
    return [hole(L, h) for h in L.holes if x0 < h.x < x1]


def cut(body, tools):
    return Manifold.batch_boolean([body, *tools], OpType.Subtract)


def section(L, name, pattern="plain", step=0.6, nt=NT, tol=TOL):
    """One printable section. pattern None leaves out every engraving, the key letter too."""
    x0, x1 = L.sections[name]; body = outside(L, x0, x1, step, nt); tools, drawing = [], []
    if name == "head":
        body += tenon(L, x1, L.d0)
        tools = [bore(L, x0 + 5, x1 + L.d0 + 1), tick(L, x1 - 3.2, x1 + 1)]
        g = art.head_art(L, pattern) if pattern else None
        if g is not None:
            drawing = [engrave(L, g)]
    elif name == "mouth":
        body += tenon(L, x1, L.d1); t = L.tenon_r
        tools = [bore(L, x0 - 1, x1 + L.d1 + 1), socket(L, x0, L.d0), rim(L, x0), tick(L, x0 - 1, x0 + 3.2), tick(L, x1 - 4, x1 + 1)]
        # rings scribed on the tenon: all round at the nominal opening, short ones on the back at 8 and 12 mm
        tools.append(ring_cut(x1 + L.nominal - .02, x1 + L.nominal + .02, t - .3, t + 1, 1.3))
        back = Manifold.cube((60, 12, 30)).translate((x1, -6, -30))
        tools += [ring_cut(x1 + e - .02, x1 + e + .02, t - .3, t + 1, 1.3) ^ back for e in (8, 12)]
    elif name == "upper":
        body += tenon(L, x1, L.d2)
        tools = [bore(L, x0 - 1, x1 + L.d2 + 1), socket(L, x0, L.d1), tick(L, x0 - 1, x0 + 4), tick(L, x1 - 2.6, x1 + 1)]
    elif name == "lower":
        tools = [bore(L, x0 - 1, x1 + 1), socket(L, x0, L.d2), rim(L, x0), tick(L, x0 - 1, x0 + 2.6),
]
        if pattern is not None:
            drawing = [engrave(L, art.key_art(L))]
    return finish(cut(body, tools + holes_in(L, x0, x1)), tol, drawing)


def plug(L):
    """Stopper with two O-ring grooves. The line on its stem is level with the end of the mouth
    section (head removed) when the face sits at the designed position; finer lines are 1 mm apart."""
    r = L.a - PLUG_CLEAR; g = L.a - (ORING - .25); f = L.plug; b = f - PLUG_LEN; w = 2.6; q = r - g
    groove = lambda x: [(x - q, r), (x, g), (x + w, g), (x + w + .001, r)]     # sloped side prints without support
    P = [(L.j0 - 9, 3.6), (L.j0 - 8.6, 4.0), (b - 3, 4.0), (b, r)] + groove(b + 4.5) + groove(b + 12.5) + [(f - .4, r), (f, r - .4)]
    m = turned(P)
    m -= ring_cut(L.j0 - .05, L.j0 + .05, 3.45, 5, 1.55)
    for e in (-3, -2, -1, 1, 2, 3):
        m -= ring_cut(L.j0 + e - .01, L.j0 + e + .01, 3.8, 5, 1.2) ^ Manifold.cube((20, 3, 10)).translate((L.j0 - 10, -1.5, 0))
    return finish(m)


def spacer(L, e):
    """Ring that fills an opening of e mm in the tuning joint, so that the bore has no step."""
    r = L.tenon_r; c = r - L.a - LIP; k = 0.6              # k: flat foot, so that it can stand on the print bed
    return finish(turned([(k - c, r), (max(e - c, k - c + .01), r), (e, L.a + LIP), (e + .001, L.a - .5)]) -
                  turned([(k - c - 1, r - k), (k - c, r - k), (0, L.a + LIP), (.001, L.a), (e + 1, L.a)]))


def test_layout(L):
    """A short tube with the membrane seat and one finger hole, for the first print."""
    m, f = L.hole("membrane"), L.hole("h5")
    return replace(L, head=-150.0, end=150.0, caps=(-149.0, 149.0), rings=[], nodes=[], bands=[(46.0, 50.0)],
                   holes=[Hole("membrane", "membrane", 17.0, 0, m.ax, m.ar), Hole("h5", "finger", 37.0, 0, f.ax, f.ar)])


def test_pieces(L):
    T = test_layout(L); d = 16.0; x1 = 52.0
    a = cut(outside(T, 0, x1) + tenon(T, x1, d), [bore(T, -1, x1 + d + 1), rim(T, 0), *holes_in(T, 0, x1)])
    b = cut(outside(T, x1, x1 + 24), [bore(T, x1 - 1, x1 + 30), socket(T, x1, d), rim(T, x1)])
    return finish(a), finish(b)


def upright(m, x0):
    """Print position of all other parts: upstream end on the bed, tenon up."""
    return m.transform(np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, -x0]], float))


def cap_down(L, m):
    """Print position of the lower section: standing on the wide end cap, socket on top."""
    return m.transform(np.array([[0, 0, 1, 0], [0, 1, 0, 0], [-1, 0, 0, L.end]], float))


def plug_upright(L, m):
    return m.transform(np.array([[0, 0, 1, 0], [0, 1, 0, 0], [-1, 0, 0, L.plug]], float))


def arrays(m):
    g = m.to_mesh64()
    return np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts)
