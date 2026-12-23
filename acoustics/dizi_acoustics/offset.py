"""Why the matrix model lies below the measured F bangdi: the authors' own model, rebuilt, one switch at a time.

`authors_model` follows Luan et al. (2025), Secs. III A to III E and Appendix B, with the gas constants, first-order
wall losses and hole formulas of the toolbox they name (github.com/garyscavone/acmt, commit b5958bb, January 2025).
It shares no code with tmm.py. Nothing here is used by the designs.
"""
import json
from dataclasses import replace
import numpy as np
from scipy.optimize import least_squares
from .air import lab
from .instruments import DATA, bangdi
from .tmm import Options, cents, input_impedance

T4 = 4e-3
PRINTED = -1.7e-3          # m, the authors' embouchure length correction as printed


def curves():
    return json.loads((DATA / "luan2025_curves.json").read_text())


def keefe(T, printed_c=False):
    D = T - 26.85
    c = 347.23 * (1 - 0.000166 * D if printed_c else 1 + 0.00166 * D)
    rho, mu = 1.1769 * (1 - 0.00335 * D), 1.846e-5 * (1 + 0.0025 * D)
    return c, rho, mu / (rho * c), 1.4017 * (1 - 2e-5 * D), (0.8410 * (1 - 2e-5 * D)) ** 2


