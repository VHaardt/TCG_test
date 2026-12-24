#!/bin/bash
# CICATRICI 1.4 (Q-035, rifondazione per le combo, in prova): carte della 1.3 + patch dei designer (rilascio/q035/), regole V14.
# Bozza: si può rigenerare. Non tocca tcg/set/v1.0 … v1.3.
set -e
cd "$(dirname "$0")/.."
SRC=/mnt/project-files/tcg/set/v1.3
DST=${1:-/mnt/project-files/tcg/set/v1.4}
TMP=$(mktemp -d)
P=rilascio/q035                     # le fix in ordine di versione (ls -v): fix10 dopo fix9
python3 -m sim.v02.patch11 --base "$SRC" --patch $P/rosso.json $P/blu.json $P/nero.json $P/verde.json $P/neutre.json \
    $(ls -v $P/fix*.json 2>/dev/null) --out "$TMP" > /dev/null
mkdir -p "$DST"
python3 - "$TMP" "$DST" <<'PY'
import csv, json, sys
tmp, dst = sys.argv[1:]
s = json.load(open(f"{tmp}/carte.json")); s["version"] = "1.4"
s["note"] = "CICATRICI 1.4 (Q-035, in prova): Fianco, Ingresso pronto, Risonanza, Attizzare/Cenere, Stirpe; regole V14"
n = json.load(open(f"{tmp}/nomi.json")); n["set"] = "1.4 (Q-035)"
norm = {"Nano": "Nani", "Sirena": "Sirene", "Elfo": "Elfi", "Pirata": "Pirati", "Non-morto": "Non-morti"}
for c in s["cards"]:                                  # Stirpe: la razza delle Unità dal file dei nomi
    r = norm.get(n.get("razza", {}).get(c["id"], ""), n.get("razza", {}).get(c["id"], ""))
    if c["type"] == "unit" and r and r != "—":
        c["race"] = r
    elif "race" in c and not c["race"]:
        c.pop("race")
json.dump(s, open(f"{dst}/set_v1.4.json", "w"), ensure_ascii=False, indent=1)
m = json.load(open(f"{tmp}/mazzi.json")); m["nota"] = "Liste della 1.4 (Q-035). " + m.get("nota", "")
json.dump(m, open(f"{dst}/mazzi_v1.4.json", "w"), ensure_ascii=False, indent=1)
json.dump(n, open(f"{dst}/nomi_v1.4.json", "w"), ensure_ascii=False, indent=1)
with open(f"{dst}/set_v1.4.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["id", "nome", "tipo", "costo", "colori", "forza", "razza", "testo"])
    for c in s["cards"]:
        w.writerow([c["id"], c.get("name", ""), c["type"], c["cost"], "".join(c.get("colors", [])), c.get("power") or "",
                    c.get("race", ""), c.get("text", "")])
json.dump({"base": "V14", "_nota": "CICATRICI 1.4 (Q-035, in prova): V13 + Fianco, Ingresso pronto, Attizzare; "
           "Risonanza, Cenere e Stirpe nelle carte"},
          open(f"{dst}/regole_v1.4.json", "w"), ensure_ascii=False)
PY
rm -rf "$TMP"
python3 -m sim.v02.run valida "$DST/set_v1.4.json" --mazzi "$DST/mazzi_v1.4.json" --variante V14 > "$DST/valida.txt" 2>&1
tail -1 "$DST/valida.txt"
(cd "$DST" && sha256sum set_v1.4.json mazzi_v1.4.json nomi_v1.4.json regole_v1.4.json > SHA256SUMS)
