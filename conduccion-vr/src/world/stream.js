// Flujo del mapa: decide qué trozos hacen falta alrededor del auto, los pide al hilo de fondo,
// los sube a la GPU con un tope de tiempo por cuadro y descarta los que quedan atrás.
import * as THREE from 'three';
import { DS, HALF, CITY } from './track.js';
import { TILE, LV, GRASS, GEN, segs, segR } from './gen.js';
import { portal } from './terrain.js';
const _m = new THREE.Matrix4(), _q = new THREE.Quaternion(), _p = new THREE.Vector3(), _s = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0);
/** Objetos repetidos: una sola malla instanciada que se rellena con los trozos cargados */
class Pool {
  constructor(group, parts, n, write, { far = 1e9, cast = false, attr = null, order = 3 } = {}) { this.n = n; this.write = write; this.far = far; this.src = new Map(); this.cap = 0; this.group = group; this.parts = parts; this.cast = cast; this.attr = attr; this.order = order; this.ms = []; this.dirty = false; this.count = 0; }
  set(k, a) { if (a?.length) { this.src.set(k, a); this.dirty = true; } } del(k) { if (this.src.delete(k)) this.dirty = true; }
  grow(c) { this.cap = Math.ceil(c * 1.35) + 16; for (const m of this.ms) { this.group.remove(m); m.dispose(); m.geometry.dispose(); } this.ms = this.parts.map(([g0, mat, cast]) => { const g = g0.clone(); if (this.attr) for (const k in this.attr) g.setAttribute(k, new THREE.InstancedBufferAttribute(new Float32Array(this.cap * this.attr[k]), this.attr[k])); const m = new THREE.InstancedMesh(g, mat, this.cap); m.frustumCulled = false; m.castShadow = this.cast; m.renderOrder = this.order; m.matrixAutoUpdate = m.matrixWorldAutoUpdate = false; this.group.add(m); return m; }); }
  fill(p) {
    this.dirty = false; let c = 0; const f2 = this.far * this.far, n = this.n; for (const a of this.src.values()) for (let i = 0; i < a.length; i += n) if (this.far > 1e8 || (a[i] - p.x) ** 2 + (a[i + 2] - p.z) ** 2 < f2) c++; if (c > this.cap || !this.ms.length && c) this.grow(c); this.count = c; if (!this.ms.length) return; c = 0; const at = this.attr ? this.ms[0].geometry.attributes : null, arr = this.ms[0].instanceMatrix.array;
    for (const a of this.src.values()) for (let i = 0; i < a.length; i += n) { if (this.far < 1e8 && (a[i] - p.x) ** 2 + (a[i + 2] - p.z) ** 2 >= f2) continue; this.write(a, i, _m, at, c); _m.toArray(arr, c++ * 16); }
    this.ms.forEach((m, k) => { if (k) m.instanceMatrix.array.set(arr.subarray(0, c * 16)); m.count = c; m.visible = c > 0; m.instanceMatrix.needsUpdate = true; if (at && !k) for (const q in this.attr) at[q].needsUpdate = true; });
  }
}
export class Stream {
  constructor(track, mats, city, group, solids, forest, q, kit) {
    Object.assign(this, { t: track, M: mats, group, solids, forest, q }); this.items = new Map(); this.queue = []; this.done = []; this.inflight = 0; this.last = new THREE.Vector3(1e9, 0, 0); this.seq = 0; this.time = 0; this.stats = { made: 0, freed: 0, max: 0 }; this.v = [0, 0];
    this.R = { road: q.viewRoad, wood: Math.max(q.treeFar, 300), block: q.viewCity, split: q.viewRoad / 930 };
    const yaw = (a, i, m) => m.makeRotationY(a[i + 3]).setPosition(a[i], a[i + 1], a[i + 2]), metal = mats.metal, P = this.pools = {
      post: new Pool(group, [[new THREE.BoxGeometry(.12, 1, .09), metal]], 4, yaw, { far: 260 }), pole: new Pool(group, [[new THREE.CylinderGeometry(.035, .035, 1, 5, 1, true).translate(0, .5, 0), metal]], 4, (a, i, m) => m.makeScale(1, a[i + 3], 1).setPosition(a[i], a[i + 1], a[i + 2]), { far: 300 }),
      pier: new Pool(group, [[new THREE.CylinderGeometry(1.1, 1.3, 1, 12, 1, true).translate(0, -.5, 0), mats.pave]], 4, (a, i, m) => m.makeScale(1, a[i + 3], 1).setPosition(a[i], a[i + 1], a[i + 2])), lamp: new Pool(group, city.lamp, 4, yaw, { far: 420, cast: true }), tlamp: new Pool(group, [[new THREE.BoxGeometry(.5, .08, 1.6), mats.emi]], 4, yaw), portal: new Pool(group, [[portal(4.1), mats.pave]], 4, yaw, { cast: true }), portalW: new Pool(group, [[portal(7.4), mats.pave]], 4, yaw, { cast: true }),
      house: new Pool(group, [[city.box, city.mat]], 9, (a, i, m, at, c) => { const low = a[i + 5] < 9 ? 3 : 0; m.compose(_p.set(a[i], a[i + 1] - low, a[i + 2]), _q.setFromAxisAngle(UP, a[i + 6]), _s.set(a[i + 3], a[i + 5] + low, a[i + 4])); at.iS.array.set([a[i + 3], a[i + 5] + low, a[i + 4]], c * 3); at.iD.array.set([a[i + 7], a[i + 8]], c * 2); }, { attr: { iS: 3, iD: 2 }, cast: true, order: 6 }),
      roof: new Pool(group, [[city.roofG, city.roof]], 9, (a, i, m) => { const h = a[i + 5] < 9 ? a[i + 4] * .36 : 0; m.compose(_p.set(a[i], a[i + 1] + a[i + 5] - .05, a[i + 2]), _q.setFromAxisAngle(UP, a[i + 6]), h ? _s.set(a[i + 3], h, a[i + 4]) : _s.set(0, 0, 0)); }, { cast: true, order: 6 }) };
    for (const k in kit.g) P[k] = new Pool(group, [[kit.g[k], kit.mat]], 4, yaw, { far: k === 'cono' ? 160 : 230, cast: true });
    this.fillAt = new THREE.Vector3(1e9, 0, 0);
    this.segs = []; for (const e of track.edges) if (!e.city) for (let k = 0, n = segs(track, e); k < n; k++) { const [a, b] = segR(track, e, k), i = (a + b) >> 1; this.segs.push([track.x[i], track.z[i], (b - a) * DS / 2, e.id, k, 'r' + e.id + '_' + k]); }
    this.ports = track.edges.flatMap(e => (e.tu || []).flat().map(i => [track.x[i], track.z[i]])); this.start();
  }
  start() { try { const w = this.w = new Worker(new URL('./worker.js', import.meta.url), { type: 'module' }); w.onmessage = ({ data }) => { if (data.ready) { this.ready = true; return; } this.inflight--; const it = this.items.get(data.id); if (data.err) { console.error('trozo ' + data.id + ': ' + data.err); if (it) it.st = 'ok'; return; } if (it?.st === 'run') this.done.push([it, data.r]); }; w.onerror = () => { this.ready = false; this.w = null; this.inflight = 0; for (const it of this.items.values()) if (it.st === 'run') { it.st = 'q'; this.queue.unshift(it); } }; } catch { this.w = null; } }
  want(key, kind, args, d) { let it = this.items.get(key); if (!it) { it = { key, kind, args, d, st: 'q', objs: null, seen: this.seq }; this.items.set(key, it); this.queue.push(it); } it.d = d; it.seen = this.seq; return it; }
  /** Recalcula qué trozos se necesitan alrededor de (x,z) */
  plan(p) {
    this.seq++; const { x, z } = p, t = this.t, R = this.R, vx = this.v[0], vz = this.v[1], px = x + vx * 3, pz = z + vz * 3; // un poco por delante del auto
    this.inCity = Math.max(Math.abs(x - CITY.x), Math.abs(z - CITY.z)) < CITY.r; /* entre edificios casi no se ve el terreno */ this.show = new Set(); this.quad(LV, 0, 0, x, z, px, pz);
    for (const s of this.segs) { const d = Math.min(Math.hypot(s[0] - x, s[1] - z), Math.hypot(s[0] - px, s[1] - pz)) - s[2]; if (d < R.road || d < R.road * 1.15 && this.items.has(s[5])) this.want(s[5], 'road', [s[3], s[4]], d); }
    for (const n of t.nodes) { const d = Math.min(Math.hypot(n.x - x, n.z - z), Math.hypot(n.x - px, n.z - pz)) - (n.city ? 200 : 40); const nr = n.city ? Math.min(R.road, 700) : R.road; if (d < nr || d < nr * 1.15 && this.items.has('n' + n.id)) this.want('n' + n.id, n.city ? 'cross' : 'node', [n.id], d); }
    const ring = (T, r, k, kind, n) => { const a0 = Math.floor((x - r + HALF) / T), a1 = Math.floor((x + r + HALF) / T), b0 = Math.floor((z - r + HALF) / T), b1 = Math.floor((z + r + HALF) / T); for (let a = a0; a <= a1; a++) for (let b = b0; b <= b1; b++) { const cx = (a + .5) * T - HALF, cz = (b + .5) * T - HALF, d = Math.max(0, Math.hypot(Math.max(0, Math.abs(cx - x) - T / 2), Math.max(0, Math.abs(cz - z) - T / 2))); const key = k + a + '_' + b; if (d < r - T * .12 || d < r && this.items.has(key)) this.want(key, kind, [a, b, n], d + (k === 'g' ? 0 : 40)); } };
    ring(TILE, R.wood, 'w', 'wood', this.q.treeD); if (this.q.grass) ring(GRASS, 72, 'g', 'grass', this.q.grass);
    for (let j = 0; j < CITY.n - 1; j++) for (let i = 0; i < CITY.n - 1; i++) { const d = Math.hypot(CITY.x - CITY.r + (i + .5) * CITY.b - x, CITY.z - CITY.r + (j + .5) * CITY.b - z) - 110; if (d < R.block) this.want('b' + i + '_' + j, 'block', [i, j], d + 60); }
    for (const [k, it] of this.items) if (it.seen !== this.seq && !(it.kind === 'tile' && it.st === 'ok' && this.seq - it.seen < 40 && this.items.size < 900)) this.drop(k, it);
    this.queue = this.queue.filter(i => i.st === 'q'); this.queue.sort((a, b) => a.d - b.d); this.last.copy(p);
  }
  quad(lv, ix, iz, x, z, px, pz) { // devuelve true si la zona queda cubierta
    const size = TILE * 2 ** lv, x0 = ix * size - HALF, z0 = iz * size - HALF, dist = (a, b) => Math.hypot(Math.max(x0 - a, 0, a - x0 - size), Math.max(z0 - b, 0, b - z0 - size)), d = Math.min(dist(x, z), dist(px, pz)); let k = this.R.split * (this.inCity ? .5 : .9); if (lv === 1 && this.ports.some(p => p[0] > x0 - 40 && p[0] < x0 + size + 40 && p[1] > z0 - 40 && p[1] < z0 + size + 40)) k *= 2.1;
    const me = this.want(`t${lv}_${ix}_${iz}`, 'tile', [lv, ix, iz], d + lv * 25); if (lv && d < k * size && !me.empty) { const c = []; let all = true; for (const [a, b] of [[0, 0], [1, 0], [0, 1], [1, 1]]) { const s = size / 2; const it = this.want(`t${lv - 1}_${ix * 2 + a}_${iz * 2 + b}`, 'tile', [lv - 1, ix * 2 + a, iz * 2 + b], d + lv * 25); c.push([a, b]); if (it.st !== 'ok') all = false; } if (all) { for (const [a, b] of c) this.quad(lv - 1, ix * 2 + a, iz * 2 + b, x, z, px, pz); return; } }
    if (me.st === 'ok') this.show.add(me);
  }
  swap() { for (const it of this.items.values()) if (it.kind === 'tile' && it.objs) { const v = this.show.has(it); for (const m of it.objs) m.visible = v; } else if (it.objs) for (const m of it.objs) if (m.far) { const c = m.geometry.boundingSphere.center; m.visible = Math.hypot(c.x + m.position.x - this.last.x, c.z + m.position.z - this.last.z) - m.geometry.boundingSphere.radius < m.far; } }
  add(it, r) {
    it.st = 'ok'; this.stats.made++; if (r.empty) { it.empty = true; return; } const M = this.M, objs = it.objs = [], mk = (m, mat, order, cast, recv = true, far = 0) => { if (!m) return; const g = new THREE.BufferGeometry(); for (const k in m) k === 'index' ? g.setIndex(new THREE.BufferAttribute(m.index, 1)) : g.setAttribute(k, new THREE.BufferAttribute(m[k], m[k].length / (m.position.length / 3))); if (!g.attributes.uv) g.setAttribute('uv', NOUV(m.position.length / 3)); g.computeBoundingSphere(); const o = new THREE.Mesh(g, mat); o.position.set(r.ox, 0, r.oz); o.updateMatrix(); o.matrixWorld.copy(o.matrix); o.matrixAutoUpdate = o.matrixWorldAutoUpdate = false; o.renderOrder = order; o.far = far; o.castShadow = !!cast; o.receiveShadow = recv; this.group.add(o); objs.push(o); };
    if (it.kind === 'tile') { mk(r.ground, r.city ? M.groundC : M.ground, 8); for (const o of objs) o.visible = false; }
    else if (it.kind === 'road' || it.kind === 'node' || it.kind === 'cross') { mk(r.road, r.wide ? M.roadW : M.road, 5); mk(r.ground, r.city ? M.groundC : M.ground, 8); mk(r.metal, M.metal, 3, true, true, 420); mk(r.pave, M.pave, 3, true); for (const m of r.tunnel || []) mk(m, M.tunnel, 4, true, false); for (const m of r.lids || []) mk(m, M.ground, 8); mk(r.signs, M.sign, 4, true, true, 260); mk(r.boards, M.board, 4, true, true, 420); for (const k in r.inst) this.pools[k].set(it.key, r.inst[k]); if (r.houses?.length) { this.pools.house.set(it.key, r.houses); this.pools.roof.set(it.key, r.houses); } it.lamps = r.lamps?.length ? r.lamps : null; }
    else if (it.kind === 'block') { if (r.houses?.length) this.pools.house.set(it.key, r.houses); } if (r.trees?.length) this.forest.set(it.key, r.trees); if (r.grass) this.forest.setGrass(it.key, r.grass); if (r.solids?.length) this.solids.put(it.key, r.solids); this.onAdd?.(it, r);
  }
  drop(k, it) { this.items.delete(k); if (it.st === 'ok') { this.stats.freed++; for (const m of it.objs || []) { this.group.remove(m); m.geometry.dispose(); m.base?.dispose(); } for (const n in this.pools) this.pools[n].del(k); this.forest.del(k); this.solids.del(k); } it.st = 'x'; it.objs = null; }
  /** budget: milisegundos por cuadro para construir y subir trozos */
  update(p, v, budget = 2) {
    const t0 = performance.now(); this.v = v; const got = this.fresh; if ((this.last.x - p.x) ** 2 + (this.last.z - p.z) ** 2 > 144 || got) { this.fresh = false; this.plan(p); this.swap(); }
    if (this.w && this.ready) { while (this.inflight < 3 && this.queue.length) { const it = this.queue.shift(); if (it.st !== 'q') continue; it.st = 'run'; this.inflight++; this.w.postMessage({ id: it.key, kind: it.kind, args: it.args }); } }
    else do { if (!this.cur) { let it; while ((it = this.queue.shift()) && it.st !== 'q'); if (!it) break; it.st = 'run'; this.cur = [it, GEN[it.kind](this.t, ...it.args)]; } const s = this.cur[1].next(); if (s.done) { if (this.cur[0].st === 'run') this.done.push([this.cur[0], s.value]); this.cur = null; } } while (performance.now() - t0 < budget);
    let n = 0; while (this.done.length && (!n || performance.now() - t0 < budget)) { const [it, r] = this.done.shift(); if (it.st !== 'run') continue; this.add(it, r); n++; if (it.kind === 'tile') this.fresh = true; }
    if (Math.abs(this.fillAt.x - p.x) + Math.abs(this.fillAt.z - p.z) > 60) { this.fillAt.copy(p); for (const k in this.pools) if (this.pools[k].far < 1e8) this.pools[k].dirty = true; }
    for (const k in this.pools) if (this.pools[k].dirty && (budget > 5 || !n)) { this.pools[k].fill(p); if (budget < 5) break; } this.stats.max = Math.max(this.stats.max, performance.now() - t0);
  }
  get busy() { return this.queue.length + this.inflight + this.done.length + (this.cur ? 1 : 0) || this.fresh; }
  /** Carga todo lo de alrededor antes de empezar (o al viajar lejos) */
  async prime(p, progress = () => { }) { let top = 1; const t0 = performance.now(); this.last.x = 1e9; do { this.update(p, [0, 0], 14); const b = +this.busy || 0; top = Math.max(top, b); progress(1 - b / top); await new Promise(r => setTimeout(r, 0)); } while (this.busy && performance.now() - t0 < 40000); this.last.x = 1e9; this.update(p, [0, 0], 14); for (const k in this.pools) this.pools[k].fill(p); this.stats.max = 0; }
  dispose() { this.w?.terminate(); for (const [k, it] of this.items) this.drop(k, it); }
}
let uv0 = new Float32Array(4096); const NOUV = n => { if (uv0.length < n * 2) uv0 = new Float32Array(n * 3); return new THREE.BufferAttribute(uv0.subarray(0, n * 2), 2); };
