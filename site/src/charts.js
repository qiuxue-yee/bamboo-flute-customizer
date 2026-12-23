// The four small charts. Values come from data/dizi.json, which is made from the computed results.
import { atWidth, GREY, INK, LINE, make, RED } from './svg.js';
import { pretty } from './text.js';

const minus = v => `${v < 0 ? '−' : v > 0 ? '+' : ''}${Math.abs(v)}`;

/** Axes for named columns against cents, with their titles [across, up]. Returns the scales and the parts drawn so far. */
function frame(w, h, names, lo, hi, step, titles, x0 = 46, top = 44) {
  const bottom = h - 56, X = i => x0 + (w - x0 - 8) * (i + 0.5) / names.length, Y = v => top + (bottom - top) * (hi - v) / (hi - lo), parts = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi; v += step) {
    parts.push(make('path', { d: `M${x0},${Y(v)}H${w}`, stroke: v ? LINE : INK, 'stroke-width': v ? 0.75 : 1 }));
    parts.push(make('text', { x: x0 - 10, y: Y(v) + 5, 'text-anchor': 'end', class: 'grey' }, minus(v)));
  }
  names.forEach((n, i) => parts.push(make('text', { x: X(i), y: h - 32, 'text-anchor': 'middle' }, pretty(n))));
  parts.push(make('text', { x: (x0 + w) / 2, y: h - 5, 'text-anchor': 'middle', class: 'grey' }, titles[0]), make('text', { x: 0, y: 14, class: 'grey' }, titles[1]));
  return { X, Y, parts };
}
const line = (X, Y, v, color) => make('path', { d: 'M' + v.map((c, i) => `${X(i).toFixed(1)},${Y(c).toFixed(1)}`).join('L'), fill: 'none', stroke: color, 'stroke-width': 1.25 });
const dots = (X, Y, v, color, r = 4, fill = color) => v.map((c, i) => make('circle', { cx: X(i), cy: Y(c), r, fill, stroke: color, 'stroke-width': 1.25 }));
const svg = (box, w, h, label, parts) => box.replaceChildren(make('svg', { width: w, height: h, role: 'img', 'aria-label': label }, ...parts));

export function shortened(box, data, words) {
  const names = data.keys.G.notes.map(n => n.degree), { cents, redesigned } = data.shortened;
  atWidth(box, w => {
    const h = w < 480 ? 340 : 400, { X, Y, parts } = frame(w, h, names, -180, 20, 50, [words.degree, words.error]);
    parts.push(line(X, Y, cents, INK), ...dots(X, Y, cents, INK, 4, '#fff'), line(X, Y, redesigned, RED), ...dots(X, Y, redesigned, RED));
    parts.push(make('text', { x: X(0) - 6, y: Y(redesigned[0]) + 24, class: 'red' }, words.designed));
    parts.push(make('text', { x: X(3), y: Y(cents[3]) - 26 }, words.shortened));
    svg(box, w, h, `${words.shortened}: ${cents.map(minus).join(', ')}. ${words.designed}: ${redesigned.map(minus).join(', ')}.`, parts);
  });
}

export function intonation(box, data, words) {
  let key; const first = data.keys.C.notes.map(n => n.degree), names = [...first, ...data.keys.C.second.map(r => r[0].replace("'", ''))];
  const values = k => [...data.keys[k].notes.map(n => n.cents), ...data.keys[k].second.map(r => r[1])];
  const draw = atWidth(box, w => {
    const small = w < 480, h = small ? 330 : 380, { X, Y, parts } = frame(w, h, names, -40, 30, 10, [words.degree, words.error], 46, 64), gap = (X(7) + X(8)) / 2;
    parts.unshift(make('rect', { x: 46, y: Y(10), width: w - 46, height: Y(-10) - Y(10), fill: '#f1efec' }));
    parts.push(make('path', { d: `M${gap},34V${h - 56}`, stroke: GREY, 'stroke-width': 1, 'stroke-dasharray': '3 4' }));
    parts.push(make('text', { x: 46, y: 46, class: 'grey' }, words.first), make('text', { x: gap + 8, y: 46, class: 'grey' }, words.second));
    for (const k of 'CDEFG') if (k !== key) parts.push(...dots(X, Y, values(k), '#8d877f', small ? 2.5 : 3, '#fff'));
    parts.push(...dots(X, Y, values(key), RED, small ? 3 : 4));
    svg(box, w, h, `${key}: ${values(key).map((v, i) => `${pretty(names[i])}${i > 7 ? '′' : ''} ${minus(v)}`).join(', ')}`, parts);
  });
  return k => { key = k; draw(); };
}

