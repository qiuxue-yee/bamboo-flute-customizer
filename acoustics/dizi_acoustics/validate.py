"""All comparisons: matrix model against finite elements and against published measurements."""
import json, sys, time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
import numpy as np
from . import fem1d, fem3d, tmm
from .air import air, lab
from .instruments import (DATA, FIRST, SECOND, KEYS, bangdi, patent, target, SEMITONE_OF_1)
from .player import played, pitch, scale
from .tmm import Membrane, Options, admittance_peaks, cents, input_impedance, resonance

R1 = lambda v: np.round(np.asarray(v, float), 1).tolist()


# ---------------------------------------------------------------- measured F bangdi

def bangdi_peaks():
    fl, d = bangdi(); out = {"note": d["notes"], "fingering": d["fingerings"]}
    for state, mem, key in (("sealed", None, "peaks_sealed"), ("membrane", Membrane(), "peaks_membrane")):
        for tag, extra in (("as_dimensioned", 0.0), ("with_published_embouchure_term", -1.7e-3)):
            o = Options(air=lab(20, 0.4), membrane=mem, closure="flat", emb_t_extra=extra)
            E, F = [], []
            for i, p in enumerate(d["fingerings"]):
                pk = np.array([q[0] for q in admittance_peaks(lambda f: input_impedance(f, fl, p, o), 300, 3600)])
                row = [pk[np.argmin(abs(pk - d[key][k][i]))] for k in ("f1", "f2", "f3")]
                F.append(row); E.append([float(cents(r, d[key][k][i])) for r, k in zip(row, ("f1", "f2", "f3"))])
            E = np.array(E)
            out[f"{state}_{tag}"] = dict(
                model_hz=R1(F), error_cents=R1(E), mean_error=R1(E.mean(0)), sd=R1(E.std(0)),
                rms_after_removing_mean_f1f2=round(float(np.sqrt(np.mean((E[:, :2] - E[:, :2].mean(0)) ** 2))), 1))
    m = np.array(d["peaks_membrane"]["f1"]); s = np.array(d["peaks_sealed"]["f1"])
    M = np.array(out["membrane_as_dimensioned"]["model_hz"]); S = np.array(out["sealed_as_dimensioned"]["model_hz"])
    out["membrane_shift_f1_cents"] = dict(measured=R1(cents(m, s)), model=R1(cents(M[:, 0], S[:, 0])))
    m2 = np.array(d["peaks_membrane"]["f2"]); s2 = np.array(d["peaks_sealed"]["f2"])
    out["membrane_shift_f2_cents"] = dict(measured=R1(cents(m2, s2)), model=R1(cents(M[:, 1], S[:, 1])))
    return out


def bangdi_curves(p="XXXXOO"):
    fl, _ = bangdi(); f = np.arange(150, 4001, 5.0); gas = air(20, .4)
    o = Options(air=lab(20, .4), closure="flat")
    Zc = gas.rho * gas.c / (np.pi * fl.emb_b ** 2)
    return f, np.abs(Zc / input_impedance(f, fl, p, o))


# ---------------------------------------------------------------- finite elements

DROP = 1.0          # mm; closed holes end 1 mm below the outer surface in both models


def _fem_row(a):
    kind, p, guess = a
    gas = air(20, .4)
    if kind == "bangdi":
        fl, _ = bangdi()
    else:
        from .design import load
        fl = load(kind)
    o = Options(air=lab(20, .4), closure="flat", closure_t=-DROP / 1e3)
    zi = lambda q: (lambda f: input_impedance(f, fl, p, q))
    ft = resonance(zi(o), guess); ft0 = resonance(zi(replace(o, interaction=False)), guess)
    m = fem3d.from_flute(fl, p, DROP, gas, h_hole=1.6, h_bore=3.0)
    ff = m.resonance(ft)
    return dict(instrument=kind, fingering=p, tmm=ft, tmm_no_interaction=ft0, fem=ff, ndof=m.ndof,
                cents=float(cents(ft, ff)), cents_no_interaction=float(cents(ft0, ff)))


