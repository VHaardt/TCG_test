"""Logica dell'app online di CICATRICI: dati, costruzione del mazzo, draft, stanze e viste.

Il motore è sim/v02 usato come libreria: l'app non contiene regole del gioco.
- Carte e Leader: il file del set (CICATRICI_SET, poi la cartella condivisa, poi app/dati).
- Nomi delle carte (Q-029): la mappa ID → nome (CICATRICI_NOMI, poi la cartella condivisa, poi app/dati).
  Gli ID restano le chiavi; il nome sostituisce l'ID ovunque l'app lo mostra.
- Regole: un preset di sim/v02/config.py o un file json di variante (CICATRICI_REGOLE).
- Costruzione: sim/v02/decks.problems con i limiti delle regole (decks.limits: carte, copie per nome,
  copie per rarità, multicolore).
Ogni azione mostrata al giocatore è un elemento di GameState.legal_actions()."""
import copy
import dataclasses
import json
import os
import random
import re
import secrets
import string
import threading
import time
from collections import deque

from sim.v02 import engine, decks
from app import avversario, diario, salvataggio
from app.legami import legami, legami_carta, legami_leader
from sim.v02.config import PRESETS, rules_from
from sim.v02.engine import CARDS, LEADERS, G1, G2, COMBAT_CONDS

HERE = os.path.dirname(os.path.abspath(__file__))
DATI = os.path.join(HERE, "dati")
# Fonte unica: app/dati/versione.json dice quale versione del gioco serve l'app; i file che nomina sono
# copie byte per byte della cartella congelata (SHA256SUMS, controllato dai test). Niente altre fonti.
with open(os.path.join(DATI, "versione.json"), encoding="utf-8") as _f:
    VERSIONE = json.load(_f)
# Titoli e descrizioni dei mazzi per i giocatori (solo testo, non tocca le liste)
try:
    with open(os.path.join(DATI, "mazzi_presentazione.json"), encoding="utf-8") as _f:
        PRESENTAZIONE = json.load(_f)
except (OSError, ValueError):
    PRESENTAZIONE = {}
COLORI = {"R": "Rosso", "B": "Blu", "K": "Nero", "G": "Verde"}
TIPI = {"unit": "Unità", "tactic": "Tattica", "reaction": "Reazione", "relic": "Reliquia"}
FASI = {
    "main": "Fase principale",
    "impeto": "L'attaccante impegna le gemme a vista",
    "risposta": "Il difensore risponde",
    "oppose": "Il difensore può opporre un'Unità Pronta",
    "pugno_att": "L'attaccante impegna le gemme (Brace)",
    "pugno_def": "Il difensore impegna la Guardia (Parata e Reazione)",
    "oppose_after": "Il difensore può opporre un'Unità",
    "fianco_att": "L'attaccante può chiamare un Fianco",
    "fianco_def": "Il difensore può chiamare un Fianco",
    "brucia": "Sceglie la carta da Attizzare",
}
FINE = {"colpo_finale": "colpo finale", "crepuscolo": "Crepuscolo", "non_conclusa": "partita non conclusa",
        "mazzo_vuoto": "mazzo finito", "resa": "resa", "abbandono": "l'altro giocatore non è più tornato"}
with open(os.path.join(DATI, "guida.json"), encoding="utf-8") as _f:
    GUIDA = json.load(_f)
DRAFT_OFFERTA = 3
# come l'Arena: le 3 carte di una scelta hanno la stessa rarità; pesi per le rarità che il set usa davvero
DRAFT_RARITA = (("C", 0.55), ("NC", 0.3), ("R", 0.3), ("E", 0.12), ("L", 0.03))


class Dati:
    """Set, regole e mazzi di riferimento caricati all'avvio del server."""

    def __init__(self):
        self.versione = VERSIONE
        self.set_path = os.environ.get("CICATRICI_SET") or os.path.join(DATI, VERSIONE["file"]["set"])
        self.regole_spec = spec = os.environ.get("CICATRICI_REGOLE") or VERSIONE["regole"]
        self.rules = rules_from(spec)
        self.limiti = decks.limits(self.rules)
        engine.load_cards(self.set_path)
        self.nomi_path = os.environ.get("CICATRICI_NOMI") or os.path.join(DATI, VERSIONE["file"]["nomi"])
        self.nomi = applica_nomi(self.nomi_path)
        with open(self.set_path, encoding="utf-8") as f:
            raw = json.load(f)
        razze = {"Nano": "Nani", "Elfo": "Elfi", "Sirena": "Sirene", "Pirata": "Pirati", "Non-morto": "Non-morti"}
        self.razza = {c: razze.get(r, r) for c, r in self.nomi.get("razza", {}).items() if r != "—"}
        self.set_info = {k: raw.get(k) for k in ("version", "rules", "data")}
        self.rarity = {c["id"]: c.get("rarity") for c in raw["cards"]}
        # rarità della tabella Q-026 (C/R/E/L), se la mappa dei nomi la porta: vale per mostrare la carta,
        # per il draft e per il limite delle Leggendarie (la rarità non cambia le partite)
        for cid, r in self.nomi.get("rarita", {}).items():
            if cid in self.rarity:
                self.rarity[cid] = r
                engine.META.setdefault(cid, {})["rarity"] = r
        self.info = decks.card_info()
        # mazzi di riferimento: quelli del set legali con le regole in vigore (CICATRICI_MAZZI li sostituisce)
        self.riferimento, self.mazzi_path = [], None
        for path in (os.environ.get("CICATRICI_MAZZI"), os.path.join(DATI, VERSIONE["file"]["mazzi"])):
            if not path or not os.path.exists(path):
                continue
            with open(path, encoding="utf-8") as f:
                for m in json.load(f).get("mazzi", []):
                    cards = {}
                    for cid in m["cards"]:
                        cards[cid] = cards.get(cid, 0) + 1
                    if not self.problemi(m["leader"], cards):
                        pres = PRESENTAZIONE.get("mazzi", {}).get(m["name"], {})
                        self.riferimento.append({"nome": m["name"], "leader": m["leader"], "carte": cards,
                                                 "note": m.get("note", ""), "titolo": pres.get("titolo"),
                                                 "gruppo": pres.get("gruppo", "sfida" if m["name"].startswith("mix_") else "iniziale"),
                                                 "difficolta": pres.get("difficolta"),
                                                 "descrizione": pres.get("descrizione"), "consiglio": pres.get("consiglio")})
            if self.riferimento:
                ordine = PRESENTAZIONE.get("ordine", [])
                self.riferimento.sort(key=lambda m: ordine.index(m["nome"]) if m["nome"] in ordine else len(ordine))
                self.mazzi_path = path
                break

    def problemi(self, leader, carte):
        """Problemi di costruzione del motore, con il nome della carta al posto dell'ID in testa al messaggio."""
        out = decks.problems(leader, carte, rules=self.rules, info=self.info)
        return [CARDS[m.split(":", 1)[0]].name + ":" + m.split(":", 1)[1] if m.split(":", 1)[0] in CARDS else m
                for m in out]

    def gruppo(self, cid):
        """Chiave del limite di copie: il nome (le gemelle contano insieme) o l'ID."""
        return self.info[cid][0] if self.limiti["copies_by_name"] else cid

    def copie_max(self, cid):
        return min(self.limiti["max_copies"], self.limiti["max_copies_rarity"].get(self.info[cid][1],
                                                                                    self.limiti["max_copies"]))

    def catalogo(self):
        r = self.rules
        return {
            "set": self.set_info, "versione": VERSIONE["versione"], "etichetta": VERSIONE.get("etichetta"), "set_file": os.path.relpath(self.set_path, HERE) if self.set_path.startswith(HERE)
            else self.set_path, "regole": os.path.basename(str(self.regole_spec)),
            "costruzione": {"carte": self.limiti["deck_size"], "copie": self.limiti["max_copies"],
                            "per_nome": self.limiti["copies_by_name"], "copie_rarita": self.limiti["max_copies_rarity"],
                            "multicolore_tutti": self.limiti["multicolor_all"], "rarita": self.limiti["rarity_scale"]},
            "colori": COLORI,
            "leader": [dict(leader_dict(l, r), razza=self.razza.get(l.id)) for l in LEADERS.values()],
            "carte": [dict(card_dict(c, self.rarity.get(c.id), self.razza.get(c.id)), gruppo=self.gruppo(c.id), max=self.copie_max(c.id))
                      for c in sorted(CARDS.values(), key=sort_key)],
            "mazzi": self.riferimento,
            "valori_leader": {"forza": r.leader_power, "forza_risvegliato": r.leader_power_awakened,
                              "tempra": r.tempra, "vite": r.life, "guardia_max": r.guard_max,
                              "guardia_max_risvegliato": r.guard_max_awakened, "risveglio_a_vite": r.awaken_at_life},
        }


def applica_nomi(path):
    """Dà a carte e Leader caricati il nome della mappa Q-029 ({"carte": {id: nome}, "leader": {id: nome}}).
    Il nome è anche la chiave del limite di copie per nome: le gemelle hanno lo stesso nome (Q-026 V1).
    Senza mappa, o per gli ID che non ci sono, resta il nome del set (di solito l'ID)."""
    if not path:
        return {}
    with open(path, encoding="utf-8") as f:
        m = json.load(f)
    for db, chiave in ((CARDS, "carte"), (LEADERS, "leader")):
        for i, nome in m.get(chiave, {}).items():
            if i in db:
                db[i] = dataclasses.replace(db[i], name=nome)
    return m


def sort_key(c):
    return (c.colors[0] if c.colors else "Z", c.id)


def tipi_scia(c):
    """I tipi di carta che, in cima ai tuoi Scarti, accendono una Scia di questa carta."""
    out = set()

    def cerca(x):
        if isinstance(x, dict):
            if isinstance(x.get("scia"), str):
                out.add(TIPI[x["scia"]])
            for v in x.values():
                cerca(v)
        elif isinstance(x, (list, tuple)):
            for v in x:
                cerca(v)
    for x in (c.abilities, c.play, c.react, c.spezza):
        cerca(x)
    return sorted(out)


def parte(testo, titolo):
    """Il pezzo del testo di una carta che comincia con **titolo:** (es. "Spezza in difesa")."""
    m = re.search(r"\*\*" + titolo + r":\*\*\s*(.*?)(?=\s*\*\*[^*]+:\*\*|$)", testo or "", re.S)
    return m[1].strip() if m else ""


def riga_eco(testo):
    """Che cosa fa la Risonanza di una carta, senza ripetere quando scatta e le postille."""
    t = re.sub(r"\s*\*\([^)]*\)\*|\s*Più copie non si sommano\.", "", parte(testo, r"(?:Stirpe — )?Risonanza \w+"))
    t = re.sub(r"^(quando giochi|dopo uno scontro in cui giochi) un[^,]*, ", "", t)
    return t[:1].upper() + t[1:]


def modi(testo):
    """Le voci "• ..." di una carta con scelta, senza la riga (Cenere) che può seguire l'ultima."""
    return [re.sub(r"\s*\*\*[^*]+:\*\*.*$", "", x, flags=re.S).strip() for x in (testo or "").split("•")[1:]]


def card_dict(c, rarity=None, razza=None):
    risonanza = {TIPI[ab["tipo"]] for ab in c.abilities if ab.get("trigger") == "on_own_play" and ab.get("tipo") in TIPI}
    risonanza |= {TIPI["reaction"] for ab in c.abilities if ab.get("trigger") == "on_own_reaction"}
    return {"risonanza": sorted(risonanza), "fianco": parte(c.text, "Fianco") if getattr(c, "fianco", None) else "",
            "cenere": parte(c.text, "Cenere") if getattr(c, "cenere", None) else "",
            "eco": riga_eco(c.text) if risonanza else "",
            "stirpe": parte(c.text, r"Stirpe(?: — Risonanza \w+)?"),
            "scia": tipi_scia(c), "spezza": bool(c.spezza), "spezza_difesa": c.type == "relic" and bool(c.react),
            "id": c.id, "nome": c.name, "tipo": TIPI.get(c.type, c.type), "costo": c.cost,
            "colori": list(c.colors), "forza": c.power if c.type == "unit" else None,
            "parole": sorted(c.keywords), "testo": c.text, "rarita": rarity, "legami": legami_carta(c, razza), "razza": razza}


def leader_dict(l, r):
    """Leader per il client; Vite e Tempra sono quelle del Leader (R-032), altrimenti quelle delle regole."""
    def texts(side):
        return [ab.get("text", "") for ab in side if ab.get("text")]
    return {"id": l.id, "nome": l.name, "colori": list(l.colors), "base": texts(l.base),
            "risvegliato": texts(l.awakened), "vite": getattr(l, "life", 0) or r.life,
            "tempra": getattr(l, "tempra", 0) or r.tempra, "legami": legami_leader(l.base, l.awakened)}


def legale_per(leader, cid):
    cols, lc = set(CARDS[cid].colors), set(LEADERS[leader].colors)
    return not cols or (cols <= lc if dati().limiti["multicolor_all"] else bool(cols & lc))


