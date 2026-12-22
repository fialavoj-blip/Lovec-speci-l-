#!/bin/bash
# Klíč key.jks a heslo key.pass do repository nepatří (je veřejné).
# Sestaví podepsané APK bez Gradle. Klíč key.jks si schovej: bez něj nepůjde appka aktualizovat.
set -e; cd "$(dirname "$0")"; BT=${BT:-/opt/sdk/build-tools_r35_linux/android-15}; J=${J:-/opt/sdk/platform-35_r02/android-35/android.jar}; O=out; rm -rf $O; mkdir -p $O/c
python3 feed.py
[ -f key.jks ] || keytool -genkeypair -keystore key.jks -storepass:file key.pass -alias lovec -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Lovec specialu" 2>/dev/null
$BT/aapt2 compile --dir android/res -o $O/res.zip
$BT/aapt2 link -o $O/a.apk -I $J --manifest android/AndroidManifest.xml -A www --java $O/gen $O/res.zip
javac -nowarn --release 11 -cp $J -d $O/c $O/gen/cz/lovec/specialu/R.java android/src/cz/lovec/specialu/*.java
$BT/d8 --release --min-api 26 --lib $J --output $O $(find $O/c -name '*.class')
(cd $O && zip -q a.apk classes.dex); $BT/zipalign -f 4 $O/a.apk $O/b.apk
$BT/apksigner sign --ks key.jks --ks-pass file:key.pass --out lovec-specialu-6.1.apk $O/b.apk; $BT/apksigner verify --print-certs lovec-specialu-5.1.apk | head -1; ls -l *.apk
