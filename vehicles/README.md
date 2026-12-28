# Vehículos 3D

Once modelos independientes en glTF binario. Todo es geometría: no hay fotografías, ilustraciones ni planos con la imagen del coche.

| Carpeta | Vehículo | Color |
|---|---|---|
| `outlander-sport-2027` | Outlander Sport 2027 | gris plata |
| `outlander-sport-2026` | Outlander Sport 2026 | amarillo |
| `l200-2027` | L200 2027 | rojo |
| `l200-2026` | L200 2026 | gris oscuro |
| `l200-gsr-2026` | L200 GSR 2026 | naranja, techo negro |
| `outlander-2027` | Outlander 2027 | negro grafito |
| `outlander-2026` | Outlander 2026 | azul grisáceo |
| `outlander-phev-2026` | Outlander PHEV 2026 | rojo |
| `xpander-cross-2026` | Xpander Cross 2026 | grafito |
| `xpander-2026` | Xpander 2026 | grafito |
| `mirage-g4-2026` | Mirage G4 2026 | rojo |

Cada carpeta contiene:

- `model.glb`: versión maestra, sin comprimir (6 a 9 MB). Abre en Blender, Three.js, Babylon.js y cualquier visor glTF 2.0.
- `model.web.glb`: la misma geometría con compresión Meshopt (unos 2,5 MB). Es la que usa el visor.
- `info.json`: medidas, lista de piezas y resultado de la validación.

Las texturas (metalizado, cuero, tela, goma, ópticas) van incrustadas en el GLB.

## Ver los modelos

```bash
python3 -m http.server 8000      # desde la raíz del repositorio
# abre http://localhost:8000/viewer/
```

## Usar un modelo en Three.js

```js
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';

const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder); // solo hace falta para model.web.glb
const { scene: coche } = await loader.loadAsync('vehicles/l200-2027/model.web.glb');
escena.add(coche);

coche.getObjectByName('rueda_delantera_L').rotateY(0.3);       // cada pieza tiene nombre propio
```

Unidades en metros, Y arriba, el frente mira a +Z y el origen está en el suelo, bajo el eje delantero. `_L` es el lado izquierdo del vehículo y `_R` el derecho. La pintura usa `KHR_materials_clearcoat`: necesita un mapa de entorno (`scene.environment`) para verse bien; `viewer/studio.js` crea uno sin archivos externos.

## Fidelidad

- El perfil lateral se midió sobre las imágenes de referencia, escaladas con la distancia entre ejes: silueta, ventanas, puertas, nervios, pasos de rueda, llantas y elementos propios de cada versión.
- Las referencias solo muestran el costado. El frente, la trasera y el techo están modelados a partir del conocimiento general de cada modelo, sin foto con la que contrastarlos.
- No son datos CAD del fabricante. Las medidas de `info.json` son las nominales usadas como guía, no una medición del modelo.

## Regenerar

```bash
cd tools && pip install -r requirements.txt && npm install
python3 generator/build.py            # todos, o las claves que se indiquen
node optimize.mjs                     # crea model.web.glb e info.json, y valida
```
