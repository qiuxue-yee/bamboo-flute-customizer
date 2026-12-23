import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import Manifold from 'manifold-3d';
import { area, darkness, engravedHead, outlines, PX, raster, readHead } from '../site/src/engrave.js';
import { closedHoles, firstOpen } from '../site/src/holes.js';
import { admittance, harmonics, render } from '../site/src/sound.js';
import { pretty, text } from '../site/src/text.js';

const json = path => JSON.parse(readFileSync(new URL(`../${path}`, import.meta.url), 'utf8'));
const page = path => readFileSync(new URL(`../site/${path}`, import.meta.url), 'utf8');
const data = json('site/data/dizi.json'), KEYS = ['C', 'D', 'E', 'F', 'G'];

test('notes and dimensions are those of acoustics/results', () => {
  assert.deepEqual(Object.keys(data.keys), KEYS);
  for (const k of KEYS) {
    const notes = json(`acoustics/results/notes_${k}.json`).notes, g = json(`acoustics/results/geometry_${k}.json`), d = data.keys[k];
    const first = notes.filter(n => n.octave === 'first');
    assert.deepEqual(d.notes.map(n => [n.degree, n.fingering, n.hz, n.target, n.cents]), first.map(n => [n.degree, n.fingering, n.model_hz, n.target_hz, n.cents]));
    assert.deepEqual(d.notes.map(n => n.peaks), first.map(n => n.resonances.map(r => [r.hz, r.Q, r.relative_admittance])));
    assert.deepEqual(d.second, notes.filter(n => n.octave === 'second').map(n => [n.degree, n.cents]));
    assert.deepEqual([d.length, d.bore, d.outer, d.end], [g.total_length_suggested, g.bore_diameter, g.outer_diameter, g.open_end_x]);
    assert.deepEqual(d.holes.map(h => [h.name, h.x]), g.holes.map(h => [h.name, h.x]));
    const shown = json(`models/display/holes_${k}.json`);
    assert.deepEqual(d.holes.map(h => [h.name, h.x]), shown.holes.map(h => [h.name, h.x_mm]));
  }
  const s = json('acoustics/results/scaling.json').D_to_G;
  assert.deepEqual(data.shortened.cents, s.scale_axial.cents);
  assert.deepEqual(data.shortened.redesigned, s.target.cents);
});

