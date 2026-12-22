"""Diario delle partite dell'app: un evento JSON per riga (iniziata, conclusa, abbandonata, questionario).

Serve al playtest fra amici (board esecutiva 2026-12-22, passo 3): quante partite iniziano e finiscono,
quanto durano, chi vince e cosa ne pensano i giocatori (3 domande a fine partita).

- Ogni evento va in CICATRICI_DIARIO (default app/diario/partite.jsonl) e anche su stderr con il prefisso
  "DIARIO ", così resta nei log del servizio quando il disco del container non sopravvive ai riavvii.
- GET /api/diario?chiave=... restituisce eventi e riepilogo solo se il server ha CICATRICI_DIARIO_CHIAVE
  e la chiave coincide; senza variabile la lettura è spenta.
- Non registra nulla che identifichi una persona oltre al nome scritto nella stanza.
"""
import json
import os
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
_LOCK = threading.Lock()

DOMANDE = {
    "capito": ("sì", "in parte", "no"),
    "divertito": ("1", "2", "3", "4", "5"),
    "rigiocheresti": ("sì", "forse", "no"),
}


def percorso():
    return os.environ.get("CICATRICI_DIARIO") or os.path.join(HERE, "diario", "partite.jsonl")


def scrivi(evento, **campi):
    rec = {"evento": evento, "ora": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **campi}
    riga = json.dumps(rec, ensure_ascii=False)
    with _LOCK:
        try:
            p = percorso()
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "a", encoding="utf-8") as f:
                f.write(riga + "\n")
        except OSError as e:                                # il gioco non si ferma per il diario
            print(f"DIARIO non scritto: {e}", file=sys.stderr)
    print("DIARIO " + riga, file=sys.stderr, flush=True)
    return rec


def leggi():
    p = percorso()
    if not os.path.exists(p):
        return []
    out = []
    with open(p, encoding="utf-8") as f:
        for riga in f:
            try:
                out.append(json.loads(riga))
            except ValueError:
                pass
    return out


def riepilogo(eventi):
    """Conteggi per il checkpoint: partite iniziate, concluse, abbandonate, durata e risposte."""
    per = lambda e: [x for x in eventi if x["evento"] == e]
    concluse, umane = per("conclusa"), [x for x in per("conclusa") if not x.get("contro_ia")]
    durate = sorted(x["durata_min"] for x in concluse if x.get("durata_min") is not None)
    risposte = {k: {} for k in DOMANDE}
    for x in per("questionario"):
        for k in DOMANDE:
            if x.get(k) is not None:
                risposte[k][x[k]] = risposte[k].get(x[k], 0) + 1
    return {
        "iniziate": len(per("iniziata")), "concluse": len(concluse), "concluse_fra_umani": len(umane),
        "abbandonate": len(per("abbandonata")),
        "durata_mediana_min": durate[len(durate) // 2] if durate else None,
        "round_medio": round(sum(x["round"] for x in concluse) / len(concluse), 1) if concluse else None,
        "questionari": len(per("questionario")), "risposte": risposte,
    }
