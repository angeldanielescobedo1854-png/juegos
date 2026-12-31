// Configuración persistente y niveles de calidad.
const KEY = 'conduccion-vr:1';
export const DEFAULTS = {
  car: 'ferrari', color: 0, scenario: 'montana', sky: 'atardecer', cycle: false, traffic: 6, assists: 1, manual: false,
  vr: { stereo: true, ipd: 63, lensSep: 0, vShift: 0, zoom: 1, converge: 0, k: 1, chroma: true, smooth: 0.35, headAmp: 1, brightness: 1 },
  pad: { swapTriggers: false, deadzone: 0.08, steerGain: 1, linearity: 1.6, vibration: true, map: null },
  quality: 'media', dynamicRes: true, volume: 0.8,
};
export const QUALITY = {
  baja:  { name: 'Baja',  scale: 0.62, msaa: 2, shadow: 0,    texMax: 512,  aniso: 2, treeNear: 32, treeFar: 340, trees: 1300, grass: 0,    mirrorEvery: 4, mirrorSize: 256, bloom: false, envCar: false, rain: 500,  normals: false },
  media: { name: 'Media', scale: 0.82, msaa: 4, shadow: 1024, texMax: 1024, aniso: 4, treeNear: 45, treeFar: 520, trees: 2600, grass: 1400, mirrorEvery: 3, mirrorSize: 384, bloom: false, envCar: false, rain: 900,  normals: true },
  alta:  { name: 'Alta',  scale: 1.0,  msaa: 4, shadow: 1536, texMax: 1024, aniso: 8, treeNear: 60, treeFar: 760, trees: 4200, grass: 3200, mirrorEvery: 2, mirrorSize: 512, bloom: true,  envCar: false, rain: 1400, normals: true },
  ultra: { name: 'Ultra', scale: 1.25, msaa: 4, shadow: 2048, texMax: 2048, aniso: 16, treeNear: 80, treeFar: 1100, trees: 7000, grass: 6000, mirrorEvery: 1, mirrorSize: 768, bloom: true, envCar: false, rain: 2200, normals: true },
};
const merge = (a, b) => { const o = { ...a }; for (const k in b) if (k in a) o[k] = a[k] && typeof a[k] === 'object' && !Array.isArray(a[k]) ? merge(a[k], b[k] || {}) : b[k]; return o; };
export const S = (() => { try { return merge(DEFAULTS, JSON.parse(localStorage.getItem(KEY)) || {}); } catch { return merge(DEFAULTS, {}); } })();
export const save = () => { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch { /* sin almacenamiento */ } };
export const Q = () => QUALITY[S.quality] || QUALITY.media;
