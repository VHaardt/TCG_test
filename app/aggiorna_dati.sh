#!/bin/sh
# Copia in app/dati i file della versione del gioco nominata in app/dati/versione.json, presi dalla
# cartella congelata ("cartella"), insieme alle impronte SHA256SUMS, e il regolamento illustrato in app/static.
# Per passare a un'altra versione: modifica versione.json (versione, regole, cartella, file), lancia questo
# script, poi python tests/test_app.py, commit e nuovo deploy. I file copiati non si correggono mai a mano.
set -e
DIR=$(cd "$(dirname "$0")" && pwd)
DATI="$DIR/dati"
eval "$(python3 - "$DATI/versione.json" <<'PY'
import json, shlex, sys
v = json.load(open(sys.argv[1]))
print("SRC=" + shlex.quote(v["cartella"]))
print("FILES=" + shlex.quote(" ".join(v["file"].values())))
PY
)"
SRC=${1:-$SRC}
for f in $FILES SHA256SUMS; do cp "$SRC/$f" "$DATI/$f"; done
(cd "$DATI" && sha256sum -c SHA256SUMS)
REGOLAMENTO="$DIR/../docs/manuale/build/regolamento_illustrato.html"
[ -f "$REGOLAMENTO" ] && cp "$REGOLAMENTO" "$DIR/static/regolamento.html"
REGOLAMENTO_EN="$DIR/../docs/manuale/build/regolamento_illustrato_en.html"   # versione inglese
[ -f "$REGOLAMENTO_EN" ] && cp "$REGOLAMENTO_EN" "$DIR/static/regolamento_en.html"
PNP="$DIR/../docs/stampa/build/cicatrici_print_and_play.pdf"   # tools/stampa/genera_pnp.py --pdf
[ -f "$PNP" ] && cp "$PNP" "$DIR/static/cicatrici_print_and_play.pdf"
echo "copiati da $SRC: $FILES SHA256SUMS (e il regolamento illustrato)"
