// Crea model.web.glb (Meshopt, detalle completo), model.lod1/lod2.glb (niveles ligeros), info.json y valida todos los GLB de cada vehículo con el validador oficial de Khronos.
import fs from 'fs'; import path from 'path'; import { execFileSync } from 'child_process'; import { fileURLToPath } from 'url'; import { createRequire } from 'module';
const require = createRequire(import.meta.url), here = path.dirname(fileURLToPath(import.meta.url)), root = path.join(here, '../vehicles');
const validator = require('gltf-validator'), cli = path.join(here, 'node_modules/.bin/gltf-transform');
const json = f => { const b = fs.readFileSync(f); return JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)).toString()); };
let bad = 0;
for (const k of process.argv.length > 2 ? process.argv.slice(2) : fs.readdirSync(root)) {
  const d = path.join(root, k), a = path.join(d, 'model.glb'), w = path.join(d, 'model.web.glb');
  if (!fs.existsSync(a)) continue;
  // normales a 14 bits: con menos precisión los reflejos de la pintura se ven rotos
const pack = (i, o, nb) => execFileSync(cli, ['meshopt', i, o, '--level', 'medium', '--quantize-normal', nb, '--quantize-position', '15'], { stdio: 'ignore' });
  const L = [['model.lod1.glb', '0.35', '0.0006'], ['model.lod2.glb', '0.10', '0.003']].map(([n, q, e]) => { const t = path.join(d, '.tmp.glb'), o = path.join(d, n); execFileSync(cli, ['simplify', a, t, '--ratio', q, '--error', e], { stdio: 'ignore' }); pack(t, o, '12'); fs.unlinkSync(t); return [n, o]; });
  pack(a, w, '14');
  const g = json(a), x = g.nodes[g.scenes[0].nodes[0]].extras, r = {};
  for (const [n, f] of [['model.glb', a], ['model.web.glb', w], ...L]) {
    const v = (await validator.validateBytes(new Uint8Array(fs.readFileSync(f)), { maxIssues: 0 }));
    r[n] = { bytes: fs.statSync(f).size, errores: v.issues.numErrors, tipos_aviso: [...new Set(v.issues.messages.filter(m => m.severity === 1).map(m => m.code))], triangulos: v.info.totalTriangleCount, materiales: v.info.materialCount };
    if (v.issues.numErrors) { bad++; console.log(k, n, v.issues.messages.filter(m => m.severity === 0).slice(0, 3)); }
  }
  fs.writeFileSync(path.join(d, 'info.json'), JSON.stringify({ id: k, nombre: x.title, dimensiones_m: { largo: x.largo, ancho: x.ancho, alto: x.alto, batalla: x.batalla }, ejes: 'Y arriba, frente hacia +Z, unidades en metros', piezas: g.nodes.filter(n => n.name).map(n => n.name), archivos: r }, null, 1));
  console.log(k, JSON.stringify(r));
}
process.exit(bad ? 1 : 0);
