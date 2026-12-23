"""Method 2: three-dimensional finite elements for the whole instrument.

Solves the Helmholtz equation for the air inside the bore, inside every hole and outside the
tube, on second-order curved tetrahedra. No tone-hole, matching-volume, flange or end
correction enters: those effects come out of the solution. Viscous and thermal wall losses
enter through the effective wall condition of Berggren, Bernland & Noreland (2018),

    dp/dn + dT k^2 (i-1)(g-1)/2 p - dV (i-1)/2 Lap_t p = 0 .

Nothing is imported from tmm.py; only the geometry containers are shared. The mirror plane
y = 0 halves the problem. The gas is uniform (the matrix model is compared at the same state).
"""
import math, time
import numpy as np
import gmsh
from skfem import MeshTet2, ElementTetP2, Basis, FacetBasis, BilinearForm, LinearForm, asm
from skfem.helpers import grad, dot
try:
    import pypardiso
    HAVE_PARDISO = True
except Exception:                                      # pragma: no cover
    HAVE_PARDISO = False
from scipy.sparse.linalg import splu
import scipy.sparse as sp

MM = 1e3


def _solve(A, b):
    if HAVE_PARDISO:
        # real 2x2 block form of the complex symmetric system
        R = sp.bmat([[A.real, -A.imag], [A.imag, A.real]], format="csr")
        x = pypardiso.spsolve(R, np.concatenate([b.real, b.imag]))
        n = len(b)
        return x[:n] + 1j * x[n:]
    return splu(A.tocsc()).solve(b)


