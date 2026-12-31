// Configuración persistente y niveles de calidad.
const KEY = 'conduccion-vr:1';
export const DEFAULTS = {
  car: 'ferrari', color: 0, scenario: 'montana', sky: 'atardecer', cycle: false, traffic: 4, assists: 1, manual: false,
  vr: { stereo: true, ipd: 63, lensSep: 0, vShift: 0, zoom: 1, converge: 0, k: 1, chroma: true, smooth: 0.35, headAmp: 1, brightness: 1 },
  pad: { tilt: true, tiltMax: 45, tiltInv: false, tiltZero: 0, swapTriggers: false, deadzone: 0.08, steerGain: 1, linearity: 1.6, vibration: true, map: null },
  quality: 'media', ver: 3, res: 1, dynamicRes: true, volume: 0.8, damage: 'auto', crashCam: 1, volOn: 0.8,
};
// lite: sombreado ligero (difuso + ambiente del cielo), cabina recortada y sin sombras dinámicas
export const QUALITY = {
  baja:  { name: 'Baja',  lite: true,  scale: 0.50, dpr: 1.0, msaa: 0, shadow: 0,    texMax: 512,  aniso: 1, treeNear: 16, treeFar: 300, treeD: 150, grass: 0, viewRoad: 650, viewCity: 1000, treeCap: 1200,    mirrorEvery: 8, mirrorSize: 192, bloom: false, rain: 350,  normals: false },
  media: { name: 'Media', lite: true,  scale: 0.66, dpr: 1.5, msaa: 4, shadow: 0,    texMax: 512,  aniso: 2, treeNear: 24, treeFar: 420, treeD: 200, grass: 420, viewRoad: 800, viewCity: 1300, treeCap: 1900,  mirrorEvery: 5, mirrorSize: 256, bloom: false, rain: 600,  normals: false },
  alta:  { name: 'Alta',  lite: false, scale: 0.82, dpr: 2,   msaa: 4, shadow: 1024, texMax: 1024, aniso: 4, treeNear: 45, treeFar: 520, treeD: 260, grass: 700, viewRoad: 930, viewCity: 2400, treeCap: 3000, mirrorEvery: 3, mirrorSize: 384, bloom: false, rain: 900,  normals: true },
  ultra: { name: 'Ultra', lite: false, scale: 1.0,  dpr: 3,   msaa: 4, shadow: 1536, texMax: 1024, aniso: 8, treeNear: 60, treeFar: 760, treeD: 340, grass: 1300, viewRoad: 1200, viewCity: 3500, treeCap: 6000, mirrorEvery: 2, mirrorSize: 512, bloom: true,  rain: 1400, normals: true },
};
const merge = (a, b) => { const o = { ...a }; for (const k in b) if (k in a) o[k] = a[k] && typeof a[k] === 'object' && !Array.isArray(a[k]) ? merge(a[k], b[k] || {}) : b[k]; return o; };
// v2: niveles de calidad nuevos (se empieza en Media). v3: RT acelera y LT frena, se descarta la asignación anterior
const old = () => { const o = JSON.parse(localStorage.getItem(KEY)) || {}; if (!(o.ver >= 2) && o.quality !== 'baja') delete o.quality; if (!(o.ver >= 3)) { if (o.pad) { delete o.pad.map; delete o.pad.swapTriggers; } delete o.ver; } return o; };
export const S = (() => { try { return merge(DEFAULTS, old()); } catch { return merge(DEFAULTS, {}); } })();
export const save = () => { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch { /* sin almacenamiento */ } };
/** Calidad de daños: número de partículas y objetos vivos, y detalle de los pliegues */
export const DAMAGE = { baja: { name: 'Baja', parts: 70, props: 16, fold: .55 }, media: { name: 'Media', parts: 150, props: 28, fold: .9 }, alta: { name: 'Alta', parts: 320, props: 48, fold: 1 } };
export const dmgQ = () => DAMAGE[S.damage] || DAMAGE[S.quality === 'baja' ? 'baja' : S.quality === 'media' ? 'media' : 'alta'];
export const Q = () => QUALITY[S.quality] || QUALITY.media;
