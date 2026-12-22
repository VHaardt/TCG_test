#!/bin/bash
# CICATRICI 1.1 (Q-032, 2026-12-22): set 1.0 + patch R1 e C1. Regole = 1.0 (preset V11 = V10). Non tocca tcg/set/v1.0.
set -e
cd "$(dirname "$0")/.."
SRC=/mnt/project-files/tcg/set/v1.0
DST=${1:-/mnt/project-files/tcg/set/v1.1}
TMP=$(mktemp -d)
python3 -m sim.v02.patch11 --base "$SRC" --patch sim/v02/v11/patch/R1_reazioni.json sim/v02/v11/patch/C1_carte_deboli.json --out "$TMP"
mkdir -p "$DST"
python3 - "$TMP" "$DST" "$SRC" <<'PY'
import csv, json, sys
tmp, dst, src = sys.argv[1:]
s = json.load(open(f"{tmp}/carte.json")); s["version"] = "1.1"
s["note"] = "CICATRICI 1.1 (Q-032): set 1.0 + R1 (Reazioni che battono la Parata) + C1 (4 carte deboli)"
json.dump(s, open(f"{dst}/set_v1.1.json", "w"), ensure_ascii=False, indent=1)
m = json.load(open(f"{tmp}/mazzi.json")); m["nota"] = "Liste della 1.0, invariate (Q-032 cambia solo carte). " + m.get("nota", "")
json.dump(m, open(f"{dst}/mazzi_v1.1.json", "w"), ensure_ascii=False, indent=1)
n = json.load(open(f"{tmp}/nomi.json"))
json.dump(n, open(f"{dst}/nomi_v1.1.json", "w"), ensure_ascii=False, indent=1)
json.dump({"base": "V11", "_nota": "CICATRICI 1.1 (2026-12-22): regole della 1.0 invariate; cambia il set (Q-032 R1 + C1)"},
          open(f"{dst}/regole_v1.1.json", "w"), ensure_ascii=False)
json.dump(json.load(open(f"{tmp}/patch.json")), open(f"{dst}/patch_v1.1.json", "w"), ensure_ascii=False, indent=1)
cards = {c["id"]: c for c in s["cards"]}
changed = {cid for p in json.load(open(f"{tmp}/patch.json")) for cid in p.get("carte", {})}
rows = list(csv.reader(open(f"{src}/set_v1.0.csv", encoding="utf-8")))
h = rows[0]
for r in rows[1:]:
    if r[0] in changed:
        r[h.index("Costo")] = str(cards[r[0]]["cost"]); r[h.index("Testo")] = cards[r[0]]["text"]
csv.writer(open(f"{dst}/set_v1.1.csv", "w", encoding="utf-8", newline="")).writerows(rows)
PY
python3 -m sim.v02.run valida "$DST/set_v1.1.json" --mazzi "$DST/mazzi_v1.1.json" --variante V11 > "$DST/valida.txt" 2>&1
tail -1 "$DST/valida.txt"
(cd "$DST" && sha256sum set_v1.1.json mazzi_v1.1.json nomi_v1.1.json regole_v1.1.json > SHA256SUMS)
rm -rf "$TMP"
