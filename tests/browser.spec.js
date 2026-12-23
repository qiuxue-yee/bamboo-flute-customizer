import { expect, test } from '@playwright/test';
import { readFileSync } from 'node:fs';

const data = JSON.parse(readFileSync('site/data/dizi.json', 'utf8'));
const live = page => expect(page.locator('#stage')).toHaveClass(/live/, { timeout: 20_000 });

// Every test also fails on a console error, a page error or a request that does not succeed.
test.beforeEach(({ page }, info) => {
  info.faults = [];
  page.on('console', m => { if (m.type() === 'error') info.faults.push(m.text()); });
  page.on('pageerror', e => info.faults.push(e.message));
  page.on('response', r => { if (r.status() >= 400) info.faults.push(`${r.status()} ${r.url()}`); });
});
test.afterEach(({}, info) => expect(info.faults).toEqual([]));

/** Counts the notes that start and keeps the samples of the last one. */
const listen = page => page.addInitScript(() => {
  window.played = [];
  const start = AudioBufferSourceNode.prototype.start;
  AudioBufferSourceNode.prototype.start = function (...a) { window.played.push(this.buffer.getChannelData(0).reduce((m, v) => Math.max(m, Math.abs(v)), 0)); return start.apply(this, a); };
});

test('the flute loads after the page and changes with the key', async ({ page }) => {
  const models = [];
  page.on('request', r => { if (r.url().endsWith('.glb')) models.push(r.url().split('/').at(-1)); });
  await page.goto('./'); await live(page);
  const width = () => page.locator('#measure').evaluate(e => e.getBoundingClientRect().width);
  const d = await width();
  for (const k of ['C', 'G']) {
    await page.getByRole('radio', { name: k, exact: true }).click(); await live(page);
    await expect(page.locator('#measure')).toHaveText(`${data.keys[k].length} mm`);
    await expect(page.locator('#key-text')).toContainText(`${data.keys[k].bore.toFixed(2)}`);
    await expect.poll(async () => Math.round(await width() / d * 100)).toBe(Math.round(data.keys[k].length / data.keys.D.length * 100));
  }
  expect(models).toEqual(['dizi_D.glb', 'dizi_C.glb', 'dizi_G.glb']);
});

test('a note sounds only after a click and shows its fingering and wave', async ({ page }) => {
  await listen(page); await page.goto('./'); await live(page);
  expect(await page.evaluate(() => window.played.length)).toBe(0);
  const wave = page.locator('#wave svg path[stroke="#a32a1f"]').last(), before = await wave.getAttribute('d');
  await page.locator('#notes [role=radio]').nth(6).click();
  await expect(page.locator('#reading')).toContainText(data.keys.D.notes[6].hz.toFixed(1));
  await expect(page.locator('#notes [aria-checked=true] .dot')).toHaveCount(6);
  await expect(page.locator('#notes [aria-checked=true] .closed')).toHaveCount(2);
  await expect(page.locator('#still-marks ellipse')).toHaveCount(2);
  await expect(page.locator('#wave ellipse[fill="#a32a1f"]')).toHaveCount(2);
  await expect.poll(() => wave.getAttribute('d')).not.toBe(before);
  const played = await page.evaluate(() => window.played);
  expect(played).toHaveLength(1); expect(played[0]).toBeGreaterThan(0.08); expect(played[0]).toBeLessThan(0.35);
});

test('keys and notes work from the keyboard', async ({ page }) => {
  await listen(page); await page.goto('./');
  await page.locator('#keys [aria-checked=true]').focus();
  await page.keyboard.press('ArrowRight');
  await expect(page.locator('#keys [aria-checked=true]')).toHaveText('E');
  await expect(page.locator('#keys [aria-checked=true]')).toBeFocused();
  await page.keyboard.press('Tab'); await page.keyboard.press('Enter');
  await page.keyboard.press('ArrowRight');
  await expect(page.locator('#notes [aria-checked=true] .degree')).toHaveText('6');
  expect(await page.evaluate(() => window.played.length)).toBe(2);
});

test('all eight notes play in order and stop with a new key', async ({ page }) => {
  await listen(page); await page.goto('./'); await live(page);
  await page.locator('#scale').click();
  await expect(page.locator('#notes [aria-checked=true] .degree')).toHaveText('7', { timeout: 10_000 });
  await page.getByRole('radio', { name: 'F', exact: true }).click();
  const n = await page.evaluate(() => window.played.length); await page.waitForTimeout(1500);
  expect(await page.evaluate(() => window.played.length)).toBe(n);
});

