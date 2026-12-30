#!/usr/bin/env bash
# Compila el APK. Uso: SDK=/ruta/sdk KEYSTORE=/ruta/clave.jks ./build.sh salida.apk
# SDK debe contener build-tools/ (r35) y platform/android.jar (35).
set -euo pipefail
out=$(realpath -m "$1"); cd "$(dirname "$0")"
bt=$SDK/build-tools; jar=$SDK/platform/android.jar; w=$(mktemp -d); trap 'rm -rf "$w"' EXIT
mkdir "$w/assets" "$w/classes"; cp ../index.html "$w/assets/"
"$bt/aapt2" compile --dir res -o "$w/res.zip"
"$bt/aapt2" link -I "$jar" --manifest AndroidManifest.xml -A "$w/assets" -o "$w/a.apk" \
  --min-sdk-version 24 --target-sdk-version 35 --version-code "${VERSION:-1}" --version-name "1.${VERSION:-1}" "$w/res.zip"
javac -nowarn -source 11 -target 11 -classpath "$jar" -d "$w/classes" $(find src -name '*.java')
"$bt/d8" --release --min-api 24 --lib "$jar" --output "$w" $(find "$w/classes" -name '*.class')
(cd "$w" && zip -q a.apk classes.dex)
"$bt/zipalign" -f 4 "$w/a.apk" "$w/b.apk"
[ -f "$KEYSTORE" ] || keytool -genkeypair -keystore "$KEYSTORE" -storepass android -alias k -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Campo gris VR"
"$bt/apksigner" sign --ks "$KEYSTORE" --ks-pass pass:android --out "$out" "$w/b.apk"
