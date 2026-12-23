// The flute at the top of the page: a still picture first, the 3-D model over it when it has loaded.
import { closedHoles } from './holes.js';

// How far the holes lie below the axis in the still picture of each key, in radians. The model starts the same way.
const DIP = { C: 0.23, D: 0.36, E: 0.255, F: 0.1, G: 0.1 };
const NS = 'http://www.w3.org/2000/svg';
const calm = matchMedia('(prefers-reduced-motion: reduce)');

let able;
const webgl = () => able ??= Boolean(document.createElement('canvas').getContext('webgl2'));

export function flute(stage, close, base) {
  const image = stage.querySelector('#still-image'), marks = stage.querySelector('#still-marks'), box = stage.querySelector('#turning');
  let view, shown, dip, note = null, run = 0;

  function drawStill(d) {
    const y = 22 + d.outer / 2 * Math.sin(dip);
    marks.setAttribute('viewBox', '0 0 699 62');
    marks.replaceChildren(...closedHoles(d, note).map(h => {
      const e = document.createElementNS(NS, 'ellipse');
      for (const [k, v] of Object.entries({ cx: h.x - d.head + 9.5, cy: y, rx: h.along / 2 + 1, ry: (h.across / 2 + 1) * Math.cos(dip), fill: '#a32a1f' })) e.setAttribute(k, v);
      return e;
    }));
  }

  return {
    /** drawing: promise of { canvas, d } for the head of this key. */
    async show(key, d, alt, chosen, drawing) {
      const me = ++run; shown = d; dip = DIP[key]; note = chosen;
      stage.classList.remove('live'); view?.live(false);
      document.documentElement.style.setProperty('--length', d.length);
      image.src = `${base}images/dizi-${key}.webp`; image.alt = alt;
      drawStill(d);
      if (calm.matches || !webgl()) return;
      try {
        view ??= (await import('./view.js')).createView({ flute: { box, stage }, head: { box: close.querySelector('.turning'), stage: close } });
        if (me !== run) return;
        const [loaded, art] = await Promise.all([view.load(`${base}models/dizi_${key}.glb`, d, Math.PI / 2 + dip), drawing]);
        if (loaded && me === run) { view.engrave(art.canvas, art.d, art.y); view.mark(note); view.live(true); document.documentElement.classList.add('three'); }
      } catch (e) {
        console.info('The still picture is shown instead of the 3-D flute:', e.message);
      }
    },
    mark(n) {
      note = n; drawStill(shown); view?.mark(n);
    },
    /** The drawing on the canvas has changed. */
    engrave(canvas, d, y) { if (document.documentElement.classList.contains('three')) view.engrave(canvas, d, y); },
    glb: () => view.glb()
  };
}
