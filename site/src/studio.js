// The customizer: a drawing or the reader's own picture on the head of the flute, and its files.
import { area, darkness, engravedHead, PX, raster, readHead } from './engrave.js';

export const DRAWINGS = ['cloud', 'plum', 'bamboo', 'fret', 'plain', 'own'];
const USUAL = { C: 'cloud', D: 'plum', E: 'bamboo', F: 'fret', G: 'plain' }, INK = '#2a120a';
const $ = id => document.getElementById(id), canvas = (w, h) => Object.assign(document.createElement('canvas'), { width: w, height: h });

export function studio(base, words, choices, changed) {
  const flat = $('flat'), files = new Map(), pictures = [];
  let wanted, key, d, art, ink = null, frame = 0, kernel, busy = false;
  // `kind` null: the drawing that the key usually has. Positions in mm: x from the head end of the area, y up from the front line.
  let state = { kind: null, picture: null, x: 0, y: 0, size: 50, turn: 0, level: 0.5, invert: false, colour: false }, past = [], future = [];

  const load = k => { if (!files.has(k)) files.set(k, fetch(`${base}models/engraving_${k}.json`).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); })); return files.get(k); };
  const kind = () => state.kind ?? USUAL[key];
  const front = () => (kind() === 'own' ? state.y : kind() === 'fret' || kind() === 'plain' ? 0 : 8);   // the part of the drawing to look at, mm from the front line

  /** The picture on an empty area; what leaves it at the back comes in again on the other side. */
  function place(ctx, w, h) {
    const p = pictures[state.picture], k = state.size / Math.max(p.width, p.height) * PX;
    for (const lap of [-1, 0, 1]) {
      ctx.save(); ctx.translate(state.x * PX, h / 2 - state.y * PX + lap * h); ctx.rotate(state.turn * Math.PI / 2); ctx.scale(k, k);
      ctx.drawImage(p, -p.width / 2, -p.height / 2); ctx.restore();
    }
  }

  /** Paints `art`, the canvas on the flute, and keeps `ink`, how dark each pixel is: what will be cut. */
  function paint() {
    const { w, h } = raster(d), a = canvas(w, h), c = a.getContext('2d', { willReadFrequently: true });
    if (kind() !== 'own') {
      const path = new Path2D();
      for (const l of d.drawings[kind()]) { for (let i = 0; i < l.length; i += 2) path[i ? 'lineTo' : 'moveTo'](l[i] / 100 * PX, h / 2 - l[i + 1] / 100 * PX); path.closePath(); }
      c.fillStyle = INK; c.fill(path, 'evenodd');
      ink = { v: darkness(c.getImageData(0, 0, w, h).data, w, h), w, h, level: 0.45 };
    } else {
      place(c, w, h); const px = c.getImageData(0, 0, w, h), v = darkness(px.data, w, h, state.invert), level = 1 - state.level;
      ink = { v, w, h, level };
      if (!state.colour) {
        const [r, g, b] = [0x2a, 0x12, 0x0a];
        for (let i = 0; i < v.length; i++) { px.data[4 * i] = r; px.data[4 * i + 1] = g; px.data[4 * i + 2] = b; px.data[4 * i + 3] = 255 * Math.min(1, Math.max(0, (v[i] - level) / 0.12 + 0.5)); }
        c.putImageData(px, 0, 0);
      }
    }
    const o = art.getContext('2d'); o.clearRect(0, 0, w, h); o.drawImage(a, 0, 0);
    const f = flat.getContext('2d'); flat.width = w; flat.height = h; f.fillStyle = '#fff'; f.fillRect(0, 0, w, h); f.drawImage(a, 0, 0);
    f.strokeStyle = '#8d877f'; f.lineWidth = 1.5; f.setLineDash([10, 10]); f.beginPath(); f.moveTo(0, h / 2); f.lineTo(w, h / 2); f.stroke();
  }

  function show() {
    const own = kind() === 'own', a = area(d);
    mark(DRAWINGS.indexOf(kind())); $('own').hidden = !own; flat.classList.toggle('moves', own); flat.tabIndex = own ? 0 : -1;
    flat.style.aspectRatio = `${a.length} / ${a.round}`; $('flat-text').textContent = words.flat(a.length.toFixed(0), a.round.toFixed(0), own);
    $('size').value = state.size; $('level').value = state.level; $('invert').checked = state.invert; $('colour').checked = state.colour; $('level').disabled = $('invert').disabled = state.colour;
    $('size-value').textContent = `${Math.round(state.size)} mm`; $('undo').disabled = !past.length; $('redo').disabled = !future.length;
  }
  const refresh = () => { show(); frame ||= requestAnimationFrame(() => { frame = 0; paint(); changed(art, d, front()); }); };

  /** Changes the design. Steps of one movement (`more`) are undone together. */
  let moving = false;
  function set(change, more = false) {
    if (!moving) { past.push(state); if (past.length > 60) past.shift(); future = []; }
    moving = more; state = { ...state, ...change }; say(''); refresh();
  }
  const say = t => { $('file-text').textContent = t; };
  const back = (from, to) => { if (!from.length) return; to.push(state); state = from.pop(); moving = false; say(''); refresh(); };

  const mark = choices($('drawings'), DRAWINGS.map(n => ({ content: [words.drawings[n]] })), i => {
    if (DRAWINGS[i] !== 'own') set({ kind: DRAWINGS[i] }); else if (state.picture === null) $('picture').click(); else set({ kind: 'own' });
  });

  async function open(file) {
    if (!file) return;
    const url = URL.createObjectURL(file);
    try {
      if (!file.type.startsWith('image/') || file.size > 20e6) throw new Error(file.type);
      const im = new Image(); im.src = url; await im.decode();
      const [iw, ih] = [im.naturalWidth || 1000, im.naturalHeight || 1000], k = Math.min(1, 2000 / Math.max(iw, ih)), p = canvas(Math.max(1, Math.round(iw * k)), Math.max(1, Math.round(ih * k)));
      p.getContext('2d').drawImage(im, 0, 0, p.width, p.height); pictures.push(p);
      const a = area(d), fit = Math.min(a.length * 0.8 / p.width, a.round * 0.6 / p.height) * Math.max(p.width, p.height);
      set({ kind: 'own', picture: pictures.length - 1, x: a.length / 2, y: 0, size: Math.round(fit), turn: 0, level: 0.5, invert: false });
    } catch { say(words.badPicture); } finally { URL.revokeObjectURL(url); }
  }
  $('picture').addEventListener('change', e => { open(e.target.files[0]); e.target.value = ''; });
  $('replace').addEventListener('click', () => $('picture').click());
  const drop = $('studio');
  drop.addEventListener('dragover', e => { if (e.dataTransfer.types.includes('Files')) e.preventDefault(); });
  drop.addEventListener('drop', e => { if (e.dataTransfer.files.length) { e.preventDefault(); open(e.dataTransfer.files[0]); } });

  const inside = (x, y) => { const a = area(d), C = a.round; return { x: Math.min(a.length, Math.max(0, x)), y: ((y + C / 2) % C + C) % C - C / 2 }; };
  let grip = null;
  flat.addEventListener('pointerdown', e => { if (kind() !== 'own' || e.button) return; const b = flat.getBoundingClientRect(); grip = [e.clientX, e.clientY, state.x, state.y, area(d).length / b.width]; flat.setPointerCapture(e.pointerId); });
  flat.addEventListener('pointermove', e => { if (grip) set(inside(grip[2] + (e.clientX - grip[0]) * grip[4], grip[3] - (e.clientY - grip[1]) * grip[4]), true); });
  for (const t of ['pointerup', 'pointercancel']) flat.addEventListener(t, () => { grip = null; moving = false; });
  flat.addEventListener('keydown', e => {
    const s = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] }[e.key]; if (!s || kind() !== 'own') return;
    e.preventDefault(); moving &&= e.repeat; set(inside(state.x + s[0], state.y + s[1]), e.repeat);
  });
  for (const id of ['size', 'level']) { $(id).addEventListener('input', e => set({ [id]: Number(e.target.value) }, true)); $(id).addEventListener('change', () => { moving = false; }); }
  for (const id of ['invert', 'colour']) $(id).addEventListener('change', e => set({ [id]: e.target.checked }));
  $('turn').addEventListener('click', () => set({ turn: (state.turn + 1) % 4 }));
  $('undo').addEventListener('click', () => back(past, future)); $('redo').addEventListener('click', () => back(future, past));

  function save(data, name, type) {
    const url = URL.createObjectURL(new Blob([data], { type })), a = Object.assign(document.createElement('a'), { href: url, download: name });
    a.click(); setTimeout(() => URL.revokeObjectURL(url), 5000);
  }
  const work = (id, make) => $(id).addEventListener('click', async () => {
    if (busy) return; busy = true; say(words.working); await new Promise(r => setTimeout(r, 30));
    try { say(await make()); } catch (e) { console.info(e); say(words.failed); } finally { busy = false; }
  });
  work('stl', async () => {
    if (frame) { cancelAnimationFrame(frame); frame = 0; paint(); changed(art, d, front()); }
    const me = d, k = key, cut = ink, [{ default: start }, { default: wasm }, head] = await Promise.all([
      import('manifold-3d'), import('manifold-3d/manifold.wasm?url'), fetch(`${base}models/head_${k}.bin`).then(r => { if (!r.ok) throw new Error(r.status); return r.arrayBuffer(); })]);
    if (!kernel) { kernel = await start({ locateFile: () => new URL(wasm, document.baseURI).href }); kernel.setup?.(); }
    const { stl, removed } = engravedHead(kernel, me, readHead(head), cut.v, cut.level);
    save(stl, `dizi-${k}-1-head-custom.stl`, 'model/stl'); return words.saved(`dizi-${k}-1-head-custom.stl`, removed > 0.5 || kind() === 'plain');
  });
  work('glb', async () => { const name = `dizi-${key}-custom.glb`; save(await changed.glb(), name, 'model/gltf-binary'); return words.saved(name, true); });

  return {
    /** Prepares the drawing for a key. Resolves to { canvas, d }. */
    async key(k) {
      wanted = k; const next = await load(k); if (wanted !== k || (key === k && d === next)) return { canvas: art, d, y: front() };
      const old = d && area(d); key = k; d = next; const a = area(d), { w, h } = raster(d);
      if (old && state.picture !== null) { state = { ...state, x: state.x * a.length / old.length }; }
      art = canvas(w, h); $('size').max = Math.round(a.length * 1.5); show(); paint();
      return { canvas: art, d, y: front() };
    }
  };
}
