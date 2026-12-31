// Reúne trazado, terreno, vegetación, ciudad, tráfico, luminarias y precipitación.
import * as THREE from 'three';
import { Track } from './track.js'; import { buildTerrain } from './terrain.js'; import { Forest } from './vegetation.js'; import { buildCity } from './city.js'; import { Solids } from '../physics/vehicle.js'; import { Traffic } from '../cars/traffic.js'; import { G, LAMPS, raw } from '../core/fx.js'; import { S, Q } from '../core/settings.js'; import { smooth } from '../core/math.js';
export class World {
  static async create(id, as, kit, progress) {
    const w = new World(); w.id = id; w.group = new THREE.Group(); w.solids = new Solids(); const step = async (p, t) => { progress(p, t); await new Promise(r => requestAnimationFrame(() => setTimeout(r, 0))); };
    await step(.15, 'Trazando la carretera'); w.track = new Track(id); await step(.3, 'Modelando el terreno'); w.mats = await buildTerrain(w.track, as, w.group);
    if (w.track.city) { await step(.55, 'Construyendo la ciudad'); w.city = await buildCity(w.track, as, w.group, w.solids, w.mats); } await step(.7, 'Plantando árboles'); w.forest = new Forest(w.track, as, w.group, w.solids); await w.forest.build();
    await step(.85, 'Poniendo tráfico'); if (S.traffic) w.traffic = new Traffic(w.track, kit, S.traffic, w.group); w.rain(); w.lampT = 0; return w;
  }
  rain() {
    const n = Q().rain, g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); const a = new Float32Array(n * 3); for (let i = 0; i < a.length; i++) a[i] = Math.random(); g.setAttribute('iO', new THREE.InstancedBufferAttribute(a, 3)); g.instanceCount = n;
    this.ru = { uV: { value: new THREE.Vector3() }, uAcc: { value: new THREE.Vector3() }, uInv: { value: new THREE.Matrix4() }, uA: { value: 0 }, uIn: { value: 1 } };
    const m = raw({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: this.ru, vertexShader: `attribute vec3 iO; uniform vec3 uV,uAcc; varying vec3 vW; varying float vY; void main(){ vec3 B=vec3(26.,14.,26.); vec3 p=mod(iO*B-cameraPosition-uAcc,B)-B*.5+vec3(0.,2.,0.); vec3 d=normalize(uV)*min(length(uV)*.022,1.1); vec3 v=normalize(p); vec3 s=normalize(cross(d,v))*max(.0022,length(p)*.0011); p+=d*position.y+s*position.x; vW=p; vY=position.y; gl_Position=projectionMatrix*viewMatrix*vec4(p+cameraPosition,1.); }`,
      fragmentShader: `varying vec3 vW; varying float vY; uniform mat4 uInv; uniform float uA,uIn; void main(){ vec3 q=(uInv*vec4(vW+cameraPosition,1.)).xyz; if(uIn>.5&&abs(q.x)<1.05&&abs(q.z)<2.3&&q.y<1.3) discard; float hl=0.; vec3 L; if(uHLi>0.) hl=headBeam(vW+cameraPosition,L)*.05; gl_FragColor=vec4(uFogCol*.9+.12+hl,uA*(.20+min(hl,.5))*sin(vY*3.14)); }` });
    this.rm = new THREE.Mesh(g, m); this.rm.frustumCulled = false; this.rm.renderOrder = 70; this.rm.visible = false; this.group.add(this.rm); this.acc = new THREE.Vector3();
  }
  update(dt, car, veh, sky, inside) {
    const p = car.group.position, t = this.track, o = veh.o; if (this.traffic) { this.traffic.update(dt, veh, sky.P.wet); veh.cars = this.traffic.cars; } this.forest.update(p, o.s || 0);
    const tun = o.i >= 0 && Math.abs(o.lat) < t.half + 3 && t.tunR.length ? Math.max(0, ...t.tunR.map(([a, b]) => { const s = o.s / t.ds; return Math.min(smooth(a - 1, a + 3, s), smooth(b + 1, b - 3, s)); })) : 0; this.tunnel = tun; const deep = tun ? Math.max(...t.tunR.map(([a, b]) => { const s = o.s / t.ds; return Math.min(smooth(a, a + 14, s), smooth(b, b - 14, s)); })) : 0;
    const shade = this.id === 'bosque' ? .55 + .45 * Math.sin(o.s * .21) * Math.sin(o.s * .083 + 1) : 1; G.uCarSun.value = (1 - tun) * (Q().shadow ? 1 : shade); G.uCarAmb.value = 1 - .93 * deep; { const n = this.city && this.lampN || 0; G.uCarTun.value = tun * (.62 + .38 * Math.cos(o.s / 12 * 6.2832 + 3.14)) + (1 - tun) * G.uNight.value * n * .32; }
    const rv = this.ru; const A = sky.rain * (1 - tun); this.rm.visible = A > .02; rv.uA.value = A; rv.uV.value.set(1.2 - veh.v[0], -9.5 - veh.v[1] * 0, .6 - veh.v[2]).multiplyScalar(-1); this.acc.x -= 1.2 * dt; this.acc.y += 9.5 * dt; this.acc.z -= .6 * dt; rv.uAcc.value.copy(this.acc); rv.uInv.value.copy(car.group.matrixWorld).invert(); rv.uIn.value = inside ? 1 : 1;
    if (this.city && (this.lampT -= dt) < 0) { this.lampT = .12; const f = veh.speed > 0 ? 1 : 0, cx = p.x - car.group.matrixWorld.elements[8] * 16 * f, cz = p.z - car.group.matrixWorld.elements[10] * 16 * f; const L = this.city.lamps.map((l, i) => [i, (l[0] - cx) ** 2 + (l[2] - cz) ** 2]).sort((a, b) => a[1] - b[1]); { let m = 1e9; for (const l of this.city.lamps) m = Math.min(m, (l[0] - p.x) ** 2 + (l[2] - p.z) ** 2); this.lampN = 60 / (60 + m); } for (let i = 0; i < LAMPS; i++) { const l = this.city.lamps[L[i][0]]; G.uLamp.value[i].set(l[0], l[1], l[2], smooth(L[LAMPS][1], L[LAMPS][1] * .55, L[i][1])); } } else if (!this.city) G.uLamp.value.forEach(v => { v.w = 0; });
  }
  dispose(scene) { scene.remove(this.group); this.group.traverse(o => { o.geometry?.dispose(); if (o.material && !o.material.shared) o.material.dispose?.(); }); }
}
