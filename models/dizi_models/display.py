"""Light GLB for web pages and a detailed one for pictures.

glTF frame: metres, +X towards the open end, +Y out of the front holes, origin at the embouchure centre
on the bore axis: (x, y, z)_flute in mm -> (x, z, -y) / 1000.
"""
import io, json, struct
from dataclasses import replace
import numpy as np
from . import art, solid as S
from .layout import ENGRAVE, PATTERNS, layout
from .surface import height
from .texture import Atlas, paint, images

MATERIALS = {
    "bamboo": dict(tex=True, ext={"KHR_materials_clearcoat": {"clearcoatFactor": .55, "clearcoatRoughnessFactor": .16}}),
    "thread": dict(tex=True),
    "bone": dict(tex=True),
    "bone_plain": dict(color=(.86, .74, .50), rough=.4),
    "inside": dict(color=(.115, .052, .020), rough=.6),
    "ink": dict(color=(.034, .011, .006), rough=.62),
    "membrane": dict(color=(.95, .86, .66, .46), rough=.28, blend=True),
}


def crease_normals(v, f, angle=32.0):
    """Normal per triangle corner, averaged over neighbours that meet at less than `angle`."""
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; n = np.cross(b - a, c - a); ar = np.linalg.norm(n, axis=1); u = n / np.maximum(ar, 1e-12)[:, None]
    _, w = np.unique(np.round(v, 5), axis=0, return_inverse=True); w = w.ravel()[f]
    ang = lambda p, q, r: np.arccos(np.clip(np.einsum("ij,ij->i", q - p, r - p) / np.maximum(np.linalg.norm(q - p, axis=1) * np.linalg.norm(r - p, axis=1), 1e-12), -1, 1))
    wt = np.stack([ang(a, b, c), ang(b, c, a), ang(c, a, b)], 1).ravel()
    corner = w.ravel(); face = np.repeat(np.arange(len(f)), 3); o = np.argsort(corner, kind="stable")
    cs, fs, ws = corner[o], face[o], wt[o]; start = np.r_[0, np.where(np.diff(cs))[0] + 1]; cnt = np.diff(np.r_[start, len(cs)])
    gid = np.repeat(np.arange(len(start)), cnt); out = np.zeros((len(cs), 3)); lim = np.cos(np.radians(angle))
    for k in range(cnt.max()):                                   # k-th neighbour in the fan of the same vertex
        ok = k < cnt[gid]; j = start[gid] + np.minimum(k, cnt[gid] - 1)
        use = ok & (np.einsum("ij,ij->i", u[fs], u[fs[j]]) > lim)
        out += np.where(use[:, None], u[fs[j]] * ws[j][:, None], 0)
    out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-12)
    r = np.empty_like(out); r[o] = out
    return r.reshape(-1, 3, 3)


