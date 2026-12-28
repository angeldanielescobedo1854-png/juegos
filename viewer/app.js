// Configurador: carga un GLB por vehículo y lo muestra en el estudio con seis vistas fijas y órbita libre.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import * as S from './studio.js';

const BASE = document.documentElement.dataset.vehicles || '../vehicles/';
// Tonos de catálogo en México; el color es una aproximación en pantalla, no un código de pintura.
const PAINT = {
  graphite: { n: 'Graphite Gray', c: '#53575a', m: .85, r: .30 }, blade: { n: 'Blade Silver', c: '#a9adb1', m: .85, r: .30 }, sterling: { n: 'Sterling Silver', c: '#b1b4b7', m: .85, r: .30 }, cool: { n: 'Cool Silver', c: '#b4b7ba', m: .85, r: .30 },
  titanium: { n: 'Titanium Gray', c: '#686b70', m: .85, r: .30 }, moonstone: { n: 'Moonstone Gray', c: '#7d8285', m: .30, r: .36 }, black: { n: 'Jet Black Mica', c: '#0d0e10', m: .55, r: .28 }, mica: { n: 'Black Mica', c: '#0d0e10', m: .55, r: .28 }, blackd: { n: 'Black Diamond', c: '#15171a', m: .75, r: .26 },
  white: { n: 'White Solid', c: '#e9eaea', m: 0, r: .38 }, pearl: { n: 'White Pearl', c: '#eceae5', m: .12, r: .34 }, quartz: { n: 'Quartz White Pearl', c: '#eceae5', m: .12, r: .34 }, whited: { n: 'White Diamond', c: '#edebe6', m: .15, r: .32 },
  red: { n: 'Red Metallic', c: '#a30b16', m: .60, r: .30 }, redd: { n: 'Red Diamond', c: '#a5081a', m: .70, r: .27 }, redsolid: { n: 'Red Solid', c: '#b00c14', m: .05, r: .36 }, yellow: { n: 'Energetic Yellow Metallic', c: '#f2ae00', m: .72, r: .32 }, orange: { n: 'Sunrise Orange Metallic', c: '#c8570c', m: .60, r: .32 }, impulse: { n: 'Impulse Blue', c: '#1b4f9c', m: .60, r: .30 }, cosmic: { n: 'Cosmic Blue', c: '#1d3558', m: .70, r: .28 },
};
const CARS = [   // clave, nombre, muestra, nombre del color de la referencia, otros tonos del catálogo
  ['outlander-sport-2027', 'Outlander Sport 2027', '#9c9dab', 'Blade Silver', ['yellow', 'red', 'graphite', 'black', 'pearl']], ['outlander-sport-2026', 'Outlander Sport 2026', '#e58c00', 'Energetic Yellow Metallic', ['blade', 'red', 'graphite', 'black', 'pearl']],
  ['l200-2027', 'L200 2027', '#b30f1c', 'Red Solid', ['impulse', 'white', 'blade', 'graphite']], ['l200-2026', 'L200 2026', '#53575a', 'Graphite Gray', ['impulse', 'white', 'blade', 'redsolid']], ['l200-gsr-2026', 'L200 GSR 2026', '#cf6c10', 'Naranja', ['whited', 'mica', 'graphite']],
  ['outlander-2027', 'Outlander 2027', '#26282b', 'Black Diamond', ['cosmic', 'graphite', 'moonstone', 'redd', 'sterling', 'white']], ['outlander-2026', 'Outlander 2026', '#8393b4', 'Color de la referencia', ['blackd', 'graphite', 'redd', 'sterling', 'white']], ['outlander-phev-2026', 'Outlander PHEV 2026', '#bb0a1c', 'Red Diamond', ['whited', 'graphite', 'sterling', 'mica']],
  ['xpander-cross-2026', 'Xpander Cross 2026', '#454748', 'Graphite Gray', ['blade', 'black', 'quartz', 'orange']], ['xpander-2026', 'Xpander 2026', '#424446', 'Graphite Gray', ['blade', 'black', 'quartz', 'red']], ['mirage-g4-2026', 'Mirage G4 2026', '#c4070f', 'Rojo de la referencia', ['titanium', 'mica', 'cool', 'white']],
];
const VIEWS = [['tres-cuartos-delantera', 'Tres cuartos delantera'], ['frontal', 'Frontal'], ['lateral', 'Lateral'], ['tres-cuartos-trasera', 'Tres cuartos trasera'], ['trasera', 'Trasera'], ['superior', 'Superior']];
const $ = id => document.getElementById(id), canvas = $('stage'), bar = $('load');
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;