# ---------------------------------------------------------------------------- draft
class Draft:
    """Arena: 3 Leader fra cui sceglierne uno, poi 40 scelte di 1 carta su 3 fra le carte legali."""

    def __init__(self, seme):
        self.seme, self.passi = seme, []        # per rifarlo uguale dopo un riavvio (salvataggio.py)
        self.rng = rng = random.Random(seme)
        ids = sorted(LEADERS)
        self.leader_offerta = rng.sample(ids, min(DRAFT_OFFERTA, len(ids)))
        self.leader = None
        self.carte = {}
        self.offerta = []

    def scegli_leader(self, lid):
        if self.leader or lid not in self.leader_offerta:
            raise ValueError("Leader non offerto")
        self.leader = lid
        self.passi.append(lid)
        self._nuova_offerta()

    def _nuova_offerta(self):
        if self.completo:
            self.offerta = []
            return
        D = dati()
        per_gruppo = {}
        for cid, k in self.carte.items():
            per_gruppo[D.gruppo(cid)] = per_gruppo.get(D.gruppo(cid), 0) + k
        pool = [cid for cid in sorted(CARDS) if legale_per(self.leader, cid)
                and per_gruppo.get(D.gruppo(cid), 0) < D.copie_max(cid)]
        usate = {D.rarity.get(cid) for cid in pool}
        pesi = [(r, w) for r, w in DRAFT_RARITA if r in usate] or [(None, 1)]
        rar = self.rng.choices([r for r, _ in pesi], weights=[w for _, w in pesi])[0]
        same = [cid for cid in pool if dati().rarity.get(cid) == rar]
        src = same if len(same) >= DRAFT_OFFERTA else pool
        # al massimo una Reliquia per scelta: quasi tutte le Epiche lo sono, e tre Reliquie insieme non sono una scelta
        self.offerta = self.rng.sample(src, min(DRAFT_OFFERTA, len(src)))
        altre = [cid for cid in src if CARDS[cid].type != "relic" and cid not in self.offerta] \
            or [cid for cid in pool if CARDS[cid].type != "relic" and cid not in self.offerta]
        for cid in [x for x in self.offerta if CARDS[x].type == "relic"][1:]:
            if not altre:
                altre = [x for x in pool if CARDS[x].type != "relic" and x not in self.offerta]
            if altre:
                self.offerta[self.offerta.index(cid)] = altre.pop(self.rng.randrange(len(altre)))

    def scegli(self, cid):
        if cid not in self.offerta:
            raise ValueError("carta non offerta")
        self.carte[cid] = self.carte.get(cid, 0) + 1
        self.passi.append(cid)
        self._nuova_offerta()

    @property
    def scelte(self):
        return sum(self.carte.values())

    @property
    def completo(self):
        return self.scelte >= dati().limiti["deck_size"]

    def auto(self):
        """Draft dell'IA: guarda la curva dei costi, i tipi e il Leader, con un pizzico di caso."""
        rng = random.Random(self.seme + 1)      # a parte: le offerte dipendono solo da seme e scelte
        if not self.leader:
            self.scegli_leader(rng.choice(self.leader_offerta))
        while not self.completo:
            self.scegli(max(self.offerta, key=lambda c: self._voto(c) + rng.random()))

    CURVA = {0: 2, 1: 9, 2: 11, 3: 8, 4: 5, 5: 3}            # quante carte di ogni costo vuole un mazzo di 40 (6 o più: 2)
    TIPI = {"unit": 21, "reaction": 9, "tactic": 6, "relic": 4}

    def _voto(self, cid):
        """Quanto serve la carta al mazzo fatto finora: posti liberi nella curva e nel tipo, Forza per costo, copie."""
        c, quota = CARDS[cid], max(1, self.scelte) / dati().limiti["deck_size"]
        n_costo = sum(k for x, k in self.carte.items() if min(6, CARDS[x].cost) == min(6, c.cost))
        n_tipo = sum(k for x, k in self.carte.items() if CARDS[x].type == c.type)
        v = 1.5 * (1 - n_costo / (self.CURVA.get(c.cost, 2) * quota + 1)) + 2 * (1 - n_tipo / (self.TIPI.get(c.type, 4) * quota + 1))
        if c.type == "unit":
            v += 0.4 * ((c.power or 0) - c.cost) + 0.3 * bool(c.abilities)
        # le carte già prese che si accendono a vicenda: razza della Stirpe e tipo della Risonanza
        razza = lambda x: CARDS[x].race and any("stirpe" in json.dumps(y.abilities, default=str) for y in (c, CARDS[x])) and CARDS[x].race == c.race
        eco = lambda x, y: any(ab.get("trigger") == "on_own_play" and ab.get("tipo") == y.type for ab in x.abilities)
        legate = sum(k for x, k in self.carte.items() if razza(x) or eco(c, CARDS[x]) or eco(CARDS[x], c))
        return v + 2 * min(1, legate / max(4, 0.4 * self.scelte)) + 0.5 * (cid in self.carte)

    def vista(self):
        return {"leader_offerta": self.leader_offerta, "leader": self.leader, "carte": self.carte,
                "offerta": self.offerta, "scelte": self.scelte, "totale": dati().limiti["deck_size"]}


# ---------------------------------------------------------------------------- stanze
def prepara_guida(pl, cfg):
    """Mano, Vite e prime pescate della partita guidata, come scritte in guida.json."""
    usate = cfg["mano"] + cfg["vite"] + cfg["pesca"]
    resto = pl.hand + pl.life + pl.deck
    for c in usate:
        if c in resto:
            resto.remove(c)
    pl.hand[:] = cfg["mano"]
    pl.life[:] = cfg["vite"][::-1]                           # la prossima Vita da perdere è in fondo alla lista
    pl.deck[:] = resto[:max(0, dati().limiti["deck_size"] - len(usate))] + cfg["pesca"][::-1]     # anche la cima del mazzo


def mosse_libere(s):
    """L'ultimo turno della partita guidata: chi impara fa quello che vuole, purché dopo possa ancora vincere in
    questo turno; chi difende non fa nulla."""
    acts = s.legal_actions()
    if s.decider() != s.active:
        return [a for a in acts if a[0] == "no_oppose" or a == ("parry", 0, None)][:1] or acts[:1]
    if s.phase != "main":
        return [a for a in acts if a[0] != "gems" or s.outcome(*s.compute(a[1], 0, None, None)[:2], None, a_gems=a[1])[0]] or acts[-1:]

    def vince(t, a):
        return t.preview(a[1], None, t.p[t.active].brace, 0)[2][0]

    def ammessa(a):
        if a[0] == "end":
            return False
        if a[0] == "attack":
            return len(a) == 2 and vince(s, a)
        t = s.clone()
        t.step(a)
        return t.over or t.phase != "main" or any(b[0] == "attack" and len(b) == 2 and vince(t, b) for b in t.legal_actions())
    return [a for a in acts if ammessa(a)]


def mossa_guida(s, testo):
    """L'azione legale descritta da una riga del copione (vedi la nota di guida.json); ValueError se non c'è."""
    p = testo.split()
    chi = s.decider()
    if p[0] == "libero":                                    # la mossa consigliata: il Leader attacca con tutte le gemme
        mosse = mosse_libere(s)
        return next((a for a in mosse if a[:2] == ("attack", "L")), next((a for a in mosse if a[0] == "attack"), mosse[-1]))
    pers = lambda q, x: x if x == "L" else next((u.uid for u in s.p[q].units if u.cid == x), None)
    dopo = lambda k: p[p.index(k) + 1] if k in p else None
    if p[0] == "fine":
        ok = lambda a: a[0] == "end"
    elif p[0] == "gioca":
        su = dopo("su")
        paga = next((k for k in ("cicatrice", "attizzando") if k in p), None)
        ok = lambda a: (a[0] == "play" and a[1] == p[1] and (a[4] if len(a) > 4 else None) == {"attizzando": "brucia"}.get(paga, paga)
                        and ("modo" not in p or a[2][1] == int(dopo("modo")) - 1)
                        and (su is None or (b := engine.split_target(a[1], a[2])[1]) is not None and b in (pers(1 - chi, su), pers(chi, su))))
    elif p[0] == "attizza":                                 # per pagare la carta giocata, o una Reazione da sola
        ok = lambda a: a[0] in ("brucia", "attizza") and a[1] == p[1]
    elif p[0] == "fianco":
        ok = lambda a: a == ("fianco", None if p[1] == "no" else pers(chi, p[1]))
    elif p[0] == "attacca":
        ok = lambda a: a[0] == "attack" and a[1] == pers(chi, p[1])
    elif p[0] == "gemme":
        ok = lambda a: a == ("gems", int(p[1]))
    elif p[0] == "opponi":
        ok = lambda a: a == (("no_oppose",) if p[1] == "no" else ("oppose", pers(chi, p[1])))
    elif p[0] == "para":
        ok = lambda a: a[0] == "parry" and a[1] == int(p[1]) and (a[2][0] if a[2] else None) == dopo("con") \
            and (a[2][2] if a[2] and len(a[2]) > 2 else None) == dopo("paga")
    elif p[0] == "spezza":
        su = dopo("su")
        ok = lambda a: a[0] == "spezza" and a[1] == p[1] and (su is None or a[2] in (pers(1 - chi, su), pers(chi, su)))
    elif p[0] == "rimargina":
        ok = lambda a: a[0] == "rim" and a[1] == p[1]
    else:
        raise ValueError(f"mossa sconosciuta nel copione: {testo}")
    a = next((a for a in s.legal_actions() if ok(a)), None)
    if a is None:
        raise ValueError(f"il copione della partita guidata non torna al round {s.round}: «{testo}»")
    return a


class Posto:
    def __init__(self, nome, ia=False):
        self.nome = nome
        self.token = secrets.token_urlsafe(16)
        self.ia = ia
        self.leader = None
        self.carte = None
        self.pronto = False
        self.draft = None
        self.mazzo = None           # nome del mazzo pronto scelto (per il diario)
        self.questionario = set()   # partite (n_partita) a cui ha già risposto
        self.uscito = False         # se n'è andato: il posto si libera alla prossima preparazione
        self.rivincita = False      # a partita finita ha chiesto la rivincita
        self.visto = time.time()    # ultima volta che il suo client si è fatto vivo
        self.altrove = None         # da quando il suo client dice di essere in secondo piano

    @property
    def pazienza(self):
        """Secondi di silenzio dopo i quali l'altro può chiudere: chi ha solo cambiato app ne ha di più."""
        return SPARITO_ALTROVE if self.altrove else SPARITO