def fem_rows(kinds, workers=3):
    jobs = []
    for k in kinds:
        if k == "bangdi":
            _, d = bangdi()
            jobs += [(k, p, .965 * f) for p, f in zip(d["fingerings"], d["peaks_sealed"]["f1"])]
        else:
            jobs += [(k, p, target(k, s) * 1.045) for _, p, s in FIRST]
    with ProcessPoolExecutor(workers) as ex:
        return list(ex.map(_fem_row, jobs))


def _mesh_row(a):
    kind, p, scale, r_out = a
    from .design import load
    fl = bangdi()[0] if kind == "bangdi" else load(kind)
    gas = air(20, .4); o = Options(air=lab(20, .4), closure="flat", closure_t=-DROP / 1e3)
    g = dict(bangdi={"XXXXXX": 533., "OXXOOO": 1000.}).get(kind, {}).get(p) or target(kind, dict((b, c) for _, b, c in FIRST)[p]) * 1.045
    ft = resonance(lambda f: input_impedance(f, fl, p, o), g)
    for q in (scale, .97 * scale, 1.03 * scale, .94 * scale):      # some meshes hold an element too distorted to map
        try:
            m = fem3d.from_flute(fl, p, DROP, gas, h_hole=1.6 * q, h_bore=3.0 * q, h_out=16.0 * q, r_out=r_out); break
        except Exception as e:
            if "Newton" not in str(e): raise
    else:
        return None
    return dict(instrument=kind, fingering=p, element_size_factor=scale, factor_meshed=round(q, 3), outer_radius_mm=r_out, ndof=m.ndof, hz=m.resonance(ft))


def extrapolate(rows):
    """Fit f(h) = f0 + C h^p to the element-size series of each case; the error of the mesh in use is C (h = 1)."""
    from scipy.optimize import least_squares
    out = []
    for k in dict.fromkeys((r["instrument"], r["fingering"]) for r in rows):
        q = [r for r in rows if (r["instrument"], r["fingering"]) == k and r["outer_radius_mm"] == 60.0]
        h = np.array([r["factor_meshed"] for r in q]); f = np.array([r["hz"] for r in q]); y = cents(f, f[np.argmin(h)])
        s = least_squares(lambda v: v[0] + v[1] * h ** v[2] - y, [-1., 1., 1.5], bounds=([-20, 0, 0.8], [20, 20, 4]))
        out.append(dict(instrument=k[0], fingering=k[1], order=round(float(s.x[2]), 1), used_mesh_reads_high_by_cents=round(float(s.x[1]), 1)))
    return out


def mesh_convergence(cases=(("D", "XXXXXX"), ("D", "OXXOOO"), ("G", "OOOOOO")), scales=(1.3, 1.0, 0.8, 0.65), radii=(45.0, 80.0), workers=2):
    """Change of the 3-D resonance with element size and with the size of the air domain (used: factor 1, 60 mm)."""
    jobs = [(k, p, s, 60.0) for k, p in cases for s in scales] + [(k, p, 1.0, r) for k, p in cases for r in radii]
    with ProcessPoolExecutor(workers) as ex:
        rows = [r for r in ex.map(_mesh_row, jobs) if r]
    fine = {(r["instrument"], r["fingering"]): r["hz"] for r in rows if r["element_size_factor"] == min(scales)}
    used = {(r["instrument"], r["fingering"]): r["hz"] for r in rows if r["element_size_factor"] == 1.0 and r["outer_radius_mm"] == 60.0}
    for r in rows:
        k = (r["instrument"], r["fingering"]); r["minus_finest_cents"] = round(float(cents(r["hz"], fine[k])), 2)
        r["minus_used_cents"] = round(float(cents(r["hz"], used[k])), 2)
    return dict(rows=rows, extrapolation=extrapolate(rows), elements="mm at factor 1: 1.6 near holes, 3.0 in the bore, 16 outside",
                largest_used_minus_finest_cents=max(abs(float(cents(used[k], fine[k]))) for k in used),
                largest_change_with_outer_radius_cents=max(abs(r["minus_used_cents"]) for r in rows if r["outer_radius_mm"] != 60.0))


