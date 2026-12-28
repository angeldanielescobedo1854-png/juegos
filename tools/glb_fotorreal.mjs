// Lleva al GLB los materiales medidos para Cycles y genera la versión optimizada (Meshopt) para Three.js.
// Uso: node glb_fotorreal.mjs <carpeta con clave/model.glb> <carpeta de salida> <clave...>
import fs from 'fs'; import path from 'path'; import { execFileSync } from 'child_process'; import { fileURLToPath } from 'url'; import { createRequire } from 'module';
import { NodeIO } from '@gltf-transform/core'; import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
const [src, out, ...keys] = process.argv.slice(2), here = path.dirname(fileURLToPath(import.meta.url)), cli = path.join(here, 'node_modules/.bin/gltf-transform'), validator = createRequire(import.meta.url)('gltf-validator');
// nombre: [color lineal | null, metal, rugosidad, alfa, barniz]
const M = { glass: [[.030, .036, .034], 0, .02, .20], glass_front: [[.030, .036, .034], 0, .02, .14], glass_dark: [[.012, .014, .014], 0, .02, .52], black_plastic: [[.026, .026, .027], 0, .55], dark_plastic: [[.045, .046, .048], 0, .50], grille_black: [[.014, .014, .015], 0, .38], gloss_black: [[.006, .006, .007], 0, .14, null, 1],
  chrome: [[.80, .81, .82], 1, .06], chrome_dark: [[.22, .23, .24], 1, .15], silver: [[.50, .51, .52], .9, .31], satin: [[.50, .51, .52], .9, .31], metal_skid: [[.50, .51, .52], .9, .34], wheel_machined: [[.60, .605, .61], 1, .24, null, .6], wheel_silver: [[.46, .47, .48], .9, .28, null, .8], wheel_titan: [[.105, .11, .115], .9, .30, null, .8], wheel_graphite: [[.105, .11, .115], .9, .30, null, .8], wheel_black: [[.012, .012, .013], .3, .25, null, .9], wheel_dark: [[.012, .012, .013], .3, .27, null, .9],
  tire: [[.030, .030, .031], 0, .68], seat: [[.050, .050, .053], 0, .46], seat_insert: [[.070, .070, .074], 0, .55], interior_dark: [[.045, .045, .048], 0, .58], mirror: [[.86, .88, .89], 1, .01] };
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
for (const k of keys) {
  const d = path.join(out, k); fs.mkdirSync(d, { recursive: true }); const doc = await io.read(path.join(src, k, 'model.glb')), tmp = path.join(d, '.tmp.glb'); let n = 0;
  for (const m of doc.getRoot().listMaterials()) {
    const p = M[m.getName()]; if (!p) continue; const [c, met, r, a, cc] = p, old = m.getBaseColorFactor(); m.setBaseColorFactor([...c, a ?? old[3]]).setMetallicFactor(met).setRoughnessFactor(r); n++;
    if (cc != null) m.getExtension('KHR_materials_clearcoat')?.setClearcoatFactor(cc);
  }
  await io.write(tmp, doc); const o = path.join(d, `${k}.glb`); execFileSync(cli, ['meshopt', tmp, o, '--level', 'medium', '--quantize-normal', '14', '--quantize-position', '15'], { stdio: 'ignore' }); fs.unlinkSync(tmp);
  const v = await validator.validateBytes(new Uint8Array(fs.readFileSync(o)), { maxIssues: 0 }); fs.copyFileSync(path.join(src, k, 'shadow.png'), path.join(d, 'shadow.png'));
  console.log(k, 'materiales', n, 'MB', (fs.statSync(o).size / 1e6).toFixed(1), 'triángulos', v.info.totalTriangleCount, 'errores', v.issues.numErrors);
}
