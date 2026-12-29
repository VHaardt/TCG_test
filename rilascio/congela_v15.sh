#!/bin/bash
# CICATRICI 1.5 sperimentale (Q-035 giro 36, variante separata): carte della 1.4 + patch in rilascio/v15/, regole V15.
# Bozza: si può rigenerare. Non tocca tcg/set/v1.0 … v1.4.
set -e
cd "$(dirname "$0")/.."
SRC=/mnt/project-files/tcg/set/v1.4
DST=${1:-/mnt/project-files/tcg/set/v1.5}
TMP=$(mktemp -d)
P=rilascio/v15                      # le patch della variante, in ordine (ls -v)
python3 -m sim.v02.patch11 --base "$SRC" --patch $(ls -v $P/*.json) \
    --out "$TMP" > /dev/null
mkdir -p "$DST"
python3 - "$TMP" "$DST" <<'PY'
import csv, json, sys
tmp, dst = sys.argv[1:]
s = json.load(open(f"{tmp}/carte.json")); s["version"] = "1.5"
s["note"] = "CICATRICI 1.5 sperimentale (Q-035 giro 36): la 1.4 con il Richiamo che pesca; regole V15"
n = json.load(open(f"{tmp}/nomi.json")); n["set"] = "1.5 sperimentale (Q-035)"
norm = {"Nano": "Nani", "Sirena": "Sirene", "Elfo": "Elfi", "Pirata": "Pirati", "Non-morto": "Non-morti"}
for c in s["cards"]:                                  # Stirpe: la razza delle Unità dal file dei nomi
    r = norm.get(n.get("razza", {}).get(c["id"], ""), n.get("razza", {}).get(c["id"], ""))
    if c["type"] == "unit" and r and r != "—":
        c["race"] = r
    elif "race" in c and not c["race"]:
        c.pop("race")
json.dump(s, open(f"{dst}/set_v1.5.json", "w"), ensure_ascii=False, indent=1)
m = json.load(open(f"{tmp}/mazzi.json")); m["nota"] = "Liste della 1.5 sperimentale (= 1.4). " + m.get("nota", "")
json.dump(m, open(f"{dst}/mazzi_v1.5.json", "w"), ensure_ascii=False, indent=1)
json.dump(n, open(f"{dst}/nomi_v1.5.json", "w"), ensure_ascii=False, indent=1)
with open(f"{dst}/set_v1.5.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["id", "nome", "tipo", "costo", "colori", "forza", "razza", "testo"])
    for c in s["cards"]:
        w.writerow([c["id"], c.get("name", ""), c["type"], c["cost"], "".join(c.get("colors", [])), c.get("power") or "",
                    c.get("race", ""), c.get("text", "")])
json.dump({"base": "V15", "_nota": "CICATRICI 1.5 sperimentale (Q-035 giro 36): V14 + il Richiamo fa pescare 1 carta (con al massimo 4 carte in mano), a mazzo vuoto non si perde Vita; Arden +1 con 2 gemme"},
          open(f"{dst}/regole_v1.5.json", "w"), ensure_ascii=False)
PY
rm -rf "$TMP"
python3 -m sim.v02.run valida "$DST/set_v1.5.json" --mazzi "$DST/mazzi_v1.5.json" --variante V15 > "$DST/valida.txt" 2>&1
tail -1 "$DST/valida.txt"
(cd "$DST" && sha256sum set_v1.5.json mazzi_v1.5.json nomi_v1.5.json regole_v1.5.json > SHA256SUMS)
