// The engraving as numbers: a picture of the free area of the head, its outlines, and the solid cut into the printable head.
// Works without a page, so that tests/unit.test.js can run it. Lengths in mm; the area is `length` along the flute and
// `round` once round it. Pictures run from the head end to the right and from y = +round/2 at the top down to -round/2.
export const PX = 10;                                             // pixels per mm

export const area = d => ({ length: d.x1 - d.x0, round: 2 * Math.PI * d.R });
export const raster = d => { const a = area(d); return { w: Math.round(a.length * PX), h: Math.round(a.round * PX) }; };

/** How dark each pixel is, 0 to 1, slightly smoothed: paper and transparent places are 0. */
export function darkness(rgba, w, h, invert = false) {
  const v = new Float32Array(w * h), t = new Float32Array(w * h);
  for (let i = 0; i < v.length; i++) {
    const lum = (0.299 * rgba[4 * i] + 0.587 * rgba[4 * i + 1] + 0.114 * rgba[4 * i + 2]) / 255;
    v[i] = (invert ? lum : 1 - lum) * rgba[4 * i + 3] / 255;
  }
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const i = y * w + x; t[i] = (v[x ? i - 1 : i] + 2 * v[i] + v[x < w - 1 ? i + 1 : i]) / 4; }
  for (let y = 0; y < h; y++) { const up = (y ? y - 1 : h - 1) * w, at = y * w, down = (y < h - 1 ? y + 1 : 0) * w; for (let x = 0; x < w; x++) v[at + x] = (t[up + x] + 2 * t[at + x] + t[down + x]) / 4; }
  return v;
}

/** Closed outlines of the places darker than `level`: [[x, y], ...] in pixels, y up, dark places on the left hand. */
export function outlines(v, w, h, level) {
  const at = (x, y) => (x < 0 || y < 0 || x >= w || y >= h ? 0 : v[y * w + x]), W = w + 2, next = new Map(), spot = new Map();
  // Edges of the grid of pixel centres: horizontal ones have even numbers, vertical ones odd numbers.
  const across = (x, y) => 2 * ((y + 1) * W + x + 1), along = (x, y) => across(x, y) + 1;
  const cut = (id, x0, y0, x1, y1) => {
    if (!spot.has(id)) { const a = at(x0, y0), b = at(x1, y1), t = Math.min(0.999, Math.max(0.001, (level - a) / (b - a))); spot.set(id, [x0 + t * (x1 - x0) + 0.5, h - (y0 + t * (y1 - y0) + 0.5)]); }
    return id;
  };
  for (let y = -1; y < h; y++) for (let x = -1; x < w; x++) {
    const a = at(x, y) > level, b = at(x + 1, y) > level, c = at(x + 1, y + 1) > level, d = at(x, y + 1) > level, k = a + 2 * b + 4 * c + 8 * d;
    if (k === 0 || k === 15) continue;
    const top = () => cut(across(x, y), x, y, x + 1, y), bottom = () => cut(across(x, y + 1), x, y + 1, x + 1, y + 1);
    const left = () => cut(along(x, y), x, y, x, y + 1), right = () => cut(along(x + 1, y), x + 1, y, x + 1, y + 1);
    const go = (p, q) => next.set(p, q);
    // dark on the left hand, seen with y up
    if (k === 1) go(left(), top()); else if (k === 2) go(top(), right()); else if (k === 3) go(left(), right());
    else if (k === 4) go(right(), bottom()); else if (k === 6) go(top(), bottom()); else if (k === 7) go(left(), bottom());
    else if (k === 8) go(bottom(), left()); else if (k === 9) go(bottom(), top()); else if (k === 11) go(bottom(), right());
    else if (k === 12) go(right(), left()); else if (k === 13) go(right(), top()); else if (k === 14) go(top(), left());
    else if (k === 5) { go(left(), top()); go(right(), bottom()); } else { go(top(), right()); go(bottom(), left()); }
  }
  const loops = [];
  while (next.size) {
    const first = next.keys().next().value, loop = [];
    for (let p = first; next.has(p);) { loop.push(spot.get(p)); const q = next.get(p); next.delete(p); p = q; }
    if (loop.length > 2) loops.push(loop);
  }
  return loops;
}

