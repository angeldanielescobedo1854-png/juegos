// Tráfico: vehículos que siguen carril, mantienen distancia, reaccionan a colisiones y frenan ante el jugador.
import * as THREE from 'three';
import { rng, clamp } from '../core/math.js';
const COL = [0xb8bcc0, 0x0c0d10, 0x74797e, 0x5c1012, 0x122a52, 0xd8d8d4, 0x2c3a33];
export class Traffic {
  constructor(t, kit, n, group) {
    this.t = t; this.cars = []; const R = rng(3), per = [0, 0]; for (let i = 0; i < n; i++) per[i % 2]++;
    this.im = kit.geos.map((g0, k) => { const g = g0.clone(), c = new Float32Array(Math.max(per[k], 1) * 4); g.setAttribute('iC', new THREE.InstancedBufferAttribute(c, 4)); const m = new THREE.InstancedMesh(g, kit.mat, Math.max(per[k], 1)); m.count = per[k]; m.castShadow = true; m.frustumCulled = false; group.add(m); return m; });
    const c = new THREE.Color(); for (let i = 0; i < n; i++) { const dir = i % 3 === 2 ? 1 : i % 3 === 1 ? -1 : 1, lane = t.c.lanes > 1 ? (i % 2 ? .75 : .27) : .5; c.setHex(COL[(R() * COL.length) | 0]); const k = i % 2, id = this.cars.filter(q => q.k === k).length; this.cars.push({ k, id, col: [c.r, c.g, c.b], dir, lat: dir * t.half * lane, s: (i + 1) / (n + 1) * t.len, v: 14, want: 14 + R() * 7, x: 0, z: 0, tx: 0, tz: 1, vx: 0, vz: 0, y: 0, off: 0, yaw: 0, stun: 0 }); }
    this.o = {}; this.m = new THREE.Matrix4(); this.q = new THREE.Quaternion(); this.e = new THREE.Euler(0, 0, 0, 'YXZ'); this.p = new THREE.Vector3(); this.one = new THREE.Vector3(1, 1, 1);
  }
  update(dt, player, wet) {
    const t = this.t, L = t.len, cnt = [0, 0]; for (const c of this.cars) {
      let target = c.want * (1 - wet * .25); const P = t.pose(c.s, c.lat, this.o); target = Math.min(target, Math.sqrt(3.2 / Math.max(Math.abs(P.k), .001)));
      const gap = (s, lat, v) => { let d = (s - c.s) * c.dir; d = ((d % L) + L) % L; if (d > 0 && d < 45 && Math.abs(lat - c.lat) < 2) target = Math.min(target, Math.max(0, (d - 9) * .55 + Math.max(0, v) * .4)); };
      gap(player.o.s || 0, player.o.lat || 99, player.speed); for (const q of this.cars) if (q !== c && q.dir === c.dir) gap(q.s, q.lat, q.v);
      if (c.hit) { c.hit = false; c.stun = 2.5; c.sv = [c.vx - P.tx * c.v * c.dir, c.vz - P.tz * c.v * c.dir]; c.ox = c.ox || 0; c.oz = c.oz || 0; c.v *= .7; }
      if (c.stun > 0) { c.stun -= dt; target = 0; const d = Math.exp(-2.2 * dt); c.ox += c.sv[0] * dt; c.oz += c.sv[1] * dt; c.sv[0] *= d; c.sv[1] *= d; c.yaw += (c.sv[0] * P.tz - c.sv[1] * P.tx) * dt * .12; } else if (c.ox || c.oz || c.yaw) { const d = Math.exp(-.8 * dt); c.ox *= d; c.oz *= d; c.yaw *= d; }
      const a = clamp(target - c.v, -7 * dt, 2.4 * dt); c.braking = a < -3 * dt; c.v += a; c.s = (c.s + c.v * c.dir * dt + L) % L; t.pose(c.s, c.lat, P);
      c.x = P.x + (c.ox || 0); c.z = P.z + (c.oz || 0); c.y = P.y; c.tx = P.tx * c.dir; c.tz = P.tz * c.dir; c.vx = c.tx * c.v + (c.stun > 0 ? c.sv[0] : 0); c.vz = c.tz * c.v + (c.stun > 0 ? c.sv[1] : 0);
      this.e.set(Math.atan(P.ty) * c.dir, Math.atan2(-c.tx, -c.tz) + c.yaw, 0); this.m.compose(this.p.set(c.x, c.y, c.z), this.q.setFromEuler(this.e), this.one); // sólo se envían a la GPU los autos que pueden verse (delante, o cerca para el espejo)
      const dx = c.x - player.p[0], dz = c.z - player.p[2], d2 = dx * dx + dz * dz, front = -(dx * player.m[2] + dz * player.m[8]) > -8; if (d2 > (front ? 420 * 420 : 130 * 130)) continue;
      const im = this.im[c.k], n = cnt[c.k]++; im.setMatrixAt(n, this.m); im.geometry.attributes.iC.array.set([c.col[0], c.col[1], c.col[2], +c.braking], n * 4);
    }
    this.im.forEach((im, k) => { im.count = cnt[k]; im.visible = cnt[k] > 0; im.instanceMatrix.needsUpdate = im.geometry.attributes.iC.needsUpdate = true; });
  }
}
