// Estado de daños del vehículo. La carrocería es un perímetro de nodos que guardan su desplazamiento plástico;
// todo lo demás (paneles, cristales, mecánica) se deduce de cuánto cedió la estructura cerca de cada componente.
import { clamp, smooth } from '../core/math.js';
export const NF = 11, NS = 21, NN = NF * 2 + NS * 2, FR = 0, RE = NF, LE = NF * 2, RI = NF * 2 + NS;
/** Paneles que pueden aflojarse o soltarse: índice = identificador en la malla */
export const PANELS = [null, { id: 'defD', name: 'Defensa delantera', m: 9 }, { id: 'defT', name: 'Defensa trasera', m: 9 }, { id: 'cofre', name: 'Cofre', m: 12 }, { id: 'cajuela', name: 'Cajuela', m: 11 }, { id: 'puertaI', name: 'Puerta izquierda', m: 24 }, { id: 'puertaD', name: 'Puerta derecha', m: 24 }, { id: 'espI', name: 'Retrovisor izquierdo', m: 1.3 }, { id: 'espD', name: 'Retrovisor derecho', m: 1.3 }];
const f4 = () => [0, 0, 0, 0];
export class Damage {
  constructor(sp) {
    this.sp = sp; const [bx, , bz] = sp.box; this.bx = bx; this.bz = bz; const N = () => new Float32Array(NN); Object.assign(this, { x: N(), z: N(), nx: N(), nz: N(), A: N(), B: N(), cm: N(), ux: N(), uz: N(), top: N(), ia: new Int8Array(NN), ib: new Int8Array(NN) });
    const K = NF * 2 / (NF * 2); for (let f = 0; f < 4; f++) { const n = f < 2 ? NF : NS, o = [FR, RE, LE, RI][f], s = f % 2 ? 1 : -1; for (let q = 0; q < n; q++) { const i = o + q, t = q / (n - 1) * 2 - 1, a = Math.abs(t); if (f < 2) { this.x[i] = t * (bx - .16 * a ** 8); this.z[i] = s * (bz - .28 * a ** 4); this.nz[i] = s; this.A[i] = (f ? 12500 : 14000) * K; this.B[i] = f ? 62000 : 70000; this.cm[i] = f ? .66 : .74; } else { this.z[i] = t * (bz - .28 * a ** 12); this.x[i] = s * (bx - .16 * a ** 6); this.nx[i] = s; const pil = Math.abs(a - .55) < .12 ? 1.6 : 1; this.A[i] = 9500 * pil; this.B[i] = 95000 * pil; this.cm[i] = a > .7 ? .5 : .36; } this.ia[i] = q ? i - 1 : i; this.ib[i] = q < n - 1 ? i + 1 : i; } }
    // las esquinas son el mismo punto físico visto desde dos caras
    this.twin = [[FR, LE], [FR + NF - 1, RI], [RE, LE + NS - 1], [RE + NF - 1, RI + NS - 1]]; this.reset();
  }
  reset() {
    for (const k of ['ux', 'uz', 'top']) this[k].fill(0); this.roof = f4(); this.E = 0; this.susp = f4(); this.sh = f4(); this.toe = f4(); this.camb = f4(); this.air = [1, 1, 1, 1]; this.leak = f4(); this.cool = 0; this.liq = 1; this.temp = 90; this.eng = 0; this.eh = 0; this.elec = 0; this.dead = false; this.flick = 1; this.mis = 1; this.glass = { f: 0, t: 0, i: 0, d: 0 }; this.lum = f4(); this.mir = [0, 0]; this.loose = new Float32Array(9); this.off = new Uint8Array(9); this.peak = 0; this.ev = []; this.dirty = true; this.rev = (this.rev || 0) + 1; this.count = 0; this.t = 0; this.any = false;
  }
  /** Fuerza (N) a la que cede el nodo: rigidez creciente con el aplastamiento y tensión de los paneles vecinos */
  yield(i) { const u = Math.hypot(this.ux[i], this.uz[i]), a = this.ia[i], b = this.ib[i], nb = (Math.hypot(this.ux[a], this.uz[a]) + Math.hypot(this.ux[b], this.uz[b])) / 2; return this.A[i] + this.B[i] * u + Math.max(0, u - nb) * 3.2e5 + Math.max(0, u - this.cm[i]) * 3e6; }
  /** Aplastamiento plástico dp (m) en la dirección local (dx,dz), con contacto hasta la altura top */
  crush(i, dp, dx, dz, F, top) {
    const lim = this.cm[i] * 1.12, u0 = Math.hypot(this.ux[i], this.uz[i]); let x = this.ux[i] + dx * dp, z = this.uz[i] + dz * dp; const u = Math.hypot(x, z); if (u > lim) { x *= lim / u; z *= lim / u; } this.ux[i] = x; this.uz[i] = z; this.top[i] = Math.max(this.top[i], top); this.E += F * dp; this.dirty = this.any = true; if (u <= u0) return;
    // la chapa arrastra a los nodos contiguos
    const m = Math.hypot(x, z); for (const st of [-1, 1]) { let j = i, w = m; for (let n = 0; n < 6; n++) { const k = st < 0 ? this.ia[j] : this.ib[j]; if (k === j) break; j = k; w -= .12 + .05 * n; if (w <= 0) break; const c = Math.hypot(this.ux[j], this.uz[j]); if (c >= w) break; const r = w / m; this.ux[j] = Math.max(-lim, Math.min(lim, x * r)); this.uz[j] = z * r; this.top[j] = Math.max(this.top[j], top * .96); } }
    for (const [p, q] of this.twin) { const a = Math.hypot(this.ux[p], this.uz[p]), b = Math.hypot(this.ux[q], this.uz[q]); const [s, d] = a > b ? [p, q] : [q, p]; this.ux[d] = this.ux[s]; this.uz[d] = this.uz[s]; this.top[d] = this.top[s]; }
  }
  /** Nodo del perímetro más próximo a un punto local */
  nodeAt(x, z) { let b = 0, d = 1e9; for (let i = 0; i < NN; i++) { const q = (this.x[i] - x) ** 2 + (this.z[i] - z) ** 2; if (q < d) { d = q; b = i; } } return b; }
  /** Golpe breve de un objeto ligero: la energía absorbida se convierte en abolladura */
  dent(x, z, E, top) { const i = this.nodeAt(x, z), F = this.yield(i), dp = Math.min(.09, E / (F * 1.7)); if (dp > .0015) this.crush(i, dp, -this.nx[i], -this.nz[i], F, top); }
  /** Desplazamiento de un punto de la carrocería; el sombreador usa la misma ley */
  at(x, y, z) {
    const g = (o, n, t) => { const f = clamp(t, 0, 1) * (n - 1), i = Math.min(f | 0, n - 2), k = f - i, a = o + i; return [this.ux[a] * (1 - k) + this.ux[a + 1] * k, this.uz[a] * (1 - k) + this.uz[a + 1] * k, this.top[a] * (1 - k) + this.top[a + 1] * k]; };
    const a = g(z < 0 ? FR : RE, NF, x / this.bx * .5 + .5), b = g(x < 0 ? LE : RI, NS, z / this.bz * .5 + .5), w = (d, u, top) => { const s = clamp(1 - Math.max(d, 0) / (1.7 * u + .2), 0, 1); return s * s * (3 - 2 * s) * (1 - smooth(top, top + .35, y)); }, wa = w(this.bz - Math.abs(z), Math.hypot(a[0], a[1]), a[2]), wb = w(this.bx - Math.abs(x), Math.hypot(b[0], b[1]), b[2]), k = Math.max(1, wa + wb); return [(a[0] * wa + b[0] * wb) / k, (a[1] * wa + b[1] * wb) / k];
  }
  max(o, n, f = () => true) { let m = 0; for (let i = o; i < o + n; i++) if (f(this.x[i], this.z[i], this.top[i])) m = Math.max(m, Math.hypot(this.ux[i], this.uz[i])); return m; }
  mean(o, n) { let m = 0; for (let i = o; i < o + n; i++) m += Math.hypot(this.ux[i], this.uz[i]); return m / n; }
  piece(p, v) { if (this.off[p]) return; this.off[p] = 1; this.loose[p] = 1; this.ev.push({ k: 'pieza', p, v }); }
  crack(z, x) { x = clamp(x, 0, 1); const o = this.glass[z]; if (x > o + .04) { this.glass[z] = x; this.ev.push({ k: 'vidrio', z, x: x - o, out: x > .9 && o <= .9 }); } }
  /** Deduce el estado de cada componente a partir de la deformación acumulada */
  derive(v) {
    this.dirty = false; this.count++; const F = this.max(FR, NF), R = this.max(RE, NF), Fm = this.mean(FR, NF), Rm = this.mean(RE, NF), up = (k, x) => { this[k] = Math.max(this[k], clamp(x, 0, 1)); }, W = this.sp.wb, zs = [W[0] + this.sp.com, W[1] + this.sp.com];
    up('cool', smooth(.13, .5, this.max(FR, NF, x => Math.abs(x) < .8))); const mid = this.sp.drive[0] === 0; up('eng', smooth(.24, .72, Rm) * (mid ? .95 : .6) + smooth(.5, .85, Fm) * .35 + this.eh); up('elec', smooth(.34, .85, F) * .75 + smooth(.4, .8, Rm) * .3);
    for (let i = 0; i < 4; i++) { const s = i % 2 ? 1 : -1, z = zs[i >> 1], [ux, uz] = this.at(s * this.bx * .97, .36, z), side = this.max(i % 2 ? RI : LE, NS, (x, q) => Math.abs(q - z) < .42), d = Math.max(Math.hypot(ux, uz) * 1.5, side); this.susp[i] = Math.max(this.susp[i], clamp(smooth(.05, .36, d) + this.sh[i], 0, 1)); v && (v.wheels[i].dx = ux, v.wheels[i].dz = uz * .8); this.toe[i] = clamp(-ux * .55 + uz * s * .10 * (i < 2 ? 1 : -1) + this.sh[i] * .05 * s, -.17, .17); this.camb[i] = clamp(-ux * s * -.7, -.22, .22); if (d > .17 && !this.leak[i]) { this.leak[i] = d > .27 ? 1.6 : .12; this.ev.push({ k: 'llanta', i, fast: d > .27 }); } }
    const roof = Math.max(...this.roof), sd = o => this.max(o, NS, (x, z, t) => z > -.95 && z < .75 && t > .7); this.crack('f', smooth(.17, .62, Fm) * .85 + smooth(.03, .16, roof) + smooth(30, 75, this.peak) * .35); this.crack('t', smooth(.2, .55, Rm) + smooth(.05, .2, roof) * .7); this.crack('i', smooth(.07, .23, sd(LE)) + smooth(.05, .2, roof) * .8); this.crack('d', smooth(.07, .23, sd(RI)) + smooth(.05, .2, roof) * .8);
    [[FR, -1], [FR, 1], [RE, -1], [RE, 1]].forEach(([o, s], i) => { const h = i < 2 ? .5 : .72, d = this.max(o, NF, (x, z, t) => x * s > .42 && t > h), n = smooth(.035, .14, d); if (n > this.lum[i] + .02) { if (n > .5 && this.lum[i] <= .5) this.ev.push({ k: 'faro', i }); this.lum[i] = n; } });
    const L = (p, x, out) => { this.loose[p] = Math.max(this.loose[p], clamp(x, 0, 1)); if (out) this.piece(p, v); }; L(1, smooth(.04, .34, F), F > .4); L(2, smooth(.04, .32, R), R > .37); L(3, smooth(.1, .5, Fm), Fm > .56); L(4, smooth(.1, .5, Rm), Rm > .5);
    [[5, LE, 7], [6, RI, 8]].forEach(([p, o, m], q) => { const d = this.max(o, NS, (x, z) => Math.abs(z) < .72), e = this.max(o, NS, (x, z, t) => Math.abs(z + .5) < .35 && t > .8); L(p, smooth(.06, .3, d), d > .345); const br = Math.max(this.mir[q], smooth(.008, .05, e)); if (br > .5 && this.mir[q] <= .5) this.ev.push({ k: 'espejo', i: q }); this.mir[q] = br; L(m, br, e > .075); });
  }
  /** Rueda contra un borde o caída fuerte: J = energía (J) que no pudo absorber la suspensión */
  wheelHit(i, E) { if (E < 900) return; this.sh[i] = clamp(this.sh[i] + (E - 900) / 26000, 0, 1); this.any = this.dirty = true; if (E > 7000 && !this.leak[i]) { this.leak[i] = .1; this.ev.push({ k: 'llanta', i }); } }
  /** Evolución con el tiempo: fuga de refrigerante, temperatura, presión y fallos eléctricos */
  update(dt, v) {
    this.t += dt; if (this.dirty) this.derive(v); if (!this.any) { this.temp += (90 - this.temp) * dt * .05; return; }
    this.liq = Math.max(0, this.liq - this.cool * dt * .022); const run = v.on ? 1 : 0, q = run * (.35 + .65 * v.thr) * (.45 + .55 * v.rpm / v.sp.red), cap = (.25 + .75 * this.liq) * (1 - .55 * this.cool) * (.55 + Math.min(1, v.kmh / 90) * .45); this.temp += (q * (1 + this.eng * .4) * 2.6 - cap * Math.max(0, (this.temp - 30) / 60) * 1.45) * dt; if (this.temp < 90 && run && this.cool < .02) this.temp = 90; this.temp = clamp(this.temp, 25, 150);
    if (this.temp > 122 && run) { this.eh += (this.temp - 122) * .0009 * dt; this.eng = Math.max(this.eng, clamp(this.eng + (this.temp - 122) * .0009 * dt, 0, 1)); }
    for (let i = 0; i < 4; i++) if (this.leak[i]) this.air[i] = Math.max(0, this.air[i] - this.leak[i] * dt);
    const n = Math.sin(this.t * 23.1) * Math.sin(this.t * 7.7 + 2) + Math.sin(this.t * 41.3) * .5; this.flick = this.elec > .25 && n > 1.25 - this.elec * 1.35 ? .12 : 1; const m = Math.sin(this.t * 17.3 + Math.sin(this.t * 5.1) * 3); this.mis = this.eng > .22 && m > 1.05 - this.eng * .9 ? .15 : 1;
    if (!this.dead && (this.eng >= .97 || this.elec >= .97)) { this.dead = true; this.ev.push({ k: 'muerto' }); } if (this.dead && v.on) v.on = false;
  }
  /** Rendimiento del motor 0–1 */
  get power() { return this.any ? (1 - .62 * this.eng) * (1 - .5 * smooth(112, 135, this.temp)) * this.mis : 1; }
  /** Porcentaje de buen estado por sistema */
  status() {
    const c = x => Math.round(100 * clamp(1 - x, 0, 1)), a = f => f.reduce((x, y) => x + y, 0), sum = this.mean(FR, NF) * 1.1 + this.mean(RE, NF) * 1.1 + this.mean(LE, NS) * 1.6 + this.mean(RI, NS) * 1.6; let p = 0; for (let i = 1; i < 9; i++) p += this.off[i] * (i > 6 ? .03 : .09);
    return { carroceria: c(sum + p + a(this.roof) * .6), motor: this.dead && this.eng > .9 ? 0 : c(this.eng), suspension: c(a(this.susp) / 4 * .5 + Math.max(...this.susp) * .5), neumaticos: c(1 - (a(this.air) / 4 * .5 + Math.min(...this.air) * .5)), cristales: c((this.glass.f * 1.6 + this.glass.t + this.glass.i + this.glass.d + a(this.lum) * .5 + a(this.mir) * .5) / 7.6), direccion: c((this.susp[0] + this.susp[1]) * .28 + (Math.abs(this.toe[0]) + Math.abs(this.toe[1])) * 2.4), refrigeracion: c(Math.max(this.cool, 1 - this.liq)), electrico: c(this.elec) };
  }
}
