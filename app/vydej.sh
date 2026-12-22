#!/bin/bash
# Vydá novou verzi. Nejdřív zvedni versionCode a versionName v manifestu a název v build.sh, pak: ./vydej.sh "Co je nového"
# APK i verze.json jdou v jednom commitu, takže oznámení nikdy nepředběhne soubor.
set -e; cd "$(dirname "$0")"
K=$(grep -oP 'versionCode="\K\d+' android/AndroidManifest.xml); N=$(grep -oP 'versionName="\K[^"]+' android/AndroidManifest.xml)
bash build.sh >/dev/null 2>&1; A=lovec-specialu-$N.apk; [ -f "$A" ]; mkdir -p ../apk; cp "$A" ../apk/lovec-specialu.apk
python3 -c "import json,sys;open('../verze.json','w').write(json.dumps({'kod':int(sys.argv[1]),'nazev':sys.argv[2],'co':sys.argv[3]},ensure_ascii=False)+chr(10))" "$K" "$N" "$1"
cd ..; git add -A; git commit -q -m "Verze $N" -m "$1" ${TRAILER:+-m "$TRAILER"}; git pull -q --rebase origin main; git push -q origin HEAD:main
sleep "${CEKEJ:-8}"; curl -sfL -o /tmp/kontrola.apk "https://raw.githubusercontent.com/fialavoj-blip/Lovec-speci-l-/main/apk/lovec-specialu.apk?$K"; cmp /tmp/kontrola.apk apk/lovec-specialu.apk && echo "Verze $N je venku a stažené APK souhlasí."
