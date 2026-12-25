"""Quali scritte dell'app restano in italiano quando il client è in inglese.

Gioca alcune partite contro il computer attraverso l'API del server (tutte le modalità), raccoglie ogni
scritta che il server manda, le passa a `app/static/js/lingua.js` (con Node) come farebbe il client in
inglese e stampa quelle che hanno ancora parole italiane, le più frequenti prima. Le traduzioni mancanti
si aggiungono in `app/static/lingua/en.json` (frasi esatte o modelli, vedi la sua `nota`).

Uso (dalla radice del repo):
    python3 tools/lingua/controlla.py               # 8 partite, elenco delle scritte rimaste italiane
    python3 tools/lingua/controlla.py --partite 40  # più partite, più casi rari
    python3 tools/lingua/controlla.py --soglia 0    # esce con 1 se ne resta anche una (per i test)

Le scritte fisse del client (pulsanti, aiuti) passano dallo stesso catalogo; per vederle tutte in pagina
si apre l'app con ?lingua=en."""
import argparse
import collections
import json
import os
import random
import re
import subprocess
import sys
import tempfile

RADICE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, RADICE)
os.environ.setdefault("CICATRICI_DIARIO", os.path.join(tempfile.gettempdir(), "cicatrici_lingua.jsonl"))
STATIC = os.path.join(RADICE, "app", "static")

# parole che in un testo inglese non ci sono: bastano a dire che una scritta è rimasta italiana
ITALIANO = re.compile(r"(?<![\w'])(?:il|lo|la|gli|le|un|una|uno|del|della|dei|delle|nel|nella|sul|sulla|alla|al|ai|che|non|con|per|tuo|tua|tuoi|"
                      r"sua|suo|suoi|sei|hai|ha|è|più|anche|ogni|questa|questo|quando|dopo|prima|carte|carta|gemme|gemma|turno|mano|mazzo|"
                      r"vince|perde|gioca|giochi|attacca|attacco|difesa|scontro|subisce|avversario|nemico|nemica)(?![\w'])", re.I)


def raccogli(partite, seme):
    """Le scritte mandate dal server in `partite` partite contro il computer: {scritta: volte}."""
    from app import core, server
    viste = collections.Counter()

    def cammina(o):
        if isinstance(o, dict):
            for v in o.values():
                cammina(v)
        elif isinstance(o, list):
            for v in o:
                cammina(v)
        elif isinstance(o, str):
            viste[o] += 1

    def api(percorso, corpo, metodo="POST"):
        codice, out = server.api(metodo, percorso, {}, corpo)
        cammina(out)
        return codice, out

    rng = random.Random(seme)
    mazzi = core.dati().catalogo()["mazzi"]
    for g in range(partite):
        modo = ["costruito", "draft", "guidata", "pronti"][g % 4]
        codice, a = api("/api/stanza", {"nome": "A", "modalita": modo, "contro_ia": True, "livello": "normale"})
        if codice != 200:
            continue
        m = mazzi[g % len(mazzi)]
        if modo == "costruito":
            api("/api/mazzo", {**a, "leader": m["leader"], "carte": m["carte"]})
        for _ in range(4000):
            _, v = api("/api/stato", a, "GET")
            v = v.get("partita") or v
            if "fine" in v:
                break
            if v.get("fase") == "preparazione":
                d = v.get("draft") or {}
                if d and not d.get("leader"):
                    api("/api/draft/leader", {**a, "leader": rng.choice(d["leader_offerta"])})
                elif d and d.get("offerta"):
                    api("/api/draft/scelta", {**a, "carta": rng.choice(d["offerta"])})
                elif modo == "pronti":
                    api("/api/mazzo", {**a, "leader": m["leader"], "carte": m["carte"]})
                else:
                    api("/api/mazzo/pronto", a)
            elif "mulligan" in v and not v["mulligan"]["fatto"]:
                api("/api/mulligan", {**a, "carte": v["mulligan"]["mano"][:rng.randint(0, 2)]})
            elif v.get("bersaglio") and v["bersaglio"].get("tuo"):
                api("/api/bersaglio", {**a, "versione": v["versione"], "uid": rng.choice(v["bersaglio"]["cands"])["uid"]})
            elif v.get("tocca_a_te") and v.get("azioni"):
                libere = [x for x in v["azioni"] if not x.get("bloccata")] or v["azioni"]
                guida = v.get("guida") or {}
                i = guida["mossa"] if guida.get("mossa") is not None and not guida.get("libero") else rng.choice(libere)["i"]
                api("/api/azione", {**a, "versione": v["versione"], "indice": i, "visto": v.get("n")})
    return viste


