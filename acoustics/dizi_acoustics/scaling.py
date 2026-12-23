"""What happens when a D dizi is shortened to play in G, and which dimensions scale how."""
from dataclasses import replace
import numpy as np
from .air import PLAYED, Air
from .design import load
from .instruments import FIRST, SECOND, KEYS, patent, target, SEMITONE_OF_1
from .player import pitch, played, scale, z_face
from .tmm import (Flute, Hole, Membrane, cents, input_impedance, resonance, t_inner, t_radiation, t_match_drilled)


def _map(fl, X=lambda x: x, r=1.0, wall=1.0, holes=1.0, name=""):
    h = lambda q: replace(q, x=X(q.x), b=q.b * holes)
    return Flute(tuple((X(x) if x > 0 else x * r, a * r) for x, a in fl.bore), fl.wall * wall, fl.emb_b * holes,
                 h(fl.membrane), tuple(map(h, fl.fingers)), tuple(map(h, fl.vents)), name)


def _tune(make, key, opt, lo, hi):
    """Pick the single free length so that the all-closed note is right."""
    from scipy.optimize import brentq
    t = target(key, -5)
    g = lambda s: cents(pitch(make(s), "XXXXXX", t, opt, span=0.25, n=61), t)
    return brentq(g, lo, hi, xtol=1e-5)


def experiments(src="D", dst="G"):
    """Cents errors of four ways to turn the src design into dst."""
    fl, opt = load(src), played(); q = target(src, 0) / target(dst, 0); out = {}
    rows = [(d, p, s) for d, p, s in FIRST]
    def add(name, f, note, o=opt):
        e = np.array([cents(pitch(f, p, target(dst, s), o, span=0.35, n=121), target(dst, s)) for _, p, s in rows])
        out[name] = dict(cents=np.round(e, 1).tolist(), after_retuning_to_5=np.round(e - e[0], 1).tolist(), how=note,
                         h_x_mm=np.round([h.x * 1e3 for h in f.fingers], 1).tolist())
    # A single cut cannot do it: report how much would have to go and what stands in the way.
    t = target(dst, -5); x = [h.x for h in fl.fingers]
    need = 0.5 * PLAYED.at(0.15).c * (1 / target(src, -5) - 1 / t)
    out["single_cut"] = dict(needed_mm=round(need * 1e3, 1), room_between_mouth_and_membrane_mm=round((fl.membrane.x - fl.emb_b - fl.membrane.b) * 1e3, 1),
                             room_between_hole1_and_back_hole_mm=round((fl.vents[0].x - x[-1] - fl.vents[0].b - fl.fingers[-1].b) * 1e3, 1),
                             how="length that must disappear for the lowest note, against the free tube that could be cut out")
    # 1 multiply every axial distance by the frequency ratio
    add("scale_axial", _map(fl, lambda x: x * q), f"every distance along the tube times {q:.4f}; bore, holes and wall unchanged")
    # 2 same, but with the factor chosen so that the lowest note is right
    s = _tune(lambda c: _map(fl, lambda x: x * c), dst, opt, 0.55, 0.85)
    add("scale_axial_tuned", _map(fl, lambda x: x * s), f"every distance along the tube times {s:.4f}, chosen to tune the lowest note")
    # 3 scale every dimension of the tube, the player and the membrane stay the same
    add("scale_all", _map(fl, lambda x: x * q, q, q, q), f"every dimension of the tube times {q:.4f}; lips and membrane material unchanged")
    out["target"] = dict(cents=np.round(scale(load(dst), dst, opt), 1).tolist(), how=f"the {dst} design of this work",
                         h_x_mm=np.round([h.x * 1e3 for h in load(dst).fingers], 1).tolist())
    out["ratio"] = q; out["degrees"] = [r[0] for r in FIRST]
    return out


def lossless_similarity(src="D", dst="G"):
    """Full geometric scaling in a model without losses, with the mouth impedance scaled too."""
    from . import tmm
    from .air import air, Column, lab
    fl = load(src); q = target(src, 0) / target(dst, 0); f2 = _map(fl, lambda x: x * q, q, q, q)
    old = tmm.line
    def ideal(f, a, gas, rough=1.0):
        S = np.pi * a * a
        return 1j * 2 * np.pi * f / gas.c, np.full(len(f), gas.rho * gas.c / S, complex)
    r = {}
    for tag, loss in (("lossless", False), ("with wall losses", True)):
        tmm.line = old if loss else ideal
        try:
            o = replace(played(None), air=lab(25.0), dx=0.012); o2 = replace(o, dx=0.012 * q)
            a = np.array([resonance(lambda f: input_impedance(f, fl, p, o), target(src, s), .3, 91) for _, p, s in FIRST])
            b = np.array([resonance(lambda f: input_impedance(f, f2, p, o2), target(dst, s), .3, 91) for _, p, s in FIRST])
            r[tag] = np.round(cents(b * q, a), 2).tolist()
        finally:
            tmm.line = old
    return dict(cents_departure_from_exact_transposition=r, degrees=[x[0] for x in FIRST],
                note="embouchure hole open to the measuring plane, no player term")