def authors_model(f, pattern, te=PRINTED, T=20.0, wall=T4, plug=10.6e-3, coupled=True, eps=(2.0, 4.0, 1.0), back=2.2,
                  inner=True, series=True, flush_volume=False, unflanged=False, printed_c=False, plugged=0.0,
                  mouth_radiation=False, edge_x=False, duct_only=False):
    """Input impedance at the outer face of the embouchure hole, membrane hole sealed."""
    d = json.loads((DATA / "luan2025_bangdi_f.json").read_text())
    f = np.atleast_1d(np.asarray(f, float)); n = len(f)
    c, rho, lv, g, Pr = keefe(T, printed_c); k = 2 * np.pi * f / c
    G = lambda r: 1j * k + (1 + 1j) * np.sqrt(lv / 2) * (1 + (g - 1) / np.sqrt(Pr)) * np.sqrt(k) / r
    bx, br = np.array(d["bore_x"], float) / 1e3, np.array(d["bore_radius"], float) / 1e3
    bx[14] += 1e-9                                        # the listed diameter step
    hx, hb = np.array(d["hole_x"], float) / 1e3, np.array(d["hole_radius"], float) / 1e3
    if edge_x:
        hx = hx + np.where(np.arange(len(hx)) > 0, hb, 0)  # as if near edges, not centres, were listed
    at = lambda x: float(np.interp(x, bx, br)); t = wall

    def hole(b, a, is_open):
        q = b / a; kk = -1j * G(b); Z = rho * c / (np.pi * b * b); ka = kk * a
        ti = b * (.822 - .095 * q - 1.566 * q ** 2 + 2.138 * q ** 3 - 1.64 * q ** 4 + .502 * q ** 5)
        ti = ti * (1 + (1 - 4.56 * q + 6.55 * q * q) * (.17 * ka + .92 * ka ** 2 + .16 * ka ** 3 - .29 * ka ** 4))
        tm = b * q * (1 + .207 * q ** 3) / 8 if flush_volume else t * b * b / (8 * a * (a + t))
        ta = ((-.35 + .06 * np.tanh(2.7 * t / b)) if is_open else (-.12 - .17 * np.tanh(2.4 * t / b))) * b * q * q
        Za = 1j * Z * q * q * kk * ta
        if not is_open:
            return Za, 1j * Z * (kk * ti - 1 / np.tan(kk * (t + tm - plugged))), ti, tm
        tr = .8216 * b - .47 * b * (b / (a + t)) ** .8
        return Za, 1j * Z * (kk * ti + np.tan(kk * (t + tm)) + np.tan(kk * tr)) + rho * c * k ** 2 / (4 * np.pi), ti, tm

    def mat(A, B, C, D):
        m = np.empty((n, 2, 2), complex); m[:, 0, 0], m[:, 0, 1], m[:, 1, 0], m[:, 1, 1] = A, B, C, D; return m

    def bore(x0, x1):
        m = mat(1, 0, 0, 1); st = [x0, *[x for x in bx if x0 + 1e-12 < x < x1 - 1e-12], x1]
        for u, v in zip(st[:-1], st[1:]):
            if v - u < 1e-8: continue
            e = np.linspace(u, v, max(1, int((v - u) / .004)) + 1)
            for p, q in zip(e[:-1], e[1:]):
                r = at((p + q) / 2); s = G(r) * (q - p); Zc = rho * c / (np.pi * r * r)
                m = m @ mat(np.cosh(s), Zc * np.sinh(s), np.sinh(s) / Zc, np.cosh(s))
        return m

    M, x, mats, nodes = mat(1, 0, 0, 1), 0.0, [], []
    for i in range(1, 11):
        is_open = i > 7 or (i >= 2 and pattern[i - 2] == "O"); pair = 2 if i == 8 else 1
        Za, Zs, _, _ = hole(hb[i], at(hx[i]), is_open)
        M = M @ bore(x, hx[i]) @ mat(1, pair * Za / 2, 0, 1)
        if is_open:
            mats.append(M); nodes.append((hx[i], Zs / (back if i == 8 else 1), i)); M = mat(1, pair * Za / 2, 0, 1)
        else:
            M = M @ mat(1, 0, 1 / Zs, 1) @ mat(1, Za / 2, 0, 1)
        x = hx[i]
    mats.append(M @ bore(x, bx[-1]))
    a = br[-1]; ka = k * a
    if unflanged:
        R0 = (1 + .2 * ka - .084 * ka ** 2) / (1 + .2 * ka + .416 * ka ** 2); dl = .6133 * (1 + .044 * ka ** 2) / (1 + .19 * ka ** 2)
    else:
        R0 = (1 + .323 * ka - .077 * ka ** 2) / (1 + .323 * ka + .923 * ka ** 2); dl = .8216 / (1 + (.77 * ka) ** 2 / (1 + .77 * ka))
    R = -R0 * np.exp(-2j * ka * dl)
    N = len(nodes) + 1; Z = np.zeros((n, N, N), complex)
    for j, q in enumerate(nodes): Z[:, j, j] = q[1]
    Z[:, -1, -1] = (1 + R) / (1 - R) * rho * c / (np.pi * a * a)
    pos = [q[0] for q in nodes] + [bx[-1]]; idx = [q[2] for q in nodes] + [99]
    if coupled:
        for p in range(N):
            for q in range(p + 1, N):
                e = eps[2] if 8 in (idx[p], idx[q]) else eps[1] if idx[q] == 99 else eps[0]; r = pos[q] - pos[p]
                Z[:, p, q] = Z[:, q, p] = 1j * k * rho * c * np.exp(-1j * k * r) / (e * np.pi * r)
    Y = np.zeros((n, N + 1, N + 1), complex)
    for i, m in enumerate(mats):
        B = m[:, 0, 1]
        Y[:, i, i] += m[:, 1, 1] / B; Y[:, i + 1, i + 1] += m[:, 0, 0] / B; Y[:, i, i + 1] -= 1 / B; Y[:, i + 1, i] -= 1 / B
    Y[:, 1:, 1:] += np.linalg.inv(Z)
    rhs = np.zeros((n, N + 1, 1), complex); rhs[:, 0, 0] = 1
    Zd = np.linalg.solve(Y, rhs)[:, 0, 0]
    if duct_only:
        return Zd
    b, a = hb[0], at(0.0); Za, _, ti, tm = hole(b, a, True); kk = -1j * G(b); Zb = rho * c / (np.pi * b * b)
    Zu = rho * c / (np.pi * a * a) / np.tanh(G(a) * plug); h = Za / 2 * series
    out = 1 / (1 / (Zu + h) + 1 / (Zd + h)) + 1j * Zb * (kk * ti * inner + np.tan(kk * (t + tm)) + k * te)
    if mouth_radiation:
        out = out + 1j * Zb * k * .8216 * b
    return out


def zero_phase(fun, lo=250., hi=2300., st=2.):
    """[(frequency, 'peak' or 'dip')] where the admittance is real."""
    f = np.arange(lo, hi, st); y = fun(f).imag; out = []
    for i in np.where(np.sign(y[1:]) != np.sign(y[:-1]))[0]:
        u, v = f[i], f[i + 1]
        for _ in range(3):
            g = np.linspace(u, v, 9); q = fun(g).imag; j = np.where(np.sign(q[1:]) != np.sign(q[:-1]))[0][0]; u, v = g[j], g[j + 1]
        q = fun(np.array([u, v])).imag
        out.append((float(u - q[0] * (v - u) / (q[1] - q[0])), "peak" if y[i] < 0 else "dip"))
    return out


