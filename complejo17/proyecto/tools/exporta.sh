#!/bin/bash
# Genera todas las versiones. uso: tools/exporta.sh <godot> <carpeta de salida>
cd "$(dirname "$0")/.."; O="$2"; mkdir -p "$O"/{web,movil,win,linux}
e(){ timeout 110 "$1" --headless --path . --export-release "$2" "$3" 2>&1 | grep -E "ERROR|WARNING" -A1; }
e "$1" Web "$O/web/index.html" & e "$1" "Web movil" "$O/movil/index.html" & e "$1" Windows "$O/win/Complejo17.exe" & wait
e "$1" Linux "$O/linux/Complejo17.x86_64" & e "$1" Android "$O/Complejo17.apk" & wait
e "$1" "Android 32" "$O/Complejo17-32bits.apk" # no a la vez que el otro: comparten archivo temporal
D=..; gzip -9nc "$O/web/index.pck" > $D/datos_pc.pck.gz & gzip -9nc "$O/movil/index.pck" > $D/datos_movil.pck.gz & wait
for f in "$O"/web/index.*; do [[ $f == *.pck ]] || cp "$f" $D/; done
