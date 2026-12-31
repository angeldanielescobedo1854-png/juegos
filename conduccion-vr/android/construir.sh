#!/bin/sh
# Construye el APK sin Gradle. Uso: BT=<build-tools> PLAT=<android.jar> sh android/construir.sh
set -e
cd "$(dirname "$0")/.."; : "${BT:?ruta de build-tools}" "${PLAT:?ruta de android.jar}"
O=android/salida; rm -rf "$O"; mkdir -p "$O/clases" "$O/a/web"
cp -r index.html src lib assets CREDITOS.md "$O/a/web/"
"$BT/aapt2" compile --dir android/res -o "$O/res.zip"
"$BT/aapt2" link -o "$O/base.apk" -I "$PLAT" --manifest android/AndroidManifest.xml -A "$O/a" -0 webp -0 jpg -0 woff2 "$O/res.zip"
javac -parameters -Xlint:-options -source 8 -target 8 -classpath "$PLAT" -d "$O/clases" android/src/com/juegos/conduccionvr/*.java
"$BT/d8" --release --min-api 26 --lib "$PLAT" --output "$O" $(find "$O/clases" -name '*.class')
(cd "$O" && zip -q base.apk classes.dex)
"$BT/zipalign" -f 4 "$O/base.apk" "$O/alineado.apk"
K="${LLAVE:-$HOME/.conduccion-vr.jks}"
[ -f "$K" ] || keytool -genkeypair -keystore "$K" -storepass conduccion -keypass conduccion -alias juego -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Conduccion VR"
"$BT/apksigner" sign --ks "$K" --ks-pass pass:conduccion --out "$O/ConduccionVR.apk" "$O/alineado.apk"
"$BT/apksigner" verify --verbose "$O/ConduccionVR.apk" | head -4
