# Vehículos 3D

Once modelos independientes en glTF binario. Todo es geometría: no hay fotografías, ilustraciones ni planos con la imagen del coche.

| Carpeta | Vehículo | Color |
|---|---|---|
| `outlander-sport-2027` | Outlander Sport 2027 | gris plata |
| `outlander-sport-2026` | Outlander Sport 2026 | amarillo |
| `l200-2027` | L200 2027 | rojo |
| `l200-2026` | L200 2026 | gris oscuro |
| `l200-gsr-2026` | L200 GSR 2026 | naranja |
| `outlander-2027` | Outlander 2027 | negro grafito |
| `outlander-2026` | Outlander 2026 | azul grisáceo |
| `outlander-phev-2026` | Outlander PHEV 2026 | rojo |
| `xpander-cross-2026` | Xpander Cross 2026 | grafito |
| `xpander-2026` | Xpander 2026 | grafito |
| `mirage-g4-2026` | Mirage G4 2026 | rojo |

Cada carpeta contiene:

- `model.glb`: versión maestra, sin comprimir (17 a 26 MB, entre 560 000 y 840 000 triángulos). Abre en Blender, Three.js, Babylon.js y cualquier visor glTF 2.0.
- `model.web.glb`: el mismo detalle con compresión Meshopt (6 a 8 MB). El visor la muestra en reposo.
- `model.lod1.glb` y `model.lod2.glb`: niveles ligeros. El visor carga primero el nivel 1 y baja de nivel solo si el equipo no llega a 30 imágenes por segundo al girar.
- `shadow.png`: sombra de contacto calculada con trazado de rayos sobre la propia geometría.
- `info.json`: medidas, lista de piezas y resultado de la validación.

La oclusión ambiental va horneada por vértice (atributo `COLOR_0`). Las texturas (metalizado, cuero, tela, goma, ópticas) van incrustadas en el GLB.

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

- **Cómo se midió.** Se calibró la cámara de varias fotografías oficiales de cada modelo publicadas en mitsubishi-motors.mx (lateral, tres cuartos y, donde existen, frente y trasera). Sobre ellas se ajustó la carrocería y se trazaron ventanas, puertas, faros, parrilla, defensas, calaveras y molduras. El repositorio guarda solo los números de las cámaras y de los trazos, no las fotos.
- **Versión y color.** Mandan las imágenes de referencia del encargo. Donde la foto oficial muestra otro equipamiento, se siguió la referencia: el Xpander lleva rines grafito y no lleva faldones plateados.
- **Lo que no se puede afirmar como exacto.** No son datos CAD del fabricante. Techo, bajos e interior no aparecen completos en las fotos: el interior es una cabina simplificada y los bajos son esquemáticos. Las curvas suaves entre dos líneas trazadas son un ajuste, no una medición. En el Xpander, la defensa delantera y trasera sin faldón se dedujeron de la vista lateral.
- **Medidas.** Las de `info.json` son las nominales de cada ficha.
- **Colores.** La muestra es una aproximación en pantalla a los tonos de catálogo, no un código de pintura.

## Regenerar

```bash
cd tools && pip install -r requirements.txt && npm install
python3 generator/build.py            # todos, o las claves que se indiquen
node optimize.mjs                     # crea model.web.glb, los niveles ligeros e info.json, y valida
```
