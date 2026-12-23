"""Checks on the printable files. The meshes are read back from the STL files in out/, so the tests
see what a slicer sees. Run `python -m dizi_models build` first."""
import json
import numpy as np
import pytest
import trimesh
from manifold3d import Manifold, Mesh
from scipy.spatial import cKDTree
from dizi_models import art, asbuilt, solid as S
from dizi_models.layout import CLEAR, ENGRAVE, KEYS, PATTERNS, ROOT, design, layout
from dizi_models.surface import height, pad_mask
from dizi_acoustics.design import load                # found through dizi_models.asbuilt

OUT = ROOT / "out"
NAMES = ["0-test-a-holes-and-tenon", "0-test-b-socket", *[f"1-head-{p}" for p in PATTERNS], "2-mouth", "3-upper", "4-lower", "5-plug", "6-spacer-rings-2-4-6mm"]
_cache = {}


def stl(key, name):
    if (key, name) not in _cache:
        p = OUT / key / f"dizi-{key}-{name}.stl"
        if not p.exists(): pytest.skip("run `python -m dizi_models build` first")
        _cache[key, name] = trimesh.load(p, process=True)
    return _cache[key, name]


def back(key, name, x0, flipped=False):
    """Solid in flute coordinates again, from the STL."""
    t = stl(key, name); m = Manifold(Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))
    assert m.status().name == "NoError"
    if flipped: return m.transform(np.array([[0, 0, -1, x0], [0, 1, 0, 0], [1, 0, 0, 0]], float))
    return m.transform(np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]], float))


def sections(key):
    L = layout(key); f = dict(head="1-head-plain", mouth="2-mouth", upper="3-upper", lower="4-lower")
    return L, {n: back(key, f[n], L.end if n == "lower" else L.sections[n][0], n == "lower") for n in f}


@pytest.mark.parametrize("key", KEYS)
def test_closed_manifold_and_fits_printer(key):
    for n in NAMES:
        t = stl(key, n)
        assert t.is_watertight and t.is_winding_consistent and t.volume > 0, n
        assert np.bincount(t.edges_unique_inverse).max() == 2, n                    # every edge has exactly two faces
        assert t.extents[2] <= 240 and max(t.extents[:2]) <= 200 and abs(t.bounds[0, 2]) < .01, (n, t.extents)
        assert t.body_count == (3 if n.startswith("6") else 1), n