NODE = r"""
const fs = require("fs"), vm = require("vm"), path = require("path");
const [statico, ingresso] = process.argv.slice(1);
const leggi = (p) => JSON.parse(fs.readFileSync(path.join(statico, p), "utf8"));
const memoria = {};
const ctx = { console, URLSearchParams, URL, Map, Set, JSON, RegExp, String, Object, Promise,
  location: { search: "?lingua=en", href: "http://x/?lingua=en" }, navigator: { language: "en" },
  localStorage: { getItem: (k) => memoria[k] ?? null, setItem: (k, v) => { memoria[k] = v; } },
  document: { documentElement: {} }, history: { replaceState() {} },
  call: async (u) => leggi(u.replace(/^\//, "")), preferisci() {} };
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(path.join(statico, "js", "lingua.js"), "utf8") + "\n;globalThis.tr = tr; globalThis.traduciCatalogo = traduciCatalogo; globalThis.caricaLingua = caricaLingua;", ctx);
(async () => {
  await ctx.caricaLingua();
  const dati = JSON.parse(fs.readFileSync(ingresso, "utf8"));
  ctx.traduciCatalogo(dati.catalogo);
  const out = {};
  for (const s of dati.scritte) out[s] = ctx.tr(s);
  process.stdout.write(JSON.stringify(out));
})().catch((e) => { console.error(e); process.exit(2); });
"""


def traduci_con_client(scritte):
    """{scritta: traduzione} come la fa lingua.js nel client inglese."""
    from app import core
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as fh:
        json.dump({"catalogo": core.dati().catalogo(), "scritte": scritte}, fh, ensure_ascii=False)
        ingresso = fh.name
    try:
        r = subprocess.run(["node", "-e", NODE, STATIC, ingresso], capture_output=True, text=True, check=True)
    finally:
        os.unlink(ingresso)
    return json.loads(r.stdout)


def rimaste(tradotte):
    """Le scritte la cui traduzione ha ancora parole italiane (i nomi propri non contano)."""
    return {s: t for s, t in tradotte.items() if ITALIANO.search(re.sub(r"\*\*[^*]+\*\*", "", t))}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--partite", type=int, default=8)
    ap.add_argument("--seme", type=int, default=1)
    ap.add_argument("--soglia", type=float, default=None, help="esce con 1 se la quota di scritte rimaste italiane (in %%) la supera")
    args = ap.parse_args()
    viste = raccogli(args.partite, args.seme)
    # le parole sole in minuscolo sono chiavi interne (tipo di evento, gruppo di mossa), non scritte a schermo
    scritte = [s for s in viste if re.search(r"[a-zà-ù]{3}", s, re.I) and not re.fullmatch(r"[a-z_à-ù]+|[A-Z0-9_\-#]+", s)]
    resto = rimaste(traduci_con_client(scritte))
    for s in sorted(resto, key=lambda x: -viste[x]):
        print(f"{viste[s]:5d}  {s}\n       → {resto[s]}")
    quota = 100 * len(resto) / max(1, len(scritte))
    print(f"\n{len(resto)} scritte su {len(scritte)} restano (in parte) italiane ({quota:.1f}%), su {args.partite} partite.")
    if args.soglia is not None and quota > args.soglia:
        sys.exit(1)


if __name__ == "__main__":
    main()