class Stanza:
    def __init__(self, modalita, nome, contro_ia=False, livello=None, mazzo_ia=None):
        if livello not in (None, *avversario.LIVELLI):
            raise ValueError("livello sconosciuto")
        if mazzo_ia and mazzo_ia not in [m["nome"] for m in dati().riferimento]:
            raise ValueError("mazzo sconosciuto")
        if modalita not in ("costruito", "pronti", "draft", "guidata"):
            raise ValueError("modalità sconosciuta")
        dati()
        self.codice = None
        self.modalita = modalita
        self.lock = threading.RLock()
        self.rng = random.Random(secrets.randbits(64))
        self.posti = [Posto(nome)]
        self.partita = None
        self.agente = None
        self.n_partita = 0
        self.libera = False                 # partita guidata: il giocatore è uscito dalla guida
        self.livello = "normale"            # quanto è forte il computer (avversario.LIVELLI)
        self.mazzo_ia = None                # mazzo scelto per il computer; None = a caso
        self.rev = 0                        # cresce a ogni modifica: dice quale di due salvataggi è più recente
        self.attese = set()                 # dopo una ripresa: chi non ha ancora restituito la sua busta
        self.ripresa = float("inf")         # il rev della busta da cui si è ripreso; mai ripresa = nessuna busta vale di più
        self.ultimo = time.time()
        self.livello, self.mazzo_ia, self.cambia_ia = livello or "normale", mazzo_ia, False
        if contro_ia:
            ia = Posto("IA", ia=True)
            self.posti.append(ia)
        elif modalita == "guidata":
            raise ValueError("la partita guidata si gioca contro il computer")
        self._prepara()

    # preparation -------------------------------------------------------
    def _prepara(self):
        for p in self.posti:
            p.pronto = False
            if self.modalita == "draft":
                p.draft = Draft(self.rng.randrange(1 << 48))
                p.leader, p.carte = None, None
            if p.ia:
                self._prepara_ia(p)
            if self.modalita == "guidata":
                m = self._mazzo_guida("avversario" if p.ia else "tu")
                p.leader, p.carte, p.mazzo, p.pronto = m["leader"], dict(m["carte"]), m["nome"], True
                if p.ia:
                    p.nome = LEADERS[p.leader].name.split(",")[0]
        if self.modalita == "guidata":
            self.inizia()

    @staticmethod
    def _mazzo_guida(chi):
        """Il mazzo della partita guidata; se il set non ce l'ha più, un mazzo iniziale."""
        rif = dati().riferimento
        return next((m for m in rif if m["nome"] == GUIDA[chi]["mazzo"]), rif[0])

    def _prepara_ia(self, p):
        if self.modalita == "draft":
            p.draft.auto()
            p.leader, p.carte = p.draft.leader, dict(p.draft.carte)
        else:
            iniziali = [m for m in dati().riferimento if m.get("gruppo") != "sfida"] or dati().riferimento
            umani = [x.leader for x in self.posti if not x.ia]
            altri = [m for m in iniziali if m["leader"] not in umani]   # niente Leader uguali
            tiene = self.mazzo_ia or (None if self.cambia_ia or not self.n_partita and any(m["nome"] == p.mazzo and m["leader"] in umani for m in iniziali) else p.mazzo)
            m = next((m for m in dati().riferimento if m["nome"] == tiene), None) or self.rng.choice(altri or iniziali)
            p.leader, p.carte, p.mazzo = m["leader"], dict(m["carte"]), m["nome"]
        p.nome = LEADERS[p.leader].name.split(",")[0]        # l'avversario del computer si presenta come il suo Leader
        p.pronto = True

    def esce(self, i):
        """Il giocatore lascia la stanza. In due: a partita in corso è una resa, altrimenti il suo posto si libera."""
        p = self.posti[i]
        self.registra_abbandono("uscito")
        if any(x.ia for x in self.posti):
            p.visto = 0
            return
        if self.partita and self.partita["s"] is None:      # non era ancora cominciata
            self.partita = None
            for x in self.posti:
                x.pronto = False
        if self.partita:
            self.resa(i)
            p.uscito = True
        else:
            del self.posti[i]

    def entra(self, nome):
        if any(p.uscito for p in self.posti):               # partita finita e uno se n'è andato: si ricomincia col nuovo
            self._nuova_preparazione()
        if len(self.posti) >= 2:
            raise ValueError("la stanza è piena")
        p = Posto(nome)
        if self.modalita == "draft":
            p.draft = Draft(self.rng.randrange(1 << 48))
        self.posti.append(p)
        return p

    def posto(self, token):
        for i, p in enumerate(self.posti):
            if p.token == token:
                return i, p
        raise PermissionError("giocatore sconosciuto in questa stanza")

    def imposta_mazzo(self, i, leader, carte):
        if self.partita:
            raise ValueError("partita in corso")
        if self.modalita != "costruito":
            raise ValueError("in questa modalità non si costruisce il mazzo")
        if not isinstance(carte or {}, dict):
            raise ValueError("mazzo illegale")
        carte = {cid: int(k) for cid, k in (carte or {}).items() if int(k) > 0}
        pr = dati().problemi(leader, carte)
        if pr:
            raise ValueError("mazzo illegale: " + "; ".join(pr))
        p = self.posti[i]
        p.leader, p.carte, p.pronto, p.mazzo = leader, carte, True, None
        self._forse_inizia()

    def scegli_pronto(self, i, nome):
        """Modalità "pronti": il mazzo è uno dei mazzi di riferimento, scelto per nome."""
        if self.partita:
            raise ValueError("partita in corso")
        if self.modalita not in ("pronti", "costruito"):
            raise ValueError("questa stanza non usa i mazzi pronti")
        m = next((m for m in dati().riferimento if m["nome"] == nome), None)
        if m is None:
            raise ValueError("mazzo sconosciuto")
        p = self.posti[i]
        p.leader, p.carte, p.pronto, p.mazzo = m["leader"], dict(m["carte"]), True, m["nome"]
        self._forse_inizia()

    def annulla_pronto(self, i):
        if not self.partita and self.modalita in ("costruito", "pronti"):
            self.posti[i].pronto = False

    def _di_draft(self):
        if self.modalita != "draft" or self.partita:
            raise ValueError("adesso non si sceglie nessuna carta")

    def draft_leader(self, i, lid):
        self._di_draft()
        self.posti[i].draft.scegli_leader(lid)

    def draft_scelta(self, i, cid):
        self._di_draft()
        p = self.posti[i]
        p.draft.scegli(cid)
        if p.draft.completo:
            p.leader, p.carte, p.pronto = p.draft.leader, dict(p.draft.carte), True
            self._forse_inizia()

    def _forse_inizia(self):
        if len(self.posti) == 2 and all(p.pronto for p in self.posti) and not self.partita:
            if self.modalita in ("costruito", "pronti"):
                for p in self.posti:
                    if p.ia:
                        self._prepara_ia(p)                  # adesso si sa quale Leader ha scelto il giocatore
            self.inizia()

    def inizia(self):
        """Sorteggio di G1, poi il mulligan (§4.4): le mani si mostrano e ognuno sceglie da 0 a 3 carte.
        La partita vera nasce con lo stesso seme, applicando le scelte dentro setup()."""
        guidata = self.modalita == "guidata"
        first = 0 if guidata else self.rng.randrange(2)     # chi è G1 si tira a sorte
        seats = [first, 1 - first]                          # seats[q] = indice del posto che gioca come q
        mazzi = [(self.posti[i].leader, [cid for cid, k in self.posti[i].carte.items() for _ in range(k)])
                 for i in seats]
        self._nuova_partita(seats, mazzi, GUIDA["seme"] if guidata else self.rng.randrange(1 << 30))
        self.n_partita += 1
        diario.scrivi("iniziata", **self._diario_base())
        for q in (G1, G2):
            if self.posti[seats[q]].ia:                     # l'IA rimette in fondo le carte di costo ≥5, come nel simulatore
                self.partita["mulligan"][q] = [] if guidata else [c for c in self.partita["mani"][q] if CARDS[c].cost >= 5][:dati().rules.mulligan_max]
        if guidata:                                         # le mani sono già scelte: niente mulligan
            self.partita["mulligan"] = [[], []]
        self._forse_parti()

    def _nuova_partita(self, seats, mazzi, seed):
        mani = [None, None]

        def guarda(s, q):
            mani[q] = list(s.p[q].hand)
        engine.new_game(mazzi[0][0], mazzi[0][1], mazzi[1][0], mazzi[1][1], rules=dati().rules, seed=seed,
                        mulligan=guarda)
        self.partita = {"s": None, "seats": seats, "versione": 0, "mazzi": mazzi, "seed": seed, "mani": mani,
                        "mulligan": [None, None], "mosse": [], "attesa": None, "storia": [], "inizio": time.time(), "registrata": False,
                        "fot": {i: deque(maxlen=FOTOGRAMMI_MAX) for i in range(2)}, "fot_n": 0, "log_visto": 0}
        if any(p.ia for p in self.posti):
            self.agente = avversario.Avversario(self.livello, seed=self.rng.randrange(1 << 30))

    def q_di(self, i):
        return self.partita["seats"].index(i)

    def mulligan(self, i, carte):
        m = self.partita
        if not m or m["s"] is not None:
            raise ValueError("il mulligan si fa solo prima della partita")
        q = self.q_di(i)
        if m["mulligan"][q] is not None:
            raise ValueError("hai già fatto il mulligan")
        carte = list(carte or [])
        if len(carte) > dati().rules.mulligan_max:
            raise ValueError(f"al massimo {dati().rules.mulligan_max} carte")
        resto = list(m["mani"][q])
        for c in carte:
            if c not in resto:
                raise ValueError(f"{c} non è nella tua mano")
            resto.remove(c)
        m["mulligan"][q] = carte
        m["versione"] += 1
        self._forse_parti()

    def _forse_parti(self, gioca_ia=True):
        m = self.partita
        if any(x is None for x in m["mulligan"]):
            return
        scelte = m["mulligan"]

        def applica(s, q):                                  # §4.4: in fondo al mazzo, poi si pesca dalla cima
            pl = s.p[q]
            for c in scelte[q]:
                pl.hand.remove(c)
                pl.deck.insert(0, c)
            s.draw(q, len(scelte[q]))
        mz = m["mazzi"]
        m["s"] = engine.new_game(mz[0][0], mz[0][1], mz[1][0], mz[1][1], rules=dati().rules, seed=m["seed"],
                                 log=True, mulligan=applica)
        if self.modalita == "guidata":
            for q in (G1, G2):
                prepara_guida(m["s"].p[q], GUIDA["avversario" if self._seat_ia(q) else "tu"])
        for q in (G1, G2):
            if scelte[q]:
                m["s"].say(f"  P{q+1} fa il mulligan di {len(scelte[q])} carte")
        m["versione"] += 1
        self._scatta()
        if gioca_ia:
            self._turni_ia()

    def _scatta(self, su=None):
        """Un fotogramma per ogni passo della partita e per ogni giocatore umano: il client li mostra uno alla
        volta, così le mosse dell'IA (che il server gioca tutte insieme) e quelle dell'amico si vedono in ordine.
        È la vista di quel giocatore, senza azioni e registro, più gli eventi nuovi dal fotogramma prima.
        su = (lato, uid) su cui agisce la carta appena giocata, se ne ha scelto uno."""
        m = self.partita
        s = m["s"]
        if s is None:
            return
        m["fot_n"] += 1
        da = min(m["log_visto"], len(s.log))
        for i, p in enumerate(self.posti):
            if not p.ia:
                v = vista_partita(self, i, leggera=True)
                v["n"] = m["fot_n"]
                if su:
                    v["su"] = {"lato": "io" if su[0] == self.q_di(i) else "avv", "uid": su[1]}
                v["eventi"] = eventi(s.log, self.q_di(i), da)
                m["fot"][i].append(v)
        m["log_visto"] = len(s.log)

    def passo_guida(self):
        """La riga del copione da giocare adesso, o None: partita libera, copione finito o giocatore uscito dalla guida."""
        m = self.partita
        if self.modalita != "guidata" or self.libera or not m or m["s"] is None or m["s"].over or m["attesa"]:
            return None
        k = len(m["mosse"])
        if k >= len(GUIDA["copione"]) and "libero" in GUIDA["copione"][-1].values():
            return {"io": "libero", "avv": "libero"}        # l'ultima riga vale fino alla fine della partita
        return GUIDA["copione"][k] if k < len(GUIDA["copione"]) else None

    def lascia_guida(self):
        """Da qui in poi si gioca liberamente contro l'IA."""
        self.libera = True
        if self.partita and self.partita["s"] is not None:
            self.partita["versione"] += 1
            if not self.partita["attesa"]:
                self._turni_ia()

    def _seat_ia(self, q):
        return self.posti[self.partita["seats"][q]].ia

    def azione(self, i, versione, indice):
        m = self.partita
        if not m or m["s"] is None:
            raise ValueError("nessuna partita in corso")
        if versione != m["versione"]:
            raise ValueError("stato cambiato, aggiorna")
        s = m["s"]
        if s.over or m["attesa"] or s.decider() != self.q_di(i):
            raise ValueError("non è il tuo turno di decidere")
        acts = s.legal_actions()
        if not 0 <= indice < len(acts):
            raise ValueError("azione non valida")
        g = self.passo_guida()
        if g and acts[indice] not in (mosse_libere(s) if g["io"] == "libero" else [mossa_guida(s, g["io"])]):
            raise ValueError("adesso segui la guida, oppure scegli «Gioca senza guida»")
        q = self.q_di(i)
        m["potevi"] = difesa_mancata(s, q, acts, acts[indice])
        # si torna indietro solo sulle proprie scelte fatte dopo l'ultima scelta dell'avversario
        m["storia"] = [h for h in m["storia"] if h["i"] == i][-STORIA_MAX + 1:]
        if len(acts) > 1:                       # una mossa obbligata non è una scelta su cui ripensarci
            m["storia"].append({"i": i, "s": istantanea(s), "segreti": segreti(s, q), "mosse": len(m["mosse"])})
        m["attesa"] = {"act": acts[indice], "scelte": [], "domanda": None}
        if self._esegui():
            self._turni_ia()

    def annullabile(self, i):
        """Si può tornare a prima dell'ultima scelta di i finché tocca ancora a lui decidere, l'avversario, umano o
        computer, non ha scelto nulla e non si è scoperta nessuna carta nascosta (pescate, Vite girate, carte dalla mano
        dell'avversario): tornare indietro non deve far vedere niente di nuovo."""
        m = self.partita
        if self.passo_guida():
            return False
        if not m or m["s"] is None or m["s"].over or not m["storia"] or m["storia"][-1]["i"] != i:
            return False
        att = m["attesa"]
        if (att["domanda"]["q"] if att and att["domanda"] else m["s"].decider()) != self.q_di(i):
            return False                        # sta già decidendo l'altro: il tavolo non gli cambia sotto gli occhi
        return segreti(m["s"], self.q_di(i)) == m["storia"][-1]["segreti"]

    def annulla(self, i):
        m = self.partita
        if not self.annullabile(i):
            raise ValueError("non puoi più tornare indietro su questa scelta")
        h = m["storia"].pop()
        m["s"] = h["s"]
        del m["mosse"][h["mosse"]:]
        m["attesa"] = None
        m["s"].say(f"  P{self.q_di(i) + 1} torna indietro sull'ultima scelta")
        m["versione"] += 1
        m["log_visto"] = len(m["s"].log)
        self._scatta()

    def bersaglio(self, i, versione, uid):
        """Risposta alla domanda aperta da un trigger con più bersagli possibili."""
        m = self.partita
        if not m or not m["attesa"] or not m["attesa"]["domanda"]:
            raise ValueError("nessun bersaglio da scegliere")
        if versione != m["versione"]:
            raise ValueError("stato cambiato, aggiorna")
        d = m["attesa"]["domanda"]
        if self.q_di(i) != d["q"]:
            raise ValueError("il bersaglio lo sceglie l'avversario")
        if uid not in d["cands"]:
            raise ValueError("bersaglio non valido")
        m["storia"] = [h for h in m["storia"] if h["i"] == i]
        m["attesa"]["scelte"].append(uid)
        m["attesa"]["domanda"] = None
        if self._esegui():
            self._turni_ia()

    def _esegui(self):
        """Esegue l'azione in attesa. Ogni trigger con più bersagli possibili diventa una domanda al
        giocatore che lo controlla (o la scelta del motore per l'IA): l'azione si prova su un clone
        finché tutte le scelte sono note, poi si esegue sulla partita vera. False = serve una risposta."""
        m = self.partita
        s, att = m["s"], m["attesa"]
        while True:
            extra, need = prova(s, att["act"], att["scelte"])
            att["scelte"] += extra
            if not need:
                break
            if self._seat_ia(need["q"]):
                att["scelte"].append(need["default"])
                continue
            att["domanda"] = need
            m["versione"] += 1
            self._scatta()
            return False
        act, su = att["act"], None
        if act[0] in ("play", "eco", "spezza") and act[2] is not None:
            spec, t = engine.split_target(act[1], act[2]) if act[0] != "spezza" else (CARDS[act[1]].spezza, act[2])
            sel, q = spec.get("target") or {}, s.decider()
            su = (q if sel.get("side", "own") == "own" else 1 - q, t) if t is not None else None
        m["mosse"].append([att["act"], list(att["scelte"])])
        self._a_catena(s, lambda: esegui_con_scelte(s, att["act"], att["scelte"]))
        m["attesa"] = None
        m["versione"] += 1
        self._scatta(su)
        return True

    def _a_catena(self, s, fai):
        """Esegue fai() fotografando la partita a ogni anello di una combo (la carta Attizzata, poi la giocata, poi
        ogni Risonanza): il client li mostra uno alla volta invece che tutti insieme."""
        def dici(msg):
            if ANELLO.search(msg) and len(s.log) > self.partita["log_visto"]:
                try:
                    self._scatta()
                except Exception:                           # è solo un'immagine intermedia: la mossa va avanti comunque
                    pass
            engine.GameState.say(s, msg)
        if s.log is not None:
            s.say = dici
        try:
            fai()
        finally:
            s.__dict__.pop("say", None)

    def _turni_ia(self):
        m = self.partita
        s = m["s"]
        for _ in range(2000):
            if s.over or m["attesa"]:
                return
            q = s.decider()
            if not self._seat_ia(q):
                return
            g = self.passo_guida()
            m["attesa"] = {"act": mossa_guida(s, g["avv"]) if g else self.agente.act(s), "scelte": [], "domanda": None}
            m["storia"] = []                    # come con un amico: dopo una sua scelta non si torna indietro
            if not self._esegui():
                return

    # diario delle partite ------------------------------------------------
    def _diario_base(self):
        seats = self.partita["seats"]
        return {"stanza": self.codice, "partita": self.n_partita, "modalita": self.modalita,
                "versione": VERSIONE["versione"], "contro_ia": any(p.ia for p in self.posti),
                "leader": [self.posti[seats[q]].leader for q in (G1, G2)],
                "mazzi": [self.posti[seats[q]].mazzo or self.modalita for q in (G1, G2)],
                "ia": [self.posti[seats[q]].ia for q in (G1, G2)]}

    def _durata_min(self):
        return round((time.time() - self.partita.get("inizio", time.time())) / 60, 1)

    def registra_fine(self):
        """Una volta per partita, quando la partita risulta finita (colpo finale, Crepuscolo, resa…)."""
        m = self.partita
        if not m or m["s"] is None or not m["s"].over or m.get("registrata"):
            return
        m["registrata"] = True
        s = m["s"]
        diario.scrivi("conclusa", **self._diario_base(), vincitore=None if s.winner is None else ("G1" if s.winner == G1 else "G2"),
                      vince_ia=s.winner is not None and self._seat_ia(s.winner), motivo=s.end_reason,
                      round=s.round, durata_min=self._durata_min())

    def registra_abbandono(self, perche):
        m = self.partita
        if not m or m.get("registrata") or (m["s"] is not None and m["s"].over):
            return
        m["registrata"] = True
        diario.scrivi("abbandonata", **self._diario_base(), perche=perche,
                      round=m["s"].round if m["s"] is not None else 0, durata_min=self._durata_min())

    def questionario(self, i, risposte):
        """Le 3 domande di fine partita (più un commento libero), una volta per giocatore e partita."""
        m = self.partita
        if not m or m["s"] is None or not m["s"].over:
            raise ValueError("il questionario si compila a fine partita")
        p = self.posti[i]
        if self.n_partita in p.questionario:
            raise ValueError("hai già risposto per questa partita")
        rec = {}
        for k, ammessi in diario.DOMANDE.items():
            v = risposte.get(k)
            if v is not None and str(v) not in ammessi:
                raise ValueError(f"risposta non valida per {k}")
            rec[k] = None if v is None else str(v)
        rec["commento"] = str(risposte.get("commento") or "")[:500]
        p.questionario.add(self.n_partita)
        q = self.q_di(i)
        diario.scrivi("questionario", stanza=self.codice, partita=self.n_partita, versione=VERSIONE["versione"],
                      leader=p.leader, mazzo=p.mazzo, ha_vinto=m["s"].winner == q, contro_ia=any(x.ia for x in self.posti), **rec)

    def abbandono(self, i):
        """L'altro giocatore non dà notizie da troppo: chi è rimasto può chiudere e vincere."""
        altro = next((k for k, p in enumerate(self.posti) if k != i and not p.ia), None)
        if altro is None or time.time() - self.posti[altro].visto < self.posti[altro].pazienza:
            raise ValueError("l'altro giocatore è ancora collegato")
        if self.partita and self.partita["s"] is None:      # sparito prima di cominciare: il posto si libera
            self.partita = None
            del self.posti[altro]
            for p in self.posti:
                p.pronto = False
            return
        self.resa(altro, "abbandono")

    def resa(self, i, motivo="resa"):
        m = self.partita
        if m and m["s"] is not None and not m["s"].over:
            m["s"].lose(self.q_di(i), motivo)
            m["mosse"].append([motivo, self.q_di(i)])
            m["attesa"] = None
            m["versione"] += 1
            self._scatta()

    def rivincita(self, i, altro_avversario=False):
        """In due serve il sì di entrambi: chi sta ancora guardando la fine non viene portato via.
        Il computer si ripresenta con lo stesso mazzo, se non se ne chiede un altro."""
        self.cambia_ia = altro_avversario
        if self.partita is None:                            # l'altro l'ha già chiesta: si sta preparando
            return
        if self.partita and (self.partita["s"] is None or not self.partita["s"].over):
            raise ValueError("la partita non è finita")
        self.posti[i].rivincita = True
        if all(p.rivincita or p.ia or p.uscito for p in self.posti):
            self._nuova_preparazione()

    def _nuova_preparazione(self):
        self.registra_fine()
        self.partita, self.libera = None, False
        self.posti = [p for p in self.posti if not p.uscito]
        for p in self.posti:
            p.rivincita = False
        self._prepara()

    # ripresa dopo un riavvio --------------------------------------------
    def salva(self):
        """Tutto ciò che serve a rifare la stanza, in JSON (vedi salvataggio.py)."""
        m = self.partita
        out = {"codice": self.codice, "modalita": self.modalita, "n_partita": self.n_partita, "libera": self.libera, "rev": self.rev,
               "livello": self.livello, "mazzo_ia": self.mazzo_ia, "cambia_ia": self.cambia_ia,
               "posti": [{"nome": p.nome, "token": p.token, "ia": p.ia, "leader": p.leader, "carte": p.carte,
                          "pronto": p.pronto, "mazzo": p.mazzo, "uscito": p.uscito, "rivincita": p.rivincita, "questionario": sorted(p.questionario),
                          "draft": p.draft and [p.draft.seme, p.draft.passi]} for p in self.posti]}
        if m:
            out["partita"] = {"seats": m["seats"], "mazzi": m["mazzi"], "seed": m["seed"], "mulligan": m["mulligan"],
                              "mosse": m["mosse"], "versione": m["versione"], "fot_n": m["fot_n"],
                              "inizio": int(m["inizio"]), "registrata": m["registrata"], "gioco": VERSIONE["versione"]}
        return out

    @classmethod
    def riprendi(cls, d):
        """La stanza salvata, rigiocando le mosse. ValueError se con le regole di adesso non torna."""
        dati()
        st = cls.__new__(cls)
        st.codice, st.modalita, st.n_partita = d["codice"], d["modalita"], d["n_partita"]
        st.lock, st.rng, st.ultimo = threading.RLock(), random.Random(secrets.randbits(64)), time.time()
        st.libera = d.get("libera", False)
        st.livello, st.mazzo_ia = d.get("livello", "normale"), d.get("mazzo_ia")
        st.cambia_ia = d.get("cambia_ia", False)
        st.partita = st.agente = None
        st.rev = st.ripresa = d.get("rev", 0)
        st.attese = {x["token"] for x in d["posti"] if not x["ia"] and not x.get("uscito")}
        st.posti = []
        for x in d["posti"]:
            p = Posto(x["nome"], x["ia"])
            p.token, p.leader, p.carte, p.pronto, p.mazzo = x["token"], x["leader"], x["carte"], x["pronto"], x["mazzo"]
            p.questionario = set(x["questionario"])
            p.uscito, p.rivincita = x.get("uscito", False), x.get("rivincita", False)
            if x["draft"] and not d.get("partita"):          # a partita iniziata contano i mazzi, non le scelte
                p.draft = Draft(x["draft"][0])
                for k, c in enumerate(x["draft"][1]):
                    (p.draft.scegli if k else p.draft.scegli_leader)(c)
            st.posti.append(p)
        g = d.get("partita")
        if not g:
            return st
        aggiornato = ValueError("il gioco è stato aggiornato e questa partita non può continuare")
        if g.get("gioco") != VERSIONE["versione"]:              # le stesse mosse con altre regole darebbero un'altra partita
            raise aggiornato
        try:
            st._nuova_partita(g["seats"], [(l, c) for l, c in g["mazzi"]], g["seed"])
            m = st.partita
            m["mulligan"] = g["mulligan"]
            st._forse_parti(gioca_ia=False)
            umani = sum(not p.ia for p in st.posti)
            for k, (act, scelte) in enumerate(g["mosse"]):
                if act in ("resa", "abbandono"):
                    m["s"].lose(scelte, act)
                    continue
                act, legali = _tupla(act), m["s"].legal_actions()
                if act not in legali:
                    raise aggiornato
                q = m["s"].decider()
                if not st._seat_ia(q) and k >= len(g["mosse"]) - 60:     # per poter ancora tornare indietro
                    i = g["seats"][q]
                    m["storia"] = [h for h in m["storia"] if h["i"] == i][-STORIA_MAX + 1:]
                    if len(legali) > 1:
                        m["storia"].append({"i": i, "s": istantanea(m["s"]), "segreti": segreti(m["s"], q), "mosse": k})
                esegui_con_scelte(m["s"], act, scelte)
                if scelte and umani > 1:                    # forse ha risposto anche l'altro: non si torna indietro
                    m["storia"] = []
        except ValueError:
            raise
        except Exception:
            raise aggiornato from None
        m["mosse"] = [[_tupla(a), s] for a, s in g["mosse"]]
        m["versione"], m["fot_n"], m["inizio"], m["registrata"] = g["versione"] + 1, g["fot_n"], g["inizio"], g["registrata"]
        if m["s"] is not None:
            m["log_visto"] = len(m["s"].log)
            for f in m["fot"].values():
                f.clear()
            st._scatta()
            st._turni_ia()
        return st

    # views -------------------------------------------------------------
    def vista(self, i, visto=None, salvato=None, nascosto=False):
        """visto = numero dell'ultimo fotogramma già mostrato dal client: la risposta porta i successivi.
        nascosto = il client è in secondo piano (altra scheda, altra app, telefono bloccato)."""
        self.ultimo = time.time()
        me = self.posti[i]
        me.visto = self.ultimo
        me.altrove = (me.altrove or self.ultimo) if nascosto else None
        out = {"codice": self.codice, "modalita": self.modalita, "io": i,
               "giocatori": [{"nome": p.nome, "ia": p.ia, "pronto": p.pronto, "uscito": p.uscito, "rivincita": p.rivincita,
                              "scelte": p.draft.scelte if p.draft else None,
                              "altrove": not p.ia and p is not me and p.altrove is not None and self.ultimo - p.altrove > ALTROVE,
                              "assente": not p.ia and p is not me and self.ultimo - p.visto > ASSENTE,
                              "sparito": not p.ia and p is not me and self.ultimo - p.visto > p.pazienza}
                             for p in self.posti],
               "fase": "partita" if self.partita else "preparazione", "n_partita": self.n_partita, "livello": self.livello}
        if self.partita:
            self.registra_fine()
        if me.token in self.attese:
            out["serve_busta"] = True
        d = self.salva()
        im = salvataggio.impronta(d)
        if salvato is not None and salvato != im:
            out["salvataggio"] = {"impronta": im, "busta": salvataggio.chiudi(d)}
        if me.draft and not self.partita:
            out["draft"] = me.draft.vista()
        if not self.partita and self.modalita in ("costruito", "pronti") and me.carte:
            out["mio_mazzo"] = {"leader": me.leader, "carte": me.carte}
        if self.partita:
            out["partita"] = vista_partita(self, i)
            if "fine" in out["partita"]:
                out["partita"]["fine"]["questionario"] = not me.ia and self.n_partita not in me.questionario
            out["partita"]["n"] = self.partita["fot_n"]
            if visto is not None:
                out["fotogrammi"] = [f for f in self.partita["fot"][i] if f["n"] > visto]
        return out


