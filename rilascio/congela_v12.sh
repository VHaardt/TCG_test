#!/bin/bash
# CICATRICI 1.2 (Q-033, 2026-12-22): carte della 1.1 invariate, regole V12. Non tocca tcg/set/v1.0 né tcg/set/v1.1.
set -e
cd "$(dirname "$0")/.."
SRC=/mnt/project-files/tcg/set/v1.1
DST=${1:-/mnt/project-files/tcg/set/v1.2}
mkdir -p "$DST"
python3 - "$SRC" "$DST" <<'PY'
import json, shutil, sys
src, dst = sys.argv[1:]
s = json.load(open(f"{src}/set_v1.1.json")); s["version"] = "1.2"
s["note"] = "CICATRICI 1.2 (Q-033): carte della 1.1 invariate; cambiano le regole (preset V12)"
for ld in s.get("leaders", []):                     # testo allineato alla 1.2: Rimarginare non ruota più il Leader
    for ab in ld.get("base", []) + ld.get("awakened", []):
        if ab.get("text") == "Rimarginare non costa gemme (resta ⟳).":
            ab["text"] = "Rimarginare non costa gemme."
json.dump(s, open(f"{dst}/set_v1.2.json", "w"), ensure_ascii=False, indent=1)
m = json.load(open(f"{src}/mazzi_v1.1.json")); m["nota"] = "Liste della 1.1, invariate (Q-033 cambia solo regole). " + m.get("nota", "")
json.dump(m, open(f"{dst}/mazzi_v1.2.json", "w"), ensure_ascii=False, indent=1)
shutil.copyfile(f"{src}/nomi_v1.1.json", f"{dst}/nomi_v1.2.json")
shutil.copyfile(f"{src}/set_v1.1.csv", f"{dst}/set_v1.2.csv")
json.dump({"base": "V12", "_nota": "CICATRICI 1.2 (2026-12-22, Q-033): regole della 1.1 + il sangue paga, Cicatrice che paga, "
           "Rimarginare rapido, Marea dal round 8; carte della 1.1"},
          open(f"{dst}/regole_v1.2.json", "w"), ensure_ascii=False)
PY
python3 -m sim.v02.run valida "$DST/set_v1.2.json" --mazzi "$DST/mazzi_v1.2.json" --variante V12 > "$DST/valida.txt" 2>&1
tail -1 "$DST/valida.txt"
(cd "$DST" && sha256sum set_v1.2.json mazzi_v1.2.json nomi_v1.2.json regole_v1.2.json > SHA256SUMS)
