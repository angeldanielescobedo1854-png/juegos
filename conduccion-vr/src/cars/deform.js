// Deformación de la carrocería en el sombreador de vértices: aplica los desplazamientos plásticos de los nodos físicos,
// arruga la chapa donde se comprime, mueve o esconde paneles y vuelve a calcular las normales. No cuesta CPU por cuadro.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { NN, PANELS } from '../physics/damage.js';
export const deformU = () => ({ uDn: { value: Array.from({ length: NN }, () => new THREE.Vector4()) }, uRf: { value: new THREE.Vector4() }, uBx: { value: new THREE.Vector2(1, 2) }, uDmg: { value: 0 }, uPt: { value: PANELS.map(() => new THREE.Vector4()) }, uPo: { value: PANELS.map(() => new THREE.Vector3()) }, uPv: { value: PANELS.map(() => new THREE.Vector3()) }, uLb: { value: new THREE.Vector4() }, uCr: { value: new THREE.Vector4() }, uCc: { value: new THREE.Vector2(-.2, 1.02) } });
export const DEF = /* glsl */`
attribute float aPan; varying float vDm; uniform vec4 uDn[${NN}]; uniform vec4 uRf,uPt[9]; uniform vec3 uPo[9],uPv[9]; uniform vec2 uBx; uniform float uDmg;
vec4 dN(int o,int n,float t){ float f=clamp(t,0.,1.)*float(n-1); int i=int(min(f,float(n)-2.)); return mix(uDn[o+i],uDn[o+i+1],f-float(i)); }
float dW(float d,float u,float top,float y){ float s=clamp(1.-d/(1.7*u+.2),0.,1.); return s*s*(3.-2.*s)*(1.-smoothstep(top,top+.35,y)); }
float tri(float x){ return abs(fract(x)-.5)*2.; }
vec3 dDef(vec3 p){
  vec4 a=dN(p.z<0.?0:11,11,p.x/uBx.x*.5+.5), b=dN(p.x<0.?22:43,21,p.z/uBx.y*.5+.5); float ua=length(a.xz),ub=length(b.xz);
  float wa=dW(max(uBx.y-abs(p.z),0.),ua,a.w,p.y), wb=dW(max(uBx.x-abs(p.x),0.),ub,b.w,p.y), k=max(1.,wa+wb); vec3 u=(a.xyz*wa+b.xyz*wb)/k;
  float s=min((ua*wa+ub*wb)/k,.45); vec3 q=p;
  if(s>.012){ // pliegues: ondas triangulares en varias direcciones, más marcadas cuanto más se comprime la chapa
    vec3 c=vec3(tri(dot(p,vec3(1.7,2.9,2.3))+.13)+.5*tri(dot(p,vec3(-4.1,3.7,5.3))), tri(dot(p,vec3(2.1,.7,2.6))+.4)+.5*tri(dot(p,vec3(5.2,-2.3,-4.4))), tri(dot(p,vec3(-2.6,2.2,1.5)))+.5*tri(dot(p,vec3(3.9,5.1,-3.2))))-.75;
    c*=.55+.9*tri(dot(p,vec3(.9,1.3,.7))+.2); u+=c*s*vec3(.15,.12,.19)*uDmg; u.y+=smoothstep(.5,.8,p.y)*(1.-smoothstep(.85,1.05,p.y))*s*(1.-abs(p.x)*.55)*.42*wa*(1.-wa)*4.*uDmg; }
  float r=mix(mix(uRf.x,uRf.y,clamp(p.x*.8+.5,0.,1.)),mix(uRf.z,uRf.w,clamp(p.x*.8+.5,0.,1.)),smoothstep(-.4,.7,p.z)); u.y-=r*smoothstep(.72,1.12,p.y)*(1.+.35*tri(p.x*2.3+p.z*1.7));
  vDm=max(s,r); return p+u; }
void carDeform(inout vec3 p,inout vec3 n){
  int id=int(aPan+.5)-1; vec3 o=p; p=dDef(o); float m=vDm;
  if(m>.004){ vec3 t=normalize(cross(n,abs(n.y)<.8?vec3(0.,1.,0.):vec3(1.,0.,0.))),b=cross(n,t); vec3 q=cross(dDef(o+t*.035)-p,dDef(o+b*.035)-p); if(dot(q,q)>1e-12) n=normalize(q); vDm=m; }
  if(id>0&&id<9){ vec4 r=uPt[id]; vec3 d=p-uPv[id]; p+=cross(r.xyz,d)+uPo[id]; n=normalize(n+cross(r.xyz,n)); if(r.w>.5) p=vec3(0.,-40.,0.); } }
`;
export const DEF_MAIN = 'vec3 dfP=position; vDm=0.; if(aPan>.5&&uDmg>0.) carDeform(dfP,objectNormal);';
/** Profundidad para las sombras con la misma deformación */
export function depthMat(U) { const m = new THREE.MeshDepthMaterial(); m.onBeforeCompile = s => { Object.assign(s.uniforms, U); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n' + DEF).replace('#include <begin_vertex>', 'vec3 objectNormal=vec3(0.,1.,0.); ' + DEF_MAIN + ' vec3 transformed=dfP;'); }; m.customProgramCacheKey = () => 'defdepth'; return m; }

// ---------- reparto de paneles ----------
const inb = (b, x0, x1, y0, y1, z0, z1) => { const s = b[0] >= 0 ? 1 : b[3] <= 0 ? -1 : 0; if (!s) return 0; const a0 = Math.min(Math.abs(b[0]), Math.abs(b[3])), a1 = Math.max(Math.abs(b[0]), Math.abs(b[3])); return a0 >= x0 && a1 <= x1 && b[1] >= y0 && b[4] <= y1 && b[2] >= z0 && b[5] <= z1 ? s : 0; };
const mid = (b, w, y0, y1, z0, z1) => b[0] >= -w && b[3] <= w && b[1] >= y0 && b[4] <= y1 && b[2] >= z0 && b[5] <= z1;
const RULE = {
  ferrari: (b, x, y, z) => { let s = inb(b, .84, 1.2, .7, .96, -.68, -.3); if (s) return s < 0 ? 7 : 8; s = inb(b, .68, 1.0, .2, .96, -.78, .62); if (s) return s < 0 ? 5 : 6; if (z < -1.78 && y < .5) return 1; if (z > 1.8 && y < .7) return 2; if (mid(b, .83, .54, .87, -2.17, -.84)) return 3; if (mid(b, .8, .84, 1.04, 1.2, 2.2)) return 4; return 0; },
  concept: (b, x, y, z) => { let s = inb(b, .9, 1.2, .84, 1.05, -.64, -.2); if (s) return s < 0 ? 7 : 8; s = inb(b, .68, 1.13, .13, 1.13, -1.02, .72); if (s) return s < 0 ? 5 : 6; if (z < -1.95 && y < .45) return 1; if (z > 1.7 && y < .47) return 2; if (mid(b, 1.13, .1, .9, -2.45, -1.14)) return 3; return 0; },
};
const CUT = { ferrari: [[1, .5, (x, y, z) => z < -1.2], [2, -1.78, (x, y) => y < .52], [1, .7, (x, y, z) => z > 1.7]], concept: [[1, .45, (x, y, z) => z < -1.9], [2, -1.95, (x, y) => y < .47]] };
/** Corta los triángulos que cruzan un plano para que el borde del panel quede recto */
function cut(g, ax, val, where) {
  const names = Object.keys(g.attributes), src = names.map(n => ({ n, s: g.attributes[n].itemSize, a: Array.from(g.attributes[n].array) })), P = src.find(q => q.n === 'position').a, I = g.index.array, out = []; let nv = P.length / 3; const mids = new Map();
  const mk = (a, b) => { const k = a < b ? a * 1e6 + b : b * 1e6 + a; let m = mids.get(k); if (m != null) return m; const t = (val - P[a * 3 + ax]) / (P[b * 3 + ax] - P[a * 3 + ax]); for (const q of src) for (let c = 0; c < q.s; c++) q.a.push(q.a[a * q.s + c] * (1 - t) + q.a[b * q.s + c] * t); m = nv++; mids.set(k, m); return m; };
  for (let i = 0; i < I.length; i += 3) { const v = [I[i], I[i + 1], I[i + 2]], s = v.map(a => P[a * 3 + ax] >= val), n = s[0] + s[1] + s[2]; if (n === 0 || n === 3 || !where(...[0, 1, 2].map(c => (P[v[0] * 3 + c] + P[v[1] * 3 + c] + P[v[2] * 3 + c]) / 3))) { out.push(...v); continue; } const o = s.indexOf(n === 1), a = v[o], b = v[(o + 1) % 3], c = v[(o + 2) % 3], p = mk(a, b), q = mk(a, c); out.push(a, p, q, p, b, c, p, c, q); }
  const r = new THREE.BufferGeometry(); for (const q of src) r.setAttribute(q.n, new THREE.BufferAttribute(new Float32Array(q.a), q.s)); r.setIndex(out); return r;
}
/** Añade aPan = panel + 1 a cada vértice (duplica los compartidos entre paneles) */
export function panelize(g, id, paint) {
  if (paint) for (const [a, v, w] of CUT[id]) g = cut(g, a, v, w); const P = g.attributes.position.array, n = P.length / 3, I = g.index.array, pa = new Int32Array(n), key = new Map(); for (let i = 0; i < n; i++) { const k = (Math.round(P[i * 3] * 1500) + 4000) * 67108864 + (Math.round(P[i * 3 + 1] * 1500) + 4000) * 8192 + Math.round(P[i * 3 + 2] * 1500) + 4000, q = key.get(k); if (q == null) key.set(k, i); pa[i] = q ?? i; } const f = i => { while (pa[i] !== i) i = pa[i] = pa[pa[i]]; return i; }; for (let i = 0; i < I.length; i += 3) { const a = f(I[i]); pa[f(I[i + 1])] = a; pa[f(I[i + 2])] = a; }
  const B = new Map(); for (let i = 0; i < n; i++) { const r = f(i); let b = B.get(r); if (!b) B.set(r, b = [9, 9, 9, -9, -9, -9]); for (let c = 0; c < 3; c++) { const v = P[i * 3 + c]; if (v < b[c]) b[c] = v; if (v > b[c + 3]) b[c + 3] = v; } }
  const rule = (b, x, y, z) => { const p = RULE[id](b, x, y, z); return p === 3 && !paint && b[5] > (id === 'ferrari' ? -1.2 : -1.45) ? 0 : p; }; const pan = new Float32Array(n).fill(-1), dup = [], extra = new Map(), J = new Uint32Array(I.length); for (let i = 0; i < I.length; i += 3) { const a = I[i], b = I[i + 1], c = I[i + 2], id2 = rule(B.get(f(a)), (P[a * 3] + P[b * 3] + P[c * 3]) / 3, (P[a * 3 + 1] + P[b * 3 + 1] + P[c * 3 + 1]) / 3, (P[a * 3 + 2] + P[b * 3 + 2] + P[c * 3 + 2]) / 3) + 1; for (let q = 0; q < 3; q++) { const v = I[i + q]; if (pan[v] < 0) pan[v] = id2; if (pan[v] === id2) J[i + q] = v; else { const k = v * 16 + id2; let e = extra.get(k); if (e == null) { e = n + dup.length; dup.push([v, id2]); extra.set(k, e); } J[i + q] = e; } } }
  const r = new THREE.BufferGeometry(); for (const k in g.attributes) { const a = g.attributes[k], s = a.itemSize, o = new Float32Array((n + dup.length) * s); o.set(a.array); dup.forEach(([v], j) => { for (let c = 0; c < s; c++) o[(n + j) * s + c] = a.array[v * s + c]; }); r.setAttribute(k, new THREE.BufferAttribute(o, s)); } const ap = new Float32Array(n + dup.length); for (let i = 0; i < n; i++) ap[i] = Math.max(pan[i], 1); dup.forEach(([, p], j) => { ap[n + j] = p; }); r.setAttribute('aPan', new THREE.BufferAttribute(ap, 1)); r.setIndex(new THREE.BufferAttribute(n + dup.length > 65535 ? J : new Uint16Array(J), 1)); return r;
}
const fill = (g, v) => { const n = g.attributes.position.count; g.setAttribute('aPan', new THREE.BufferAttribute(new Float32Array(n).fill(v), 1)); if (!g.attributes.color) g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(n * 4).fill(.55), 4)); g.deleteAttribute('uv'); return g; };
/** Estructura bajo los paneles: viga, radiador y bastidor que quedan a la vista al perder piezas */
export function chassis(mat, box) { const [bx, , bz] = box, B = (w, h, d, x, y, z) => new THREE.BoxGeometry(w, h, d, 6, 1, 2).translate(x, y, z), g = mergeGeometries([B(1.4, .13, .1, 0, .42, -bz + .36), B(1.15, .3, .06, 0, .4, -bz + .5), B(.1, .12, .9, -.45, .36, -bz + .8), B(.1, .12, .9, .45, .36, -bz + .8), B(1.1, .05, .8, 0, .47, -bz + 1), B(1.4, .13, .1, 0, .45, bz - .34), B(.7, .34, .5, 0, .42, bz - .62), B(1.2, .08, .3, 0, .3, bz - .5), B(.05, .4, 1, -bx + .17, .5, -.1), B(.05, .4, 1, bx - .17, .5, -.1)].map(q => fill(q, 1))); const m = new THREE.Mesh(g, mat); m.frustumCulled = false; m.visible = false; return m; }

