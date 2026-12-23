// The 3-D model. Loaded only when WebGL is there and motion is welcome. Units in the scene: millimetres.
import {
  ACESFilmicToneMapping, BackSide, BufferAttribute, BufferGeometry, CanvasTexture, Color, Group, Mesh, MeshBasicMaterial, MeshStandardMaterial,
  MeshPhysicalMaterial, OrthographicCamera, PlaneGeometry, PMREMGenerator, Scene, SphereGeometry, SRGBColorSpace, Vector3, WebGLRenderer
} from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { area, surface } from './engrave.js';
import { closedHoles } from './holes.js';

const WIDTH = 699, HEIGHT = 62, AXIS = 22, SIDE = 9.5;   // the box of style.css, in mm
const CLOSE = 50;                                         // height of the close view of the head, in mm

/** A white room with one long lamp: it gives the lacquer a straight bright line. */
function studio(renderer) {
  const s = new Scene(), lamp = (w, h, x, y, z, v) => {
    const m = new Mesh(new PlaneGeometry(w, h), new MeshBasicMaterial({ color: new Color(v, v, v), side: 2 })); m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m);
  };
  s.add(new Mesh(new SphereGeometry(20, 32, 16), new MeshBasicMaterial({ color: new Color(0.62, 0.61, 0.6), side: BackSide })));
  lamp(38, 2.2, 0, 9, 6.5, 6.5);
  lamp(38, 7, 0, -3, 9, 1.3);
  lamp(38, 14, 0, -10, 1, 0.12);
  const p = new PMREMGenerator(renderer), t = p.fromScene(s, 0.02).texture;
  s.traverse(o => { o.geometry?.dispose(); o.material?.dispose(); }); p.dispose();
  return t;
}

/** Holes lead into the dark: the deeper, the darker. */
function darken(mesh, d) {
  const at = mesh.geometry.attributes.position, shade = new Float32Array(at.count * 3), v = new Vector3();
  for (let i = 0; i < at.count; i++) {
    v.fromBufferAttribute(at, i).applyMatrix4(mesh.matrixWorld);
    const up = Math.max(0, (Math.hypot(v.y, v.z) - d.bore / 2) / ((d.outer - d.bore) / 2)); shade.fill(0.12 + 0.88 * Math.min(1, up) ** 2, 3 * i, 3 * i + 3);
  }
  mesh.geometry.setAttribute('color', new BufferAttribute(shade, 3));
  mesh.material.dispose(); mesh.material = new MeshPhysicalMaterial({ name: 'inside', color: '#6b3d1c', roughness: 1, specularIntensity: 0, vertexColors: true });
}

/** A finger pad lying on a hole. */
function pad(h, R) {
  const rings = 8, turns = 40, p = [], idx = [];
  for (let i = 0; i <= rings; i++) for (let j = 0; j < turns; j++) {
    const r = i / rings, t = j / turns * 2 * Math.PI, a = r * (h.across / 2 + 1) * Math.sin(t) / R, H = R + 0.15 + 1.1 * Math.sqrt(1 - r ** 3);
    p.push(h.x + r * (h.along / 2 + 1) * Math.cos(t), H * Math.cos(a), H * Math.sin(a));
    if (i < rings) { const k = i * turns, n = (j + 1) % turns; idx.push(k + j, k + n, k + turns + j, k + n, k + turns + n, k + turns + j); }
  }
  const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(new Float32Array(p), 3)); g.setIndex(idx); g.computeVertexNormals();
  return g;
}

/** A skin on the free part of the head, 0.05 mm above the bamboo, that carries the drawing. */
function skin(d) {
  const { length, round } = area(d), up = surface(d), nx = 60, ny = 96, p = [], uv = [], n = [], idx = [];
  for (let i = 0; i <= nx; i++) for (let j = 0; j <= ny; j++) {
    const x = length * i / nx, y = round * (j / ny - 0.5), a = y / d.R, r = d.R + up(x, y) + 0.05;
    p.push(d.x0 + x, r * Math.cos(a), -r * Math.sin(a)); n.push(0, Math.cos(a), -Math.sin(a)); uv.push(i / nx, j / ny);
    if (i < nx && j < ny) { const k = i * (ny + 1) + j; idx.push(k, k + ny + 1, k + 1, k + 1, k + ny + 1, k + ny + 2); }
  }
  const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(new Float32Array(p), 3)); g.setAttribute('normal', new BufferAttribute(new Float32Array(n), 3));
  g.setAttribute('uv', new BufferAttribute(new Float32Array(uv), 2)); g.setIndex(idx);
  return g;
}