def _hole_row(a):
    """Outer correction of one open hole from a 3-D solution, lossless, 700 Hz."""
    ar, t, b = a
    g = air(20.); L = 30.0; f = 700.0
    m = fem3d.Model([(0, ar), (2 * L, ar)], t, [dict(x=L, b=b, state="open")], g, mouth_end=True,
                    flanged_end="closed", h_hole=min(1.3, b / 3.2), h_bore=2.2, r_out=50.0)
    Z = m.Z(f, losses=False).imag
    k = 2 * np.pi * f / g.c; S = np.pi * (ar / 1e3) ** 2; Z0 = g.rho * g.c / S
    b_, a_, t_ = b / 1e3, ar / 1e3, t / 1e3
    ta = tmm.t_series(b_, a_, t_, True)
    # undo the bore: line L, half series term, hole in parallel with (half series + stopped line L)
    T = np.tan(k * L / 1e3)
    X = Z                                        # X = Z0 (Xh + Z0 T)/(Z0 - Xh T)
    Xh = Z0 * (X - Z0 * T) / (Z0 + X * T)
    Xh -= k * ta / 2 * Z0
    Xc = -Z0 / T + k * ta / 2 * Z0
    Xs = Xh * Xc / (Xc - Xh)
    total = np.arctan(Xs / (g.rho * g.c / (np.pi * b_ ** 2))) / k     # t + tm + ti + tr
    tm = tmm.t_match_flush(b_, a_)                                    # Dickens eq. 2.34
    ti = (0.82 - 1.4 * (b / ar) ** 2 + 0.75 * (b / ar) ** 2.7) * b_   # Dickens eq. 2.39
    ours = t_ + tmm.t_match_drilled(b_, a_, t_) + tmm.t_inner(b_, a_, k * a_) + tmm.t_radiation(b_, a_, t_)
    return dict(a=ar, t=t, b=b, fem_total_mm=total * 1e3, formula_total_mm=ours * 1e3,
                fem_delta_over_b=(total - t_ - tm - ti) / b_, ndof=m.ndof)


def single_holes(workers=3):
    jobs = [(7.5, t, b) for t in (1.0, 2.5, 5.0) for b in (3.0, 4.5, 6.0)] + [(7.5, 4.0, b) for b in (3.75, 4.3, 5.0)]
    with ProcessPoolExecutor(workers) as ex:
        return list(ex.map(_hole_row, jobs))


def one_d():
    """Matrix model against 1-D finite elements on the measured tapered bore with a played-air gradient."""
    from .air import PLAYED
    fl, d = bangdi(); rows = []
    o = Options(air=PLAYED, closure="flat", interaction=False, dx=0.004)
    xs, rs = np.array(fl.bore).T
    for p in d["fingerings"]:
        def Zd(f):
            f = float(np.atleast_1d(f)[0]); fa = np.array([f]); L = []
            for kind, h, op in [("m", fl.membrane, False)] + [("f", h, c == "O") for c, h in zip(p, fl.fingers)] + \
                               [("v", h, True) for h in fl.vents]:
                a = float(fl.radius(h.x)); t = fl.wall; g = o.air.at(h.x); k = 2 * np.pi * fa / g.c
                Za = 1j * k * h.n * tmm.t_series(h.b, a, t, op) * g.rho * g.c / (np.pi * a * a)
                if op:
                    Z0 = g.rho * g.c / (np.pi * h.b ** 2)
                    Y = h.n / (tmm.open_hole_inner_Z(fa, h, a, t, g, o) + Z0 * (1j * np.tan(k * tmm.t_radiation(h.b, a, t)) + (k * h.b) ** 2 / 4))
                else:
                    Y = tmm.closed_hole_Y(fa, h, a, t, g, o)
                L.append((h.x, Za[0], Y[0]))
            Ze = tmm._pipe_end_Z(fa, float(fl.radius(fl.end)), fl.wall, o.air.at(fl.end))[0]
            return fem1d.solve(f, fl.radius, o.air, 0.0, fl.end, L, Ze, breaks=xs)
        fun = lambda f: np.array([tmm.bore_to_mouth(q, fl, np.array([Zd(q)]), o)[0] for q in np.atleast_1d(f)])
        i = d["fingerings"].index(p); g0 = d["peaks_sealed"]["f1"][i]
        a_ = resonance(lambda f: input_impedance(f, fl, p, o), g0)
        b_ = resonance(fun, a_, 0.01, 5)
        rows.append(dict(fingering=p, tmm=a_, fem1d=b_, cents=float(cents(a_, b_))))
    return rows


