const NS = 'http://www.w3.org/2000/svg';

/** make('circle', { cx: 1 }, child, 'text', ...) */
export function make(tag, attributes = {}, ...children) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attributes)) e.setAttribute(k, v);
  e.append(...children);
  return e;
}

/** Calls draw(width) now and whenever the width changes. */
export function atWidth(box, draw) {
  let width = 0;
  new ResizeObserver(() => { const w = Math.round(box.clientWidth); if (w && w !== width) { width = w; draw(w); } }).observe(box);
  return () => width && draw(width);
}
export const INK = '#141210', GREY = '#6a645e', LINE = '#d6d1ca', RED = '#a32a1f';
