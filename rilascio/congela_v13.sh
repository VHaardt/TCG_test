#!/bin/bash
# CICATRICI 1.3 (Q-034, tavolo dei 7, 2026-12-22): carte della 1.1 + patch del tavolo (rilascio/q034/), regole V13.
# Bozza per playtest: si può rigenerare. Non tocca tcg/set/v1.0, v1.1, v1.2.
set -e
cd "$(dirname "$0")/.."
SRC=/mnt/project-files/tcg/set/v1.1
DST=${1:-/mnt/project-files/tcg/set/v1.3}
TMP=$(mktemp -d)
P=rilascio/q034
python3 -m sim.v02.patch11 --base "$SRC" --patch $P/rosso.json $P/blu.json $P/nero.json $P/verde.json $P/neutre.json \
    $P/liste.json $P/fix1.json $P/fix2.json $P/fix3.json $P/fix6_mix.json $P/fix7_mix.json $P/fix9_perogni.json $P/fix10_note.json $P/fix11_scia.json --out "$TMP" > /dev/null
mkdir -p "$DST"
python3 - "$TMP" "$DST" <<'PY'
import csv, json, sys
tmp, dst = sys.argv[1:]
s = json.load(open(f"{tmp}/carte.json")); s["version"] = "1.3"
s["note"] = "CICATRICI 1.3 (Q-034, bozza per playtest): carte della 1.1 + patch del tavolo dei 7; regole V13"
for ld in s.get("leaders", []):                     # Rimarginare rapido: il Leader non ruota
    for ab in ld.get("base", []) + ld.get("awakened", []):
        if ab.get("text") == "Rimarginare non costa gemme (resta ⟳).":
            ab["text"] = "Rimarginare non costa gemme."
json.dump(s, open(f"{dst}/set_v1.3.json", "w"), ensure_ascii=False, indent=1)
m = json.load(open(f"{tmp}/mazzi.json")); m["nota"] = "Liste della 1.3 (Q-034). " + m.get("nota", "")
json.dump(m, open(f"{dst}/mazzi_v1.3.json", "w"), ensure_ascii=False, indent=1)
n = json.load(open(f"{tmp}/nomi.json")); n["set"] = "1.3 (Q-034)"
json.dump(n, open(f"{dst}/nomi_v1.3.json", "w"), ensure_ascii=False, indent=1)
with open(f"{dst}/set_v1.3.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["id", "nome", "tipo", "costo", "colori", "forza", "razza", "testo"])
    for c in s["cards"]:
        w.writerow([c["id"], c.get("name", ""), c["type"], c["cost"], "".join(c.get("colors", [])), c.get("power") or "",
                    n.get("razza", {}).get(c["id"], ""), c.get("text", "")])
json.dump({"base": "V13", "_nota": "CICATRICI 1.3 (2026-12-22, Q-034): regole della 1.1 + Cicatrice che para, Rimarginare "
           "rapido, Spezza in difesa a 1 gemma; compensazione di G2 della 1.1"},
          open(f"{dst}/regole_v1.3.json", "w"), ensure_ascii=False)
PY
rm -rf "$TMP"
python3 -m sim.v02.run valida "$DST/set_v1.3.json" --mazzi "$DST/mazzi_v1.3.json" --variante V13 > "$DST/valida.txt" 2>&1
tail -1 "$DST/valida.txt"
(cd "$DST" && sha256sum set_v1.3.json mazzi_v1.3.json nomi_v1.3.json regole_v1.3.json > SHA256SUMS)