def _tupla(x):
    """Un'azione del motore letta da JSON: le liste tornano tuple."""
    return tuple(_tupla(y) for y in x) if isinstance(x, list) else x


def _nomi(stanza):
    seats = stanza.partita["seats"]
    return [stanza.posti[seats[q]].nome for q in (G1, G2)]


def vista_partita(stanza, i, leggera=False):
    m = stanza.partita
    s = m["s"]
    q = stanza.q_di(i)
    nomi = _nomi(stanza)
    if s is None:
        return {"versione": m["versione"], "sei": "G1" if q == G1 else "G2", "nomi": {"io": nomi[q], "avversario": nomi[1 - q]},
                "mulligan": {"gemme_g2": gemme_secondo(dati().rules), "mano": m["mani"][q], "max": dati().rules.mulligan_max, "fatto": m["mulligan"][q] is not None,
                             "avversario_fatto": m["mulligan"][1 - q] is not None,
                             "leader": m["mazzi"][q][0], "leader_avv": m["mazzi"][1 - q][0]}}
    domanda = m["attesa"]["domanda"] if m["attesa"] else None
    dec = domanda["q"] if domanda else s.decider()
    out = {
        "versione": m["versione"], "round": s.round, "fase": s.phase, "fase_testo": FASI.get(s.phase, s.phase),
        "sei": "G1" if q == G1 else "G2", "attivo_sei_tu": s.active == q, "tocca_a_te": dec == q,
        "decide": nomi[dec] if dec is not None else None,
        "io": vista_giocatore(s, q, True), "avversario": vista_giocatore(s, 1 - q, False),
        "nomi": {"io": nomi[q], "avversario": nomi[1 - q]},
        "combattimento": vista_scontro(s, q), "azioni": [], "in_gioco": s.pending[0] if s.phase == "brucia" and s.pending and dec == q else None,
        "regole": {"saldo": s.saldo_cap(), "crepuscolo": s.r.crepuscolo_round, "round_max": s.r.max_rounds,
                   "corde_a_1": s.r.corde_one_life_round, "marea": s.r.marea_round, "forza_gemma": gemma_attacco(s),
                   "parata": s.parata_per_gemma(1 - s.active), "fianco": getattr(s.r, "fianco", False), "reliquie": s.r.max_relics, "mano": s.r.hand_limit, "scia": max(1, s.r.scia_profondita), "richiamo_mano": s.r.richiamo_pesca_mano if s.r.richiamo_pesca else None, "attizzi": s.can_attizzare(s.active), "eco": bool(s.r.eco_costo) and not s.eco_usato},
        "puoi_annullare": False if leggera else stanza.annullabile(i),
    }
    if not leggera:
        out["log"] = cronaca(s.log, nomi, q)
    if s.over:
        out["fine"] = {"vincitore": None if s.winner is None else nomi[s.winner],
                       "hai_vinto": s.winner == q, "motivo": f"resa di {nomi[1 - s.winner]}" if s.end_reason == "resa" and s.winner is not None else FINE.get(s.end_reason, s.end_reason),
                       "causa": s.end_reason}
        if not leggera:
            out["fine"]["numeri"] = numeri_partita(s.log, q)
            if s.end_reason == "colpo_finale":
                out["fine"]["colpo"] = colpo_finale(s.log)
                if m.get("potevi") and s.winner != q:
                    out["fine"]["potevi"] = m["potevi"]
    elif domanda:
        side = domanda["side"]
        out["bersaglio"] = {"tuo": dec == q, "tipo": domanda.get("tipo", "bersaglio")}
        if dec == q:                            # le scelte possibili possono essere carte in mano: all'altro non si mandano
            out["bersaglio"] |= {"testo": domanda["testo"], "fonte": domanda["fonte"],
                                 "cands": [{"lato": "io" if side == q else "avv", "uid": u} for u in domanda["cands"]]}
            if domanda.get("tipo") in ("recupero", "cicatrice", "scarto"):
                out["bersaglio"]["carte"] = list(domanda["cands"])
    elif dec == q and not leggera:
        out["azioni"] = [{"i": k, **etichetta(s, q, a)} for k, a in enumerate(s.legal_actions())]
        if s.phase == "main":
            out["risuonano"] = risuonano(s, q)
        elif any(a[0] == "parry" and a[2] and a[2][1] != "relic" for a in s.legal_actions()):
            out["accendono"] = accendono(s, q)
        g = stanza.passo_guida()
        if g:                                   # partita guidata: le altre mosse si vedono ma non si possono fare
            giusta = s.legal_actions().index(mossa_guida(s, g["io"]))
            libere = mosse_libere(s) if g["io"] == "libero" else None
            for a, act in zip(out["azioni"], s.legal_actions()):
                a["bloccata"] = act not in libere if libere else a["i"] != giusta
            fatte = GUIDA["copione"][:len(m["mosse"])]
            out["guida"] = {"passo": len(m["mosse"]), "lezioni": g.get("lezioni", []), "mossa": giusta, "libero": libere is not None,
                            "prima": sum(len(x.get("lezioni", [])) for x in fatte),
                            "totale": sum(len(x.get("lezioni", [])) for x in GUIDA["copione"])}
    return out