def split_materials(L, m, A):
    """Triangles of one solid sorted into materials, with uv and normals per corner."""
    halves = m.split_by_plane((0, 1, 0), 0.0); V, F, Side = [], [], []; k = 0
    for i, h in enumerate(halves):
        v, f = S.arrays(h); cap = (np.abs(v[f][:, :, 1]) < 1e-6).all(1); f = f[~cap]
        V.append(v); F.append(f + k); Side.append(np.full(len(f), 1 if i == 0 else -1)); k += len(v)
    v, f, side = np.vstack(V), np.vstack(F), np.concatenate(Side)
    N = crease_normals(v, f); P = v[f]
    x, r, th = P[..., 0], np.hypot(P[..., 1], P[..., 2]), np.arctan2(-P[..., 1], P[..., 2])
    # the half y >= 0 holds theta in [-pi, 0], the other one [0, pi]
    th = np.where(side[:, None] > 0, np.where(th > 1e-6, th - 2 * np.pi, th), np.where(th < -1e-6, th + 2 * np.pi, th))
    d = r - (L.R + height(L, x, th)); c = x.mean(1); fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    radial = np.einsum("ij,ij->i", fn, np.stack([0 * c, P[..., 1].mean(1), P[..., 2].mean(1)], 1)) / np.maximum(r.mean(1), 1e-9)
    tag = np.full(len(f), "inside", object); outer = (np.abs(d) < .12).all(1) & (radial > .15)
    tag[outer] = "bamboo"
    for a, b in L.bands: tag[outer & (c > a) & (c < b)] = "thread"
    bone = (c < L.caps[0]) | (c > L.caps[1])
    for a, b in L.rings: bone |= (c > a) & (c < b)
    tag[outer & bone] = "bone"
    onten = (np.abs(r - L.tenon_r) < .7).all(1) & (radial > -.1)
    for s, dd in ((L.j0, L.d0), (L.j1, L.d1), (L.j2, L.d2)):
        tag[~outer & onten & (c > s - .01) & (c < s + dd + .1)] = "bone_plain"
    tag[(np.abs(fn[:, 0]) > .8) & (r.min(1) > L.a - .01) & ((c < L.head + .1) | (c > L.end - .1) | (np.abs(c - L.j1) < .1) | (np.abs(c - L.j1 - L.nominal) < .1))] = "bone_plain"
    tag[(c < L.head + 1) & (tag == "inside")] = "bone_plain"
    for a, b in [*L.rings, (L.head, L.caps[0]), (L.caps[1], L.end)]:                       # edges of rings and caps
        tag[(tag == "inside") & (c > a - .1) & (c < b + .1) & (r.min(1) > L.socket_r + .6)] = "bone_plain"
    hit = (d < -.12).any(1) & (d > -.9).all(1) & ((c > L.canvas[0] - 1) & (c < L.canvas[1] + 1) | (np.abs(c - L.letter_x) < 6) & (np.abs(th.mean(1)) < .6)) & (r.min(1) > L.a + 1)
    tag[hit] = "ink"
    uv = A.uv(x, th); out = {}
    for t in np.unique(tag.astype(str)):
        i = tag == t; out[t] = (P[i], N[i], uv[i])
    return out


def film(L):
    """The wrinkled membrane, slightly larger than its hole, lying on the seat."""
    h = L.hole("membrane"); n, k = 100, 26; u = np.linspace(-1, 1, n); w = np.linspace(-1, 1, k); U, W = np.meshgrid(u, w, indexing="ij")
    p = 7.2; q = 6.4; e = np.sqrt(np.clip(1 - .96 * np.abs(U) ** 4.5, 0, 1)) * (1 + .04 * np.sin(5 * U + 1))
    X, Y = h.x + p * U, q * W * e
    r = np.hypot(X - h.x, Y * 1.12); z = L.R + .05 + .085 * np.sin(2 * np.pi * (X - h.x) / .62 + .7 * np.sin(Y * 1.1 + X * .6)) * np.exp(-(r / 4.4) ** 6)
    P = S.cyl_points(X, z, -Y / L.R); i, j = np.meshgrid(np.arange(n - 1), np.arange(k - 1), indexing="ij"); a = (i * k + j).ravel()
    f = np.concatenate([np.stack([a, a + k, a + k + 1], 1), np.stack([a, a + k + 1, a + 1], 1)]); v = P.reshape(-1, 3)
    return v[f], crease_normals(v, f, 80), None


class Glb:
    def __init__(self): self.bin = bytearray(); self.j = dict(asset=dict(version="2.0", generator="dizi_models"), scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[], accessors=[], bufferViews=[], materials=[], textures=[], images=[], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)])

    def view(self, b, **k):
        while len(self.bin) % 4: self.bin.append(0)
        self.j["bufferViews"].append(dict(buffer=0, byteOffset=len(self.bin), byteLength=len(b), **k)); self.bin += b
        return len(self.j["bufferViews"]) - 1

    def acc(self, **k): self.j["accessors"].append(k); return len(self.j["accessors"]) - 1

    def image(self, im, name, **save):
        b = io.BytesIO(); im.save(b, "WEBP", method=6, **save)
        self.j["images"].append(dict(mimeType="image/webp", name=name, bufferView=self.view(b.getvalue()))); i = len(self.j["images"]) - 1
        self.j["textures"].append(dict(sampler=0, extensions={"EXT_texture_webp": {"source": i}})); return len(self.j["textures"]) - 1

    def write(self, path):
        self.j["extensionsUsed"] = ["KHR_mesh_quantization", "EXT_texture_webp", "KHR_materials_clearcoat"]
        self.j["extensionsRequired"] = ["KHR_mesh_quantization", "EXT_texture_webp"]
        self.j["buffers"] = [dict(byteLength=len(self.bin))]
        js = json.dumps(self.j, separators=(",", ":")).encode(); js += b" " * (-len(js) % 4); bn = bytes(self.bin) + b"\0" * (-len(self.bin) % 4)
        path.write_bytes(struct.pack("<4sIIII", b"glTF", 2, 28 + len(js) + len(bn), len(js), 0x4E4F534A) + js + struct.pack("<II", len(bn), 0x004E4942) + bn)
        return path.stat().st_size