def build(bore, wall, holes, cap_drop=0.0, h_hole=1.5, h_bore=3.2, h_out=16.0, r_out=60.0,
          x_ext=None, flanged_end=False, mouth_end=False, verbose=False):
    """Mesh the air. Lengths in mm.

    bore  : [(x, r), ...] first point = plug, last = open end
    holes : dicts x, b, state 'open' | 'closed' | 'mouth', optional pair_angle (two back holes)
    cap_drop : a closed hole ends this far below the outer surface
    mouth_end: drive the instrument through the first bore end instead of a mouth hole
    """
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", int(verbose))
    gmsh.option.setNumber("General.NumThreads", 4)
    gmsh.model.add("f"); occ = gmsh.model.occ
    big = 1e3
    x0, x1 = bore[0][0], bore[-1][0]
    rout = lambda x: float(np.interp(x, *np.array(bore).T)) + wall
    r_ref = max(r for _, r in bore) + wall
    try:
        # bore as cones or cylinders
        parts = []
        for (xa, ra), (xb, rb) in zip(bore[:-1], bore[1:]):
            if xb - xa < 1e-6:
                continue
            parts.append((3, occ.addCylinder(xa, 0, 0, xb - xa, 0, 0, ra) if abs(ra - rb) < 1e-9
                          else occ.addCone(xa, 0, 0, xb - xa, 0, 0, ra, rb)))
        def hole_solid(h, top):
            """cylinder along the hole axis, cut by a coaxial cylinder of radius top"""
            sols = []
            angs = [0.0] if "pair_angle" not in h else [math.pi - math.radians(h["pair_angle"]) / 2]
            for th in angs:               # one of the pair; the other is its mirror image
                d = (0, math.sin(th), math.cos(th))
                L = top * 1.3 if h["state"] != "open" else r_ref + 4
                c = occ.addCylinder(h["x"], 0, 0, 0, d[1] * L, d[2] * L, h["b"])
                if h.get("oval", 1.0) != 1.0:         # same area, axial axis / cross axis = oval (front holes)
                    q = math.sqrt(h["oval"]); occ.dilate([(3, c)], h["x"], 0, 0, q, 1 / q, 1)
                if h["state"] != "open":
                    q = occ.addCylinder(h["x"] - 20, 0, 0, 40, 0, 0, top)
                    c = occ.intersect([(3, c)], [(3, q)])[0][0][1]
                sols.append((3, c))
            return sols
        tools = []
        open_x = [h["x"] for h in holes if h["state"] == "open"] + ([] if flanged_end == "closed" else [x1])
        for h in holes:
            top = rout(h["x"]) - (cap_drop if h["state"] == "closed" else 0.0)
            if h["state"] == "open":
                continue
            tools += hole_solid(h, top)
        inner = occ.fuse(parts[:1], parts[1:] + tools)[0] if len(parts) + len(tools) > 1 else parts
        ext = []
        if open_x and r_out:
            xa = x_ext if x_ext is not None else min(open_x) - r_out
            if not mouth_end:
                xa = max(xa, 12.0)
            else:
                xa = max(xa, x0 + 5)
            # rounded outer domain: cylinder closed by a hemisphere beyond the end
            o1 = occ.addCylinder(xa, 0, 0, x1 - xa, 0, 0, r_out)
            o2 = occ.addSphere(x1, 0, 0, r_out)
            o3 = occ.addBox(x1, -big, -big, big, 2 * big, 2 * big)
            half = occ.intersect([(3, o2)], [(3, o3)])[0]
            dom = occ.fuse([(3, o1)], half)[0]
            # tube solid follows the bore plus the wall
            tube = []
            pts = [(x, r + wall) for x, r in bore]
            for (ua, ra), (ub, rb) in zip(pts[:-1], pts[1:]):
                if ub - ua < 1e-6: continue
                tube.append((3, occ.addCylinder(ua, 0, 0, ub - ua, 0, 0, ra) if abs(ra - rb) < 1e-9
                             else occ.addCone(ua, 0, 0, ub - ua, 0, 0, ra, rb)))
            if flanged_end == "closed":   # single-hole test: the far end of the bore is stopped
                tube.append((3, occ.addCylinder(x1, 0, 0, 2 * r_out, 0, 0, bore[-1][1] + wall)))
            tube = occ.fuse(tube[:1], tube[1:])[0] if len(tube) > 1 else tube
            if flanged_end is True:       # infinite flange at the end (test case)
                tube += [(3, occ.addBox(xa - 1, -big, -big, x1 - xa + 1, 2 * big, 2 * big))]
            dom = occ.cut(dom, tube)[0]
            ot = []
            for h in holes:
                if h["state"] == "open":
                    ot += hole_solid(h, None)
            # open-hole cylinders stick out 4 mm into the outer air, which is harmless after fusing
            allv = occ.fuse(inner, dom + ot)[0]
        else:
            allv = inner
        keep = occ.addBox(-big, 0, -big, 2 * big, big, 2 * big)
        allv = occ.intersect(allv, [(3, keep)])[0]
        occ.synchronize()
        if len(allv) != 1:
            raise RuntimeError(f"expected one connected volume, got {len(allv)}")
        # mesh size: balls round the holes, cylinder round the bore
        F = gmsh.model.mesh.field; ids = []
        for h in holes:
            for th in ([0.0] if "pair_angle" not in h else [math.pi - math.radians(h["pair_angle"]) / 2]):
                rr = rout(h["x"]) - wall / 2
                i = F.add("Ball"); hs = h_hole if h["state"] != "closed" else h_hole * 1.35
                for k_, v in dict(VIn=hs, VOut=h_out, Radius=h["b"] * 1.5 + 2, Thickness=r_out, XCenter=h["x"],
                                  YCenter=rr * math.sin(th), ZCenter=rr * math.cos(th)).items():
                    F.setNumber(i, k_, v)
                ids.append(i)
        i = F.add("Cylinder")
        for k_, v in dict(VIn=h_bore, VOut=h_out, Radius=max(r for _, r in bore) + 0.5, XAxis=(x1 - x0) / 2 + 3,
                          YAxis=0, ZAxis=0, XCenter=(x0 + x1) / 2, YCenter=0, ZCenter=0).items():
            F.setNumber(i, k_, v)
        ids.append(i)
        i = F.add("Ball")
        for k_, v in dict(VIn=h_hole * 1.4, VOut=h_out, Radius=bore[-1][1] + wall + 1, Thickness=r_out,
                          XCenter=x1, YCenter=0, ZCenter=0).items():
            F.setNumber(i, k_, v)
        ids.append(i)
        m = F.add("Min"); F.setNumbers(m, "FieldsList", ids); F.setAsBackgroundMesh(m)
        for o in ("MeshSizeExtendFromBoundary", "MeshSizeFromPoints", "MeshSizeFromCurvature"):
            gmsh.option.setNumber("Mesh." + o, 0)
        gmsh.option.setNumber("Mesh.Algorithm3D", 10)
        gmsh.model.mesh.generate(3)
        gmsh.model.mesh.setOrder(2)
        gmsh.model.mesh.optimize("HighOrder")          # untangle curved elements
        tags, xyz, _ = gmsh.model.mesh.getNodes()
        et, _, en = gmsh.model.mesh.getElements(3)
        en = en[list(et).index(11)].reshape(-1, 10)
    finally:
        gmsh.finalize()
    order = np.zeros(int(tags.max()) + 1, int); order[tags.astype(int)] = np.arange(len(tags))
    P = xyz.reshape(-1, 3).T / MM
    E = order[en.astype(int)].T
    # gmsh edge order 01 12 02 03 23 13  ->  skfem 01 12 02 03 13 23
    E = E[[0, 1, 2, 3, 4, 5, 6, 7, 9, 8]]
    used, inv = np.unique(E, return_inverse=True)
    return P[:, used], inv.reshape(E.shape)