STORIA_MAX = 30
ASSENTE = 12                 # secondi senza notizie da un giocatore prima di dirlo all'altro
ALTROVE = 8                  # secondi in secondo piano prima di dirlo all'altro
SPARITO = 120                # secondi senza notizie dopo i quali l'altro può chiudere la partita vincendo
SPARITO_ALTROVE = 420        # lo stesso, se prima di tacere ha detto di essere passato a un'altra app
FOTOGRAMMI_MAX = 120


def istantanea(s):
    """Copia completa della partita (registro e statistiche compresi); le regole restano condivise."""
    return copy.deepcopy(s, {id(s.r): s.r})


def gemme_secondo(r):
    """I round in cui chi gioca per secondo prende una gemma in più, secondo le regole."""
    extra = set(r.scintilla_extra_rounds) | ({1} if r.scintilla_g2_gems else set()) | ({r.scintilla_extra_round} if r.scintilla_extra_gems else set())
    return sorted(extra)


def segreti(s, q):
    """Ciò che, se cambia, ha mostrato a q qualcosa di nascosto: carte pescate, Vite girate,
    carte uscite dalla mano dell'avversario."""
    return (tuple(len(p.deck) for p in s.p), tuple(len(p.life) for p in s.p), tuple(s.p[1 - q].hand))


def carte_di_troppo(s, act):
    """Quante carte scarta chi finisce il turno con la mano oltre il limite (§6.4 d)."""
    return max(0, len(s.p[s.active].hand) - s.r.hand_limit) if act[0] == "end" else 0


def scarto_predefinito(s):
    """La carta che scarterebbe il motore: la più cara, a parità l'ultima."""
    return max(enumerate(s.p[s.active].hand), key=lambda x: (CARDS[x[1]].cost, x[0]))[1]


def scarta(s, cid):
    """Il motore scarta da solo e in silenzio: qui la carta è scelta (dal giocatore, se può) e resta nel registro."""
    pl = s.p[s.active]
    pl.hand.remove(cid)
    pl.discard.append(cid)
    if s.log is not None:
        s.log.append(f"  P{s.active + 1} scarta {CARDS[cid].name}: ha più di {s.r.hand_limit} carte in mano")


def _conto_a_parole(s, act):
    """Da dove vengono i due numeri dello scontro che sta per risolversi, per il registro."""
    cb = s.combat
    if cb.a is None:
        return None
    prima = cb.d, cb.react
    cb.d, cb.react = act[1], act[2]
    try:
        c = conto_scontro(s, cb, cb.a, act[1])
    finally:
        cb.d, cb.react = prima
    if not c:
        return None

    def parti(xs):
        t = ", ".join(x["t"] if x["v"] is None else f"{x['v']:+} {x['t']}" for x in xs)
        for prima, dopo in ((r"\b1 gemme", "1 gemma"), (r"(\d+ gemm[ae]) di Brace", r"da \1"), (" stampata", ""), (r"(Tempra) del Leader", r"\1")):
            t = re.sub(prima, dopo, t)
        return t.lstrip("+").replace("-", "−")
    return f"{c['fa']} = {parti(c['att'])}; {c['db']} = {parti(c['dif'])}"


def passo(s, act):
    """s.step(act). Se un attacco va a segno sul Leader e non toglie Vite, il motore lo tace: l'app
    aggiunge al registro una riga che dice perché (Saldo raggiunto, §9.3, o 0 Vite con una Cicatrice
    fresca, §9.2 e §9.5), così al tavolo si capisce che è la regola e non un errore."""
    pre = [(len(p.life), p.fresh()) for p in s.p]
    cap, k = s.saldo_cap(), len(s.log)
    conto = _conto_a_parole(s, act) if act[0] == "parry" else None
    for _ in range(carte_di_troppo(s, act)):
        scarta(s, scarto_predefinito(s))
    base = s.fire

    def fire(q, abilities, event, ctx, src=None, once=None):
        """Il motore tace la Stirpe: se un suo effetto ha cambiato qualcosa, il registro la nomina prima dell'effetto."""
        mu = s.unit(q, ctx.get("self")) if isinstance(ctx.get("self"), int) else None
        cid = src if src in CARDS else mu.cid if mu else None
        accesa = event != "on_own_play" and cid and any(        # la Risonanza ha già la sua riga
            ab.get("trigger") == event and any(c.get("stirpe") or c.get("stirpe_turno") for c in ab.get("if") or []) and s.cond_ok(q, ab["if"], ctx)
            for ab in abilities)
        prima, n0 = accesa and _impronta(s), len(s.log)
        base(q, abilities, event, ctx, src, once)
        if accesa and _impronta(s) != prima:
            s.log.insert(n0, f"    P{q + 1}: {CARDS[cid].name} attiva la Stirpe")
    s.fire = fire
    richiamo, giocate, pescate, base_draw = s.richiamo_usato, s.giocate_turno, [], s.draw

    def draw(q, n=1):
        """La pesca del Richiamo arriva prima che la giocata sia contata: così si distingue da quelle delle carte."""
        if s.richiamo_usato and not richiamo and s.giocate_turno == giocate:
            pescate.append(n)
        return base_draw(q, n)
    s.draw = draw
    try:
        s.step(act)
    finally:
        del s.fire, s.draw
    log = s.log
    if s.richiamo_usato and not richiamo:                   # il motore tace lo sconto: lo dice la riga dopo la giocata
        n = next((n for n in range(k, len(log)) if EVENTI_RX["gioca"].search(log[n])), None)
        if n is not None:
            log.insert(n + 1, f"    Richiamo: {log[n].split()[0]} paga 1 gemma in meno" + (" e pesca 1 carta" if pescate else ""))
    if conto:
        n = next((n for n in range(k, len(log)) if EVENTI_RX["scontro"].search(log[n])), None)
        if n is not None:
            log.insert(n + 1, f"    conto: {conto}")
    if s.over:
        return
    for n in range(len(log) - 1, k - 1, -1):
        m = EVENTI_RX["scontro"].search(log[n])
        if not m or int(m["fa"]) < int(m["db"]):
            continue
        inizio = next(x for x in range(n - 1, -1, -1) if " attacca con" in log[x])
        if any(" oppone " in x or "(Caccia" in x for x in log[inizio:n]):
            continue
        att = int(log[inizio][3]) - 1
        d = 1 - att
        dopo = log[n + 1:]
        if any(x.startswith(f"    P{d + 1} perde 1 Vita") for x in dopo):
            continue
        vite, fresche = pre[d]
        if fresche >= cap:
            perche = f"Saldo raggiunto ({fresche} Cicatrici fresche in questo turno, il massimo è {cap})"
        elif vite == 0:
            perche = "è già a 0 Vite e ha una Cicatrice fresca, quindi niente colpo finale in questo turno"
        else:
            continue
        log.insert(n + 1, f"    P{d + 1} non perde Vite: {perche}")


SCELTE = ("trigger_target", "recover_choice", "scar_to_spend")       # le scelte che il motore lascia al giocatore


def candidati_recupero(s, q, flt):
    """Carte diverse degli Scarti di q che un recupero (R-026) può prendere: stessi filtri del motore,
    provati carta per carta."""
    pl = s.p[q]
    orig, out = pl.discard, []
    if "cost_le" in flt:                                    # il limite può dipendere dalla cima degli Scarti (Scia)
        flt = {**flt, "cost_le": s.num(flt["cost_le"], q)}
    try:
        for cid in dict.fromkeys(orig):
            pl.discard = [cid]
            if engine.GameState.recover_choice(s, q, flt) == cid:
                out.append(cid)
    finally:
        pl.discard = orig
    return out


def _legali_senza_scelte(s, attributi):
    """Il motore, prima di eseguire, controlla le azioni legali e può provare una scelta (recover_choice):
    quella prova non è una domanda al giocatore e non deve consumare le sue risposte."""
    def legali():
        messe = {k: s.__dict__.pop(k) for k in attributi if k in s.__dict__}
        try:
            return engine.GameState.legal_actions(s)
        finally:
            s.__dict__.update(messe)
    s.legal_actions = legali


def prova(s, act, scelte):
    """Esegue act su un clone di s con le scelte già note (in ordine di chiamata): bersagli dei trigger
    e carte da riprendere dagli Scarti. Ritorna (scelte forzate in più, domanda): le domande con un solo
    candidato si risolvono da sole; la domanda è la prima con più candidati ancora senza risposta."""
    c = s.clone()
    calls = [0]
    extra, need, fonti, eventi_ = [], [], [], []
    # la riga di un Fianco che non farebbe niente (Stancare o raddrizzare nel turno avversario) non chiede su chi
    senza_effetto = False
    if act[0] == "fianco" and act[1] is not None:
        q0 = s.decider()
        mirate = {x.get("op") for x in (CARDS[s.unit(q0, act[1]).cid].fianco or {}).get("do", ()) if x.get("target")}
        senza_effetto = q0 != s.active and mirate <= {"stanca", "raddrizza"} or dopo_fianco(s, q0, act[1])[0]
    base_fire = c.fire

    def fire(q, abilities, event, ctx, src=None, once=None):
        fonti.append(src or (c.unit(q, ctx.get("self")).cid if isinstance(ctx.get("self"), int) and c.unit(q, ctx.get("self")) else None))
        eventi_.append(event)
        try:
            return base_fire(q, abilities, event, ctx, src, once)
        finally:
            fonti.pop()
            eventi_.pop()

    def chiedi(q, cands, default, tipo, side):
        k = calls[0]
        calls[0] += 1
        if k < len(scelte):
            return scelte[k] if scelte[k] in cands else default
        if need:
            return default
        if len(cands) == 1 or senza_effetto and not fonti:
            extra.append(cands[0])
            return cands[0]
        fonte = fonti[-1] if fonti else (act[1] if act[0] in ("play", "eco", "rim", "spezza", "brucia", "attizza") else c.unit(q, act[1]).cid if act[0] == "fianco" and act[1] is not None and c.unit(q, act[1]) else act[2][0] if act[0] == "parry" and act[2] else None)
        testo = CARDS[fonte].text if fonte in CARDS else ""
        if act[0] in ("fianco", "brucia", "attizza") and len(fonti) == 0:     # della carta conta solo la riga che sta agendo
            testo = parte(testo, "Fianco" if act[0] == "fianco" else "Cenere") or testo
        if act[0] in ("play", "eco") and not fonti and isinstance(act[2], tuple) and act[2][1] < len(modi(testo)):
            testo = modi(testo)[act[2][1]]                  # di una carta con scelta conta solo la voce scelta
        if eventi_ and eventi_[-1] == "on_own_play" and fonte in CARDS:
            testo = "Risuona: " + (riga_eco(testo)[:1].lower() + riga_eco(testo)[1:]) if riga_eco(testo) else testo
        if fonte in LEADERS:
            testo = " ".join(ab.get("text", "") for ab in c.leader_abilities(q))
        need.append({"q": q, "side": side, "cands": list(cands), "default": default, "fonte": fonte,
                     "testo": testo, "tipo": tipo})
        return default

    def tt(q, sel, cands):
        return chiedi(q, cands, engine.GameState.trigger_target(c, q, sel, cands), "bersaglio",
                      q if sel.get("side", "own") == "own" else 1 - q)

    def rc(q, flt):
        cands = candidati_recupero(c, q, flt)
        return chiedi(q, cands, engine.GameState.recover_choice(c, q, flt), "recupero", q) if cands else None
    def sp(q):                                 # la Cicatrice che paga (§9.9) la sceglie il giocatore
        dritte = {sc[0]: sc for sc in reversed(c.p[q].scars) if not sc[1]}
        return dritte[chiedi(q, list(dritte), engine.GameState.scar_to_spend(c, q)[0], "cicatrice", q)]
    c.scar_to_spend = sp
    c.fire = fire
    c.trigger_target = tt
    c.recover_choice = rc
    _legali_senza_scelte(c, SCELTE)
    for _ in range(carte_di_troppo(c, act)):
        scarta(c, chiedi(c.active, list(dict.fromkeys(c.p[c.active].hand)), scarto_predefinito(c), "scarto", c.active))
    c.step(act)
    return extra, (need[0] if need else None)


def esegui_con_scelte(s, act, scelte):
    """Esegue act sulla partita vera con le scelte trovate da prova, nello stesso ordine."""
    scelte = list(scelte)
    for _ in range(carte_di_troppo(s, act)):
        scarta(s, scelte.pop(0) if scelte else scarto_predefinito(s))
    s.trigger_target = lambda q, sel, cands: (scelte.pop(0) if scelte else
                                              engine.GameState.trigger_target(s, q, sel, cands))

    def rc(q, flt):
        if not candidati_recupero(s, q, flt):
            return None
        return scelte.pop(0) if scelte else engine.GameState.recover_choice(s, q, flt)
    s.recover_choice = rc

    def sp(q):
        if not scelte:
            return engine.GameState.scar_to_spend(s, q)
        cid = scelte.pop(0)
        return next(sc for sc in s.p[q].scars if sc[0] == cid and not sc[1])
    s.scar_to_spend = sp
    _legali_senza_scelte(s, SCELTE)
    try:
        passo(s, act)
    finally:
        del s.trigger_target
        del s.recover_choice
        del s.scar_to_spend
        del s.legal_actions