/** Enlaza el estado físico de daños con los uniformes y crea las piezas sueltas */
export class DamageView {
  constructor(id, sp, U, st, cfg) { this.U = U; this.st = st; this.id = id; this.rev = -1; U.uBx.value.set(sp.box[0], sp.box[2]); const V = U.uPv.value, f = id === 'ferrari'; V[1].set(0, .35, -1.8); V[2].set(0, .45, 1.8); V[3].set(0, .85, f ? -.9 : -1.2); V[4].set(0, .98, 1.25); V[5].set(-.92, .5, -.7); V[6].set(.92, .5, -.7); V[7].set(-.92, .86, -.45); V[8].set(.92, .86, -.45); this.bz = sp.box[2]; this.hurt = false; }
  sync(d, kmh, level) {
    const U = this.U; U.uDmg.value = d.any ? level : 0; this.hurt = d.any; if (!d.any) { U.uLb.value.set(0, 0, 0, 0); U.uCr.value.set(0, 0, 0, 0); return; }
    const N = U.uDn.value; for (let i = 0; i < N.length; i++) N[i].set(d.ux[i], 0, d.uz[i], d.top[i]); U.uRf.value.set(...d.roof); U.uLb.value.set(...d.lum); U.uCr.value.set(d.glass.f, d.glass.t, d.glass.i, d.glass.d);
    const R = U.uPt.value, O = U.uPo.value, fl = Math.sin(d.t * 47) * Math.sin(d.t * 13.7) * Math.min(kmh, 160) * 6e-5, sF = d.max(0, 11, x => x < 0) > d.max(0, 11, x => x > 0) ? 1 : -1, sR = d.max(11, 11, x => x < 0) > d.max(11, 11, x => x > 0) ? 1 : -1; for (let i = 1; i < 9; i++) { const l = d.loose[i], v = l * l, w = fl * v * 2.2, r = R[i], o = O[i]; o.set(0, 0, 0); if (i === 1) { r.set(-.03 * v + w, 0, .055 * v * sF, 0); o.set(0, -.045 * v, 0); } else if (i === 2) { r.set(.03 * v + w, 0, .055 * v * sR, 0); o.set(0, -.045 * v, 0); } else if (i === 3) r.set(.11 * v + w * 2, 0, .012 * v * sF, 0); else if (i === 4) r.set(-.1 * v + w * 2, 0, .012 * v * sR, 0); else if (i < 7) { const s = i === 5 ? -1 : 1; r.set(0, s * (.10 * v) + w, 0, 0); o.set(s * .012 * v, -.012 * v, 0); } else { const s = i === 7 ? -1 : 1; r.set(.2 * v + w, .35 * v * -s, -s * .3 * v, 0); } r.w = d.off[i]; }
    const any = d.off.some(x => x) || d.loose.some(x => x > .55); if (this.base) this.base.visible = any;
  }
  /** Malla independiente de un panel (con su forma deformada) centrada en su caja */
  piece(p) {
    const g = new THREE.Group(), box = new THREE.Box3(), v = new THREE.Vector3(); for (const m of this.st.children) { const G = m.geometry, A = G.attributes.aPan; if (!A) continue; const I = G.index.array, J = [], map = new Map(); for (let i = 0; i < I.length; i += 3) if (A.array[I[i]] === p + 1) for (let q = 0; q < 3; q++) { let n = map.get(I[i + q]); if (n == null) map.set(I[i + q], n = map.size); J.push(n); } if (!J.length) continue; const o = new THREE.BufferGeometry(); for (const k in G.attributes) { const a = G.attributes[k], s = a.itemSize, r = new Float32Array(map.size * s); for (const [f, t] of map) for (let c = 0; c < s; c++) r[t * s + c] = a.array[f * s + c]; o.setAttribute(k, new THREE.BufferAttribute(r, s)); } o.attributes.aPan.array.fill(40); o.setIndex(J); o.computeBoundingSphere(); o.boundingSphere.radius += .7; const e = new THREE.Mesh(o, m.material); if (J.length < 90) { o.dispose(); continue; } e.renderOrder = m.renderOrder; g.add(e); const q = o.attributes.position; for (let i = 0; i < q.count; i++) box.expandByPoint(v.fromBufferAttribute(q, i)); }
    if (!g.children.length) return null; const c = box.getCenter(new THREE.Vector3()), h = box.getSize(new THREE.Vector3()).multiplyScalar(.5); for (const e of g.children) e.position.copy(c).negate(); const r = new THREE.Group(); r.add(g); return { obj: r, c, h };
  }
}
/** Modelo del panel «Estado del vehículo»: misma deformación, coloreado por gravedad de cada zona */
export function statusModel(geo, U, sp) {
  const g = geo.clone(); fill(g, 40); const S = { uSus: { value: new THREE.Vector4() }, uAir: { value: new THREE.Vector4(1, 1, 1, 1) }, uEng: { value: new THREE.Vector4() }, uW: { value: new THREE.Vector4(sp.wb[0] + sp.com, sp.wb[1] + sp.com, sp.tw[0], sp.r) } };
  const m = new THREE.ShaderMaterial({ transparent: true, toneMapped: false, side: THREE.DoubleSide, uniforms: { ...U, ...S }, vertexShader: DEF + 'varying vec3 vO,vV; void main(){ vec3 p=position,n=normal; vDm=0.; if(uDmg>0.) carDeform(p,n); vO=position; vec4 q=modelViewMatrix*vec4(p,1.); vV=q.xyz; gl_Position=projectionMatrix*q; }',
    fragmentShader: `varying vec3 vO,vV; varying float vDm; uniform vec4 uSus,uAir,uCr,uLb,uEng,uW; vec3 heat(float d){ d=clamp(d,0.,1.); return d<.5?mix(vec3(.30,.62,.42),vec3(.95,.72,.12),smoothstep(.03,.5,d)):mix(vec3(.95,.72,.12),vec3(.93,.10,.07),smoothstep(.5,.95,d)); }
    void main(){ float d=vDm*3.; bool f=vO.z<0.,l=vO.x<0.; vec2 w=vec2(vO.z-(f?uW.x:uW.y),vO.y-uW.w); if(length(w)<uW.w+.02&&abs(vO.x)>uW.z-.2){ vec4 q=max(uSus,1.-uAir); d=f?(l?q.x:q.y):(l?q.z:q.w); } else if(vO.y>.84&&abs(vO.x)<.9){ d=max(d,vO.z<-.1?uCr.x:abs(vO.x)>.6?(l?uCr.z:uCr.w):uCr.y); } else { float b=f?(l?uLb.x:uLb.y):(l?uLb.z:uLb.w); if(abs(vO.z)>1.5&&abs(vO.x)>.5&&vO.y>.5) d=max(d,b); d=max(d,f&&vO.z<-1.4&&abs(vO.x)<.5?uEng.y:0.); if(vO.z>${(sp.drive[0] ? .4 : .7).toFixed(1)}&&abs(vO.x)<.6&&vO.y>.6) d=max(d,uEng.x); }
      vec3 n=normalize(cross(dFdx(vV),dFdy(vV))); float s=.35+.65*abs(n.z)+.25*max(n.y,0.); gl_FragColor=vec4(heat(d)*s,1.); }` });
  m.extensions = {}; const e = new THREE.Mesh(g, m); e.renderOrder = 92; e.frustumCulled = false; e.onBeforeRender = r => r.clearDepth(); const G = new THREE.Group(); G.add(e); return { obj: G, set: d => { S.uSus.value.set(...d.susp); S.uAir.value.set(...d.air); S.uEng.value.set(d.eng, Math.max(d.cool, 1 - d.liq), d.elec, 0); } };
}
