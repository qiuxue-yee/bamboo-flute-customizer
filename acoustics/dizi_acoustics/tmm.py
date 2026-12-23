"""Method 1: transmission-matrix model of a flute, with optional external hole coupling.

Time convention exp(+j w t). Impedance = pressure / volume flow (Pa s m^-3).
All functions are vectorised over a 1-D frequency array.

Published formulas used (see README and SOURCES.md for how each was read)
  wall losses      Zwikker & Kosten / Kirchhoff circular tube, exact Bessel form
  tone hole        T-circuit of Keefe (1982); t_i and t_a fits of Lefebvre & Scavone (2012)
  drilled hole     matching volume of a hole drilled in a thick wall, Luan et al. (2025) eq. 11
  outer end        cylindrical-flange correction, Dalmont, Nederveen & Joly (2001)
  open pipe end    Dalmont et al. (2001) for a pipe with a wall of finite thickness
  hole interaction external monopole coupling, Lefebvre, Scavone & Kergomard (2013)
  finger           protrusion -0.76 b^2/a into a closed hole, Dickens (2007) eq. 4.11
  membrane         mass-spring-damper, Tsai (2003) as given by Luan et al. (2025)
"""
from __future__ import annotations
from dataclasses import dataclass, field, replace
import numpy as np
from scipy.special import jv
from .air import Column, lab

J32 = np.exp(-0.25j * np.pi)              # sqrt(-j)


def line(f, a, gas, rough=1.0):
    """Propagation constant and characteristic impedance of a circular tube of radius a."""
    w = 2 * np.pi * f
    S = np.pi * a * a
    def F(k):
        # 2 J1(z)/(z J0(z)); use the asymptotic value for large |z| (no overflow)
        z = k * a * J32
        big = np.abs(z.imag) > 300
        zz = np.where(big, 1.0, z)
        r = np.where(big, -1j * np.sign(z.imag) * -1, jv(1, zz) / jv(0, zz))
        return 2 * r / z
    kv = np.sqrt(w * gas.rho / gas.mu)
    kt = kv * np.sqrt(gas.Pr)
    Fv, Ft = F(kv), F(kt)
    zs = 1j * w * gas.rho / S / (1 - Fv)
    yp = 1j * w * S / (gas.rho * gas.c ** 2) * (1 + (gas.gamma - 1) * Ft)
    G, Zc = np.sqrt(zs * yp), np.sqrt(zs / yp)
    if np.any(np.asarray(rough) != 1.0):
        # extra boundary-layer loss: scale the departure from the lossless constants
        G0, Z0 = 1j * w / gas.c, gas.rho * gas.c / S
        G, Zc = G0 + rough * (G - G0), Z0 + rough * (Zc - Z0)
    return G, Zc


def eye(n):
    m = np.zeros((n, 2, 2), complex)
    m[:, 0, 0] = m[:, 1, 1] = 1
    return m


def cyl(f, a, L, gas, rough=1.0):
    G, Zc = line(f, a, gas, rough)
    m = np.empty((len(f), 2, 2), complex)
    ch, sh = np.cosh(G * L), np.sinh(G * L)
    m[:, 0, 0] = m[:, 1, 1] = ch
    m[:, 0, 1], m[:, 1, 0] = Zc * sh, sh / Zc
    return m


def series(Z):
    m = eye(len(Z)); m[:, 0, 1] = Z
    return m


def shunt(Y):
    m = eye(len(Y)); m[:, 1, 0] = Y
    return m


# ---------------------------------------------------------------- hole corrections

def t_inner(b, a, ka=0.0):
    d = b / a
    H = 1 - 4.56 * d + 6.55 * d ** 2
    I = 0.17 * ka + 0.92 * ka ** 2 + 0.16 * ka ** 3 - 0.29 * ka ** 4
    return (0.822 - 0.095 * d - 1.566 * d ** 2 + 2.138 * d ** 3
            - 1.640 * d ** 4 + 0.502 * d ** 5) * b * (1 + H * I)


def t_series(b, a, t, is_open):
    d = b / a
    if is_open:
        return (-0.35 + 0.06 * np.tanh(2.7 * t / b)) * b * d ** 2
    return (-0.12 - 0.17 * np.tanh(2.4 * t / b)) * b * d ** 2


def t_match_drilled(b, a, t):
    """Equal-volume length correction of a hole drilled through a round wall."""
    return t * b ** 2 / (8 * a * (a + t))


