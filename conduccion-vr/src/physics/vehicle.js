// Física del vehículo: cuerpo rígido 6GDL, suspensión por rueda, neumático de deslizamiento combinado,
// motor + caja automática/manual, aerodinámica, superficies y colisiones. Frente = -Z, derecha = +X.
import { urban } from '../world/track.js';
import { clamp, lerp, damp, noise, smooth } from '../core/math.js';
export const SURF = { asfalto: { mu: 1.08, wet: .74, roll: .012, bump: 0 }, grava: { mu: .66, wet: .55, roll: .05, bump: .012 }, pasto: { mu: .52, wet: .36, roll: .085, bump: .022 }, acera: { mu: .95, wet: .66, roll: .015, bump: .003 } };
export const SPECS = {
  ferrari: { name: 'Italia V8', snd: 'v8', mass: 1480, inertia: [1900, 2150, 520], cg: .44, com: .375, wb: [-1.53, 1.12], tw: [.835, .815], r: .358, k: [62000, 74000], c: [5200, 6000], arb: [22000, 15000], rest: .17, torque: [[0, 180], [1000, 290], [3000, 440], [4500, 490], [6000, 540], [7500, 500], [8600, 440], [9200, 200]], idle: 950, red: 9000, gears: [3.08, 2.19, 1.63, 1.29, 1.03, .84, .69], fd: 4.44, rev: 2.9, drive: [0, 1], brake: 5200, bias: .6, cda: .68, df: .9, lock: .56, mu: 1.06, fuel: 86, box: [.95, .62, 2.24] },
  concept: { name: 'Concept GT', snd: 'tt', mass: 1310, inertia: [1700, 1980, 470], cg: .42, com: .05, wb: [-1.54, 1.265], tw: [.97, .985], r: .385, k: [58000, 66000], c: [5000, 5600], arb: [24000, 14000], rest: .16, torque: [[0, 320], [1000, 480], [2500, 610], [5000, 640], [6500, 580], [7600, 500], [8200, 200]], idle: 850, red: 7900, gears: [3.2, 2.12, 1.52, 1.16, .92, .74, .6], fd: 3.9, rev: 3, drive: [.35, .65], brake: 5600, bias: .58, cda: .60, df: 1.3, lock: .54, mu: 1.12, fuel: 70, box: [1.12, .58, 2.1] },
};
const G = 9.81, H = 1 / 240, curve = (t, x) => { for (let i = 1; i < t.length; i++) if (x <= t[i][0]) return lerp(t[i - 1][1], t[i][1], (x - t[i - 1][0]) / (t[i][0] - t[i - 1][0])); return 0; };
const TB = 1.65, TC = 1.45, PK = 1; const magic = s => Math.sin(TC * Math.atan(TB * s)) / PK;
export class Vehicle {
  constructor(track, spec) {
    this.t = track; this.sp = spec; this.p = [0, 0, 0]; this.v = [0, 0, 0]; this.w = [0, 0, 0]; this.q = [0, 0, 0, 1]; this.m = new Float64Array(9);
    this.wheels = [0, 1, 2, 3].map(i => ({ front: i < 2, side: i % 2 ? 1 : -1, x: (i % 2 ? 1 : -1) * spec.tw[i >> 1], z: spec.wb[i >> 1], om: 0, rot: 0, comp: 0, pc: 0, load: 0, slip: 0, sr: 0, sa: 0, surf: 'asfalto', o: { i: -1 }, contact: false, fy: 0 }));
    this.steer = 0; this.steerV = 0; this.rpm = 0; this.gear = 1; this.shiftT = 0; this.on = true; this.fuel = spec.fuel; this.wet = 0; this.assists = 1; this.manual = false; this.thr = 0; this.brk = 0; this.hand = 0; this.acc = 0; this.o = { i: -1 }; this.hits = []; this.solids = null; this.cars = []; this.g = [0, 0, 0]; this.gs = [0, 0, 0]; this.vib = 0; this.time = 0; this.crank = 0; this.dist = 0; this.brakeBase = 0;
  }
  reset(s, lat = null) {
    const o = this.t.pose(s, 0, {}); if (lat == null) lat = this.t.lane(o.e, 1); this.t.pose(s, lat, o); const yaw = Math.atan2(-o.tx, -o.tz); this.p = [o.x, o.y + this.sp.cg + .1, o.z]; this.v = [0, 0, 0]; this.w = [0, 0, 0]; this.q = [0, Math.sin(yaw / 2), 0, Math.cos(yaw / 2)];
    this.wheels.forEach(w => { w.om = 0; w.comp = w.pc = .07; w.o.i = -1; }); this.o.i = -1; this.gear = 1; this.steer = 0; this.rpm = this.sp.idle; this.mat(); this.t.near(o.x, o.z, this.o);
  }
  mat() { const [x, y, z, w] = this.q, m = this.m; m[0] = 1 - 2 * (y * y + z * z); m[1] = 2 * (x * y - w * z); m[2] = 2 * (x * z + w * y); m[3] = 2 * (x * y + w * z); m[4] = 1 - 2 * (x * x + z * z); m[5] = 2 * (y * z - w * x); m[6] = 2 * (x * z - w * y); m[7] = 2 * (y * z + w * x); m[8] = 1 - 2 * (x * x + y * y); }
  get speed() { return -(this.v[0] * this.m[2] + this.v[1] * this.m[5] + this.v[2] * this.m[8]); }
  get kmh() { return Math.abs(this.speed) * 3.6; }
  ground(x, z, w) { // altura + superficie bajo una rueda
    const t = this.t, o = w.o; let y; if (!t.near(x, z, o)) { w.surf = 'pasto'; y = t.height(x, z, o); } else {
      const d = Math.abs(o.lat), h = o.h, city = t.edges[o.e].city, deck = t.bri[o.i] || t.tun[o.i], n = t.paved(x, z); if (n) { w.surf = 'asfalto'; y = n.y; } else if (d <= h + (deck ? 3 : .01)) { w.surf = 'asfalto'; y = t.roadY(o.i, o.f, o.lat); }
      else { y = t.height(x, z, o); w.surf = city && d < h + 30 && urban(x, z) > .5 ? 'acera' : d < h + 1.7 ? 'grava' : 'pasto'; } }
    const b = SURF[w.surf].bump / (1 + Math.abs(this.speed) * .09); if (b) y += b * (noise(x * 1.7, z * 1.7) + .6 * noise(x * 4.1, z * 4.1)); else y += .0016 * noise(x * 1.1, z * 1.1); return y;
  }
  /** Avanza dt con entradas {throttle, brake, steer, hand} */
  update(dt, I) {
    const sp = this.sp, v = Math.abs(this.speed); this.hits.length = 0; this.acc = Math.min(this.acc + dt, .06);
    // dirección: ángulo proporcional al stick, limitado por velocidad; retorno progresivo
    const lim = Math.min(sp.lock, Math.atan((sp.wb[1] - sp.wb[0]) * (this.wet > .4 ? 10.5 : 14.5) / Math.max(v * v, 1)) + (this.assists ? .045 : .11)); this.steerLim = lim;
    const tgt = clamp(I.steer, -1, 1) * lim, rate = Math.abs(tgt) < Math.abs(this.steer) ? 9 : 6.5; this.steer = damp(this.steer, tgt, rate, dt);
    this.thr = damp(this.thr, I.throttle, 18, dt); this.brk = damp(this.brk, I.brake, I.brake > this.brk ? 24 : 10, dt); this.hand = I.hand ? 1 : 0;
    if (this.on && this.fuel <= 0) this.on = false; this.gearbox(dt); let g0 = [...this.v], n = 0;
    while (this.acc >= H) { this.step(H); this.acc -= H; n++; }
    if (n) { const T = n * H, m = this.m, a = [0, 1, 2].map(i => (this.v[i] - g0[i]) / T); for (let c = 0; c < 3; c++) this.g[c] = damp(this.g[c], clamp((a[0] * m[c] + a[1] * m[c + 3] + a[2] * m[c + 6]) / G, -3, 3), 9, dt); }
    this.time += dt; this.dist += v * dt; this.fuel = Math.max(0, this.fuel - (this.on ? (.00025 + this.thr * this.rpm / sp.red * .0085) * dt : 0));
  }
  /** Un solo pedal para frenar y dar reversa: ya detenido, mantener el freno engrana R; en R, el freno impulsa hacia atrás y el acelerador detiene. */
  pedals(I, dt) {
    let t = I.throttle, b = I.brake; const still = Math.abs(this.speed) < .7;
    if (this.gear > 0) { this.revT = b > .08 && t < .05 && still ? (this.revT || 0) + dt : 0; if (this.revT > .22) this.toGear(-1); }
    else if (t > .05 && b < .05 && this.speed > -.7) this.toGear(1);
    return this.gear < 0 ? { ...I, throttle: this.speed > 1.5 ? 0 : b, brake: this.speed > 1.5 ? b : t } : I;
  }
  toGear(g) { this.gear = g; this.shiftT = .16; this.hold = .7; this.revT = 0; this.shifted = g; }
  ratio() { const s = this.sp; return (this.gear < 0 ? -s.rev : this.gear === 0 ? 0 : s.gears[this.gear - 1]) * s.fd; }
  gearbox(dt) {
    const s = this.sp; this.shiftT = Math.max(0, this.shiftT - dt); this.hold = Math.max(0, (this.hold || 0) - dt); if (this.manual || this.gear < 1 || this.shiftT > 0 || this.hold > 0) return;
    const kick = this.thr, up = lerp(.42, .97, kick) * s.red, dn = lerp(.2, .5, kick) * s.red, wheelRpm = Math.abs(this.speed) / s.r * this.ratio() * 9.549; const spin = this.wheels.some(w => !w.front && w.sr > .25);
    if (wheelRpm > up && this.gear < s.gears.length && !spin) this.shift(1); else if (this.gear > 1 && wheelRpm < dn && wheelRpm * s.gears[this.gear - 2] / s.gears[this.gear - 1] < up * .92) this.shift(-1);
  }
  shift(d) { const g = clamp(this.gear + d, -1, this.sp.gears.length); if (g === this.gear) return; if (g < 0 && this.speed > 1.5) return; if (g > 0 && this.gear < 0 && this.speed < -1.5) return; this.gear = g || (d > 0 ? 1 : -1); this.shiftT = .16; this.hold = .7; this.shifted = d; }
  step(h) {
    const s = this.sp, m = this.m, p = this.p, v = this.v, w = this.w, W = this.wheels; this.mat();
    const F = [0, -s.mass * G, 0], T = [0, 0, 0], fw = [-m[2], -m[5], -m[8]], up = [m[1], m[4], m[7]], rt = [m[0], m[3], m[6]];
    const addF = (fx, fy, fz, rx, ry, rz) => { F[0] += fx; F[1] += fy; F[2] += fz; T[0] += ry * fz - rz * fy; T[1] += rz * fx - rx * fz; T[2] += rx * fy - ry * fx; };
    // motor
    const R = this.ratio(), dr = s.drive, dw = (W[0].om + W[1].om) * .5 * dr[0] + (W[2].om + W[3].om) * .5 * dr[1]; let wr = Math.abs(dw * R) * 9.549, engine = 0; const clutch = this.shiftT > 0 ? 0 : 1;
    const launch = this.on ? Math.max(s.idle, s.idle + this.thr * s.red * .38) : 0, free = this.on ? s.idle + this.thr * (s.red - s.idle) * .9 : 0, tr = clutch && R ? Math.max(wr, wr < launch ? lerp(launch, wr, smooth(0, launch, wr)) : wr) : free; this.rpm += (clamp(tr, 0, s.red * 1.02) - this.rpm) * Math.min(1, h * (clutch ? 22 : 7));
    let thr = this.on ? this.thr : 0; if (this.assists) { let sl = 0; for (const q of W) if (dr[q.front ? 0 : 1] > 0) sl = Math.max(sl, q.sr + Math.min(Math.abs(q.sa), .15) * .8); const L = this.assists > 1 ? .09 : .16; if (sl > L) thr *= clamp(1 - (sl - L) * 6, .08, 1); }
    if (this.rpm > s.red) thr = 0; const tq = curve(s.torque, Math.max(this.rpm, 1000)); engine = clutch ? (thr * tq - (1 - thr) * (wr > s.idle * .9 ? 18 + this.rpm * .009 : 0) * Math.min(1, Math.abs(dw) / 3)) * R * .9 : 0; if (R < 0 && thr < .02) engine = -engine * 0;
    // suspensión
    let vx0 = Math.abs(this.speed);
    for (const q of W) {
      const lx = q.x, ly = s.rest + s.r - s.cg - .055, lz = q.z, rx = m[0] * lx + m[1] * ly + m[2] * lz, ry = m[3] * lx + m[4] * ly + m[5] * lz, rz = m[6] * lx + m[7] * ly + m[8] * lz; q.rx = rx; q.ry = ry; q.rz = rz;
      const gy = this.ground(p[0] + rx, p[2] + rz, q), dist = (p[1] + ry - gy) * Math.max(up[1], .3); q.gy = gy; q.pc = q.comp; q.comp = clamp(s.rest + s.r - dist, 0, s.rest + .06); q.contact = q.comp > 0 && up[1] > .2;
    }
    for (let a = 0; a < 2; a++) {
      const l = W[a * 2], r = W[a * 2 + 1], roll = (l.comp - r.comp) * s.arb[a]; for (const q of [l, r]) { let f = 0; if (q.contact) { const cv = clamp((q.comp - q.pc) / h, -2.2, 1.7), stop = Math.max(0, q.comp - s.rest * .85); f = s.k[a] * q.comp + s.c[a] * cv * (cv < 0 ? 1.15 : .85) + stop * stop * 1.6e6 + (q === l ? roll : -roll); } q.load = clamp(f, 0, s.mass * G * 1.6); }
    }
    // neumáticos
    let vib = 0; const st = this.steer;
    for (const q of W) {
      const a = q.front ? 0 : 1, inp = this.surface(q); const Tb0 = s.brake * (a ? 1 - s.bias : s.bias) * .5 * this.brk, Td = engine * dr[a] * .5 + (dr[a] ? clamp((W[a * 2].om + W[a * 2 + 1].om - 2 * q.om) * 90, -900, 900) : 0); let Tb = Tb0;
      if (a && this.hand) Tb = Math.max(Tb, 2600);
      if (!q.contact) { q.om += Td / 1.4 * h; const d = Tb / 1.4 * h; q.om = Math.abs(q.om) < d ? 0 : q.om - Math.sign(q.om) * d; q.om *= 1 - .3 * h; q.sr = q.slip = q.fy = 0; q.rot += q.om * h; continue; }
      const ax = q.side, c = Math.cos(q.front ? st : 0), sn = Math.sin(q.front ? st : 0); let fx = fw[0] * c + rt[0] * sn, fy = fw[1] * c + rt[1] * sn, fz = fw[2] * c + rt[2] * sn, sx = rt[0] * c - fw[0] * sn, sy = rt[1] * c - fw[1] * sn, sz = rt[2] * c - fw[2] * sn;
      const cy = q.ry - (s.rest + s.r - q.comp), px = q.rx, pz = q.rz, vx = v[0] + w[1] * pz - w[2] * cy, vy = v[1] + w[2] * px - w[0] * pz, vz = v[2] + w[0] * cy - w[1] * px;
      const vl = vx * fx + vy * fy + vz * fz, vs = vx * sx + vy * sy + vz * sz, den = Math.max(Math.abs(vl), 2.2), sr = (q.om * s.r - vl) / den, sa = Math.atan2(vs, Math.max(Math.abs(vl), 1.6));
      const nx = sr / .105, ny = sa / .135, sg = Math.max(Math.hypot(nx, ny), 1e-6), mu = inp.mu * s.mu * (a ? 1.05 : 1) * (1 - .06 * (q.load / (s.mass * G * .25) - 1)), D = mu * q.load, f = D * magic(sg); let Fx = f * nx / sg, Fy = -f * ny / sg;
      if (this.assists && Tb0 > 0 && !this.hand && sr < -.12 && vx0 > 3) Tb *= clamp(1 + (sr + .12) * 7, .15, 1); // ABS
      const rr = inp.roll * q.load * Math.sign(vl) * Math.min(1, Math.abs(vl)), I = 1.5 + (dr[a] ? .012 * R * R * .5 : 0), kx = D * TB * TC / .105 / den * s.r * s.r; let dT = Td - Fx * s.r; q.om += h * dT / (I + h * kx);
      const bd = h * Tb / (I + h * kx * .5); q.om = Math.abs(q.om) < bd ? 0 : q.om - Math.sign(q.om) * bd; if (Tb > 0 && Math.abs(vl) < .35 && !Td) { q.om = 0; Fx = clamp(-vl * s.mass * 7, -D, D); Fy = clamp(-vs * s.mass * 7, -D, D); } if (Math.abs(vl) < 1.2 && Math.abs(vs) < .6) Fy = clamp(-vs * s.mass * 9, -D, D);
      Fx -= rr; q.rot += q.om * h; q.sr = sr; q.sa = sa; q.slip = Math.max(0, sg - 1.05); q.fy = Fy; q.vl = vl; if (q.front) vib += Math.abs(Fy) / s.mass;
      addF(fx * Fx + sx * Fy + up[0] * q.load * .0, fy * Fx + sy * Fy + q.load, fz * Fx + sz * Fy, px, cy, pz);
    }
    this.vib = vib;
    // aerodinámica
    const sp2 = Math.hypot(v[0], v[1], v[2]), dg = .5 * 1.2 * s.cda * sp2; F[0] -= dg * v[0]; F[1] -= dg * v[1]; F[2] -= dg * v[2]; const df = s.df * sp2 * sp2; F[0] -= up[0] * df; F[1] -= up[1] * df; F[2] -= up[2] * df;
    if (this.assists) { const grip = W.every(q => q.contact); if (grip && vx0 > 6) { const L = s.wb[1] - s.wb[0], yl = (this.wet > .4 ? 7 : 10.5) / vx0, want = clamp(-this.speed * Math.tan(st) / L / (1 + vx0 * vx0 * .00035), -yl, yl), err = want - (w[0] * up[0] + w[1] * up[1] + w[2] * up[2]), lim = this.assists > 1 ? 12000 : 8500, k = this.hand ? .15 : 1, M = clamp(err * 11000, -lim, lim) * k; T[0] += up[0] * M; T[1] += up[1] * M; T[2] += up[2] * M; } }
    // integración (inercia en ejes locales)
    for (let i = 0; i < 3; i++) v[i] += F[i] / s.mass * h; const I = s.inertia, tl = [0, 1, 2].map(c => T[0] * m[c] + T[1] * m[c + 3] + T[2] * m[c + 6]), wl = [0, 1, 2].map(c => w[0] * m[c] + w[1] * m[c + 3] + w[2] * m[c + 6]);
    wl[0] += h * (tl[0] - (I[2] - I[1]) * wl[1] * wl[2]) / I[0]; wl[1] += h * (tl[1] - (I[0] - I[2]) * wl[2] * wl[0]) / I[1]; wl[2] += h * (tl[2] - (I[1] - I[0]) * wl[0] * wl[1]) / I[2]; const dmp = 1 - .12 * h; for (let r = 0; r < 3; r++) w[r] = (m[r * 3] * wl[0] + m[r * 3 + 1] * wl[1] + m[r * 3 + 2] * wl[2]) * dmp;
    this.collide(); if (sp2 < .12 && this.brk + this.hand > .05) { v[0] *= .9; v[2] *= .9; w[1] *= .9; }
    for (let i = 0; i < 3; i++) p[i] += v[i] * h; const q = this.q, a = w[0] * h * .5, b = w[1] * h * .5, c = w[2] * h * .5, [x, y, z, k] = q; q[0] += a * k + b * z - c * y; q[1] += b * k + c * x - a * z; q[2] += c * k + a * y - b * x; q[3] += -a * x - b * y - c * z; const l = Math.hypot(...q); for (let i = 0; i < 4; i++) q[i] /= l;
  }
  surface(q) { const u = SURF[q.surf]; return { mu: lerp(u.mu, u.wet, this.wet), roll: u.roll }; }
  impulse(rx, ry, rz, nx, ny, nz, depth, e = .12, mu = .3, ovx = 0, ovz = 0, im2 = 0) {
    const v = this.v, w = this.w, s = this.sp, vx = v[0] + w[1] * rz - w[2] * ry - ovx, vy = v[1] + w[2] * rx - w[0] * rz, vz = v[2] + w[0] * ry - w[1] * rx - ovz, vn = vx * nx + vy * ny + vz * nz; this.p[0] += nx * depth * .5; this.p[1] += ny * depth * .5; this.p[2] += nz * depth * .5; if (vn >= 0) return 0;
    const Iy = 1 / s.inertia[1], cn = rz * nx - rx * nz, k = 1 / s.mass + im2 + cn * cn * Iy, j = -(1 + e) * vn / k; v[0] += j * nx / s.mass; v[1] += j * ny / s.mass; v[2] += j * nz / s.mass; w[1] += j * cn * Iy;
    let tx = vx - vn * nx, tz = vz - vn * nz; const tl = Math.hypot(tx, tz); if (tl > .01) { tx /= tl; tz /= tl; const jt = Math.min(mu * j, tl * s.mass * .25), ct = rz * tx - rx * tz; v[0] -= jt * tx / s.mass; v[2] -= jt * tz / s.mass; w[1] -= jt * ct * Iy * .4; }
    if (-vn > .8) this.hits.push({ v: -vn, x: rx, z: rz }); return j;
  }
  collide() {
    const t = this.t, m = this.m, cz0 = -this.sp.com, [bx, by, bz] = this.sp.box, p = this.p; t.near(p[0], p[2], this.o);
    if (m[4] < .35) for (const a of [-1, 1]) for (const b of [-1, 1]) for (const y of [.75, -.3]) { const x = a * bx * .85, z = b * bz * .8 + cz0, rx = m[0] * x + m[1] * y + m[2] * z, ry = m[3] * x + m[4] * y + m[5] * z, rz = m[6] * x + m[7] * y + m[8] * z, gy = t.height(p[0] + rx, p[2] + rz, _q), d = gy - p[1] - ry; if (d > 0) { this.v[1] = Math.max(this.v[1], 0); p[1] += d * .3; this.v[0] *= .985; this.v[2] *= .985; this.w[0] *= .97; this.w[2] *= .97; } }
    const near = Math.abs(this.o.lat) + 2.6; const on = this.o.i >= 0 && !t.node(p[0], p[2], 34), lb = on && t.bl[this.o.i], rb = on && t.br[this.o.i];
    if ((lb && this.o.lat < 0 && near > lb && -this.o.lat < lb + 1.4) || (rb && this.o.lat > 0 && near > rb && this.o.lat < rb + 1.4)) for (const a of [-1, 1]) for (const b of [-1, 0, 1]) {
      const x = a * bx, z = b * bz + cz0, rx = m[0] * x + m[2] * z, rz = m[6] * x + m[8] * z; if (!t.near(p[0] + rx, p[2] + rz, _q) || _q.e !== this.o.e) continue; const B = this.o.lat < 0 ? -t.bl[_q.i] : t.br[_q.i]; if (!B) continue; const d = this.o.lat < 0 ? B - _q.lat : _q.lat - B; if (d > 0 && d < 3) { const sg = this.o.lat < 0 ? 1 : -1, tx = t.tx[_q.i], tz = t.tz[_q.i]; this.impulse(rx, 0, rz, -tz * sg, 0, tx * sg, Math.min(d, .4)); }
    }
    const circle = (cx, cz, r, vx, vz, im) => { const dx = cx - p[0], dz = cz - p[2]; if (dx * dx + dz * dz > (r + 2.6) * (r + 2.6)) return 0; const lx = dx * m[0] + dz * m[6], lz = dx * m[2] + dz * m[8], qx = clamp(lx, -bx, bx), qz = clamp(lz, cz0 - bz, cz0 + bz); let nx = qx - lx, nz = qz - lz, d = Math.hypot(nx, nz); if (d >= r) return 0; if (d < 1e-4) { nx = -Math.sign(lx) || 1; nz = 0; d = 0; } else { nx /= d; nz /= d; } const wx = m[0] * nx + m[2] * nz, wz = m[6] * nx + m[8] * nz; this.nx = wx; this.nz = wz; return this.impulse(m[0] * qx + m[2] * qz, 0, m[6] * qx + m[8] * qz, wx, 0, wz, Math.min(r - d, .5), .15, .3, vx, vz, im); };
    if (this.solids) for (const c of this.solids.query(p[0], p[2])) if (c[2]) circle(c[0], c[1], c[2], 0, 0, 0); else { // edificio: caja orientada [x,z,0,medio ancho,medio fondo,cos,sen]
      const dx = p[0] - c[0], dz = p[2] - c[1]; if (dx * dx + dz * dz > (c[3] + c[4] + 3) ** 2) continue; for (const a of [-1, 1]) for (const b of [-1, 0, 1]) { const x = a * bx, z = b * bz + cz0, rx = m[0] * x + m[2] * z, rz = m[6] * x + m[8] * z, u = (p[0] + rx - c[0]) * c[5] + (p[2] + rz - c[1]) * c[6], v = -(p[0] + rx - c[0]) * c[6] + (p[2] + rz - c[1]) * c[5], du = c[3] - Math.abs(u), dv = c[4] - Math.abs(v); if (du <= 0 || dv <= 0) continue; const su = Math.sign(u) || 1, sv = Math.sign(v) || 1; du < dv ? this.impulse(rx, 0, rz, c[5] * su, 0, c[6] * su, Math.min(du, .4)) : this.impulse(rx, 0, rz, -c[6] * sv, 0, c[5] * sv, Math.min(dv, .4)); }
    }
    for (const c of this.cars) for (const e of [-1.2, 1.2]) { const j = circle(c.x + c.tx * e, c.z + c.tz * e, .95, c.vx, c.vz, 1 / 1400); if (j) { c.hit = true; c.vx -= this.nx * j / 1400; c.vz -= this.nz * j / 1400; } }
  }
}
const _q = { i: -1 };
/** Obstáculos por trozo de mapa: círculos [x,z,r] y cajas [x,z,0,ax,az,cos,sen]. Mantiene una lista corta alrededor del auto. */
export class Solids { constructor() { this.m = new Map(); this.r = []; this.x = 1e9; this.z = 0; } put(k, l) { this.m.set(k, l); this.x = 1e9; } del(k) { if (this.m.delete(k)) this.x = 1e9; } query(x, z) { if ((x - this.x) ** 2 + (z - this.z) ** 2 > 16) { this.x = x; this.z = z; this.r.length = 0; for (const l of this.m.values()) for (const c of l) { const dx = c[0] - x, dz = c[1] - z, R = 9 + (c[2] ? 0 : c[3] + c[4]); if (dx * dx + dz * dz < R * R) this.r.push(c); } } return this.r; } }