def crossing(t):
    """Number of pairs of triangles without a common corner that cut through each other."""
    V = t.triangles; F = t.faces; c = V.mean(1); rad = np.linalg.norm(V - c[:, None], axis=2).max(1); lo, hi = V.min(1), V.max(1); bad = 0
    # long thin triangles are few; treat small and large ones separately so that the neighbour search stays short
    order = np.argsort(rad); cuts = [0] + [int(np.searchsorted(rad[order], r)) for r in (.6, 1.5, 4, 12)] + [len(V)]
    groups = [order[a:b] for a, b in zip(cuts, cuts[1:]) if b > a]; trees = [cKDTree(c[g]) for g in groups]
    for i, g in enumerate(groups):
        for j in range(i + 1):
            h = groups[j]
            for part in np.array_split(np.arange(len(g)), max(1, len(g) // 4000)):
                near = trees[j].query_ball_point(c[g[part]], rad[g[part]] + rad[h].max())
                a = np.repeat(g[part], [len(q) for q in near]); b = h[np.concatenate([np.asarray(q, int) for q in near])] if len(a) else a
                if i == j: k = a < b; a, b = a[k], b[k]
                k = ((lo[a] < hi[b] - 1e-4) & (lo[b] < hi[a] - 1e-4)).all(1); a, b = a[k], b[k]
                k = ~(F[a][:, :, None] == F[b][:, None, :]).any((1, 2)); a, b = a[k], b[k]
                if len(a): bad += int((pierces(V[a], V[b]) | pierces(V[b], V[a])).sum())
    return bad


def pierces(A, B, eps=2e-4):
    """Does an edge of A pass through the inside of B (by more than eps)?"""
    n = np.cross(B[:, 1] - B[:, 0], B[:, 2] - B[:, 0]); ln = np.linalg.norm(n, axis=1); ok = ln > 1e-9; n = n / np.maximum(ln, 1e-12)[:, None]; out = np.zeros(len(A), bool)
    d = np.einsum("nij,nj->ni", A - B[:, :1], n)
    for i in range(3):
        p, q, dp, dq = A[:, i], A[:, (i + 1) % 3], d[:, i], d[:, (i + 1) % 3]; cut = ok & (dp * dq < 0) & (np.abs(dp) > eps) & (np.abs(dq) > eps)
        t = dp / np.where(cut, dp - dq, 1); x = p + t[:, None] * (q - p); inside = cut.copy()
        for k in range(3):
            e = B[:, (k + 1) % 3] - B[:, k]; s = np.einsum("ij,ij->i", np.cross(n, e), x - B[:, k]) / np.maximum(np.linalg.norm(e, axis=1), 1e-12); inside &= s > eps
        out |= inside
    return out


@pytest.mark.parametrize("key,name", [("D", "2-mouth"), ("G", "2-mouth"), ("D", "0-test-a-holes-and-tenon"), ("D", "5-plug"), ("G", "4-lower"),
                                      ("C", "1-head-bamboo"), ("E", "1-head-plum"), ("D", "1-head-cloud"), ("F", "1-head-fret"), ("G", "1-head-bamboo")])
def test_no_self_intersection(key, name):
    assert crossing(stl(key, name)) == 0


def test_crossing_check_finds_a_crossing():
    a = trimesh.creation.box((2, 2, 2)); b = trimesh.creation.box((2, 2, 2)); b.apply_translation((1.1, .9, .7))
    assert crossing(trimesh.util.concatenate([a, b])) > 0


@pytest.mark.parametrize("key", KEYS)
def test_geometry_equals_design_and_pitch(key):
    L, sec = sections(key); M = asbuilt.measure(key, sec); G = {h["name"]: h for h in design(key)["holes"]}
    assert len(M["holes"]) == len(G) == 12
    for q in M["holes"]:
        g = G[q["name"]]
        assert abs(q["x"] - g["x"]) < .05 and abs(q["side"]) < .05, q
        assert abs(q["axial"] - g["size_axial"]) < .05 and abs(q["around"] - g["size_around"]) < .05, q
        assert abs(q["wall_min"] - L.wall) < .05 and abs(q["wall_max"] - L.wall) < .05, q
    r = [r for x, r in M["bore"] if x < L.j1 or L.j1 + L.nominal + L.d1 + 2 < x < L.j2 or x > L.j2 + L.d2 + 2]
    assert max(abs(2 * v - design(key)["bore_diameter"]) for v in r) < .05
    fl, extra = asbuilt.flute(M); base = asbuilt.pitches(load(key), key); now = asbuilt.pitches(fl, key, extra)
    assert np.abs(now[0] - base[0]).max() < 3.0
    # total length and open end come from the design as well
    assert abs(sec["lower"].bounding_box()[3] - design(key)["open_end_x"]) < .05 and abs(sec["head"].bounding_box()[0] - design(key)["head_end_x_suggested"]) < .05


@pytest.mark.parametrize("key", KEYS)
def test_joints(key):
    L, sec = sections(key); order = list(sec)
    for a, b, j, d in ((order[0], order[1], L.j0, L.d0), (order[1], order[2], L.j1, L.d1), (order[2], order[3], L.j2, L.d2)):
        groove = d - (L.tenon - S.LIP) - 1.8 - min(5.0, .32 * d)                                # plain part of the tenon, before its thread groove
        for x in np.linspace(j + 1.0 + (L.nominal if a == "mouth" else 0), j + groove - .3, 9):
            if a == "mouth" and any(abs(x - j - e) < 1.8 for e in (4, 8, 12)): continue        # scribed lines
            out = max(np.hypot(*p.T).max() for p in asbuilt.loops(sec[a], x)); inn = asbuilt.bore_radius(sec[b], x)
            assert abs(inn - out - CLEAR) < .02, (a, x, inn - out)
        assert (sec[a] ^ sec[b].translate((.015, 0, 0))).volume() < 1e-3                     # parts only touch, at the shoulder
        # joints stay clear of every hole and of the membrane seat
        first, last = j, j + d + (L.nominal if a == "mouth" else 0)
        for h in L.holes:
            m = 11.5 - h.ax - 4 if h.kind == "membrane" else 2.0
            assert h.x + h.ax + m < first or h.x - h.ax - m > last, (a, h.name)
    t = design(key)["tuning_joint"]
    assert t["x_min"] <= L.j1 and L.j1 + L.nominal + L.d1 <= t["x_max"] + 1e-6
    # pushed home and pulled out by 12 mm the sections still do not collide, and at least 14 mm stay engaged
    for e in (0, 12): assert (sec["mouth"] ^ sec["upper"].translate((e - L.nominal + .015, 0, 0))).volume() < 1e-3
    assert L.d1 - 12 >= 14


@pytest.mark.parametrize("key", KEYS)
def test_plug_fits_and_its_line_is_level(key):
    L = layout(key); t = stl(key, "5-plug"); r = np.hypot(*t.vertices[:, :2].T)
    assert abs(r.max() - (L.a - .15)) < .02
    assert abs(design(key)["plug_face_x"] - (L.j0 + (t.bounds[1, 2] - 9))) < .02          # stem ends 9 mm beyond the line at the section end


@pytest.mark.parametrize("key,pattern", [("D", "plum"), ("C", "cloud"), ("E", "bamboo"), ("F", "fret"), ("G", "cloud"), ("G", "bamboo"), ("G", "plum"), *[(k, "letter") for k in KEYS]])
def test_engraving_depth_and_wall(key, pattern):
    from shapely import contains_xy
    L = layout(key)
    if pattern == "letter":
        m = back(key, "4-lower", L.end, True); g = art.key_art(L); x0, y0, x1, y1 = g.bounds
        for h in L.holes:                                                                 # more than 9 mm from every hole edge
            dy = L.R * abs((np.radians(h.angle) + np.pi) % (2 * np.pi) - np.pi); dx = max(x0 - h.x, h.x - x1, 0)
            assert np.hypot(dx, max(dy - max(abs(y0), y1), 0)) - max(h.ax, h.ar) > 9, h.name
        assert x0 > max(b for _, b in L.bands) and x1 < L.caps[1]
    else:
        m = back(key, f"1-head-{pattern}", L.head); g = art.head_art(L, pattern); x0, y0, x1, y1 = g.bounds
        assert x0 >= L.canvas[0] - .1 and x1 <= L.canvas[1] + .1 and x1 < L.j0 - 5            # off the bands, the joint and every hole
    rng = np.random.default_rng(1); p = np.c_[rng.uniform(x0, x1, 9000), rng.uniform(y0, y1, 9000)]; p = p[contains_xy(g.buffer(-.2), p[:, 0], p[:, 1])][:250]
    assert len(p) > (20 if pattern == "letter" else 60)
    depth, wall = [], []
    for x, y in p:
        th = -y / L.R; i, o = asbuilt.radii(m, x, th); depth.append(L.R + height(L, x, th) - o); wall.append(o - i)
    assert abs(np.median(depth) - ENGRAVE) < .03 and np.percentile(np.abs(np.array(depth) - ENGRAVE), 98) < .06
    assert min(wall) > 3.5 > 2.0


@pytest.mark.parametrize("key", KEYS)
def test_material_is_only_added_to_the_design_radius(key):
    L = layout(key); x = np.linspace(L.head + 1, L.end - 1, 1500)[:, None]; th = np.linspace(-np.pi, np.pi, 181)[None]
    assert height(L, x, th).min() > -1e-9
    for h in L.holes:                                                                     # and nothing is added beside a hole
        assert abs(pad_mask(L, np.array([h.x - h.ax - 1.5, h.x + h.ax + 1.5]), np.radians(h.angle))).max() < 1e-6


@pytest.mark.parametrize("key", KEYS)
def test_display_model(key):
    f = ROOT / "display" / f"dizi_{key}.glb"; b = f.read_bytes(); assert len(b) < 3e6
    n = int.from_bytes(b[12:16], "little"); j = json.loads(b[20:20 + n]); names = {q["name"] for q in j["nodes"]}
    assert {"section_head", "section_mouth", "section_upper", "section_lower", "membrane"} <= names
    info = json.loads((ROOT / "display" / f"holes_{key}.json").read_text()); G = {h["name"]: h for h in design(key)["holes"]}
    for h in info["holes"]:
        assert abs(h["position"][0] * 1e3 - G[h["name"]]["x"]) < 1e-3 and "hole_" + h["name"] in names


def test_slicing_result():
    f = ROOT / "results" / "slicing.json"
    if not f.exists(): pytest.skip("no slicing run")
    d = json.loads(f.read_text())
    for k, v in d.items():
        for n, r in v.items():
            assert r["ok"], (k, n, r)
