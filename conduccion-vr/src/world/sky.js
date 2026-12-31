// Cielos fotográficos, iluminación por imagen y transiciones suaves entre ambientes.
import * as THREE from 'three';
import { G, raw } from '../core/fx.js';
import { lerp, smooth } from '../core/math.js';
// sun: intensidad solar, amb: luz ambiental, fog: densidad, fall: caída con la altura, wet/rain 0..1, night 0..1
export const SKIES = {
  amanecer: { name: 'Amanecer', sun: 3.4, amb: .85, fog: .0011, fall: .018, wet: .15, rain: 0, night: .12, exp: 1.0 },
  dia: { name: 'Día despejado', sun: 4.6, amb: 1.15, fog: .00022, fall: .004, wet: 0, rain: 0, night: 0, exp: 1.0 },
  atardecer: { name: 'Atardecer', sun: 3.6, amb: .62, fog: .0006, fall: .01, wet: .1, rain: 0, night: .35, exp: 1.02 },
  niebla: { name: 'Niebla', sun: .35, amb: 1.05, fog: .011, fall: .012, wet: .35, rain: 0, night: .3, exp: 1.0 },
  lluvia: { name: 'Lluvia', sun: .12, amb: .62, fog: .0024, fall: .004, wet: 1, rain: 1, night: .55, exp: 1.0 },
  noche: { name: 'Noche', sun: .22, amb: .075, fog: .0008, fall: .006, wet: .0, rain: 0, night: 1, exp: 1.05 },
};
export const ORDER = ['amanecer', 'dia', 'atardecer', 'noche', 'niebla', 'lluvia'];
const FACES = ['vec3(1.,-q.y,-q.x)', 'vec3(-1.,-q.y,q.x)', 'vec3(q.x,1.,q.y)', 'vec3(q.x,-1.,-q.y)', 'vec3(q.x,-q.y,1.)', 'vec3(-q.x,-q.y,-1.)'];
const FS = `varying vec2 vUv; uniform samplerCube a,b; uniform float m,k,l; uniform int f; void main(){ vec2 q=vUv*2.-1.; vec3 d=${FACES.slice(0, 5).map((x, i) => `f==${i}?${x}:`).join('')}${FACES[5]}; gl_FragColor=vec4(mix(textureLod(a,d,l).rgb,textureLod(b,d,l).rgb,m)*k,1.); }`;
export class Sky {
  constructor(renderer, scene, assets) {
    this.r = renderer; this.s = scene; this.as = assets; this.pm = new THREE.PMREMGenerator(renderer); this.cache = {}; this.t = 1; this.dur = 1; this.cur = null; this.rain = 0;
    this.mat = raw({ side: THREE.BackSide, depthWrite: false, toneMapped: false, uniforms: { a: { value: null }, b: { value: null }, m: { value: 0 }, flash: { value: 0 } },
      vertexShader: 'varying vec3 d; void main(){ d=position; vec4 p=projectionMatrix*mat4(mat3(viewMatrix))*vec4(position,1.); gl_Position=p.xyww; }',
      fragmentShader: `varying vec3 d; uniform sampler2D a,b; uniform float m,flash; void main(){ vec3 n=normalize(d); float el=asin(clamp(n.y,-1.,1.))/3.14159265; vec2 u=vec2(atan(n.z,n.x)/6.2831853+.5,1.-clamp((.5-el)/.55566,0.,.998));
        vec3 c=mix(texture2D(a,u).rgb,texture2D(b,u).rgb,m); float s=max(dot(n,uSunDir),0.); s*=s; float h=clamp(uFog.x*70.,.0,1.); float f=exp(-max(n.y,0.)*mix(26.,3.2,h))*mix(.75,1.,h); if(n.y<0.) f=1.; c=mix(c,mix(uFogCol,uFogSun,s*s),f); gl_FragColor=vec4(c+flash,1.); }` });
    this.mesh = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 32), this.mat); this.mesh.frustumCulled = false; this.mesh.renderOrder = 50; scene.add(this.mesh);
    this.sun = new THREE.DirectionalLight(0xffffff, 1); this.sun.target = new THREE.Object3D(); scene.add(this.sun, this.sun.target);
    this.mix = new THREE.ShaderMaterial({ uniforms: { a: { value: null }, b: { value: null }, m: { value: 0 }, k: { value: 1 }, l: { value: 0 }, f: { value: 0 } }, vertexShader: 'varying vec2 vUv; void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}', fragmentShader: FS, depthTest: false, depthWrite: false });
    this.q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.mix); this.q.frustumCulled = false; this.qs = new THREE.Scene(); this.qs.add(this.q); this.cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); this.P = {};
  }
  async load(n) {
    if (this.cache[n]) return this.cache[n]; this.meta ||= await (await fetch('assets/sky/sky.json')).json();
    const [tex, hdr] = await Promise.all([this.as.texture(`sky/${n}.jpg`, { mips: false, cap: false }), this.as.hdr.loadAsync(`assets/sky/${n}.hdr`)]); tex.wrapT = THREE.ClampToEdgeWrapping; hdr.mapping = THREE.EquirectangularReflectionMapping; const rt = this.pm.fromEquirectangular(hdr); hdr.dispose(); return this.cache[n] = { tex, rt, ...this.meta[n], ...SKIES[n], id: n };
  }
  async go(n, dur = 0) {
    const N = await this.load(n); if (!this.out) { this.out = this.pm._allocateTarget(); this.s.environment = this.out.texture; }
    this.from = this.cur || N; this.cur = N; this.dur = Math.max(dur, .001); this.t = 0; this.tick = 0; this.start = { ...this.P }; if (!dur || !this.start.exp) this.start = null; this.update(dur ? 0 : 1, true);
    if (dur) for (const k in this.cache) if (this.cache[k] !== this.from && this.cache[k] !== N) { this.cache[k].rt.dispose(); this.as.free(`sky/${k}.jpg`); delete this.cache[k]; }
  }
  update(dt, force) {
    const A = this.from, B = this.cur; if (!B) return; if (this.t >= 1 && !force) return; this.t = Math.min(1, this.t + dt / this.dur); const k = smooth(0, 1, this.t), a = this.start || B, P = this.P;
    for (const q of ['sun', 'amb', 'fog', 'fall', 'wet', 'rain', 'night', 'exp']) P[q] = lerp(this.start ? a[q] : B[q], B[q], q === 'wet' && B.wet < (a.wet || 0) ? k * k : k);
    const u = this.mat.uniforms; u.a.value = A.tex; u.b.value = B.tex; u.m.value = k;
    // el sol se atenúa a mitad de la transición para que las sombras no salten
    const da = new THREE.Vector3(...this.meta[A.id].sun), db = new THREE.Vector3(...this.meta[B.id].sun); G.uSunDir.value.copy(da).lerp(db, k).normalize(); const L = this.lightDir ||= new THREE.Vector3(); L.copy(G.uSunDir.value); L.y = Math.max(L.y, .13); L.normalize();
    const ca = new THREE.Color(...A.sunCol), cb = new THREE.Color(...B.sunCol); this.sun.color.copy(ca).lerp(cb, k); this.sun.intensity = P.sun;
    const v = (x, y) => [0, 1, 2].map(i => lerp(x[i], y[i], k)); G.uFogCol.value.set(...v(A.fogC || this.meta[A.id].fog, this.meta[B.id].fog)); G.uFogSun.value.set(...v(this.meta[A.id].fogSun, this.meta[B.id].fogSun));
    G.uFog.value.set(P.fog, P.fall, this.baseY || 0, 0); G.uWet.value = P.wet; G.uNight.value = P.night; const sk = v(A.skyCol, B.skyCol);
    G.uSunCol.value.copy(this.sun.color).multiplyScalar(P.sun); G.uSkyCol.value.setRGB(...sk).multiplyScalar(P.amb * 1.15); G.uGndCol.value.setRGB(.30, .29, .22).multiplyScalar(P.amb);
    this.s.environmentIntensity = 1; this.r.toneMappingExposure = P.exp; this.rain = P.rain;
    if (force || this.t >= 1 || ++this.tick % 6 === 0) { const m = this.mix.uniforms, R = this.out, M = R.texture.mipmaps; m.a.value = A.rt.texture; m.b.value = B.rt.texture; m.m.value = k; m.k.value = P.amb; const o = this.r.getRenderTarget(), ac = this.r.autoClear; this.r.autoClear = false;
      for (let l = 0; l < M.length; l++) { R.viewport.set(0, 0, M[l].width, M[l].height); m.l.value = l; for (let f = 0; f < 6; f++) { m.f.value = f; this.r.setRenderTarget(R, f, l); this.r.render(this.qs, this.cam); } } this.r.autoClear = ac; this.r.setRenderTarget(o); }
  }
  /** Coloca la luz y la cámara de sombras alrededor del auto, ajustada a texeles. */
  follow(p, size, map) { const s = this.sun, L = this.lightDir; s.target.position.copy(p); if (map) { const c = s.shadow.camera, t = size * 2 / map; _x.set(0, 1, 0).cross(L).normalize(); _y.crossVectors(L, _x); const a = p.dot(_x), b = p.dot(_y); s.target.position.addScaledVector(_x, Math.round(a / t) * t - a).addScaledVector(_y, Math.round(b / t) * t - b); } s.position.copy(s.target.position).addScaledVector(L, 90); s.target.updateMatrixWorld(); s.updateMatrixWorld(); }
}
const _x = new THREE.Vector3(), _y = new THREE.Vector3();
