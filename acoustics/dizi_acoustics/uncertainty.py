"""Printer tolerances, temperature and blowing: Monte Carlo and one-at-a-time sensitivities.

The pitch is linearised about each design (central differences), which is accurate to a
fraction of a cent for changes this small; `check_linear` compares it with full solutions.
"""
from dataclasses import replace
import numpy as np
from .air import Column, PLAYED
from .design import load
from .instruments import FIRST, KEYS, target
from .player import pitch, played
from .tmm import Hole, Membrane, Options, cents

NAMES = ([f"x_{n}" for n in ("h6", "h5", "h4", "h3", "h2", "h1")] + ["x_back"] +
         [f"d_{n}" for n in ("h6", "h5", "h4", "h3", "h2", "h1")] +
         ["d_vents", "d_embouchure", "d_membrane", "bore", "wall", "plug", "temperature", "kappa", "membrane_fm",
          "finger", "loss", "co2"])
UNIT = {**{n: "mm" for n in NAMES}, "temperature": "degC", "kappa": "-", "membrane_fm": "100 Hz", "finger": "-", "loss": "-",
        "co2": "%"}
STEP = {**{n: 0.2 for n in NAMES}, "temperature": 2.0, "kappa": 0.1, "membrane_fm": 2.0, "finger": 0.25, "loss": 0.25, "co2": 0.5}

# One standard deviation of independent errors. A +-0.2 mm printer tolerance (UAL lab guide) is
# read as two standard deviations. Everything below the dimensions is an assumption (README).
SIGMA = {**{n: 0.1 for n in NAMES}, "plug": 0.5, "d_vents": 0.1, "kappa": 0.3, "membrane_fm": 3.5, "finger": 0.25, "loss": 0.25,
         "co2": 0.5, "temperature": 0.0}


def perturbed(fl, opt, d):
    """Apply a dictionary of changes (units above). Returns flute, options, kappa."""
    g = lambda n: d.get(n, 0.0)
    F = tuple(replace(h, x=h.x + g("x_" + h.name) / 1e3, b=h.b + g("d_" + h.name) / 2e3) for h in fl.fingers)
    V = tuple(replace(h, x=h.x + g("x_back") / 1e3, b=h.b + g("d_vents") / 2e3) for h in fl.vents)
    db = g("bore") / 2e3
    fl2 = replace(fl, fingers=F, vents=V, emb_b=fl.emb_b + g("d_embouchure") / 2e3,
                  membrane=replace(fl.membrane, b=fl.membrane.b + g("d_membrane") / 2e3),
                  bore=((fl.bore[0][0] - g("plug") / 1e3, fl.bore[0][1] + db),
                        (fl.bore[1][0] + g("x_back") / 1e3, fl.bore[1][1] + db)),
                  wall=fl.wall + (g("wall") - g("bore") / 2) / 1e3)
    a = opt.air
    o2 = replace(opt, rough=opt.rough + g("loss"),
                 air=Column(a.T0 + g("temperature"), a.G, a.rh, a.co2 + g("co2") / 100),
                 membrane=None if opt.membrane is None else replace(opt.membrane, fm=opt.membrane.fm + 100 * g("membrane_fm")))
    return fl2, o2, 1.0 + g("kappa"), g("finger")


def pitches(fl, key, opt, d=None, rows=FIRST):
    from . import tmm
    f2, o2, kap, fing = perturbed(fl, opt, d or {})
    old = tmm.t_finger
    if fing:
        tmm.t_finger = lambda b, a: old(b, a) * (1 + fing)
    try:
        out = []
        for _, p, s in rows:
            f = pitch(f2, p, target(key, s), o2, kap, span=0.05, n=11)
            out.append(f if np.isfinite(f) else pitch(f2, p, target(key, s), o2, kap, span=0.15, n=41))
        return np.array(out)
    finally:
        tmm.t_finger = old


