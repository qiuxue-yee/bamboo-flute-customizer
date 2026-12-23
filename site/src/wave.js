// The pressure along the tube, above a drawing of the flute at the same scale. The curves are computed in Python.
import { firstOpen, FINGERS } from './holes.js';
import { atWidth, GREY, INK, LINE, make, RED } from './svg.js';

const FROM = -16, TO = 458;                             // mm shown, the same for every key
const calm = matchMedia('(prefers-reduced-motion: reduce)');

export function wave(box, words) {
  let flute, note, curve = null, end = 0, frame = 0, area, line, X, H, mid;

  const path = (k, close) => {
    const n = curve.length - 1, at = (i, s) => `${X(end * i / n).toFixed(1)},${(mid - s * curve[i] * H).toFixed(1)}`;
    const go = s => curve.map((_, i) => at(i, s));
    return close ? `M${go(1).join('L')}L${go(-1).reverse().join('L')}Z` : `M${go(k).join('L')}`;
  };
  const put = k => { line.setAttribute('d', path(k)); area.setAttribute('d', path(1, true)); };

  const draw = atWidth(box, w => {
    const s = w / (TO - FROM), small = w < 640; X = x => (x - FROM) * s;
    H = small ? 58 : Math.min(112, w * 0.085); mid = H + 34;
    const R = Math.max(flute.outer / 2 * s, 9), top = mid + H + (small ? 22 : 34), axis = top + R, open = firstOpen(flute, note);
    const parts = [];
    const hole = h => {
      const closed = note.fingering[FINGERS.indexOf(h.name)] === 'X', k = Math.max(s, small ? 1.05 : 0);
      return make('ellipse', { cx: X(h.x), cy: axis, rx: h.along / 2 * k, ry: h.across / 2 * k, fill: closed ? RED : '#fff', stroke: closed ? RED : h.kind === 'membrane' ? GREY : INK, 'stroke-width': 1.25, ...(h.kind === 'membrane' ? { 'stroke-dasharray': '2 2' } : {}) });
    };
    // tube
    const cut = X(FROM);
    parts.push(make('path', { d: `M${cut},${axis - R}H${X(flute.end)}V${axis + R}H${cut}`, fill: 'none', stroke: INK, 'stroke-width': 1.25 }));
    parts.push(...flute.holes.filter(h => h.angle === 0).map(hole));
    for (const y of [-1, 1]) parts.push(make('path', { d: `M${X(flute.holes.find(h => h.name === 'back_a').x) - 4.3 * s},${axis + y * R * 0.8}h${8.6 * s}`, stroke: INK, 'stroke-width': 1.25, 'stroke-dasharray': '2 2' }));
    // where the wave would end if the first open hole were the end of the tube
    parts.push(make('path', { d: `M${X(open.x)},${mid - H - 4}V${axis - R - 1}`, stroke: GREY, 'stroke-width': 1, 'stroke-dasharray': '3 4' }));
    const right = X(open.x) > w - 130;
    parts.push(make('text', { x: X(open.x) + (right ? -7 : 7), y: mid - H + 5, class: 'grey', 'text-anchor': right ? 'end' : 'start' }, words.firstOpen));
    parts.push(make('path', { d: `M${X(0)},${mid}H${X(flute.end)}`, stroke: LINE }));
    area = make('path', { fill: RED, 'fill-opacity': 0.1 }); line = make('path', { fill: 'none', stroke: RED, 'stroke-width': 1.75, 'stroke-linejoin': 'round' });
    parts.push(area, line);
    // axes
    const foot = axis + R + 44;
    for (let v = 0; v <= 400; v += 100) parts.push(make('path', { d: `M${X(v)},${foot - 6}v6`, stroke: INK }), make('text', { x: X(v), y: foot + 18, 'text-anchor': 'middle' }, String(v)));
    parts.push(make('path', { d: `M${X(0)},${foot}H${X(FROM + (TO - FROM))}`, stroke: INK }), make('text', { x: X(222), y: foot + 42, 'text-anchor': 'middle', class: 'grey' }, words.distance));
    parts.push(make('text', { x: 0, y: mid - H - 12, class: 'grey' }, words.pressure));
    if (!small) for (const [v, t] of [[1, '1'], [0, '0'], [-1, '−1']]) parts.push(make('text', { x: X(0) - 9, y: mid - v * H + 5, 'text-anchor': 'end' }, t));
    const x = n => flute.holes.find(h => h.name === n).x, label = (at, t, anchor = 'middle') => make('text', { x: X(at), y: axis + R + 24, 'text-anchor': anchor, class: 'grey' }, t);
    parts.push(X(0) < 40 ? label(FROM + 1, words.mouth, 'start') : label(0, words.mouth));
    if (!small) parts.push(label(x('membrane'), words.membrane));
    parts.push(label((x('h6') + x('h1')) / 2, words.fingers), label((x('front2') + x('front1')) / 2 - 6, words.ends));
    box.replaceChildren(make('svg', { width: w, height: axis + R + 92, role: 'img', 'aria-labelledby': 'wave-text' }, ...parts));
    put(1);
  });

  return {
    /** Shows the wave of a note. With `move` it swings, slowed down several hundred times, and comes to rest. */
    show(d, n, move) {
      const old = curve, oldEnd = end; flute = d; note = n; cancelAnimationFrame(frame);
      curve = n.wave; end = d.end; draw();
      if (!line || !old || calm.matches) return;
      const goal = n.wave, start = performance.now();
      const tick = now => {
        const t = (now - start) / 1000, m = Math.min(1, t / 0.3), k = m * m * (3 - 2 * m);
        curve = goal.map((v, i) => old[i] + (v - old[i]) * k); end = oldEnd + (d.end - oldEnd) * k;
        const swing = move && t > 0.3 && t < 2.3;
        put(swing ? Math.cos((t - 0.3) * 2 * Math.PI) : 1);
        if (m < 1 || (move && t < 2.3)) frame = requestAnimationFrame(tick); else { curve = goal; end = d.end; put(1); }
      };
      frame = requestAnimationFrame(tick);
    }
  };
}
