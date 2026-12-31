// Renderizado estereoscópico: dos cámaras reales → un objetivo MSAA → mallas de distorsión.
import * as THREE from 'three';
import { S, Q } from '../core/settings.js';
import { LENS, REF, lensMesh, eyeProjection } from './lens.js';
const VS = 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.,1.); }';
export class StereoRenderer {
  constructor(renderer) {
    this.r = renderer; this.res = 1; this.eyes = [new THREE.PerspectiveCamera(), new THREE.PerspectiveCamera()]; this.mono = new THREE.PerspectiveCamera(72, 1, .06, 6000);
    this.eyes.forEach((c, i) => { c.matrixAutoUpdate = false; c.layers.enable(1 + i); }); this.mono.matrixAutoUpdate = false; this.mono.layers.enable(1);
    this.pair = new THREE.ArrayCamera(this.eyes); this.pair.matrixAutoUpdate = this.pair.matrixWorldAutoUpdate = false; this.eyes.forEach(c => { c.viewport = new THREE.Vector4(); });
    this.ortho = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); this.scene = new THREE.Scene(); this.meshes = [];
    this.u = { t: { value: null }, b: { value: null }, uBloom: { value: 0 }, uv0: { value: new THREE.Vector4() }, ca: { value: 0 }, c: { value: new THREE.Vector2() }, gain: { value: 1 } };
    for (let e = 0; e < 2; e++) {
      const uniforms = { ...this.u, uv0: { value: new THREE.Vector4() }, c: { value: new THREE.Vector2() } };
      const m = new THREE.Mesh(new THREE.BufferGeometry(), new THREE.ShaderMaterial({ uniforms, depthTest: false, depthWrite: false, toneMapped: false, vertexShader: VS, fragmentShader: `
        varying vec2 vUv; uniform sampler2D t,b; uniform vec4 uv0; uniform float uBloom,ca,gain; uniform vec2 c;
        vec2 m(vec2 p){ return uv0.xy+clamp(p,.001,.999)*uv0.zw; }
        void main(){ vec2 d=vUv-c; vec3 q; if(ca>0.){ float r=dot(d,d)*ca; q=vec3(texture2D(t,m(vUv-d*r)).r,texture2D(t,m(vUv)).g,texture2D(t,m(vUv+d*r)).b); } else q=texture2D(t,m(vUv)).rgb;
          if(uBloom>0.) q+=texture2D(b,m(vUv)).rgb*uBloom;
          vec2 e=min(vUv,1.-vUv)/max(fwidth(vUv),1e-6); gl_FragColor=vec4(q*gain*clamp(min(e.x,e.y),0.,1.),1.); }` }));
      m.frustumCulled = false; this.meshes.push(m); this.scene.add(m);
    }
    this.fs = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); this.fs.frustumCulled = false; this.fsScene = new THREE.Scene(); this.fsScene.add(this.fs);
    this.down = new THREE.ShaderMaterial({ uniforms: { t: { value: null }, px: { value: new THREE.Vector2() } }, depthTest: false, vertexShader: VS, fragmentShader: `varying vec2 vUv; uniform sampler2D t; uniform vec2 px; void main(){ vec3 c=vec3(0.); for(int i=0;i<4;i++){ vec2 o=vec2(i%2,i/2)*2.-1.; vec3 s=texture2D(t,vUv+o*px).rgb; float l=max(s.r,max(s.g,s.b)); c+=s*smoothstep(.80,1.,l); } gl_FragColor=vec4(c*.25,1.); }` });
    this.blur = new THREE.ShaderMaterial({ uniforms: { t: { value: null }, px: { value: new THREE.Vector2() } }, depthTest: false, vertexShader: VS, fragmentShader: `varying vec2 vUv; uniform sampler2D t; uniform vec2 px; void main(){ vec3 c=texture2D(t,vUv).rgb*.227; vec2 a=px*1.385,b=px*3.231; c+=(texture2D(t,vUv+a).rgb+texture2D(t,vUv-a).rgb)*.316+(texture2D(t,vUv+b).rgb+texture2D(t,vUv-b).rgb)*.07; gl_FragColor=vec4(c,1.); }` });
    this.copy = new THREE.ShaderMaterial({ uniforms: { t: { value: null } }, depthTest: false, toneMapped: false, vertexShader: VS, fragmentShader: 'varying vec2 vUv; uniform sampler2D t; void main(){ gl_FragColor=vec4(texture2D(t,vUv).rgb,1.); }' });
    this.head = new THREE.Matrix4(); this.tmp = new THREE.Matrix4();
    this.configure();
  }
  configure() {
    const q = Q(), size = this.r.getDrawingBufferSize(new THREE.Vector2()); this.w = size.x; this.h = size.y;
    const pxPerTan = LENS.s * REF.h * q.scale * this.res * Math.max(1, Math.min(q.lite ? 1.15 : 1.35, this.h / REF.h)), ev = x => Math.max(2, Math.round(x / 2) * 2);
    this.ew = ev((LENS.L + LENS.R) * pxPerTan); this.eh = ev((LENS.T + LENS.B) * pxPerTan); this.isMono = !S.vr.stereo;
    if (this.isMono) { this.ew = ev(this.w * this.res / 2); this.eh = ev(this.h * this.res); }
    const max = this.r.capabilities.maxTextureSize; if (this.ew * 2 > max) { this.eh = Math.round(this.eh * max / (this.ew * 2)); this.ew = max >> 1; }
    this.rt?.dispose(); this.b1?.dispose(); this.b2?.dispose();
    const xr = o => { o.isXRRenderTarget = true; o.texture.colorSpace = THREE.SRGBColorSpace; o.texture.internalFormat = 'RGBA8'; o.texture.generateMipmaps = false; return o; }; // mapeo tonal en el propio material, 8 bits
    this.rt = xr(new THREE.WebGLRenderTarget(this.ew * 2, this.eh, { samples: q.msaa, depthBuffer: true, stencilBuffer: false }));
    if (q.bloom) { this.b1 = new THREE.WebGLRenderTarget(this.ew >> 1, this.eh >> 2, { depthBuffer: false }); this.b2 = this.b1.clone(); } else this.b1 = this.b2 = null;
    this.u.t.value = this.rt.texture; this.u.b.value = this.b1?.texture || null; this.u.uBloom.value = q.bloom ? .55 : 0;
    this.lens();
  }
  /** Cambia la resolución interna (0,5 a 1) sin recompilar nada. */
  setRes(r) { if (Math.abs(r - this.res) > .001) { this.res = r; this.configure(); } }
  lens() { this.meshes.forEach((m, e) => { m.geometry.dispose(); m.geometry = lensMesh(e, S.vr, this.w, this.h); const l = e ? LENS.R : LENS.L; m.material.uniforms.c.value.set(l / (LENS.L + LENS.R), LENS.B / (LENS.T + LENS.B)); }); this.u.ca.value = S.vr.chroma ? .018 : 0; this.u.gain.value = S.vr.brightness; }
  /** head: matriz mundial de la cabeza (punto medio entre los ojos) */
  render(scene, head, near = .05, far = 16000) {
    const r = this.r, { ew, eh } = this; if (this.isMono === S.vr.stereo) this.configure();
    r.setRenderTarget(this.rt);
    if (!S.vr.stereo) { const c = this.mono; c.aspect = this.w / this.h; c.near = near; c.far = far; c.updateProjectionMatrix(); c.matrix.copy(head); c.updateMatrixWorld(true); r.render(scene, c); }
    else { // ambos ojos en un solo recorrido de la escena y una sola resolución del MSAA
      for (let e = 0; e < 2; e++) {
        const c = this.eyes[e]; eyeProjection(c, e, S.vr, near, far); c.viewport.set(e * ew, 0, ew, eh);
        c.matrix.copy(head).multiply(this.tmp.makeTranslation((e ? 1 : -1) * S.vr.ipd / 2000, 0, 0)); c.updateMatrixWorld(true); this.meshes[e].material.uniforms.uv0.value.set(e * .5, 0, .5, 1);
      }
      const P = this.pair, c = this.eyes[0]; P.projectionMatrix.copy(c.projectionMatrix); P.projectionMatrixInverse.copy(c.projectionMatrixInverse); P.matrixWorld.copy(c.matrixWorld); P.matrixWorldInverse.copy(c.matrixWorldInverse); r.render(scene, P);
    }
    const auto = r.autoClear; r.autoClear = false;
    if (this.b1) {
      const p = (m, t, x, y, o) => { m.uniforms.t.value = t; m.uniforms.px.value.set(x, y); this.fs.material = m; r.setRenderTarget(o); r.render(this.fsScene, this.ortho); };
      p(this.down, this.rt.texture, 1 / this.rt.width, 1 / this.rt.height, this.b1);
      for (let i = 1; i <= 2; i++) { p(this.blur, this.b1.texture, i * 1.6 / this.b1.width, 0, this.b2); p(this.blur, this.b2.texture, 0, i * 1.6 / this.b1.height, this.b1); }
    }
    r.setRenderTarget(null); r.setViewport(0, 0, r.domElement.clientWidth, r.domElement.clientHeight); r.setClearColor(0, 1); r.clear();
    if (S.vr.stereo) r.render(this.scene, this.ortho); else { this.copy.uniforms.t.value = this.rt.texture; this.fs.material = this.copy; r.render(this.fsScene, this.ortho); } r.autoClear = auto;
  }
}