SWITCHES = [
    ("authors' model as printed", {}),
    ("embouchure correction 0 instead of -1.7 mm", dict(te=0.0)),
    ("embouchure correction -3.4 mm (twice the printed value)", dict(te=2 * PRINTED)),
    ("no inner length correction at the embouchure", dict(inner=False)),
    ("no series length at the embouchure", dict(series=False)),
    ("flanged radiation added at the embouchure", dict(mouth_radiation=True)),
    ("matching volume of a flush hole", dict(flush_volume=True)),
    ("plug 1 mm nearer the embouchure", dict(plug=9.6e-3)),
    ("no coupling between open holes", dict(coupled=False)),
    ("coupling factor 4 everywhere", dict(eps=(4., 4., 4.))),
    ("back holes 1/2 instead of 1/2.2", dict(back=2.0)),
    ("unflanged instead of flanged open end", dict(unflanged=True)),
    ("sound speed from the line commented out in the source (347.6 m/s)", dict(printed_c=True)),
    ("air at 25 C instead of 20 C", dict(T=25.0)),
    ("wall 3.5 mm instead of 4 mm at every hole", dict(wall=3.5e-3)),
    ("putty 1 mm deep in every closed hole", dict(plugged=1e-3)),
    ("listed positions taken as near edges of the holes", dict(edge_x=True)),
]


def _six(fun):
    z = zero_phase(fun); p = [q for q, s in z if s == "peak"][:3]; d = [q for q, s in z if s == "dip"][:3]
    return np.array([d[0], p[0], d[1], p[1], d[2], p[2]])


def switch_table():
    r = curves()["fig6_XXXXOO_sealed_zero_phase_hz"]; th = np.array(r["authors_coupled_model"], float)
    me = np.array([np.nan if v is None else v for v in r["measured"]], float); P, D = [1, 3, 5], [0, 2, 4]
    base = _six(lambda f: authors_model(f, "XXXXOO")); rows = []
    fl, _ = bangdi(); o = Options(air=lab(20, .4), closure="flat", emb_t_extra=PRINTED)
    todo = [(n, (lambda f, kw=kw: authors_model(f, "XXXXOO", **kw))) for n, kw in SWITCHES]
    todo.insert(0, ("this work (tmm.py) with -1.7 mm", lambda f: input_impedance(f, fl, "XXXXOO", o)))
    for n, fun in todo:
        q = _six(fun); m = lambda a, b, i: round(float(np.nanmean(cents(a, b)[i])), 1)
        rows.append(dict(model=n, hz=np.round(q, 1).tolist(), change_peaks=m(q, base, P), change_dips=m(q, base, D),
                         minus_authors_curve_peaks=m(q, th, P), minus_authors_curve_dips=m(q, th, D),
                         minus_measured_peaks=m(q, me, P), minus_measured_dip2=round(float(cents(q, me)[2]), 1)))
    return dict(fingering="XXXXOO", unit="cents; hz lists dip, peak, dip, peak, dip, peak", rows=rows)


def _db(z, f, off=0.0):
    """Normalised |Y| in dB with the authors' printed input resistance and conductance."""
    Z0 = 1.204 * 343.3 / (np.pi * 4.7e-3 ** 2); Y = 1 / (1 / (1 / z + 1e-4 * f / Z0) + 1e-5 * f * Z0)
    return 20 * np.log10(np.abs(Y) * Z0) + off


