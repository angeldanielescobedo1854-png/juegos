# ATARI: The Game Never Ends (concepto publicitario independiente)

Spot de 30 s, 3840x2160, 16:9, 24 fps. **No es una campaña oficial ni está autorizada por Atari.**
Consolas, control, coche, sprites, mundos, emblema (un infinito de píxeles) y música son diseños originales;
no se reproduce el logotipo oficial ni ningún hardware o juego real.

## Reproducir
    python3 -m venv venv && venv/bin/pip install bpy numpy opencv-python-headless pillow OpenEXR scipy soundfile
    src/render_all.sh $PWD/venv/bin/python /ruta/trabajo        # 3D con Blender Cycles, reanudable
    venv/bin/python src/audio.py /ruta/trabajo/audio.wav         # banda sonora sintetizada
    venv/bin/python src/comp.py --src /ruta/trabajo/final --out /ruta/trabajo/png   # acabado 4K

| Archivo | Contenido |
|---|---|
| `src/common.py` | materiales, geometría, vóxeles, render |
| `src/s1_console.py` | escena 1: consola clásica (0-5 s) |
| `src/car.py`, `src/world_race.py` | escenas 2-3: píxel, coche de vóxeles, explosión, ciudad (5-14 s) |
| `src/world_sci.py` | escena 3: mundo de ciencia ficción (14-17 s) |
| `src/studio.py` | escenas 4-5: consola moderna, túnel de mundos, emblema (17-30 s) |
| `src/audio.py`, `src/comp.py` | música y efectos; textos, brillo, glitch y color en 4K |

Tipografía: Archivo (SIL OFL, `fonts/OFL.txt`).
