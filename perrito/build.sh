#!/bin/sh
# Uso: ANDROID_JAR=.../android.jar BT=.../build-tools KEYSTORE=clave.jks APKTOOL=.../apktool.jar KSPASS=... ./build.sh
set -e
cd "$(dirname "$0")"
rm -rf build && mkdir -p build/gen build/classes
"$BT/aapt2" compile --dir res -o build/res.zip
"$BT/aapt2" link -o build/base.apk -I "$ANDROID_JAR" --manifest AndroidManifest.xml -A assets --java build/gen build/res.zip
javac -nowarn --release 11 -encoding utf-8 -cp "$ANDROID_JAR" -d build/classes $(find src stubs build/gen -name '*.java')
# El dibujo y la animación (Art, Brain) se toman tal cual del APK original;
# stubs/ solo sirve para compilar (está decompilado y no es fiel).
java -jar "$APKTOOL" d -q -r -o build/orig original/Perrito-1.1.apk
(cd build/orig/smali/com/mascota/perrito && rm -f PetService*.smali MainActivity*.smali BootReceiver.smali R.smali 'R$'*.smali)
java -jar "$APKTOOL" b -q -o build/orig.apk build/orig
unzip -qo build/orig.apk classes.dex -d build/origdex
"$BT/d8" --release --min-api 26 --lib "$ANDROID_JAR" --output build build/origdex/classes.dex \
  $(find build/classes -name '*.class' ! -name 'Art*' ! -name 'Brain*')
(cd build && zip -qj base.apk classes.dex)
"$BT/zipalign" -f 4 build/base.apk build/aligned.apk
"$BT/apksigner" sign --ks "$KEYSTORE" --ks-pass "pass:$KSPASS" --out build/Perrito.apk build/aligned.apk