EVENTI = [
    ("turno", re.compile(r"^--- Round (?P<round>\d+), P(?P<p>[12])")),
    ("gioca", re.compile(r"^  P(?P<p>[12]) gioca (?P<carta>.+)$")),
    ("eco", re.compile(r"^  P(?P<p>[12]) fa Eco: (?P<carta>.+) dagli Scarti$")),
    ("paga_cicatrice", re.compile(r"^ +P(?P<p>[12]) spende la Cicatrice (?P<carta>.+?)(?: per pagare 1 gemma)?$")),
    ("scarta", re.compile(r"^  P(?P<p>[12]) scarta (?P<carta>.+?): (?:ha più di|mano oltre)")),
    ("rimargina", re.compile(r"^  P(?P<p>[12]) Rimargina (?P<carta>.+)$")),
    ("abilita", re.compile(r"^  P(?P<p>[12]) usa ⟳")),
    ("attacco", re.compile(r"^  P(?P<p>[12]) attacca con")),
    ("attizza", re.compile(r"^  P(?P<p>[12]) brucia (?P<carta>.+?)(?P<sola> senza giocare altro)?$")),
    ("congeda", re.compile(r"^  P(?P<p>[12]) congeda (?P<carta>.+) per far posto$")),
    ("fianco", re.compile(r"^    P(?P<p>[12]): (?P<carta>.+) fa Fianco$")),
    ("stirpe", re.compile(r"^    P(?P<p>[12]): (?P<carta>.+) attiva la Stirpe$")),
    ("risuona", re.compile(r"^    (?:P(?P<p>[12]): )?(?P<carta>.+) risuona$")),
    ("oppone", re.compile(r"^    P(?P<p>[12]) oppone (?P<carta>.+)$")),
    ("scontro", re.compile(r"pugni: attaccante (?P<a>\d+), difensore (?P<d>\d+)(?: \+ (?P<carta>.+?))? -> (?P<fa>-?\d+) contro (?P<db>-?\d+)")),
    ("conto", re.compile(r"^    conto: (?P<conto>.+)$")),
    ("vita", re.compile(r"^    P(?P<p>[12]) perde 1 Vita")),
    ("sconfitta", re.compile(r"^    (?P<carta>.+?) di P(?P<p>[12]) è sconfitta")),
    ("risveglio", re.compile(r"^    P(?P<p>[12]): il Leader si Risveglia")),
    ("ignorata", re.compile(r"^    P(?P<p>[12]) non perde Vite: (?P<perche>.+)$")),
    ("rimbalzo", re.compile(r"^    (?P<carta>.+?) di P(?P<p>[12]): torna in mano")),
    ("sacrifica", re.compile(r"^    P(?P<p>[12]) sacrifica (?P<carta>.+?) per pagare")),
    ("spezza", re.compile(r"^ +P(?P<p>[12]) spezza (?P<carta>.+?)(?P<difesa> in difesa)?$")),
    ("rianima", re.compile(r"^    P(?P<p>[12]) rimette in gioco (?P<carta>.+?) dagli Scarti")),
    ("sigilla", re.compile(r"^    (?P<carta>.+?) di P(?P<p>[12]): in fondo al mazzo")),
    ("reliquia_sconfitta", re.compile(r"^    (?P<carta>.+?) di P(?P<p>[12]): sconfitta$")),
    ("riprende", re.compile(r"^    P(?P<p>[12]) riprende (?P<carta>.+?) dagli Scarti")),
]
EVENTI_RX = dict(EVENTI)
SCONFITTA_EFFETTO = re.compile(r"^    .+? di P([12]): sconfitta da un effetto")
ANELLO = re.compile(r"^  P[12] gioca |^    P[12]: .+ risuona$")


def id_da_nome(nome):
    """ID di una carta dal nome scritto nel registro (le gemelle hanno lo stesso nome: va bene la prima)."""
    if nome in CARDS:
        return nome
    for cid, c in CARDS.items():
        if c.name == nome:
            return cid
    return nome


def eventi(log, q, start):
    """Eventi strutturati delle righe del registro da start in poi, per le animazioni del client;
    "chi" è "io" o "avv" visto dal giocatore q."""
    out = []
    for n in range(start, len(log)):
        for tipo, rx in EVENTI:
            m = rx.search(log[n])
            if m:
                e = {"n": n, "t": tipo, **{k: v for k, v in m.groupdict().items() if v is not None and k != "p"}}
                if "carta" in e:                  # il registro usa i nomi (Q-029): il client vuole l'ID
                    e["carta"] = id_da_nome(e["carta"])
                if m.groupdict().get("p"):
                    e["chi"] = "io" if int(m["p"]) - 1 == q else "avv"
                out.append(e)
                break
    return out


def numeri_partita(log, q):
    """I numeri della partita per la schermata finale, contati dal registro: per "io" e "avv", quante volte
    ha fatto ogni cosa, più i round in cui ha perso Vite ("quando")."""
    conta = ("gioca", "attacco", "rimargina", "paga_cicatrice", "spezza", "vita", "fianco", "risuona", "attizza")
    out = {k: {**dict.fromkeys((*conta, "reazioni", "sconfitte"), 0), "quando": []} for k in ("io", "avv")}
    altro = {"io": "avv", "avv": "io"}
    giro, attacca = 1, "io"
    for e in eventi(log, q, 0):
        t, chi = e["t"], e.get("chi")
        if t == "turno":
            giro = int(e["round"])
        elif t == "scontro":
            c = CARDS.get(e.get("carta"))
            out[altro[attacca]]["reazioni"] += bool(e.get("carta") and not (c and c.type == "relic"))
        elif t == "sconfitta":
            out[altro[chi]]["sconfitte"] += 1
        elif t in conta and chi:
            out[chi][t] += 1
            if t == "attacco":
                attacca = chi
            elif t == "vita":
                out[chi]["quando"].append(giro)
    for riga in log:                                        # anche le Unità sconfitte fuori dagli scontri
        m = SCONFITTA_EFFETTO.search(riga)
        if m:
            out["avv" if int(m[1]) - 1 == q else "io"]["sconfitte"] += 1
    return out


def colpo_finale(log):
    """Chi ha dato l'ultimo colpo e con quali numeri: {"chi": nome, "fa", "db"} (None se il registro non lo dice)."""
    n = next((n for n in range(len(log) - 1, -1, -1) if EVENTI_RX["scontro"].search(log[n])), None)
    riga = next((x for x in reversed(log[:n or 0]) if EVENTI_RX["attacco"].search(x)), None)
    m = riga and re.search(r"attacca con (.+?)(?: \(Caccia.*)?$", riga)
    if not m:
        return None
    x = EVENTI_RX["scontro"].search(log[n])
    chi = re.sub(r"#\d+", "", m[1]).replace("Leader ", "").split(",")[0].strip()
    inizio = next((k for k in range(n, -1, -1) if EVENTI_RX["turno"].search(log[k])), 0)
    guardia = sum(int(y["d"]) for riga in log[inizio:n + 1] if (y := EVENTI_RX["scontro"].search(riga)))
    return {"chi": chi, "fa": int(x["fa"]), "db": int(x["db"]), "d": int(x["d"]), "d_turno": guardia}


CAUSE_VITA = {"attacco_leader": "", "attacco": "", "costo": " come costo", "breccia": " per la Breccia", "crepuscolo": " per il Crepuscolo", "mazzo_vuoto": " perché il mazzo è vuoto"}


def cronaca(log, nomi, q, ultime=160):
    """Il registro del motore in frasi per i giocatori: [{"t", "chi", "testo"}]. Le righe senza una frase
    propria restano come le scrive il motore, senza sigle e numeri interni."""
    out = []
    for n in range(max(0, len(log) - ultime), len(log)):
        riga = log[n]
        ev = eventi(log[:n + 1], q, n)
        e = ev[0] if ev else {"t": "nota"}
        t = riga.strip().strip("*").strip()
        m = EVENTI_RX["turno"].search(riga)
        if m:
            t = f"Round {m['round']}, turno di {nomi[int(m['p']) - 1]}"
        elif e["t"] == "scontro":
            t = f"Attacco {e['fa']} contro difesa {e['db']}"
            if e.get("carta"):
                c = CARDS.get(e["carta"])
                t += f", {'spezzando' if c and c.type == 'relic' else 'con la Reazione'} {c.name if c else e['carta']}"
        elif e["t"] == "vita":
            causa = re.search(r"perde 1 Vita \((\w+)\): restano (\d+)", riga)
            if causa:
                t = f"P{riga.strip()[1]} perde 1 Vita{CAUSE_VITA.get(causa[1], ' per un effetto')}: ne ha {causa[2]}"
                if causa[1] == "costo" and dati().rules.ferita_brace:
                    t += ", e prende 1 Brace"
        elif e["t"] == "conto":
            t = e["conto"]
        elif re.search(r"P[12] perde \(", riga):
            motivo = re.search(r"\((\w+)\)", riga)
            t = f"P{re.search(r'P([12])', riga)[1]} perde: {FINE.get(motivo[1], motivo[1]) if motivo else ''}"
        elif e["t"] in ("attizza", "fianco", "risuona", "stirpe") and e.get("carta") in CARDS:
            come = {"attizza": "Cenere", "fianco": "Fianco", "risuona": r"Risonanza \w+", "stirpe": "Stirpe"}[e["t"]]
            testo = CARDS[e["carta"]].text
            riga_carta = re.sub(r"\s*\*\([^)]*\)\*|\*", "", riga_eco(testo) if e["t"] == "risuona" else parte(testo, come)).rstrip(".")
            if riga_carta:
                t += f" (Cenere: {riga_carta})" if come == "Cenere" else f": {riga_carta}"
        t = re.sub(r" è sconfitta\b", " va negli Scarti", t)
        t = re.sub(r"( di P[12]): sconfitta\b", r"\1 va negli Scarti", t)
        t = re.sub(r"^(.+?)( di P[12]): in fondo al mazzo", r"\1 lascia gli Scarti\2 e va in fondo al mazzo", t)
        t = re.sub(r"^(.+): Stancata", r"\1: ruotata (Stanca)", t)
        t = re.sub(r"^(P[12]) congeda (.+) per far posto$", r"\1 congeda \2: va negli Scarti per far posto", t)
        t = re.sub(r"^(P[12]) brucia ", r"\1 Attizza ", t)
        t = re.sub(r"^(P[12]): (.+) (fa Fianco|attiva la Stirpe)\b", r"\2 di \1 \3", t)
        t = re.sub(r"fa il mulligan di (\d+) carte", lambda mm: "cambia 1 carta" if mm[1] == "1" else f"cambia {mm[1]} carte", t)
        for l in LEADERS.values():
            for prima, dopo in (("con ", "con il Leader"), ("di ", "del Leader"), ("", l.name.split(",")[0])):
                t = t.replace(f"{prima}Leader {l.name}", dopo)
        t = re.sub(r"#\d+", "", re.sub(r"\bP([12])\b", lambda mm: nomi[int(mm.group(1)) - 1], t))
        out.append({"t": e["t"], "chi": e.get("chi"), "testo": t[:1].upper() + t[1:]})
    return out


def vista_giocatore(s, q, mio):
    pl = s.p[q]
    lid = pl.leader
    out = {
        "leader": {"id": lid, "colori": list(LEADERS[lid].colors), "risvegliato": pl.awakened,
                   "pronto": pl.l_ready, "forza": s.leader_power(q), "tempra": s.tempra(q),
                   "vite_iniziali": getattr(LEADERS[lid], "life", 0) or s.r.life},
        "vite": len(pl.life), "alle_corde": s.alle_corde(q), "brace": pl.brace, "guardia": pl.guard,
        "guardia_max": s.guard_max(q), "mazzo": len(pl.deck), "mano_n": len(pl.hand),
        "cicatrici": [{"id": sc[0], "fresca": bool(sc[1])} for sc in pl.scars],
        "unita": [{"uid": u.uid, "id": u.cid, "pronta": u.ready, "forza": s.unit_power(q, u, outside=True),
                   "forza_stampata": CARDS[u.cid].power, "mod": modificatori(s, q, u), "furia": _furia(s, q, u),
                   "nuova": getattr(u, "nuova", False), "fresca": (q, u.uid) in getattr(s, "fresche", ()), "risonata": (q, "U", u.uid) in getattr(s, "risonati", ()), "stirpe": _stirpe(s, q, u)} for u in pl.units],
        "reliquie": list(pl.relics), "reliquie_risonate": [x for x in dict.fromkeys(pl.relics) if (q, "R", x) in getattr(s, "risonati", ())],
        "scarti": list(pl.discard),
    }
    if mio:
        out["mano"] = list(pl.hand)
        out["forza_mano"] = forza_mano(s, q)
        out["costo_mano"] = {x: s.cost_of(q, CARDS[x]) for x in set(pl.hand) if s.richiamo_ok(q, CARDS[x])} if s.active == q else {}
    return out


def forza_mano(s, q):
    """Le Unità in mano che entrerebbero con una Forza diversa da quella stampata, perché contano gli Scarti."""
    out = {}
    for cid in set(s.p[q].hand):
        conta = [ab["value"] for ab in CARDS[cid].abilities if ab.get("static") == "power" and isinstance(ab.get("value"), dict) and "discard" in ab["value"]]
        piu = sum(s.num(v, q) for v in conta)
        if piu:
            out[cid] = CARDS[cid].power + piu
    return out


def _stirpe(s, q, u):
    """True o False se la Stirpe di un'Unità in campo è accesa o spenta; None se non ne ha una che conta da lì."""
    for ab in CARDS[u.cid].abilities:
        if ab.get("trigger") != "on_enter" and any("stirpe" in k for k in ab.get("if") or []):
            return bool(s.cond_ok(q, [{"stirpe": True}], {"self": u.uid}))
    return None


def _impronta(s):
    """Ciò che un effetto può cambiare: serve a sapere se una scelta va a vuoto."""
    cb = s.combat
    return ([(sorted(p.hand), list(p.discard), len(p.deck), len(p.life), list(p.scars), list(p.relics), p.brace, p.guard,
              [(u.uid, u.ready) for u in p.units]) for p in s.p], cb and (cb.att_mod, cb.def_mod))


def risuonano(s, q):
    """Le carte in mano che, giocate adesso, farebbero risuonare qualcosa che cambia davvero il tavolo:
    ogni carta si prova con e senza le Risonanze."""
    fonti = {(q, "U", u.uid) for u in s.p[q].units} | {(q, "R", x) for x in s.p[q].relics}
    if not fonti - s.risonati:
        return []

    def dopo(act, zitte):
        c = s.clone()
        if zitte:
            c.risonati |= fonti
        c.step(act)
        if c.phase == "brucia":                             # Attizza la stessa carta nelle due prove
            c.step(c.legal_actions()[0])
        return _impronta(c)
    out, mosse = [], {}
    for act in s.legal_actions():
        if act[0] == "play":
            mosse.setdefault(act[1], []).append(act)
    for cid, acts in mosse.items():
        try:
            if any(dopo(a, False) != dopo(a, True) for a in acts[:8]):
                out.append(cid)
        except Exception:                                   # anteprima: mai bloccare l'azione
            pass
    return out