class Model:
    """Assembled matrices for one geometry; frequency enters only as scalar factors."""

    def __init__(self, bore, wall, holes, gas, mouth_radius=None, **kw):
        t0 = time.time()
        self.gas, self.bore, self.wall = gas, bore, wall
        p, t = build(bore, wall, holes, **kw)
        r_out = kw.get("r_out", 60.0)
        mesh = MeshTet2(p, t)
        self.mesh = mesh
        ib = Basis(mesh, ElementTetP2(), intorder=4)
        self.K = asm(BilinearForm(lambda u, v, w: dot(grad(u), grad(v))), ib).tocsr()
        self.M = asm(BilinearForm(lambda u, v, w: u * v), ib).tocsr()
        # classify boundary facets by their corner points and mid points
        f = mesh.boundary_facets()
        X = mesh.p[:, mesh.facets[:, f]] * MM                         # 3 x 3 x nf corner coordinates
        # quadratic mid-edge nodes are not needed for the classification
        rad = np.hypot(X[1], X[2])
        x0, x1 = bore[0][0], bore[-1][0]
        sym = np.all(np.abs(X[1]) < 1e-6, 0)
        xs, rs = np.array(bore).T
        rbore = np.interp(X[0], xs, rs)
        if kw.get("mouth_end"):
            mouth = np.all(np.abs(X[0] - x0) < 1e-6, 0) & ~sym
        else:
            mh = [h for h in holes if h["state"] == "mouth"][0]
            dx, dy = X[0] - mh["x"], X[1]
            mouth = (np.all(np.abs(rad - (np.interp(mh["x"], xs, rs) + wall)) < 1e-4, 0)
                     & np.all(np.hypot(dx / math.sqrt(mh.get("oval", 1)), dy * math.sqrt(mh.get("oval", 1))) < mh["b"] + 1e-4, 0) & np.all(X[2] > 0, 0))
        xa = X[0].max() - r_out
        R = np.where(X[0] > x1, np.sqrt((X[0] - x1) ** 2 + rad ** 2), rad)
        outer = np.all(np.abs(R - r_out) < 1e-3, 0) if r_out else np.zeros(len(f), bool)
        if r_out:
            ends = [h["x"] for h in holes if h["state"] == "open"] + [x1]
            # flat upstream face of the outer domain
            xmin_out = X[0][rad > rbore + wall + 1].min() if np.any(rad > rbore + wall + 1) else None
            if xmin_out is not None:
                outer |= np.all(np.abs(X[0] - xmin_out) < 1e-3, 0) & np.any(rad > rbore + wall + 1, 0)
        self.f_mouth, self.f_outer = f[mouth], f[outer]
        self.f_wall = f[~(mouth | outer | sym)]
        fb = lambda ff: FacetBasis(mesh, ElementTetP2(), facets=ff, intorder=4)
        bw = fb(self.f_wall)
        mass = BilinearForm(lambda u, v, w: u * v)
        def tang(u, v, w):
            gu, gv = grad(u), grad(v)
            return dot(gu, gv) - dot(gu, w.n) * dot(gv, w.n)
        self.Bw, self.Tw = asm(mass, bw).tocsr(), asm(BilinearForm(tang), bw).tocsr()
        self.Bo = asm(mass, fb(self.f_outer)).tocsr() if len(self.f_outer) else None
        self.r_out = r_out
        self.dm = np.unique(ib.get_dofs(self.f_mouth).all())
        self.area = 2 * asm(LinearForm(lambda v, w: 1.0 * v), fb(self.f_mouth)).sum()
        self.volume = 2 * asm(LinearForm(lambda v, w: 1.0 * v), ib).sum()
        self.ib, self.setup_s = ib, time.time() - t0

    @property
    def ndof(self): return self.K.shape[0]

    def Z(self, f, losses=True, want_p=False):
        """Impedance at the mouth face for uniform unit pressure on it."""
        g = self.gas; w = 2 * np.pi * f; k = w / g.c
        A = self.K.astype(complex) - k * k * self.M
        if losses:
            nu = g.mu / g.rho
            dV = math.sqrt(2 * nu / w); dT = dV / math.sqrt(g.Pr)
            A = A + dT * k * k * (1j - 1) * (g.gamma - 1) / 2 * self.Bw + dV * (1j - 1) / 2 * self.Tw
        if self.Bo is not None:
            A = A + (1j * k + 1 / (self.r_out / MM)) * self.Bo
        A = A.tocsr()
        n = A.shape[0]
        p = np.zeros(n, complex); p[self.dm] = 1
        free = np.setdiff1d(np.arange(n), self.dm, assume_unique=True)
        rhs = -(A @ p)[free]
        p[free] = _solve(A[free][:, free], rhs)
        # consistent flux: sum of residuals on the mouth = integral of dp/dn (outward)
        flux = 2 * (A @ p)[self.dm].sum()
        U = flux / (1j * w * g.rho)               # flow into the instrument
        Z = 1 / U
        return (Z, p) if want_p else Z

    def resonance(self, guess, Zface=None, losses=True, span=0.006):
        """Zero of Im(Z + Zface) by secant steps."""
        F = lambda f: (self.Z(f, losses) + (Zface(f) if Zface else 0)).imag
        a, b = guess * (1 - span), guess * (1 + span)
        fa, fb = F(a), F(b)
        for _ in range(4):
            c = b - fb * (b - a) / (fb - fa)
            a, fa, b = b, fb, c
            if abs(b - a) / b < 2e-5:
                break
            fb = F(b)
        return b


def from_flute(fl, pattern, cap_drop, gas, oval=1.0, oval_fingers=1.0, **kw):
    """Model of a tmm.Flute-like geometry object with fingering pattern."""
    bore = [(x * MM, r * MM) for x, r in fl.bore]
    holes = [dict(x=0.0, b=fl.emb_b * MM, state="mouth", oval=oval),
             dict(x=fl.membrane.x * MM, b=fl.membrane.b * MM, state="closed")]
    holes += [dict(x=h.x * MM, b=h.b * MM, state="open" if c == "O" else "closed", oval=oval_fingers)
              for c, h in zip(pattern, fl.fingers)]
    for h in fl.vents:
        d = dict(x=h.x * MM, b=h.b * MM, state="open")
        if h.n == 2:
            d["pair_angle"] = kw.pop("pair_angle", 100.0)
        holes.append(d)
    return Model(bore, fl.wall * MM, holes, gas, cap_drop=cap_drop, **kw)