def hole_table(L):
    """Hole centres on the outer surface in glTF units, for labels and highlights."""
    out = []
    for h in L.holes:
        a = np.radians(h.angle); n = [0.0, round(float(np.cos(a)), 6), round(float(np.sin(a)), 6)]
        out.append(dict(name=h.name, kind=h.kind, position=[round(h.x / 1e3, 6), round(L.R / 1e3 * n[1], 6), round(L.R / 1e3 * n[2], 6)], normal=n,
                        half_axis_along=round(h.ax / 1e3, 6), half_axis_across=round(h.ar / 1e3, 6), x_mm=h.x, angle_deg=h.angle))
    return out


def build(key, pattern, path, detailed=False):
    L = replace(layout(key), threaded=True); A, col, rough, nor, coat = paint(L, pattern, 8192 if detailed else 4096, relief=not detailed)
    base, orm, nm = images(col, rough, nor, coat); G = Glb(); J = G.j
    tb = G.image(base, "colour", quality=92 if detailed else 80); to = G.image(orm, "roughness", quality=85); tn = G.image(nm, "normal", quality=95 if detailed else 84)
    index = {}
    for n, m in MATERIALS.items():
        p = dict(metallicFactor=0.0, roughnessFactor=1.0 if m.get("tex") else m["rough"])
        d = dict(name=n, pbrMetallicRoughness=p)
        if m.get("tex"):
            p.update(baseColorTexture=dict(index=tb), metallicRoughnessTexture=dict(index=to)); d["normalTexture"] = dict(index=tn)
        else:
            p["baseColorFactor"] = [*m["color"], 1.0][:4]
        if m.get("ext"):
            d["extensions"] = {k: {**v, "clearcoatTexture": dict(index=to)} for k, v in m["ext"].items()}
        if m.get("blend"): d.update(alphaMode="BLEND", doubleSided=True)
        index[n] = len(J["materials"]); J["materials"].append(d)
    tris = 0

    def add(name, groups):
        nonlocal tris
        # one quantisation frame per node
        allp = np.concatenate([g[0].reshape(-1, 3) for g in groups.values()]); lo, hi = allp.min(0), allp.max(0); mid = (lo + hi) / 2; s = (hi - lo).max() / 2 / 32767
        prims = []
        for t, (P, N, uv) in groups.items():
            conv = lambda q: np.stack([q[..., 0], q[..., 2], -q[..., 1]], -1)
            q = np.round(conv((P - mid)).reshape(-1, 3) / s).astype(np.int16); n = np.round(conv(N).reshape(-1, 3) * 127).astype(np.int8)
            tex = MATERIALS[t].get("tex")
            rec = np.zeros(len(q), [("p", "<i2", 3), ("a", "<i2"), ("n", "i1", 3), ("b", "i1")] + ([("t", "<u2", 2)] if tex else []))
            rec["p"], rec["n"] = q, n
            if tex: rec["t"] = np.round(uv.reshape(-1, 2) * 65535).astype(np.uint16)
            u, inv = np.unique(rec, return_inverse=True); inv = inv.ravel().reshape(-1, 3)
            inv = inv[(inv[:, 0] != inv[:, 1]) & (inv[:, 1] != inv[:, 2]) & (inv[:, 0] != inv[:, 2])]; tris += len(inv)
            bv = G.view(u.tobytes(), byteStride=u.itemsize, target=34962); c = len(u)
            at = dict(POSITION=G.acc(bufferView=bv, byteOffset=0, componentType=5122, count=c, type="VEC3", min=u["p"].min(0).tolist(), max=u["p"].max(0).tolist()),
                      NORMAL=G.acc(bufferView=bv, byteOffset=8, componentType=5120, normalized=True, count=c, type="VEC3"))
            if tex: at["TEXCOORD_0"] = G.acc(bufferView=bv, byteOffset=12, componentType=5123, normalized=True, count=c, type="VEC2")
            small = c < 65535; ix = inv.astype("<u2" if small else "<u4").tobytes()
            prims.append(dict(attributes=at, material=index[t], indices=G.acc(bufferView=G.view(ix, target=34963), componentType=5123 if small else 5125, count=inv.size, type="SCALAR")))
        J["meshes"].append(dict(name=name, primitives=prims))
        J["nodes"].append(dict(name=name, mesh=len(J["meshes"]) - 1, translation=[mid[0] / 1e3, mid[2] / 1e3, -mid[1] / 1e3], scale=[s / 1e3] * 3)); J["scenes"][0]["nodes"].append(len(J["nodes"]) - 1)

    for n in L.sections:
        # the light model carries its engraving in the textures, the detailed one in the mesh
        m = S.section(L, n, pattern, .5, 256, .004) if detailed else S.section(L, n, None, 1.5, 84, .035)
        add(f"section_{n}", split_materials(L, m, A))
    v, f = S.arrays(S.plug(L)); add("plug", {"inside": (v[f], crease_normals(v, f), None)})
    add("membrane", {"membrane": film(L)})
    for h in hole_table(L):
        J["nodes"].append(dict(name="hole_" + h["name"], translation=h["position"], extras={k: h[k] for k in ("kind", "normal", "half_axis_along", "half_axis_across", "x_mm", "angle_deg")})); J["scenes"][0]["nodes"].append(len(J["nodes"]) - 1)
    return G.write(path), tris


