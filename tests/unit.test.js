import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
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
  for (const p of ['index.html', 'zh/index.html']) for (const t of ['5.5', '34', '22', '76', '164', '62', '16.25', '13.25']) assert.ok(page(p).includes(t), `${p}: ${t}`);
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