test('dragging turns the flute, the wheel scrolls the page', async ({ page }) => {
  await page.goto('./'); await live(page);
  const box = await page.locator('#stage').boundingBox(), x = box.x + box.width * 0.4, y = box.y + box.height * 0.35;
  await page.mouse.move(x, y); await page.mouse.wheel(0, 200);
  await expect.poll(() => page.evaluate(() => scrollY)).toBeGreaterThan(100);
  await page.evaluate(() => scrollTo(0, 0));
  await page.locator('#notes [role=radio]').nth(7).click(); await page.waitForTimeout(2500);   // at rest, seen from the front
  const shot = () => page.locator('#stage').screenshot(); const front = await shot();
  await page.mouse.move(x, y); await page.mouse.down(); await page.mouse.move(x, y + 60, { steps: 6 }); await page.mouse.up(); await page.waitForTimeout(400);
  expect((await shot()).equals(front)).toBe(false);
  expect(await page.locator('#stage').evaluate(e => getComputedStyle(e).touchAction)).toBe('pan-y');
});

const PICTURE = { name: 'ring.svg', mimeType: 'image/svg+xml', buffer: Buffer.from('<svg xmlns="http://www.w3.org/2000/svg" width="300" height="200"><rect width="300" height="200" fill="#fff"/><circle cx="100" cy="100" r="70" fill="none" stroke="#234" stroke-width="24"/><path d="M200 30h70v140h-70z" fill="#c33"/></svg>') };
const ink = page => page.locator('#flat').evaluate(c => { const p = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0, x = 0, y = 0; for (let i = 0; i < p.length; i += 4) if (p[i] < 80) { n++; x += i / 4 % c.width; y += Math.floor(i / 4 / c.width); } return { share: n / (p.length / 4), x: x / n / c.width, y: y / n / c.height }; });

const studio = async page => {
  await page.goto('./'); await live(page); await page.locator('#drawings').evaluate(e => e.scrollIntoView({ block: 'center' }));
  await expect(page.locator('#close')).toHaveClass(/live/); await expect(page.locator('#stage')).not.toHaveClass(/live/);
  await expect(page.locator('#drawings [aria-checked=true]')).toHaveText('Plum blossom');
};
const own = async page => {
  await page.locator('#picture').setInputFiles(PICTURE);
  await expect(page.locator('#drawings [aria-checked=true]')).toHaveText('Your picture'); await expect(page.locator('#own')).toBeVisible();
  await expect.poll(async () => (await ink(page)).share).toBeGreaterThan(0.08);
};

test('a drawing and an own picture go onto the flute', async ({ page }) => {
  await studio(page); expect((await ink(page)).share).toBeGreaterThan(0.04);
  await page.getByRole('radio', { name: 'Plain' }).click(); await expect.poll(async () => (await ink(page)).share).toBe(0);
  await own(page); await page.locator('#flat').hover();            // scrolls it into view first
  const first = await ink(page), box = await page.locator('#flat').boundingBox();
  await page.mouse.down(); await page.mouse.move(box.x + box.width / 2 - 80, box.y + box.height / 2 - 60, { steps: 5 }); await page.mouse.up();
  await expect.poll(async () => { const now = await ink(page); return now.x < first.x - 0.05 && now.y < first.y - 0.05; }).toBe(true);
  await page.locator('#size').fill('30'); await expect(page.locator('#size-value')).toHaveText('30 mm'); await expect.poll(async () => (await ink(page)).share).toBeLessThan(first.share / 2);
  await page.locator('#undo').click(); await expect(page.locator('#size-value')).not.toHaveText('30 mm');
  await page.locator('#redo').click(); await expect(page.locator('#size-value')).toHaveText('30 mm');
  await page.getByRole('radio', { name: 'G', exact: true }).click(); await expect(page.locator('#flat-text')).toContainText('65');
  await expect(page.locator('#drawings [aria-checked=true]')).toHaveText('Your picture');
  await page.evaluate(() => scrollTo(0, 0)); await live(page); await expect(page.locator('#close')).not.toHaveClass(/live/);
});

for (const [id, name, size] of [['stl', 'dizi-D-1-head-custom.stl', 2e6], ['glb', 'dizi-D-custom.glb', 1.5e6]]) test(`an own picture goes into the ${id.toUpperCase()} file`, async ({ page }) => {
  await studio(page); await own(page);
  const [file] = await Promise.all([page.waitForEvent('download'), page.locator(`#${id}`).click()]); expect(file.suggestedFilename()).toBe(name);
  const data = readFileSync(await file.path()); expect(data.length).toBeGreaterThan(size); await expect(page.locator('#file-text')).toContainText(name);
  if (id === 'stl') expect(data.length).toBe(84 + 50 * data.readUInt32LE(80)); else expect(data.toString('latin1', 0, 4)).toBe('glTF');
});

