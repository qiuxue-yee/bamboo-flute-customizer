"""Surface pictures for display: colour, roughness and relief of lacquered bamboo, thread and bone.

Everything is computed here from noise and the artwork; no photograph or outside texture is used.
Each flute gets one atlas with two rows, head + mouth and upper + lower, at the same scale along and
round the tube, so mipmaps blur the pattern evenly when it is seen from far away.
"""
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, gaussian_filter1d
from shapely.geometry import MultiPolygon
from . import art
from .surface import height

PAD = 24                      # pixels of wrap round each island (at 4096 width)


class Atlas:
    def __init__(self, L, width=4096):
        self.L, self.W, self.H = L, width, width // 2
        self.pad = PAD * width // 4096; self.row = self.H // 2
        s = L.j1 + L.nominal / 2
        self.span = [(L.head - 1, s), (s, L.end + 1)]
        self.px = (width - 2 * self.pad) / max(b - a for a, b in self.span)       # pixels per mm along
        self.py = self.row - 2 * self.pad                                         # pixels round the tube

    def uv(self, x, th):
        """x in mm, theta in [-pi, pi]; v grows downwards as in glTF."""
        r = (x > self.span[0][1]).astype(int); x0 = np.array([s[0] for s in self.span])[r]
        u = (self.pad + (x - x0) * self.px) / self.W
        v = (r * self.row + self.pad + (th + np.pi) / (2 * np.pi) * self.py) / self.H
        return np.stack([u, v], -1)

    def grid(self, r):
        x = self.span[r][0] + (np.arange(self.W) + .5 - self.pad) / self.px
        th = -np.pi + 2 * np.pi * (np.arange(self.row) + .5 - self.pad) / self.py
        return x, th


def noise(rng, shape, sx, sy, wrap):
    """Unit-variance noise with correlation sx, sy pixels, periodic over `wrap` rows round the tube."""
    f = max(1, int(sx / 5)); w = shape[1] // f + 3               # long waves on a coarse grid, then interpolated
    n = rng.standard_normal((wrap, w)).astype(np.float32)
    n = gaussian_filter1d(gaussian_filter1d(n, sx / f, axis=1, mode="reflect"), sy, axis=0, mode="wrap")
    if f > 1:
        t = np.arange(shape[1]) / f; i = t.astype(int); t = (t - i).astype(np.float32)
        n = n[:, i] * (1 - t) + n[:, i + 1] * t
    n = n[:, :shape[1]]; n = (n - n.mean()) / n.std(); k = (shape[0] - wrap) // 2
    return n[np.arange(-k, shape[0] - k) % wrap]


def srgb(*c): return np.array(c, np.float32) / 255


def art_mask(A, r, g):
    """Antialiased picture of an engraving in the atlas row."""
    s = 3; im = Image.new("L", (A.W * s, A.row * s), 0); d = ImageDraw.Draw(im); L = A.L
    if g is None:
        return np.zeros((A.row, A.W), np.float32)
    k = L.R / (2 * np.pi * L.R)
    T = lambda c: [((A.pad + (x - A.span[r][0]) * A.px) * s, (A.pad + (-y / L.R + np.pi) / (2 * np.pi) * A.py) * s) for x, y in c]
    for p in (g.geoms if isinstance(g, MultiPolygon) else [g]):
        d.polygon(T(p.exterior.coords), fill=255)
        for i in p.interiors:
            d.polygon(T(i.coords), fill=0)
    m = np.asarray(im.resize((A.W, A.row), Image.LANCZOS), np.float32) / 255
    top = A.pad                                                                      # wrap across the back
    m[:top] = np.maximum(m[:top], m[A.py:A.py + top]); m[-top:] = np.maximum(m[-top:], m[top:2 * top])
    return m