def t_match_flush(b, a):
    """Only the inner saddle (hole that ends on a flat plane at height t)."""
    d = b / a
    return b * d / 8 * (1 + 0.207 * d ** 3)


def t_radiation(b, a, t):
    return 0.8216 * b - 0.47 * b * (b / (a + t)) ** 0.8


def t_finger(b, a):
    """Finger pad pushed into a closed hole (negative length)."""
    return -0.76 * b * b / a


def end_correction(a, t):
    """Open pipe end with outer radius a+t; between unflanged 0.6133a and flanged 0.8216a."""
    r = a / (a + t)
    return a * (0.8216 + r * (0.6133 - 0.8216) + 0.057 * r * (1 - r ** 5))


# ---------------------------------------------------------------- instrument

@dataclass(frozen=True)
class Hole:
    x: float                 # axial centre from the embouchure centre, m
    b: float                 # equivalent-area radius, m
    name: str = ""
    n: int = 1               # identical holes at the same x
    t: float | None = None   # wall thickness at the hole; None = instrument wall


@dataclass(frozen=True)
class Membrane:
    """Wrinkled membrane as a damped mass on a spring.

    m and R are the values Luan et al. (2025) fitted to their F bangdi. They also give
    fm = 4000 Hz, which in this model yields only 60 % of the pitch shift they measured.
    fm = 3300 Hz is refitted here to their 14 measured shifts (validate.membrane_refit).
    Tsai (2003, 2005) measured 2 to 3 kHz for ordinary tension, so the value is uncertain.
    """
    fm: float = 3300.0       # Hz
    m: float = 8e-7          # kg
    R: float = 3.5e-3        # kg/s
    b_ref: float | None = 3.9e-3   # hole radius for which fm, m, R were fitted

    def Z(self, f, b):
        w = 2 * np.pi * f
        S = np.pi * b * b
        q = 1.0 if self.b_ref is None else (b / self.b_ref) ** 2
        # constant surface density and constant tension: m ~ area, stiffness constant
        m, K = self.m * q, self.m * (2 * np.pi * self.fm) ** 2
        return (self.R * q + 1j * (w * m - K / w)) / S ** 2


@dataclass(frozen=True)
class Flute:
    bore: tuple              # ((x, radius), ...) linear in between, first x = -cork, last = end
    wall: float
    emb_b: float             # equivalent radius of the embouchure hole
    membrane: Hole
    fingers: tuple           # 6 holes ordered from the mouth: hole 6 ... hole 1
    vents: tuple             # always-open end holes
    name: str = ""

    @property
    def cork(self): return -self.bore[0][0]
    @property
    def end(self): return self.bore[-1][0]

    def radius(self, x):
        xs, rs = np.array(self.bore).T
        return np.interp(x, xs, rs)


@dataclass(frozen=True)
class Options:
    air: Column = field(default_factory=lambda: lab(20.0))
    membrane: Membrane | None = None      # None = membrane hole sealed rigidly
    closure: str = "finger"               # "finger", "flat" (putty/tape), or a length in m via closure_t
    closure_t: float = 0.0
    interaction: bool = True              # external coupling between open holes
    eps: float = 4.0                      # solid-angle factor of the coupling (4 = free space)
    dx: float = 0.012                     # maximum slice length, m
    rough: float = 1.0                    # multiplier on boundary-layer loss
    emb_t_extra: float = 0.0              # length added to the embouchure chimney
    vent_factor: float | None = None      # shunt divisor for a pair at one x; None = 2 with coupling
    pair_angle: float = 100.0             # angle between the two back holes, degrees
    k_ti: float = 1.0                     # scale factors for uncertainty studies
    k_tr: float = 1.0
    chamfer: float = 0.0                  # added to b at the outer edge only through t_r (unused = 0)


def _bore_matrix(f, fl, x0, x1, opt):
    m = eye(len(f))
    if x1 <= x0:
        return m
    # honour the listed bore stations as well as the slice length
    st = [x0] + [x for x, _ in fl.bore if x0 < x < x1] + [x1]
    for s0, s1 in zip(st[:-1], st[1:]):
        n = max(1, int(np.ceil((s1 - s0) / opt.dx)))
        e = np.linspace(s0, s1, n + 1)
        for u, v in zip(e[:-1], e[1:]):
            xm = 0.5 * (u + v)
            m = m @ cyl(f, float(fl.radius(xm)), v - u, opt.air.at(xm), opt.rough)
    return m


