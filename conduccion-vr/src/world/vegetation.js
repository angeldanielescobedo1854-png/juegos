// Vegetación: árboles fotorrealistas por capas (cerca) e impostores de 8 ángulos (lejos), hierba y helechos.
import * as THREE from 'three';
import { raw, G } from '../core/fx.js';
import { Q } from '../core/settings.js';
const LIGHT = /* glsl */`
vec3 shade(vec3 a, vec3 n, vec3 w, float tr){ float d=dot(n,uSunDir); float back=pow(max(dot(normalize(w),uSunDir),0.),3.)*tr; vec3 L=uSunCol*(max(d*.7+.3,0.)*.3183+back*.28); vec3 amb=mix(uGndCol,uSkyCol,n.y*.5+.5); vec3 c=a*(L+amb); vec3 hl; float b=uHLi>0.?headBeam(w+cameraPosition,hl):0.; c+=a*b*.3183*(max(dot(n,hl),0.)*.7+.3);
 if(uNight>.01&&uLamp[0].w>0.) for(int i=0;i<${6};i++){ vec3 v=uLamp[i].xyz-w-cameraPosition; float q=dot(v,v); if(uLamp[i].w>0.) c+=a*uLampCol*uNight*uLamp[i].w*70./(q+16.)*smoothstep(1600.,600.,q); } return c; }`;
const TREE_VS = near => /* glsl */`
attribute vec4 iP; attribute vec2 iR; ${near ? 'attribute vec4 slab;' : ''} varying vec2 vUv; varying float vA,vD,vTint; varying vec3 vW,vX,vZ; ${near ? '' : 'varying vec2 vU2; varying float vM;'} uniform float uTime,uH,uW,uRef; uniform vec4 uTr; varying float vB; uniform vec3 uSunDir;
void main(){ float s=iP.w; vec3 b=iP.xyz; vTint=iR.y; vB=0.;
${near ? `float a=iR.x+slab.x; vec3 R=vec3(cos(a),0.,-sin(a)),F=vec3(sin(a),0.,cos(a)); vec3 p=b+R*position.x*uW*s+F*slab.y*s+vec3(0.,position.y*uH*s,0.); vUv=vec2((slab.z+uv.x)*.25,(1.-slab.w+uv.y)*.5);
  vec3 v=normalize(vec3(cameraPosition.x-b.x,0.,cameraPosition.z-b.z)); vA=smoothstep(.10,.45,abs(dot(v,F))); vX=R; vZ=F;
  if(slab.x<-5.){ float r=mix(uTr.x,uTr.y,pow(position.y,.6))+uTr.x*.55*pow(1.-position.y,18.); p=b+vec3(position.x*r,position.y*uTr.z,position.z*r)*s; vX=vec3(position.x,0.,position.z); vZ=vec3(uv.x,position.y*uTr.z*s,r); vA=1.; vB=1.; }`
    : `vec3 t=SHADOW>0?uSunDir*vec3(1.,0.,1.):vec3(cameraPosition.x-b.x,0.,cameraPosition.z-b.z); vec3 F=normalize(t),R=vec3(F.z,0.,-F.x); vec3 p=b+R*position.x*uW*s+vec3(0.,position.y*uH*s,0.); float an=atan(F.x,F.z)-iR.x; an=mod(an/6.2831853*8.,8.); float i0=floor(an); vM=an-i0; vUv=vec2((i0+uv.x)*.125,uv.y); vU2=vec2((mod(i0+1.,8.)+uv.x)*.125,uv.y); vA=1.; vX=R; vZ=F;`}
  float sw=position.y*position.y*(1.-vB); p.xz+=vec2(sin(uTime*1.1+b.x*.3),cos(uTime*.9+b.z*.3))*sw*.10*s; vW=p-cameraPosition; vD=length(cameraPosition.xz-b.xz); gl_Position=projectionMatrix*viewMatrix*vec4(p,1.); }`;