/** homes: { flute: { box, stage }, head: { box, stage } }. One canvas moves between the two places on the page. */
export function createView(homes) {
  const renderer = new WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'low-power' });
  renderer.toneMapping = ACESFilmicToneMapping; renderer.toneMappingExposure = 0.92;
  let home = 'flute';
  const scene = new Scene(); scene.environment = studio(renderer);
  const camera = new OrthographicCamera(-WIDTH / 2, WIDTH / 2, HEIGHT / 2, -HEIGHT / 2, 1, 200);
  camera.position.z = 100;
  const roll = new Group(); scene.add(roll);
  const red = new MeshStandardMaterial({ color: '#8a1f16', roughness: 0.75, side: 2 });
  const loader = new GLTFLoader();

  let model, pads = new Group(), cover = null, carved = null, facing = 0, data, abort, front = 0, angle = 0, target = null, turned = 0, speed = 0, held = false, awake = true, frame = 0, last = 0, tries = 0;
  roll.add(pads);

  const size = () => {
    const { stage } = homes[home], w = stage.offsetWidth, h = stage.offsetHeight; if (!w || !h) return;
    const close = home === 'head', tall = close ? CLOSE : HEIGHT, wide = close ? CLOSE * w / h : WIDTH;
    Object.assign(camera, { left: -wide / 2, right: wide / 2, top: tall / 2, bottom: -tall / 2 }); camera.updateProjectionMatrix();
    if (data) {
      // the whole flute: the head end lies SIDE from the left edge, the axis AXIS from the top. Close: the drawing in the middle.
      if (close && carved) {
        const middle = (carved.x0 + carved.x1) / 2; roll.position.set(-middle, 4, 0);
        stage.style.setProperty('--from', `${(wide / 2 + data.head - middle + 4) / wide * 100}%`);
      } else roll.position.set(-WIDTH / 2 + SIDE - data.head, HEIGHT / 2 - AXIS, 0);
    }
    renderer.setPixelRatio(Math.min(Math.max(devicePixelRatio * 1.25, 2), 3)); renderer.setSize(w, h, false); renderer.render(scene, camera);
  };
  const wake = () => { if (awake && !frame) { last = 0; frame = requestAnimationFrame(tick); } };
  function tick(now) {
    frame = 0;
    const dt = last ? Math.min((now - last) / 1000, 0.05) : 0; last = now;
    let more = false;
    if (target !== null) {                              // to the front, to show the fingering
      const d = target - angle; angle += d * (1 - Math.exp(-dt * 7)); more = Math.abs(d) > 0.002; if (!more) { angle = target; target = null; }
    } else if (!held && Math.abs(speed) > 0.02) {       // runs on a little after a drag
      angle += speed * dt; speed *= Math.exp(-dt * 3); more = true;
    } else if (turned < 1 && model) {                   // one slow turn, then rest
      turned = Math.min(1, turned + dt / 40);
      const a = 0.08, s = turned < a ? turned ** 2 / (2 * a) : turned > 1 - a ? 1 - a - (1 - turned) ** 2 / (2 * a) : turned - a / 2;
      angle = front + 2 * Math.PI * s / (1 - a); more = turned < 1;
    }
    roll.rotation.x = angle; renderer.render(scene, camera);
    if (more || held) frame = requestAnimationFrame(tick);
  }

  function clear() {
    if (!model) return;
    roll.remove(model);
    model.traverse(o => {
      o.geometry?.dispose();
      if (o.material) { for (const v of Object.values(o.material)) v?.isTexture && (v.source.data?.close?.(), v.dispose()); o.material.dispose(); }
    });
    model = null; renderer.renderLists.dispose();
  }

  let from = null;
  const seen = { flute: 0, head: 0 };
  for (const [name, { stage }] of Object.entries(homes)) {
    stage.addEventListener('pointerdown', e => { if (!model || e.button || home !== name) return; from = [e.clientX, e.clientY]; held = true; turned = 1; target = null; speed = 0; stage.setPointerCapture(e.pointerId); wake(); });
    stage.addEventListener('pointermove', e => {
      if (!from) return;
      const dx = e.clientX - from[0], dy = e.clientY - from[1]; from = [e.clientX, e.clientY];
      const upright = stage.getBoundingClientRect().height > stage.getBoundingClientRect().width;
      const d = (upright ? -dx : dy + dx * 0.4) * (name === 'head' ? 0.009 : 0.018); angle += d; speed = 0.7 * speed + 0.3 * d * 60;
    });
    for (const t of ['pointerup', 'pointercancel']) stage.addEventListener(t, () => { from = null; held = false; wake(); });
    new ResizeObserver(() => { if (home === name) size(); }).observe(stage);
    new IntersectionObserver(all => {
      seen[name] = all.at(-1).intersectionRatio; awake = seen.flute > 0 || seen.head > 0;
      const other = name === 'flute' ? 'head' : 'flute';
      if (seen[name] > 0.35 && seen[name] > seen[other] && home !== name) move(name); else if (seen[other] > 0.35 && seen[other] > seen[name] && home === name) move(other);
      if (awake) wake(); else if (frame) { cancelAnimationFrame(frame); frame = 0; }
    }, { threshold: [0, 0.2, 0.4, 0.6, 0.8, 1] }).observe(stage);
  }
  function move(name) {
    homes[home].stage.classList.remove('live'); home = name; homes[name].box.append(renderer.domElement);
    if (name === 'head') { turned = 1; speed = 0; target = null; angle = Math.PI / 2 + facing; } else { angle = front; target = null; }
    size(); if (model) homes[name].stage.classList.add('live'); wake();
  }
  homes.flute.box.append(renderer.domElement);
  renderer.domElement.addEventListener('webglcontextlost', e => { e.preventDefault(); homes[home].stage.classList.remove('live'); });
  renderer.domElement.addEventListener('webglcontextrestored', () => { homes[home].stage.classList.add('live'); wake(); });

  return {
    /** Loads one model, rolled to the angle `lies`, and drops the one before. False if another key was chosen meanwhile. */
    async load(url, d, lies) {
      abort?.abort(); abort = new AbortController(); const me = ++tries;
      try {
        const r = await fetch(url, { signal: abort.signal }); if (!r.ok) throw new Error(`${url}: ${r.status}`);
        const gltf = await loader.parseAsync(await r.arrayBuffer(), '');
        clear(); if (me !== tries) { model = gltf.scene; clear(); return false; }
        model = gltf.scene; data = d; model.scale.setScalar(1000);
        model.updateMatrixWorld(true);
        model.traverse(o => {
          if (!o.isMesh) return;
          if (o.material.name === 'inside') darken(o, d);
          for (const t of ['map', 'normalMap', 'roughnessMap', 'clearcoatMap']) if (o.material[t]) o.material[t].anisotropy = renderer.capabilities.getMaxAnisotropy();
        });
        roll.add(model);
        front = lies; angle = home === 'head' ? Math.PI / 2 + facing : lies; target = null; speed = 0; turned = home === 'head' ? 1 : 0;
        size(); renderer.compile(scene, camera); roll.rotation.x = angle; renderer.render(scene, camera); wake();
        return true;
      } catch (e) { if (e.name === 'AbortError') return false; throw e; }
    },
    live(on) { homes[home].stage.classList.toggle('live', on); },
    /** Lays a drawing on the head. d: models/display/engraving_<key>.json. */
    engrave(canvas, d, y) {
      if (carved !== d) {
        if (cover) { roll.remove(cover); cover.geometry.dispose(); cover.material.map.dispose(); cover.material.dispose(); }
        const map = new CanvasTexture(canvas); map.colorSpace = SRGBColorSpace; map.anisotropy = renderer.capabilities.getMaxAnisotropy();
        cover = new Mesh(skin(d), new MeshPhysicalMaterial({ name: 'engraving', map, transparent: true, depthWrite: false, roughness: 0.62, polygonOffset: true, polygonOffsetFactor: -1 }));
        carved = d; roll.add(cover); size();
      }
      cover.material.map.needsUpdate = true; facing = y / d.R;           // the close view turns until the drawing faces the reader
      if (home === 'head' && !held) { const w = 2 * Math.PI, to = Math.PI / 2 + facing; target = to + Math.round((angle - to) / w) * w; turned = 1; speed = 0; }
      wake();
    },
    /** The whole flute with its drawing as a GLB in metres. */
    async glb() {
      const { GLTFExporter } = await import('three/addons/exporters/GLTFExporter.js'), out = new Group();
      const flute = model.clone(); flute.scale.setScalar(1); out.add(flute);
      const drawing = cover.clone(); drawing.name = 'engraving'; drawing.geometry = cover.geometry.clone().scale(0.001, 0.001, 0.001); out.add(drawing);
      try { return await new GLTFExporter().parseAsync(out, { binary: true, maxTextureSize: 4096 }); } finally { drawing.geometry.dispose(); }
    },
    mark(note) {
      for (const m of pads.children) m.geometry.dispose();
      pads.clear();
      if (!data) return;
      for (const h of closedHoles(data, note)) pads.add(new Mesh(pad(h, data.outer / 2), red));
      if (note && home === 'flute') { turned = 1; speed = 0; const w = 2 * Math.PI; target = front + Math.round((angle - front) / w) * w; }
      wake();
    },
    memory: () => renderer.info.memory
  };
}
