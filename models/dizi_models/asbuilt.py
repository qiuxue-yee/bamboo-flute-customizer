"""Measure the finished meshes and compute the pitch of what was actually modelled.

Nothing here looks at the parameters the solids were built from, only at their surfaces: bore and
outside from cross-sections, holes from a cut through the wall, wall thickness beside every hole.
"""
import json
import sys
from dataclasses import replace as rep
import numpy as np
from shapely.geometry import LineString, Point, Polygon
from .layout import ACOUSTICS, ROOT, ROUND, design, layout
from . import solid as S

sys.path.insert(0, str(ACOUSTICS))


def assemble(L, sec, ring=True):
    """All sections in playing position (nominal opening); optionally the 4 mm spacer in the joint."""
    m = dict(sec)
    if ring:
        m["spacer"] = S.spacer(L, L.nominal).translate((L.j1 + L.d1, 0, 0))
    return m


def loops(m, x):
    """Outlines of the cross-section at x as polygons in (y, z)."""
    c = m.transform(np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]], float)).slice(x)
    return [np.asarray(p) for p in c.to_polygons()]


def radii(m, x, th):
    """Inner and outer radius of the solid at x in direction theta (nan if a hole is there)."""
    h = m.ray_cast((x, 0, 0), (x, -np.sin(th) * 40, np.cos(th) * 40)); r = [q.distance * 40 for q in h]
    r = [np.hypot(*np.asarray(q.position)[1:]) for q in h]
    return (r[0], r[-1]) if len(r) >= 2 else (np.nan, np.nan)


def bore_radius(m, x):
    """Radius of the bore at x from the area of the opening round the axis."""
    best = [Polygon(p) for p in loops(m, x)]
    best = [p for p in best if p.contains(Point(0, 0))]
    return float(np.sqrt(min(p.area for p in best) / np.pi)) if best else np.nan


def measure_hole(m, L, h, depth=1.2):
    """Centre and axes of a hole from a flat cut through the wall `depth` above the bore."""
    a = np.radians(h.angle); c, s = np.cos(a), np.sin(a)
    # turn the hole to +z, then cut parallel to the axis
    T = np.array([[1, 0, 0, 0], [0, c, s, 0], [0, -s, c, 0]], float)
    best = None
    for p in m.transform(T).slice(L.a + depth).to_polygons():
        q = Polygon(p)
        if q.area < 150 and q.contains(Point(h.x, 0)): best = q if best is None or q.area < best.area else best
    b = best.bounds; area = best.area
    return dict(x=best.centroid.x, side=best.centroid.y, axial=b[2] - b[0], around=b[3] - b[1], area_diameter=2 * float(np.sqrt(area / np.pi)))


def wall_at(m, L, h, off=1.0):
    """Wall thickness measured `off` mm outside the rim, before and after the hole along the tube."""
    th = np.radians(h.angle); w = []
    for x in (h.x - h.ax - off, h.x + h.ax + off):
        for d in (-.12, 0, .12):
            i, o = radii(m, x, th + d); w.append(o - i)
    return float(min(w)), float(max(w))


def rounding_effect(h, wall=None):
    """Change of acoustic hole length (mm) caused by the rounded outer edge.

    Fit to a potential-flow calculation of a rounded tube mouth (tools/edge_rounding.py).
    """
    p = ROUND[h.kind]; f = json.loads((ROOT / "results" / "edge_rounding.json").read_text())["fit"]
    return -f["coefficient"] * (p / h.r) ** f["exponent"] * h.r if p else 0.0


def measure(key, sec):
    """Everything the acoustics needs, from the meshes; plus the comparison with the design file."""
    L = layout(key); g = design(key); H = []
    owner = lambda x: next(n for n, (a, b) in L.sections.items() if a <= x <= b)
    for h in L.holes:
        m = sec[owner(h.x)]; q = measure_hole(m, L, h); q["wall_min"], q["wall_max"] = wall_at(m, L, h); q["name"] = h.name; H.append(q)
    # bore along the assembled tube, next to every hole and across both joints
    A = assemble(L, sec); xs = np.unique(np.concatenate([[L.plug + .5, -6.0], [x for h in L.holes for x in (h.x - h.ax - 1, h.x + h.ax + 1)],
                                                        np.arange(L.j1 + 1, L.j1 + L.nominal + L.d1 + 3, .1), np.arange(L.j2 + L.d2 - 3, L.j2 + L.d2 + 2, .1), [L.end - .05]]))
    clear = [x for x in xs if all(abs(x - h.x) > h.ax + .4 for h in L.holes)]
    def at(x, parts): return min(bore_radius(m, x) for m in parts if m.bounding_box()[0] < x < m.bounding_box()[3])
    def profile(ring):
        parts = [m for n, m in A.items() if n != "head" and (ring or n != "spacer")]; return [(x, np.nanmin([bore_radius(m, x) for m in parts if m.bounding_box()[0] < x < m.bounding_box()[3]])) for x in clear]
    return dict(L=L, design=g, holes=H, bore=profile(True), bore_no_ring=profile(False))


