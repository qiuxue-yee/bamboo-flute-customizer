// The 3-D model. Loaded only when WebGL is there and motion is welcome. Units in the scene: millimetres.
import {
  ACESFilmicToneMapping, BackSide, BufferAttribute, BufferGeometry, Color, Group, Mesh, MeshBasicMaterial, MeshStandardMaterial,
  MeshPhysicalMaterial, OrthographicCamera, PlaneGeometry, PMREMGenerator, Scene, SphereGeometry, Vector3, WebGLRenderer
} from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { closedHoles } from './holes.js';

const WIDTH = 699, HEIGHT = 62, AXIS = 22, SIDE = 9.5;   // the box of style.css, in mm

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

export function createView(box, stage) {
  const renderer = new WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'low-power' });
  renderer.toneMapping = ACESFilmicToneMapping; renderer.toneMappingExposure = 0.92;
  box.append(renderer.domElement);
  const scene = new Scene(); scene.environment = studio(renderer);
  const camera = new OrthographicCamera(-WIDTH / 2, WIDTH / 2, HEIGHT / 2, -HEIGHT / 2, 1, 200);
  camera.position.z = 100;
  const roll = new Group(); scene.add(roll);
  const red = new MeshStandardMaterial({ color: '#8a1f16', roughness: 0.75, side: 2 });
  const loader = new GLTFLoader();

  let model, pads = new Group(), data, abort, front = 0, angle = 0, target = null, turned = 0, speed = 0, held = false, awake = true, frame = 0, last = 0, tries = 0;
  roll.add(pads);

  const size = () => {
    const w = stage.offsetWidth, h = stage.offsetHeight;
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
  stage.addEventListener('pointerdown', e => { if (!model || e.button) return; from = [e.clientX, e.clientY]; held = true; turned = 1; target = null; speed = 0; stage.setPointerCapture(e.pointerId); wake(); });
  stage.addEventListener('pointermove', e => {
    if (!from) return;
    const dx = e.clientX - from[0], dy = e.clientY - from[1]; from = [e.clientX, e.clientY];
    const upright = stage.getBoundingClientRect().height > stage.getBoundingClientRect().width;
    const d = (upright ? -dx : dy + dx * 0.4) * 0.018; angle += d; speed = 0.7 * speed + 0.3 * d * 60;
  });
  for (const t of ['pointerup', 'pointercancel']) stage.addEventListener(t, () => { from = null; held = false; wake(); });
  new ResizeObserver(size).observe(stage);
  new IntersectionObserver(all => { awake = all.at(-1).isIntersecting; if (awake) wake(); else if (frame) { cancelAnimationFrame(frame); frame = 0; } }).observe(stage);
  renderer.domElement.addEventListener('webglcontextlost', e => { e.preventDefault(); stage.classList.remove('live'); });
  renderer.domElement.addEventListener('webglcontextrestored', () => { stage.classList.add('live'); wake(); });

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
        // the head end lies SIDE from the left edge, the axis AXIS from the top
        roll.position.set(-WIDTH / 2 + SIDE - d.head, HEIGHT / 2 - AXIS, 0);
        angle = front = lies; target = null; speed = 0; turned = 0;
        renderer.compile(scene, camera); roll.rotation.x = angle; renderer.render(scene, camera); wake();
        return true;
      } catch (e) { if (e.name === 'AbortError') return false; throw e; }
    },
    mark(note) {
      for (const m of pads.children) m.geometry.dispose();
      pads.clear();
      if (!data) return;
      for (const h of closedHoles(data, note)) pads.add(new Mesh(pad(h, data.outer / 2), red));
      if (note) { turned = 1; speed = 0; const w = 2 * Math.PI; target = front + Math.round((angle - front) / w) * w; }
      wake();
    },
    memory: () => renderer.info.memory
  };
}
