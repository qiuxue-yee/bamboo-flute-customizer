"""The outside of the flute as a height above the design radius: r(x, theta) = R + height.

height >= 0 everywhere and = 0 round every hole, so material is only ever added to the design.
"""
import numpy as np
from .layout import SWELL, PAD, BLEND, BAND_DEPTH

smooth = lambda t: (lambda u: u * u * u * (u * (6 * u - 15) + 10))(np.clip(t, 0, 1))


def wrap(t):
    return (t + np.pi) % (2 * np.pi) - np.pi


def pad_mask(L, x, th):
    """0 on the pads round the holes, 1 on the free bamboo surface."""
    m = np.ones(np.broadcast(x, th).shape)
    for h in L.holes:
        dx, dy = x - h.x, L.R * wrap(th - np.radians(h.angle))
        if h.kind == "membrane":                       # oval seat for the membrane, floor exactly at R
            p, q, b = 11.5, 8.0, 5.0
        else:
            p, q, b = h.ax + PAD, h.ar + PAD, BLEND
        rho = np.sqrt((dx / p) ** 2 + (dy / q) ** 2)
        d = (rho - 1) * np.sqrt(dx ** 2 + dy ** 2) / np.maximum(rho, 1e-9)
        m = m * smooth(d / b)
    return m


def bamboo(L, x, th):
    """Natural outline: slow variation, slightly out of round, thicker towards nodes and head."""
    s = (x - L.head) / (L.end - L.head)
    h = SWELL + 0.10 * np.sin(2 * np.pi * (1.7 * s + 0.15)) ** 2 + 0.07 * (1 + np.cos(2 * th - 5.0 * s))
    for xn, amp in L.nodes:
        u = x - xn - 0.45 * np.sin(th + xn) - 0.2 * np.sin(2 * th + 1.3 * xn)      # nodes are never quite square
        h = h + 0.22 * np.exp(-(u / 9.0) ** 2)
        h = h + amp * np.exp(-(np.abs(u) / 1.25) ** 2.4) + 0.38 * amp * np.exp(-((u + 3.1) / 0.8) ** 2)
        h = h - 0.16 * np.exp(-((u + 1.95) / 0.35) ** 2)
    return h


def height(L, x, th):
    x, th = np.broadcast_arrays(np.asarray(x, float), np.asarray(th, float))
    h = bamboo(L, x, th) * pad_mask(L, x, th)
    # thread grooves: 45 degree sides, floor stays above R
    for x0, x1 in L.bands:
        e = np.minimum(x - x0, x1 - x)                  # > 0 inside
        d = np.clip(e / BAND_DEPTH + 0.0, 0, 1) * BAND_DEPTH
        if L.threaded:                                  # wound thread stands a little proud, with a round shoulder
            h = np.where(e > 0, h + 0.16 * np.sqrt(1 - (1 - np.clip(e / 0.3, 0, 1)) ** 2), h)
        else:
            h = np.where(e > 0, np.maximum(h - d, 0.04), h)
    for x0, x1 in L.rings:                              # rings of the tuning joint
        e = np.minimum(x - x0, x1 - x)
        ring = 0.95 + 0.25 * np.clip((e - 0.9) / 0.5, 0, 1) - 0.45 * np.clip(1 - e / 0.45, 0, 1)
        h = np.where((x >= x0) & (x <= x1), ring, h)
    c0, c1 = L.caps
    def cap(s, edge):                                   # s: 0 at the bamboo, 1 at the end face
        return 0.95 + 0.95 * s ** 1.8 - 0.35 * np.clip(1 - (s * edge) / 0.5, 0, 1) - 0.8 * np.clip(1 - (1 - s) * edge / 0.8, 0, 1)
    h = np.where(x <= c0, cap(np.clip((c0 - x) / (c0 - L.head), 0, 1), c0 - L.head), h)
    h = np.where(x >= c1, cap(np.clip((x - c1) / (L.end - c1), 0, 1), L.end - c1), h)
    return h


def stations(L, x0, x1, step=0.45):
    """Axial grid that puts a vertex ring on every edge of a groove, ring or cap."""
    keep = [x0, x1]
    eps = 1e-3
    for a, b in L.bands:
        keep += [a, a + BAND_DEPTH, b - BAND_DEPTH, b]
    for a, b in L.rings:
        keep += [a - eps, a, a + .45, a + .9, a + 1.4, b - 1.4, b - .9, b - .45, b, b + eps]
    c0, c1 = L.caps
    keep += [L.head + .8, c0 - .5, c0, c0 + eps, c1 - eps, c1, c1 + .5, L.end - .8]
    for xn, _ in L.nodes:
        keep += list(np.arange(xn - 7, xn + 5, step / 3))
    keep = np.array(sorted(k for k in keep if x0 <= k <= x1))
    grid = np.arange(x0, x1, step)
    near = np.min(np.abs(grid[:, None] - keep[None, :]), axis=1)
    return np.unique(np.concatenate([keep, grid[near > 0.12]]))
