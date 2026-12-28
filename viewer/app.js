// Configurador: carga un GLB por vehículo y lo muestra en el estudio con seis vistas fijas y órbita libre.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import * as S from './studio.js';

const BASE = document.documentElement.dataset.vehicles || '../vehicles/';
const CARS = [
  ['outlander-sport-2027', 'Outlander Sport 2027', '#9c9dab'], ['outlander-sport-2026', 'Outlander Sport 2026', '#e58c00'],
  ['l200-2027', 'L200 2027', '#b30f1c'], ['l200-2026', 'L200 2026', '#3b3d3f'], ['l200-gsr-2026', 'L200 GSR 2026', '#cf6c10'],
  ['outlander-2027', 'Outlander 2027', '#26282b'], ['outlander-2026', 'Outlander 2026', '#8393b4'], ['outlander-phev-2026', 'Outlander PHEV 2026', '#bb0a1c'],
  ['xpander-cross-2026', 'Xpander Cross 2026', '#454748'], ['xpander-2026', 'Xpander 2026', '#424446'], ['mirage-g4-2026', 'Mirage G4 2026', '#c4070f'],
];
const VIEWS = [['tres-cuartos-delantera', 'Tres cuartos delantera'], ['frontal', 'Frontal'], ['lateral', 'Lateral'], ['tres-cuartos-trasera', 'Tres cuartos trasera'], ['trasera', 'Trasera'], ['superior', 'Superior']];
const $ = id => document.getElementById(id), canvas = $('stage'), bar = $('load');
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;

const small = matchMedia('(max-width: 760px)').matches || matchMedia('(pointer: coarse)').matches;
const stage = new S.Stage(canvas, { lite: small, samples: small ? 32 : 64 }), scene = stage.scene, renderer = stage.renderer;
const camera = new THREE.PerspectiveCamera(20, 1, .1, 80), controls = new OrbitControls(camera, canvas);   // teleobjetivo: perspectiva fotográfica natural
Object.assign(controls, { enableDamping: !calm, dampingFactor: .07, enablePan: false, maxPolarAngle: Math.PI * .492, minDistance: 2.4, maxDistance: 30, zoomSpeed: .8, rotateSpeed: .7 });
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);

let low = small ? 1 : 0;
const best = i => { for (let k = i; k < 3; k++) if (stage.levels[k]) return k; for (let k = i; k >= 0; k--) if (stage.levels[k]) return k; return 0; };
let size = new THREE.Vector3(1.9, 1.7, 4.7), current = '', view = VIEWS[0][0], move = null, spin = false, token = 0, still = 0, motion = 0, avg = 16, last = 0, tone = 0, palette = [];
const touch = () => { still = 0; };