def jacobian(key):
    """Cents per unit for every quantity and note, at the nominal design."""
    fl, opt = load(key), played()
    J = np.array([(cents(pitches(fl, key, opt, {n: STEP[n]}), pitches(fl, key, opt, {n: -STEP[n]}))) / (2 * STEP[n])
                  for n in NAMES])
    base = cents(pitches(fl, key, opt), [target(key, s) for _, _, s in FIRST])
    return dict(names=NAMES, unit=UNIT, degrees=[r[0] for r in FIRST], J=J, base=base)


def monte_carlo(jac, n=20000, seed=1, room=(15.0, 30.0), coupling=(0.5, 1.0)):
    """Samples of cents for all notes, split by cause.

    Room temperature is uniform in `room` about 22 degC. The air column follows it only partly
    because it is warmed by the breath: the coupling is uniform in `coupling` (assumption).
    """
    r = np.random.default_rng(seed); J, base = jac["J"], jac["base"]; ix = {k: i for i, k in enumerate(NAMES)}
    Zs = np.zeros((n, len(NAMES)))
    dims = [k for k in NAMES if k.startswith(("x_", "d_")) or k in ("bore", "wall", "plug")]
    for k in NAMES:
        Zs[:, ix[k]] = SIGMA[k] * r.standard_normal(n)
    # printed holes also share a common offset (over- or under-extrusion)
    common = 0.1 * r.standard_normal(n)
    for k in dims:
        if k.startswith("d_"):
            Zs[:, ix[k]] += common
    T = (r.uniform(*room, n) - 22.0) * r.uniform(*coupling, n)
    parts = {}
    M = lambda ks: Zs[:, [ix[k] for k in ks]] @ J[[ix[k] for k in ks]]
    parts["printing"] = M(dims)
    parts["temperature"] = T[:, None] * J[ix["temperature"]][None]
    parts["blowing"] = M(["kappa", "co2"])
    parts["membrane"] = M(["membrane_fm"])
    parts["finger and loss"] = M(["finger", "loss"])
    total = sum(parts.values())
    return base, parts, total


def relative(x):
    """Remove the common offset of each sample: what is left cannot be cured by the tuning joint."""
    return x - x.mean(1, keepdims=True)


def summarise(jac):
    base, parts, tot = monte_carlo(jac)
    q = lambda v: np.round(np.percentile(v, [2.5, 16, 50, 84, 97.5], axis=0), 1).tolist()
    out = dict(degrees=jac["degrees"], percentiles=[2.5, 16, 50, 84, 97.5], total=q(tot + base),
               total_relative=q(relative(tot) + base), by_cause={k: dict(sd=np.round(v.std(0), 1).tolist(),
               sd_relative=np.round(relative(v).std(0), 1).tolist()) for k, v in parts.items()})
    P = relative(parts["printing"]) + base
    out["share_of_prints_with_all_8_notes_within_10_cents_after_tuning"] = round(float(np.mean(np.all(np.abs(P) < 10, 1))), 3)
    J = jac["J"]; rk = []
    for i, n in enumerate(NAMES):
        if n.startswith(("x_", "d_")) or n in ("bore", "wall", "plug"):
            v = 0.2 * J[i]; rk.append((n, round(float(np.max(np.abs(v))), 2), round(float(np.std(v)), 2)))
    out["cents_for_0.2_mm"] = [dict(dimension=a, max_abs=b, spread_over_notes=c) for a, b, c in sorted(rk, key=lambda t: -t[1])]
    return out


def check_linear(key, jac, n=12, seed=3):
    r = np.random.default_rng(seed); fl, opt = load(key), played(); e = []
    for _ in range(n):
        d = {k: SIGMA[k] * r.standard_normal() for k in NAMES}; d["temperature"] = r.uniform(-7, 8)
        full = cents(pitches(fl, key, opt, d), [target(key, s) for _, _, s in FIRST])
        e.append(full - jac["base"] - np.array([d[k] for k in NAMES]) @ jac["J"])
    return dict(max_abs_error_cents=round(float(np.max(np.abs(e))), 2), rms_error_cents=round(float(np.sqrt(np.mean(np.square(e)))), 2))
