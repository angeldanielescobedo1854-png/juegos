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

const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
renderer.toneMapping = THREE.NeutralToneMapping; renderer.shadowMap.enabled = true; renderer.shadowMap.autoUpdate = false;
const scene = new THREE.Scene(); scene.background = new THREE.Color('#e4e5e7'); scene.environment = S.studioEnvironment(renderer); S.studioLights(scene);
const camera = new THREE.PerspectiveCamera(24, 1, .1, 80), controls = new OrbitControls(camera, canvas);
Object.assign(controls, { enableDamping: !calm, dampingFactor: .08, enablePan: false, maxPolarAngle: Math.PI * .497, minDistance: 2.2, maxDistance: 26 });
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);

let car = null, shadow = null, size = new THREE.Vector3(1.9, 1.7, 4.7), current = '', view = VIEWS[0][0], move = null, spin = false, dirty = true, token = 0;
const touch = () => { dirty = true; };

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
    camera.lookAt(controls.target); if (k === 1) { move = null; controls.update(); } dirty = true;
  } else { controls.autoRotate = spin; controls.autoRotateSpeed = 1.1; if (controls.update()) dirty = true; }
  if (dirty) { dirty = false; renderer.render(scene, camera); }
}
controls.addEventListener('start', () => { move = null; view = ''; mark(); });
controls.addEventListener('change', touch);

function resize() {
  const w = canvas.clientWidth, h = canvas.clientHeight; if (!w || !h) return;
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix();
  if (view) go(view, true); touch();
}
new ResizeObserver(resize).observe(canvas);

function clear() {
  for (const o of [car, shadow]) if (o) {
    scene.remove(o); o.traverse(n => { n.geometry?.dispose(); for (const m of [n.material].flat()) if (m) { for (const v of Object.values(m)) if (v?.isTexture) v.dispose(); m.dispose(); } });
  }
  car = shadow = null;
}
async function load(id) {
  if (!CARS.some(c => c[0] === id)) id = CARS[0][0];
  if (id === current) return; current = id; const my = ++token; mark(); $('msg').textContent = ''; bar.hidden = false; $('car-' + id).scrollIntoView({ block: 'nearest', inline: 'center' }); bar.firstElementChild.style.width = '4%';
  $('name').textContent = CARS.find(c => c[0] === id)[1]; $('dims').textContent = 'Cargando modelo';
  try {
    const info = await fetch(`${BASE}${id}/info.json`).then(r => r.json()), total = info.archivos['model.web.glb'].bytes;
    const gltf = await loader.loadAsync(`${BASE}${id}/model.web.glb`, e => { if (my === token) bar.firstElementChild.style.width = Math.min(98, e.loaded / total * 100) + '%'; });
    if (my !== token) return;
    clear(); car = gltf.scene; const b = new THREE.Box3().setFromObject(car), c = b.getCenter(new THREE.Vector3()); b.getSize(size); car.position.z -= c.z;
    S.tuneMaterials(car, renderer.capabilities.getMaxAnisotropy()); shadow = S.contactShadow(size.z, size.x); scene.add(car, shadow); renderer.shadowMap.needsUpdate = true;
    const d = info.dimensiones_m, n = v => v.toLocaleString('es-MX', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    $('dims').textContent = `Largo ${n(d.largo)} m, ancho ${n(d.ancho)} m, alto ${n(d.alto)} m`;
    bar.hidden = true; if (view) go(view, true); touch(); window.ready = id;
  } catch (err) {
    if (my !== token) return; console.error(err); bar.hidden = true; current = ''; $('dims').textContent = '';
    $('msg').textContent = location.protocol === 'file:' ? 'Abre esta página desde un servidor web local (por ejemplo, python3 -m http.server).' : 'No se pudo cargar el modelo. Revisa la conexión y vuelve a elegir el vehículo.';
  }
}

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