def corrections(key):
    """Lengths that do not shrink with the scale: end corrections at each hole and at the mouth, mm."""
    fl, opt = load(key), played(); g = PLAYED.at(0.1); rows = []
    for i, (deg, p, s) in enumerate(FIRST):
        f = pitch(fl, p, target(key, s), opt, span=.05, n=11)
        half = g.c / (2 * f)
        # the first open opening from the mouth
        opens = [h for c, h in zip(p, fl.fingers) if c == "O"] + [fl.vents[0]]
        x = opens[0].x
        rows.append(dict(degree=deg, half_wave_mm=round(half * 1e3, 1), first_open_x_mm=round(x * 1e3, 1),
                         missing_mm=round((half - x) * 1e3, 1)))
    a, t = fl.bore[0][1], fl.wall
    h = fl.fingers[2]
    te = t + t_match_drilled(h.b, a, t) + t_inner(h.b, a) + t_radiation(h.b, a, t)
    f5 = np.array([target(key, 0)]); kz = 2 * np.pi * f5 / g.c
    mouth = float((np.arctan((z_face(f5).imag * np.pi * a * a / (g.rho * g.c))) / kz)[0])
    te_m = t + t_match_drilled(fl.emb_b, a, t) + t_inner(fl.emb_b, a)
    return dict(rows=rows, hole_te_mm=round(te * 1e3, 2), hole_te_as_bore_mm=round(te * (a / h.b) ** 2 * 1e3, 1),
                mouth_player_as_bore_mm=round(mouth * 1e3, 1), mouth_chimney_as_bore_mm=round(te_m * (a / fl.emb_b) ** 2 * 1e3, 1))


# Hole 1 ... hole 6 as fractions of the distance embouchure to back holes, the same for every key;
# a rule attributed to the maker Zhou Linsheng on the page cited as [3] in SOURCES.md.
MAKER_RATIOS = (0.84, 0.74, 0.69, 0.59, 0.51, 0.44)


def maker_ratios():
    """Our designs in the same form. The optimiser did not use the rule."""
    r = {k: np.round([h.x / load(k).vents[0].x for h in load(k).fingers[::-1]], 3).tolist() for k in KEYS}
    return dict(rule=MAKER_RATIOS, holes=["h1", "h2", "h3", "h4", "h5", "h6"], designs=r,
                largest_difference=round(float(np.max(np.abs(np.array(list(r.values())) - MAKER_RATIOS))), 3))


def position_laws():
    """Straight-line fits x = alpha * (half wavelength of the note) - beta, and power laws, over the five keys."""
    out = {}
    for src, get in (("this work", load), ("CN203480822U mid-range", patent)):
        r = {}
        names = ["h6", "h5", "h4", "h3", "h2", "h1", "back"]
        P = np.array([[h.x * 1e3 for h in get(k).fingers] + [get(k).vents[0].x * 1e3] for k in KEYS])
        f1 = np.array([target(k, 0) for k in KEYS]); lam = 347e3 / (2 * f1)
        for i, n in enumerate(names):
            al, be = np.polyfit(lam, P[:, i], 1); ex = np.polyfit(np.log(f1), np.log(P[:, i]), 1)[0]
            r[n] = dict(alpha=round(al, 4), beta_mm=round(-be, 1), rms_mm=round(float(np.std(P[:, i] - al * lam - be)), 2),
                        exponent_of_frequency=round(ex, 3))
        b = np.array([2e3 * get(k).bore[0][1] for k in KEYS])
        r["bore_diameter_exponent"] = round(np.polyfit(np.log(f1), np.log(b), 1)[0], 3)
        r["positions_mm"] = {k: np.round(P[j], 1).tolist() for j, k in enumerate(KEYS)}
        out[src] = r
    out["half_wavelength_definition"] = "half_wave = 347 m/s / (2 f), f = frequency of degree 1 of the key, in mm"
    return out


def bore_exponent_scan(src="D", dst="G", exps=np.arange(0, 1.51, 0.125), sealed=False):
    """Scale all axial distances by the wavelength ratio q, the bore radius by q**p, nothing else.

    The correction of an open hole, expressed as bore length, is t_e (a/b)^2. With the hole
    radius b and the wall held at finger size, it shrinks like the wavelength when a ~ q**(1/2),
    so p near 0.5 (plus a little, because t_e itself falls slowly as b/a grows) should preserve the scale.
    sealed=True repeats the scan with the membrane hole of the same flute closed rigidly.
    """
    fl, opt = load(src), played(None) if sealed else played(); q = target(src, 0) / target(dst, 0); E = []
    base = scale(fl, src, opt)
    for p in exps:
        f = _map(fl, lambda x: x * q, q ** p)
        f = replace(f, bore=((-fl.cork, f.bore[0][1]), f.bore[1]))
        E.append([cents(pitch(f, pt, target(dst, s), opt, span=0.3, n=101), target(dst, s)) for _, pt, s in FIRST])
    E = np.array(E) - base
    i = int(np.argmin(np.std(E, 1))); pf = np.linspace(exps[0], exps[-1], 601)
    sd = np.interp(pf, exps, np.std(E, 1)); mean = np.interp(pf, exps, E.mean(1))
    real = np.log(patent(dst).bore[0][1] / patent(src).bore[0][1]) / np.log(q)
    return dict(exponents=list(map(float, exps)), cents=np.round(E, 1).tolist(), mean=np.round(E.mean(1), 1).tolist(),
                sd=np.round(np.std(E, 1), 1).tolist(), best_even_scale_exponent=round(float(pf[np.argmin(sd)]), 2),
                zero_mean_exponent=round(float(pf[np.argmin(np.abs(mean))]), 2),
                exponent_of_published_bores=round(float(real), 2), degrees=[r[0] for r in FIRST])