const small = matchMedia('(max-width: 760px)').matches || matchMedia('(pointer: coarse)').matches;
const stage = new S.Stage(canvas, { lite: small, samples: small ? 32 : 64 }), scene = stage.scene, renderer = stage.renderer;
const camera = new THREE.PerspectiveCamera(20, 1, .1, 120), controls = new OrbitControls(camera, canvas);   // teleobjetivo: perspectiva fotográfica natural
Object.assign(controls, { enableDamping: !calm, dampingFactor: .07, enablePan: false, maxPolarAngle: Math.PI * .492, minDistance: 2.4, maxDistance: 50, zoomSpeed: .8, rotateSpeed: .7 });
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);

let low = small ? 1 : 0;
const best = i => { for (let k = i; k < 3; k++) if (stage.levels[k]) return k; for (let k = i; k >= 0; k--) if (stage.levels[k]) return k; return 0; };
let size = new THREE.Vector3(1.9, 1.7, 4.7), current = '', view = VIEWS[0][0], move = null, spin = false, token = 0, still = 0, motion = 0, avg = 16, last = 0, tone = 0, palette = [];
const touch = () => { still = 0; };

// Vista del conductor: punto H del asiento delantero de cada carrocería (x hacia atrás, altura), tomado del generador.
const SEAT = { 'outlander-sport': [1.42, .66], l200: [1.42, .82], outlander: [1.42, .68], xpander: [1.24, .66], mirage: [1.20, .52] };
const seatOf = id => SEAT[Object.keys(SEAT).find(k => id.startsWith(k))];
const look = { yaw: 0, pitch: 0, zoom: 1 }, ahead = new THREE.Vector3(), pointers = new Map();
let wheelbase = 0;
const sole = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ color: '#0b0b0c' }));   // cierra el piso entre alfombra y puertas
sole.rotation.x = -Math.PI / 2; sole.visible = false; scene.add(sole);
function cabinFov() { camera.fov = THREE.MathUtils.clamp(2 * Math.atan(1 / camera.aspect) * 180 / Math.PI, 56, 82) * look.zoom; camera.updateProjectionMatrix(); }
function aim() {
  look.yaw = THREE.MathUtils.clamp(look.yaw, -2.7, 2.7); look.pitch = THREE.MathUtils.clamp(look.pitch, -.9, .7); look.zoom = THREE.MathUtils.clamp(look.zoom, .55, 1.15);
  const turn = THREE.MathUtils.smoothstep(Math.abs(look.yaw), .9, 2.3); camera.position.x = .365 - .34 * turn;   // al mirar atrás la cabeza va al centro, para librar el respaldo
  camera.rotation.set(look.pitch, Math.PI + look.yaw, 0, 'YXZ'); camera.updateMatrixWorld(); controls.target.copy(camera.getWorldDirection(ahead)).add(camera.position); cabinFov(); touch();
}
function sit() {
  const [x, h] = seatOf(current); move = null; spin = false; controls.enabled = false; stage.setCabin(true); camera.near = .03;
  camera.position.set(.365, h + .635, -(x + .07) + wheelbase / 2 + shift);
  sole.position.set(0, h - .345, camera.position.z + .1); sole.scale.set(size.x / 1.12 * .86, 2.1, 1); sole.visible = true; document.querySelector('main').classList.add('cabin'); aim();
}
function leave() {
  if (!stage.cabin) return; stage.setCabin(false); sole.visible = false; document.querySelector('main').classList.remove('cabin'); controls.enabled = true; pointers.clear(); camera.near = .1; camera.fov = 20; camera.updateProjectionMatrix();
  controls.target.set(0, size.y / 2, 0); camera.position.set(4.6, 2.2, 6); camera.lookAt(controls.target);
}
canvas.addEventListener('pointerdown', e => { if (!stage.cabin) return; canvas.setPointerCapture(e.pointerId); pointers.set(e.pointerId, [e.clientX, e.clientY]); });
for (const t of ['pointerup', 'pointercancel']) canvas.addEventListener(t, e => pointers.delete(e.pointerId));
canvas.addEventListener('pointermove', e => {
  const p = pointers.get(e.pointerId); if (!stage.cabin || !p) return; const gap = () => { const [a, b] = [...pointers.values()]; return Math.hypot(a[0] - b[0], a[1] - b[1]); };
  if (pointers.size > 1) { const before = gap(); pointers.set(e.pointerId, [e.clientX, e.clientY]); look.zoom *= before / Math.max(gap(), 1); }
  else { const k = camera.fov * Math.PI / 180 / canvas.clientHeight; look.yaw += (e.clientX - p[0]) * k; look.pitch += (e.clientY - p[1]) * k; pointers.set(e.pointerId, [e.clientX, e.clientY]); }
  aim();
});
canvas.addEventListener('wheel', e => { if (!stage.cabin) return; e.preventDefault(); look.zoom *= Math.exp(e.deltaY * .001); aim(); }, { passive: false });

