// Materiales de carretera, terreno, túneles y señales; geometrías compartidas de los objetos repetidos.
import * as THREE from 'three';
import { fx, surf } from '../core/fx.js';
import { Q } from '../core/settings.js';
export async function materials(t, as) {
  const q = Q(), T = Object.fromEntries(await Promise.all(['asphalt', 'grass', 'forest', 'rock', 'concrete', 'gravel', 'pave', 'cliff'].map(async n => [n, await as.pbr(n)])));
  const mkRoad = wide => { const h = wide ? 7.4 : 4.1, road = surf({ map: T.asphalt.map, normalMap: T.asphalt.nm, roughness: 1, metalness: 0 }); road.normalScale.set(.55, .55);
  fx(road, {
    key: 'road' + (wide ? 'C' : 'M') + (q.normals ? 'n' : ''), packed: q.normals, lamps: true, uniforms: { uHalf: { value: h } }, vPars: 'attribute vec4 rd; attribute vec2 rt; varying vec4 vRd; varying vec2 vRt;', vMain: 'vRd=rd; vRt=rt;',
    fPars: 'varying vec4 vRd; varying vec2 vRt; uniform float uHalf; float gPud,gPaint;',
    fMap: /* glsl */`
      float l=vRd.x,s=vRd.y,ed=vRt.x,ok=step(0.,ed),ap=l*sign(vRt.y); vec4 tx=texture2D(map,vMapUv); vec4 t2=texture2D(map,vMapUv*.137+.31); float big=vnoise(vec2(l*.35,s*.05))*.6+vnoise(vec2(l*1.3,s*.21))*.4;
      vec3 c=tx.rgb*mix(.62,1.12,t2.r*1.6)*mix(.8,1.12,big);
      float al=${wide ? 'abs(abs(l)-uHalf*.5); al=abs(al-uHalf*.25)' : 'abs(abs(l)-uHalf*.5)'}; float tr=smoothstep(.55,.0,abs(al-${wide ? '.0' : '.8'})); c*=1.-.20*tr*(.6+.6*big)*ok;
      float seam=ok*smoothstep(.05,.0,abs(l+.02+.05*sin(s*.31)))*step(.35,vnoise(vec2(1.,s*.03))); c*=1.-.35*seam;
      float patchy=step(.80,vnoise(vec2(floor(l/3.7)*7.+3.,floor(s/9.)*1.7)))*step(.3,fract(s/9.))*step(.12,fract(l/3.7)); c*=1.-.16*patchy;
      float w=fwidth(l)*.8+.004, we=.35+.65*smoothstep(.25,.55,vnoise(vec2(l*9.,s*3.))+.25); float p=0.,y=0.;
      float e=abs(abs(l)-(uHalf-${wide ? '.35' : '.42'})); p=max(p,smoothstep(.075+w,.075-w,e));
      ${wide ? 'float ln=abs(abs(l)-uHalf*.5+.05); p=max(p,smoothstep(.06+w,.06-w,ln)*step(fract(s/9.),.4)); y=smoothstep(.06+w,.06-w,abs(abs(l)-.14)); if(ed<8.) y*=step(6.,ed); if(abs(vRt.y)>1.5&&ed>1.2&&ed<4.4) p=smoothstep(.42,.5,abs(fract(l/1.1)-.5)*2.)*.95; if(ed>5.6&&ed<6.1&&ap>0.) p=.95;'
        : 'float solid=max(smoothstep(.0035,.0055,abs(vRd.z)),step(ed,42.)); y=max(smoothstep(.06+w,.06-w,abs(l-.13))*max(solid,step(fract(s/11.),.42)),smoothstep(.06+w,.06-w,abs(l+.13))*solid); y*=step(1.6,ed); if(ed>1.&&ed<1.5&&ap>0.) p=.95;'}
      p*=ok; y*=ok; vec3 paint=mix(vec3(.72,.72,.70),vec3(.80,.50,.05),y/max(y+p,.001)); gPaint=clamp(max(p,y),0.,1.)*we; c=mix(c,paint*(.6+.6*tx.r),gPaint*.92);
      float low=vnoise(vec2(l*.9,s*.13))*.55+vnoise(vec2(l*.33+7.,s*.041))*.45+tr*.12; gPud=uWet*smoothstep(.62-.18*uWet,.74,low); c*=1.-.45*uWet*(1.-gPaint*.5); c*=1.-.35*gPud;
      diffuseColor.rgb=c*vec3(1.05,1.,.93);`,
    fRough: 'float roughnessFactor=mix(mix(.86,.62,gPaint),mix(.34,.04,gPud),smoothstep(.0,.5,uWet));',
    fLite: 'if(uWet>.05){ vec3 vw=normalize(vFogW); float F=.03+.97*pow(1.-clamp(-vw.y,0.,1.),5.); reflectedLight.indirectSpecular+=uSkyCol*1.05*F*uWet*(.35+.65*gPud); vec3 hr=reflect(vw,vec3(0.,1.,0.)); reflectedLight.indirectSpecular+=uSunCol*pow(max(dot(hr,uSunDir),0.),180.)*uWet*(.3+gPud); }',
    fNormal: q.normals ? 'vec3 pn=texture2D(normalMap,vNormalMapUv).xyz; vec2 px=(pn.xy*2.-1.)*normalScale*(1.-gPud)*(1.-.6*uWet); float rp=gPud*smoothstep(.75,1.,uWet); if(rp>0.){ vec2 g=vRd.xy*5.; vec2 ip=floor(g); float a=hash12(ip+floor(uTime*1.7)); vec2 o=fract(g)-.5; float d=length(o),r=fract(uTime*1.7)*.5; px+=normalize(o+1e-4)*sin((d-r)*60.)*smoothstep(.09,0.,abs(d-r))*(.5-r)*rp*step(.45,a); } normal=normalize(tbn*vec3(px,1.));' : undefined,
  });
  // dentro del túnel: luz de lámparas y sin cielo (vRd.w = metros desde la boca)
  const m0 = road.onBeforeCompile; road.onBeforeCompile = s => { m0(s); s.fragmentShader = s.fragmentShader.replace('#include <aomap_fragment>', `if(vRd.w>-1.){ float ts=vRd.y; float a=smoothstep(0.,3.,vRd.w); float edge=smoothstep(24.,0.,vRd.w); float ph=(fract(ts/12.)-.5)*12.; reflectedLight.directDiffuse*=1.-a; reflectedLight.directSpecular*=1.-a; reflectedLight.indirectDiffuse*=mix(1.,.04+edge*.5,a); reflectedLight.indirectSpecular*=mix(1.,.05+edge*.4,a); reflectedLight.indirectDiffuse+=a*material.diffuseColor*vec3(1.,.74,.44)*.8/(1.+ph*ph*.03+vRd.x*vRd.x*.02);
      vec3 vw=normalize(vFogW); vec3 rf=reflect(vw,vec3(0.,1.,0.)); float sp=pow(max(0.,1.-abs(vRd.x)/(1.2+gPud*2.+abs(vw.y)*8.)),2.)*pow(1.-abs(vw.y),4.); reflectedLight.indirectSpecular+=a*vec3(1.,.74,.44)*sp*.35*(1.-roughnessFactor*.8); }\n#include <aomap_fragment>`); }; return road; };
  const mkGround = city => { const ground = surf({ map: T.grass.map, normalMap: T.rock.nm, roughness: 1 }); ground.normalScale.set(.8, .8);
  fx(ground, {
    key: 'gnd' + (city ? 'C' : 'M') + (q.normals ? 'n' : ''), world: true, lamps: true, uniforms: { tForest: { value: T.forest.map }, tRock: { value: T.cliff.map }, tRock2: { value: T.rock.map }, tGravel: { value: T.gravel.map }, tPave: { value: T.pave.map }, uFir: { value: .06 } },
    vPars: 'attribute vec2 gd; varying vec2 vGd; varying vec3 vWN;', vMain: 'vGd=gd; vWN=normal;', fPars: `varying vec2 vGd; varying vec3 vWN; uniform sampler2D tForest,tRock,tRock2,tGravel${city ? ',tPave' : ''}; uniform float uFir; float gRock; vec2 gUv;`,
    fMap: /* glsl */`
      vec3 wn=normalize(vWN); float sl=1.-wn.y; float n1=vnoise(vWP.xz*.021),n2=vnoise(vWP.xz*.13); vec2 u=vWP.xz;
      vec3 g=texture2D(map,u*.17).rgb; vec3 g2=texture2D(map,u*.023+.4).rgb; g=g*mix(.7,1.25,n2)*(.55+g2*1.7); g*=mix(vec3(.80,1.05,.52),vec3(.66,.98,.58),n1);
      float fo=smoothstep(.45,.62,n1*.6+n2*.4+uFir*.35-.05); vec3 f=texture2D(tForest,u*.21).rgb*vec3(.66,.64,.47); g=mix(g,f,fo*.8);
      float along=abs(wn.x)>abs(wn.z)?vWP.z:vWP.x; vec2 ru=vec2(along,vWP.y)*.09; vec3 rk=texture2D(tRock,ru).rgb*.62*mix(.75,1.15,n2); ${q.lite ? '' : 'vec3 r2=texture2D(tRock2,u*.035).rgb*.8; float d=length(vFogW); rk=mix(rk,r2,smoothstep(120.,420.,d));'}
      gRock=smoothstep(.20,.36,sl+(n2-.5)*.14); vec3 c=mix(g,rk,gRock); float sn=smoothstep(240.,330.,vWP.y+n1*80.)*smoothstep(.62,.35,sl); c=mix(c,vec3(.80,.84,.9)*mix(.80,1.04,n2*.6+n1*.4),sn);
      float gv=smoothstep(2.6,.7,vGd.x+(n2-.5)*1.4); c=mix(c,texture2D(tGravel,u*.33).rgb*.72,gv*(1.-gRock)); c=mix(c,texture2D(tGravel,u*.09).rgb*vec3(1.25,1.12,.86)+.06,smoothstep(3.9,2.4,vWP.y+n2*1.3)); c*=mix(1.,.45,smoothstep(1.,-.2,vWP.y)); ${city ? 'float ub=smoothstep(.35,.65,vGd.y); if(ub>0.){ vec3 pv=texture2D(tPave,u/2.4).rgb*mix(.75,1.1,vnoise(u*.21)); if(vGd.x<.35) pv=vec3(.42)*mix(.8,1.1,vnoise(u*3.)); c=mix(c,pv,ub); gRock*=1.-ub; }' : ''} c*=mix(1.,.62,uWet); gUv=mix(u*.17,ru*1.5,step(.5,gRock)); diffuseColor.rgb=c;`,
    fRough: 'float roughnessFactor=mix(.96,.55,uWet*.8);',
    fNormal: q.normals ? 'vec2 px=(texture2D(normalMap,gUv).xy*2.-1.)*mix(.55,1.1,gRock)*smoothstep(160.,40.,length(vFogW)); normal=normalize(normal+(viewMatrix*vec4(px.x,0.,-px.y,0.)).xyz);' : 'normal=normalize(normal);',
  });
  return ground; };
  const pave = surf({ map: T.concrete.map, normalMap: T.concrete.nm, roughness: 1 }); pave.normalScale.set(.5, .5); fx(pave, { key: 'conc', packed: true, lamps: true, fRough: 'float roughnessFactor=mix(.85,.45,uWet); diffuseColor.rgb*=mix(1.,.62,uWet);' });
  const metal = surf({ color: 0x9a9fa3, metalness: .85, roughness: .42, side: THREE.DoubleSide }); fx(metal, { key: 'rail', lamps: true });
  const tunnel = surf({ map: T.concrete.map, normalMap: T.concrete.nm, roughness: .8, side: THREE.DoubleSide }); tunnel.normalScale.set(.8, .8);
  fx(tunnel, { key: 'tun', packed: true, vPars: 'attribute vec3 ts; varying vec3 vTs;', vMain: 'vTs=ts;', fPars: 'varying vec3 vTs;', fRough: 'float roughnessFactor=.55; if(vTs.y<1.3&&vTs.y>.2) diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.62,.60,.52),.55);',
    fLights: `float edge=smoothstep(22.,0.,vTs.z); reflectedLight.directDiffuse*=0.; reflectedLight.directSpecular*=0.; reflectedLight.indirectDiffuse*=.03+edge*.5; reflectedLight.indirectSpecular*=.04+edge*.3; float ls=vTs.x; float ph=(fract(ls/12.)-.5)*12.; vec3 lp=vec3(1.,.74,.44); float lh=1./(1.+ph*ph*.028+pow(max(5.2-vTs.y,0.),2.)*.05); reflectedLight.indirectDiffuse+=material.diffuseColor*lp*lh*.85;` });
  const emi = new THREE.MeshBasicMaterial({ color: new THREE.Color(5, 3.9, 2.4) }); fx(emi, { key: 'emi' });
  return { T, road: mkRoad(false), roadW: mkRoad(true), ground: mkGround(false), groundC: mkGround(true), pave, metal, tunnel, emi, ...signs(t) };
}
/** Boca de túnel con muro de contención */
export function portal(h) {
  const wt = h + 1.35, W2 = h + 12.9, Ht = 12.5, sh = new THREE.Shape([[-W2, -3], [W2, -3], [W2, Ht - 3], [8, Ht], [-8, Ht], [-W2, Ht - 3]].map(p => new THREE.Vector2(...p))); const ho = new THREE.Path(); ho.moveTo(-wt, -1); ho.lineTo(-wt, 3); for (let q = 1; q <= 16; q++) { const an = Math.PI - q / 16 * Math.PI; ho.lineTo(Math.cos(an) * wt, 3 + Math.sin(an) * 3.1); } ho.lineTo(wt, -1); ho.closePath(); sh.holes.push(ho);
  const g = new THREE.ExtrudeGeometry(sh, { depth: 1.1, bevelEnabled: false, curveSegments: 1 }), uv = g.attributes.uv; for (let k = 0; k < uv.count; k++) uv.setXY(k, uv.getX(k) * .22, uv.getY(k) * .22); g.translate(0, 0, -.6); g.clearGroups(); return g;
}
function signs(t) {
  const c = document.createElement('canvas'); c.width = 1024; c.height = 512; const g = c.getContext('2d'), cell = (i, f) => { g.save(); g.translate((i % 4) * 256, (i >> 2) * 256); f(); g.restore(); }; g.textAlign = 'center'; g.textBaseline = 'middle';
  const chev = d => () => { g.fillStyle = '#e8b400'; g.fillRect(0, 0, 256, 256); g.fillStyle = '#111'; g.beginPath(); const p = d > 0 ? [[60, 20], [130, 20], [205, 128], [130, 236], [60, 236], [135, 128]] : [[196, 20], [126, 20], [51, 128], [126, 236], [196, 236], [121, 128]]; p.forEach((q, i) => i ? g.lineTo(...q) : g.moveTo(...q)); g.fill(); };
  const lim = n => () => { g.fillStyle = '#f2f2f0'; g.fillRect(0, 0, 256, 256); g.strokeStyle = '#b3131b'; g.lineWidth = 24; g.beginPath(); g.arc(128, 116, 88, 0, 7); g.stroke(); g.fillStyle = '#111'; g.font = '700 96px Saira,sans-serif'; g.fillText(n, 128, 112); g.font = '600 30px Saira,sans-serif'; g.fillText('km/h', 128, 158); g.fillText('MÁXIMA', 128, 234); };
  const curve = d => () => { g.fillStyle = '#e8b400'; g.save(); g.translate(128, 128); g.rotate(Math.PI / 4); g.fillRect(-88, -88, 176, 176); g.strokeStyle = '#111'; g.lineWidth = 5; g.strokeRect(-80, -80, 160, 160); g.restore(); g.lineWidth = 18; g.strokeStyle = '#111'; g.beginPath(); g.moveTo(128 - d * 18, 190); g.lineTo(128 - d * 18, 130); g.quadraticCurveTo(128 - d * 18, 96, 128 + d * 20, 84); g.stroke(); g.beginPath(); g.moveTo(128 + d * 52, 74); g.lineTo(128 + d * 14, 62); g.lineTo(128 + d * 24, 104); g.fillStyle = '#111'; g.fill(); };
  cell(0, chev(1)); cell(1, chev(-1)); cell(2, lim(60)); cell(3, lim(90)); cell(4, curve(1)); cell(5, curve(-1)); cell(6, lim(50)); cell(7, () => { g.fillStyle = '#0b5a34'; g.fillRect(0, 48, 256, 160); g.strokeStyle = g.fillStyle = '#fff'; g.lineWidth = 6; g.strokeRect(8, 56, 240, 144); g.font = '600 38px Saira,sans-serif'; g.fillText('MIRADOR', 128, 104); g.font = '500 34px Saira,sans-serif'; g.fillText('2 km', 128, 156); });
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8; const mat = surf({ map: tex, alphaTest: .5, roughness: .5, side: THREE.DoubleSide }); fx(mat, { key: 'sign', lamps: true });

  // rótulos de destino: uno por sentido de cada enlace
  const b = document.createElement('canvas'); b.width = 1024; b.height = 2048; const k = b.getContext('2d'); k.textBaseline = 'middle'; k.lineWidth = 3;
  for (const e of t.edges) if (!e.city) for (const s of [0, 1]) { const q = (e.id * 2 + s) % 128, x = (q % 4) * 256, y = (q >> 2) * 64; k.fillStyle = e.wide ? '#0c3f86' : '#0b5a34'; k.fillRect(x, y, 256, 64); k.strokeStyle = k.fillStyle = '#fff'; k.strokeRect(x + 4, y + 4, 248, 56); k.textAlign = 'left'; k.font = '600 30px Saira,sans-serif'; k.fillText(t.nodes[s ? e.a : e.b].name, x + 14, y + 34, 168); k.textAlign = 'right'; k.fillText(Math.max(1, Math.round(e.len / 1000)) + ' km', x + 244, y + 34, 56); }
  const bt = new THREE.CanvasTexture(b); bt.colorSpace = THREE.SRGBColorSpace; bt.anisotropy = 8; const board = surf({ map: bt, roughness: .5, side: THREE.DoubleSide }); fx(board, { key: 'sign', lamps: true }); return { sign: mat, board };
}