def engraving(key, folder):
    """What the page needs to engrave a head: the free area, the surface there, the drawings, and the plain printable head.

    engraving_<key>.json: lengths in mm. The area runs from x0 to x1 along the flute and once round it; y = 0 is the front
    line, y grows with the reading direction of art.py. `height` holds the surface above R in hundredths of a millimetre,
    rows along x, columns round the tube from y = -C/2 to C/2. Drawings are closed outlines [x, y, x, y, ...] in
    hundredths of a millimetre from (x0, 0), to be filled by the even-odd rule.
    head_<key>.bin: number of points and of triangles (uint32), points (float32, mm, frame of layout.py), triangles (uint32).
    """
    L = layout(key); (x0, x1), C = L.canvas, 2 * np.pi * L.R; nx, ny = 2 * round(x1 - x0) + 1, 97
    x, y = np.linspace(x0, x1, nx), np.linspace(-C / 2, C / 2, ny); X, Y = np.meshgrid(x, y, indexing="ij")
    drawings = {}
    for p in PATTERNS:
        g = art.head_art(L, p); loops = []
        for q in (getattr(g, "geoms", [g]) if g is not None else []):
            for r in (q.exterior, *q.interiors):
                loops.append(np.round((np.array(r.coords)[:-1] - (x0, 0)) * 100).astype(int).ravel().tolist())
        drawings[p] = loops
    d = dict(key=key, x0=x0, x1=x1, R=L.R, depth=ENGRAVE, bed_x=L.head, nx=nx, ny=ny, height=np.round(height(L, X, -Y / L.R) * 100).astype(int).ravel().tolist(), drawings=drawings)
    (folder / f"engraving_{key}.json").write_text(json.dumps(d, separators=(",", ":")) + "\n", encoding="utf8", newline="\n")
    v, f = S.arrays(S.section(L, "head", "plain"))
    (folder / f"head_{key}.bin").write_bytes(np.array([len(v), len(f)], "<u4").tobytes() + v.astype("<f4").tobytes() + f.astype("<u4").tobytes())
    return len(f)