def flute(M, ring=True, rounding=True):
    """The measured geometry as an object of the acoustics package."""
    from dizi_acoustics.design import from_geometry
    from dizi_acoustics.tmm import end_correction
    L = M["L"]; F = from_geometry(M["design"]); Q = {h["name"]: h for h in M["holes"]}; LH = {h.name: h for h in L.holes}
    P = M["bore" if ring else "bore_no_ring"]; mean = np.median([r for _, r in P])
    # keep only stations where the radius changes: these are the joints
    keep = [(L.plug, mean)]
    for (x0, r0), (x1, r1) in zip(P, P[1:]):
        if abs(r1 - r0) > 2e-3: keep += [(x0, r0), (x1, r1)]
    rim = S.height(L, L.end - .9, 0.0)                                       # thicker cap: a wider flange round the open end
    dl = end_correction(L.a, L.wall + float(rim)) - end_correction(L.a, L.wall)
    keep.append((L.end + dl, mean)); keep = sorted(set(keep)); b = tuple((x / 1e3, r / 1e3) for x, r in keep)
    def H(h, n):
        q = Q[n]; t = (q["wall_min"] + q["wall_max"]) / 2 + (rounding_effect(LH[n], L.wall) if rounding else 0)
        return rep(h, x=q["x"] / 1e3, b=q["area_diameter"] / 2e3, t=t / 1e3)
    names = {"back": "back_a"}
    e = Q["embouchure"]; tw = (e["wall_min"] + e["wall_max"]) / 2 + (rounding_effect(LH["embouchure"], L.wall) if rounding else 0)
    return rep(F, bore=b, emb_b=e["area_diameter"] / 2e3, membrane=H(F.membrane, "membrane"), fingers=tuple(H(h, h.name) for h in F.fingers),
               vents=tuple(H(h, names.get(h.name, h.name)) for h in F.vents)), (tw - L.wall) / 1e3


def pitches(fl, key, extra=0.0):
    """Cents from equal temperament for the first octave and the second."""
    from dizi_acoustics.instruments import FIRST, SECOND
    from dizi_acoustics.player import played, scale
    o = rep(played(), emb_t_extra=extra)
    return scale(fl, key, o), scale(fl, key, o, rows=SECOND)


def report(key, sec):
    from dizi_acoustics.design import load
    M = measure(key, sec); base = pitches(load(key), key); out = {}
    for name, ring, rnd in (("as built, spacer ring fitted", True, True), ("as built, no spacer ring", False, True), ("without the rounded edges", True, False)):
        f, e = flute(M, ring, rnd); p = pitches(f, key, e)
        out[name] = dict(change_first=np.round(p[0] - base[0], 2).tolist(), change_second=np.round(p[1] - base[1], 2).tolist(), cents_first=np.round(p[0], 1).tolist())
    G = {h["name"]: h for h in M["design"]["holes"]}; rows = []
    for q in M["holes"]:
        g = G[q["name"]]
        rows.append(dict(name=q["name"], x=round(q["x"], 3), dx=round(q["x"] - g["x"], 3), side=round(q["side"], 3), axial_error=round(q["axial"] - g["size_axial"], 3),
                         around_error=round(q["around"] - g["size_around"], 3), wall_min=round(q["wall_min"], 3), wall_max=round(q["wall_max"], 3)))
    L = M["L"]; smooth = [r for x, r in M["bore"] if not (L.j1 < x < L.j1 + L.nominal + L.d1 + 1 or L.j2 < x < L.j2 + L.d2 + 1)]
    return dict(key=key, bore_error=[round(2 * (min(smooth) - L.a), 4), round(2 * (max(smooth) - L.a), 4)], joint_max_radius=round(max(r for _, r in M["bore"]), 3),
                joint_max_radius_no_ring=round(max(r for _, r in M["bore_no_ring"]), 3), wall_design=L.wall, holes=rows, cents=dict(design_first=np.round(base[0], 1).tolist(), **out),
                rounding_mm={k: round(rounding_effect(h, L.wall), 4) for k, h in (("embouchure", L.holes[0]), ("h6", L.hole("h6")), ("h2", L.hole("h2")))})