def closed_hole_Y(f, h, a, t, gas, opt, membrane=None):
    """Shunt admittance of one closed hole."""
    k = 2 * np.pi * f / gas.c
    tm = t_match_drilled(h.b, a, t)
    if membrane is not None:
        L = t + tm
        ZL = membrane.Z(f, h.b)
    else:
        L = t + tm + (t_finger(h.b, a) if opt.closure == "finger" else opt.closure_t)
        ZL = None
    G, Zh = line(f, h.b, gas)
    if ZL is None:
        Zs = Zh / np.tanh(G * L)
    else:
        th = np.tanh(G * L)
        Zs = Zh * (ZL + Zh * th) / (Zh + ZL * th)
    Zs = Zs + 1j * k * opt.k_ti * t_inner(h.b, a, k * a) * gas.rho * gas.c / (np.pi * h.b ** 2)
    return 1 / Zs


def open_hole_inner_Z(f, h, a, t, gas, opt):
    """Series part of an open hole from the bore to its outer mouth."""
    k = 2 * np.pi * f / gas.c
    Z0 = gas.rho * gas.c / (np.pi * h.b ** 2)
    G, Zh = line(f, h.b, gas)
    return Zh * np.tanh(G * (t + t_match_drilled(h.b, a, t))) + 1j * k * opt.k_ti * t_inner(h.b, a, k * a) * Z0


def _pipe_end_Z(f, a, t, gas):
    k = 2 * np.pi * f / gas.c
    ka = k * a
    d = end_correction(a, t) / (1 + 0.19 * ka ** 2) * (1 + 0.044 * ka ** 2)
    Z0 = gas.rho * gas.c / (np.pi * a * a)
    return Z0 * (1j * np.tan(k * d) + ka ** 2 / 4)


def downstream_Z(f, fl, pattern, opt, want_profile=False):
    """Impedance looking down the bore from the embouchure centre (x = 0).

    pattern: six characters from the mouth, 'X' closed, 'O' open, 'D' half open.
    """
    f = np.atleast_1d(np.asarray(f, float))
    n = len(f)
    items = []                       # (x, kind, hole)
    items.append((fl.membrane.x, "mem", fl.membrane))
    for ch, h in zip(pattern, fl.fingers):
        items.append((h.x, "open" if ch in "OD" else "closed",
                      replace(h, b=h.b * np.sqrt(0.5)) if ch == "D" else h))
    for h in fl.vents:
        items.append((h.x, "open", h))
    items.sort(key=lambda q: q[0])

    # Cascade between radiating nodes.
    nodes, mats = [], []
    M, x = eye(n), 0.0
    for xh, kind, h in items:
        a = float(fl.radius(xh)); t = h.t or fl.wall; gas = opt.air.at(xh)
        k = 2 * np.pi * f / gas.c
        Z0 = gas.rho * gas.c / (np.pi * a * a)
        Za = 1j * k * h.n * t_series(h.b, a, t, kind == "open") * Z0
        M = M @ _bore_matrix(f, fl, x, xh, opt) @ series(Za / 2)
        if kind == "open":
            nodes.append((xh, h, a, t, gas)); mats.append(M); M = series(Za / 2)
        else:
            Y = closed_hole_Y(f, h, a, t, gas, opt, opt.membrane if kind == "mem" else None)
            M = M @ shunt(Y) @ series(Za / 2)
        x = xh
    M = M @ _bore_matrix(f, fl, x, fl.end, opt)
    mats.append(M)
    aend = float(fl.radius(fl.end)); gend = opt.air.at(fl.end)

    N = len(nodes) + 1                             # radiating openings
    # impedance matrix seen by the opening flows (outward)
    Zx = np.zeros((n, N, N), complex)
    for i, (xh, h, a, t, gas) in enumerate(nodes):
        k = 2 * np.pi * f / gas.c
        Z0 = gas.rho * gas.c / (np.pi * h.b ** 2)
        Zin = open_hole_inner_Z(f, h, a, t, gas, opt)
        Zr = Z0 * (1j * np.tan(k * opt.k_tr * t_radiation(h.b, a, t)) + (k * h.b) ** 2 / 4)
        if h.n == 2:
            if opt.vent_factor:
                z = (Zin + Zr) / opt.vent_factor
            else:
                # two holes in parallel plus their mutual radiation through the outside air
                d12 = 2 * (a + t) * np.sin(np.radians(opt.pair_angle) / 2)
                Zm = 1j * k * gas.rho * gas.c * np.exp(-1j * k * d12) / (4 * np.pi * d12) if opt.interaction else 0
                z = (Zin + Zr + Zm) / 2
        else:
            z = (Zin + Zr) / h.n
        Zx[:, i, i] = z
    Zx[:, -1, -1] = _pipe_end_Z(f, aend, fl.wall, gend)
    if opt.interaction:
        pos = [q[0] for q in nodes] + [fl.end]
        g = opt.air.at(np.mean(pos))
        k = 2 * np.pi * f / g.c
        for i in range(N):
            for j in range(i + 1, N):
                d = abs(pos[i] - pos[j])
                Zm = 1j * k * g.rho * g.c * np.exp(-1j * k * d) / (opt.eps * np.pi * d)
                Zx[:, i, j] = Zx[:, j, i] = Zm

    # nodal admittance matrix, node 0 = embouchure, 1..N = openings
    Y = np.zeros((n, N + 1, N + 1), complex)
    for i, M in enumerate(mats):
        A, B, D = M[:, 0, 0], M[:, 0, 1], M[:, 1, 1]
        Y[:, i, i] += D / B
        Y[:, i + 1, i + 1] += A / B
        Y[:, i, i + 1] -= 1 / B
        Y[:, i + 1, i] -= 1 / B
    Y[:, 1:, 1:] += np.linalg.inv(Zx)
    rhs = np.zeros((n, N + 1, 1), complex); rhs[:, 0, 0] = 1
    P = np.linalg.solve(Y, rhs)[..., 0]
    if want_profile:
        return P[:, 0], P, [q[0] for q in nodes] + [fl.end]
    return P[:, 0]


