import data from '../data/dizi.json';
import { causes, dimensions, intonation, measured, shortened } from './charts.js';
import { flute } from './flute.js';
import { FINGERS } from './holes.js';
import { play, stop } from './sound.js';
import { studio } from './studio.js';
import { pretty, text } from './text.js';
import { wave } from './wave.js';

const $ = id => document.getElementById(id);
const words = text(document.documentElement.lang), base = document.documentElement.lang.startsWith('zh') ? '../' : './';
const KEYS = Object.keys(data.keys);
let key = 'D', index = null, timer = 0;                 // no note is chosen at first; the wave then shows the note 1

/** A row of choices: arrow keys move and choose, Enter, Space or a click choose again. */
function choices(box, items, choose) {
  const buttons = items.map(({ label, content }, i) => {
    const b = document.createElement('button');
    b.type = 'button'; b.setAttribute('role', 'radio'); b.append(...content); if (label) b.setAttribute('aria-label', label);
    b.addEventListener('click', () => choose(i));
    b.addEventListener('keydown', e => {
      const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
      if (!step || e.ctrlKey || e.altKey || e.metaKey) return;
      e.preventDefault(); const n = (i + step + items.length) % items.length; buttons[n].focus(); choose(n);
    });
    return b;
  });
  box.replaceChildren(...buttons);
  return chosen => buttons.forEach((b, i) => { b.setAttribute('aria-checked', i === chosen); b.tabIndex = i === (chosen ?? 0) ? 0 : -1; });
}
const span = (name, ...content) => { const s = document.createElement('span'); s.className = name; s.append(...content); return s; };

const top = flute($('stage'), $('close'), base), curve = wave($('wave'), words), tuning = intonation($('intonation'), data, words);
const spread = causes($('causes'), data, words);
shortened($('shortened'), data, words); measured($('measured'), data, words); dimensions($('dimensions'), data, words);
const head = studio(base, words, choices, Object.assign((canvas, d, y) => top.engrave(canvas, d, y), { glb: () => top.glb() }));
let markKey, markNote, markWave;

function drawNotes() {
  const notes = data.keys[key].notes;
  markNote = choices($('notes'), notes.map(n => ({
    label: words.label(n, n.hz.toFixed(0)),
    content: [span('degree', pretty(n.degree)), span('name', pretty(n.name)), span('holes', ...FINGERS.map((_, i) => span(n.fingering[i] === 'X' ? 'dot closed' : 'dot'))), span('hz', `${n.hz.toFixed(0)} Hz`)]
  })), i => { clearTimeout(timer); choose(i); });
  markWave = choices($('wave-notes'), notes.map(n => ({ label: words.label(n, n.hz.toFixed(0)), content: [pretty(n.degree)] })), i => { clearTimeout(timer); choose(i); });
}

function show(move) {
  const d = data.keys[key], n = d.notes[index ?? 3];
  markKey(KEYS.indexOf(key)); markNote(index); markWave(index ?? 3);
  $('key-text').textContent = words.key(key, d); $('measure').textContent = `${d.length} mm`;
  $('reading').textContent = index === null ? words.invite : pretty(words.note(n));
  $('wave-text').textContent = pretty(words.wave(key, n));
  curve.show(d, n, move);
}

function choose(i) {
  index = i; top.mark(data.keys[key].notes[i]); show(true);
  try { play(data.keys[key].notes[i]); } catch (e) { console.info('No sound:', e.message); }
}

function setKey(i) {
  clearTimeout(timer); stop(); key = KEYS[i];
  const focus = document.activeElement?.closest?.('#keys');
  drawNotes(); show(false); tuning(key); spread(key); $('causes-text').textContent = words.spread(key);
  if (focus) $('keys').children[i].focus();
  top.show(key, data.keys[key], words.still(key), index === null ? null : data.keys[key].notes[index], head.key(key));
}

$('scale').addEventListener('click', () => {
  clearTimeout(timer);
  const step = i => { choose(i); if (i < 7) timer = setTimeout(step, 620, i + 1); };
  step(0);
});

markKey = choices($('keys'), KEYS.map(k => ({ content: [span('letter', k)] })), setKey);
setKey(1);