// Distancia mínima para que la caja del vehículo quepa en el lienzo desde una dirección dada.
function fit(dir, wide, top) {
  const c = new THREE.PerspectiveCamera(camera.fov, camera.aspect, .1, 80), t = new THREE.Vector3(0, size.y / 2, 0), p = new THREE.Vector3(); let d = 4;
  for (let i = 0; i < 12; i++) {
    c.position.copy(dir).multiplyScalar(d).add(t); c.lookAt(t); c.updateMatrixWorld(); let m = 0;
    for (const x of [-1, 1]) for (const y of [0, 1]) for (const z of [-1, 1]) { p.set(x * size.x / 2, y * size.y, z * size.z / 2).project(c); m = Math.max(m, Math.abs(p.x) / (wide ? 1.06 : .95), Math.abs(p.y) / (wide ? .92 : top ? .58 : .76)); }
    d *= .35 + .65 * m;
  }
  return Math.min(d, 25);
}
function go(id, jump) {
  view = id; mark(); const dir = new THREE.Vector3(...S.VIEWS[id]).normalize(), to = new THREE.Spherical().setFromVector3(dir); to.radius = fit(dir, id.startsWith('tres'), id === 'superior');
  if (id === 'superior') to.theta = Math.PI / 2;
  const target = new THREE.Vector3(0, size.y / 2, 0), from = new THREE.Spherical().setFromVector3(camera.position.clone().sub(controls.target)), t0 = controls.target.clone();
  let dt = to.theta - from.theta; dt -= Math.round(dt / (2 * Math.PI)) * 2 * Math.PI; to.theta = from.theta + dt;
  move = { from, to, t0, target, at: performance.now(), ms: jump || calm ? 0 : 900 }; touch();
}
function step(now) {
  if (move) {
    const k = move.ms ? Math.min(1, (now - move.at) / move.ms) : 1, e = 1 - (1 - k) ** 4, f = move.from, t = move.to;
    controls.target.lerpVectors(move.t0, move.target, e);
    camera.position.setFromSpherical(new THREE.Spherical(f.radius + (t.radius - f.radius) * e, f.phi + (t.phi - f.phi) * e, f.theta + (t.theta - f.theta) * e)).add(controls.target);
    camera.lookAt(controls.target); if (k === 1) { move = null; controls.update(); } touch();
  } else { controls.autoRotate = spin; controls.autoRotateSpeed = 1.1; if (controls.update()) touch(); }
  const moving = still < 2; still++;
  if (moving) {                                   // LOD adaptativo: en movimiento baja de nivel solo si el equipo no llega a 30 fps
    if (motion++ > 2) avg += (Math.min(now - last, 200) - avg) * .08; if (avg > 34 && low < 2) { low++; avg = 20; } else if (avg < 14 && low > 0 && motion > 90) { low--; avg = 18; motion = 0; }
    stage.show(best(low)); stage.reset();
  } else { motion = 0; stage.show(best(0)); }
  last = now; stage.render(camera, controls.target, moving);
}
controls.addEventListener('start', () => { move = null; view = ''; mark(); });
controls.addEventListener('change', touch);

function resize() {
  const w = canvas.clientWidth, h = canvas.clientHeight; if (!w || !h) return;
  stage.resize(w, h, Math.min(devicePixelRatio, 2)); camera.aspect = w / h; camera.updateProjectionMatrix();
  if (view) go(view, true); touch();
}
new ResizeObserver(resize).observe(canvas);

function clear() {
  for (const l of stage.levels) l?.root.traverse(n => { n.geometry?.dispose(); if (n.material) { for (const v of Object.values(n.material)) if (v?.isTexture) v.dispose(); n.material.dispose(); } });
  stage.floor.material.uniforms.sh.value?.dispose(); stage.setCar(null, null);
}
const get = (id, f, on) => loader.loadAsync(`${BASE}${id}/${f}`, on).then(g => g.scene);
function place(root, wb) { root.position.set(0, -.004, wb / 2); S.tuneMaterials(root, renderer.capabilities.getMaxAnisotropy()); return root; }   // 4 mm de asiento: huella del neumático

