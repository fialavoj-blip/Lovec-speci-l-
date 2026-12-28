#!/bin/bash
# Test polohy (Kde.java) na skutečných knihovnách Androidu. První spuštění stáhne asi 250 MB. Další argumenty dostane Maven, třeba -o bez sítě.
set -e -o pipefail; cd "$(dirname "$0")"; L=../../out/lib; mkdir -p $L
# Knihovna je jen jako balíček pro Gradle, Maven z ní potřebuje vybalit třídy
[ -f $L/monitor.jar ] || { curl -sfLo $L/monitor.aar https://maven.google.com/androidx/test/monitor/1.6.1/monitor-1.6.1.aar; unzip -qp $L/monitor.aar classes.jar >$L/m.tmp; mv $L/m.tmp $L/monitor.jar; rm $L/monitor.aar; }
mvn -B -q "$@" test 2>&1 | { grep -v "^Intent = \|^Picked up" || true; }
echo "poloha v Androidu OK"
