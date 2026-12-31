// Trazado del circuito, consultas rápidas de posición y modelo del terreno (sin dependencias gráficas).
import { clamp, lerp, smooth, noise, fbm, ridged } from '../core/math.js';
export const SCEN = {
  montana: { name: 'Paso de montaña', seed: 11, R: 640, h: [[2, .2, .6], [3, .15, 2.1], [5, .05, .4], [7, .05, 1.2], [11, .02, 2.2]], half: 4.1, lanes: 1, tunnel: [[.17, .245]], bridge: [[.50, .555]], relief: 1, fir: 1 },
  bosque: { name: 'Bosque de niebla', seed: 29, R: 560, h: [[2, .17, 2.4], [3, .13, .3], [4, .08, 1.9], [7, .045, .2], [13, .012, 1]], half: 3.9, lanes: 1, tunnel: [], bridge: [[.62, .652]], relief: .4, fir: 1.8 },
  ciudad: { name: 'Ciudad nocturna', seed: 5, R: 470, h: [[2, .2, .2], [3, .12, 1.4], [5, .03, .8]], half: 7.4, lanes: 2, tunnel: [[.40, .455]], bridge: [], relief: 0, city: true, fir: 0 },
};
const DS = 2, CELL = 20, REACH = 118;
export class Track {
  constructor(id) {
    const c = this.c = SCEN[id]; this.id = id; this.half = c.half; this.city = !!c.city; const M = 4096, px = [], pz = [];
    for (let i = 0; i < M; i++) { const t = i / M * Math.PI * 2; let k = 1; for (const [n, a, p] of c.h) k += a * Math.sin(n * t + p); px.push(Math.cos(t) * c.R * k); pz.push(Math.sin(t) * c.R * k); }
    const L = [0]; for (let i = 1; i <= M; i++) L.push(L[i - 1] + Math.hypot(px[i % M] - px[i - 1], pz[i % M] - pz[i - 1]));
    const N = this.n = Math.floor(L[M] / DS / 4) * 4; this.len = L[M]; this.ds = this.len / N; const A = () => new Float32Array(N);
    Object.assign(this, { x: A(), y: A(), z: A(), tx: A(), tz: A(), ty: A(), k: A(), bank: A(), bl: A(), br: A(), tun: A(), bri: A() });
    for (let i = 0, j = 0; i < N; i++) { const s = i * this.ds; while (L[j + 1] < s) j++; const f = (s - L[j]) / (L[j + 1] - L[j]); this.x[i] = lerp(px[j], px[(j + 1) % M], f); this.z[i] = lerp(pz[j], pz[(j + 1) % M], f); }
    const w = i => (i + N) % N; this.w = w;
    for (let i = 0; i < N; i++) { const a = w(i - 1), b = w(i + 1), dx = this.x[b] - this.x[a], dz = this.z[b] - this.z[a], l = Math.hypot(dx, dz); this.tx[i] = dx / l; this.tz[i] = dz / l; }
    for (let i = 0; i < N; i++) { const a = w(i - 3), b = w(i + 3); this.k[i] = (this.tx[a] * this.tz[b] - this.tz[a] * this.tx[b]) / (6 * this.ds); } // >0 gira a la derecha
    // rasante: relieve natural suavizado
    let y = A(); for (let i = 0; i < N; i++) y[i] = this.base(this.x[i], this.z[i]);
    const box = (v, r) => { const o = A(); let s = 0; for (let i = -r; i <= r; i++) s += v[w(i)]; for (let i = 0; i < N; i++) { o[i] = s / (2 * r + 1); s += v[w(i + r + 1)] - v[w(i - r)]; } return o; };
    if (!this.city) for (let q = 0; q < 4; q++) y = box(y, 48); else y.fill(0); if (!this.city) { let g = 0, m = 0; for (let i = 0; i < N; i++) { g = Math.max(g, Math.abs(y[w(i + 1)] - y[i]) / this.ds); m += y[i] / N; } const f = Math.min(1, .095 / g); for (let i = 0; i < N; i++) y[i] = m + (y[i] - m) * f; } this.y = y; const kk = box(this.k, 12);
    for (let i = 0; i < N; i++) { this.ty[i] = (y[w(i + 1)] - y[w(i - 1)]) / (2 * this.ds); this.bank[i] = this.city ? 0 : clamp(-kk[i] * 5, -.07, .07); }
    this.tunR = c.tunnel.map(r => r.map(q => Math.round(q * N))); this.briR = c.bridge.map(r => r.map(q => Math.round(q * N)));
    const mark = (R, arr) => { for (const [a, b] of R) for (let i = a; i <= b; i++) arr[w(i)] = 1; }; mark(this.tunR, this.tun); mark(this.briR, this.bri);
    this.grid(); this.barriers(kk);
  }
  /** Terreno natural sin carretera */
  base(x, z) {
    const c = this.c, s = c.seed * 17.3; if (c.city) return 0; const r = Math.hypot(x, z);
    let h = 46 * fbm(x / 520 + s, z / 520 - s, 4) * (.6 + c.relief) + 20 * noise(x / 260 + s, z / 260);
    const out = smooth(c.R * 1.25, c.R * 2.6, r), inn = smooth(c.R * .72, c.R * .1, r);
    return h + c.relief * (out * 380 * ridged(x / 640 + s, z / 640, 5) + inn * 150 * ridged(x / 330, z / 330 + s, 4)) + 3 * fbm(x / 40, z / 40, 2);
  }
  bump(R, i, pad) { const N = this.n; let m = 0; for (const [a, b] of R) { const mid = (a + b) / 2, hw = (b - a) / 2; let d = Math.abs(i - mid); d = Math.min(d, N - d); m = Math.max(m, smooth(hw + pad, hw - pad * .2, d)); } return m; }
  grid() {
    let m = 0; for (let i = 0; i < this.n; i++) m = Math.max(m, Math.abs(this.x[i]), Math.abs(this.z[i])); this.g0 = -(m + 140); this.gn = Math.ceil((m + 140) * 2 / CELL);
    const G = this.gi = new Int16Array(this.gn * this.gn).fill(-1), D = new Float32Array(G.length).fill(1e9), r = Math.ceil(REACH / CELL) + 1;
    for (let i = 0; i < this.n; i += 3) { const cx = Math.floor((this.x[i] - this.g0) / CELL), cz = Math.floor((this.z[i] - this.g0) / CELL); for (let a = -r; a <= r; a++) for (let b = -r; b <= r; b++) { const X = cx + a, Z = cz + b; if (X < 0 || Z < 0 || X >= this.gn || Z >= this.gn) continue; const dx = this.g0 + (X + .5) * CELL - this.x[i], dz = this.g0 + (Z + .5) * CELL - this.z[i], d = dx * dx + dz * dz, q = Z * this.gn + X; if (d < D[q]) { D[q] = d; G[q] = i; } } }
  }
  /** Punto del circuito más cercano: escribe {i, f, s, lat, d} en o. lat>0 = derecha del sentido de marcha. */
  near(x, z, o, hint = -1) {
    const N = this.n, w = this.w; let i = hint, R = 7;
    if (i < 0) { const a = Math.floor((x - this.g0) / CELL), b = Math.floor((z - this.g0) / CELL); i = a < 0 || b < 0 || a >= this.gn || b >= this.gn ? -1 : this.gi[b * this.gn + a]; R = 14; if (i < 0) { o.i = -1; o.d = 1e9; o.lat = 1e9; o.s = 0; o.f = 0; return false; } }
    let bi = i, bd = 1e18; for (let q = -R; q <= R; q++) { const j = w(i + q), dx = x - this.x[j], dz = z - this.z[j], d = dx * dx + dz * dz; if (d < bd) { bd = d; bi = j; } }
    if (hint >= 0 && bd > 900) return this.near(x, z, o, -1);
    let f = ((x - this.x[bi]) * this.tx[bi] + (z - this.z[bi]) * this.tz[bi]) / this.ds; if (f < 0) { bi = w(bi - 1); f += 1; } f = clamp(f, 0, 1); const n = w(bi + 1);
    const cx = lerp(this.x[bi], this.x[n], f), cz = lerp(this.z[bi], this.z[n], f), tx = lerp(this.tx[bi], this.tx[n], f), tz = lerp(this.tz[bi], this.tz[n], f);
    o.i = bi; o.f = f; o.s = (bi + f) * this.ds; o.lat = -(x - cx) * tz + (z - cz) * tx; o.d = Math.hypot(x - cx, z - cz); return true;
  }
  at(a, i, f) { return lerp(a[i], a[(i + 1) % this.n], f); }
  roadY(i, f, lat) { return this.at(this.y, i, f) + this.at(this.bank, i, f) * lat; }
  /** Altura del terreno con el corte de la carretera. */
  height(x, z, o = _o, hint = -1, known = false) {
    if (!known) this.near(x, z, o, hint); if (this.city) { const d = Math.abs(o.lat); return o.i < 0 ? .12 : d <= this.half ? 0 : d < this.half + .06 ? .07 : .15; }
    const nat = this.base(x, z); if (o.i < 0 || o.d > REACH) return nat; const d = Math.abs(o.lat), sg = Math.sign(o.lat), h = this.half;
    if (d <= h && !(this.bri[o.i] || this.tun[o.i])) return this.roadY(o.i, o.f, o.lat);
    const y = this.roadY(o.i, o.f, sg * h), fall = smooth(REACH - 4, 50, o.d); let n = nat; const tu = this.tunR.length ? this.bump(this.tunR, o.i, 22) : 0, br = this.briR.length ? this.bump(this.briR, o.i, 12) : 0;
    if (tu > 0) n = Math.max(n, lerp(n, y + 34 + 8 * noise(x / 30, z / 30), tu * fall)); if (br > 0) n = Math.min(n, lerp(n, y - 30 - 6 * noise(x / 25, z / 25), br * fall));
    const cut = Math.max(this.tun[o.i], smooth(.55, 1, br)), W = smooth(h + 2.5, h + 58, o.d), base = y - .10 * smooth(h, h + 1, d) - .28 * smooth(h + 1.6, h + 4, d) * smooth(h + 7.5, h + 4.5, d);
    return lerp(lerp(base, n, W), n, cut);
  }
  barriers(kk) { // valla: precipicio, exterior de curva, puente y túnel
    const N = this.n, h = this.half; if (this.city) { this.bl.fill(h + 4.6); this.br.fill(h + 4.6); for (let i = 0; i < N; i++) if (this.tun[i]) this.bl[i] = this.br[i] = h + 1; return; }
    const need = (sg) => { const a = new Uint8Array(N); for (let i = 0; i < N; i += 2) { const q = 16 * sg, x = this.x[i] - this.tz[i] * q, z = this.z[i] + this.tx[i] * q, H = this.height(x, z); const drop = this.y[i] - H > 2.2, curve = kk[i] * sg < -.0055; if (drop || curve) for (let q = -9; q <= 9; q++) a[this.w(i + q)] = 1; } return a; };
    const L = need(-1), R = need(1); for (let i = 0; i < N; i++) { const s = this.tun[i] || this.bri[i]; this.bl[i] = s ? h + .55 : L[i] ? h + 1.25 : 0; this.br[i] = s ? h + .55 : R[i] ? h + 1.25 : 0; }
  }
  pose(s, lat, o) { s = ((s % this.len) + this.len) % this.len; const q = s / this.ds, i = Math.floor(q) % this.n, f = q - Math.floor(q), n = (i + 1) % this.n; o.i = i; o.tx = lerp(this.tx[i], this.tx[n], f); o.tz = lerp(this.tz[i], this.tz[n], f); o.x = lerp(this.x[i], this.x[n], f) - o.tz * lat; o.z = lerp(this.z[i], this.z[n], f) + o.tx * lat; o.y = this.roadY(i, f, lat); o.ty = this.at(this.ty, i, f); o.bank = this.at(this.bank, i, f); o.k = this.at(this.k, i, f); return o; }
}
const _o = { i: -1, f: 0, s: 0, lat: 0, d: 0 };
