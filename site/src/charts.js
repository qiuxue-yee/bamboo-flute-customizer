// The three small charts. Values come from data/dizi.json, which is made from the computed results.
import { atWidth, GREY, INK, LINE, make, RED } from './svg.js';
import { pretty } from './text.js';

const minus = v => `${v < 0 ? '−' : v > 0 ? '+' : ''}${Math.abs(v)}`;

/** Axes for named columns against cents. Returns the scales and the parts drawn so far. */
function frame(w, h, names, lo, hi, step, x0 = 46) {
  const top = 30, bottom = h - 30, X = i => x0 + (w - x0 - 8) * (i + 0.5) / names.length, Y = v => top + (bottom - top) * (hi - v) / (hi - lo), parts = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi; v += step) {
    parts.push(make('path', { d: `M${x0},${Y(v)}H${w}`, stroke: v ? LINE : INK, 'stroke-width': v ? 0.75 : 1 }));
    parts.push(make('text', { x: x0 - 10, y: Y(v) + 5, 'text-anchor': 'end', class: 'grey' }, minus(v)));
  }
  names.forEach((n, i) => parts.push(make('text', { x: X(i), y: h - 6, 'text-anchor': 'middle' }, pretty(n))));
  return { X, Y, parts };
}
const line = (X, Y, v, color) => make('path', { d: 'M' + v.map((c, i) => `${X(i).toFixed(1)},${Y(c).toFixed(1)}`).join('L'), fill: 'none', stroke: color, 'stroke-width': 1.25 });
const dots = (X, Y, v, color, r = 4, fill = color) => v.map((c, i) => make('circle', { cx: X(i), cy: Y(c), r, fill, stroke: color, 'stroke-width': 1.25 }));
const svg = (box, w, h, label, parts) => box.replaceChildren(make('svg', { width: w, height: h, role: 'img', 'aria-label': label }, ...parts));

export function shortened(box, data, words) {
  const names = data.keys.G.notes.map(n => n.degree), { cents, redesigned } = data.shortened;
  atWidth(box, w => {
    const h = w < 480 ? 300 : 360, { X, Y, parts } = frame(w, h, names, -180, 20, 50);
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
    const small = w < 480, h = small ? 280 : 320, { X, Y, parts } = frame(w, h, names, -40, 30, 10, 42), gap = (X(7) + X(8)) / 2;
    parts.unshift(make('rect', { x: 42, y: Y(10), width: w - 42, height: Y(-10) - Y(10), fill: '#f1efec' }));
    parts.push(make('path', { d: `M${gap},4V${h - 30}`, stroke: GREY, 'stroke-width': 1, 'stroke-dasharray': '3 4' }));
    parts.push(make('text', { x: 42, y: 15, class: 'grey' }, words.first), make('text', { x: gap + 8, y: 15, class: 'grey' }, words.second));
    for (const k of 'CDEFG') if (k !== key) parts.push(...dots(X, Y, values(k), '#8d877f', small ? 2.5 : 3, '#fff'));
    parts.push(...dots(X, Y, values(key), RED, small ? 3 : 4));
    svg(box, w, h, `${key}: ${values(key).map((v, i) => `${pretty(names[i])}${i > 7 ? '′' : ''} ${minus(v)}`).join(', ')}`, parts);
  });
  return k => { key = k; draw(); };
}

export function measured(box, data, words) {
  const { notes, cents } = data.measured;
  atWidth(box, w => {
    const h = 240, { X, Y, parts } = frame(w, h, notes, -100, 20, 20);
    parts.push(line(X, Y, cents, RED), ...dots(X, Y, cents, RED));
    parts.push(make('text', { x: X(0) - 6, y: Y(0) - 9 }, words.measured), make('text', { x: X(0) - 6, y: Y(cents[0]) + 26, class: 'red' }, words.computed));
    svg(box, w, h, `${words.computed} − ${words.measured}: ${notes.map((n, i) => `${n} ${minus(cents[i])}`).join(', ')}`, parts);
  });
}