const SH = { SHADOW: 0 };
const KIND = ['fir_a', 'fir_b', 'jacaranda'];
export class Forest {
  constructor(assets, group) { this.as = assets; this.g = group; this.last = new THREE.Vector3(1e9, 0, 0); this.gl = new THREE.Vector3(1e9, 0, 0); this.sp = []; this.src = new Map(); this.gs = new Map(); }
  async build() { const q = Q(), M = await (await fetch('assets/trees/trees.json')).json(); this.sp = await Promise.all(KIND.map(n => this.species(n, M[n], q))); if (q.grass) await this.grass(q, M); }
  // trozos: árboles [especie,x,y,z,escala,giro,tono]…, hierba [x,y,z,escala,giro,tipo]…
  set(k, a) { this.src.set(k, a); this.dirty = true; } setGrass(k, a) { this.gs.set(k, a); this.gd = true; } del(k) { if (this.src.delete(k)) this.dirty = true; if (this.gs.delete(k)) this.gd = true; }
  async species(n, m, q) {
    const [nc, nn, fc, fn] = await Promise.all([['_n', 1], ['_nn', 0], ['_f', 1], ['_fn', 0]].map(([s, c]) => q.lite && !c ? null : this.as.texture(`trees/${n}${s}.webp`, { srgb: !!c, repeat: false })));
    const u = { uTr: { value: new THREE.Vector4(...m.tr) }, uH: { value: m.H }, uW: { value: m.W }, uRef: { value: q.treeNear } }, jac = n === 'jacaranda' ? 1 : 0;
    const FS = near => `varying vec2 vUv; varying float vA,vD,vTint,vB; varying vec3 vW,vX,vZ; ${near ? '' : 'varying vec2 vU2; varying float vM;'} uniform sampler2D c,nm; uniform float uRef,uW; uniform vec4 uTr;\n${LIGHT}
      void main(){ ${near ? `if(vB>.5){ if(vD>uRef-6.*hash12(gl_FragCoord.xy)) discard; vec2 q=vec2(vZ.x*uTr.x*${jac ? '16.' : '60.'},vZ.y*2.4); float k=vnoise(q)*.6+vnoise(q*vec2(2.7,3.1))*.4; float cr=smoothstep(.34,.56,k); vec3 n=normalize(normalize(vX)+vec3(dFdx(k),0.,dFdy(k))*.8); vec3 al=mix(vec3(.028,.022,.017),${jac ? 'vec3(.085,.068,.05)' : 'vec3(.150,.108,.078)'},cr)*(.75+.5*vTint); float ao=smoothstep(-.1,.6,vZ.y);
          gl_FragColor=vec4(shade(al*mix(.4,1.,ao),n,vW,0.),1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
          gl_FragColor.rgb=applyFog(gl_FragColor.rgb,vW); return; }` : ''}
        vec4 a=texture2D(c,vUv); ${near ? `vec2 lc=vec2(abs(fract(vUv.x*4.)-.5)*uW,fract(vUv.y*2.)); bool bk=a.r>=a.g*.93; if(lc.y<uTr.w&&lc.x<${jac ? '1.5' : '.7'}&&(bk||a.r>=a.g*.78&&lc.x<.45)) discard; float dt=hash12(gl_FragCoord.xy); if(smoothstep(.12,.5,abs(dot(normalize(vW),vZ)))<dt*.98+.01) discard; if(vD>uRef-6.*dt) discard;` : 'bool bk=a.r>=a.g*.93; vec4 b=texture2D(c,vU2); a=mix(a,b,vM); if(vD<uRef-6.*hash12(gl_FragCoord.xy)) discard;'}
        float lod=clamp(vD/260.,0.,1.); if(a.a<mix(.42,.25,lod)) discard; vec3 n=${q.lite ? 'vec3((fract(vUv.x*'+(near?'4.':'8.')+')-.5)*1.7,.35,.65)' : 'texture2D(nm,vUv).xyz*2.-1.'}; n=normalize(vX*n.x+vec3(0.,1.,0.)*n.y+vZ*n.z); vec3 al=a.rgb*(bk?vec3(2.1,1.95,1.75):mix(vec3(.98,1.04,.86),vec3(.70,.98,.86),vTint)*(.72+.38*vTint)${jac ? '*vec3(1.05,1.12,.75)' : ''});
        gl_FragColor=vec4(shade(al,n,vW,bk?0.:.42),1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
        gl_FragColor.rgb=applyFog(gl_FragColor.rgb,vW); }`;
    const mk = (near, cap) => {
      const g = new THREE.InstancedBufferGeometry(); if (near) { const P = [], U = [], S = [], I = []; for (let a = 0; a < 2; a++) for (let s = 0; s < 4; s++) { const b = P.length / 3; for (const [x, y] of [[-.5, 0], [.5, 0], [.5, 1], [-.5, 1]]) { P.push(x, y, 0); U.push(x + .5, y); S.push(a * Math.PI / 2, m.off[s], s, a); } I.push(b, b + 1, b + 2, b, b + 2, b + 3); } const c0 = P.length / 3, ys = [0, .06, .4, 1]; ys.forEach((y, r) => { for (let k = 0; k <= 9; k++) { const an = k / 9 * Math.PI * 2; P.push(Math.cos(an), y, Math.sin(an)); U.push(k === 9 ? 6.283 : an, 0); S.push(-9, 0, 0, 1); if (r && k) { const q = c0 + r * 10 + k; I.push(q - 11, q - 1, q - 10, q - 10, q - 1, q); } } }); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setAttribute('slab', new THREE.Float32BufferAttribute(S, 4)); g.setIndex(I); }
      else { g.setAttribute('position', new THREE.Float32BufferAttribute([-.5, 0, 0, .5, 0, 0, .5, 1, 0, -.5, 1, 0], 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, 1, 0, 1, 1, 0, 1], 2)); g.setIndex([0, 1, 2, 0, 2, 3]); }
      const a = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4), b = new THREE.InstancedBufferAttribute(new Float32Array(cap * 2), 2); a.setUsage(THREE.DynamicDrawUsage); b.setUsage(THREE.DynamicDrawUsage); g.setAttribute('iP', a); g.setAttribute('iR', b); g.instanceCount = 0;
      const mat = raw({ defines: { ...SH }, side: THREE.DoubleSide, uniforms: { ...u, c: { value: near ? nc : fc }, nm: { value: near ? nn : fn } }, vertexShader: TREE_VS(near), fragmentShader: FS(near) }); const me = new THREE.Mesh(g, mat); me.frustumCulled = false; me.renderOrder = near ? 9 : 10;
      if (q.shadow) { me.castShadow = true; me.customDepthMaterial = new THREE.ShaderMaterial({ side: THREE.DoubleSide, defines: { SHADOW: 1 }, uniforms: { ...G, ...u, c: { value: near ? nc : fc } }, vertexShader: TREE_VS(near), fragmentShader: `varying vec2 vUv; varying float vA; uniform sampler2D c; void main(){ if(texture2D(c,vUv).a<.4${near ? '||vA<-1.' : ''}) discard; gl_FragColor=vec4(1.); }` }); if (near) me.castShadow = false; }
      this.g.add(me); return { me, a, b, g, cap };
    };
    const near = mk(true, 260), far = mk(false, q.treeCap); return { near, far, sh: q.shadow ? this.shadowFar(far, u, fc) : null };
  }
  shadowFar(far, u, tex) { // las sombras usan un impostor orientado al sol sólo para los árboles cercanos
    far.me.castShadow = false; const g = new THREE.InstancedBufferGeometry(); for (const k of ['position', 'uv']) g.setAttribute(k, far.g.attributes[k]); g.setIndex(far.g.index); const cap = 220, a = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4), b = new THREE.InstancedBufferAttribute(new Float32Array(cap * 2), 2); g.setAttribute('iP', a); g.setAttribute('iR', b); g.instanceCount = 0;
    const dm = new THREE.ShaderMaterial({ side: THREE.DoubleSide, defines: { SHADOW: 1 }, uniforms: { ...G, ...u, c: { value: tex } }, vertexShader: TREE_VS(false), fragmentShader: `varying vec2 vUv; uniform sampler2D c; void main(){ if(texture2D(c,vUv).a<.4) discard; gl_FragColor=vec4(1.); }` });
    const me = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false })); me.customDepthMaterial = dm; me.castShadow = true; me.frustumCulled = false; me.layers.set(0); me.onBeforeShadow = () => { }; me.material.visible = true; me.renderOrder = 99;
    me.onBeforeRender = () => { }; me.material.onBeforeCompile = s => { s.vertexShader = 'void main(){gl_Position=vec4(2.,2.,2.,1.);}'; }; this.g.add(me); return { a, b, g, cap };
  }
  async grass(q, M) {
    const [c, nm] = await Promise.all([this.as.texture('trees/veg.webp', { srgb: true, repeat: false }), this.as.texture('trees/vegn.webp', { repeat: false })]);
    const g = new THREE.InstancedBufferGeometry(), P = [], U = [], I = []; for (let a = 0; a < 2; a++) { const b = P.length / 3; for (const [x, y] of [[-.5, 0], [.5, 0], [.5, 1], [-.5, 1]]) { P.push(x, y, a); U.push(x + .5, y); } I.push(b, b + 1, b + 2, b, b + 2, b + 3); } g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setIndex(I);
    const cap = Math.round(q.grass * 3.2), a = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4), b = new THREE.InstancedBufferAttribute(new Float32Array(cap * 2), 2); g.setAttribute('iP', a); g.setAttribute('iR', b); g.instanceCount = 0;
    const mat = raw({ side: THREE.DoubleSide, uniforms: { c: { value: c }, nm: { value: nm }, dim: { value: [M.grass, M.shrub, M.fern].map(m => new THREE.Vector2(m.W, m.H)) } }, vertexShader: `attribute vec4 iP; attribute vec2 iR; varying vec2 vUv; varying vec3 vW; varying float vT; uniform float uTime; uniform vec2 dim[3]; void main(){ float k=floor(iR.y); vT=fract(iR.y); vec2 d=k<.5?dim[0]*vec2(1.6,1.):k<1.5?dim[1]:dim[2]; float an=iR.x+position.z*1.5708; vec3 p=iP.xyz+(vec3(cos(an),0.,sin(an))*position.x*d.x+vec3(0.,position.y*d.y,0.))*iP.w; p.xz+=vec2(sin(uTime*2.3+iP.x),cos(uTime*1.9+iP.z))*position.y*.03*iP.w; vUv=vec2((k*2.+position.z+uv.x)/6.,uv.y); vW=p-cameraPosition; gl_Position=projectionMatrix*viewMatrix*vec4(p,1.); }`,
      fragmentShader: `varying vec2 vUv; varying vec3 vW; varying float vT; uniform sampler2D c,nm;\n${LIGHT}\nvoid main(){ vec4 a=texture2D(c,vUv); float d=length(vW); if(a.a<mix(.42,.16,clamp(d/40.,0.,1.))||d>58.-14.*hash12(gl_FragCoord.xy)) discard; vec3 n=${q.lite ? 'vec3(0.,1.,0.)' : 'normalize(vec3(0.,1.,0.)+.4*(texture2D(nm,vUv).xyz*2.-1.))'}; gl_FragColor=vec4(shade(a.rgb*mix(vec3(1.05,.86,.72),vec3(.78,.86,.62),vT)*(.4+.7*vUv.y),n,vW,.5),1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
        gl_FragColor.rgb=applyFog(gl_FragColor.rgb,vW); }` });
    const me = new THREE.Mesh(g, mat); me.frustumCulled = false; me.renderOrder = 11; this.g.add(me); this.gm = { a, b, g, cap, me };
  }
  update(p) {
    const q = Q(), gm = this.gm; if (gm) { gm.me.visible = !this.eco; if (!this.eco && (this.gd || this.gl.distanceToSquared(p) > 36)) { this.gd = false; this.gl.copy(p); let c = 0; const A = gm.a.array, B = gm.b.array; for (const e of this.gs.values()) for (let i = 0; i < e.length && c < gm.cap; i += 6) { const dx = e[i] - p.x, dz = e[i + 2] - p.z; if (dx * dx + dz * dz > 4096) continue; A[c * 4] = e[i]; A[c * 4 + 1] = e[i + 1]; A[c * 4 + 2] = e[i + 2]; A[c * 4 + 3] = e[i + 3]; B[c * 2] = e[i + 4]; B[c++ * 2 + 1] = e[i + 5]; } gm.g.instanceCount = c; gm.a.needsUpdate = gm.b.needsUpdate = true; } }
    if (!this.dirty && this.last.distanceToSquared(p) < 25) return; this.dirty = false; this.last.copy(p); const R = (q.treeNear + 6) ** 2, W0 = Math.max(0, q.treeNear - 12) ** 2, F = (q.treeFar * (this.eco ? .65 : 1)) ** 2, n = [0, 0, 0], f = [0, 0, 0], h = [0, 0, 0], put = (X, c, e, i) => { const A = X.a.array, B = X.b.array; A[c * 4] = e[i + 1]; A[c * 4 + 1] = e[i + 2]; A[c * 4 + 2] = e[i + 3]; A[c * 4 + 3] = e[i + 4]; B[c * 2] = e[i + 5]; B[c * 2 + 1] = e[i + 6]; };
    for (const e of this.src.values()) for (let i = 0; i < e.length; i += 7) { const dx = e[i + 1] - p.x, dz = e[i + 3] - p.z, d = dx * dx + dz * dz; if (d > F) continue; const k = e[i], S = this.sp[k]; if (d < R && n[k] < S.near.cap) put(S.near, n[k]++, e, i); if (S.sh && d < 5625 && h[k] < S.sh.cap) put(S.sh, h[k]++, e, i); if (d > W0 && f[k] < S.far.cap) put(S.far, f[k]++, e, i); }
    this.sp.forEach((S, k) => { for (const [X, c] of [[S.near, n[k]], [S.far, f[k]], [S.sh, h[k]]]) if (X) { X.g.instanceCount = c; X.a.needsUpdate = X.b.needsUpdate = true; } }); this.count = f[0] + f[1] + f[2];
  }
}
