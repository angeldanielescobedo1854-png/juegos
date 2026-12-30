#!/bin/bash
# Vuelve a hornear la luz tras cambiar plano.gd. uso: tools/luz.sh <godot> <carpeta temporal>
set -e; cd "$(dirname "$0")/.."; [ "$2/hornear" -nt tools/hornear.cpp ] || g++ -O3 -march=native -fopenmp tools/hornear.cpp -o "$2/hornear"
timeout 60 "$1" --headless --path . -s tools/exportar_escena.gd -- "$2/escena.bin" | grep cartas; "$2/hornear" "$2/escena.bin" "$2/lm.rgb" "$2/vol.rgb"; python3 tools/empaqueta_luz.py "$2/lm.rgb" "$2/vol.rgb" assets/luz; timeout 100 "$1" --headless --path . --import >/dev/null 2>&1
