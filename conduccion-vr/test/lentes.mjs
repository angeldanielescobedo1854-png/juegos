// La silueta de las lentes debe coincidir con el contorno medido en la captura de referencia (2400×1080).
import assert from 'node:assert/strict'; import fs from 'node:fs'; import { registerHooks } from 'node:module';
registerHooks({ resolve: (s, c, n) => s === 'three' ? { url: new URL('../lib/three.module.js', import.meta.url).href, shortCircuit: true } : n(s, c) });
const { lensMesh, touchRay, eyeProjection, layout, LENS } = await import('../src/vr/lens.js'); const THREE = await import('three');
const vr = { ipd: 63, lensSep: 0, vShift: 0, zoom: 1, converge: 0, k: 1 }, W = 2400, H = 1080, n = 48;
const ref = JSON.parse(fs.readFileSync(new URL('./contorno-referencia.json', import.meta.url)));
const edges = [0, 1].map(e => { const p = lensMesh(e, vr, W, H, n).attributes.position, P = (i, j) => { const k = j * (n + 1) + i; return [(p.getX(k) + 1) / 2 * W, (1 - p.getY(k)) / 2 * H]; }, o = []; for (let i = 0; i < n; i++) o.push([P(i, 0), P(i + 1, 0)], [P(i, n), P(i + 1, n)], [P(0, i), P(0, i + 1)], [P(n, i), P(n, i + 1)]); return o; });
const seg = ([x, y], [a, b]) => { const dx = b[0] - a[0], dy = b[1] - a[1], t = Math.max(0, Math.min(1, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy))); return Math.hypot(x - a[0] - dx * t, y - a[1] - dy * t); };
const err = ref.map(p => Math.min(...edges[p[0] < W / 2 ? 0 : 1].map(e => seg(p, e)))), mean = err.reduce((a, b) => a + b) / err.length;
console.log('contorno: puntos', ref.length, 'error medio', mean.toFixed(2), 'px, máximo', Math.max(...err).toFixed(2), 'px (de 2400)'); assert(mean < 1); assert(Math.max(...err) < 4);
// tocar la pantalla devuelve el mismo rayo con el que se dibujó ese punto
for (const [w, h] of [[1536, 691], [2400, 1080], [1920, 1080], [2340, 1080]]) for (const e of [0, 1]) { const g = lensMesh(e, vr, w, h, 12), p = g.attributes.position, u = g.attributes.uv, l = e ? LENS.R : LENS.L; for (let i = 14; i < p.count - 14; i += 5) { const x = (p.getX(i) + 1) / 2 * w, y = (1 - p.getY(i)) / 2 * h, r = touchRay(x, y, w, h, vr); if (r.eye !== e) continue; assert(Math.abs(r.x - (u.getX(i) * (LENS.L + LENS.R) - l)) < 2e-3 && Math.abs(r.y - (u.getY(i) * (LENS.T + LENS.B) - LENS.B)) < 2e-3, 'rayo'); } const o = layout(w, h); assert(o.w <= w + .01 && o.h <= h + .01); }
// cámaras: disparidad correcta (objeto cercano más separado) y espejo entre ojos
const cams = [0, 1].map(e => { const c = new THREE.PerspectiveCamera(); eyeProjection(c, e, vr, .05, 1000); c.position.x = (e ? 1 : -1) * .0315; c.updateMatrixWorld(true); return c; });
const tan = (e, z) => { const v = new THREE.Vector3(0, 0, -z).project(cams[e]); return (v.x + 1) / 2 * (LENS.L + LENS.R) - (e ? LENS.R : LENS.L); }; for (const z of [.6, 2, 100]) assert(Math.abs(tan(0, z) - tan(1, z) - .063 / z) < 1e-4); console.log('disparidad a 0,6 m', (tan(0, .6) - tan(1, .6)).toFixed(4), ' a 100 m', (tan(0, 100) - tan(1, 100)).toFixed(5));
