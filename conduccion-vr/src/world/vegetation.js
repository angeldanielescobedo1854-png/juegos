// Vegetación: árboles fotorrealistas por capas (cerca) e impostores de 8 ángulos (lejos), hierba y helechos.
import * as THREE from 'three';
import { raw, G } from '../core/fx.js';
import { Q } from '../core/settings.js';
import { rng, noise, clamp } from '../core/math.js';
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
export class Forest {
  constructor(track, assets, group, solids) { this.t = track; this.as = assets; this.g = group; this.solids = solids; this.last = new THREE.Vector3(1e9, 0, 0); this.sp = []; }
  async build() {
    const q = Q(), t = this.t, R = rng(t.c.seed * 91), M = this.meta = await (await fetch('assets/trees/trees.json')).json(); const list = t.city ? ['jacaranda'] : ['fir_a', 'fir_b', 'jacaranda']; const trees = list.map(() => []);
    if (t.city) { for (let s = 11; s < t.len; s += 24) for (const sg of [-1, 1]) { const o = t.pose(s, sg * (t.half + 2.6), {}); if (t.bump(t.tunR, o.i, 14) > 0 || (o.cz = (s + 6) % 120) < 16 || o.cz > 112) continue; trees[0].push([o.x, .1, o.z, .42 + R() * .12, R() * 6.28, R()]); this.solids.add(o.x, o.z, .3); } }
    else { let tries = 0, n = 0; const o = {}; while (n < q.trees && tries++ < q.trees * 14) { // más densidad junto al camino
        let x, z; if (R() < .72) { const p = t.pose(R() * t.len, (R() < .5 ? -1 : 1) * (t.half + 4.5 + Math.pow(R(), 1.7) * 95), o); x = p.x; z = p.z; } else { const L = -t.g0 + 250; x = (R() * 2 - 1) * L; z = (R() * 2 - 1) * L; }
        t.near(x, z, o); if (o.i >= 0 && (o.d < t.half + 4 || (t.tun[o.i] && o.d < 16))) continue; const den = noise(x / 85 + 9, z / 85) * .6 + noise(x / 24, z / 24) * .3 + .25 * t.c.fir; if (den < R() * .55 - .05) continue; if (o.i >= 0 && t.bri[o.i] && o.d < t.half + 7) continue;
        const y = t.height(x, z, o), e = 2, sl = Math.hypot(t.height(x + e, z) - y, t.height(x, z + e) - y) / e; if (sl > .95 || y > 260) continue; const k = R() < .13 ? 2 : R() < .55 ? 0 : 1; trees[k].push([x, y - .15 - sl * .3, z, k === 2 ? .45 + R() * .3 : .75 + R() * .65, R() * 6.28, R()]); n++; t.near(x, z, o); if (o.d < 40) this.solids.add(x, z, k === 2 ? .35 : .42); } }
    for (let i = 0; i < list.length; i++) { if (trees[i].length) this.sp.push(await this.species(list[i], trees[i], M[list[i]], q)); }
    if (q.grass && !t.city) await this.grass(q, M);
  }
  async species(n, arr, m, q) {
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
    const near = mk(true, 260), far = mk(false, arr.length); const sh = q.shadow ? this.shadowFar(far, arr, u, fc) : null; return { arr, near, far, sh, d: new Float32Array(arr.length), idx: arr.map((_, i) => i) };
  }
  shadowFar(far, arr, u, tex) { // las sombras usan un impostor orientado al sol sólo para los árboles cercanos
    far.me.castShadow = false; const g = new THREE.InstancedBufferGeometry(); for (const k of ['position', 'uv']) g.setAttribute(k, far.g.attributes[k]); g.setIndex(far.g.index); const cap = 220, a = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4), b = new THREE.InstancedBufferAttribute(new Float32Array(cap * 2), 2); g.setAttribute('iP', a); g.setAttribute('iR', b); g.instanceCount = 0;
    const dm = new THREE.ShaderMaterial({ side: THREE.DoubleSide, defines: { SHADOW: 1 }, uniforms: { ...G, ...u, c: { value: tex } }, vertexShader: TREE_VS(false), fragmentShader: `varying vec2 vUv; uniform sampler2D c; void main(){ if(texture2D(c,vUv).a<.4) discard; gl_FragColor=vec4(1.); }` });
    const me = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false })); me.customDepthMaterial = dm; me.castShadow = true; me.frustumCulled = false; me.layers.set(0); me.onBeforeShadow = () => { }; me.material.visible = true; me.renderOrder = 99;
    me.onBeforeRender = () => { }; me.material.onBeforeCompile = s => { s.vertexShader = 'void main(){gl_Position=vec4(2.,2.,2.,1.);}'; }; this.g.add(me); return { a, b, g, cap };
  }
  async grass(q, M) {
    const t = this.t, R = rng(7), S = this.gr = []; const o = {}; const per = q.grass / 90 / 2; // por metro y lado dentro de la ventana de 90 m
    for (let s = 0; s < t.len; s += 1 / per) for (const sg of [-1, 1]) { const lat = sg * (t.half + 1.9 + Math.pow(R(), 1.5) * 15), p = t.pose(s + R(), lat, o); if (t.tun[p.i] || t.bri[p.i]) continue; const d = noise(p.x * .11, p.z * .11); if (d < -.35) continue; const k = R() < .74 ? 0 : R() < .5 ? 2 : 1; const y = t.height(p.x, p.z, {}, p.i); S.push([p.x, y - .03, p.z, k === 0 ? 1.1 + R() * 1.5 : k === 1 ? 1 + R() * 1.4 : .8 + R() * .8, R() * 6.28, k + R() * .9, s]); }
    S.sort((a, b) => a[6] - b[6]); const [c, nm] = await Promise.all([this.as.texture('trees/veg.webp', { srgb: true, repeat: false }), this.as.texture('trees/vegn.webp', { repeat: false })]);
    const g = new THREE.InstancedBufferGeometry(), P = [], U = [], I = []; for (let a = 0; a < 2; a++) { const b = P.length / 3; for (const [x, y] of [[-.5, 0], [.5, 0], [.5, 1], [-.5, 1]]) { P.push(x, y, a); U.push(x + .5, y); } I.push(b, b + 1, b + 2, b, b + 2, b + 3); } g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setIndex(I);
    const cap = Math.round(q.grass * 1.3), a = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4), b = new THREE.InstancedBufferAttribute(new Float32Array(cap * 2), 2); g.setAttribute('iP', a); g.setAttribute('iR', b); g.instanceCount = 0;
    const mat = raw({ side: THREE.DoubleSide, uniforms: { c: { value: c }, nm: { value: nm }, dim: { value: [M.grass, M.shrub, M.fern].map(m => new THREE.Vector2(m.W, m.H)) } }, vertexShader: `attribute vec4 iP; attribute vec2 iR; varying vec2 vUv; varying vec3 vW; varying float vT; uniform float uTime; uniform vec2 dim[3]; void main(){ float k=floor(iR.y); vT=fract(iR.y); vec2 d=k<.5?dim[0]*vec2(1.6,1.):k<1.5?dim[1]:dim[2]; float an=iR.x+position.z*1.5708; vec3 p=iP.xyz+(vec3(cos(an),0.,sin(an))*position.x*d.x+vec3(0.,position.y*d.y,0.))*iP.w; p.xz+=vec2(sin(uTime*2.3+iP.x),cos(uTime*1.9+iP.z))*position.y*.03*iP.w; vUv=vec2((k*2.+position.z+uv.x)/6.,uv.y); vW=p-cameraPosition; gl_Position=projectionMatrix*viewMatrix*vec4(p,1.); }`,
      fragmentShader: `varying vec2 vUv; varying vec3 vW; varying float vT; uniform sampler2D c,nm;\n${LIGHT}\nvoid main(){ vec4 a=texture2D(c,vUv); float d=length(vW); if(a.a<mix(.42,.16,clamp(d/40.,0.,1.))||d>58.-14.*hash12(gl_FragCoord.xy)) discard; vec3 n=${q.lite ? 'vec3(0.,1.,0.)' : 'normalize(vec3(0.,1.,0.)+.4*(texture2D(nm,vUv).xyz*2.-1.))'}; gl_FragColor=vec4(shade(a.rgb*mix(vec3(1.05,.86,.72),vec3(.78,.86,.62),vT)*(.4+.7*vUv.y),n,vW,.5),1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
        gl_FragColor.rgb=applyFog(gl_FragColor.rgb,vW); }` });
    const me = new THREE.Mesh(g, mat); me.frustumCulled = false; me.renderOrder = 11; this.g.add(me); this.gm = { a, b, g, cap, me }; this.gs = -1e9;
  }
  update(p, s) {
    if (this.gm) this.gm.me.visible = !this.eco;
    if (this.gr && !this.eco) { const L = this.t.len, d = Math.abs(s - this.gs); if (d > L || Math.min(d, L - d) > 6) { this.gs = s; const G2 = this.gr, m = this.gm; let c = 0, lo = 0, hi = G2.length; const s0 = ((s - 58) + L) % L; while (lo < hi) { const q = (lo + hi) >> 1; G2[q][6] < s0 ? lo = q + 1 : hi = q; } for (let i = 0; i < G2.length && c < m.cap; i++) { const e = G2[(lo + i) % G2.length], ds = (e[6] - s0 + L) % L; if (ds > 118) break; m.a.array.set([e[0], e[1], e[2], e[3]], c * 4); m.b.array[c * 2] = e[4]; m.b.array[c * 2 + 1] = e[5]; c++; } m.g.instanceCount = c; m.a.needsUpdate = m.b.needsUpdate = true; } }
    if (this.last.distanceToSquared(p) < 25) return; this.last.copy(p); const q = Q(), R = q.treeNear + 6, F = q.treeFar * (this.eco ? .65 : 1);
    for (const S of this.sp) { let n = 0, f = 0, h = 0; const N = S.near, W = S.far, H = S.sh; for (let i = 0; i < S.arr.length; i++) { const e = S.arr[i], dx = e[0] - p.x, dz = e[2] - p.z; S.d[i] = dx * dx + dz * dz; } S.idx.sort((a, b) => S.d[a] - S.d[b]);
      for (const i of S.idx) { const d = Math.sqrt(S.d[i]), e = S.arr[i]; if (d > F) break; if (d < R && n < N.cap) { N.a.array.set([e[0], e[1], e[2], e[3]], n * 4); N.b.array[n * 2] = e[4]; N.b.array[n++ * 2 + 1] = e[5]; } if (H && d < 75 && h < H.cap) { H.a.array.set([e[0], e[1], e[2], e[3]], h * 4); H.b.array[h * 2] = e[4]; H.b.array[h++ * 2 + 1] = e[5]; } if (d > q.treeNear - 12) { W.a.array.set([e[0], e[1], e[2], e[3]], f * 4); W.b.array[f * 2] = e[4]; W.b.array[f++ * 2 + 1] = e[5]; } }
      for (const [X, c] of [[N, n], [W, f], [H, h]]) if (X) { X.g.instanceCount = c; X.a.needsUpdate = X.b.needsUpdate = true; } }
  }
}
