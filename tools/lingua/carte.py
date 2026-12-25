"""Carte e Leader in inglese per l'app: app/static/lingua/en_carte.json.

Ogni voce tiene accanto all'inglese il testo italiano da cui è tradotta (`it`, `base_it`, `risvegliato_it`):
se nel set il testo italiano cambia, l'app mostra la carta in italiano finché la traduzione non è rifatta.

Uso (dalla radice del repo):
    python3 tools/lingua/carte.py              # controlla: carte senza inglese, superate, in bozza
    python3 tools/lingua/carte.py --bozza      # scrive una bozza per quelle mancanti o superate (da rileggere)

La bozza viene da tools/lingua/regole_carte.py e ha "bozza": true; un nome nuovo resta quello italiano
con "nome_da_tradurre": true. Dopo la rilettura si tolgono i due segni. Termini: docs/lingua/glossario_en.md."""
import argparse
import json
import os
import sys
import tempfile

RADICE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, RADICE)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("CICATRICI_DIARIO", os.path.join(tempfile.gettempdir(), "cicatrici_lingua.jsonl"))

from regole_carte import bozza, resta_italiano  # noqa: E402

FILE = os.path.join(RADICE, "app", "static", "lingua", "en_carte.json")
NOTA = ("Carte e Leader in inglese, per ID. `it` (e `base_it`, `risvegliato_it`) è il testo italiano tradotto: se il set "
        "lo cambia, l'app torna all'italiano per quella carta. Controllo e bozze: tools/lingua/carte.py.")


def catalogo():
    from app import core
    return core.dati().catalogo()


def leggi():
    if not os.path.exists(FILE):
        return {"nota": NOTA, "carte": {}, "leader": {}}
    with open(FILE, encoding="utf-8") as fh:
        return json.load(fh)


def scrivi(d):
    d["nota"] = NOTA
    d["carte"] = dict(sorted(d["carte"].items()))
    d["leader"] = dict(sorted(d["leader"].items()))
    with open(FILE, "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=1)
        fh.write("\n")


def stato(d, cat):
    """(mancanti, superate, bozze, superflue): ID delle carte e dei Leader in ognuno dei quattro casi."""
    mancanti, superate, bozze = [], [], []
    for c in cat["carte"]:
        t = d["carte"].get(c["id"])
        if not t:
            mancanti.append(c["id"])
        elif t.get("it") != c["testo"] or t.get("nome_it") != c["nome"]:
            superate.append(c["id"])
        elif t.get("bozza") or t.get("nome_da_tradurre"):
            bozze.append(c["id"])
    for l in cat["leader"]:
        t = d["leader"].get(l["id"])
        if not t:
            mancanti.append(l["id"])
        elif t.get("base_it") != l["base"] or t.get("risvegliato_it") != l["risvegliato"] or t.get("nome_it") != l["nome"]:
            superate.append(l["id"])
        elif t.get("bozza"):
            bozze.append(l["id"])
    noti = {c["id"] for c in cat["carte"]} | {l["id"] for l in cat["leader"]}
    superflue = [k for k in [*d["carte"], *d["leader"]] if k not in noti]
    return mancanti, superate, bozze, superflue


def fai_bozze(d, cat):
    fatte = []
    for c in cat["carte"]:
        t = d["carte"].get(c["id"]) or {}
        if t.get("it") == c["testo"] and t.get("nome_it") == c["nome"]:
            continue
        nuova = {"nome_it": c["nome"], "nome": t.get("nome") or c["nome"], "it": c["testo"], "testo": t.get("testo", "")}
        if not t.get("nome") or (t.get("nome_it") != c["nome"]):
            nuova["nome_da_tradurre"] = True
        if t.get("it") != c["testo"]:
            nuova["testo"], nuova["bozza"] = bozza(c["testo"]), True
        d["carte"][c["id"]] = nuova
        fatte.append(c["id"])
    for l in cat["leader"]:
        t = d["leader"].get(l["id"]) or {}
        if t.get("base_it") == l["base"] and t.get("risvegliato_it") == l["risvegliato"] and t.get("nome_it") == l["nome"]:
            continue
        nuova = {"nome_it": l["nome"], "nome": t.get("nome") or l["nome"], "base_it": l["base"], "risvegliato_it": l["risvegliato"],
                 "base": t.get("base") if t.get("base_it") == l["base"] else [bozza(x) for x in l["base"]],
                 "risvegliato": t.get("risvegliato") if t.get("risvegliato_it") == l["risvegliato"] else [bozza(x) for x in l["risvegliato"]]}
        if nuova["base"] != t.get("base") or nuova["risvegliato"] != t.get("risvegliato") or nuova["nome"] == l["nome"]:
            nuova["bozza"] = True
        d["leader"][l["id"]] = nuova
        fatte.append(l["id"])
    return fatte


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bozza", action="store_true", help="scrive una bozza per le carte mancanti o superate")
    args = ap.parse_args()
    d, cat = leggi(), catalogo()
    if args.bozza:
        fatte = fai_bozze(d, cat)
        scrivi(d)
        for k in fatte:
            t = d["carte"].get(k) or d["leader"].get(k)
            resto = resta_italiano(t.get("testo") or " ".join(t.get("base", []) + t.get("risvegliato", [])))
            print(f"bozza {k}: {t['nome']}" + (f"  (parole italiane rimaste: {', '.join(resto)})" if resto else ""))
        print(f"{len(fatte)} bozze in {os.path.relpath(FILE, RADICE)}: rileggile, poi togli \"bozza\" e \"nome_da_tradurre\".")
        return
    mancanti, superate, bozze, superflue = stato(d, cat)
    for nome, ids in (("senza inglese", mancanti), ("testo italiano cambiato", superate), ("in bozza", bozze), ("non più nel set", superflue)):
        if ids:
            print(f"{nome}: {', '.join(ids)}")
    if mancanti or superate:
        print("Lancia `python3 tools/lingua/carte.py --bozza` e rileggi le bozze.")
        sys.exit(1)
    print(f"carte in inglese: tutte aggiornate ({len(cat['carte'])} carte, {len(cat['leader'])} Leader)" + (f", {len(bozze)} in bozza" if bozze else ""))


if __name__ == "__main__":
    main()
