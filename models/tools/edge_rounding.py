"""How much a rounded outer edge shortens a hole acoustically.

Potential flow out of a round tube of radius 1 into a half space, axisymmetric, linear elements on a
mesh refined at the edge. The change of inertance against a sharp edge, as a length in units of the
tube radius, is written to results/edge_rounding.json. Needs gmsh, scipy and numpy; run it with the
environment of ../acoustics:   ../acoustics/.venv/Scripts/python tools/edge_rounding.py
"""
import json
from pathlib import Path
import gmsh
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve


def length(p, h=0.004, depth=3.0, far=30.0):
    """Inertance of tube + outside as an equivalent length (flux 1 through unit-density fluid)."""
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0); g = gmsh.model.geo
    P = lambda r, z, s: g.addPoint(r, z, 0, s)
    o = P(0, 0, .15); a = P(0, -depth, .15); b = P(1, -depth, .15); top = P(0, far, 2.0); side = P(far, 0, 2.0)
    L = [g.addLine(a, b)]
    if p > 0:
        c, d, m = P(1, -p, h), P(1 + p, 0, h), P(1 + p, -p, h); L += [g.addLine(b, c), g.addCircleArc(c, m, d)]
    else:
        d = P(1, 0, h); L += [g.addLine(b, d)]
    L += [g.addLine(d, side), g.addCircleArc(side, o, top), g.addLine(top, a)]; axis = L[-1]
    g.addPlaneSurface([g.addCurveLoop(L)]); g.synchronize()
    gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 1); f = gmsh.model.mesh.field
    k = f.add("MathEval"); f.setString(k, "F", f"{h} + 0.09*Sqrt((x-1)*(x-1)+y*y)"); f.setAsBackgroundMesh(k)
    gmsh.model.mesh.generate(2)
    ids, xy, _ = gmsh.model.mesh.getNodes(); xy = xy.reshape(-1, 3)[:, :2]; ix = np.zeros(int(ids.max()) + 1, int); ix[ids.astype(int)] = np.arange(len(ids))
    t = ix[gmsh.model.mesh.getElementsByType(2)[1].astype(int)].reshape(-1, 3); gmsh.finalize()
    X = xy[t]; e = X[:, [2, 0, 1]] - X[:, [1, 2, 0]]; A2 = e[:, 0, 0] * e[:, 1, 1] - e[:, 0, 1] * e[:, 1, 0]
    rm = X[:, :, 0].mean(1); K = np.einsum("nik,njk->nij", e, e) / (2 * np.abs(A2))[:, None, None] * 2 * np.pi * rm[:, None, None]
    n = len(xy); i, j = np.repeat(t, 3, 1).ravel(), np.tile(t, (1, 3)).ravel(); K = coo_matrix((K.ravel(), (i, j)), (n, n)).tocsr()
    z0, R = np.abs(xy[:, 1] + depth) < 1e-9, np.hypot(*xy.T) > far - 1e-6
    u = np.zeros(n); u[z0] = 1.0; free = ~(z0 | R) & np.isin(np.arange(n), t)      # arc centres are not part of the mesh
    u[free] = spsolve(K[free][:, free], -(K[free][:, z0] @ u[z0])); flux = u @ (K @ u)
    return np.pi / flux + np.pi / (2 * np.pi * far)                      # closed with the 1/r tail beyond `far`


if __name__ == "__main__":
    base = length(0); ends = dict(sharp_edge_end_correction=round(base - 3.0, 4), expected_flanged_pipe=0.8216)
    rows = [dict(radius_over_hole_radius=p, length_change_over_hole_radius=round(length(p) - base, 5)) for p in (.0125, .025, .05, .075, .1, .15)]
    x, y = np.log([r["radius_over_hole_radius"] for r in rows]), np.log([-r["length_change_over_hole_radius"] for r in rows])
    q = np.polyfit(x, y, 1); ends.update(rows=rows, fit=dict(coefficient=round(float(np.exp(q[1])), 4), exponent=round(float(q[0]), 4)), form="dt / r = -coefficient * (radius / r) ** exponent",
                                         mesh_check=round(length(.1, .002) - length(0, .002), 5))
    out = Path(__file__).resolve().parent.parent / "results" / "edge_rounding.json"; out.write_text(json.dumps(ends, indent=1)); print(json.dumps(ends, indent=1))
