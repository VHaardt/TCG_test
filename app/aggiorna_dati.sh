#!/bin/sh
# Copia nell'app il set e i mazzi in vigore dalla cartella condivisa del progetto.
# Serve solo per l'app pubblicata fuori dal cloud del progetto: lì la cartella condivisa non c'è
# e il server usa app/dati. Dopo la copia: commit e nuovo deploy.
set -e
SRC=${1:-/mnt/project-files/tcg/set/v1.0}
B0C05=${2:-/mnt/project-files/tcg/swarm/questioni/Q-026_feedback_playtest/liste_B0c05/mazzi.json}
NOMI=${3:-$SRC/nomi_v1.0.json}
DST=$(dirname "$0")/dati
# Il set congelato 1.0 ha i file *_v1.0.json; l'app li legge coi nomi storici *_v02.json.
if [ -f "$SRC/set_v1.0.json" ]; then
  cp "$SRC/set_v1.0.json" "$DST/set_v02.json"; cp "$SRC/mazzi_v1.0.json" "$DST/mazzi_v02.json"
else
  cp "$SRC/set_v02.json" "$SRC/mazzi_v02.json" "$DST/"
fi
cp "$B0C05" "$DST/mazzi_B0c05.json"
cp "$NOMI" "$DST/nomi_v02.json"
# il regolamento illustrato servito dall'app (link «Regolamento»)
REGOLAMENTO=$(dirname "$0")/../docs/manuale/build/regolamento_illustrato.html
[ -f "$REGOLAMENTO" ] && cp "$REGOLAMENTO" "$(dirname "$0")/static/regolamento.html"
echo "copiati set_v02.json e mazzi_v02.json da $SRC, mazzi_B0c05.json da $B0C05, nomi_v02.json da $NOMI"