def paint(L, pattern, width=4096, relief=True):
    """-> atlas, colour (H, W, 3) sRGB, roughness (H, W), normal map (H, W, 3), lacquer mask (H, W)."""
    A = Atlas(L, width); col = np.zeros((A.H, A.W, 3), np.float32); rough = np.zeros((A.H, A.W), np.float32)
    nor = np.zeros((A.H, A.W, 3), np.float32); coat = np.ones((A.H, A.W), np.float32); rng = np.random.default_rng(sum(map(ord, L.key)) * 7)
    q = width / 4096; shape = (A.row, A.W); wrap = A.py
    for r in (0, 1):
        x, th = A.grid(r); X = x[None, :]; mm = A.px
        # --- bamboo
        broad = noise(rng, shape, 90 * mm, 3.0 * mm, wrap); mid = noise(rng, shape, 80 * mm, .50 * mm, wrap)
        fine = noise(rng, shape, 45 * mm, .12 * mm, wrap); cloud = noise(rng, shape, 9 * mm, 5 * mm, wrap)
        dash = noise(rng, shape, 7 * mm, .09 * mm, wrap); dash = np.clip((dash - 1.7) / 1.0, 0, 1)
        # every internode has its own tone, slightly darker just below a node
        tone = np.zeros_like(x); xs = [L.head] + [n for n, _ in L.nodes] + [L.end]
        for i, (a, b) in enumerate(zip(xs, xs[1:])):
            m = (x >= a) & (x < b) if i else x < b
            tone[m] = (.10, -.05, .06, -.08)[i] + .22 * np.exp(-np.clip(x[m] - a, 0, None) / 9) * (i > 0) - .10 * np.exp(-np.clip(b - x[m], 0, None) / 14)
        light, base, dark = srgb(224, 174, 94), srgb(196, 132, 58), srgb(134, 74, 26)
        t = .34 * broad * .55 + .30 * mid * .5 + .22 * fine * .55 + .30 * cloud * .4 + tone[None, :] * 1.5
        c = base + np.where(t[..., None] > 0, (dark - base) * np.clip(t, 0, 1.3)[..., None], (light - base) * np.clip(-t, 0, 1.2)[..., None])
        c = c * (1 - .30 * dash[..., None])
        for xn, _ in L.nodes:                                   # the scar line and the ridge
            w = xn + .45 * np.sin(th + xn) + .2 * np.sin(2 * th + 1.3 * xn); u = X - w[:, None]
            c = c * (1 - .50 * np.exp(-((u + 1.95) / .42) ** 2) - .20 * np.exp(-((u + 1.0) / 3.0) ** 2) - .16 * np.exp(-(u / 1.0) ** 2))[..., None]
        ro = .30 + .03 * fine + .02 * mid; rel = -.004 * fine - .012 * dash
        # --- engraving, inked dark
        g = art.head_art(L, pattern) if r == 0 else art.key_art(L)
        m = art_mask(A, r, g)
        ink = srgb(52, 24, 14) * (1 + .10 * mid[..., None])
        if relief:
            c = c * (1 - .28 * gaussian_filter(m, 1.6 * q)[..., None])
            c = c + (ink - c) * m[..., None]; ro = ro + (.85 - ro) * m
            rel = rel - .30 * gaussian_filter(m, .9 * q)
        # --- thread: fine windings, lacquered
        pitch = .46
        for x0, x1 in L.bands:
            i = np.where((x > x0) & (x < x1))[0]
            if not len(i): continue
            j = slice(max(i[0] - 1, 0), i[-1] + 2)
            ph = (X[:, j] - x0) / pitch * 2 * np.pi + .6 * noise(rng, (A.row, j.stop - j.start), 3, 30 * q, wrap) + (th[:, None])
            wv = .5 + .5 * np.cos(ph); fuzz = noise(rng, (A.row, j.stop - j.start), 1.2, 7 * q, wrap)
            red = srgb(96, 18, 12) * (.52 + .62 * wv + .07 * fuzz)[..., None]
            c[:, j] = red; ro[:, j] = .42 + .08 * (1 - wv); rel[:, j] = .055 * wv
        # --- bone
        parts = [(L.head - 2, L.caps[0]), (L.caps[1], L.end + 2)] + list(L.rings) + [(L.rings[0][1], L.rings[1][0])]
        for x0, x1 in parts:
            i = np.where((x >= x0) & (x <= x1))[0]
            if not len(i): continue
            j = slice(i[0], i[-1] + 1); sh = (A.row, j.stop - j.start)
            grain = noise(rng, sh, 5 * mm, .25 * mm, wrap); spot = noise(rng, sh, 2.5 * mm, 1.8 * mm, wrap)
            c[:, j] = srgb(238, 222, 186) * (1 - .022 * grain - .018 * spot)[..., None]
            ro[:, j] = .36 + .02 * spot; rel[:, j] = -.002 * grain
        # thin dark line where two materials meet
        for e in [L.caps[0], L.caps[1]] + [v for b in L.bands for v in b]:
            c *= (1 - .45 * np.exp(-((X - e) / .16) ** 2))[..., None]
        gy, gx = np.gradient(rel); gx *= A.px; gy *= A.py / (2 * np.pi * L.R)            # slopes per mm
        n = np.stack([-gx, gy, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)   # +v is -theta-up: glTF green = up
        k = slice(r * A.row, (r + 1) * A.row)
        col[k], rough[k], nor[k] = np.clip(c, 0, 1), np.clip(ro, .05, 1), n
        if relief: coat[k] = 1 - np.clip(1.6 * gaussian_filter(m, .8 * q), 0, 1)              # no lacquer in the cuts
    return A, col, rough, nor, coat


def images(col, rough, nor, coat):
    """Pictures for glTF. Second one: red = lacquer (clearcoat) mask, green = roughness, blue = metal (none)."""
    to = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))
    orm = np.stack([coat, rough, np.zeros_like(rough)], -1)
    w, h = rough.shape[1] // 2, rough.shape[0] // 2
    return to(col), to(orm).resize((w, h), Image.BOX), to(nor * .5 + .5)
