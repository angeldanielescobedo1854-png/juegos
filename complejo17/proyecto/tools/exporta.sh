#!/bin/bash
# Genera todas las versiones. uso: tools/exporta.sh <godot> <carpeta de salida>
cd "$(dirname "$0")/.."; O="$2"; mkdir -p "$O"/{web,movil,win,linux}
e(){ timeout 110 "$1" --headless --path . --export-release "$2" "$3" 2>&1 | grep -E "ERROR|WARNING" -A1; }
e "$1" Web "$O/web/index.html" & e "$1" "Web movil" "$O/movil/index.html" & e "$1" Windows "$O/win/Complejo17.exe" & wait
e "$1" Linux "$O/linux/Complejo17.x86_64"
# Android se compila con Gradle porque lleva una clase propia (posicion real con ARCore): la plantilla sale de las de Godot
T=$(ls -d "${XDG_DATA_HOME:-$HOME/.local/share}"/godot/export_templates/"$("$1" --version | cut -d. -f1-4 | sed 's/\.official//')" | head -1)
if [ ! -f android/build/build.gradle ]; then mkdir -p android/build; unzip -qo "$T/android_source.zip" -d android/build; touch android/build/.gdignore; cp "$T/version.txt" android/.build_version; fi
mkdir -p android/build/src/com/complejo17/posicion; cp addons/posicion_vr/java/PosicionVR.java android/build/src/com/complejo17/posicion/
g(){ timeout 900 "$1" --headless --path . --export-release "$2" "$3" > "$O/gradle.txt" 2>&1; grep -E "ERROR|error:|FAILED|wrong" -A2 "$O/gradle.txt"; }
g "$1" Android "$O/Complejo17.apk"; g "$1" "Android 32" "$O/Complejo17-32bits.apk"
D=..; gzip -9nc "$O/web/index.pck" > $D/datos_pc.pck.gz & gzip -9nc "$O/movil/index.pck" > $D/datos_movil.pck.gz & wait
for f in "$O"/web/index.*; do [[ $f == *.pck ]] || cp "$f" $D/; done