test('a file that is no picture is refused', async ({ page }) => {
  await page.goto('./'); await page.locator('#picture').setInputFiles({ name: 'a.png', mimeType: 'image/png', buffer: Buffer.from('no picture') });
  await expect(page.locator('#file-text')).toContainText('could not be opened'); await expect(page.locator('#drawings [aria-checked=true]')).toHaveText('Plum blossom');
});

test('the language link leads to the same page in Chinese and back', async ({ page }) => {
  await page.goto('./'); await page.getByRole('link', { name: '中文' }).click();
  await expect(page).toHaveURL(/\/bamboo-flute-customizer\/zh\/$/);
  await expect(page.locator('h1')).toHaveText('笛子'); await live(page);
  await page.locator('#notes [role=radio]').nth(3).click();
  await expect(page.locator('#reading')).toContainText('D5');
  await page.getByRole('link', { name: 'English' }).click();
  await expect(page.locator('h1')).toHaveText('Dizi');
});

for (const [name, prepare] of [
  ['without WebGL', page => page.addInitScript(() => { const get = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (t, ...a) { return t.startsWith('webgl') ? null : get.call(this, t, ...a); }; })],
  ['with reduced motion', page => page.emulateMedia({ reducedMotion: 'reduce' })]
]) test(`${name} a still picture shows the fingering`, async ({ page }) => {
  const models = []; page.on('request', r => { if (/glb|view-/.test(r.url())) models.push(r.url()); });
  await prepare(page); await page.goto('./');
  await page.getByRole('radio', { name: 'G', exact: true }).click();
  await page.locator('#notes [role=radio]').first().click();
  await expect(page.locator('#still-image')).toHaveJSProperty('complete', true);
  expect(await page.locator('#still-image').evaluate(e => e.naturalWidth)).toBeGreaterThan(1500);
  await expect(page.locator('#still-marks ellipse')).toHaveCount(6);
  await expect(page.locator('#stage')).not.toHaveClass(/live/);
  expect(models).toEqual([]);
});

test('files behind the links exist and are complete', async ({ page, request, baseURL }) => {
  for (const [f, size] of [['paper.pdf', 3e5], ['tuning-table.pdf', 1e5], ['social.jpg', 2e4], ['fonts-licence.txt', 4e3], ['favicon.svg', 100], ['manifold-licence.txt', 1e4], ...[...'CDEFG'].flatMap(k => [[`models/dizi_${k}.glb`, 1.5e6], [`models/engraving_${k}.json`, 1e5], [`models/head_${k}.bin`, 5e5]])]) {
    const r = await request.get(baseURL + f); expect(r.status(), f).toBe(200); expect((await r.body()).length, f).toBeGreaterThan(size);
  }
  await page.goto('./');
  for (const k of 'CDEFG') await expect(page.locator(`a[href$="/releases/download/models-v1/dizi-${k}.zip"]`)).toHaveCount(1);
});

for (const width of [360, 375, 768, 899, 900, 1024, 1440, 1920]) test(`nothing is cut or tiny at ${width} px`, async ({ page }) => {
  await page.setViewportSize({ width, height: 900 });
  for (const path of ['./', './zh/']) {
    await page.goto(path); await page.locator('#measured svg').waitFor();
    const r = await page.evaluate(() => {
      const small = [], cut = [];
      for (const e of document.querySelectorAll('body *')) {
        if (![...e.childNodes].some(n => n.nodeType === 3 && n.data.trim()) || !e.getClientRects().length || e.closest('.measure, noscript, .refs, sub, sup')) continue;
        if (parseFloat(getComputedStyle(e).fontSize) < 14) small.push(e.textContent);
        if (innerWidth < 900 && e.closest('.scroll[tabindex]')) continue;   // the wide table moves sideways on a phone
        const b = e.getBoundingClientRect(); if (b.left < 0 || b.right > innerWidth) cut.push(e.textContent.slice(0, 40));
      }
      const s = document.querySelector('#stage').getBoundingClientRect();
      return { small, cut, wide: document.documentElement.scrollWidth > innerWidth, flute: Math.max(s.width, s.height) };
    });
    expect(r.small).toEqual([]); expect(r.cut).toEqual([]); expect(r.wide).toBe(false);
    expect(r.flute).toBeGreaterThan(width < 900 ? 800 : 0.85 * width > 1500 ? 1500 : 0.85 * width);
  }
});
