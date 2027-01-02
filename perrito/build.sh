#!/bin/sh
# Uso: ANDROID_JAR=.../android.jar BT=.../build-tools KEYSTORE=clave.jks KSPASS=... ./build.sh
set -e
cd "$(dirname "$0")"
rm -rf build && mkdir -p build/gen build/classes
"$BT/aapt2" compile --dir res -o build/res.zip
"$BT/aapt2" link -o build/base.apk -I "$ANDROID_JAR" --manifest AndroidManifest.xml -A assets --java build/gen build/res.zip
javac -nowarn --release 11 -encoding utf-8 -cp "$ANDROID_JAR" -d build/classes $(find src build/gen -name '*.java')
"$BT/d8" --release --min-api 26 --lib "$ANDROID_JAR" --output build $(find build/classes -name '*.class')
(cd build && zip -qj base.apk classes.dex)
"$BT/zipalign" -f 4 build/base.apk build/aligned.apk
"$BT/apksigner" sign --ks "$KEYSTORE" --ks-pass "pass:$KSPASS" --out build/Perrito.apk build/aligned.apk