# ---------------------------------------------------------------- published instruments, played

def published_instruments():
    out = {}
    for k in KEYS:
        fl = patent(k); r = {}
        for st, mem in (("membrane", Membrane()), ("sealed", None)):
            o = played(mem)
            r[st] = dict(first=R1(scale(fl, k, o)), second=R1(scale(fl, k, o, rows=SECOND)))
        out[k] = r
    A = np.array([out[k]["membrane"]["first"] for k in KEYS])
    out["summary"] = dict(degrees=[r[0] for r in FIRST], degrees_second=[r[0] for r in SECOND],
                          key_mean=R1(A.mean(1)), key_sd=R1(A.std(1)), overall_mean=float(round(A.mean(), 1)),
                          pitch_shift_sealed_minus_membrane_D_XOOOOO=round(out["D"]["sealed"]["first"][5] - out["D"]["membrane"]["first"][5], 1),
                          tsai_measured_D_XOOOOO=[round(float(cents(733, 725)), 1), round(float(cents(751, 735)), 1)])
    return out


def membrane_refit(fms=(4000., 3600., 3300., 3100., 2900.)):
    """Root-mean-square misfit of the membrane's pitch shift against the 14 measured shifts."""
    fl, d = bangdi(); S, W = d["peaks_sealed"], d["peaks_membrane"]
    meas = np.array([cents(W[q], S[q]) for q in ("f1", "f2")])
    def pk(m):
        o = Options(air=lab(20, .4), membrane=m, closure="flat")
        return np.array([[resonance(lambda f: input_impedance(f, fl, p, o), S[q][i] * .96) for i, p in enumerate(d["fingerings"])] for q in ("f1", "f2")])
    base = pk(None); rows = []
    for fm in fms:
        e = cents(pk(Membrane(fm=fm)), base) - meas
        rows.append(dict(fm_hz=fm, rms_cents=round(float(np.sqrt((e ** 2).mean())), 1), mean_error_f1=round(float(e[0].mean()), 1), mean_error_f2=round(float(e[1].mean()), 1)))
    return dict(rows=rows, adopted_fm_hz=Membrane().fm, published_fm_hz=4000.0, measured_shift_f1=R1(meas[0]), measured_shift_f2=R1(meas[1]))


def oval_holes(key="D", patterns=("XXXXXX", "XXXOOO", "OOOOOO")):
    """Effect of oval holes at equal area (3-D): the embouchure hole as specified, and finger holes 1.19:1."""
    from .design import load
    fl = load(key); gas = air(20, .4); o = Options(air=lab(20, .4), closure="flat", closure_t=-DROP / 1e3); rows = []
    for p in patterns:
        g = resonance(lambda f: input_impedance(f, fl, p, o), target(key, dict((b, c) for _, b, c in FIRST)[p]) * 1.045)
        r = [fem3d.from_flute(fl, p, DROP, gas, h_hole=1.6, h_bore=3.0, oval=a, oval_fingers=b).resonance(g)
             for a, b in ((1.0, 1.0), (10.25 / 8.75, 1.0), (10.25 / 8.75, 9.25 / 7.75))]
        rows.append(dict(fingering=p, oval_embouchure_cents=float(cents(r[1], r[0])), oval_finger_holes_too_cents=float(cents(r[2], r[0]))))
    return rows