def accendono(s, q):
    """In difesa: per ogni Reazione che si può giocare, le tue carte in campo che risuonerebbero cambiando
    davvero il tavolo. {reazione: [carte]}"""
    out, prime = {}, {}
    for act in s.legal_actions():
        if act[0] == "parry" and act[2] and act[2][1] != "relic":
            prime.setdefault(act[2][0], act)
    fonti = {(q, "U", u.uid): u.cid for u in s.p[q].units} | {(q, "R", x): x for x in s.p[q].relics}

    def dopo(act, zitte):
        c = s.clone()
        c.risonati |= zitte
        c.step(act)
        return _impronta(c)
    for cid, act in prime.items():
        try:
            tutte = dopo(act, set())
            chi = [n for f, n in fonti.items() if f not in s.risonati and dopo(act, {f}) != tutte]
        except Exception:                                   # anteprima: mai bloccare l'azione
            continue
        if chi:
            out[cid] = list(dict.fromkeys(chi))
    return out


def entra_a_vuoto(s, act):
    """Giocata adesso, l'Unità perderebbe il suo effetto "quando entra"."""
    ab = [x for x in CARDS[act[1]].abilities if x.get("trigger") == "on_enter"] if CARDS[act[1]].type == "unit" else []
    if not ab:
        return False
    try:
        con, senza = s.clone(), s.clone()
        fire = senza.fire
        senza.fire = lambda q, abilities, event, *a, **k: None if event == "on_enter" else fire(q, abilities, event, *a, **k)
        for c in (con, senza):
            c.step(act)
            if c.phase == "brucia":
                c.step(c.legal_actions()[0])
        return _impronta(con) == _impronta(senza)
    except Exception:                                       # anteprima: mai bloccare l'azione
        return False


def cenere_a_vuoto(s, cid):
    """La Cenere di cid, Attizzata adesso, non farebbe niente."""
    try:
        c, a, ce = s.clone(), s.active, CARDS[cid].cenere
        c.p[a].hand.remove(cid)
        c.p[a].discard.append(cid)
        ctx, prima = {}, _impronta(c)
        if "target" in ce:
            cands = c._targets(a, ce["target"])
            if not cands:
                return True
            ctx = c._chosen(a, ce["target"], c.trigger_target(a, ce["target"], cands))
        c.run_ops(a, ce.get("do", []), ctx)
        return _impronta(c) == prima
    except Exception:                                       # anteprima: mai bloccare l'azione
        return False


def dopo_fianco(s, q, uid):
    """(va a vuoto, attacco, difesa) se q chiama il Fianco di uid (None: nessuno), prima di gemme e carte."""
    try:
        c, prima = s.clone(), s.clone()
        c.step(("fianco", uid))
        if uid is not None:
            prima.unit(q, uid).ready = False
        if c.combat is None or c.over:
            return False, None, None
        return uid is not None and _impronta(c) == _impronta(prima), *_forza_su(c, 0)
    except Exception:
        return False, None, None


def _furia(s, q, u):
    """[Cicatrici che contano adesso, Cicatrici che servono] per un'Unità con Furia, None per le altre."""
    n = next((k["furia"] for ab in CARDS[u.cid].abilities for k in ab.get("if") or [] if "furia" in k), None)
    return n and [s.furia(q), n]


def modificatori(s, q, u):
    """Da dove viene la Forza attuale di un'Unità: [{"fonte", "v"}], più i bonus "in scontro" già attivi
    adesso (Furia, Cicatrici, Risveglio) con "scontro": True. Ricalca unit_power(outside=True); se un
    giorno non torna, la differenza compare come "altro" invece di sparire."""
    c = CARDS[u.cid]
    out = []
    for ab in c.abilities:
        if ab.get("static") != "power" or "applies_to" in ab:
            continue
        conds = ab.get("if") or []
        if not conds:
            out.append({"fonte": u.cid, "v": s.num(ab["value"], q)})
        elif not any(set(k) & COMBAT_CONDS for k in conds) and s.cond_ok(q, conds, {"self": u.uid}):
            out.append({"fonte": u.cid, "v": s.num(ab["value"], q), "scontro": True})
    for sid, ab in s.sources(q, "aura"):
        if ab.get("static") != "power" or "applies_to" not in ab:
            continue
        sel = ab["applies_to"]
        if sel.get("attacker") or any(set(k) & COMBAT_CONDS for k in ab.get("if") or []):
            continue
        if sel.get("side", "own") == "own" and s.matches(q, u, sel, {"self": u.uid}) \
                and s.cond_ok(q, ab.get("if"), {"self": u.uid}):
            out.append({"fonte": sid, "v": s.num(ab["value"], q)})
    resto = s.unit_power(q, u, outside=True) - c.power - sum(x["v"] for x in out if not x.get("scontro"))
    if resto:
        out.append({"fonte": "altro", "v": resto})
    return [x for x in out if x["v"]]


def _nome(cid):
    return CARDS[cid].name if cid in CARDS else LEADERS[cid].name.split(",")[0] if cid in LEADERS else str(cid)


def conto_scontro(s, cb, a_gems, d_gems):
    """Fa e Db dal vivo con le gemme già impegnate, divisi in parti: base, gemme, Parata, Reazione,
    abilità ed effetti (con le carte che li danno, dalla traccia del motore)."""
    a, d = s.active, 1 - s.active
    react = cb.react if cb.d is not None else None
    trace = {"src": []}
    try:
        fa, db, _ = s.compute(a_gems, d_gems, react, cb.opposer, trace=trace)
    except Exception:
        return None
    pa = s.p[a]
    tgt = cb.target()
    if cb.att == "L":
        base_a, nome_a = (s.r.leader_power_awakened if pa.awakened else s.r.leader_power), "Forza del Leader"
    else:
        u = s.unit(a, cb.att)
        base_a, nome_a = (CARDS[u.cid].power if u else 0), "Forza stampata"
    if tgt is None:
        base_d, nome_d = s.tempra(d), "Tempra del Leader"
    else:
        tu = s.unit(d, tgt)
        base_d, nome_d = (CARDS[tu.cid].power if tu else 0), "Forza stampata"
    costo = s.react_cost(*react) if react and s.react_paid(react, d_gems, cb.opposer, cb) else 0
    giocata = bool(react) and s.react_paid(react, d_gems, cb.opposer, cb)
    parata = (d_gems - costo) * s.parata_per_gemma(d)
    gem_a = a_gems * gemma_attacco(s)
    fonti = lambda side: sorted({cid for qq, cid in trace["src"] if qq == side and (not react or cid != react[0])})
    att = [{"t": nome_a, "v": base_a}, {"t": f"{a_gems} gemme di Brace", "v": gem_a}]
    dif = [{"t": nome_d, "v": base_d}, {"t": f"Parata ({d_gems - costo} gemme)", "v": parata}]
    va = vd = 0
    if giocata:                                 # quanto sposta da sola la carta giocata in difesa, separato dal resto
        fa0, db0, _ = s.compute(a_gems, d_gems - costo, None, cb.opposer)
        va, vd = fa - fa0, db - db0
        nome = CARDS[react[0]].name
        come = "" if react[1] == "relic" or costo else " (la paga una Cicatrice)" if len(react) > 2 and react[2] else " (gratis)"
        nome = (f"spezza {nome}" if react[1] == "relic" else f"Reazione {nome}") + come
        if va:
            att.append({"t": nome, "v": va})
        if vd or not va:
            dif.append({"t": nome, "v": vd or None})
    ra, rd = fa - base_a - gem_a - va, db - base_d - parata - vd
    detti = set()
    for sid in dict.fromkeys(x for x, ab in s.sources(d) if ab.get("static") == "combat" and ab.get("role") == "defense"):
        senza = s.clone()                       # la carta di chi difende che ritocca i due numeri: quanto, si vede togliendola
        base = senza.sources
        senza.sources = lambda q, units=None, sid=sid: [x for x in base(q, units) if q != d or x[0] != sid]
        try:
            fa1, db1, _ = senza.compute(a_gems, d_gems, react, cb.opposer)
        except Exception:
            continue
        detti.add(sid)
        for lista, piu in ((att, fa - fa1), (dif, db - db1)):
            if piu:
                lista.append({"t": _nome(sid), "v": piu})
        ra, rd = ra - (fa - fa1), rd - (db - db1)
    for lato, uid in ((a, getattr(cb, "fianco_a", None)), (d, getattr(cb, "fianco_d", None))):
        u = s.unit(lato, uid) if uid is not None else None
        piu = ((CARDS[u.cid].fianco or {}).get("power") or 0) if u else 0
        if piu:
            (att if lato == a else dif).append({"t": f"Fianco di {_nome(u.cid)}", "v": piu})
            ra, rd = (ra - piu, rd) if lato == a else (ra, rd - piu)

    def altro(xs):
        return _nome(xs[0]) if len(xs) == 1 else "abilità ed effetti" + (": " + ", ".join(map(_nome, xs)) if xs else "")
    if ra:
        att.append({"t": altro(fonti(a)), "v": ra})
    if rd:
        dif.append({"t": altro([x for x in fonti(d) if x not in detti]), "v": rd})
    return {"fa": fa, "db": db, "att": [x for x in att if x["v"] != 0], "dif": [x for x in dif if x["v"] != 0]}


def gemma_attacco(s):
    """Quanto vale adesso una gemma d'attacco: la Marea (§8 C4 c) la porta al valore della Parata."""
    n, m = s.r.forza_per_gemma, s.r.marea_round
    return max(n, s.parata_per_gemma(1 - s.active)) if m and s.round >= m else n


def vista_scontro(s, q):
    cb = s.combat
    if cb is None or s.phase == "main":
        return None
    a = s.active
    tgt = cb.target()
    visibile = cb.a is not None and (cb.a_visible or q == a)
    return {"attaccante": s.describe(a, cb.att), "attacca_tu": q == a, "att_ref": cb.att, "bersaglio_ref": tgt,
            "opposta_ref": cb.opposer,
            "bersaglio": s.describe(1 - a, tgt) if tgt is not None else "Leader",
            "opposta_da": s.describe(1 - a, cb.opposer) if cb.opposer is not None else None,
            "gemme_attacco": cb.a if visibile else None,
            "conto": conto_scontro(s, cb, cb.a if visibile else 0, cb.d or 0)}


def _forza_su(s, a_gems, d_gems=0, react=None):
    try:
        fa, db, _ = s.compute(a_gems, d_gems, react, s.combat.opposer)
        return fa, db
    except Exception:           # anteprima: mai bloccare l'azione
        return None, None


def _esito(s, q, a_gems, d_gems=0, react=None):
    """Come finirebbe lo scontro con questi impegni, in parole per q: {"t": testo, "colpo": l'attacco riesce}."""
    try:
        cb, d = s.combat, 1 - s.active
        fa, db, _ = s.compute(a_gems, d_gems, react, cb.opposer)
        hit, att_ko, dif_ko = s.outcome(fa, db, cb.opposer, a_gems=a_gems)
    except Exception:           # anteprima: mai bloccare l'azione
        return None
    attacco = q == s.active
    if cb.target() is None:
        if hit and avversario.protetto(s, d):
            t = "A segno, ma non perde Vite" if attacco else "Non perdi Vite"
        elif hit and s.alle_corde(d):
            t = "Vinci la partita" if attacco else "Perdi la partita"
        else:
            t = ("A segno" if hit else "Fallisce") if attacco else ("Va a segno" if hit else "Fermato")
    elif dif_ko:
        t = "Cadono entrambe" if att_ko else "La sconfiggi" if attacco else "La perdi"
    elif att_ko:
        t = "La tua Unità cade" if attacco else "Vinci lo scontro"
    else:
        t = "Resiste"
    return {"t": t, "colpo": hit or dif_ko}


def difesa_mancata(s, q, acts, scelta):
    """Una difesa che avrebbe fermato il colpo finale, la meno cara, quando quella scelta non lo ferma: a parole,
    per il consiglio dopo la sconfitta. None se il colpo non era decisivo o niente lo fermava."""
    if scelta[0] != "parry" or s.combat.target() is not None or not s.alle_corde(q):
        return None
    if ((etichetta(s, q, scelta).get("esito") or {}).get("t")) != "Perdi la partita":
        return None
    ferma = []
    for a in acts:
        e = etichetta(s, q, a) if a[0] == "parry" else {}
        if e and not (e.get("esito") or {"colpo": True})["colpo"]:
            ferma.append((bool(a[2]) + bool(e.get("paga_cicatrice")), a[1] + e.get("costo", 0), len(ferma), e))
    if not ferma:
        return None
    e = min(ferma, key=lambda x: x[:3])[3]
    n = e["n"]
    gemme = f"{n} {'gemma' if n == 1 else 'gemme'} di Guardia" if n else ""
    if not e["carta"]:
        return gemme
    carta = CARDS[e["carta"]].name + (" spezzata" if e["da"] == "relic" else " dalla mano" if e["da"] == "hand" else " dalle Cicatrici")
    if e.get("paga_cicatrice"):
        carta += ", pagata anche con una Cicatrice"
    return f"{carta}, con {gemme}" if gemme else carta


def _ref(q, spec, t):
    """Bersaglio scelto di una carta o abilità: {"lato": "io"|"avv", "uid": ...} o None."""
    if t is None:
        return None
    sel = (spec or {}).get("target") or {}
    return {"lato": "io" if sel.get("side", "own") == "own" else "avv", "uid": t}


def _verso(s, q, spec, t):
    owner = q if ((spec or {}).get("target") or {}).get("side", "own") == "own" else 1 - q
    return f" → {'tua' if owner == q else 'avversaria'} {s.describe(owner, t)}"


def _esito_gemme(s, q, n):
    """L'esito per chi attacca; dice se una difesa che si vede già sul tavolo (Parata, Reliquia da spezzare,
    Reazione fra le Cicatrici) può cambiarlo, o se può farlo una Reazione dalla mano."""
    e = _esito(s, q, n)
    if e and e["colpo"]:
        palesi = [x for x in s._parry_options(1 - s.active) if x[2] is None or x[2][1] != "hand"]
        ferma = [(k, react) for _, k, react in palesi if (x := _esito(s, q, n, k, react)) and not x["colpo"]]
        if ferma:                                           # con che cosa: la Guardia da sola, o le carte che servono
            con = "" if any(not react for _, react in ferma) else " con " + " o ".join(dict.fromkeys(_nome(react[0]) for _, react in ferma))
            return {"t": "Può pararlo" + con, "colpo": True}
        if _reazione_possibile(s, 1 - s.active):
            return {**e, "t": e["t"] + ", salvo Reazioni"}
    return e


