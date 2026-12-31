// Geometría óptica de las lentes, medida sobre las imágenes de referencia (2400×1080 ≙ 1536×691).
// La silueta coincide con el perfil Cardboard V1 (k1=0.441, k2=0.156) con error medio de 0.34 px.
import * as THREE from 'three';
export const REF = { w: 1536, h: 691, eyeW: 768 };
const K1 = 0.441, K2 = 0.156;
// Todo en unidades de "alto de pantalla": centro de la lente izquierda y píxeles por unidad de tangente.
export const LENS = { cx: 737.252 / 1080, cy: 583.595 / 1080, s: 648.427 / 1080, L: 2.0849, R: 0.9013, T: 1.3151, B: 1.0027, aspect: REF.w / REF.h };
export const distort = (r, k = 1) => { const q = r * r; return r * (1 + k * (K1 * q + K2 * q * q)); };
export function undistort(t, k = 1) { let r = Math.min(t, 1.2); for (let i = 0; i < 12; i++) { const q = r * r; r -= (r * (1 + k * (K1 * q + K2 * q * q)) - t) / (1 + k * (3 * K1 * q + 5 * K2 * q * q)); } return r; }

/** Rectángulo de la pantalla que conserva la proporción 1536×691. */
export function layout(w, h) { const a = LENS.aspect; let W = w, H = w / a; if (H > h) { H = h; W = h * a; } return { x: (w - W) / 2, y: (h - H) / 2, w: W, h: H }; }

/** Malla de distorsión de un ojo. eye: 0 izquierdo, 1 derecho. */
export function lensMesh(eye, vr, w, h, n = 48) {
  const o = layout(w, h), l = eye ? LENS.R : LENS.L, r = eye ? LENS.L : LENS.R;
  const pos = [], uv = [], id = [], sep = vr.lensSep / 1000 * 6, cx0 = (eye ? LENS.aspect - LENS.cx : LENS.cx) + (eye ? sep : -sep), cy0 = LENS.cy + vr.vShift / 100;
  const mid = (o.x + o.w / 2) / w * 2 - 1;
  for (let j = 0; j <= n; j++) for (let i = 0; i <= n; i++) {
    const u = i / n, v = j / n, tx = -l + (l + r) * u, ty = -LENS.B + (LENS.B + LENS.T) * v, t = Math.hypot(tx, ty), k = t > 1e-6 ? undistort(t, vr.k) / t : 1;
    let x = (o.x + (cx0 + tx * k * LENS.s) * o.h) / w * 2 - 1; const y = 1 - (o.y + (cy0 - ty * k * LENS.s) * o.h) / h * 2;
    x = eye ? Math.max(x, mid) : Math.min(x, mid); // nunca invade el otro ojo
    pos.push(x, y, 0); uv.push(u, v);
    if (i < n && j < n) { const a = j * (n + 1) + i, b = a + n + 1; id.push(a, a + 1, b, b, a + 1, b + 1); }
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(id);
  return g;
}
/** Proyección asimétrica del ojo, con convergencia por desplazamiento de tronco (sin rotar las cámaras). */
export function eyeProjection(cam, eye, vr, near, far) {
  const z = 1 / vr.zoom, shift = vr.converge > 0 ? (vr.ipd / 2000) * vr.converge * (eye ? -1 : 1) : 0; // converge = 1/distancia (dioptrías)
  const l = (eye ? LENS.R : LENS.L) * z, r = (eye ? LENS.L : LENS.R) * z;
  cam.projectionMatrix.makePerspective((-l + shift) * near, (r + shift) * near, LENS.T * z * near, -LENS.B * z * near, near, far);
  cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert(); cam.near = near; cam.far = far;
}
/** Dirección (espacio de ojo) del punto de pantalla tocado; null si cae fuera de la lente. */
export function touchRay(px, py, w, h, vr) {
  const o = layout(w, h), X = (px - o.x) / o.h, Y = (py - o.y) / o.h, eye = X > LENS.aspect / 2 ? 1 : 0, sep = vr.lensSep / 1000 * 6;
  const dx = (X - ((eye ? LENS.aspect - LENS.cx : LENS.cx) + (eye ? sep : -sep))) / LENS.s, dy = -(Y - LENS.cy - vr.vShift / 100) / LENS.s, r = Math.hypot(dx, dy);
  const k = r > 1e-6 ? distort(r, vr.k) / r : 1, z = 1 / vr.zoom; return { eye, x: dx * k * z, y: dy * k * z };
}
