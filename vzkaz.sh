#!/bin/bash
# Pošle krátký vzkaz do appky: ./vzkaz.sh "Text" [kolik hodin platí, výchozí 24]. Prázdný text vzkaz stáhne.
# Appka ho ukáže nahoře při otevření (do čtvrt hodiny). Repozitář je veřejný: žádná jména ani osobní údaje.
set -e; cd "$(dirname "$0")"; V=$(git branch --show-current)
D=$(mktemp -d); git fetch -q origin main; git worktree add -q --detach "$D" FETCH_HEAD
python3 -c "import json,sys,time;t=int(time.time()*1000);open(sys.argv[1]+'/zprava.json','w').write(json.dumps({'id':str(t),'text':sys.argv[2][:400],'kdy':t,'do':t+int(float(sys.argv[3])*3600000)},ensure_ascii=False)+chr(10))" "$D" "$1" "${2:-24}"
cd "$D"; git add zprava.json; git commit -q -m "Vzkaz do appky" ${TRAILER:+-m "$TRAILER"}; for i in 1 2 3; do git push -q origin HEAD:main && break; git pull -q --rebase origin main; done
cd - >/dev/null; git worktree remove --force "$D"; echo "Vzkaz odeslán, v appce bude do čtvrt hodiny."
