#!/bin/bash
# Vydá novou verzi: 1) zvedni versionCode a versionName v manifestu a název v build.sh, 2) commitni a pushni, 3) ./vydej.sh "Co je nového"
# Pořadí je důležité: nejdřív APK ve vydání, teprve potom verze.json, která ji oznámí appkám.
set -e; cd "$(dirname "$0")"; R=repos/fialavoj-blip/Lovec-speci-l-
K=$(grep -oP 'versionCode="\K\d+' android/AndroidManifest.xml); N=$(grep -oP 'versionName="\K[^"]+' android/AndroidManifest.xml)
bash build.sh >/dev/null 2>&1; A=lovec-specialu-$N.apk; [ -f "$A" ]
ID=$(gh api $R/releases -f tag_name="v$N" -f name="Lovec speciálů $N" -f body="$1" --jq .id)
curl -sf -X POST -H "Authorization: Bearer ${GH_TOKEN:-$(gh auth token 2>/dev/null)}" -H "Content-Type: application/vnd.android.package-archive" --data-binary @"$A" "https://uploads.github.com/$R/releases/$ID/assets?name=lovec-specialu.apk" >/dev/null
curl -sfL -o /tmp/kontrola.apk https://github.com/fialavoj-blip/Lovec-speci-l-/releases/latest/download/lovec-specialu.apk; cmp /tmp/kontrola.apk "$A"
python3 -c "import json,sys;open('../verze.json','w').write(json.dumps({'kod':int(sys.argv[1]),'nazev':sys.argv[2],'co':sys.argv[3]},ensure_ascii=False)+chr(10))" "$K" "$N" "$1"
echo "APK $N je venku a stažené souhlasí. Teď commitni a pushni verze.json."
