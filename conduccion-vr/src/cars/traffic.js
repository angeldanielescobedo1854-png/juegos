// Tráfico: vehículos que recorren la red alrededor del jugador, giran en los cruces, guardan distancia y reaccionan a choques.
// Sólo existen cerca: los que quedan lejos reaparecen en otra carretera próxima.
import * as THREE from 'three';
import { rng, clamp, lerp } from '../core/math.js';
import { DS } from '../world/track.js';
const COL = [0x9a9ea2, 0x0c0d10, 0x74797e, 0x5c1012, 0x122a52, 0xa9a9a4, 0x2c3a33];
export class Traffic {
  constructor(t, kit, n, group) {
    this.t = t; this.cars = []; this.R = rng(3); const per = [Math.ceil(n / 2), n >> 1];
    this.im = kit.geos.map((g0, k) => { const g = g0.clone(), c = new Float32Array(Math.max(per[k], 1) * 4); g.setAttribute('iC', new THREE.InstancedBufferAttribute(c, 4)); g.setAttribute('iD', new THREE.InstancedBufferAttribute(new Float32Array(Math.max(per[k], 1) * 4), 4)); const m = new THREE.InstancedMesh(g, kit.mat, Math.max(per[k], 1)); m.count = per[k]; m.castShadow = true; m.frustumCulled = false; m.matrixAutoUpdate = false; group.add(m); return m; });
    const c = new THREE.Color(); for (let i = 0; i < n; i++) { c.setHex(COL[(this.R() * COL.length) | 0]); this.cars.push({ k: i % 2, col: [c.r, c.g, c.b], off: true, dir: 1, e: 0, s: 0, ln: 0, v: 0, want: 14 + this.R() * 8, x: 1e7, z: 1e7, y: 0, tx: 0, tz: 1, ty: 0, vx: 0, vz: 0, stun: 0, ox: 0, oz: 0, yaw: 0, j: null }); }
    this.o = {}; this.m = new THREE.Matrix4(); this.q = new THREE.Quaternion(); this.e = new THREE.Euler(0, 0, 0, 'YXZ'); this.p = new THREE.Vector3(); this.one = new THREE.Vector3(1, 1, 1); this.wait = 0;
  }
  /** Coloca un vehículo en una carretera a cierta distancia del jugador */
  spawn(c, P, first) {
    const t = this.t, R = this.R, [x, , z] = P.p, r = first ? 60 + R() * 380 : 260 + R() * 220, a = Math.atan2(P.v[2], P.v[0]) + (R() - .5) * (first || P.kmh < 20 ? 6.28 : 3.4), o = t.cand(x + Math.cos(a) * r, z + Math.sin(a) * r); if (!o) return; const e = t.edges[t.ei[o.i]], m = 30; if (o.i < e.i0 + m || o.i > e.i1 - m) return; const px = t.x[o.i], pz = t.z[o.i], d = Math.hypot(px - x, pz - z); if (d < (first ? 45 : 200) || this.cars.some(q => q !== c && !q.off && Math.hypot(q.x - px, q.z - pz) < 30)) return;
    c.off = false; c.dent = c.dx = c.dz = c.yr = 0; c.sv = null; c.e = e.id; c.s = o.i * DS; c.dir = R() < .5 ? 1 : -1; c.ln = e.h > 5 && R() < .5 ? 1 : 0; c.v = 12; c.j = null; c.stun = c.ox = c.oz = c.yaw = 0; c.hit = false;
  }
  /** Al llegar a un cruce elige salida y traza la curva hasta ella */
  turn(c) {
    const t = this.t, e = t.edges[c.e], end = c.dir > 0 ? 1 : 0, n = t.nodes[end ? e.b : e.a], me = n.arms.find(a => a.e === c.e && a.end === end), A = n.arms.filter(a => a !== me && !(me.dx * a.dx + me.dz * a.dz > .75)), w = A.map(a => .35 + Math.max(0, -(me.dx * a.dx + me.dz * a.dz)) * 1.6); if (!A.length) { c.off = true; c.x = 1e7; return; } let q = this.R() * w.reduce((a, b) => a + b, 0), i = 0; while (i < A.length - 1 && (q -= w[i]) > 0) i++; const a = A[i], ne = t.edges[a.e], dir = a.end ? -1 : 1, ln = ne.h > 5 ? c.ln : 0, s = (a.end ? ne.i1 * DS - n.L : ne.i0 * DS + n.L), p0 = t.pose(end ? e.i1 * DS - n.L : e.i0 * DS + n.L, t.lane(c.e, c.dir, c.ln), {}, e), p1 = t.pose(s, t.lane(a.e, dir, ln), {}, ne), l = Math.hypot(p1.x - p0.x, p1.z - p0.z) * .42;
    c.j = { u: 0, l: l * 2.5, y: n.y, k: Math.max(0, me.dx * a.dx + me.dz * a.dz + 1), b: [p0.x, p0.z, p0.x + p0.tx * c.dir * l, p0.z + p0.tz * c.dir * l, p1.x - p1.tx * dir * l, p1.z - p1.tz * dir * l, p1.x, p1.z], to: [a.e, s, dir, ln] };
  }
  update(dt, player, wet, first) {
    const t = this.t, cnt = [0, 0], px = player.p[0], pz = player.p[2]; this.wait -= dt;
    for (const c of this.cars) {
      if (c.off || (c.x - px) ** 2 + (c.z - pz) ** 2 > 620 * 620) { c.off = true; c.x = c.z = 1e7; if (first) for (let i = 0; i < 12 && c.off; i++) this.spawn(c, player, true); else if (this.wait < 0) { this.wait = .25; this.spawn(c, player); } if (c.off) continue; }
      let target = c.want * (1 - wet * .25), P = this.o, bx, bz, by, tx, tz, ty = 0; const e = t.edges[c.e]; if (e.city) target = Math.min(target, 13); else if (e.h > 5) target *= 1.5;
      if (!c.j) { t.pose(c.s, 0, P, e); target = Math.min(target, Math.sqrt(3.2 / Math.max(Math.abs(P.k), .001))); const n = t.nodes[c.dir > 0 ? e.b : e.a], rest = (c.dir > 0 ? e.i1 * DS - c.s : c.s - e.i0 * DS) - n.L; target = Math.min(target, Math.sqrt(64 + Math.max(0, rest) * 5)); if (rest <= 0) { this.turn(c); if (c.off) continue; } } else target = Math.min(target, 11 - 4.5 * Math.min(1, c.j.k));
      const gap = (x, z, v) => { const dx = x - c.x, dz = z - c.z, d = dx * c.tx + dz * c.tz; if (d > 0 && d < 45 && Math.abs(dx * c.tz - dz * c.tx) < 1.9 + d * .02) target = Math.min(target, Math.max(0, (d - 8) * .55 + Math.max(0, v) * .4)); };
      if (c.x < 1e6) { gap(px, pz, player.v[0] * c.tx + player.v[2] * c.tz); for (const q of this.cars) if (q !== c && !q.off && q.tx * c.tx + q.tz * c.tz > -.3) gap(q.x, q.z, q.v); }
      if (c.hit) { c.hit = false; c.stun = c.dent > .16 ? 1e9 : 3; c.sv = [c.vx, c.vz]; c.v = 0; } const st = c.stun > 0; // tras el golpe el auto queda a merced de su inercia y del roce; si quedó muy dañado ya no arranca
      const a = clamp((st ? 0 : target) - c.v, -7 * dt, 2.4 * dt); c.braking = a < -3 * dt; c.v = Math.max(0, c.v + a);
      if (c.j) { const j = c.j, b = j.b; j.u += c.v * dt / j.l; if (j.u >= 1) { [c.e, c.s, c.dir, c.ln] = j.to; c.s += c.dir * .5; c.j = null; } else { const u = j.u, w = 1 - u, k0 = w * w * w, k1 = 3 * w * w * u, k2 = 3 * w * u * u, k3 = u * u * u; bx = k0 * b[0] + k1 * b[2] + k2 * b[4] + k3 * b[6]; bz = k0 * b[1] + k1 * b[3] + k2 * b[5] + k3 * b[7]; tx = 3 * (w * w * (b[2] - b[0]) + 2 * w * u * (b[4] - b[2]) + u * u * (b[6] - b[4])); tz = 3 * (w * w * (b[3] - b[1]) + 2 * w * u * (b[5] - b[3]) + u * u * (b[7] - b[5])); const l = Math.hypot(tx, tz) || 1; tx /= l; tz /= l; by = j.y; } }
      if (!c.j) { c.s += c.v * c.dir * dt; t.pose(c.s, t.lane(c.e, c.dir, c.ln), P, t.edges[c.e]); bx = P.x; bz = P.z; by = P.y; tx = P.tx * c.dir; tz = P.tz * c.dir; ty = P.ty * c.dir; }
      if (st) { c.stun -= dt; const l = Math.hypot(c.sv[0], c.sv[1]), d = Math.max(0, 1 - 6.2 * (1 - wet * .35) * dt / Math.max(l, .01)); c.ox += c.sv[0] * dt; c.oz += c.sv[1] * dt; c.sv[0] *= d; c.sv[1] *= d; c.yr = clamp(c.yr || 0, -7, 7) * Math.max(0, 1 - 2.4 * dt / Math.max(Math.abs(c.yr || 0), .2)); c.yaw += c.yr * dt; } else if (c.ox || c.oz || c.yaw) { const d = Math.exp(-.8 * dt); c.ox *= d; c.oz *= d; c.yaw *= d; }
      c.x = bx + c.ox; c.z = bz + c.oz; c.y = by; if (Math.abs(c.ox) + Math.abs(c.oz) > .5) { const y = Math.max(t.height(c.x, c.z, c.o ||= { i: -1 }), t.paved(c.x, c.z)?.y ?? -1e9); if (Math.abs(y - by) < 3 + (Math.abs(c.ox) + Math.abs(c.oz)) * .3) c.y = y; } c.tx = tx; c.tz = tz; c.vx = tx * c.v + (st ? c.sv[0] : 0); c.vz = tz * c.v + (st ? c.sv[1] : 0);
      this.e.set(Math.atan(ty), Math.atan2(-tx, -tz) + c.yaw, 0); c.hx = -Math.sin(this.e.y); c.hz = -Math.cos(this.e.y); this.m.compose(this.p.set(c.x, c.y, c.z), this.q.setFromEuler(this.e), this.one); // sólo se dibujan los que pueden verse
      const dx = c.x - px, dz = c.z - pz, d2 = dx * dx + dz * dz, front = -(dx * player.m[2] + dz * player.m[8]) > -8; if (d2 > (front ? 340 * 340 : 110 * 110)) continue;
      const im = this.im[c.k], n = cnt[c.k]++; im.setMatrixAt(n, this.m); im.geometry.attributes.iC.array.set([c.col[0], c.col[1], c.col[2], +c.braking], n * 4); im.geometry.attributes.iD.array.set([-(c.dx || 0), -(c.dz || 0), c.dent || 0, 0], n * 4);
    }
    this.im.forEach((im, k) => { im.count = cnt[k]; im.visible = cnt[k] > 0; im.instanceMatrix.needsUpdate = im.geometry.attributes.iC.needsUpdate = im.geometry.attributes.iD.needsUpdate = true; });
  }
}
