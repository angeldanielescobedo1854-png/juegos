// Carga de texturas y modelos con límite de tamaño según la calidad.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { Q } from './settings.js';
export class Assets {
  constructor(renderer) { this.r = renderer; this.tex = new Map(); this.gl = new GLTFLoader(); this.hdr = new HDRLoader().setDataType(THREE.HalfFloatType); this.max = Q().texMax; }
  async texture(url, { srgb = false, repeat = true, mips = true, cap = true } = {}) {
    if (this.tex.has(url)) return this.tex.get(url);
    const p = (async () => {
      const img = new Image(); img.src = 'assets/' + url; await img.decode(); let src = img; const m = cap ? this.max : 4096;
      if (img.width > m) { const c = document.createElement('canvas'); c.width = m; c.height = Math.round(img.height * m / img.width); c.getContext('2d').drawImage(img, 0, 0, c.width, c.height); src = c; }
      const t = new THREE.Texture(src); if (srgb) t.colorSpace = THREE.SRGBColorSpace; if (repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping; t.generateMipmaps = mips; t.minFilter = mips ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter; t.anisotropy = Math.min(Q().aniso, this.r.capabilities.getMaxAnisotropy()); t.needsUpdate = true; return t;
    })(); this.tex.set(url, p); return p;
  }
  async pbr(name) { const [map, nm] = await Promise.all([this.texture(`tex/${name}.webp`, { srgb: true }), this.texture(`tex/${name}_n.webp`)]); return { map, nm }; }
  model(n) { return this.gl.loadAsync(`assets/cars/${n}.glb`).then(g => g.scene); }
  free(url) { this.tex.get(url)?.then(t => t.dispose()); this.tex.delete(url); }
}
