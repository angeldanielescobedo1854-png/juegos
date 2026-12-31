// Isla de mundo abierto: relieve, red de carreteras, cruces y consultas rápidas de posición (sin dependencias gráficas).
// Todo es función pura de las coordenadas, así que cada trozo del mapa puede generarse por separado y en cualquier orden.
import { clamp, lerp, smooth, noise, fbm, ridged, rng } from '../core/math.js';
export const SCEN = {
  montana: { name: 'Montaña', at: [-2300, -2500] }, bosque: { name: 'Bosque', at: [3300, -2500] }, ciudad: { name: 'Ciudad', at: [300, 3000] }, costa: { name: 'Costa', at: [6000, 2300] }, pueblo: { name: 'Pueblo', at: [-3900, 2300] },
};
export const DS = 2, HALF = 8320, SEA = 0, REACH = 100;
export const CITY = { x: 300, z: 3500, n: 7, b: 220, y: 9, r: 660 }; // cuadrícula de 7×7 cruces
const CELL = 32, GN = HALF * 2 / CELL, LAKES = [[-300, 500, 760], [3900, 350, 520], [-4700, -400, 480], [1500, -4300, 560], [-1900, 4300, 330]];
const NAMES = ['Valle Alto', 'Peñas Blancas', 'San Telmo', 'La Cumbre', 'Río Hondo', 'Las Hayas', 'Puerto Claro', 'El Mirador', 'Monte Real', 'Santa Inés', 'Los Pinos', 'Cala Brava', 'La Ensenada', 'Piedra Azul', 'El Robledal', 'Torre Vieja', 'Campo Largo', 'San Roque', 'Aguas Frías', 'Las Lomas', 'Punta Norte', 'El Encinar', 'Bahía Serena', 'Los Olivos', 'Villa del Lago', 'Alto del Viento', 'La Herradura', 'Pozo Hondo', 'Santa Marta', 'El Refugio', 'Cabo Sur', 'Los Cedros', 'Vega Verde', 'Montenegro', 'La Loma', 'San Andrés', 'Fuente Clara', 'Roca Alta', 'El Prado', 'Las Dunas', 'Arroyo Seco', 'La Cañada', 'Tres Picos', 'Playa Larga', 'El Molino', 'La Vega', 'Barranco', 'Los Álamos'];
/** Distancia (m) hacia tierra desde la orilla; negativa en el mar */
export const coast = (x, z) => { const r = Math.hypot(x, z) || 1; return 6900 + 750 * noise(x / r * 1.9 + 5, z / r * 1.9 + 8) + 260 * noise(x / 900 + 3, z / 900) + 60 * noise(x / 210, z / 210) - r; };
const cityD = (x, z) => Math.max(Math.abs(x - CITY.x), Math.abs(z - CITY.z)) - CITY.r;
const blob = (x, z, cx, cz, rx, rz) => smooth(1, .35, Math.hypot((x - cx) / rx, (z - cz) / rz));
export const mountain = (x, z) => { const w = 260 * noise(x / 1300 + 2, z / 1300); return Math.max(blob(x + w, z - w, -2300, -2900, 3700, 2900), .62 * blob(x + w, z + w, 4600, -3700, 2100, 1700), .4 * blob(x, z, -5200, 3700, 1500, 1300)); };
/** Densidad de bosque 0..1 */
export const woods = (x, z) => clamp(blob(x, z, 3400, -1900, 4200, 3300) * 1.15 + .75 * smooth(.02, .3, mountain(x, z)) + .8 * noise(x / 620 + 7, z / 620) + .05, .1, 1);
/** Pavimento urbano 0..1 (los parques son de césped) */
export const urban = (x, z) => { const d = cityD(x, z); if (d > 60) return 0; const a = Math.floor((x - CITY.x + CITY.r) / CITY.b), b = Math.floor((z - CITY.z + CITY.r) / CITY.b); if (park(a, b)) { const u = Math.abs(((x - CITY.x + CITY.r) / CITY.b) - a - .5), v = Math.abs(((z - CITY.z + CITY.r) / CITY.b) - b - .5); if (Math.max(u, v) * CITY.b < 96) return 0; } return smooth(60, 40, d); };
export const park = (a, b) => a === 2 && (b === 2 || b === 3) || a === 5 && b === 0;
/** Terreno natural sin carretera */
export function base(x, z) {
  const t = coast(x, z), cd = cityD(x, z); if (cd < 50) return CITY.y + .15; if (t < 0) return Math.max(-34, t * .10);
  const M = mountain(x, z), k = smooth(20, 900, t); let h = 24 + 44 * fbm(x / 620 + 3.1, z / 620 - 7.7, 3) * (.75 + M) + 15 * noise(x / 270 + 8, z / 270); h = h < 9 ? 9 - 4 * (1 - Math.exp((h - 9) / 4)) : h;
  if (M > .001) h += M * (80 + 330 * ridged(x / 1300 + 4, z / 1300 + 9, 5) * smooth(0, .8, M)); h = Math.min(t * .035, 5) + k * h + 2.4 * fbm(x / 40, z / 40, 2) * smooth(0, 120, t);
  for (const [a, b, r] of LAKES) { const d = Math.hypot(x - a, z - b) + 90 * noise(x / 260 + a, z / 260); if (d < r + 260) h = lerp(h, d < r ? -14 * smooth(r, r * .7, d) : (d - r) * .05, smooth(r + 260, r + 20, d)); }
  return cd < 520 ? lerp(CITY.y + .15, h, smooth(50, 520, cd)) : h;
}
function delaunay(P) { // Bowyer–Watson
  const n = P.length, Q = [...P, { x: -1e5, z: -1e5 }, { x: 1e5, z: -1e5 }, { x: 0, z: 1.5e5 }]; let T = [[n, n + 1, n + 2]];
  const inC = (t, p) => { const [a, b, c] = t.map(i => Q[i]), d = 2 * (a.x * (b.z - c.z) + b.x * (c.z - a.z) + c.x * (a.z - b.z)), A = a.x * a.x + a.z * a.z, B = b.x * b.x + b.z * b.z, C = c.x * c.x + c.z * c.z, ux = (A * (b.z - c.z) + B * (c.z - a.z) + C * (a.z - b.z)) / d, uz = (A * (c.x - b.x) + B * (a.x - c.x) + C * (b.x - a.x)) / d; return (p.x - ux) ** 2 + (p.z - uz) ** 2 < (a.x - ux) ** 2 + (a.z - uz) ** 2; };
  for (let i = 0; i < n; i++) { const bad = T.filter(t => inC(t, Q[i])), E = new Map(); for (const t of bad) for (let k = 0; k < 3; k++) { const a = t[k], b = t[(k + 1) % 3], q = Math.min(a, b) + '_' + Math.max(a, b); E.set(q, E.has(q) ? null : [a, b]); } T = T.filter(t => !bad.includes(t)); for (const e of E.values()) if (e) T.push([e[0], e[1], i]); }
  const S = new Map(); for (const t of T) for (let k = 0; k < 3; k++) { const a = Math.min(t[k], t[(k + 1) % 3]), b = Math.max(t[k], t[(k + 1) % 3]); if (b < n) S.set(a + '_' + b, [a, b]); } return [...S.values()];
}
export class Track {
  constructor() { this.ds = DS; this.net(); this.build(); this.grid(); this.spots(); }
  // ---------- red: nodos y enlaces ----------
  net() {
    const R = rng(20), N = this.nodes = [], E = this.edges = [], C = CITY, add = (x, z, o = {}) => (N.push({ id: N.length, x, z, arms: [], ...o }), N.length - 1), link = (a, b, o = {}) => { E.push({ id: E.length, a, b, h: 4.1, ...o }); return E.length - 1; };
    const cg = (i, j) => j * C.n + i; for (let j = 0; j < C.n; j++) for (let i = 0; i < C.n; i++) add(C.x - C.r + i * C.b, C.z - C.r + j * C.b, { city: true });
    for (let j = 0; j < C.n; j++) for (let i = 0; i < C.n; i++) { if (i < C.n - 1) link(cg(i, j), cg(i + 1, j), { h: 7.4, city: true, wide: true }); if (j < C.n - 1) link(cg(i, j), cg(i, j + 1), { h: 7.4, city: true, wide: true }); }
    const q = C.n - 1, gates = [[cg(1, 0), 0, -1], [cg(5, 0), 0, -1], [cg(0, 1), -1, 0], [cg(0, 5), -1, 0], [cg(q, 1), 1, 0], [cg(q, 5), 1, 0], [cg(3, q), 0, 1]]; for (const [g, x, z] of gates) N[g].gate = [x, z];
    // anillo costero
    const ring = []; for (let k = 0; k < 17; k++) { const a = (k + .15 * (R() - .5)) / 17 * Math.PI * 2; let r = 8000; while (coast(Math.cos(a) * r, Math.sin(a) * r) < 150) r -= 20; ring.push(add(Math.cos(a) * r, Math.sin(a) * r, { ring: k })); }
    // interior: malla irregular
    const G = 1720; for (let j = -4; j <= 4; j++) for (let i = -4; i <= 4; i++) { const x = (i + (j & 1) * .5) * G + (R() - .5) * 700, z = j * G * .88 + (R() - .5) * 600; if (coast(x, z) < 1150 || cityD(x, z) < 620 || LAKES.some(l => Math.hypot(x - l[0], z - l[1]) < l[2] + 170) || N.some(n => Math.hypot(n.x - x, n.z - z) < 950)) continue; add(x, z); }
    const pts = N.filter(n => !n.city || n.gate), D = delaunay(pts).map(([a, b]) => [pts[a].id, pts[b].id]).filter(([a, b]) => !(N[a].gate && N[b].gate)); let L = D.map(([a, b]) => ({ a, b, l: Math.hypot(N[a].x - N[b].x, N[a].z - N[b].z), ring: N[a].ring != null && N[b].ring != null })).filter(e => !e.ring || (Math.abs(N[e.a].ring - N[e.b].ring) % 15) === 1);
    const deg = i => L.filter(e => e.a === i || e.b === i).length, dir = (e, i) => { const o = N[e.a === i ? e.b : e.a], n = N[i]; return Math.atan2(o.z - n.z, o.x - n.x); }, dA = (a, b) => Math.abs(Math.atan2(Math.sin(a - b), Math.cos(a - b)));
    // cada puerta de la ciudad conserva un solo acceso, el más alineado
    for (const [g, x, z] of gates) { const m = L.filter(e => e.a === g || e.b === g).sort((p, r) => dA(dir(p, g), Math.atan2(z, x)) * 900 + p.l - dA(dir(r, g), Math.atan2(z, x)) * 900 - r.l); L = L.filter(e => !m.includes(e) || e === m[0]); }
    const conn = l => { const s = new Set([l[0].a]), st = [l[0].a]; while (st.length) { const i = st.pop(); for (const e of l) for (const [p, r] of [[e.a, e.b], [e.b, e.a]]) if (p === i && !s.has(r)) { s.add(r); st.push(r); } } return pts.filter(p => !p.gate || l.some(e => e.a === p.id || e.b === p.id)).every(p => p.gate || s.has(p.id)); };
    for (const e of [...L].sort((p, r) => r.l - p.l)) { if (e.ring || N[e.a].gate || N[e.b].gate) continue; const tight = [e.a, e.b].some(i => L.some(o => o !== e && (o.a === i || o.b === i) && dA(dir(e, i), dir(o, i)) < 1.0)), many = deg(e.a) > 4 || deg(e.b) > 4; if (!(tight || many || e.l > 2700 || R() < .16)) continue; if (deg(e.a) < 4 || deg(e.b) < 4) { if (!tight || Math.min(deg(e.a), deg(e.b)) < 3) continue; } const l = L.filter(o => o !== e); if (conn(l)) L = l; }
    for (const e of L) link(e.a, e.b, { ring: e.ring });
    // autopistas: caminos más cortos desde la ciudad
    const path = (from, to) => { const d = new Map([[from, 0]]), pr = new Map(), done = new Set(); for (; ;) { let i = -1, m = 1e9; for (const [k, v] of d) if (!done.has(k) && v < m) { m = v; i = k; } if (i < 0 || i === to) break; done.add(i); for (const e of E) { if (e.city) continue; const o = e.a === i ? e.b : e.b === i ? e.a : -1; if (o < 0) continue; const l = m + Math.hypot(N[i].x - N[o].x, N[i].z - N[o].z); if (l < (d.get(o) ?? 1e9)) { d.set(o, l); pr.set(o, e); } } } const r = []; for (let i = to; pr.has(i);) { const e = pr.get(i); r.push(e); i = e.a === i ? e.b : e.a; } return r; };
    const nn = (x, z) => N.filter(n => !n.city).sort((a, b) => Math.hypot(a.x - x, a.z - z) - Math.hypot(b.x - x, b.z - z))[0].id; for (const [g, x, z] of [[cg(5, 0), 3000, -600], [cg(0, 1), -4200, 1900]]) for (const e of path(g, nn(x, z))) { e.wide = true; e.h = 7.4; }
    // direcciones de salida separadas entre sí
    for (const e of E) for (const [i, end] of [[e.a, 0], [e.b, 1]]) { const n = N[i], o = N[end ? e.a : e.b]; n.arms.push({ e: e.id, end, a: n.gate && !e.city ? Math.atan2(n.gate[1], n.gate[0]) : Math.atan2(o.z - n.z, o.x - n.x), h: e.h, fix: n.city }); }
    let c = 0; for (const n of N) { const A = n.arms; A.sort((p, r) => p.a - r.a); if (A.length > 1 && !n.city) for (let q = 0; q < 60; q++) for (let k = 0; k < A.length; k++) { const p = A[k], r = A[(k + 1) % A.length], g = ((r.a - p.a) % 6.2831853 + 6.2831853) % 6.2831853 || 6.28, m = Math.min(1.25, 6.28 / A.length * .9); if (g < m) { p.a -= (m - g) / 2; r.a += (m - g) / 2; } } for (const a of A) { a.dx = Math.cos(a.a); a.dz = Math.sin(a.a); } A.sort((p, r) => Math.atan2(p.dz, p.dx) - Math.atan2(r.dz, r.dx)); n.h = Math.max(...A.map(a => a.h)); n.L = n.h > 5 ? 26 : 16; n.name = n.city ? 'Ciudad' : NAMES[c++ % NAMES.length]; n.town = !n.city && n.ring == null && mountain(n.x, n.z) < .3 || n.ring != null && n.ring % 3 === 0; }
  }
  // ---------- eje, rasante, puentes y túneles ----------
  build() {
    const N = this.nodes, R = rng(82), paths = []; let tot = 0;
    for (const n of N) n.y = n.city ? CITY.y : Math.max(5.5, (base(n.x, n.z) * 2 + base(n.x + 40, n.z) + base(n.x - 40, n.z) + base(n.x, n.z + 40) + base(n.x, n.z - 40)) / 6);
    for (const e of this.edges) {
      const A = N[e.a], B = N[e.b], da = A.arms.find(a => a.e === e.id && !a.end), db = B.arms.find(a => a.e === e.id && a.end), len = Math.hypot(B.x - A.x, B.z - A.z); let P;
      if (e.city) { const n = Math.round(len / DS); P = Array.from({ length: n + 1 }, (_, i) => [lerp(A.x, B.x, i / n), lerp(A.z, B.z, i / n)]); }
      else {
        const lead = 54, a1 = [A.x + da.dx * lead, A.z + da.dz * lead], b1 = [B.x + db.dx * lead, B.z + db.dz * lead], m = Math.max(1, Math.round(len / 330)), ux = (b1[0] - a1[0]), uz = (b1[1] - a1[1]), ul = Math.hypot(ux, uz), C = [[A.x, A.z], a1]; const mt = mountain((A.x + B.x) / 2, (A.z + B.z) / 2), amp = Math.min(.1 * len, 150) * (e.wide ? .45 : .8 + .7 * mt);
        for (let k = 1; k <= m; k++) { const f = k / (m + 1); let x = a1[0] + ux * f, z = a1[1] + uz * f; if (e.ring) { const t0 = Math.atan2(A.z, A.x); let dt = Math.atan2(B.z, B.x) - t0; dt = Math.atan2(Math.sin(dt), Math.cos(dt)); const t = t0 + dt * f; let r = 8000; while (coast(Math.cos(t) * r, Math.sin(t) * r) < 130) r -= 15; const w = Math.sin(f * Math.PI); x = lerp(x, Math.cos(t) * r, w); z = lerp(z, Math.sin(t) * r, w); } const o = amp * (k % 2 ? 1 : -1) * (.35 + .65 * R()) * (e.ring ? .45 : 1); C.push([x - uz / ul * o, z + ux / ul * o]); }
        C.push(b1, [B.x, B.z]); P = [C[0]]; const at = (k) => C[clamp(k, 0, C.length - 1)];
        for (let k = 0; k < C.length - 1; k++) { const p0 = at(k - 1), p1 = at(k), p2 = at(k + 1), p3 = at(k + 2), l = Math.hypot(p2[0] - p1[0], p2[1] - p1[1]), n = Math.ceil(l / 6); const T = (u, v, w) => { const a = Math.hypot(v[0] - u[0], v[1] - u[1]) || 1, b = Math.hypot(w[0] - v[0], w[1] - v[1]) || 1; return [0, 1].map(c => ((v[c] - u[c]) / a * b + (w[c] - v[c]) / b * a) / (a + b) * l); }; const t1 = k === 0 ? [p2[0] - p1[0], p2[1] - p1[1]] : k === C.length - 2 ? [p2[0] - p1[0], p2[1] - p1[1]] : k === 1 ? [da.dx * l, da.dz * l] : T(p0, p1, p2), t2 = k === 0 || k === C.length - 2 ? t1 : k === C.length - 3 ? [-db.dx * l, -db.dz * l] : T(p1, p2, p3); for (let i = 1; i <= n; i++) { const t = i / n, a = t * t, b = a * t; P.push([0, 1].map(c => (2 * b - 3 * a + 1) * p1[c] + (b - 2 * a + t) * t1[c] + (3 * a - 2 * b) * p2[c] + (b - a) * t2[c])); } }
        const lim = e.wide ? 1 / 170 : 1 / 62, M = P.length; { // relajación: abre las curvas demasiado cerradas
          let X = Float64Array.from(P, p => p[0]), Z = Float64Array.from(P, p => p[1]), X2 = X.slice(), Z2 = Z.slice(); const K = new Float64Array(M); for (let q = 0; q < 400; q++) { let mx = 0; for (let j = 6; j < M - 6; j++) { const x1 = X[j] - X[j - 1], z1 = Z[j] - Z[j - 1], x2 = X[j + 1] - X[j], z2 = Z[j + 1] - Z[j], l = Math.sqrt(x1 * x1 + z1 * z1) || 1, l2 = Math.sqrt(x2 * x2 + z2 * z2) || 1; K[j] = Math.abs(x1 * z2 - z1 * x2) / (l * l2 * (l + l2) / 2); } for (let i = 9; i < M - 9; i++) { const kk = Math.max(K[i - 2], K[i - 1], K[i], K[i + 1], K[i + 2]); if (kk > mx) mx = kk; if (kk > lim) { X2[i] = X[i] * .4 + (X[i - 1] + X[i + 1]) * .3; Z2[i] = Z[i] * .4 + (Z[i - 1] + Z[i + 1]) * .3; } else { X2[i] = X[i]; Z2[i] = Z[i]; } } [X, X2] = [X2, X]; [Z, Z2] = [Z2, Z]; if (mx < lim) break; } for (let i = 0; i < M; i++) P[i] = [X[i], Z[i]];
        }
        for (let q = 0; q < 6; q++) { const O = P.map(p => [...p]); for (let i = 9; i < M - 9; i++) P[i] = [0, 1].map(c => O[i][c] * .5 + (O[i - 1][c] + O[i + 1][c]) * .25); }
        const S = [0]; for (let i = 1; i < M; i++) S.push(S[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1])); const n = Math.round(S[M - 1] / DS), Z = []; for (let i = 0, j = 0; i <= n; i++) { const s = i / n * S[M - 1]; while (j < M - 2 && S[j + 1] < s) j++; const f = (s - S[j]) / (S[j + 1] - S[j]); Z.push([lerp(P[j][0], P[j + 1][0], f), lerp(P[j][1], P[j + 1][1], f)]); } P = Z;
      }
      e.i0 = tot; e.n = P.length; e.i1 = tot + P.length - 1; e.len = (P.length - 1) * DS; tot += P.length; paths.push(P);
    }
    // alturas de los cruces compatibles con la pendiente máxima
    const g = .078; for (let q = 0; q < 80; q++) for (const e of this.edges) { if (e.city) continue; const A = N[e.a], B = N[e.b], m = g * .8 * (e.len - 200), d = B.y - A.y, x = Math.abs(d) - m; if (x > 0) { const s = Math.sign(d) * x; if (A.city) B.y -= s; else if (B.city) A.y += s; else { A.y += s / 2; B.y -= s / 2; } } }
    const n = this.n = tot; this.len = n * DS; const A = () => new Float32Array(n), T = Object.assign(this, { x: A(), y: A(), z: A(), tx: A(), tz: A(), ty: A(), k: A(), bank: A(), bl: A(), br: A(), tuB: A(), brB: A(), tsd: A().fill(-60), tun: new Uint8Array(n), bri: new Uint8Array(n), ei: new Uint16Array(n) });
    this.edges.forEach((e, q) => {
      const P = paths[q], { i0, i1 } = e, m = e.n, ya = N[e.a].y, yb = N[e.b].y; for (let i = 0; i < m; i++) { T.x[i0 + i] = P[i][0]; T.z[i0 + i] = P[i][1]; T.ei[i0 + i] = q; } const c = i => clamp(i, i0, i1);
      for (let i = i0; i <= i1; i++) { const a = c(i - 1), b = c(i + 1), dx = T.x[b] - T.x[a], dz = T.z[b] - T.z[a], l = Math.hypot(dx, dz); T.tx[i] = dx / l; T.tz[i] = dz / l; } for (let i = i0; i <= i1; i++) { const a = c(i - 3), b = c(i + 3); T.k[i] = (T.tx[a] * T.tz[b] - T.tz[a] * T.tx[b]) / ((b - a) * DS); }
      if (e.city) { for (let i = i0; i <= i1; i++) T.y[i] = CITY.y; return; }
      const nat = new Float32Array(m); for (let i = 0; i < m; i += 2) nat[i] = base(P[i][0], P[i][1]); for (let i = 1; i < m; i += 2) nat[i] = i + 1 < m ? (nat[i - 1] + nat[i + 1]) / 2 : nat[i - 1];
      const box = (v, r) => { const o = new Float32Array(m), w = i => v[clamp(i, 0, m - 1)]; let s = 0; for (let i = -r; i <= r; i++) s += w(i); for (let i = 0; i < m; i++) { o[i] = s / (2 * r + 1); s += w(i + r + 1) - w(i - r); } return o; };
      let y = box(box(nat.map(v => Math.max(v, 5.5)), 40), 40); const up = y.slice(), dn = y.slice(), st = g * DS; for (let i = 1; i < m; i++) { up[i] = Math.min(up[i], up[i - 1] + st); dn[i] = Math.max(dn[i], dn[i - 1] - st); } for (let i = m - 2; i >= 0; i--) { up[i] = Math.min(up[i], up[i + 1] + st); dn[i] = Math.max(dn[i], dn[i + 1] - st); }
      for (let i = 0; i < m; i++) { const a = g * Math.max(0, i * DS - 85), b = g * Math.max(0, (m - 1 - i) * DS - 85); y[i] = clamp((up[i] + dn[i]) / 2, Math.max(ya - a, yb - b), Math.min(ya + a, yb + b)); } y = box(box(y, 22), 22);
      for (let i = 0; i < m; i++) { const s = i * DS, r = (m - 1 - i) * DS; y[i] = lerp(ya, y[i], smooth(34, 130, s)); y[i] = lerp(yb, y[i], smooth(34, 130, r)); T.y[i0 + i] = y[i]; } const kk = box(T.k.slice(i0, i1 + 1), 12), ef = i => smooth(30, 90, Math.min(i, m - 1 - i) * DS);
      for (let i = 0; i < m; i++) { T.ty[i0 + i] = (y[Math.min(m - 1, i + 1)] - y[Math.max(0, i - 1)]) / (2 * DS); T.bank[i0 + i] = clamp(-kk[i] * 5, -.07, .07) * ef(i); }
      // tramos sobre el vacío o bajo la montaña
      const runs = (f, gap, min) => { const o = []; for (let i = 45; i < m - 45; i++) if (f(i)) { const l = o[o.length - 1]; if (l && i - l[1] < gap) l[1] = i; else o.push([i, i]); } return o.filter(r => r[1] - r[0] > min); };
      const br = runs(i => y[i] - nat[i] > (nat[i] < 1 ? 3.2 : 13), 18, 10).map(r => [Math.max(46, r[0] - 6), Math.min(m - 46, r[1] + 6)]), tu = runs(i => nat[i] - y[i] > 25, 25, 34).filter(r => !br.some(b => b[0] < r[1] + 30 && b[1] > r[0] - 30)); e.br = br.map(r => r.map(i => i + i0)); e.tu = tu.map(r => r.map(i => i + i0));
      const bump = (Q, i, pad) => { let v = 0; for (const [a, b] of Q) { const d = Math.abs(i - (a + b) / 2), hw = (b - a) / 2; v = Math.max(v, smooth(hw + pad, hw - pad * .2, d)); } return v; };
      if (br.length || tu.length) for (let i = 0; i < m; i++) { T.brB[i0 + i] = bump(br, i, 12); T.tuB[i0 + i] = bump(tu, i, 22); for (const [a, b] of br) if (i >= a && i <= b) T.bri[i0 + i] = 1; for (const [a, b] of tu) { if (i >= a && i <= b) T.tun[i0 + i] = 1; T.tsd[i0 + i] = Math.max(T.tsd[i0 + i], Math.min(i - a, b - i) * DS); } }
      // vallas: precipicio, agua, exterior de curva, puente y túnel
      const w = e.h + 1.25; for (const [sg, B] of [[-1, T.bl], [1, T.br]]) { for (let i = 24; i < m - 24; i += 8) { const x = P[i][0] - T.tz[i0 + i] * 34 * sg, z = P[i][1] + T.tx[i0 + i] * 34 * sg; if (y[i] - base(x, z) > 7 || kk[i] * sg < -.0062) for (let q = Math.max(20, i - 9); q <= Math.min(m - 21, i + 9); q++) B[i0 + q] = w; } for (let i = i0; i <= i1; i++) if (T.tun[i] || T.bri[i]) B[i] = e.h + .55; }
    });
  }
  // ---------- índice espacial ----------
  grid() {
    const L = Array(GN * GN), r = Math.ceil(REACH / CELL) + 1; for (const e of this.edges) { const M = new Map(); for (let i = e.i0; i <= e.i1; i += 8) { const cx = Math.floor((this.x[i] + HALF) / CELL), cz = Math.floor((this.z[i] + HALF) / CELL); for (let a = -r; a <= r; a++) for (let b = -r; b <= r; b++) { const q = (cz + b) * GN + cx + a, dx = (cx + a + .5) * CELL - HALF - this.x[i], dz = (cz + b + .5) * CELL - HALF - this.z[i], d = dx * dx + dz * dz; if (d > (REACH + 32) ** 2) continue; const o = M.get(q); if (!o) M.set(q, [i, d]); else if (d < o[1]) { o[0] = i; o[1] = d; } } } for (const [q, o] of M) (L[q] ||= []).push(o[0]); }
    this.gh = new Int32Array(GN * GN + 1); let c = 0; for (let i = 0; i < L.length; i++) { this.gh[i] = c; if (L[i]) c += L[i].length; } this.gh[L.length] = c; this.gc = new Int32Array(c); for (let i = 0, k = 0; i < L.length; i++) if (L[i]) for (const v of L[i]) this.gc[k++] = v;
    this.ng = new Map(); this.nodes.forEach(n => { const a = Math.floor(n.x / 128), b = Math.floor(n.z / 128); for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) { const k = (a + i) * 1000 + b + j; (this.ng.get(k) || this.ng.set(k, []).get(k)).push(n); } }); this.c = Array.from({ length: 16 }, () => ({ i: -1, f: 0, lat: 0, d: 0, h: 0 })); this.cn = 0;
  }
  /** Carreteras a menos de REACH de un punto (una entrada por enlace), en this.c[0..cn). Devuelve la más cercana. */
  cand(x, z) {
    this.cn = 0; const a = Math.floor((x + HALF) / CELL), b = Math.floor((z + HALF) / CELL); if (a < 0 || b < 0 || a >= GN || b >= GN) return null; const X = this.x, Z = this.z; let best = null;
    for (let q = this.gh[b * GN + a], e1 = this.gh[b * GN + a + 1]; q < e1 && this.cn < 16; q++) {
      const s = this.gc[q], e = this.edges[this.ei[s]], lo = e.i0, hi = e.i1; let bi = s, bd = 1e18; for (let k = Math.max(lo, s - 16), m = Math.min(hi, s + 16); k <= m; k += 4) { const dx = x - X[k], dz = z - Z[k], d = dx * dx + dz * dz; if (d < bd) { bd = d; bi = k; } }
      for (let st = 2; st; st >>= 1) for (const k of [bi - st, bi + st]) if (k >= lo && k <= hi) { const dx = x - X[k], dz = z - Z[k], d = dx * dx + dz * dz; if (d < bd) { bd = d; bi = k; } }
      let f = ((x - X[bi]) * this.tx[bi] + (z - Z[bi]) * this.tz[bi]) / DS; if (f < 0 && bi > lo) { bi--; f += 1; } if (bi >= hi) { bi = hi - 1; f += 1; } f = clamp(f, 0, 1); const n = bi + 1, cx = lerp(X[bi], X[n], f), cz = lerp(Z[bi], Z[n], f), tx = lerp(this.tx[bi], this.tx[n], f), tz = lerp(this.tz[bi], this.tz[n], f), o = this.c[this.cn], d = Math.hypot(x - cx, z - cz); if (d > REACH) continue;
      this.cn++; o.i = bi; o.f = f; o.lat = -(x - cx) * tz + (z - cz) * tx; if (Math.abs(o.lat) < d - .01) o.lat = (o.lat < 0 ? -1 : 1) * d; o.d = d; o.h = e.h; if (!best || d < best.d) best = o;
    } return best;
  }
  /** Punto de carretera más cercano: escribe {i, f, s, lat, d, h, e} en o. lat>0 = derecha del sentido de avance. */
  near(x, z, o) { const b = this.cand(x, z); if (!b) { o.i = -1; o.d = o.lat = 1e9; o.s = o.f = 0; o.h = 4.1; return false; } o.i = b.i; o.f = b.f; o.lat = b.lat; o.d = b.d; o.h = b.h; o.s = (b.i + b.f) * DS; o.e = this.ei[b.i]; return true; }
  /** Cruce a menos de r metros */
  node(x, z, r = 60) { const l = this.ng.get(Math.floor(x / 128) * 1000 + Math.floor(z / 128)); if (l) for (const n of l) { const dx = x - n.x, dz = z - n.z; if (dx * dx + dz * dz < r * r) return n; } return null; }
  /** Distancia al borde del asfalto de un cruce (negativa dentro): unión suave de sus brazos */
  jd(n, x, z) { const dx = x - n.x, dz = z - n.z, r = Math.hypot(dx, dz); if (r < .5) return -n.h; let q = 0; for (const a of n.arms) { const u = dx * a.dx + dz * a.dz, l = u > 0 ? Math.max(Math.abs(dz * a.dx - dx * a.dz), .01) : r - 4 * u; q += (a.h / l) ** 2; } return n.h * (1 / Math.sqrt(q) - 1); }
  /** ¿Está sobre el asfalto de un cruce? */
  paved(x, z) { const n = this.node(x, z, 27); if (!n) return null; const r2 = (x - n.x) ** 2 + (z - n.z) ** 2; return r2 < (n.L + 1) ** 2 && this.jd(n, x, z) <= 0 ? n : null; }
  at(a, i, f) { return lerp(a[i], a[i + 1], f); }
  roadY(i, f, lat) { return lerp(this.y[i], this.y[i + 1], f) + lerp(this.bank[i], this.bank[i + 1], f) * lat; }
  /** Altura del terreno con los cortes de todas las carreteras cercanas. */
  height(x, z, o = _o) {
    const b = this.cand(x, z), nat = base(x, z); if (!b) { o.i = -1; o.d = o.lat = 1e9; return nat; } o.i = b.i; o.f = b.f; o.lat = b.lat; o.d = b.d; o.h = b.h; o.s = (b.i + b.f) * DS; o.e = this.ei[b.i];
    const nd = this.node(x, z), nr = nd ? Math.hypot(x - nd.x, z - nd.z) : 99, jd = nd ? this.jd(nd, x, z) : 0; if (nd && jd <= 0 && nr <= nd.L + 1) return nd.y; if (b.d <= b.h && !(this.bri[b.i] || this.tun[b.i])) return this.roadY(b.i, b.f, b.lat);
    let sw = 0, sy = 0; for (let q = 0; q < this.cn; q++) {
      const c = this.c[q], h = c.h, i = c.i, city = this.edges[this.ei[i]].city, sg = c.lat < 0 ? -1 : 1, y = this.roadY(i, c.f, sg * Math.min(h, c.d)); let dl = c.d - h; if (nd) dl = lerp(Math.max(0, jd), dl, smooth(34, 58, nr)); const fall = smooth(REACH - 4, 50, c.d), tu = this.tuB[i], br = this.brB[i], ts = this.tsd[i]; let n = nat;
      if (tu > 0) n = Math.max(n, lerp(n, y + 34 + 8 * noise(x / 30, z / 30), tu * fall)); if (ts > -24) n = Math.min(n, y + 12.2 + Math.max(0, ts) * .9 + Math.max(0, c.d - h - 8) * 1.2); if (br > 0) n = Math.min(n, lerp(n, y - 9 - 3 * noise(x / 25, z / 25), br * fall));
      const cut = Math.max(this.tun[i], smooth(.55, 1, br)), W = Math.max(smooth(h + (city ? 20 : 2.5), h + 58, c.d), ts > -24 ? smooth(h + 5, h + 17, c.d) * smooth(-24, -3, ts) : 0), bs = city ? y + (dl < .06 ? .07 : .15) : y - .10 * smooth(0, 1, dl) - .28 * smooth(1.6, 4, dl) * smooth(7.5, 4.5, dl), v = lerp(lerp(bs, n, W), n, cut);
      const w = smooth(REACH, 60, c.d) / (Math.max(0, dl === c.d - h ? dl : Math.max(0, c.d - h)) + .3) ** 3 + 1e-9; sw += w; sy += w * v;
    } return sy / sw;
  }
  /** Posición y rumbo en la carretera: s = metros globales, sin salirse del enlace al que pertenece */
  pose(s, lat, o, ed = this.edges[this.ei[clamp(Math.floor(s / DS), 0, this.n - 1)]]) { const q = clamp(s / DS, ed.i0, ed.i1 - .001), i = Math.floor(q), f = q - i, n = i + 1; o.i = i; o.e = ed.id; o.h = ed.h; o.tx = lerp(this.tx[i], this.tx[n], f); o.tz = lerp(this.tz[i], this.tz[n], f); o.x = lerp(this.x[i], this.x[n], f) - o.tz * lat; o.z = lerp(this.z[i], this.z[n], f) + o.tx * lat; o.y = this.roadY(i, f, lat); o.ty = this.at(this.ty, i, f); o.bank = this.at(this.bank, i, f); o.k = this.at(this.k, i, f); return o; }
  /** Desplazamiento lateral del carril k (0 interior) para el sentido dir */
  lane(e, dir, k = 0) { const h = this.edges[e].h; return dir * h * (h > 5 ? (k ? .75 : .27) : .5); }
  /** Muestra de carretera más cercana a cualquier distancia, lejos de cruces, puentes y túneles */
  nearest(x, z, f) { let b = -1, bd = 1e18; for (const e of this.edges) { if (f && !f(e)) continue; const m = Math.min(24, e.n >> 2); for (let i = e.i0 + m; i <= e.i1 - m; i += 8) { if (this.tun[i] || this.bri[i]) continue; const d = (this.x[i] - x) ** 2 + (this.z[i] - z) ** 2; if (d < bd) { bd = d; b = i; } } } return b * DS; }
  spots() { this.start = {}; for (const k in SCEN) this.start[k] = this.nearest(...SCEN[k].at, k === 'ciudad' ? e => e.city : k === 'costa' ? e => e.ring : e => !e.city); this.start.ciudad = (this.edges[this.ei[this.start.ciudad / DS]].i0 + 20) * DS; }
}
const _o = { i: -1, f: 0, s: 0, lat: 0, d: 0 };
