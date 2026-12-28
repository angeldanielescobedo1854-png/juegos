# Versión fotorrealista (Blender Cycles)

| Carpeta | Contenido |
|---|---|
| `blend_fotorreal/` | Los cinco `.blend` mejorados, con estudio, luces, cámara de 85 mm y HDRI incluidos. Se abren y se renderizan con F12 (Blender 5.3). |
| `renders/` | Tres imágenes por vehículo: tres cuartos delantera, lateral y tres cuartos trasera. |
| `glb_fotorreal/` | Un GLB con Meshopt por vehículo para Three.js y su sombra de contacto (`shadow.png`). |
| `recursos/` | HDRI `studio_small_09` de Poly Haven (licencia CC0). |
| `blend/` | Versiones originales, sin cambios. |

- **Colecciones:** `vehiculo` tiene las mismas piezas y nombres que el original; `estudio`, el ciclorama, las luces y la cámara.
- **Materiales:** son procedurales (nodos), sin imágenes de baja resolución. El GLB no admite esos nodos y usa valores PBR equivalentes.
- **Repetir un render:** `python3 tools/fotorreal.py <clave> frente34,lateral,trasera34 2400 72`
- **Detalles para revisión:** `d_faro`, `d_piloto`, `d_rueda`, `d_emblema`, `d_puerta`, `d_interior`.

La forma está medida sobre fotografías oficiales, no sobre planos de fábrica. El interior es un diseño genérico compartido entre modelos.

## Versión en archivos de menos de 30 MB

`blend_separado/` tiene los mismos cinco vehículos con el HDRI en un archivo aparte. Guarda `studio_small_09_4k.hdr` en la misma carpeta que los `.blend`; sin él, falta la luz de ambiente.
