"""Played notes of each design: frequencies, cents, resonances for sound synthesis, tuning joint."""
import json
from dataclasses import replace
import numpy as np
from .design import RES, load
from .instruments import FIRST, SECOND, KEYS, note_name, target
from .player import pitch, played, z_face, scale
from .tmm import Membrane, cents, input_impedance, downstream_Z, Flute

NOTE_COLUMNS = "degree, note, fingering, target_hz, model_hz, cents"


def resonances(fl, pattern, opt, fmax=6000.0):
    """Peaks of |1/(Z_in + Z_face)| with quality factors: a modal description of the played tube."""
    f = np.arange(200.0, fmax, 2.0)
    y = np.abs(1 / (input_impedance(f, fl, pattern, opt) + z_face(f, 1.0, opt.air)))
    out = []
    for i in np.where((y[1:-1] > y[:-2]) & (y[1:-1] >= y[2:]))[0] + 1:
        h = y[i] / np.sqrt(2); a = b = i
        while a > 0 and y[a] > h: a -= 1
        while b < len(f) - 1 and y[b] > h: b += 1
        if y[a] > h or y[b] > h:
            continue
        lo = f[a] + (h - y[a]) / (y[a + 1] - y[a]) * 2; hi = f[b - 1] + (h - y[b - 1]) / (y[b] - y[b - 1]) * 2
        out.append((float(f[i]), float(f[i] / (hi - lo)), float(y[i])))
    if not out:
        return []
    m = max(q[2] for q in out)
    return [dict(hz=round(p, 1), Q=round(q, 1), relative_admittance=round(v / m, 4)) for p, q, v in out]


def joint(fl, delta):
    """Move everything downstream of the tuning joint by delta metres."""
    s = lambda h: replace(h, x=h.x + delta)
    return replace(fl, membrane=s(fl.membrane), fingers=tuple(map(s, fl.fingers)), vents=tuple(map(s, fl.vents)),
                   bore=(fl.bore[0], (fl.bore[1][0] + delta, fl.bore[1][1])))


def key_notes(key):
    fl, opt = load(key), played(); fem = {}
    p = RES / "fem3d_check.json"
    if p.exists():
        for r in json.loads(p.read_text()):
            if r["instrument"] == key:
                fem[r["fingering"]] = round(-r["cents"], 1)
    rows = []
    for octave, R in (("first", FIRST), ("second", SECOND)):
        for d, pat, s in R:
            t = target(key, s); f = pitch(fl, pat, t, opt)
            row = dict(degree=d, note=note_name(key, s), octave=octave, fingering=pat, target_hz=round(t, 2),
                       model_hz=round(f, 2), cents=round(float(cents(f, t)), 1), resonances=resonances(fl, pat, opt))
            if octave == "first" and pat in fem:
                row["fem3d_minus_matrix_cents"] = fem[pat]
            rows.append(row)
    tape = np.round(scale(fl, key, played(None)), 1).tolist()
    ext = [0, 2, 4, 6, 8, 10, 12]
    slide = {str(e): np.round(scale(joint(fl, (e - 4) / 1e3), key, opt), 1).tolist() for e in ext}
    half = pitch(fl, "DOOOOO", target(key, 5), opt)
    return dict(key=key, a4_hz=440.0, columns_note="fingering is written from the mouth: hole 6 ... hole 1, X closed, O open",
                air="30.3 - 7.7 x degC along the bore (x in m), saturated, 2.5 % CO2: a warmed-up flute in a room near 22 degC",
                notes=rows, first_octave_degrees=[r[0] for r in FIRST],
                same_flute_with_membrane_hole_taped_cents=tape, tuning_joint_opening_mm_to_cents=slide,
                half_hole_4=dict(fingering="hole 6 half covered, others open", cents=round(float(cents(half, target(key, 5))), 1)))


def standing_waves(key, n=500):
    """|p| and signed p along the bore at each played pitch, normalised to its maximum."""
    fl, opt = load(key), played(); out = {}
    for d, pat, s in FIRST:
        f = pitch(fl, pat, target(key, s), opt)
        x = np.linspace(0, fl.end * .9995, n)
        out[d] = (f, x, pressure_profile(fl, pat, f, opt, x), pat)
    return fl, out


def pressure_profile(fl, pattern, f, opt, xs):
    """Pressure along the bore from the nodal solution, continued inside each segment."""
    from . import tmm
    fa = np.array([f])
    # march upstream-to-downstream using state (p, u) at x = 0
    Z = downstream_Z(fa, fl, pattern, opt)[0]
    # openings interact, so take shunt admittances from the solved nodal pressures
    p0, P, pos = downstream_Z(fa, fl, pattern, opt, want_profile=True)
    items = [(fl.membrane.x, "mem", fl.membrane)]
    items += [(h.x, "open" if c == "O" else "closed", h) for c, h in zip(pattern, fl.fingers)]
    items += [(h.x, "open", h) for h in fl.vents]
    items.sort(key=lambda q: q[0]); items.append((fl.end, "end", None))
    st = np.array([Z, 1.0], complex); x = 0.0; out = np.zeros(len(xs), complex); node = {round(q, 9): i + 1 for i, q in enumerate(pos)}
    Pn = P[0]
    seg = lambda s, a, b: (np.linalg.inv(tmm._bore_matrix(fa, fl, a, b, opt)[0]) @ s) if b > a else s
    for xh, kind, h in items:
        m = (xs >= x) & (xs <= xh)
        for i in np.where(m)[0]:
            out[i] = seg(st, x, xs[i])[0]
        st = seg(st, x, xh)
        if kind == "end":
            break
        a = float(fl.radius(xh)); g = opt.air.at(xh); k = 2 * np.pi * f / g.c
        Za = 1j * k * h.n * tmm.t_series(h.b, a, fl.wall, kind == "open") * g.rho * g.c / (np.pi * a * a)
        st = np.array([st[0] - Za / 2 * st[1], st[1]])
        if kind == "open":
            nxt = Pn[node[round(xh, 9)] + 1]          # pressure at the next opening fixes the flow that goes on
            st = np.array([st[0], _flow_to(fa, fl, pattern, opt, xh, st[0], nxt, items, Za)])
        else:
            st = np.array([st[0], st[1] - st[0] * tmm.closed_hole_Y(fa, h, a, fl.wall, g, opt, opt.membrane if kind == "mem" else None)[0]])
        st = np.array([st[0] - Za / 2 * st[1], st[1]]); x = xh
    v = out / out[np.argmax(np.abs(out))]
    return v.real


def _flow_to(fa, fl, pattern, opt, xh, p, pnext, items, Za):
    """Volume flow leaving an open hole's node downstream, from the pressures at both ends of that stretch."""
    from . import tmm
    M = tmm.series(np.array([Za / 2])); x = xh
    for q, kind, h in items:
        if q <= xh + 1e-9:
            continue
        M = M @ tmm._bore_matrix(fa, fl, x, q, opt)
        if kind == "end":
            break
        a = float(fl.radius(q)); g = opt.air.at(q); k = 2 * np.pi * fa / g.c
        Zb = 1j * k * h.n * tmm.t_series(h.b, a, fl.wall, kind == "open") * g.rho * g.c / (np.pi * a * a)
        M = M @ tmm.series(Zb / 2)
        if kind == "open":
            break
        M = M @ tmm.shunt(tmm.closed_hole_Y(fa, h, a, fl.wall, g, opt, None)) @ tmm.series(Zb / 2)
        x = q
    (A, B), (C, D) = M[0]
    return C * pnext + D * (p - A * pnext) / B
