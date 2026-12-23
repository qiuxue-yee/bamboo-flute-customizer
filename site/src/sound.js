// A note computed from the resonances of the tube. No recording and no browser API here: render() returns samples.
//
// The harmonics of the played frequency are weighted with the admittance of the tube at their frequency, so a
// harmonic that lies on a resonance is strong and one between two resonances is weak. Breath noise goes through the
// same resonances. Attack, vibrato, noise level and the small room are chosen by hand; the model says nothing about them.

const TAU = 2 * Math.PI, RATE = 32000;                 // enough for harmonics up to 7 kHz; the browser resamples

/** Admittance of the tube at f, relative to its strongest peak. peaks: [frequency, Q, relative admittance]. */
export function admittance(peaks, f) {
  let re = 0, im = 0;
  for (const [hz, q, a] of peaks) {
    const d = q * (f / hz - hz / f), n = 1 + d * d;
    re += a / n; im -= a * d / n;
  }
  return Math.hypot(re, im);
}

/** Level of the harmonics up to `top` Hz, the first being 1. */
export function harmonics(peaks, hz, top = 7000) {
  const first = admittance(peaks, hz), out = [];
  for (let n = 1; n * hz < top; n++) out.push(n === 1 ? 1 : 0.9 * (admittance(peaks, n * hz) / first) ** 0.85 / (1 + (n * hz / 4200) ** 4));
  return out;
}

function random(seed) {                                   // the same noise every time
  return () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 2147483648 - 1; };
}
const ease = t => t <= 0 ? 0 : t >= 1 ? 1 : 0.5 - 0.5 * Math.cos(Math.PI * t);

/** Two channels of samples, note length `hold` seconds plus the room. */
export function render({ hz, peaks }, rate = RATE, hold = 1.7) {
  const levels = harmonics(peaks, hz), release = 0.22, tail = 0.7, n = Math.round((hold + release + tail) * rate);
  const dry = new Float32Array(n), noise = random(Math.round(hz * 10));
  const amp = new Float32Array(n);
  const turn = levels.map((_, k) => [levels[k] * Math.cos(k * k), levels[k] * Math.sin(k * k)]);   // phases that keep the peaks low
  let phase = 0;
  for (let i = 0; i < n; i++) {
    const t = i / rate, end = amp[i] = 1 - ease((t - hold) / release);
    if (end <= 0) break;
    const sway = ease((t - 0.45) / 0.6) * Math.sin(TAU * 4.7 * t + 0.6);
    phase += TAU * hz * (1 + (3.5 * sway - 14 * Math.exp(-t / 0.03)) * 0.0005778) / rate;             // 0.0005778: one cent
    const c = Math.cos(phase), s = Math.sin(phase); let ck = 1, sk = 0, v = 0;
    for (let k = 0; k < levels.length; k++) {            // higher harmonics start later and move more with the breath
      const next = ck * c - sk * s; sk = sk * c + ck * s; ck = next;
      v += (turn[k][0] * sk + turn[k][1] * ck) * (t < 0.4 ? ease((t - 0.008 * k) / (0.075 + 0.01 * k)) : 1) * (1 + sway * Math.min(0.05 + 0.03 * k, 0.16));
    }
    dry[i] = v * end;
  }
  // Breath: white noise through one resonator per peak
  const breath = new Float32Array(n);
  for (const [f, q, a] of peaks) {
    const w = TAU * f / rate, alpha = Math.sin(w) / (2 * Math.max(q, 4) * 0.6), b = alpha / (1 + alpha), a1 = -2 * Math.cos(w) / (1 + alpha), a2 = (1 - alpha) / (1 + alpha);
    let x1 = 0, x2 = 0, y1 = 0, y2 = 0; const g = Math.sqrt(a) * Math.sqrt(q / 20), r = random(Math.round(f) + 7);
    for (let i = 0; i < n; i++) { const x = r(), y = b * (x - x2) - a1 * y1 - a2 * y2; x2 = x1; x1 = x; y2 = y1; y1 = y; breath[i] += g * y; }
  }
  for (let i = 0; i < n; i++) {
    const t = i / rate;
    dry[i] += (breath[i] * 0.22 + noise() * 0.0025) * amp[i] * ease(t / 0.03) * (1 + 1.6 * Math.exp(-t / 0.05));
  }
  // The same loudness for every note, then a small room
  let sum = 0; const a = Math.round(0.3 * rate), z = Math.round(Math.min(hold, 1.3) * rate);
  for (let i = a; i < z; i++) sum += dry[i] ** 2;
  const gain = 0.11 / Math.sqrt(sum / (z - a)) * (500 / Math.max(hz, 500)) ** 0.35;
  return [room(dry, rate, gain, 0), room(dry, rate, gain, 23)];
}

function room(dry, rate, gain, spread) {
  const wet = new Float32Array(dry.length);
  for (const [ms, back] of [[29.7, 0.74], [37.1, 0.71], [41.1, 0.69], [43.7, 0.68]]) {
    const d = Math.round((ms / 1000) * rate) + spread, line = new Float32Array(d); let j = 0, low = 0;
    for (let i = 0; i < dry.length; i++) { const y = line[j]; low = 0.6 * y + 0.4 * low; line[j] = dry[i] + back * low; wet[i] += y; if (++j === d) j = 0; }
  }
  for (const ms of [5, 1.7]) {
    const d = Math.round((ms / 1000) * rate) + spread, line = new Float32Array(d); let j = 0;
    for (let i = 0; i < wet.length; i++) { const y = line[j], x = wet[i]; line[j] = x + 0.6 * y; wet[i] = y - 0.6 * line[j]; if (++j === d) j = 0; }
  }
  const out = new Float32Array(dry.length), fade = Math.round(0.15 * rate);
  for (let i = 0; i < out.length; i++) out[i] = gain * (dry[i] + 0.055 * wet[i]) * Math.min(1, (out.length - 1 - i) / fade);
  return out;
}

let context, playing; const ready = new Map();

/** Plays a note. Call it only from a click or a key press; it stops the note before. */
export function play(note) {
  context ??= new (window.AudioContext || window.webkitAudioContext)();
  context.resume();
  const id = `${note.hz}`;
  if (!ready.has(id)) {
    const [l, r] = render(note), b = context.createBuffer(2, l.length, RATE);
    b.copyToChannel(l, 0); b.copyToChannel(r, 1); ready.set(id, b);
  }
  stop();
  const source = context.createBufferSource(), level = context.createGain();
  source.buffer = ready.get(id); source.connect(level).connect(context.destination); source.start();
  playing = { source, level };
}

export function stop() {
  if (!playing) return;
  playing.level.gain.setTargetAtTime(0, context.currentTime, 0.03);
  playing.source.stop(context.currentTime + 0.25); playing = null;
}
