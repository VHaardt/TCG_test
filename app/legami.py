"""I legami fra le carte, ricavati dai dati (mai da un elenco scritto a mano): che cosa cerca ogni carta
e che cosa offre. Il client incrocia le due liste (`legami` in static/js/legami.js) per far vedere combo e sinergie.

Una ricerca è {"p", "r", "dove", ...filtri}: "p" è il titolo visto dalla carta che cerca, "r" quello visto
dalla carta trovata; "dove" è "scarti" se l'altra carta serve già lì, "crescita" se
conta da lì ma ha senso anche averla in mano, "campo" se chi cerca deve essere già in gioco e l'altra si gioca dalla mano. Filtri: tipo, parola, razza, costo (massimo), offre.

Una meccanica nuova nei dati si aggiunge qui in una riga di `_cerca` (o di `_offre`)."""

TIPI = {"unit": "Unità", "tactic": "Tattica", "reaction": "Reazione", "relic": "Reliquia"}


def _nodi(x):
    """Tutti i dizionari dentro x, dal più esterno."""
    if isinstance(x, dict):
        yield x
        for v in x.values():
            yield from _nodi(v)
    elif isinstance(x, (list, tuple)):
        for v in x:
            yield from _nodi(v)


def _filtro(sel):
    """I filtri di un selettore del set che valgono anche fuori dalla partita."""
    out = {}
    if sel.get("kind") in TIPI:
        out["tipo"] = TIPI[sel["kind"]]
    if sel.get("keyword"):
        out["parola"] = sel["keyword"]
    if isinstance(sel.get("cost_le"), int):
        out["costo"] = sel["cost_le"]
    return out


def _cerca(n):
    """Le ricerche di un solo nodo dei dati."""
    if n.get("scia") in TIPI:
        yield {"p": "Accendono la sua Scia", "r": "Accende la Scia di", "tipo": TIPI[n["scia"]]}
    if n.get("discard") in TIPI:
        yield {"p": "Negli Scarti la fanno crescere", "r": "Negli Scarti fa crescere", "dove": "crescita",
               "tipo": TIPI[n["discard"]]}
    a = n.get("applies_to")
    if a and a.get("side", "own") == "own" and a.get("keyword"):       # "tutte le tue Unità" non è un legame
        yield {"p": "Le potenzia", "r": "È potenziata da", "tipo": "Unità", **_filtro(a)}
    if n.get("op") == "recover":
        yield {"p": "Le riprende in mano dagli Scarti", "r": "Dagli Scarti la riprende", "dove": "scarti",
               **_filtro(n.get("sel") or {})}
    if n.get("op") == "reanimate":
        yield {"p": "Le rimette in gioco dagli Scarti", "r": "Dagli Scarti la rimette in gioco", "dove": "scarti",
               "tipo": "Unità", **_filtro(n.get("sel") or {})}
    if n.get("hunted_ready") is False:
        yield {"p": "Le preparano la preda, Stancandola", "r": "Stanca una preda per", "offre": "stanca"}
    if isinstance(n.get("target"), dict) and any(x.get("op") == "raddrizza" and x.get("target") == "chosen" for x in n.get("do") or ()):
        yield {"p": "Le fa attaccare due volte", "r": "La fa attaccare due volte", "offre": "attacco", **_filtro(n["target"])}
    t = n.get("trigger")
    if t == "on_own_play" and n.get("tipo") in TIPI:
        yield {"p": "La fanno risuonare", "r": "Fa risuonare", "dove": "campo", "tipo": TIPI[n["tipo"]]}
    if t == "on_own_reaction":
        yield {"p": "La fanno scattare", "r": "Fa scattare", "tipo": "Reazione"}
    if t in ("on_own_unit_attack_defeats", "on_own_unit_defeats_unit"):
        yield {"p": "La fanno scattare sconfiggendo Unità", "r": "Sconfiggendo Unità fa scattare", "tipo": "Unità",
               "parola": "caccia"}
    if any(isinstance(n.get(k), int) and n[k] >= 2 for k in ("furia", "scars_ge")):
        yield {"p": "Le danno Cicatrici in fretta", "r": "Dà Cicatrici in fretta a", "offre": "cicatrici"}


def _offre(n):
    if n.get("op") == "stanca" and n.get("target") != "self":
        yield "stanca"
    if n.get("op") in ("recover", "reanimate"):
        yield "riprende"
    if n.get("lose_life"):
        yield "cicatrici"
    if n.get("trigger") in ("on_attack", "on_attack_defeats_unit"):
        yield "attacco"


def _unici(voci):
    out = []
    for v in voci:
        if v not in out:
            out.append(v)
    return out


def legami(*parti):
    """{"cerca": [...], "offre": [...]} delle parti di una carta o di un Leader."""
    nodi = list(_nodi(list(parti)))
    cerca = []
    for w in _unici(w for n in nodi for w in _cerca(n)):
        # la stessa ricerca con costi diversi: resta la più larga
        gemella = next((x for x in cerca if {**x, "costo": 0} == {**w, "costo": 0}), None)
        if gemella is None:
            cerca.append(w)
        elif "costo" in gemella and "costo" in w:
            gemella["costo"] = max(gemella["costo"], w["costo"])
    return {"cerca": cerca, "offre": sorted({o for n in nodi for o in _offre(n)})}


def legami_leader(base, risvegliato):
    """Come `legami`; le ricerche che valgono solo da Risvegliato portano "risv"."""
    prima, tutto = legami(base), legami(base, risvegliato)
    for w in tutto["cerca"]:
        if w not in prima["cerca"]:
            w["risv"] = True
    return tutto


def legami_carta(c, razza=None):
    out = legami(c.abilities, c.play, c.react, c.spezza, getattr(c, "costs", None), getattr(c, "fianco", None),
                 getattr(c, "cenere", None))
    if razza and any(n.get("stirpe") for n in _nodi(c.abilities)):
        out["cerca"].append({"p": "Della sua Stirpe: la accendono", "r": "Accende la Stirpe di", "tipo": "Unità", "razza": razza})
    return out
