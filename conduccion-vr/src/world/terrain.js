// Carretera, terreno, túneles, puentes, vallas y señalización.
import * as THREE from 'three';
import { fx, surf, G } from '../core/fx.js';
import { Q } from '../core/settings.js';
import { noise, ridged, smooth, lerp, rng } from '../core/math.js';
const geo = (pos, idx, at = {}) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); for (const k in at) g.setAttribute(k, new THREE.Float32BufferAttribute(at[k][0], at[k][1])); g.setIndex(idx); g.computeVertexNormals(); g.computeBoundingSphere(); return g; };
const DUMMY_UV = n => [new Float32Array(n * 2), 2];
export async function buildTerrain(track, as, group) {
  const t = track, N = t.n, h = t.half, q = Q(), city = t.city, SEG = 100; // muestras por tramo (200 m)
  const T = Object.fromEntries(await Promise.all(['asphalt', 'grass', 'forest', 'rock', 'concrete', 'gravel', ...(city ? ['pave'] : ['cliff'])].map(async n => [n, await as.pbr(n)])));
  // ---------- asfalto ----------
  const road = surf({ map: T.asphalt.map, normalMap: T.asphalt.nm, roughness: 1, metalness: 0 }); road.normalScale.set(.55, .55);
  const wear = city ? 'abs(abs(l)-1.9)<9.?1.:0.' : '1.';
  fx(road, {
    key: 'road' + (city ? 'C' : 'M') + (q.normals ? 'n' : ''), packed: q.normals, lamps: true, uniforms: { uHalf: { value: h } }, vPars: 'attribute vec3 rd; varying vec3 vRd;', vMain: 'vRd=rd;',
    fPars: 'varying vec3 vRd; uniform float uHalf; float gPud,gPaint;',
    fMap: /* glsl */`
      float l=vRd.x,s=vRd.y; vec4 tx=texture2D(map,vMapUv); vec4 t2=texture2D(map,vMapUv*.137+.31); float big=vnoise(vec2(l*.35,s*.05))*.6+vnoise(vec2(l*1.3,s*.21))*.4;
      vec3 c=tx.rgb*mix(.62,1.12,t2.r*1.6)*mix(.8,1.12,big);
      float al=${city ? 'abs(abs(l)-uHalf*.5); al=abs(al-uHalf*.25)' : 'abs(abs(l)-uHalf*.5)'}; float tr=smoothstep(.55,.0,abs(al-${city ? '.0' : '.8'})); c*=1.-.20*tr*(.6+.6*big);
      float seam=smoothstep(.05,.0,abs(l+.02+.05*sin(s*.31)))*step(.35,vnoise(vec2(1.,s*.03))); c*=1.-.35*seam;
      float patchy=step(.80,vnoise(vec2(floor(l/3.7)*7.+3.,floor(s/9.)*1.7)))*step(.3,fract(s/9.))*step(.12,fract(l/3.7)); c*=1.-.16*patchy;
      float w=fwidth(l)*.8+.004, we=.35+.65*smoothstep(.25,.55,vnoise(vec2(l*9.,s*3.))+.25); float p=0.,y=0.;
      float e=abs(abs(l)-(uHalf-${city ? '.35' : '.42'})); p=max(p,smoothstep(.075+w,.075-w,e));
      ${city ? 'float ln=abs(abs(l)-uHalf*.5+.05); p=max(p,smoothstep(.06+w,.06-w,ln)*step(fract(s/9.),.4)); y=smoothstep(.06+w,.06-w,abs(abs(l)-.14)); float cz=mod(s+6.,120.); if(cz<4.2) p=max(p,smoothstep(.42,.5,abs(fract(l/1.1)-.5)*2.)*.95); if(cz>5.2&&cz<5.7&&l<0.) p=max(p,.95); if(cz>113.&&cz<113.5&&l>0.) p=max(p,.95);'
        : 'float solid=smoothstep(.0035,.0055,abs(vRd.z)); y=max(smoothstep(.06+w,.06-w,abs(l-.13))*max(solid,step(fract(s/11.),.42)),smoothstep(.06+w,.06-w,abs(l+.13))*solid);'}
      vec3 paint=mix(vec3(.72,.72,.70),vec3(.80,.50,.05),y/max(y+p,.001)); gPaint=clamp(max(p,y),0.,1.)*we; c=mix(c,paint*(.6+.6*tx.r),gPaint*.92);
      float low=vnoise(vec2(l*.9,s*.13))*.55+vnoise(vec2(l*.33+7.,s*.041))*.45+tr*.12; gPud=uWet*smoothstep(.62-.18*uWet,.74,low); c*=1.-.45*uWet*(1.-gPaint*.5); c*=1.-.35*gPud;
      diffuseColor.rgb=c*vec3(1.05,1.,.93);`,
    fRough: 'float roughnessFactor=mix(mix(.86,.62,gPaint),mix(.34,.04,gPud),smoothstep(.0,.5,uWet));',
    fLite: 'if(uWet>.05){ vec3 vw=normalize(vFogW); float F=.03+.97*pow(1.-clamp(-vw.y,0.,1.),5.); reflectedLight.indirectSpecular+=uSkyCol*1.05*F*uWet*(.35+.65*gPud); vec3 hr=reflect(vw,vec3(0.,1.,0.)); reflectedLight.indirectSpecular+=uSunCol*pow(max(dot(hr,uSunDir),0.),180.)*uWet*(.3+gPud); }',
    fNormal: q.normals ? 'vec3 pn=texture2D(normalMap,vNormalMapUv).xyz; vec2 px=(pn.xy*2.-1.)*normalScale*(1.-gPud)*(1.-.6*uWet); float rp=gPud*smoothstep(.75,1.,uWet); if(rp>0.){ vec2 g=vRd.xy*5.; vec2 ip=floor(g); float a=hash12(ip+floor(uTime*1.7)); vec2 o=fract(g)-.5; float d=length(o),r=fract(uTime*1.7)*.5; px+=normalize(o+1e-4)*sin((d-r)*60.)*smoothstep(.09,0.,abs(d-r))*(.5-r)*rp*step(.45,a); } normal=normalize(tbn*vec3(px,1.));' : undefined,
  });
  const pave = surf({ map: T.concrete.map, normalMap: T.concrete.nm, roughness: 1 }); pave.normalScale.set(.5, .5); fx(pave, { key: 'conc', packed: true, lamps: true, fRough: 'float roughnessFactor=mix(.85,.45,uWet); diffuseColor.rgb*=mix(1.,.62,uWet);' });
  const metal = surf({ color: 0x9a9fa3, metalness: .85, roughness: .42, side: THREE.DoubleSide }); fx(metal, { key: 'rail', lamps: true });
  const nl = 8;
  const secs = []; for (let a = 0; a < N; a += SEG) secs.push([a, Math.min(a + SEG, N)]);
  const at = (i, lat) => { const j = t.w(i); return [t.x[j] - t.tz[j] * lat, t.z[j] + t.tx[j] * lat, j]; };
  for (const [a, b] of secs) {
    const P = [], R = [], U = [], I = []; let r = 0; const curvy = i => t.k[t.w(i)];
    for (let i = a; i <= b; i += 2) { for (let k = 0; k <= nl; k++) { const lat = lerp(-h, h, k / nl), [x, z, j] = at(i, lat); P.push(x, t.y[j] + t.bank[j] * lat, z); R.push(lat, i * t.ds, curvy(i)); U.push(lat / 3.2, i * t.ds / 3.2); } if (r++) for (let k = 0; k < nl; k++) { const c = r * (nl + 1) - 2 * (nl + 1) + k, d = c + nl + 1; I.push(c, c + 1, d, d, c + 1, d + 1); } }
    const m = new THREE.Mesh(geo(P, I, { rd: [R, 3], uv: [U, 2] }), road); m.receiveShadow = true; m.renderOrder = 5; group.add(m);
  }
  // ---------- terreno ----------
  const ground = surf({ map: T.grass.map, normalMap: T.rock.nm, roughness: 1 }); ground.normalScale.set(.8, .8);
  fx(ground, {
    key: 'gnd' + (city ? 'C' : 'M') + (q.normals ? 'n' : ''), world: true, lamps: true, uniforms: { tForest: { value: T.forest.map }, tRock: { value: (T.cliff || T.rock).map }, tRock2: { value: T.rock.map }, tGravel: { value: city ? T.pave.map : T.gravel.map }, uFir: { value: t.c.fir > 1 ? .55 : .12 } },
    vPars: 'attribute vec2 gd; varying vec2 vGd; varying vec3 vWN;', vMain: 'vGd=gd; vWN=normal;', fPars: 'varying vec2 vGd; varying vec3 vWN; uniform sampler2D tForest,tRock,tRock2,tGravel; uniform float uFir; float gRock; vec2 gUv;',
    fMap: city ? /* glsl */`gUv=vWP.xz/2.4; gRock=0.; vec3 c=texture2D(tGravel,gUv).rgb*mix(.75,1.1,vnoise(vWP.xz*.21)); if(vGd.x<.35) c=vec3(.42)*mix(.8,1.1,vnoise(vWP.xz*3.)); c*=mix(1.,.5,uWet); diffuseColor.rgb=c;`
      : /* glsl */`
      vec3 wn=normalize(vWN); float sl=1.-wn.y; float n1=vnoise(vWP.xz*.021),n2=vnoise(vWP.xz*.13); vec2 u=vWP.xz;
      vec3 g=texture2D(map,u*.17).rgb; vec3 g2=texture2D(map,u*.023+.4).rgb; g=g*mix(.7,1.25,n2)*(.55+g2*1.7); g*=mix(vec3(.96,1.06,.58),vec3(.66,.98,.58),n1);
      float fo=smoothstep(.45,.62,n1*.6+n2*.4+uFir*.35-.05); vec3 f=texture2D(tForest,u*.21).rgb*vec3(.66,.64,.47); g=mix(g,f,fo*.8);
      float along=abs(wn.x)>abs(wn.z)?vWP.z:vWP.x; vec2 ru=vec2(along,vWP.y)*.09; vec3 rk=texture2D(tRock,ru).rgb*.62*mix(.75,1.15,n2); ${q.lite ? '' : 'vec3 r2=texture2D(tRock2,u*.035).rgb*.8; float d=length(vFogW); rk=mix(rk,r2,smoothstep(120.,420.,d));'}
      gRock=smoothstep(.20,.36,sl+(n2-.5)*.14); vec3 c=mix(g,rk,gRock); float sn=smoothstep(210.,300.,vWP.y+n1*70.)*smoothstep(.62,.35,sl); c=mix(c,vec3(.80,.84,.9),sn);
      float gv=smoothstep(2.6,.7,vGd.x+(n2-.5)*1.4); c=mix(c,texture2D(tGravel,u*.33).rgb*.72,gv*(1.-gRock)); c*=mix(1.,.62,uWet); gUv=mix(u*.17,ru*1.5,step(.5,gRock)); diffuseColor.rgb=c;`,
    fRough: 'float roughnessFactor=mix(.96,.55,uWet*.8);',
    fNormal: q.normals && !city ? 'vec2 px=(texture2D(normalMap,gUv).xy*2.-1.)*mix(.55,1.1,gRock)*smoothstep(160.,40.,length(vFogW)); normal=normalize(normal+(viewMatrix*vec4(px.x,0.,-px.y,0.)).xyz);' : 'normal=normalize(normal);',
  });
  const add = (P, I, D) => { if (!I.length) return; const g = geo(P, I, { gd: [D, 2], uv: DUMMY_UV(P.length / 3) }), m = new THREE.Mesh(g, ground); m.receiveShadow = true; m.renderOrder = 8; group.add(m); };
  const ribs = city ? [0, .001, .14, 2.2, 4.6, 9, 14, 20, 27] : [0, .5, 1.6, 3, 4.5, 7.5, 11, 16, 21, 27];
  for (const sg of [-1, 1]) for (const [a, b] of secs) {
    const P = [], D = [], I = []; const nr = ribs.length; let row = 0; const o = {};
    for (let i = a; i <= b; i += 2) { const j = t.w(i); for (let k = 0; k < nr; k++) { const lat = sg * (h + ribs[k] + (k ? 0 : -.02)), [x, z] = at(i, lat); o.i = j; o.f = 0; o.lat = lat; o.d = Math.abs(lat); let y = k === 0 ? t.roadY(j, 0, lat) - .01 : t.height(x, z, o, j, true); if (city) y = k === 0 ? 0 : .15; if (k === nr - 1) y -= city ? .1 : 1.2; P.push(x, y, z); D.push(city ? ribs[k] : ribs[k], 0); }
      const skip = q => t.bri[t.w(q)] || t.tun[t.w(q)]; if (row++ && !(skip(i) || skip(i - 2))) for (let k = 0; k < nr - 1; k++) { const c = (row - 2) * nr + k, d = c + nr; sg > 0 ? I.push(c, c + 1, d, d, c + 1, d + 1) : I.push(c, d, c + 1, d, d + 1, c + 1); } }
    add(P, I, D);
  }
  { // malla general por bloques
    const C = city ? 24 : 13, X = Math.ceil((-t.g0 + 340) / C), o = {}, B = 28, inT = o => t.tunR.length && o.i >= 0 && o.d < 17 && t.bump(t.tunR, o.i, 9) > .01;
    const H = new Float32Array((2 * X + 1) ** 2), F = new Uint8Array(H.length), W = 2 * X + 1;
    for (let a = 0; a < W; a++) for (let b = 0; b < W; b++) { const x = (b - X) * C, z = (a - X) * C; let y = t.height(x, z, o); if (o.i >= 0) { const tu = t.tun[o.i], br = t.bri[o.i]; if (!tu && !br) y -= (city ? .4 : 3) * smooth(30, 16, o.d); if (inT(o)) { F[a * W + b] = tu ? 1 : 2; } } H[a * W + b] = y; }
    for (let ba = 0; ba < W - 1; ba += B) for (let bb = 0; bb < W - 1; bb += B) { const P = [], I = [], D = [], na = Math.min(B, W - 1 - ba), nb = Math.min(B, W - 1 - bb); for (let a = 0; a <= na; a++) for (let b = 0; b <= nb; b++) { const q = (ba + a) * W + bb + b; P.push((bb + b - X) * C, H[q], (ba + a - X) * C); D.push(50, 0); } for (let a = 0; a < na; a++) for (let b = 0; b < nb; b++) { const q = (ba + a) * W + bb + b, f = [F[q], F[q + 1], F[q + W], F[q + W + 1]]; if (f.some(v => v) && !f.every(v => v === 1)) continue; const c = a * (nb + 1) + b, d = c + nb + 1; I.push(c, d, c + 1, c + 1, d, d + 1); } add(P, I, D); }
    // cordillera lejana
    if (!city) { const P = [], I = [], D = [], na = 120, nr = 16, r0 = X * C * .97; for (let r = 0; r <= nr; r++) for (let a = 0; a <= na; a++) { const th = a / na * Math.PI * 2, sq = 1 / Math.max(Math.abs(Math.cos(th)), Math.abs(Math.sin(th))), R = r0 * lerp(sq, 1, Math.min(1, r / 5)) * Math.pow(1.105, r) , x = Math.cos(th) * R, z = Math.sin(th) * R; const y = r === 0 ? t.base(x, z) - 4 : t.base(x, z) * (1 + r * .035) * lerp(1, .75, t.c.relief < .6 ? 1 : 0) + r * 6; P.push(x, y, z); D.push(50, 0); if (r && a) { const c = (r - 1) * (na + 1) + a - 1, d = c + na + 1; I.push(c, c + 1, d, d, c + 1, d + 1); } } add(P, I, D); }
  }
  // ---------- perfiles extruidos: vallas, puente, túnel ----------
  const extrude = (i0, i1, prof, latf, mat, { step = 2, uv = .4, flip = false } = {}) => { // prof: [dlat, y][]
    for (let a = i0; a < i1; a += SEG) { const b = Math.min(a + SEG, i1), P = [], U = [], I = []; let row = 0, n = 0; const L = [0]; for (let k = 1; k < prof.length; k++) L[k] = L[k - 1] + Math.hypot(prof[k][0] - prof[k - 1][0], prof[k][1] - prof[k - 1][1]);
      for (let i = a; ; i = Math.min(i + step, b)) { const lat0 = latf(i); for (let k = 0; k < prof.length; k++) for (const e of [0, 1]) { if ((k === 0 && !e) || (k === prof.length - 1 && e)) continue; const s = Math.sign(lat0) || 1, lat = lat0 + s * prof[k][0], [x, z, j] = at(i, lat); P.push(x, t.roadY(j, 0, Math.max(-h, Math.min(h, lat))) + prof[k][1], z); U.push(i * t.ds * uv, L[k] * uv); } n = (prof.length - 1) * 2; if (row++) for (let k = 0; k < n; k += 2) { const c = (row - 2) * n + k, d = c + n, f = (Math.sign(latf(i)) > 0) !== flip; f ? I.push(c, d, c + 1, c + 1, d, d + 1) : I.push(c, c + 1, d, c + 1, d + 1, d); } if (i >= b) break; }
      const m = new THREE.Mesh(geo(P, I, { uv: [U, 2] }), mat); m.castShadow = m.receiveShadow = true; m.renderOrder = 3; group.add(m); } };
  const runs = (f) => { const o = []; let s = -1; for (let i = 0; i <= N; i++) { const v = i < N && f(i); if (v && s < 0) s = i; if (!v && s >= 0) { if (i - s > 3) o.push([s, i - 1 + (i === N ? 1 : 0)]); s = -1; } } return o; };
  const posts = [];
  if (!city) for (const [sg, B] of [[-1, t.bl], [1, t.br]]) for (const [a, b] of runs(i => B[i] && !t.bri[i] && !t.tun[i])) {
    const w = i => sg * (h + 1.3); extrude(a, b, [[.0, .44], [-.045, .50], [-.045, .55], [.02, .60], [.02, .64], [-.045, .69], [-.045, .74], [0, .80]], w, metal, { uv: .3 }); for (let i = a; i <= b; i += 2) { const [x, z, j] = at(i, sg * (h + 1.4)); posts.push([x, t.height(x, z, {}, j) + .35, z, Math.atan2(t.tx[j], t.tz[j])]); }
  }
  if (posts.length) { const g = new THREE.BoxGeometry(.12, 1, .09), m = new THREE.InstancedMesh(g, metal, posts.length), M = new THREE.Matrix4(); posts.forEach((p, i) => { M.makeRotationY(p[3]).setPosition(p[0], p[1], p[2]); m.setMatrixAt(i, M); }); m.frustumCulled = false; group.add(m); }
  for (const [a, b] of t.briR) { for (const sg of [-1, 1]) { extrude(a - 4, b + 4, [[0, 0], [.02, .3], [.12, .82], [.34, .82], [.42, 0], [.42, -.9], [-2.2, -1.5], [-h - .6, -1.6]], () => sg * (h + .4), pave, { uv: .25 }); extrude(a - 4, b + 4, [[0, 1.02], [-.03, 1.06], [0, 1.1], [.05, 1.06], [0, 1.02]], () => sg * (h + .62), metal); }
    const pg = new THREE.CylinderGeometry(1.1, 1.3, 40, 14); for (let i = a + 12; i < b - 6; i += 18) for (const sg of [-1, 1]) { const [x, z, j] = at(i, sg * h * .55), m = new THREE.Mesh(pg, pave); m.position.set(x, t.y[j] - 21.4, z); group.add(m); } }
  // túnel
  const lampMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(5, 3.9, 2.4) }); fx(lampMat, { key: 'emi' });
  for (const [a, b] of t.tunR) {
    const wt = h + 1.35, tun = surf({ map: T.concrete.map, normalMap: T.concrete.nm, roughness: .8, side: THREE.DoubleSide }); tun.normalScale.set(.8, .8);
    const lampG = `float ls=vTs.x; float ph=(fract(ls/12.)-.5)*12.; vec3 lp=vec3(1.,.74,.44); float lh=1./(1.+ph*ph*.028+pow(max(5.2-vTs.y,0.),2.)*.05);`;
    fx(tun, { key: 'tun' + h, packed: true, vPars: 'attribute vec2 ts; varying vec2 vTs;', vMain: 'vTs=ts;', fPars: 'varying vec2 vTs; uniform vec2 uTR;', uniforms: { uTR: { value: new THREE.Vector2(a * t.ds, b * t.ds) } }, fRough: 'float roughnessFactor=.55; if(vTs.y<1.3&&vTs.y>.2) diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.62,.60,.52),.55);',
      fLights: `float edge=smoothstep(22.,0.,min(vTs.x-uTR.x,uTR.y-vTs.x)); reflectedLight.directDiffuse*=0.; reflectedLight.directSpecular*=0.; reflectedLight.indirectDiffuse*=.03+edge*.5; reflectedLight.indirectSpecular*=.04+edge*.3; ${lampG} reflectedLight.indirectDiffuse+=material.diffuseColor*lp*lh*.85;` });
    const prof = [[h - .03, -.02], [h, .15], [wt, .17], [wt, 1.3], [wt, 3.0]]; for (let q = 1; q <= 11; q++) { const an = q / 12 * Math.PI; prof.push([Math.cos(an) * wt, 3 + Math.sin(an) * 3.1]); } prof.push([-wt, 3.0], [-wt, 1.3], [-wt, .17], [-h, .15], [-h + .03, -.02]);
    for (let s = a; s < b; s += 50) { const e = Math.min(s + 50, b), P = [], U = [], TS = [], I = []; let row = 0; for (let i = s; i <= e; i += 2) { let L = 0; prof.forEach((p, k) => { if (k) L += Math.hypot(p[0] - prof[k - 1][0], p[1] - prof[k - 1][1]); const [x, z, j] = at(i, p[0]); P.push(x, t.y[j] + p[1], z); U.push(i * t.ds * .22, L * .22); TS.push(i * t.ds, p[1]); }); const n = prof.length; if (row++) for (let k = 0; k < n - 1; k++) { const c = (row - 2) * n + k, d = c + n; I.push(c, d, c + 1, c + 1, d, d + 1); } } const m = new THREE.Mesh(geo(P, I, { uv: [U, 2], ts: [TS, 2] }), tun); m.renderOrder = 4; m.castShadow = true; group.add(m); }
    const lg = new THREE.BoxGeometry(.5, .08, 1.6), lm = new THREE.InstancedMesh(lg, lampMat, Math.floor((b - a) * t.ds / 12) + 1), M = new THREE.Matrix4(); let c = 0; for (let s = Math.ceil(a * t.ds / 12) * 12 + 6; s < b * t.ds && c < lm.count; s += 12) { const o = t.pose(s, 0, {}); M.makeRotationY(Math.atan2(o.tx, o.tz)).setPosition(o.x, o.y + 5.95, o.z); lm.setMatrixAt(c++, M); } lm.count = c; lm.frustumCulled = false; group.add(lm);
    // bocas del túnel con muro de contención
    for (const [i, dir] of [[a, -1], [b, 1]]) { const W2 = 17, Ht = 12.5, sh = new THREE.Shape([[-W2, -3], [W2, -3], [W2, Ht - 3], [8, Ht], [-8, Ht], [-W2, Ht - 3]].map(p => new THREE.Vector2(...p))); const ho = new THREE.Path(); ho.moveTo(-wt, -1); ho.lineTo(-wt, 3); for (let q = 1; q <= 16; q++) { const an = Math.PI - q / 16 * Math.PI; ho.lineTo(Math.cos(an) * wt, 3 + Math.sin(an) * 3.1); } ho.lineTo(wt, -1); ho.closePath(); sh.holes.push(ho); const g = new THREE.ExtrudeGeometry(sh, { depth: 1.1, bevelEnabled: false, curveSegments: 1 }); const uv = g.attributes.uv; for (let k = 0; k < uv.count; k++) uv.setXY(k, uv.getX(k) * .22, uv.getY(k) * .22); const m = new THREE.Mesh(g, pave), j = t.w(i); m.position.set(t.x[j], t.y[j], t.z[j]); m.rotation.y = Math.atan2(t.tx[j] * dir, t.tz[j] * dir); m.translateZ(-.6); m.castShadow = m.receiveShadow = true; group.add(m); }
  }
  // el asfalto dentro del túnel: luz de lámparas y sin cielo
  if (t.tunR.length) { const R = t.tunR.map(r => r.map(i => i * t.ds)); const m = road.onBeforeCompile; road.onBeforeCompile = s => { m(s); s.fragmentShader = s.fragmentShader.replace('#include <aomap_fragment>', `{ float ts=vRd.y; float in0=${R.map(r => `smoothstep(${r[0].toFixed(1)},${(r[0] + 3).toFixed(1)},ts)*smoothstep(${r[1].toFixed(1)},${(r[1] - 3).toFixed(1)},ts)`).join('+')}; float edge=${R.map(r => `smoothstep(24.,0.,min(ts-${r[0].toFixed(1)},${r[1].toFixed(1)}-ts))`).join('+')}; float ph=(fract(ts/12.)-.5)*12.; float a=in0; reflectedLight.directDiffuse*=1.-a; reflectedLight.directSpecular*=1.-a; reflectedLight.indirectDiffuse*=mix(1.,.04+edge*.5,a); reflectedLight.indirectSpecular*=mix(1.,.05+edge*.4,a); reflectedLight.indirectDiffuse+=a*material.diffuseColor*vec3(1.,.74,.44)*.8/(1.+ph*ph*.03+vRd.x*vRd.x*.02);
      vec3 vw=normalize(vFogW); vec3 rf=reflect(vw,vec3(0.,1.,0.)); float sp=pow(max(0.,1.-abs(vRd.x)/(1.2+gPud*2.+abs(vw.y)*8.)),2.)*pow(1.-abs(vw.y),4.); reflectedLight.indirectSpecular+=a*vec3(1.,.74,.44)*sp*.35*(1.-roughnessFactor*.8); }\n#include <aomap_fragment>`); }; const k0 = road.customProgramCacheKey(); road.customProgramCacheKey = () => k0 + JSON.stringify(R); }
  signs(t, group, at, metal, city);
  return { T, road, ground, pave, metal };
}
function signs(t, group, at, metal, city) {
  const c = document.createElement('canvas'); c.width = 1024; c.height = 512; const g = c.getContext('2d'), cell = (i, f) => { g.save(); g.translate((i % 4) * 256, (i >> 2) * 256); f(); g.restore(); }; g.textAlign = 'center'; g.textBaseline = 'middle';
  const chev = d => () => { g.fillStyle = '#e8b400'; g.fillRect(0, 0, 256, 256); g.fillStyle = '#111'; g.beginPath(); const p = d > 0 ? [[60, 20], [130, 20], [205, 128], [130, 236], [60, 236], [135, 128]] : [[196, 20], [126, 20], [51, 128], [126, 236], [196, 236], [121, 128]]; p.forEach((q, i) => i ? g.lineTo(...q) : g.moveTo(...q)); g.fill(); };
  const lim = n => () => { g.fillStyle = '#f2f2f0'; g.fillRect(0, 0, 256, 256); g.strokeStyle = '#b3131b'; g.lineWidth = 24; g.beginPath(); g.arc(128, 116, 88, 0, 7); g.stroke(); g.fillStyle = '#111'; g.font = '700 96px Saira,sans-serif'; g.fillText(n, 128, 112); g.font = '600 30px Saira,sans-serif'; g.fillText('km/h', 128, 158); g.fillText('MÁXIMA', 128, 234); };
  const curve = d => () => { g.fillStyle = '#e8b400'; g.save(); g.translate(128, 128); g.rotate(Math.PI / 4); g.fillRect(-88, -88, 176, 176); g.strokeStyle = '#111'; g.lineWidth = 5; g.strokeRect(-80, -80, 160, 160); g.restore(); g.lineWidth = 18; g.strokeStyle = '#111'; g.beginPath(); g.moveTo(128 - d * 18, 190); g.lineTo(128 - d * 18, 130); g.quadraticCurveTo(128 - d * 18, 96, 128 + d * 20, 84); g.stroke(); g.beginPath(); g.moveTo(128 + d * 52, 74); g.lineTo(128 + d * 14, 62); g.lineTo(128 + d * 24, 104); g.fillStyle = '#111'; g.fill(); };
  cell(0, chev(1)); cell(1, chev(-1)); cell(2, lim(60)); cell(3, lim(90)); cell(4, curve(1)); cell(5, curve(-1)); cell(6, lim(50)); cell(7, () => { g.fillStyle = '#0b5a34'; g.fillRect(0, 48, 256, 160); g.strokeStyle = g.fillStyle = '#fff'; g.lineWidth = 6; g.strokeRect(8, 56, 240, 144); g.font = '600 38px Saira,sans-serif'; g.fillText(t.city ? 'CENTRO' : 'MIRADOR', 128, 104); g.font = '500 34px Saira,sans-serif'; g.fillText('2 km', 128, 156); });
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8; const mat = surf({ map: tex, alphaTest: .5, roughness: .5, side: THREE.DoubleSide }); fx(mat, { key: 'sign', lamps: true });
  const P = [], U = [], I = [], poles = []; const put = (i, lat, type, size, y, sg) => { const [x, z, j] = at(i, lat); if (t.tun[j] || t.bri[j]) return; const f = sg, tx = t.tx[j] * f, tz = t.tz[j] * f, rx = -tz, rz = tx, gy = Math.max(t.height(x, z, {}, j), t.y[j] - 1.5), n = P.length / 3, u = (type % 4) / 4, v = 1 - (type >> 2) / 2; for (const [a, b] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { P.push(x + rx * a * size / 2, gy + y + b * size / 2, z + rz * a * size / 2); U.push(u + (a + 1) / 8, v - .5 + (b + 1) / 4); } I.push(n, n + 1, n + 2, n, n + 2, n + 3); poles.push([x + tx * .05, gy, z + tz * .05, y + size * .3]); };
  const N = t.n; let last = -999; if (!city) for (let i = 0; i < N; i += 4) { const k = t.k[i], ks = Math.max(...[10, 20, 30].map(q => Math.abs(t.k[t.w(i + q)]))); if (Math.abs(k) > .0078) for (const f of [1, -1]) put(i, -Math.sign(k) * (t.half + 2.6), (f > 0) === (k > 0) ? 0 : 1, .62, 1.25, f); if (ks > .0075 && Math.abs(k) < .005 && i - last > 90) { last = i; const s = Math.sign(t.k[t.w(i + 25)]); put(i, t.half + 2.4, s > 0 ? 4 : 5, 1.0, 2.1, 1); put(i + 12, t.half + 2.4, 2, .85, 2.1, 1); } }
  for (let i = 60; i < N; i += 420) { put(i, t.half + 2.4, city ? 6 : 3, .85, 2.3, 1); put(i + 90, -(t.half + 2.4), 7, 1.5, 2.6, -1); }
  if (P.length) { const m = new THREE.Mesh(geo(P, I, { uv: [U, 2] }), mat); m.castShadow = true; group.add(m); const pg = new THREE.CylinderGeometry(.035, .035, 1, 6).translate(0, .5, 0), pm = new THREE.InstancedMesh(pg, metal, poles.length), M = new THREE.Matrix4(); poles.forEach((p, i) => { M.makeScale(1, p[3], 1).setPosition(p[0], p[1], p[2]); pm.setMatrixAt(i, M); }); pm.frustumCulled = false; group.add(pm); }
}
