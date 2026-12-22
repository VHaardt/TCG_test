"""Prepara le illustrazioni dell'app (app/static/arte.json) dalle figure di game-icons.net (CC BY 3.0).

Quale figura va a quale carta lo dice app/dati/illustrazioni.json (per ID della carta); qui si copiano solo
le figure usate, così l'app non dipende da servizi esterni.

Uso (dalla radice del repo):
    npm pack @iconify-json/game-icons && mkdir -p /tmp/gi && tar xzf iconify-json-game-icons-*.tgz -C /tmp/gi
    python3 tools/arte/genera_arte.py /tmp/gi/package/icons.json"""
import json
import os
import sys

RADICE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATI = os.path.join(RADICE, "app", "dati")


def leggi(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def disegno(icone, figura):
    """Una figura, o «chi+cosa»: il personaggio in basso a sinistra e il suo oggetto in alto a destra."""
    if "+" not in figura:
        return icone[figura]["body"]
    chi, cosa = (icone[x]["body"] for x in figura.split("+"))
    return f'<g transform="translate(0 150) scale(.7)">{chi}</g><g transform="translate(262 0) scale(.49)">{cosa}</g>'


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    icone = leggi(sys.argv[1])
    ill, v = leggi(os.path.join(DATI, "illustrazioni.json")), leggi(os.path.join(DATI, "versione.json"))
    nomi = leggi(os.path.join(DATI, v["file"]["nomi"]))["carte"]
    senza = sorted({n for i, n in nomi.items() if i not in ill["carte"]})
    if senza:
        print("carte senza figura propria (usano la riserva):", ", ".join(senza))
    usate = {x for g in ("leader", "carte", "riserva", "interfaccia") for x in ill[g].values()}
    ignote = sorted({y for x in usate for y in x.split("+")} - set(icone["icons"]))
    if ignote:
        raise SystemExit("figure inesistenti: " + ", ".join(ignote))
    out = {"fonte": "game-icons.net, CC BY 3.0", **{g: ill[g] for g in ("leader", "carte", "riserva", "interfaccia")},
           "figure": {x: disegno(icone["icons"], x) for x in sorted(usate)}}
    dest = os.path.join(RADICE, "app", "static", "arte.json")
    with open(dest, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(f"scritto {os.path.relpath(dest, RADICE)}: {len(usate)} figure, {os.path.getsize(dest) // 1024} KB")


if __name__ == "__main__":
    main()