def _reazione_possibile(s, d):
    """d ha carte in mano e di che pagare una Reazione."""
    p = s.p[d]
    dritta = any(not sc[1] for sc in p.scars)
    gratis = s.combat.target() is not None              # le Reazioni da 0 difendono solo le Unità
    return bool(p.hand and (p.guard or gratis or dritta and s.r.reazione_paga == "cicatrice"))


def pagamento(s, q, plan):
    """Testo e Unità coinvolte di un modo di pagare un costo (R-025/R-026): perdi Vita, Stanca o sacrifica."""
    parti, unita = [], []
    for x in plan or ():
        if x[0] == "vita":
            parti.append(f"perdi {x[1]} Vita")
        elif x[0] in ("stanca", "sacrifica"):
            parti.append(f"{'Stanca' if x[0] == 'stanca' else 'sacrifica'} {s.describe(q, x[1])}")
            unita.append({"lato": "io", "uid": x[1], "come": x[0]})
    return (", ".join(parti) or None), unita


def costi_fissi(s, q, act):
    """Costi aggiuntivi senza alternative di un'azione (carta giocata o abilità ⟳)."""
    try:
        if act[0] in ("play", "eco"):
            c = CARDS[act[1]]
            return tuple(c.costs or ()) + tuple(((c.play or {}).get("costs") or ()) if c.type == "tactic" else ())
        if act[0] == "ability":
            ab = s.leader_abilities(q)[act[2]] if act[1] == "L" else CARDS[s.unit(q, act[1]).cid].abilities[act[2]]
            return tuple(ab.get("costs") or ())
    except Exception:
        pass
    return ()


def etichetta(s, q, act):
    """Testo leggibile di un'azione legale, con il gruppo per l'interfaccia. Un'azione con più modi di
    pagare il costo porta "pagamento": ogni modo è un'azione a parte."""
    out = _etichetta(s, q, act)
    plan = act[3] if act[0] in ("play", "eco") and len(act) > 3 else act[4] if act[0] == "ability" and len(act) > 4 else None
    if plan is None:                          # costo fisso in Vita (es. il ⟳ "perdi 1 Vita" accanto al suo gemello "Stanca")
        vita = sum(c.get("lose_life", 0) for c in costi_fissi(s, q, act))
        plan = (("vita", vita, 0),) if vita else None
    if plan is not None:
        testo, unita = pagamento(s, q, plan)
        if testo:
            out["pagamento"] = testo
            out["paga"] = unita
            out["testo"] += f" · paghi: {testo}"
    if act[0] == "play" and len(act) > 4 and act[4] == "cicatrice":
        out["cicatrice"] = True
        out["pagamento"] = ", ".join(x for x in (out.get("pagamento"), "una Cicatrice al posto di 1 gemma") if x)
        out["testo"] += " · paghi 1 gemma con una Cicatrice"
    if act[0] == "play" and len(act) > 4 and act[4] == "brucia":
        out["attizza"] = True
        out["pagamento"] = ", ".join(x for x in (out.get("pagamento"), "Attizzi una carta al posto di 1 gemma") if x)
        out["testo"] += " · Attizzi un'altra carta per pagare 1 gemma"
    if act[0] == "play" and len(act) > 4 and isinstance(act[4], tuple) and act[4][0] == "congedo":
        out["congedo"] = act[4][1]                          # campo pieno: il bersaglio è la tua Unità che lascia il posto
        out["bersaglio"] = {"lato": "io", "uid": act[4][1]}
        out["testo"] += f" · {s.describe(q, act[4][1])} va negli Scarti per farle posto"
    return out


def costo_giocata(s, act):
    """(gemme che la giocata costa davvero, se c'è lo sconto di Richiamo): conta anche chi Attizza, paga con una
    Cicatrice o fa Eco."""
    c = CARDS[act[1]]
    paga = int(len(act) > 4 and act[4] in ("brucia", "cicatrice"))
    sconto = c.cost - paga >= 1 and s.richiamo_ok(s.active, c)
    return c.cost - paga - sconto + (s.r.eco_costo if act[0] == "eco" else 0), sconto


def _etichetta(s, q, act):
    k = act[0]
    a = s.active
    if k == "end":
        return {"gruppo": "turno", "testo": "Fine del turno"}
    if k == "play":
        c = CARDS[act[1]]
        t = ""
        spec, bers = engine.split_target(c.id, act[2])
        if bers is not None:
            t = _verso(s, q, spec, bers)
        out = {"gruppo": "gioca", "testo": f"Gioca {c.name} ({costo_giocata(s, act)[0]} Brace){t}", "carta": c.id,
               "bersaglio": _ref(q, spec, bers), "costo": costo_giocata(s, act)[0]}
        if entra_a_vuoto(s, act):
            out["vuota"] = True
        if (c.play or {}).get("modes") and isinstance(act[2], tuple):   # carta con scelta: ogni voce è un'azione a parte
            voci, i = modi(c.text), act[2][1]
            out["modo"] = voci[i] if i < len(voci) else f"Effetto {i + 1}"
            out["testo"] += ": " + out["modo"]
        return out
    if k == "eco":                                          # Q-035 giro 20: Eco, la stessa giocata ma dagli Scarti
        out = _etichetta(s, q, ("play",) + tuple(act[1:]))
        out.pop("vuota", None)
        out["eco"] = True
        out["costo"] = costo_giocata(s, act)[0]             # quante gemme costa in tutto
        out["testo"] = "Eco dagli Scarti: " + out["testo"].replace(f"({costo_giocata(s, ('play',) + tuple(act[1:]))[0]} Brace)", f"({out['costo']} Brace)")
        return out
    if k == "spezza":
        c = CARDS[act[1]]
        effetto = parte(c.text, "Spezza")
        riprende = [x for x in c.spezza.get("do", ()) if x.get("op") == "recover"]
        vuota = bool(riprende) and not any(candidati_recupero(s, q, x.get("sel") or {}) for x in riprende)
        return {"gruppo": "spezza", "vuota": vuota, "testo": f"Spezza {c.name}" + (_verso(s, q, c.spezza, act[2]) if act[2] is not None else "") + f": {effetto}",
                "carta": c.id, "effetto": effetto, "bersaglio": _ref(q, c.spezza, act[2])}
    if k == "rim":
        return {"gruppo": "rimargina", "testo": f"Rimargina {CARDS[act[1]].name}: {'ruota il Leader, ' if s.r.rim_ruota else ''}{s.modifier(q, 'rim_cost', 1)} Brace, la carta torna in mano",
                "carta": act[1]}
    if k == "ability":
        src, idx, t = act[1], act[2], act[3]
        if src == "L":
            ab = s.leader_abilities(q)[idx]
            who = "Leader"
        else:
            u = s.unit(q, src)
            ab = CARDS[u.cid].abilities[idx]
            who = s.describe(q, src)
        tt = ""
        if t is not None:
            sel = ab.get("target") or {}
            owner = q if sel.get("side", "own") == "own" else 1 - q
            tt = f" → {'tua' if owner == q else 'avversaria'} {s.describe(owner, t)}"
        return {"gruppo": "abilita", "testo": f"⟳ {who} ({ab.get('cost', 0)} Brace){tt}"
                + (f": {ab['text']}" if ab.get("text") else ""), "sorgente": src, "bersaglio": _ref(q, ab, t)}
    if k == "attack":
        t = f" (Caccia: {s.describe(1 - q, act[2])})" if len(act) > 2 else " il Leader avversario"
        return {"gruppo": "attacca", "testo": f"Attacca con {s.describe(q, act[1])}{t}", "sorgente": act[1],
                "bersaglio": {"lato": "avv", "uid": act[2]} if len(act) > 2 else {"lato": "avv", "uid": "L"}}
    if k == "gems":
        fa, db = _forza_su(s, act[1])
        extra = f" → Forza d'attacco {fa} contro difesa {db} senza Parata" if fa is not None else ""
        return {"gruppo": "gemme", "testo": f"Impegna {act[1]} gemme{extra}", "n": act[1], "fa": fa, "db": db, "esito": _esito_gemme(s, q, act[1])}
    if k in ("brucia", "attizza"):                          # "attizza": una Reazione da sola, senza giocare altro
        c = CARDS[act[1]]
        effetto = parte(c.text, "Cenere") if getattr(c, "cenere", None) else ""
        return {"gruppo": "attizza", "testo": f"Attizza {c.name}" + (f": {effetto}" if effetto else ""), "carta": c.id, "effetto": effetto,
                "vuota": bool(effetto) and cenere_a_vuoto(s, c.id), "sola": k == "attizza"}
    if k == "fianco":
        vuota, fa, db = dopo_fianco(s, q, act[1])
        if act[1] is None:
            return {"gruppo": "fianco", "testo": "Nessun Fianco", "fa": fa, "db": db}
        c = CARDS[s.unit(q, act[1]).cid]
        effetto = parte(c.text, "Fianco")
        return {"gruppo": "fianco", "testo": f"Fianco di {s.describe(q, act[1])}: {effetto}", "sorgente": act[1], "carta": c.id, "effetto": effetto,
                "vuota": vuota, "fa": fa, "db": db}
    if k == "no_oppose":
        fa = db = None
        try:                                    # quanto vale il colpo se nessuno si mette in mezzo
            fa, db, _ = s.compute(s.combat.a or 0, 0, None, None)
        except Exception:
            pass
        return {"gruppo": "opposizione", "testo": "Non opporti", "fa": fa, "db": db, "esito": _esito(s, q, s.combat.a) if s.combat.a is not None else None}
    if k == "oppose":
        u, forza = s.unit(q, act[1]), None
        try:                                    # quanto difende davvero, senza gemme: Scudo a parte, contano anche i bonus di scontro
            forza = s.compute(s.combat.a or 0, 0, None, act[1])[1]
        except Exception:                       # anteprima: mai bloccare l'azione
            pass
        testo = f"difesa {forza}" if forza is not None else f"Forza {s.unit_power(q, u, outside=True)}"
        out = {"gruppo": "opposizione", "testo": f"Opponi {s.describe(q, act[1])} ({testo})", "sorgente": act[1]}
        try:                                    # i numeri e l'esito se si oppone, prima della Guardia
            c = s.clone()
            c.combat.opposer = act[1]
            fa, db, _ = c.compute(s.combat.a or 0, 0, None, c.combat.opposer)
            out |= {"fa": fa, "db": db, "esito": _esito(c, q, s.combat.a) if s.combat.a is not None else None}
        except Exception:
            pass
        return out
    if k == "parry":
        gems, react = act[1], act[2]
        txt = f"Impegna {gems} gemme di Guardia"
        if react:
            cid, src, paga = (*react, None)[:3]
            costo = s.react_cost(*react)
            if src == "relic":
                txt += f", spezzi {CARDS[cid].name}" + (f" (costo {costo})" if costo else "")
            else:
                txt += f" con la Reazione {CARDS[cid].name} {'dalla mano' if src == 'hand' else 'dalle Cicatrici'} (costo {costo}{f' più la Cicatrice {CARDS[paga].name}' if paga else ''})"
        cb = s.combat
        if cb.a is not None and (cb.a_visible or q == a):
            fa, db = _forza_su(s, cb.a, gems, react)
            if fa is not None:
                txt += f" → attacco {fa} contro difesa {db}"
        out = {"gruppo": "parata", "testo": txt, "carta": react[0] if react else None, "n": gems,
               "da": react[1] if react else None}
        if react:
            out["costo"] = costo
            if src == "relic":
                out["effetto"] = parte(CARDS[cid].text, "Spezza in difesa")
            elif paga:
                out["paga_cicatrice"] = paga
        if cb.a is not None and (cb.a_visible or q == a):
            out["fa"], out["db"] = _forza_su(s, cb.a, gems, react)
            out["esito"] = _esito(s, q, cb.a, gems, react)
        return out
    return {"gruppo": "altro", "testo": str(act)}


# ---------------------------------------------------------------------------- registry
class Registro:
    DURATA = 6 * 3600

    def __init__(self):
        self.stanze = {}
        self.lock = threading.Lock()

    def crea(self, modalita, nome, contro_ia=False, livello=None, mazzo_ia=None):
        st = Stanza(modalita, nome, contro_ia, livello, mazzo_ia)
        with self.lock:
            self._pulisci()
            while True:
                code = "".join(random.choice(string.ascii_uppercase) for _ in range(5))
                if code not in self.stanze:
                    break
            st.codice = code
            self.stanze[code] = st
        return st

    def get(self, code):
        st = self.stanze.get(str(code or "").strip().upper())
        if not st:
            raise KeyError("stanza inesistente o scaduta")
        return st

    def riprendi(self, busta, token):
        """Rimette in piedi una stanza salvata. In due, ognuno restituisce la sua busta una volta sola: se quella
        del secondo è più avanti del punto da cui si è ripreso, le mosse che contiene erano state fatte davvero
        e vale quella, anche se nel frattempo il primo ha già giocato altro."""
        d = salvataggio.apri(busta)
        if token not in [p["token"] for p in d["posti"]]:
            raise PermissionError("giocatore sconosciuto in questa stanza")
        with self.lock:
            c = self.stanze.get(d["codice"])
        if c is None:
            st = Stanza.riprendi(d)
            st.attese.discard(token)
            with self.lock:
                return self.stanze.setdefault(d["codice"], st)
        with c.lock:
            noto = any(p.token == token for p in c.posti)    # chi è entrato dopo l'ultimo salvataggio dell'altro non lo è
            if noto and token not in c.attese:
                return c
            c.attese.discard(token)
            if not noto and c.ripresa == float("inf"):
                raise PermissionError("la partita è stata annullata mentre non c'eri")
            if d.get("rev", 0) <= c.ripresa or {p.token for p in c.posti} - {p["token"] for p in d["posti"]}:
                return c
            st = Stanza.riprendi(d)
            st.attese = set(c.attese) if noto else set()
            st.rev = max(c.rev, st.rev) + 1                 # le buste date dal ramo scartato restano più vecchie
            if c.partita and st.partita:                    # i client devono accorgersi che lo stato è cambiato
                for k in ("versione", "fot_n"):
                    st.partita[k] = max(c.partita[k], st.partita[k]) + 1
            with self.lock:
                self.stanze[d["codice"]] = st
            return st

    def _pulisci(self):
        now = time.time()
        for c in [c for c, st in self.stanze.items() if now - st.ultimo > self.DURATA]:
            self.stanze[c].registra_abbandono("stanza scaduta")
            del self.stanze[c]


_DATI = []


def dati():
    """Set, regole e mazzi, caricati alla prima chiamata (carica le carte nel motore)."""
    if not _DATI:
        _DATI.append(Dati())
    return _DATI[0]
