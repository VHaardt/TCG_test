"""Costruisce un set candidato da un set congelato più una o più patch (1.1, Q-032). Le carte restano dati:
la patch dice solo cosa cambia, così ogni braccio di un A/B è leggibile e il set base non si tocca.

    python3 -m sim.v02.patch11 --base /mnt/project-files/tcg/set/v1.0 --patch p1.json p2.json --out DIR

Formato di una patch:
{
  "id": "C1", "nota": "...",
  "carte":  {"ID": {campo: valore, ...}},        # campi sostituiti (abilities, keywords, text interi)
  "leader": {"LDR-0N": {campo: valore, ...}},
  "nuove":  [carta, ...],                          # carte nuove (ID nuovi)
  "via":    ["ID", ...],                           # carte tolte dal set (e dalle liste)
  "mazzi":  {"nome": {"-": ["ID", ...], "+": ["ID", ...]}},   # una copia per voce
  "nomi":   {"ID": "Nome"},
  "razza":  {"ID": "Razza"}                          # Q-034: razza per lo sfondo dell'app ("—" = nessuna)
}
Scrive DIR/carte.json, DIR/mazzi.json, DIR/nomi.json e DIR/patch.json (le patch applicate, in ordine)."""
import argparse
import copy
import json
import os


def _read(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def _find(base, stem):
    for name in sorted(os.listdir(base)):
        if name.startswith(stem) and name.endswith(".json"):
            return os.path.join(base, name)
    raise FileNotFoundError(f"{stem}*.json in {base}")


def apply(setd, mazzi, nomi, patch):
    cards = {c["id"]: c for c in setd["cards"]}
    for cid, ch in patch.get("carte", {}).items():
        if cid not in cards:
            raise KeyError(f"carta sconosciuta: {cid}")
        cards[cid].update(copy.deepcopy(ch))
    leaders = {l["id"]: l for l in setd["leaders"]}
    for lid, ch in patch.get("leader", {}).items():
        leaders[lid].update(copy.deepcopy(ch))
    for c in patch.get("nuove", []):
        if c["id"] in cards:
            raise KeyError(f"ID già usato: {c['id']}")
        cards[c["id"]] = copy.deepcopy(c)
    via = set(patch.get("via", []))
    for cid in via:
        cards.pop(cid)
    setd["cards"] = list(cards.values())
    setd["leaders"] = list(leaders.values())
    for d in mazzi["mazzi"]:
        ch = patch.get("mazzi", {}).get(d["name"])
        if ch:
            if "note" in ch:                                 # Q-034: descrizione della lista
                d["note"] = ch["note"]
            for cid in ch.get("-", []):
                d["cards"].remove(cid)
            d["cards"] += list(ch.get("+", []))
        bad = [c for c in d["cards"] if c in via]
        if bad:
            raise ValueError(f"{d['name']}: carte tolte dal set ancora in lista: {bad}")
    nomi.setdefault("carte", {}).update(patch.get("nomi", {}))
    nomi.setdefault("razza", {}).update(patch.get("razza", {}))
    return setd, mazzi, nomi


def build(base, patches, out):
    setd = _read(_find(base, "set_"))
    mazzi = _read(_find(base, "mazzi_"))
    nomi = _read(_find(base, "nomi_"))
    applied = []
    for p in patches:
        patch = _read(p)
        setd, mazzi, nomi = apply(setd, mazzi, nomi, patch)
        applied.append(patch)
    setd["note"] = (setd.get("note", "") + " | 1.1 candidato: " + ", ".join(p.get("id", "?") for p in applied)).strip(" |")
    os.makedirs(out, exist_ok=True)
    for name, obj in (("carte.json", setd), ("mazzi.json", mazzi), ("nomi.json", nomi), ("patch.json", applied)):
        with open(os.path.join(out, name), "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=1)
    return out


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--base", default="/mnt/project-files/tcg/set/v1.0")
    p.add_argument("--patch", nargs="*", default=[])
    p.add_argument("--out", required=True)
    a = p.parse_args(argv)
    print(build(a.base, a.patch, a.out))


if __name__ == "__main__":
    main()