def bore_to_mouth(f, fl, Zd, opt):
    """Add the plug cavity and the embouchure chimney. Returns Z at the outer face of the hole."""
    f = np.atleast_1d(np.asarray(f, float))
    a = float(fl.radius(0.0)); b, t = fl.emb_b, fl.wall
    gas = opt.air.at(0.0)
    k = 2 * np.pi * f / gas.c
    Z0 = gas.rho * gas.c / (np.pi * a * a)
    Za2 = 0.5j * k * t_series(b, a, t, True) * Z0
    G, Zc = line(f, a, gas, opt.rough)
    Zu = Zc / np.tanh(G * fl.cork)
    Zp = 1 / (1 / (Zu + Za2) + 1 / (Zd + Za2))
    Gh, Zh = line(f, b, gas)
    L = t + t_match_drilled(b, a, t) + opt.emb_t_extra
    return (Zp + 1j * k * opt.k_ti * t_inner(b, a, k * a) * gas.rho * gas.c / (np.pi * b * b)
            + Zh * np.tanh(Gh * L))


def input_impedance(f, fl, pattern, opt=Options()):
    f = np.atleast_1d(np.asarray(f, float))
    return bore_to_mouth(f, fl, downstream_Z(f, fl, pattern, opt), opt)


# ---------------------------------------------------------------- resonances

def admittance_peaks(fun, lo, hi, step=4.0):
    """Frequencies of the maxima of |1/Z| found on a grid, then refined."""
    f = np.arange(lo, hi, step)
    y = np.abs(1 / fun(f))
    i = np.where((y[1:-1] > y[:-2]) & (y[1:-1] >= y[2:]))[0] + 1
    out = []
    for j in i:
        g = np.linspace(f[j - 1], f[j + 1], 41)
        q = np.abs(1 / fun(g)); m = int(np.clip(np.argmax(q), 1, 39))
        c = np.polyfit(g[m - 1:m + 2] - g[m], np.log(q[m - 1:m + 2]), 2)
        out.append((g[m] - c[1] / (2 * c[0]), float(np.exp(c[2]))))
    return out


def resonance(fun, guess, span=0.12, n=25):
    """Zero of Im Z (rising) closest to guess: where the air column resonates."""
    g = np.linspace(guess * (1 - span), guess * (1 + span), n)
    y = fun(g).imag
    i = np.where((y[:-1] < 0) & (y[1:] >= 0) & (np.abs(y[1:] - y[:-1]) < 1e9))[0]
    if len(i) == 0:
        return np.nan
    roots = [g[j] - y[j] * (g[j + 1] - g[j]) / (y[j + 1] - y[j]) for j in i]
    r = min(roots, key=lambda q: abs(q - guess))
    for w in (0.004, 0.0004):
        h = np.array([r * (1 - w), r, r * (1 + w)])
        c = np.polyfit(h - r, fun(h).imag, 1)
        r = r - c[1] / c[0]
    return float(r)


def cents(f, ref):
    return 1200 * np.log2(np.asarray(f) / np.asarray(ref))
