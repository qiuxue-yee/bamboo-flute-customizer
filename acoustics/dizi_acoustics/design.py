"""Choose hole positions and sizes for one key so that the played scale is in tune.

Unknowns (14): x of the six finger holes and of the back end-hole pair, six hole radii,
plug distance. Fixed from published instruments: bore, wall, embouchure hole, membrane hole,
offsets of the two front end-holes and of the open end from the back holes.
"""
import json, sys
from dataclasses import replace
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
from .tmm import Flute, Hole, Membrane, cents
from .player import played, pitch
from .instruments import FIRST, SECOND, KEYS, SEMITONE_OF_1, patent, target, note_name

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"

# Hard limits, from published instruments (SOURCES.md):
D_MIN, D_MAX = 7.0e-3, 9.6e-3         # hole axes in CN203480822U run from 7 to 10 mm
D_PREF = 8.6e-3                       # between 8.5 (patent, equal area) and 8.8 (measured F bangdi)
GAP_MIN, GAP_MAX = 15.0e-3, 39.0e-3   # centre to centre; the range of the patent mid-range gaps
CORK = (7e-3, 11e-3)                  # patent range is 5 to 11 mm; 7 leaves 1.9 mm to the hole edge
EXTENSION = 4e-3                      # nominal opening of the tuning joint, part of every x

# The matrix model reads higher than the 3-D finite elements by a nearly key-independent amount
# (first design pass, mean of five keys, standard deviation below 1 cent: [-2.4, 2.4, 3.3, 4.1, 4.2, 4.7, 8.0, 5.1]).
# The design aims half way, so the two methods straddle the target.
AIM = np.array([-1.2, 1.2, 1.7, 2.0, 2.1, 2.3, 4.0, 2.6])


def template(key):
    """Fixed parts of the design. Bore and wall are the patent mid-range values."""
    p = patent(key)
    back = p.vents[0].x
    return dict(a=p.bore[0][1], wall=round(p.wall, 5), emb_b=p.emb_b, mem=p.membrane,
                dv=[v.x - back for v in p.vents] + [p.end - back], start=p)


def make(key, x, d, cork, tpl=None):
    """x: h6..h1 and back hole (m); d: h6..h1 diameters (m)."""
    T = tpl or template(key)
    v = [x[6] + q for q in T["dv"]]
    bv = D_PREF / 2
    return Flute(((-cork, T["a"]), (v[3], T["a"])), T["wall"], T["emb_b"], T["mem"],
                 tuple(Hole(float(x[i]), float(d[i]) / 2, f"h{6 - i}") for i in range(6)),
                 (Hole(v[0], bv, "back", 2), Hole(v[1], bv, "front2"), Hole(v[2], bv, "front1")), key)


def errors(fl, key, opt, rows, start=None, span=0.06, n=13):
    out = []
    for i, (_, p, s) in enumerate(rows):
        t = target(key, s)
        g = t if start is None else start[i]
        f = pitch(fl, p, g, opt, span=span, n=n)
        if not np.isfinite(f):
            f = pitch(fl, p, g, opt, span=0.16, n=33)
        out.append(cents(f, t) if np.isfinite(f) else 300.0)
    return np.array(out)


def optimise(key, membrane=Membrane(), w2=0.15, wd=3.0, verbose=0):
    """Least squares on cents. Second octave is weighted lightly, sizes are pulled to D_PREF."""
    T = template(key); p = T["start"]; opt = played(membrane)
    x0 = np.array([h.x for h in p.fingers] + [p.vents[0].x])
    gmin = np.maximum(GAP_MIN, np.diff(x0[:6]) - 2e-3 - 1e3 * (np.diff(x0[:6]) > 21e-3))   # small gaps: published - 2 mm

    def unpack(q):
        return q[:7] / 1e3, q[7:13] / 1e3, q[13] / 1e3

    def res(q):
        x, d, ck = unpack(q)
        fl = make(key, x, d, ck, T)
        e1 = errors(fl, key, opt, FIRST); e2 = errors(fl, key, opt, SECOND)
        gaps = np.diff(x[:6])
        pen = np.concatenate([np.minimum(gaps - gmin, 0), np.maximum(gaps - GAP_MAX, 0)]) * 2e4
        pref = wd * (d - D_PREF) * 1e3
        smooth = 0.15 * (ck * 1e3 - 8.5)
        # second-octave notes: only departures from their own common offset matter most
        return np.concatenate([e1 - AIM, w2 * e2, pen, pref, [smooth]])

    q0 = np.concatenate([x0 * 1e3, np.full(6, D_PREF * 1e3), [8.5]])
    lo = np.concatenate([x0 * 1e3 - 25, np.full(6, D_MIN * 1e3), [CORK[0] * 1e3]])
    hi = np.concatenate([x0 * 1e3 + 25, np.full(6, D_MAX * 1e3), [CORK[1] * 1e3]])
    s = least_squares(res, q0, bounds=(lo, hi), x_scale=np.concatenate([np.full(7, 1.0), np.full(6, 0.3), [1.0]]),
                      diff_step=1e-4, max_nfev=25, ftol=1e-6, verbose=verbose)
    # round to what a CAD file should hold: 0.1 mm in position, 0.05 mm in diameter
    x, d, ck = unpack(s.x)
    x, d, ck = np.round(x, 4), np.round(d * 2e4) / 2e4, round(ck * 2e3) / 2e3
    fl = make(key, x, d, ck, T)
    return fl, errors(fl, key, opt, FIRST), errors(fl, key, opt, SECOND)



