// Mundo abierto: une el flujo de trozos con vegetación, tráfico, agua, luminarias y precipitación.
import * as THREE from 'three';
import { Track, SCEN, CITY, SEA, woods } from './track.js'; import { materials } from './terrain.js'; import { Forest } from './vegetation.js'; import { cityKit } from './city.js'; import { Stream } from './stream.js'; import { Solids } from '../physics/vehicle.js'; import { Traffic } from '../cars/traffic.js'; import { G, LAMPS, raw } from '../core/fx.js'; import { Street, streetKit } from './street.js'; import { Particles } from './particles.js'; import { S, Q, dmgQ } from '../core/settings.js'; import { smooth, damp } from '../core/math.js';
let TRACK = null; // el trazado no cambia: se calcula una vez
export class World {
  static async create(as, kit, progress) {
    const w = new World(); w.group = new THREE.Group(); w.solids = new Solids(); const step = async (p, t) => { progress(p, t); await new Promise(r => requestAnimationFrame(() => setTimeout(r, 0))); };
    await step(.08, 'Trazando la isla'); w.track = TRACK ||= new Track(); await step(.2, 'Cargando materiales'); const [mats, city] = await Promise.all([materials(w.track, as), cityKit(as)]); w.forest = new Forest(as, w.group); await w.forest.build(); const kit2 = streetKit(); w.stream = new Stream(w.track, mats, city, w.group, w.solids, w.forest, Q(), kit2); w.street = new Street(w, kit2, dmgQ().props); w.fx = new Particles(dmgQ().parts); w.group.add(w.fx.mesh);
    if (S.traffic) w.traffic = new Traffic(w.track, kit, S.traffic, w.group); w.rain(); w.water(); w.lampT = 0; return w;
  }
  setDamage() { const q = dmgQ(); this.street.props.max = q.props; if (this.fx.n !== q.parts) { this.group.remove(this.fx.mesh); this.fx.mesh.geometry.dispose(); this.fx = new Particles(q.parts); this.group.add(this.fx.mesh); } }
  /** Prepara los alrededores de un punto */
  async go(x, z, progress) { const p = new THREE.Vector3(x, 0, z); await this.stream.prime(p, progress); this.forest.last.x = 1e9; this.fy = null; if (this.traffic) { for (const c of this.traffic.cars) c.off = true; this.newT = true; } }
  /** Nombre del lugar y del siguiente cruce */
  place(p) { let b = null, d = 1e9; for (const n of this.track.nodes) { const q = Math.hypot(n.x - p.x, n.z - p.z); if (q < d) { d = q; b = n; } } return Math.max(Math.abs(p.x - CITY.x), Math.abs(p.z - CITY.z)) < CITY.r + 60 ? 'Ciudad' : b.name; }
  water() {
    const g = new THREE.CircleGeometry(1, 40).rotateX(-Math.PI / 2), m = raw({ vertexShader: 'varying vec3 vW; void main(){ vec3 p=vec3(cameraPosition.x,0.,cameraPosition.z)+vec3(position.x,0.,position.z)*15000.; vW=p-cameraPosition; gl_Position=projectionMatrix*viewMatrix*vec4(p,1.); }',
      fragmentShader: `varying vec3 vW; void main(){ vec3 w=vW; float d=length(w); vec3 v=w/d; vec2 u=w.xz+cameraPosition.xz; float f=smoothstep(900.,30.,d); vec2 a=u*.21+vec2(uTime*.35,uTime*.2),b=u*.047-vec2(uTime*.13,-uTime*.1); float e=.35; vec2 n=vec2(vnoise(a+vec2(e,0.))-vnoise(a-vec2(e,0.)),vnoise(a+vec2(0.,e))-vnoise(a-vec2(0.,e)))*.16*f+vec2(vnoise(b+vec2(e,0.))-vnoise(b-vec2(e,0.)),vnoise(b+vec2(0.,e))-vnoise(b-vec2(0.,e)))*.12; vec3 N=normalize(vec3(-n.x,1.,-n.y)); float F=.03+.97*pow(1.-clamp(dot(N,-v),0.,1.),5.); vec3 r=reflect(v,N); r.y=abs(r.y);
        vec3 sk=mix(uFogCol,uSkyCol*.55,smoothstep(0.,.5,r.y)); vec3 c=mix(vec3(.010,.042,.052)*(uSkyCol*.9+uSunCol*.10),sk,clamp(F*.85,0.,1.)); c+=uSunCol*pow(max(dot(r,uSunDir),0.),220.)*.7; c+=uSunCol*pow(max(dot(r,uSunDir),0.),24.)*.02; gl_FragColor=vec4(c,1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
        gl_FragColor.rgb=applyFog(gl_FragColor.rgb,w); }` }); this.sea = new THREE.Mesh(g, m); this.sea.position.y = SEA; this.sea.frustumCulled = false; this.sea.renderOrder = 12; this.group.add(this.sea);
  }
  rain() {
    const n = Q().rain, g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); const a = new Float32Array(n * 3); for (let i = 0; i < a.length; i++) a[i] = Math.random(); g.setAttribute('iO', new THREE.InstancedBufferAttribute(a, 3)); g.instanceCount = n;
    this.ru = { uV: { value: new THREE.Vector3() }, uAcc: { value: new THREE.Vector3() }, uInv: { value: new THREE.Matrix4() }, uA: { value: 0 }, uIn: { value: 1 } };
    const m = raw({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: this.ru, vertexShader: `attribute vec3 iO; uniform vec3 uV,uAcc; varying vec3 vW; varying float vY; void main(){ vec3 B=vec3(26.,14.,26.); vec3 p=mod(iO*B-cameraPosition-uAcc,B)-B*.5+vec3(0.,2.,0.); vec3 d=normalize(uV)*min(length(uV)*.022,1.1); vec3 v=normalize(p); vec3 s=normalize(cross(d,v))*max(.0022,length(p)*.0011); p+=d*position.y+s*position.x; vW=p; vY=position.y; gl_Position=projectionMatrix*viewMatrix*vec4(p+cameraPosition,1.); }`,
      fragmentShader: `varying vec3 vW; varying float vY; uniform mat4 uInv; uniform float uA,uIn; void main(){ vec3 q=(uInv*vec4(vW+cameraPosition,1.)).xyz; if(uIn>.5&&abs(q.x)<1.05&&abs(q.z)<2.3&&q.y<1.3) discard; float hl=0.; vec3 L; if(uHLi>0.) hl=headBeam(vW+cameraPosition,L)*.05; gl_FragColor=vec4(uFogCol*.9+.12+hl,uA*(.20+min(hl,.5))*sin(vY*3.14)); }` });
    this.rm = new THREE.Mesh(g, m); this.rm.frustumCulled = false; this.rm.renderOrder = 70; this.rm.visible = false; this.group.add(this.rm); this.acc = new THREE.Vector3();
  }
  update(dt, car, veh, sky, inside) {
    const p = car.group.position, t = this.track, o = veh.o; this.stream.update(p, [veh.v[0], veh.v[2]], 2); if (this.traffic) { this.traffic.update(dt, veh, sky.P.wet, this.newT); this.newT = false; veh.cars = this.traffic.cars; } this.forest.update(p);
    this.fy = this.fy == null ? p.y : damp(this.fy, p.y, .25, dt); G.uFog.value.z = this.fy; // la niebla acompaña la altitud
    const sd = o.i >= 0 && Math.abs(o.lat) < o.h + 3 ? t.at(t.tsd, o.i, o.f) : -60, tun = this.tunnel = smooth(-2, 6, sd), deep = smooth(0, 28, sd), ls = o.i >= 0 ? o.s - t.edges[o.e].i0 * t.ds : 0;
    const shade = o.i >= 0 && !Q().shadow && !t.edges[o.e].city && woods(p.x, p.z) > .75 ? .72 + .28 * Math.sin(ls * .21) * Math.sin(ls * .083 + 1) : 1; G.uCarSun.value = (1 - tun) * shade; G.uCarAmb.value = 1 - .93 * deep; G.uCarTun.value = tun * (.62 + .38 * Math.cos(ls / 12 * 6.2832 + 3.14)) + (1 - tun) * G.uNight.value * (this.lampN || 0) * .32;
    const rv = this.ru; const A = sky.rain * (1 - tun); this.rm.visible = A > .02; rv.uA.value = A; rv.uV.value.set(1.2 - veh.v[0], -9.5 - veh.v[1] * 0, .6 - veh.v[2]).multiplyScalar(-1); this.acc.x -= 1.2 * dt; this.acc.y += 9.5 * dt; this.acc.z -= .6 * dt; rv.uAcc.value.copy(this.acc); rv.uInv.value.copy(car.group.matrixWorld).invert(); rv.uIn.value = 1;
    if ((this.lampT -= dt) < 0) { this.lampT = .12; const f = veh.speed > 0 ? 16 : 0, e = car.group.matrixWorld.elements, cx = p.x - e[8] * f, cz = p.z - e[10] * f, B = this.near ||= Array.from({ length: LAMPS + 1 }, () => [0, 0, 0, 1e9]); for (const b of B) b[3] = 1e9; let m = 1e9; for (const it of this.stream.items.values()) if (it.lamps && it.d < 90) { const l = it.lamps; for (let i = 0; i < l.length; i += 3) { const d = (l[i] - cx) ** 2 + (l[i + 2] - cz) ** 2; m = Math.min(m, (l[i] - p.x) ** 2 + (l[i + 2] - p.z) ** 2); if (d >= B[LAMPS][3] || d > 6400) continue; const b = B[LAMPS]; b[0] = l[i]; b[1] = l[i + 1]; b[2] = l[i + 2]; b[3] = d; for (let k = LAMPS; k && B[k][3] < B[k - 1][3]; k--) [B[k], B[k - 1]] = [B[k - 1], B[k]]; } }
      this.lampN = 60 / (60 + m); const far = Math.min(B[LAMPS][3], 6400); for (let i = 0; i < LAMPS; i++) { const l = B[i]; G.uLamp.value[i].set(l[0], l[1], l[2], l[3] < 1e8 ? smooth(far, far * .55, l[3]) : 0); } }
  }
  dispose(scene) { this.stream.dispose(); scene.remove(this.group); this.group.traverse(o => { o.geometry?.dispose(); if (o.material && !o.material.shared) o.material.dispose?.(); }); }
}
export { SCEN };
