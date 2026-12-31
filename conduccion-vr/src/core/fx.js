// Uniformes globales y parches de sombreado compartidos por todos los materiales:
// niebla con altura en espacio de pantalla, luminarias, faros y normales empaquetadas.
import * as THREE from 'three';
import { Q } from './settings.js';
import { DEF, DEF_MAIN } from '../cars/deform.js';
export const LAMPS = 6;
// ruido precalculado: una lectura de textura en vez de cuatro funciones hash
const noi = (() => { const n = 256, d = new Uint8Array(n * n); let a = 9871; for (let i = 0; i < d.length; i++) { a = Math.imul(a ^ a >>> 15, a | 1); a ^= a + Math.imul(a ^ a >>> 7, a | 61); d[i] = (a ^ a >>> 14) & 255; a = a + 0x6D2B79F5 | 0; } const t = new THREE.DataTexture(d, n, n, THREE.RedFormat); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = t.magFilter = THREE.LinearFilter; t.unpackAlignment = 1; t.needsUpdate = true; return t; })();
export const G = {
  uNoi: { value: noi },
  uTime: { value: 0 }, uFogCol: { value: new THREE.Vector3(.6, .6, .65) }, uFogSun: { value: new THREE.Vector3(1, .9, .7) },
  uSunDir: { value: new THREE.Vector3(0, 1, 0) }, uFog: { value: new THREE.Vector4(.001, .01, 0, 0) },
  uSunCol: { value: new THREE.Color() }, uSkyCol: { value: new THREE.Color() }, uGndCol: { value: new THREE.Color() },
  uWet: { value: 0 }, uNight: { value: 0 },
  uLamp: { value: Array.from({ length: LAMPS }, () => new THREE.Vector4(0, -999, 0, 0)) }, uLampCol: { value: new THREE.Color(1, .72, .42) },
  uHLp: { value: new THREE.Vector3() }, uHLd: { value: new THREE.Vector3(0, 0, -1) }, uHLi: { value: 0 },
  uCarSun: { value: 1 }, uCarAmb: { value: 1 }, uCarTun: { value: 0 },
};
export const COMMON = /* glsl */`
uniform float uTime,uWet,uNight,uHLi; uniform vec3 uFogCol,uFogSun,uSunDir,uHLp,uHLd,uLampCol,uSunCol,uSkyCol,uGndCol; uniform vec4 uFog; uniform vec4 uLamp[${LAMPS}]; uniform sampler2D uNoi;
vec3 applyFog(vec3 c, vec3 w){
  float d=length(w); vec3 dir=w/max(d,1e-4); float t=clamp(uFog.y*w.y,-6.,30.);
  float k=abs(t)<1e-3?1.:(1.-exp(-t))/t; float od=uFog.x*exp(-uFog.y*max(cameraPosition.y-uFog.z,0.))*d*k;
  float s=max(dot(dir,uSunDir),0.); s*=s; return mix(c,mix(uFogCol,uFogSun,s*s),1.-exp(-od)); }
float hash12(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float vnoise(vec2 p){ vec2 i=floor(p),f=p-i; f=f*f*(3.-2.*f); return texture2D(uNoi,(i+f+.5)*.00390625).r; }
float headBeam(vec3 w, out vec3 L){ vec3 v=w-uHLp; float d=length(v); v/=d; L=-v; vec3 r=normalize(cross(uHLd,vec3(0,1,0)));
  float x=dot(v,r), y=v.y-uHLd.y, z=dot(v,uHLd); if(z<.1) return 0.;
  float b=exp(-x*x*9.)*smoothstep(.10,-.02,y)*smoothstep(-.42,-.05,y); return uHLi*b/(1.+d*d*.0022)*smoothstep(0.,2.,d); }
`;
/** Material de superficie: PBR completo, o difuso en las calidades ligeras. */
const HEAVY = ['roughness', 'metalness', 'normalMap', 'roughnessMap', 'metalnessMap', 'clearcoat', 'clearcoatRoughness', 'envMapIntensity'];
export function surf(o) { if (!Q().lite) return new (o.clearcoat ? THREE.MeshPhysicalMaterial : THREE.MeshStandardMaterial)(o); const l = { ...o }; for (const k of HEAVY) delete l[k]; const m = new THREE.MeshLambertMaterial(l); m.normalScale = new THREE.Vector2(1, 1); return m; }
const patchKeys = new WeakMap();
/** Parchea un material estándar. o: {key, vPars, vMain, fPars, fMap, fRough, fNormal, fLights, fEmissive, uniforms, packed, lamps, car} */
export function fx(mat, o = {}) {
  if (patchKeys.has(mat)) return mat;
  const key = 'fx' + (o.key || '') + (o.packed ? 'p' : '') + (o.lamps ? 'l' : '') + (o.car ? 'c' : '') + (o.world ? 'w' : '') + (o.dmg ? 'd' : '');
  patchKeys.set(mat, key); mat.fog = false; const lite = mat.isMeshLambertMaterial, nl = lite ? 3 : LAMPS;
  const world = o.world || o.lamps;
  mat.onBeforeCompile = s => {
    Object.assign(s.uniforms, G, o.uniforms || {});
    s.vertexShader = s.vertexShader.replace('#include <fog_pars_vertex>', `varying vec3 vFogW;${world ? 'varying vec3 vWP;' : ''}\n${o.vPars || ''}${o.dmg ? DEF : ''}`)
      .replace('#include <fog_vertex>', `vFogW=(vec4(mvPosition.xyz,0.)*viewMatrix).xyz;${world ? 'vWP=vFogW+cameraPosition;' : ''}`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>\n${o.dmg ? 'transformed=dfP;' : ''}${o.vMain || ''}`); if (o.dmg) s.vertexShader = s.vertexShader.replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\n' + DEF_MAIN);
    let f = s.fragmentShader.replace('#include <fog_pars_fragment>', `varying vec3 vFogW;${world ? 'varying vec3 vWP;' : ''}\n${COMMON}\n${o.car ? 'uniform float uCarSun,uCarAmb,uCarTun;' : ''}${o.dmg ? 'varying float vDm; uniform vec4 uLb,uCr; uniform vec2 uCc;' : ''}\n${o.fPars || ''}`)
      .replace('#include <fog_fragment>', 'gl_FragColor.rgb=applyFog(gl_FragColor.rgb,vFogW);');
    if (o.fMap) f = f.replace('#include <map_fragment>', o.fMap);
    if (o.fRough && lite) f = f.replace('void main() {', 'const float roughness=.6;\nvoid main() {').replace('#include <specularmap_fragment>', o.fRough + '\n#include <specularmap_fragment>');
    else if (o.fRough) f = f.replace('#include <roughnessmap_fragment>', o.fRough);
    if (o.packed && !lite) f = f.replace('#include <normal_fragment_maps>', `vec3 pkN=texture2D(normalMap,vNormalMapUv).xyz; vec2 pkXY=(pkN.xy*2.-1.)*normalScale; normal=normalize(tbn*vec3(pkXY,1.));`);
    if (o.fNormal && !lite) f = f.replace('#include <normal_fragment_maps>', o.fNormal);
    if (o.fEmissive) f = f.replace('#include <emissivemap_fragment>', o.fEmissive);
    let lights = lite ? 'float gNy=(geometryNormal*mat3(viewMatrix)).y; reflectedLight.indirectDiffuse+=diffuseColor.rgb*mix(uGndCol,uSkyCol,gNy*.5+.5);' : '';
    if (o.car) {
      f = f.replace('#include <lights_fragment_begin>', THREE.ShaderChunk.lights_fragment_begin.replace(/getDirectionalLightInfo\( directionalLight, directLight \);/, 'getDirectionalLightInfo( directionalLight, directLight ); directLight.color*=uCarSun*CAR_OCC;'));
      f = f.replace('void main() {', `${o.occ ? '#define CAR_OCC smoothstep(.12,.5,vColor.r)' : '#define CAR_OCC 1.'}\nvoid main() {`);
      lights += `
#ifdef USE_CLEARCOAT
clearcoatSpecularIndirect*=uCarAmb*.5;
#endif
reflectedLight.indirectDiffuse*=uCarAmb; reflectedLight.indirectSpecular*=uCarAmb${o.key === 'paint' ? '*.55' : ''};
       reflectedLight.indirectDiffuse+=material.diffuseColor*(uCarTun*vec3(1.,.78,.5)*.55+uNight*vec3(.030,.034,.042));${o.occ ? ' reflectedLight.indirectSpecular+=(uCarTun*vec3(1.,.78,.5)*.045+uNight*vec3(.0028,.0031,.0038))*(.3+pow(1.-saturate(dot(geometryNormal,geometryViewDir)),2.))*vColor.r;' : ''}`;
    }
    if (o.lamps) lights += /* glsl */`
      { vec3 hl; float hb=uHLi>0.?headBeam(vWP,hl):0.; if(hb>.002){ directLight.direction=normalize((viewMatrix*vec4(hl,0.)).xyz); directLight.color=vec3(1.,.95,.86)*hb; RE_Direct(directLight,geometryPosition,geometryNormal,geometryViewDir,geometryClearcoatNormal,material,reflectedLight);}
        if(uNight>.01&&uLamp[0].w>0.) for(int i=0;i<${nl};i++){ vec3 v=uLamp[i].xyz-vWP; float d2=dot(v,v); if(d2<2500.&&uLamp[i].w>0.){ float d=sqrt(d2); vec3 L=v/d; float a=uNight*uLamp[i].w*max(L.y,0.)*smoothstep(50.,20.,d)*330./(d2+12.); directLight.direction=normalize((viewMatrix*vec4(L,0.)).xyz); directLight.color=uLampCol*a; RE_Direct(directLight,geometryPosition,geometryNormal,geometryViewDir,geometryClearcoatNormal,material,reflectedLight);} } }`;
    f = f.replace('#include <lights_fragment_end>', `#include <lights_fragment_end>\n${lights}${o.fLights || ''}${lite ? o.fLite || '' : ''}`);
    if (lite) f = f.replace('#include <aomap_fragment>', '#include <aomap_fragment>\nreflectedLight.indirectDiffuse+=reflectedLight.indirectSpecular;');
    s.fragmentShader = f;
  };
  mat.customProgramCacheKey = () => key; mat.needsUpdate = true;
  return mat;
}
/** ShaderMaterial con uniformes globales */
export const raw = (o) => new THREE.ShaderMaterial({ ...o, uniforms: { ...G, ...(o.uniforms || {}) }, fragmentShader: COMMON + o.fragmentShader });