# ---------------------------------------------------------------- files

ROLE = {True: "final design; build this one",
        False: "variant for a flute that will always be played with the membrane hole taped over; not the final design"}


def geometry(fl, key, membrane=True):
    """Plain dictionary in millimetres for the CAD step. Convention in README.md."""
    p = patent(key); mm = lambda v: round(float(v) * 1e3, 3)
    e, m = (10.25, 8.75), (8.0, 7.0)               # patent mid-range axes
    hole = lambda n, x, ang, dx, dc, kind: dict(name=n, kind=kind, x=mm(x), angle_deg=ang, size_axial=dx, size_around=dc)
    H = [hole("embouchure", 0, 0, *e, "embouchure"), hole("membrane", fl.membrane.x, 0, *m, "membrane")]
    H += [hole(h.name, h.x, 0, mm(2 * h.b), mm(2 * h.b), "finger") for h in fl.fingers]
    dv = mm(2 * fl.vents[0].b)
    H += [hole("back_a", fl.vents[0].x, 130, dv, dv, "vent"), hole("back_b", fl.vents[0].x, 230, dv, dv, "vent"),
          hole("front2", fl.vents[1].x, 0, dv, dv, "vent"), hole("front1", fl.vents[2].x, 0, dv, dv, "vent")]
    a = mm(2 * fl.bore[0][1]); total = {"C": 680, "D": 630, "E": 580, "F": 530, "G": 480}[key]
    return dict(
        key=key, all_closed_note=note_name(key, -5), three_open_note=note_name(key, 0), units="mm, degrees",
        convention="x = 0 at the embouchure-hole centre, +x towards the open end. angle_deg is measured about the bore "
                   "axis from the line of the embouchure and finger holes (0 = front, 180 = back), looking from the head "
                   "towards the open end, clockwise. Hole axes are radial and meet the bore axis. size_axial / size_around "
                   "are the hole's full axes along the tube and across it, straight through the wall with no undercut.",
        bore_diameter=a, outer_diameter=round(a + 2 * mm(fl.wall), 3), wall=mm(fl.wall),
        plug_face_x=round(-mm(fl.cork), 3), open_end_x=mm(fl.end),
        head_end_x_suggested=round(mm(fl.end) - total, 1), total_length_suggested=total, holes=H,
        tuning_joint=dict(x_min=14.0, x_max=round(mm(fl.membrane.x) - 8, 1), nominal_opening=EXTENSION * 1e3,
                          range=[0.0, 12.0],
                          note="Every x downstream of the joint already includes the nominal 4 mm opening. "
                               "Pushing the joint home raises the pitch, pulling it out lowers it."),
        design_state="membrane fitted" if membrane else "membrane hole sealed flat with tape",
        role=ROLE[membrane])


def load(key, variant=""):
    g = json.loads((RES / f"geometry_{key}{variant}.json").read_text())
    return from_geometry(g)


def from_geometry(g):
    eq = lambda h: float(np.sqrt(h["size_axial"] * h["size_around"])) / 2e3
    H = {h["name"]: h for h in g["holes"]}
    h = lambda n, name=None, k=1: Hole(H[n]["x"] / 1e3, eq(H[n]), name or n, k)
    a = g["bore_diameter"] / 2e3
    return Flute(((g["plug_face_x"] / 1e3, a), (g["open_end_x"] / 1e3, a)), g["wall"] / 1e3, eq(H["embouchure"]),
                 h("membrane"), tuple(h(f"h{i}") for i in range(6, 0, -1)),
                 (h("back_a", "back", 2), h("front2"), h("front1")), g["key"])


def _job(a):
    key, sealed = a
    return key, sealed, optimise(key, None if sealed else Membrane())


def run(workers=5):
    from concurrent.futures import ProcessPoolExecutor
    RES.mkdir(exist_ok=True); rep = {}
    with ProcessPoolExecutor(workers) as ex:
        for key, sealed, (fl, a, b) in ex.map(_job, [(k, s) for s in (False, True) for k in KEYS]):
            v = "_sealed" if sealed else ""
            (RES / f"geometry_{key}{v}.json").write_text(json.dumps(geometry(fl, key, not sealed), indent=1))
            rep[key + v] = dict(first=np.round(a, 1).tolist(), second=np.round(b, 1).tolist())
            print(key + v, "x", [round(h.x * 1e3, 1) for h in fl.fingers] + [round(fl.vents[0].x * 1e3, 1)],
                  "d", [round(h.b * 2e3, 2) for h in fl.fingers], "cork", fl.cork * 1e3, rep[key + v], flush=True)
    return rep


if __name__ == "__main__":
    run()
