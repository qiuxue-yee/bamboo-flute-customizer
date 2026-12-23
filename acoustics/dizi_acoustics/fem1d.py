"""Second one-dimensional method: quadratic finite elements for the lossy horn equation.

    d/dx ( 1/zv dp/dx ) = yt p ,   zv, yt = series impedance and shunt admittance per metre.

Checks the propagation part of the matrix model: varying bore, temperature gradient, losses.
Independent of tmm.py in its discretisation, in its loss law (large-tube expansion of the
Kirchhoff solution instead of Bessel functions) and in its handling of the taper (true cone
inside every element instead of a staircase of cylinders). The lumped hole impedances are passed
in as numbers, so this check says nothing about them; fem3d.py does.
"""
import numpy as np
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import spsolve

XG = np.array([-np.sqrt(3 / 5), 0, np.sqrt(3 / 5)]); WG = np.array([5, 8, 5]) / 9


def coeffs(f, r, gas):
    w = 2 * np.pi * f; S = np.pi * r * r
    dv = np.sqrt(2 * gas.mu / (gas.rho * w)); dt = dv / np.sqrt(gas.Pr)
    def F(d):          # 2 J1(z)/(z J0(z)), z = (1-i) r/d, expanded for a wide tube to second order in d/r
        q = (1 - 1j) * d / r
        return q - 0.25 * q * q
    zv = 1j * w * gas.rho / S / (1 - F(dv))
    yt = 1j * w * S / (gas.rho * gas.c ** 2) * (1 + (gas.gamma - 1) * F(dt))
    return zv, yt


def solve(f, radius, column, x0, x1, lumps, Z_end, breaks=(), h=0.004):
    """Input impedance at x0. lumps: (x, Za_total, Y_shunt); Z_end: load at x1."""
    cuts = sorted({x0, x1, *[q[0] for q in lumps if x0 < q[0] < x1], *[b for b in breaks if x0 < b < x1]})
    grid = [x0]
    for a, b in zip(cuts[:-1], cuts[1:]):
        n = max(1, int(np.ceil((b - a) / h)))
        grid += list(np.linspace(a, b, n + 1)[1:])
    ne = len(grid) - 1
    lump = {round(q[0], 9): q for q in lumps}
    # unknowns: corner nodes (split into left and right at a lump, plus its centre), mid nodes
    left, right, extra, N = [], [], [], 0
    for x in grid:
        if round(x, 9) in lump:
            left.append(N); right.append(N + 1); extra.append(N + 2); N += 3
        else:
            left.append(N); right.append(N); extra.append(None); N += 1
    A = lil_matrix((N + ne, N + ne), dtype=complex)
    for e in range(ne):
        xa, xb = grid[e], grid[e + 1]; L = xb - xa
        idx = [right[e], N + e, left[e + 1]]
        Ke = np.zeros((3, 3), complex)
        for q, w in zip(XG, WG):
            N_ = np.array([q * (q - 1) / 2, 1 - q * q, q * (q + 1) / 2])
            D_ = np.array([q - .5, -2 * q, q + .5]) * 2 / L
            x = xa + (q + 1) / 2 * L
            zv, yt = coeffs(f, float(radius(x)), column.at(x))
            Ke += w * L / 2 * (np.outer(D_, D_) / zv + np.outer(N_, N_) * yt)
        for i in range(3):
            for j in range(3):
                A[idx[i], idx[j]] += Ke[i, j]
    for i, x in enumerate(grid):
        if extra[i] is not None:
            _, Za, Ys = lump[round(x, 9)]; g = 2 / Za; c = extra[i]
            for s in (left[i], right[i]):
                A[s, s] += g; A[c, c] += g; A[s, c] -= g; A[c, s] -= g
            A[c, c] += Ys
    A[left[-1], left[-1]] += 1 / Z_end
    b = np.zeros(N + ne, complex); b[right[0]] = 1
    return spsolve(A.tocsr(), b)[right[0]]