export function measured(box, data, words) {
  const { notes, cents } = data.measured, mean = cents.reduce((a, b) => a + b) / cents.length;
  atWidth(box, w => {
    const h = 300, { X, Y, parts } = frame(w, h, notes, -100, 20, 20, [words.fingered, words.difference]);
    parts.push(make('path', { d: `M46,${Y(mean)}H${w}`, stroke: RED, 'stroke-width': 1, 'stroke-dasharray': '3 4' }));
    parts.push(line(X, Y, cents, RED), ...dots(X, Y, cents, RED));
    parts.push(make('text', { x: X(0) - 6, y: Y(0) - 9 }, words.measured), make('text', { x: X(0) - 6, y: Y(cents[0]) + 26, class: 'red' }, words.computed));
    svg(box, w, h, `${words.computed} − ${words.measured}: ${notes.map((n, i) => `${n} ${minus(cents[i])}`).join(', ')}`, parts);
  });
}

/** Standard deviation by cause, root mean square over the eight notes: of the pitch, and after the common shift is taken out. */
export function causes(box, data, words) {
  let key;
  const draw = atWidth(box, w => {
    const rows = data.keys[key].causes, names = Object.keys(rows), x0 = w < 480 ? 104 : 128, s = (w - x0 - 44) / 32, parts = [], h = 34 + names.length * 52 + 46, bottom = h - 46;
    for (let v = 0; v <= 30; v += 10) parts.push(make('path', { d: `M${x0 + v * s},30V${bottom}`, stroke: v ? LINE : INK, 'stroke-width': v ? 0.75 : 1 }), make('text', { x: x0 + v * s, y: bottom + 20, 'text-anchor': 'middle' }, String(v)));
    names.forEach((n, i) => {
      const y = 40 + i * 52; parts.push(make('text', { x: x0 - 10, y: y + 20, 'text-anchor': 'end' }, words.causes[n]));
      rows[n].forEach((v, j) => parts.push(make('rect', { x: x0, y: y + 16 * j, width: Math.max(v * s, 0), height: 13, fill: j ? RED : '#c9c3bb' }), make('text', { x: x0 + v * s + 6, y: y + 12 + 16 * j, class: j ? 'red' : 'grey' }, v.toFixed(1))));
    });
    parts.push(make('text', { x: x0, y: 14, class: 'grey' }, words.absolute), make('text', { x: w - 2, y: 14, 'text-anchor': 'end', class: 'red' }, words.between));
    parts.push(make('text', { x: (x0 + w) / 2, y: h - 4, 'text-anchor': 'middle', class: 'grey' }, words.deviation));
    svg(box, w, h, `${key}: ${names.map(n => `${words.causes[n]} ${rows[n].join(' / ')}`).join(', ')}`, parts);
  });
  return k => { key = k; draw(); };
}

/** The dimensions of the five designs: one row for each dimension, one column for each key. */
export function dimensions(table, data, words) {
  const keys = Object.keys(data.keys), hole = (k, n) => data.keys[k].holes.find(h => h.name === n), size = h => h.along === h.across ? h.along.toFixed(2) : `${h.along} × ${h.across}`;
  const row = (name, value) => { const r = table.tBodies[0].insertRow(), th = document.createElement('th'); th.scope = 'row'; th.textContent = name; r.append(th); for (const k of keys) r.insertCell().textContent = value(k); };
  row(words.rows.bore, k => data.keys[k].bore.toFixed(2)); row(words.rows.wall, k => ((data.keys[k].outer - data.keys[k].bore) / 2).toFixed(2));
  row(words.rows.plug, k => `−${Math.abs(data.keys[k].plug).toFixed(1)}`); row(words.rows.membrane, k => hole(k, 'membrane').x.toFixed(0));
  for (const n of [6, 5, 4, 3, 2, 1]) row(words.rows.finger(n), k => `${hole(k, `h${n}`).x.toFixed(1)} (${size(hole(k, `h${n}`))})`);
  row(words.rows.back, k => hole(k, 'back_a').x.toFixed(1)); row(words.rows.front, k => `${hole(k, 'front2').x.toFixed(1)}, ${hole(k, 'front1').x.toFixed(1)}`); row(words.rows.end, k => data.keys[k].end.toFixed(1));
}