def authors_curve():
    """Which embouchure correction does their plotted curve (Fig. 10, XXXOOO) contain?"""
    f, y = np.array(curves()["fig10_XXXOOO_sealed_authors_model_hz_db"]).T; clip = lambda v: np.clip(v, -6, 6)
    rms = lambda v: round(float(np.sqrt(np.mean(clip(v) ** 2))), 2)
    s = least_squares(lambda q: clip(_db(authors_model(f, "XXXOOO", te=q[0] * 1e-3), f, q[1]) - y), [-2.5, 0.])
    fix = {}
    for te in (0., -1.7, -3.4):
        w = least_squares(lambda q: clip(_db(authors_model(f, "XXXOOO", te=te * 1e-3), f, q[0]) - y), [0.]); fix[str(te)] = rms(w.fun)
    e = curves()["fig10_XXXOOO_sealed_main_duct_only_extrema_hz"]; g = np.arange(600, 4700, .5)
    a = np.abs(1 / authors_model(g, "XXXOOO", duct_only=True)); i = np.arange(1, len(g) - 1)
    pk = g[i[(a[1:-1] > a[:-2]) & (a[1:-1] >= a[2:])]]; dp = g[i[(a[1:-1] < a[:-2]) & (a[1:-1] <= a[2:])]]
    near = lambda v, s_: np.array([s_[np.argmin(abs(s_ - q))] for q in v])
    c = np.r_[cents(near(e["peaks"], pk), e["peaks"]), cents(near(e["dips"], dp), e["dips"])]
    return dict(best_embouchure_correction_mm=round(float(s.x[0]), 2), vertical_offset_db=round(float(s.x[1]), 2), rms_db_best=rms(s.fun),
                rms_db_at_fixed_correction_mm=fix, printed_mm=-1.7,
                main_duct_only_rebuilt_minus_plotted_cents=dict(mean=round(float(c.mean()), 1), max_abs=round(float(abs(c).max()), 1), n=len(c)))


def measured_split():
    """Diagnosis only: describe the measurement by a chimney length error and one common shift of all frequencies."""
    fl, d = bangdi(); o = Options(air=lab(20, .4), closure="flat")
    z = lambda f, p, te, s: input_impedance(np.asarray(f) * 2 ** (-s / 1200), fl, p, replace(o, emb_t_extra=te * 1e-3))
    out = {}
    for name, p in (("fig8_XXXXXX_sealed_measured_hz_db", "XXXXXX"), ("fig6_XXXXOO_sealed_measured_hz_db", "XXXXOO")):
        f, y = np.array(curves()[name]).T; clip = lambda v: np.clip(v, -5, 5); r = {}
        for tag, full in (("chimney and shift", lambda q: q), ("chimney only", lambda q: [q[0], 0., q[1]]), ("shift only", lambda q: [0., q[0], q[1]])):
            s = least_squares(lambda q: clip(_db(z(f, p, *full(q)[:2]), f, full(q)[2]) - y),
                              dict(zip(("chimney and shift", "chimney only", "shift only"), ([-2., 10., 0.], [-2., 0.], [20., 0.])))[tag], x_scale="jac", diff_step=1e-3)
            v = full(s.x); r[tag] = dict(chimney_mm=round(float(v[0]), 2), shift_cents=round(float(v[1]), 1), rms_db=round(float(np.sqrt(np.mean(s.fun ** 2))), 2))
        out[p + " curve, 200 to 2300 Hz"] = r

    def peaks(te, sh):
        e = []
        for i, p in enumerate(d["fingerings"]):
            for q in ("f1", "f2", "f3"):
                m = d["peaks_sealed"][q][i]; g = np.linspace(m * .93, m * 1.04, 60); y = np.log(np.abs(1 / z(g, p, te, sh)))
                k = min(max(int(np.argmax(y)), 1), 58); c = np.polyfit(g[k - 1:k + 2] - g[k], y[k - 1:k + 2], 2)
                e.append(float(cents(g[k] - c[1] / (2 * c[0]), m)))
        return np.array(e)
    r = {}
    for tag, x0, full in (("chimney and shift", [-2., 5.], lambda q: q), ("chimney only", [-2.], lambda q: [q[0], 0.]), ("shift only", [20.], lambda q: [0., q[0]])):
        s = least_squares(lambda q: peaks(*full(q)), x0, diff_step=.02, x_scale="jac"); v = full(s.x)
        r[tag] = dict(chimney_mm=round(float(v[0]), 2), shift_cents=round(float(v[1]), 1), rms_cents=round(float(np.sqrt(np.mean(s.fun ** 2))), 1))
    out["21 measured peaks, all fingerings"] = r
    return out


def run():
    return dict(
        measured_quantity="input admittance at the outer face of the embouchure hole, through a printed coupler; its maxima are compared; no radiation or mouth term belongs there",
        measured_air_temperature="not stated in the paper; 20 C, 40 % humidity is the default of the authors' model",
        switches=switch_table(), authors_plotted_curve=authors_curve(), measured_offset_split=measured_split())