/** Height of the bamboo surface above R at x along the area and y round it. */
export function surface(d) {
  const { length, round } = area(d), { nx, ny, height } = d;
  return (x, y) => {
    const u = Math.min(Math.max(x / length, 0), 1) * (nx - 1), v = (((y / round + 0.5) % 1 + 1) % 1) * (ny - 1);
    const i = Math.min(Math.floor(u), nx - 2), j = Math.min(Math.floor(v), ny - 2), a = u - i, b = v - j, H = (p, q) => height[p * ny + q] / 100;
    return (H(i, j) * (1 - a) + H(i + 1, j) * a) * (1 - b) + (H(i, j + 1) * (1 - a) + H(i + 1, j + 1) * a) * b;
  };
}

/** Points and triangles of models/display/head_<key>.bin. */
export function readHead(buffer) {
  const [n, m] = new Uint32Array(buffer, 0, 2);
  return { points: new Float32Array(buffer, 8, 3 * n), triangles: new Uint32Array(buffer, 8 + 12 * n, 3 * m) };
}

/**
 * The printable head with the dark places cut `depth` deep, as a binary STL standing in its print position.
 * `kernel` is the Manifold library. Lines thinner than 0.24 mm are dropped, as in models/dizi_models/art.py.
 */
export function engravedHead(kernel, d, head, v, level) {
  const { Manifold, Mesh, CrossSection } = kernel, { w, h } = raster(d), { length, round } = area(d), up = surface(d), C = round, junk = [], keep = o => (junk.push(o), o);
  try {
    const sx = length / w, sy = round / h, loops = outlines(v, w, h, level).map(l => l.map(([x, y]) => [x * sx, y * sy - C / 2]));
    const body = keep(new Manifold(new Mesh({ numProp: 3, vertProperties: head.points, triVerts: head.triangles }))), tools = [];
    if (loops.length) {
      const drawing = keep(keep(keep(keep(new CrossSection(loops)).offset(-0.12)).offset(0.12)).simplify(0.012));
      // two halves that overlap a little at the front and the back, so that no tool runs all the way round into itself
      for (const [low, high] of [[-C / 2, 0.05], [-0.05, C / 2]]) {
        const half = keep(drawing.intersect([[[0, low], [length, low], [length, high], [0, high]]])); if (half.isEmpty()) continue;
        tools.push(keep(keep(keep(half.extrude(d.depth + 0.9)).refineToLength(0.8)).warp(p => {
          const a = p[1] / d.R, r = d.R + up(p[0], p[1]) + p[2] - d.depth; p[0] += d.x0; p[1] = Math.sin(a) * r; p[2] = Math.cos(a) * r;
        })));
      }
    }
    let cut = body; for (const t of tools) cut = keep(cut.subtract(t));
    const parts = cut.decompose().map(keep).sort((a, b) => b.volume() - a.volume());
    if (cut.status() !== 'NoError' || !parts.length || parts.slice(1).some(p => p.volume() > 1)) throw new Error('This drawing cannot be cut into the head');
    return { stl: stl(parts[0].getMesh(), d.bed_x), removed: body.volume() - parts[0].volume() };
  } finally { for (const o of junk) o.delete(); }
}

function stl(mesh, bed) {
  const { vertProperties: p, triVerts: t, numProp: s } = mesh, n = t.length / 3, out = new DataView(new ArrayBuffer(84 + 50 * n)), q = [[], [], []];
  out.setUint32(80, n, true);
  for (let i = 0; i < n; i++) {
    for (let k = 0; k < 3; k++) { const j = s * t[3 * i + k]; q[k] = [p[j + 1], p[j + 2], p[j] - bed]; }
    const [a, b, c] = q, e = [0, 1, 2].map(k => b[k] - a[k]), f = [0, 1, 2].map(k => c[k] - a[k]), m = [e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0]], l = Math.hypot(...m) || 1;
    [...m.map(x => x / l), ...a, ...b, ...c].forEach((x, k) => out.setFloat32(84 + 50 * i + 4 * k, x, true));
  }
  return out.buffer;
}
