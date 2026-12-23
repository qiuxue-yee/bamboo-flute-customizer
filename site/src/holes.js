// Fingerings are written from the mouth, hole 6 to hole 1: X closed, O open.
export const FINGERS = ['h6', 'h5', 'h4', 'h3', 'h2', 'h1'];

export function closedHoles(flute, note) {
  if (!note) return [];
  return flute.holes.filter(h => note.fingering[FINGERS.indexOf(h.name)] === 'X');
}

/** The first hole after the mouth that lets air out. The end holes are always open. */
export function firstOpen(flute, note) {
  return flute.holes.filter(h => h.kind === 'vent' || note.fingering[FINGERS.indexOf(h.name)] === 'O').sort((a, b) => a.x - b.x)[0];
}