// Color: se aplica al material de pintura de todos los niveles.
function setTone(i) {
  tone = i; const p = palette[i]; for (const l of stage.levels) l?.root.traverse(o => {
    const m = o.material; if (!m || m.name !== 'paint') return; m.userData.ref ??= { c: m.color.clone(), m: m.metalness, r: m.roughness };
    if (p.ref) { m.color.copy(m.userData.ref.c); m.metalness = m.userData.ref.m; m.roughness = m.userData.ref.r; } else { m.color.set(p.c); m.metalness = p.m; m.roughness = p.r; }
  });
  for (const b of $('paint').querySelectorAll('button')) b.setAttribute('aria-pressed', +b.dataset.i === i); const o = $('paint').querySelector('output'); if (o) o.textContent = p.n; touch();
}
async function load(id) {
  if (!CARS.some(c => c[0] === id)) id = CARS[0][0];
  if (id === current) return; current = id; const my = ++token, spec = CARS.find(c => c[0] === id); mark(); $('msg').textContent = ''; bar.hidden = false; $('car-' + id).scrollIntoView({ block: 'nearest', inline: 'center' }); bar.firstElementChild.style.width = '4%';
  $('name').textContent = spec[1]; $('dims').textContent = 'Cargando modelo'; $('paint').innerHTML = '';
  try {
    const info = await fetch(`${BASE}${id}/info.json`).then(r => r.json()), d = info.dimensiones_m, total = info.archivos['model.lod1.glb'].bytes, wb = d.batalla;
    const [first, shadow] = await Promise.all([get(id, 'model.lod1.glb', e => { if (my === token) bar.firstElementChild.style.width = Math.min(98, e.loaded / total * 100) + '%'; }), new THREE.TextureLoader().loadAsync(`${BASE}${id}/shadow.png`)]);
    if (my !== token) return; clear(); size.set(d.ancho * 1.12, d.alto, d.largo); place(first, wb); stage.setCar(first, shadow, [3.5, wb + 3.9, 0, -(wb + .1) / 2 + wb / 2]);
    stage.levels[1] = stage.levels[0]; delete stage.levels[0]; stage.level = 1;
    const n = v => v.toLocaleString('es-MX', { minimumFractionDigits: 2, maximumFractionDigits: 2 }); $('dims').textContent = `Largo ${n(d.largo)} m, ancho ${n(d.ancho)} m, alto ${n(d.alto)} m`;
    palette = [{ n: spec[3], c: spec[2], ref: 1 }, ...(spec[4] || []).map(k => PAINT[k])];
    $('paint').innerHTML = palette.map((p, i) => `<button data-i="${i}" title="${p.n}" aria-label="${p.n}" style="--c:${p.c}"><i></i></button>`).join('') + '<output></output>'; setTone(0);
    bar.hidden = true; if (view) go(view, true); touch(); window.ready = id;
    for (const [k, f] of small ? [[2, 'model.lod2.glb'], [0, 'model.web.glb']] : [[0, 'model.web.glb'], [2, 'model.lod2.glb']]) {   // detalle completo y nivel ligero en segundo plano
      const r = place(await get(id, f), wb); if (my !== token) return; stage.addLevel(k, r); setTone(tone); window.full = k === 0 ? id : window.full;
    }
  } catch (err) {
    if (my !== token) return; console.error(err); bar.hidden = true; if (stage.levels.length && window.ready === id) return; current = ''; $('dims').textContent = '';
    $('msg').textContent = location.protocol === 'file:' ? 'Abre esta página desde un servidor web local (por ejemplo, python3 -m http.server).' : 'No se pudo cargar el modelo. Revisa la conexión y vuelve a elegir el vehículo.';
  }
}
$('paint').addEventListener('click', e => { const b = e.target.closest('button'); if (b) setTone(+b.dataset.i); });

$('cars').innerHTML = CARS.map(([id, name, c]) => `<button id="car-${id}" data-car="${id}" style="--c:${c}"><i></i>${name}</button>`).join('');
$('views').innerHTML = VIEWS.map(([id, name]) => `<button id="view-${id}" data-view="${id}">${name}</button>`).join('') + '<span></span><button id="spin">Girar</button>';
function mark() {
  for (const b of $('cars').children) b.setAttribute('aria-current', b.dataset.car === current);
  for (const b of $('views').querySelectorAll('[data-view]')) b.setAttribute('aria-pressed', b.dataset.view === view);
  $('spin').setAttribute('aria-pressed', spin);
}
$('cars').addEventListener('click', e => { const b = e.target.closest('[data-car]'); if (b) { if (location.hash !== '#' + b.dataset.car) location.hash = b.dataset.car; else load(b.dataset.car); } });
$('views').addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; if (b.id === 'spin') { spin = !spin; if (spin) view = ''; mark(); touch(); } else { spin = false; go(b.dataset.view); b.scrollIntoView({ block: 'nearest', inline: 'center' }); } });
canvas.addEventListener('keydown', e => { const k = { ArrowLeft: [-.12, 0], ArrowRight: [.12, 0], ArrowUp: [0, -.08], ArrowDown: [0, .08] }[e.key]; if (!k) return; e.preventDefault(); move = null; view = ''; mark(); const s = new THREE.Spherical().setFromVector3(camera.position.clone().sub(controls.target)); s.theta += k[0]; s.phi = Math.min(controls.maxPolarAngle, Math.max(.01, s.phi + k[1])); camera.position.setFromSpherical(s).add(controls.target); touch(); });
addEventListener('hashchange', () => load(location.hash.slice(1)));
camera.position.set(5, 2.4, 7); controls.target.set(0, .8, 0); resize(); load(location.hash.slice(1) || CARS[0][0]); renderer.setAnimationLoop(step);