// Distancia mínima para que la caja del vehículo quepa en el lienzo desde una dirección dada.
function fit(dir, wide, top) {
  const c = new THREE.PerspectiveCamera(camera.fov, camera.aspect, .1, 80), t = new THREE.Vector3(0, size.y / 2, 0), p = new THREE.Vector3(); let d = 4;
  for (let i = 0; i < 20; i++) {
    c.position.copy(dir).multiplyScalar(d).add(t); c.lookAt(t); c.updateMatrixWorld(); let m = 0;
    for (const x of [-1, 1]) for (const y of [0, 1]) for (const z of [-1, 1]) { p.set(x * size.x / 2, y * size.y, z * size.z / 2).project(c); m = Math.max(m, Math.abs(p.x) / (wide ? 1.06 : .95), Math.abs(p.y) / (wide ? .92 : top ? .58 : .76)); }
    d *= .35 + .65 * m;
  }
  return Math.min(d, 48);
}
function go(id, jump) {
  if (id === 'conductor') { if (view !== id) Object.assign(look, { yaw: -.05, pitch: -.17, zoom: 1 }); view = id; mark(); if (window.ready === current) sit(); return; }
  leave(); view = id; mark(); const dir = new THREE.Vector3(...S.VIEWS[id]).normalize(), to = new THREE.Spherical().setFromVector3(dir); to.radius = fit(dir, id.startsWith('tres'), id === 'superior');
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
  } else if (!stage.cabin) { controls.autoRotate = spin; controls.autoRotateSpeed = 1.1; if (controls.update()) touch(); }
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
let shift = 0;   // centra el vehículo por su caja: los voladizos no son iguales
function place(root, wb, first) { root.position.set(0, 0, 0); if (first) { const b = new THREE.Box3().setFromObject(root); shift = -(b.min.z + b.max.z) / 2 - wb / 2; } root.position.set(0, -.004, wb / 2 + shift); S.tuneMaterials(root, renderer.capabilities.getMaxAnisotropy()); return root; }   // 4 mm de asiento: huella del neumático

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
    if (my !== token) return; clear(); size.set(d.ancho * 1.12, d.alto, d.largo); wheelbase = wb; place(first, wb, true); stage.setCar(first, shadow, [3.5, wb + 3.9, 0, -.05 + shift]);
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
$('views').innerHTML = [...VIEWS, ['conductor', 'Conductor']].map(([id, name]) => `<button id="view-${id}" data-view="${id}">${name}</button>`).join('') + '<span></span><button id="spin">Girar</button>';
function mark() {
  for (const b of $('cars').children) b.setAttribute('aria-current', b.dataset.car === current);
  for (const b of $('views').querySelectorAll('[data-view]')) b.setAttribute('aria-pressed', b.dataset.view === view);
  $('spin').setAttribute('aria-pressed', spin);
}
$('cars').addEventListener('click', e => { const b = e.target.closest('[data-car]'); if (b) { if (location.hash !== '#' + b.dataset.car) location.hash = b.dataset.car; else load(b.dataset.car); } });
$('views').addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; if (b.id === 'spin') { spin = !spin; if (spin) { if (stage.cabin) { go(VIEWS[0][0], true); spin = true; } view = ''; } mark(); touch(); } else { spin = false; go(b.dataset.view); b.scrollIntoView({ block: 'nearest', inline: 'center' }); } });
canvas.addEventListener('keydown', e => { const k = { ArrowLeft: [-.12, 0], ArrowRight: [.12, 0], ArrowUp: [0, -.08], ArrowDown: [0, .08] }[e.key]; if (!k) return; e.preventDefault(); if (stage.cabin) { look.yaw -= k[0]; look.pitch -= k[1]; aim(); return; } move = null; view = ''; mark(); const s = new THREE.Spherical().setFromVector3(camera.position.clone().sub(controls.target)); s.theta += k[0]; s.phi = Math.min(controls.maxPolarAngle, Math.max(.01, s.phi + k[1])); camera.position.setFromSpherical(s).add(controls.target); touch(); });
addEventListener('hashchange', () => load(location.hash.slice(1)));
camera.position.set(5, 2.4, 7); controls.target.set(0, .8, 0); resize(); load(location.hash.slice(1) || CARS[0][0]); renderer.setAnimationLoop(step);
