"""STL and 3MF files. Every part is written in its print position: millimetres, z up, standing on z = 0."""
import zipfile
from xml.sax.saxutils import escape
import numpy as np
from . import solid as S
from .layout import PATTERNS, layout


def stl(m, path):
    v, f = S.arrays(m); t = v[f].astype("<f4"); n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-20)
    rec = np.zeros(len(f), [("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]); rec["n"], rec["v"] = n, t
    path.write_bytes(path.name.encode()[:79].ljust(80) + np.uint32(len(f)).tobytes() + rec.tobytes())


def threemf(parts, path):
    """parts: [(name, solid, (dx, dy))] -> one 3MF with a named object for each."""
    obj, items = [], []
    for i, (name, m, (dx, dy)) in enumerate(parts, 1):
        v, f = S.arrays(m)
        vs = "".join(f'<vertex x="{a:.4f}" y="{b:.4f}" z="{c:.4f}"/>' for a, b, c in v.tolist())
        ts = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in f.tolist())
        obj.append(f'<object id="{i}" type="model" name="{escape(name)}"><mesh><vertices>{vs}</vertices><triangles>{ts}</triangles></mesh></object>')
        items.append(f'<item objectid="{i}" transform="1 0 0 0 1 0 0 0 1 {dx} {dy} 0"/>')
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
           f'<metadata name="Title">{escape(path.stem)}</metadata><resources>{"".join(obj)}</resources><build>{"".join(items)}</build></model>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr("3D/3dmodel.model", xml)


def parts(key):
    """name -> solid in print position, for one key. Order of the numbers is the order along the flute."""
    L = layout(key); up = lambda n, p="plain": S.upright(S.section(L, n, p), L.sections[n][0]); out = {}
    a, b = S.test_pieces(L); out["0-test-a-holes-and-tenon"] = S.upright(a, 0); out["0-test-b-socket"] = S.upright(b, 52.0)
    for p in PATTERNS:
        out[f"1-head-{p}"] = up("head", p)
    out["2-mouth"], out["3-upper"] = up("mouth"), up("upper")
    out["4-lower"] = S.cap_down(L, S.section(L, "lower"))
    out["5-plug"] = S.plug_upright(L, S.plug(L))
    d = 2 * L.tenon_r + 6; rings = [S.upright(S.spacer(L, e), 0) for e in (2, 4, 6)]
    rings = [r.translate((i * d, 0, -r.bounding_box()[2])) for i, r in enumerate(rings)]
    out["6-spacer-rings-2-4-6mm"] = rings[0] + rings[1] + rings[2]
    return out


def write(key, folder, P):
    folder.mkdir(parents=True, exist_ok=True)
    for f in folder.glob("dizi-*"): f.unlink()
    for n, m in P.items():
        stl(m, folder / f"dizi-{key}-{n}.stl"); threemf([(f"{key} {n}", m, (0, 0))], folder / f"dizi-{key}-{n}.3mf")
    for pat in ("plain", DECOR[key]):
        if (folder / f"dizi-{key}-all-parts-{pat}.3mf").exists(): continue
        s = 62; place = [(f"1-head-{pat}", (s, s)), ("2-mouth", (2 * s, s)), ("3-upper", (s, 2 * s)), ("4-lower", (2 * s, 2 * s)), ("5-plug", (1.5 * s, 1.5 * s)), ("6-spacer-rings-2-4-6mm", (1.05 * s, 2.65 * s))]
        threemf([(f"{key} {n}", P[n], xy) for n, xy in place], folder / f"dizi-{key}-all-parts-{pat}.3mf")


# engraving shown on the display model of each key; the head sections of all patterns exist for all keys
DECOR = dict(C="cloud", D="plum", E="bamboo", F="fret", G="plain")
