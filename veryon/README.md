# VÉRYON – Beyond the Limits

Comercial de 35 s (3840×2160, 24 fps) hecho en Blender/Cycles por código.

1. `src/render_all.sh SALIDA` renderiza los fotogramas 20–839 (EXR, 1600×900). Se puede interrumpir y relanzar.
2. `src/comp.py SALIDA parte.mov 0 839` hace el acabado en 4K: escalado, luz, títulos y transiciones.
3. `src/audio.py` genera `audio/mix.wav`.
4. Se unen imagen y sonido con ffmpeg.

Recursos externos: cielo `klippad_sunrise_1` de Poly Haven (CC0, versión 8k; hay que descargarlo aparte), tipografía Archivo (OFL, en `fonts/`), voz y música generadas con ElevenLabs.