test('names of the notes give the target frequencies', () => {
  const tone = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 };
  for (const k of KEYS) for (const n of data.keys[k].notes) {
    const [, letter, sign, octave] = /^([A-G])([#b]?)(\d)$/.exec(n.name);
    const steps = tone[letter] + { '': 0, '#': 1, b: -1 }[sign] + 12 * (octave - 4) - 9;
    assert.ok(Math.abs(440 * 2 ** (steps / 12) - n.target) < 0.01, `${k} ${n.name}`);
    if (n.degree === '1') assert.equal(letter, k);
  }
});

test('numbers in the text agree with the results', () => {
  const all = KEYS.flatMap(k => data.keys[k].notes.map(n => Math.abs(n.cents))), second = KEYS.flatMap(k => data.keys[k].second.map(r => r[1]));
  assert.equal(Math.max(...all), 5.5);
  assert.deepEqual([Math.round(Math.min(...second)), Math.round(Math.max(...second))], [-34, 22]);
  assert.deepEqual([Math.max(...data.shortened.cents), Math.min(...data.shortened.cents)].map(v => Math.round(-v)), [76, 164]);
  assert.equal(Math.trunc(data.measured.cents.reduce((a, b) => a + b) / 7), -62);
  for (const p of ['index.html', 'zh/index.html']) for (const t of ['5.5', '34', '22', '76', '164', '62', '68', '16.25', '13.25', '0.749', '0.62', '0.70', '0.50', '0.56', '0.71', '30.3', '9.2']) assert.ok(page(p).includes(t), `${p}: ${t}`);
});

test('the acoustics section quotes the results', () => {
  const s = json('acoustics/results/scaling.json'), u = json('acoustics/results/uncertainty.json'), v = json('acoustics/results/validation.json').bangdi.sealed_as_dimensioned, en = page('index.html').replace(/\u00a0/g, ' ');
  assert.deepEqual([s.bore_exponent.best_even_scale_exponent, s.bore_exponent.zero_mean_exponent, s.bore_exponent.exponent_of_published_bores], [0.62, 0.7, 0.71]);
  assert.deepEqual([s.bore_exponent_membrane_sealed.best_even_scale_exponent, s.bore_exponent_membrane_sealed.zero_mean_exponent], [0.5, 0.56]);
  assert.deepEqual([s.corrections.D.hole_te_mm.toFixed(1), s.corrections.D.hole_te_as_bore_mm], ['9.2', 30.3]);
  assert.deepEqual([...v.mean_error.slice(0, 2).map(x => Math.trunc(x)), ...v.sd.slice(0, 2).map(Math.round)], [-62, -68, 8, 5]);
  const t = u.D.summary.total, low = [t[0][0], t[4][0], t[0][7], t[4][7]].map(Math.round);
  assert.deepEqual(low, [-37, 38, -69, 78]); assert.ok(en.includes('−37 to +38 cents') && en.includes('−69 to +78 cents'));
  const rms = a => (a.reduce((x, y) => x + y * y, 0) / a.length) ** 0.5;
  for (const k of KEYS) for (const [n, [a, b]] of Object.entries(data.keys[k].causes)) {
    const c = u[k].summary.by_cause[n]; assert.ok(Math.abs(rms(c.sd) - a) < 0.051 && Math.abs(rms(c.sd_relative) - b) < 0.051, `${k} ${n}`);
  }
  for (const p of ['index.html', 'zh/index.html']) {              // every citation leads to a reference, every reference is cited
    const cited = new Set([...page(p).matchAll(/href="#ref(\d)"/g)].map(m => m[1])), listed = [...page(p).matchAll(/id="ref(\d)"/g)].map(m => m[1]);
    assert.deepEqual([...cited].sort(), listed);
  }
});

/** A picture with a ring, a bar and a dot that lies half on each side of the seam at the back. */
function picture(d) {
  const { w, h } = raster(d), rgba = new Uint8ClampedArray(4 * w * h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const X = (x + 0.5) / PX, Y = (h / 2 - y - 0.5) / PX, r = Math.hypot(X - 25, Y), back = Math.hypot(X - 48, h / PX / 2 - Math.abs(Y));
    if ((r > 6 && r < 9) || (X > 5 && X < 9 && Math.abs(Y) < 15) || back < 5) rgba[4 * (y * w + x) + 3] = 255;
  }
  return { rgba, w, h, square: Math.PI * (81 - 36) + 4 * 30 + Math.PI * 25 };
}

test('outlines keep area and holes of a picture', () => {
  const d = json('models/display/engraving_D.json'), { rgba, w, h, square } = picture(d), v = darkness(rgba, w, h), loops = outlines(v, w, h, 0.5);
  const size = l => l.reduce((s, [x, y], i) => { const [p, q] = l[(i + 1) % l.length]; return s + (x * q - p * y) / 2; }, 0) / PX ** 2;
  assert.equal(loops.length, 5);                                  // ring outside and inside, bar, two halves of the dot
  assert.equal(loops.filter(l => size(l) < 0).length, 1);          // only the inside of the ring runs the other way
  assert.ok(Math.abs(loops.reduce((s, l) => s + size(l), 0) / square - 1) < 0.01);
  assert.equal(outlines(darkness(rgba, w, h, true), w, h, 0.5).length, 0);   // black on nothing has no light parts
});

test('a picture is cut into the printable head of every key', async () => {
  const kernel = await Manifold(); kernel.setup?.();
  for (const k of KEYS) {
    const d = json(`models/display/engraving_${k}.json`), file = readFileSync(new URL(`../models/display/head_${k}.bin`, import.meta.url)), head = readHead(file.buffer.slice(file.byteOffset, file.byteOffset + file.length));
    const { rgba, w, h, square } = picture(d), v = darkness(rgba, w, h), { stl, removed } = engravedHead(kernel, d, head, v, 0.5);
    assert.ok(Math.abs(removed / (square * d.depth) - 1) < 0.06, `${k}: ${removed} mm3`);
    const out = new DataView(stl), n = out.getUint32(80, true), edges = new Map(), low = [9, 9, 9], high = [-9, -9, -9];
    assert.equal(stl.byteLength, 84 + 50 * n);
    for (let i = 0; i < n; i++) {
      const p = [0, 1, 2].map(c => [0, 1, 2].map(a => { const x = out.getFloat32(96 + 50 * i + 12 * c + 4 * a, true); low[a] = Math.min(low[a], x); high[a] = Math.max(high[a], x); return x; }).join());
      for (let c = 0; c < 3; c++) { const [a, b] = [p[c], p[(c + 1) % 3]], s = a < b ? 1 : -1, e = s > 0 ? `${a} ${b}` : `${b} ${a}`; edges.set(e, (edges.get(e) ?? 0) + s); }
    }
    assert.ok([...edges.values()].every(x => x === 0), `${k}: open edges`);
    assert.ok(Math.abs(low[2]) < 0.01 && high[2] < 220 && high[0] < 2 * d.R, `${k}: stands on the bed`);
    assert.equal(engravedHead(kernel, d, head, new Float32Array(w * h), 0.5).removed, 0);
  }
});

test('fingerings close the right holes', () => {
  const d = data.keys.D, closed = i => closedHoles(d, d.notes[i]).map(h => h.name).join(' ');
  assert.equal(closed(0), 'h6 h5 h4 h3 h2 h1');
  assert.equal(closed(3), 'h6 h5 h4');
  assert.equal(closed(6), 'h5 h4');                      // the cross-fingered 4
  assert.equal(closed(7), '');
  assert.deepEqual(closedHoles(d, null), []);
  assert.equal(firstOpen(d, d.notes[0]).x, 345.9);       // the back end holes
  assert.equal(firstOpen(d, d.notes[3]).name, 'h3');
  assert.equal(firstOpen(d, d.notes[6]).name, 'h6');
});

test('waves reach past the first open hole and end near zero', () => {
  for (const k of KEYS) for (const n of data.keys[k].notes) {
    const at = x => n.wave[Math.round(x / data.keys[k].end * (n.wave.length - 1))];
    assert.equal(Math.max(...n.wave.map(Math.abs)), 1);
    assert.ok(Math.abs(at(firstOpen(data.keys[k], n).x)) > 0.03, `${k} ${n.degree}`);
    assert.ok(Math.abs(n.wave.at(-1)) < 0.1, `${k} ${n.degree}`);
  }
});

test('the sound has the computed pitch, a moderate level and quiet ends', () => {
  for (const [k, i] of [['C', 0], ['D', 3], ['G', 7]]) {
    const n = data.keys[k].notes[i], rate = 32000, [x] = render(n, rate), from = rate / 2, m = rate;
    const power = f => { let a = 0, b = 0; for (let j = 0; j < m; j++) { const w = 0.5 - 0.5 * Math.cos(2 * Math.PI * j / m), p = 2 * Math.PI * f * j / rate; a += w * x[from + j] * Math.cos(p); b += w * x[from + j] * Math.sin(p); } return Math.hypot(a, b); };
    let best = 0, top = 0;
    for (let c = -20; c <= 20; c++) { const v = power(n.hz * 2 ** (c / 1200)); if (v > top) { top = v; best = c; } }
    assert.ok(Math.abs(best) <= 3, `${k} ${n.degree}: ${best} cents`);
    let peak = 0; for (const v of x) peak = Math.max(peak, Math.abs(v));
    assert.ok(peak > 0.08 && peak < 0.35, `peak ${peak}`);
    assert.ok(Math.abs(x[0]) < 1e-3 && Math.abs(x.at(-1)) < 1e-3);
  }
  const n = data.keys.D.notes[0];
  assert.ok(harmonics(n.peaks, n.hz).slice(1).every(v => v < 0.6));
  assert.ok(admittance(n.peaks, n.peaks[0][0]) > 4 * admittance(n.peaks, n.peaks[0][0] * 1.4));
});

test('both languages have the same page and every string', () => {
  const ids = s => [...s.matchAll(/ (?:id|class)="([^"]+)"/g)].map(m => m[1]);
  assert.deepEqual(ids(page('index.html')), ids(page('zh/index.html')));
  assert.deepEqual(Object.keys(text('en')), Object.keys(text('zh-Hans')));
  assert.equal(pretty('Bb5 F#5 #4'), 'B♭5 F♯5 ♯4');
});

test('the Chinese fonts hold every character on the pages', () => {
  const list = json('site/fonts/characters.json'), han = s => [...new Set(s.match(/[\u2e80-\u9fff\uff00-\uffef\u3000-\u303f]/g))];
  for (const c of han(page('index.html'))) assert.ok(list.en.includes(c), c);
  for (const c of han(page('zh/index.html') + page('src/text.js'))) assert.ok(list.zh.includes(c), c);
});
