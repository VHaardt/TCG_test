"""Engine for the CICATRICI v0.2 candidate core (B0 of Q-013).

Specification: tcg/swarm/questioni/Q-013_rework_nucleo_v0.2/esperimento.md §1.
Differences from v0.1 (sim/engine.py): one kind of gem in four zones (Brace, Guardia,
pugno, scorta), a shared round track (Brace = min(round, 8)), characters are Ready or
Rotated ("has acted"), every attack targets the enemy Leader and the defender may
oppose one Unit, combat is a closed "pugno" of gems (+1 Forza each for the attacker,
+2 defence each for the defender, plus at most one covered Reaction), fresh Scars
(rotated) replace the Saldo counter and the colpo-finale snapshot. No modifier
survives a combat.

Decision points (`state.phase`):
  main          active player
  impeto        attacker commits gems face up (only pugno = "nessuno")
  risposta      defender's single face-up answer (only pugno = "nessuno")
  oppose        defender may oppose one ready Unit (opposizione = "prima")
  pugno_att     attacker closes the pugno (0..Brace gems)
  pugno_def     defender closes the pugno (0..Guardia gems, at most one Reaction)
  oppose_after  defender may oppose after the opening (opposizione = "dopo")
With pugno = "simultaneo" the defender's agent must not read `combat.a`; with
"sequenziale" it may (`combat.a_visible`)."""
import dataclasses
import itertools
import json
import os
import random

from ..cards import load as load_db
from .config import B0
from .validate import validate

G1, G2 = 0, 1
RULES_VERSION = "v0.2"
DATA = os.path.join(os.path.dirname(__file__), "cards_v02.json")
KW_ALIAS = {"infuso": "impeto"}     # nome di v0.1/Q-013, accettato nei file vecchi
CARDS, LEADERS = {}, {}
META = {}                           # campi di carta non letti dal motore (slot, rarity): metriche M15
LOADED = [None]                     # file di carte caricato
FA_ALTA = 8                         # R-017: soglia della Forza d'attacco per il contatore degli scontri vinti (metrica, non regola)


def load_cards(path=DATA):
    """Fills CARDS, LEADERS, META in place from a v0.2 card file, after the strict check
    (validate.py): ValueError listing every unknown key, condition, event, op or selector."""
    path = os.path.abspath(path)
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    errors = validate(raw)
    if errors:
        raise ValueError(f"{path}: {len(errors)} errori\n" + "\n".join(errors))
    cards, leaders = load_db(path)
    for cid, c in cards.items():
        if c.keywords & set(KW_ALIAS):
            cards[cid] = dataclasses.replace(c, keywords=frozenset(KW_ALIAS.get(k, k) for k in c.keywords))
    LOADED[0] = path
    CARDS.clear(); CARDS.update(cards)
    LEADERS.clear(); LEADERS.update(leaders)
    META.clear()
    META.update({c["id"]: {k: c[k] for k in ("slot", "tags", "rarity") if k in c} for c in raw["cards"]})


from .validate import CONDITIONS as CONDS, SELECTOR as SEL_KEYS   # noqa: E402

load_cards()


def _plan(plan):
    """Extra element of an action for a cost plan; nothing for the fixed costs of before (same actions)."""
    return () if plan is None else (plan,)


class Unit:
    __slots__ = ("uid", "cid", "ready", "nuova")

    def __init__(self, uid, cid, ready, nuova=False):
        self.uid, self.cid, self.ready = uid, cid, ready
        self.nuova = nuova          # Q-035 Ingresso pronto: entrata in questo turno, non attacca

    def clone(self):
        return Unit(self.uid, self.cid, self.ready, self.nuova)


class Player:
    __slots__ = ("leader", "awakened", "l_ready", "life", "scars", "hand", "deck", "discard",
                 "units", "relics", "brace", "guard")

    def __init__(self, leader):
        self.leader = leader
        self.awakened = False
        self.l_ready = True
        self.life = []
        self.scars = []             # [cid, fresh, origine della perdita di Vita]
        self.hand = []
        self.deck = []              # top = end of list
        self.discard = []
        self.units = []
        self.relics = []
        self.brace = 0
        self.guard = 0

    def clone(self):
        p = Player.__new__(Player)
        p.leader, p.awakened, p.l_ready = self.leader, self.awakened, self.l_ready
        p.life, p.hand, p.deck, p.discard, p.relics = (self.life[:], self.hand[:], self.deck[:],
                                                       self.discard[:], self.relics[:])
        p.scars = [sc[:] for sc in self.scars]
        p.units = [u.clone() for u in self.units]
        p.brace, p.guard = self.brace, self.guard
        return p

    def fresh(self):
        return sum(1 for sc in self.scars if sc[1])


# conditions that exist only inside a combat (R-009 T-9: not read by the "Forza attuale" filters)
COMBAT_CONDS = {"attacking", "opposing", "pugno_ge", "target_is_unit", "attacker_has", "target_has", "first_attack_kw",
                "react_from_scars",
                "hunted_ready", "survived"}

class Combat:
    __slots__ = ("att", "opposer", "hunted", "hunted_ready", "a", "d", "react", "a_visible", "att_mod", "def_mod",
                 "opened", "rim_legal", "fianco_a", "fianco_d", "dopo_fianco")

    def __init__(self, att, hunted=None, hunted_ready=None):
        self.att = att              # "L" or uid of the attacking unit
        self.opposer = None         # uid of the defender's opposing unit, or None
        self.hunted = hunted        # uid of the Unit chosen with Caccia (C1), or None
        self.hunted_ready = hunted_ready    # was the hunted Unit Ready at the declaration (E3)
        self.a = None               # attacker's gems in the pugno
        self.d = None               # defender's gems in the pugno (Reaction cost included)
        self.react = None           # (cid, "hand"|"scar")
        self.a_visible = False
        self.rim_legal = False
        self.att_mod = 0            # from triggers resolved in this combat
        self.def_mod = 0
        self.opened = False
        self.fianco_a = self.fianco_d = None    # Q-035: uid dell'Unità che fa Fianco, per lato
        self.dopo_fianco = None                 # Q-035: fase che segue le dichiarazioni di Fianco

    def clone(self):
        c = Combat.__new__(Combat)
        for k in Combat.__slots__:
            setattr(c, k, getattr(self, k))
        return c

    def target(self, opposer="current"):
        """uid of the target Unit (opposer, else the hunted Unit), or None = the Leader."""
        o = self.opposer if opposer == "current" else opposer
        return o if o is not None else self.hunted


def new_stats():
    return {
        "attacks": [0, 0], "attacks_leader_hit": [0, 0], "stopped": [0, 0],
        "leader_hits": [[0, 0, 0, 0], [0, 0, 0, 0]],   # Q-017: colpi del Leader [Base, Base senza gemme, Risv., Risv. senza gemme]
        "opposed": [0, 0], "units_defeated_in_combat": [0, 0],
        "pugno_att": [[0, 0, 0, 0], [0, 0, 0, 0]],   # [combats with gems available, empty, full, gems]
        "pugno_def": [[0, 0, 0, 0], [0, 0, 0, 0]],
        "reactions": [0, 0], "mods": {}, "legal_actions": [0, 0], "decisions": [0, 0],
        "idle_turns": [0, 0], "idle3_turns": [0, 0], "turns": [0, 0],
        "lives_lost": [{}, {}], "life_at_round6": None, "awaken_round": [None, None],
        "rim_used": [0, 0], "cards_played": [{}, {}], "drawn": [{}, {}], "leader_free_rim": [{}, {}], "stanca_removed": [0, 0], "turns_both022": [0, 0], "atk_leader_both022": [0, 0], "guard_stored": [0, 0],
        # R-005, metriche M1-M14 (indice = giocatore che difende per M1-M3, che attacca per M4-M5)
        "react_avail": [0, 0], "react_decisive": [0, 0],                 # M1, M2
        "react_scar": [0, 0], "react_scar_life": [0, 0],                 # M3
        "decided_pre": [0, 0],                                           # M4
        "hunt": [0, 0], "hunt_ready": [0, 0], "hunt_rotated": [0, 0],    # M5
        "target_leader": [0, 0],
        "unit_turns": [0, 0], "unit_idle": [0, 0],                       # M6
        "opp_repeat": [0, 0],                                            # M7
        "double_gems": [0, 0],                                           # M8
        "opp_elig": [0, 0], "opp_elig_impeto": [0, 0], "opp_impeto": [0, 0],   # M9
        "activations": [{}, {}],                                         # M11
        "leader_act_side": [{"base": 0, "awakened": 0}, {"base": 0, "awakened": 0}],   # R-031: M11 del Leader per lato
        "removals": [0, 0],                                              # M12
        "life_costs": [0, 0],                                            # M14
        # R-012 (E-020): uso delle carte e contatori
        "leader_attacks": [0, 0], "leader_on_attack": [0, 0],
        "hits_by": [{}, {}], "kills_by": [{}, {}],                       # colpi a segno sul Leader / Unità sconfitte, per attaccante
        "furia_bonus_combats": [0, 0], "scudo_atk2": [0, 0],
        "act_then_hit": [{}, {}],                                        # ⟳ del Leader seguita da un colpo a segno nello stesso turno
        "first_hit_round": [None, None], "peak2": [0, 0],                # M13 picco: Forza massima a 2 gemme
        "solo_unit_turns": [0, 0], "caccia_leader_atk": [0, 0],          # R-013
        "fa_alta_wins": [0, 0], "fa_alta_by": [{}, {}],                  # R-017: scontri vinti con Forza d'attacco ≥ FA_ALTA
        # Q-026 M5: Rimarginare e costi per round, costo scelto
        "rim_round": [{}, {}], "life_costs_round": [{}, {}],
        "cost_paid": [{}, {}],                                           # "<carta> vita" / "<carta> stanca": costo pagato, per carta
        # R-026 (Q-027): rimozioni per fonte, sacrifici, recuperi
        "removals_src": [{}, {}],                                        # "sconfiggi" / "caccia" / "rimbalzo" su Unità avversarie, "sacrificio" delle tue
        "sacrifices": [0, 0], "recovers": [0, 0],
        "react_legal": [0, 0],                                           # R-027 P9b: scontri difesi con una Reazione giocabile (costo e play_if)
        "react_diag": [{}, {}],
        # R-027 P7: Unità con Scudo (solo lettura): opposizioni, opposizioni ripetute nel turno, rimozioni subite per fonte
        "scudo_opp": [0, 0], "scudo_opp_rep": [0, 0],
        "scudo_rimossa": [{}, {}],      # del proprietario: "scontro" / "caccia" / "attacco" / "sconfiggi" / "rimbalzo" / "sacrificio"
        # R-028 (Q-028): contatori di ritmo (solo lettura, non cambiano le partite)
        # 1.1 (Q-040): uso delle meccaniche (solo lettura)
        "react_by": [{}, {}],           # "<carta>|hand" / "<carta>|scar": Reazioni pagate, per carta e origine
        "brace_persa": [0, 0],          # Brace non spesa e non diventata Guardia, nella Fine
        "brace_presa": [0, 0],          # Brace presa nel Ripristino
        "ferita_gemme": [0, 0],         # Q-033: gemme prese perdendo Vita
        "slancio_gemme": [0, 0],        # Q-033: gemme prese colpendo l'avversario
        "cicatrici_spese": [0, 0],      # Q-033: Cicatrici dritte spese come gemma
        "reazioni_scontate": [0, 0],    # Q-034: Reazioni con 1 gemma pagata da una carta
        "spezza": [{}, {}],             # Q-034: Reliquie spezzate, in fase principale o in C4
        "rianimate": [0, 0], "sigilli": [0, 0],   # Q-034 F8/F9
        "setacci": [0, 0], "congedi": [0, 0], "attizza_sola": [0, 0],
        "fianco": [{}, {}], "risonanze": [{}, {}], "cenere": [{}, {}],   # Q-035
        "modi": [{}, {}],
        "potenziate": [{}, {}],
        "richiamo": [{}, {}],           # Q-035 giro 27: carte giocate con lo sconto di Richiamo         # Q-035 giro 23: carte Potenziate
        "eco": [{}, {}],                # Q-035 giro 19: carte rigiocate con Eco               # Q-035 giro 16: "<carta>|<modo>" scelto (Tattiche modali e Ingresso a scelta)
        "stirpe": [{}, {}],             # Q-035 giro 8: "<razza>|<carta>|accesa" / "|spenta", ogni volta che una Stirpe conta
        "scia": [{}, {}],               # Q-034: carte con Scia giocate a Scia accesa / spenta              # Q-034 giro 5: Setaccio usato
        "ritmo": [{}, {}],              # per turno del giocatore attivo: turni, blocc, piena, piena_blocc, giocata, r13, r13_attivo, bruciate
        "vite_round": [],               # (Vite G1, Vite G2) all'inizio di ogni round
        "zero_round": [None, None],     # round in cui il Leader arriva a 0 Vite la prima volta
        "unit_noatk": [0, 0], "unit_noatk_opp": [0, 0],   # Unità Pronte che non attaccano; di queste, quelle che poi si oppongono
        "breccia": [0, 0],              # Vite tolte da Breccia
        "breccia_by": [{}, {}],         # per carta: "<cid>|tent" (ha battuto chi si opponeva), "<cid>|ok" (Vita tolta), "<cid>|ok_pari" (Vita tolta nella sconfitta reciproca)
        "fa_alta_r6": [0, 0],           # R-017 entro il round 6                                          # R-027 P9b: "<fonte>|<livello>|<gemme|zero>" per scontro difeso
    }


class GameState:
    def __init__(self, rules=B0):
        self.r = rules
        self.p = [None, None]
        self.active = G1
        self.phase = "main"
        self.combat = None
        self.round = 0
        self.winner = None
        self.end_reason = None
        self.next_uid = 1
        self.rng = random.Random()
        self.stats = new_stats()
        self.log = None
        self.crep = {}
        self.track = None           # stato delle metriche M6/M7 (solo la partita vera, non i cloni)
        self.burned = False         # R-028: Bruciare già usato in questo turno
        self.risonati = set()       # Q-035: carte la cui Risonanza è già scattata in questo turno
        self.passati = []           # Q-035 passaggio unico: carte Attizzate in questo turno (non tornano nello stesso turno)
        self.raddrizzate = set()    # Q-035: Unità già raddrizzate da un effetto in questo turno
        self.reliquie_usate = set()  # Q-035 giro 15: ⟳ delle Reliquie usate in questo turno
        self.eco_usato = False       # Q-035 giro 19: Eco già usato in questo turno
        self.richiamo_usato = False   # Q-035 giro 27: sconto di Richiamo già usato in questo turno
        self._rich = None            # Q-035 giro 27: Richiamo deciso quando si sceglie la giocata (prima di Congedo o sacrifici)
        self.giocate_turno = 0       # Q-035 giro 27: carte giocate in questo turno
        self.tipi_turno = set()      # Q-035 giro 28: tipi di carta giocati in questo turno
        self.potenziato = False      # Q-035 giro 23: Potenziare già usato in questo turno
        self.fresche = set()        # Q-035 giro 6, Fresca: (owner, uid) entrate dopo l'ultimo turno del proprietario
        self.entrate = set()        # Q-035 giro 5: Unità entrate in questo turno (condizione stirpe_turno)
        self.rsconto = False        # Q-034: sconto della Reazione già usato in questo turno
        self.setacciato = False     # Q-034 giro 5: Setaccio già usato in questo turno
        self.sfregiato = False      # Q-033: Cicatrice che paga già usata in questo turno
        self.rimmed = False         # 1.1 (Q-032): Rimarginare già usato in questo turno (solo con rim_ruota falso)
        self.ferite = [0, 0]        # Q-033: gemme posate sulle Cicatrici nate nel turno avversario (ferita_brace "tutte")
        self.first_kw = {}          # R-031: parola chiave -> uid della prima Unità con essa che ha attaccato in questo turno
        self.pending = None         # R-028: carta in gioco in attesa della carta da bruciare (cid, bersaglio, piano)
        self._turn = None           # R-028: contatori del turno in corso (solo la partita vera)

    # ------------------------------------------------------------------ basics
    def clone(self):
        s = GameState.__new__(GameState)
        s.r = self.r
        s.p = [self.p[0].clone(), self.p[1].clone()]
        s.active, s.phase, s.round = self.active, self.phase, self.round
        s.combat = self.combat.clone() if self.combat else None
        s.winner, s.end_reason, s.next_uid = self.winner, self.end_reason, self.next_uid
        s.burned, s.pending, s._turn = self.burned, self.pending, None
        s.risonati = set(self.risonati)
        s.passati = list(self.passati)
        s.raddrizzate = set(self.raddrizzate)
        s.reliquie_usate = set(self.reliquie_usate)
        s.eco_usato = self.eco_usato
        s.richiamo_usato = self.richiamo_usato
        s._rich = self._rich
        s.giocate_turno = self.giocate_turno
        s.tipi_turno = set(self.tipi_turno)
        s.potenziato = self.potenziato
        s.fresche = set(self.fresche)
        s.entrate = set(self.entrate)
        s.rimmed = self.rimmed
        s.sfregiato = self.sfregiato
        s.rsconto = self.rsconto
        s.setacciato = self.setacciato
        s.ferite = list(self.ferite)
        s.first_kw = dict(self.first_kw)
        s.rng = random.Random(self.rng.random())
        s.stats = None
        s.log = None
        s.track = None
        s.crep = {}
        return s

    @property
    def over(self):
        return self.end_reason is not None

    def say(self, msg):
        if self.log is not None:
            self.log.append(msg)

    def stat_add(self, key, q, sub=None, n=1):
        if self.stats is None:
            return
        if sub is None:
            self.stats[key][q] += n
        else:
            d = self.stats[key][q]
            d[sub] = d.get(sub, 0) + n
            if key == "activations" and sub in (self.p[q].leader, LEADERS[self.p[q].leader].id):
                self.stats["leader_act_side"][q]["awakened" if self.p[q].awakened else "base"] += n   # R-031

    def decider(self):
        if self.over:
            return None
        if self.phase in ("main", "impeto", "pugno_att", "brucia", "fianco_att"):
            return self.active
        return 1 - self.active

    def unit(self, q, uid):
        for u in self.p[q].units:
            if u.uid == uid:
                return u
        return None

    def describe(self, q, ref):
        if ref == "L":
            return f"Leader {LEADERS[self.p[q].leader].name}"
        u = self.unit(q, ref)
        return f"{CARDS[u.cid].name}#{ref}" if u else f"#{ref}"

    def lose(self, q, reason):
        if self.over:
            return
        self.winner = 1 - q
        self.end_reason = reason
        self.say(f"*** P{q+1} perde ({reason})")

    # ------------------------------------------------------------------ derived values
    def saldo_cap(self):
        return self.r.saldo_late if self.round >= self.r.saldo_late_round else self.r.saldo

    def alle_corde(self, q):
        n = len(self.p[q].life)
        return n == 0 or (self.round >= self.r.corde_one_life_round and n <= 1)

    def leader_abilities(self, q):
        pl = self.p[q]
        return LEADERS[pl.leader].side(pl.awakened)

    def sources(self, q, units=None):
        """[(source id, ability)] of q's Leader and Relics, plus the Units' abilities (units="all")
        or only their auras (units="aura"). "stack": false enters once per card id (N2)."""
        pl = self.p[q]
        out = [(pl.leader, ab) for ab in self.leader_abilities(q)]
        out += [(r, ab) for r in pl.relics for ab in CARDS[r].abilities]
        if units:
            out += [(u.cid, ab) for u in pl.units for ab in CARDS[u.cid].abilities
                    if units == "all" or "applies_to" in ab]
        if any(ab.get("stack") is False for _, ab in out):
            seen, res = set(), []
            for sid, ab in out:
                if ab.get("stack") is False:
                    if (sid, id(ab)) in seen:
                        continue
                    seen.add((sid, id(ab)))
                res.append((sid, ab))
            out = res
        return out

    def static_sources(self, q):
        return [ab for _, ab in self.sources(q)]

    def static_sum(self, q, name):
        total = 0
        for sid, ab in self.sources(q, "all"):
            if ab.get("static") == name and self.cond_ok(q, ab.get("if"), {"self": sid}):
                total += self.num(ab["value"], q)
        return total

    def modifier(self, q, name, default):
        for ab in self.leader_abilities(q):
            if ab.get("modifier") == name:
                return ab.get("value", default)
        return default

    def guard_max(self, q):
        g = self.r.guard_max_awakened if self.p[q].awakened else self.r.guard_max
        g += self.static_sum(q, "guard_max")
        if self.alle_corde(q):
            g += self.r.guard_alle_corde_bonus
        for sid, ab in self.sources(q, "all"):             # tetto ("cap"), applicato per ultimo
            if ab.get("static") == "guard_max" and "cap" in ab and self.cond_ok(q, ab.get("if"), {"self": sid}):
                g = min(g, ab["cap"])
        return g

    def furia(self, q):
        return len(self.p[q].scars) + self.static_sum(q, "furia_bonus")

    def parata_per_gemma(self, q):
        for ab in self.leader_abilities(q):
            if ab.get("static") == "parata_per_gemma":
                return ab["value"]
        return self.r.parata_per_gemma

    def num(self, v, q=None):
        if isinstance(v, dict):                             # valori dinamici
            if "scars" in v:                                # {"scars": "own"|"opp"}
                return len(self.p[q if v["scars"] == "own" else 1 - q].scars)
            if "discard" in v:                              # Q-034 giro 8, "per ogni": {"discard": tipo|"any", "max": N}
                k = sum(1 for c in self.p[q].discard if v["discard"] == "any" or CARDS[c].type == v["discard"])
                return min(k, v["max"]) if "max" in v else k
            if "n" in v:                                    # {"n": 2, "plus": 1, "if": [...]}
                return self.num(v["n"], q) + (self.num(v.get("plus", 0), q) if self.cond_ok(q, v.get("if"), {}) else 0)
            raise ValueError(f"valore dinamico sconosciuto: {v}")
        if isinstance(v, str):
            neg = v.startswith("-")
            name = v.lstrip("-@")
            v = getattr(self.r, name)
            return -v if neg else v
        return v

    def scia_depth(self, kind):
        """Q-034: how many cards on top of the Scarti a Scia of this type reads (giro 11: Reazioni may read more)."""
        if kind == "reaction" and self.r.scia_profondita_reazione:
            return self.r.scia_profondita_reazione
        return max(1, self.r.scia_profondita)

    def cond_ok(self, q, conds, ctx):
        for c in conds or ():
            (k, v), = c.items()
            if k == "furia" and self.furia(q) < v:
                return False
            if k == "scars_ge" and len(self.p[q].scars) < v:
                return False
            if k == "awakened" and self.p[q].awakened != v:
                return False
            if k == "attacking" and (ctx.get("attacker_uid") == ctx.get("self")) != v:   # Q-035: anche "attacking": false
                return False
            if k == "pugno_ge" and ctx.get("pugno", -1) < v:
                return False
            if k == "no_own_gems" and (ctx.get("impegno") == 0) != v:  # R-026: nessuna gemma nel tuo impegno in C4
                return False
            if k == "deck_nonempty" and bool(self.p[q].deck) != v:
                return False
            if k == "target_is_unit" and (ctx.get("target_uid") is not None) != v:
                return False
            if k == "opposing":
                # Unità: è lei a opporsi; Reliquia o Leader del difensore (statiche combat): si oppone una tua Unità
                me, opp = ctx.get("self"), ctx.get("opposer_uid")
                ok = opp is not None and (me == opp or (me is not None and not isinstance(me, int) and me != "L"
                                                      and ctx.get("role") == "defense")
                                          or (me is None and ctx.get("react_src") is not None))  # Q-034: in una Reazione
                                                                                                # = si oppone una tua Unità
                if ok != v:
                    return False
            if k == "react_from_scars" and (ctx.get("react_src") == "scar") != v:
                return False
            if k == "hunted_ready" and ctx.get("hunted_ready") != v:
                return False
            if k == "survived" and ctx.get("survived", True) != v:   # chi ha sconfitto è ancora in gioco
                return False
            if k == "attacker_has":
                cid = ctx.get("attacker_cid")
                if cid is None or not CARDS[cid].has(KW_ALIAS.get(v, v)):
                    return False
            if k == "target_has":                           # R-031: bersaglio finale (preda o chi si oppone)
                tid = ctx.get("target_uid")
                tu = self.unit(1 - self.active, tid) if tid is not None else None
                if tu is None or not CARDS[tu.cid].has(KW_ALIAS.get(v, v)):
                    return False
            if k == "first_attack_kw":                      # R-031: l'attaccante è la prima Unità con v che attacca nel turno
                att = ctx.get("attacker_uid")
                if att is None or att == "L" or self.first_kw.get(KW_ALIAS.get(v, v)) != att:
                    return False
            if k == "scia":                                 # Q-034: la carta in cima ai tuoi Scarti è di quel tipo
                dis = self.p[q].discard[-self.scia_depth(v):]     # Q-034 giri 9 e 11: quante carte in cima guarda
                if not any(CARDS[c].type == v for c in dis):
                    return False
            if k == "stirpe":                               # Q-035: controlli un'altra Unità della stessa razza
                me = ctx.get("fianco", ctx.get("self"))     # Q-035 giro 13: nel Fianco conta chi fa Fianco
                mu = self.unit(q, me) if me not in (None, "L") else None
                race = CARDS[mu.cid].race if mu else ctx.get("race", "")
                has = bool(race) and any(CARDS[u.cid].race == race for u in self.p[q].units if mu is None or u.uid != mu.uid)
                if has != bool(v):
                    return False
            if k == "stirpe_turno":                         # Q-035 giro 5: un'altra tua Unità della sua razza entrata nel turno
                mu = self.unit(q, ctx.get("self")) if ctx.get("self") not in (None, "L") else None
                has = bool(mu and CARDS[mu.cid].race) and any(
                    CARDS[u.cid].race == CARDS[mu.cid].race and u.uid != mu.uid and u.uid in self.entrate for u in self.p[q].units)
                if has != bool(v):
                    return False
            if k == "units_le_opp" and (len(self.p[q].units) <= len(self.p[1 - q].units)) != bool(v):
                return False
            if k == "played_cost_ge" and ctx.get("played_cost", -1) < v:
                return False
            if k == "has_race" and not any(CARDS[u.cid].race == v for u in self.p[q].units):   # Q-035 giro 29
                return False
            if k not in CONDS:
                raise ValueError(f"condizione sconosciuta in v0.2: {k}")
        return True

    def matches(self, q_unit, u, sel, ctx=None, chooser=None):
        """chooser: who reads the selector (dynamic values, "if"); default the Unit's owner."""
        ch = q_unit if chooser is None else chooser
        if "any" in sel:                                    # unione di selettori, dopo le chiavi comuni
            rest = {k: v for k, v in sel.items() if k != "any"}
            return self.matches(q_unit, u, rest, ctx, chooser) and \
                any(self.matches(q_unit, u, s2, ctx, chooser) for s2 in sel["any"])
        if "if" in sel and not self.cond_ok(ch, sel["if"], ctx or {}):
            return False
        c = CARDS[u.cid]
        for k in sel:
            if k not in SEL_KEYS:
                raise ValueError(f"chiave di selettore sconosciuta in v0.2: {k}")
        if "cost_le" in sel and c.cost > self.num(sel["cost_le"], ch):
            return False
        if "ready" in sel and u.ready != sel["ready"]:
            return False
        if "power_le" in sel and self.unit_power(q_unit, u, outside=True) > self.num(sel["power_le"], ch):
            return False
        if "keyword" in sel and not c.has(KW_ALIAS.get(sel["keyword"], sel["keyword"])):
            return False
        if sel.get("attacker") and (ctx or {}).get("attacker_uid") != u.uid:
            return False
        return True

    def unit_power(self, q, u, ctx=None, trace=None, outside=False):
        """Printed Forza + static bonuses. ctx (during a combat): see combat_ctx; "pugno" = gems
        committed by the Unit's side (Parata only for the defender). trace: list of (q, source)
        of conditional bonuses that applied (metrica M11). outside: "Forza attuale" of the
        filters (Q-015 S-4, R-009 T-9) = printed + auras without combat conditions; the Unit's
        own conditional bonuses (Furia, "in questo scontro") are combat bonuses and don't count."""
        ctx = dict(ctx or {}, self=u.uid)
        c = CARDS[u.cid]
        p = c.power
        for ab in c.abilities:
            if outside and ab.get("if"):
                continue
            if ab.get("static") == "power" and "applies_to" not in ab and self.cond_ok(q, ab.get("if"), ctx):
                p += self.num(ab["value"], q)
                if trace is not None and ab.get("if"):
                    trace.append((q, u.cid))
        for sid, ab in self.sources(q, "aura"):
            if ab.get("static") == "power" and "applies_to" in ab:
                sel = ab["applies_to"]
                if outside and (sel.get("attacker") or any(set(c2) & COMBAT_CONDS for c2 in ab.get("if") or [])):
                    continue
                if sel.get("side", "own") == "own" and self.matches(q, u, sel, ctx) and self.cond_ok(q, ab.get("if"), ctx):
                    p += self.num(ab["value"], q)
                    if trace is not None and (ab.get("if") or sel.get("attacker")):
                        trace.append((q, sid))
        return p

    def leader_power(self, q, ctx=None):
        p = self.r.leader_power_awakened if self.p[q].awakened else self.r.leader_power
        if ctx and ctx.get("attacker_uid") == "L":
            for ab in self.static_sources(q):
                sel = ab.get("applies_to")
                if ab.get("static") == "power" and sel and sel.get("attacker") and set(sel) <= {"side", "attacker"} \
                        and sel.get("kind") != "unit" \
                        and self.cond_ok(q, ab.get("if"), dict(ctx, self="L")):
                    p += self.num(ab["value"], q)
        return p

    # ------------------------------------------------------------------ Vita
    def lose_life(self, q, source, ignore_saldo=False):
        pl = self.p[q]
        if not pl.life:
            return False
        if not ignore_saldo and pl.fresh() >= self.saldo_cap():
            return False
        pl.scars.append([pl.life.pop(), not ignore_saldo, source])
        self.stat_add("lives_lost", q, source)
        fb = self.r.ferita_brace                                       # Q-033: il sangue alimenta la Fornace
        if fb and source != "crepuscolo" and (source == "costo" or fb == "tutte"):
            if q == self.active:
                self.p[q].brace += 1
            else:
                self.ferite[q] += 1
            self.stat_add("ferita_gemme", q)
        if self.r.slancio and q != self.active and source in ("attacco", "attacco_leader"):
            self.p[self.active].brace += 1                                 # Q-033: lo slancio dell'attacco
            self.stat_add("slancio_gemme", self.active)
        if not pl.life and self.stats is not None and self.stats["zero_round"][q] is None:
            self.stats["zero_round"][q] = self.round                       # R-028
        self.say(f"    P{q+1} perde 1 Vita ({source}): restano {len(pl.life)}")
        return True

    def can_pay_life(self, q, n, floor=0):
        pl = self.p[q]
        return len(pl.life) - n >= max(floor, 0) and pl.fresh() + n <= self.saldo_cap()

    def draw(self, q, n=1):
        pl = self.p[q]
        vuoto = False
        for _ in range(n):
            if pl.deck:
                pl.hand.append(pl.deck.pop())
                self.stat_add("drawn", q, pl.hand[-1])          # E-000: carte viste
            elif self.r.mazzo_vuoto_innocuo:                 # Q-035 giro 37: niente pesca, niente danno
                return
            elif vuoto and self.r.mazzo_vuoto_per_turno:     # Q-035 giro 3: una sola perdita per pesca
                return
            elif not pl.life:
                self.lose(q, "mazzo_vuoto")
                return
            else:
                vuoto = True
                self.lose_life(q, "mazzo_vuoto")

    def state_checks(self):
        for q in (G1, G2):
            pl = self.p[q]
            if not pl.awakened and len(pl.life) <= self.r.awaken_at_life:
                pl.awakened = True
                if self.stats is not None and self.stats["awaken_round"][q] is None:
                    self.stats["awaken_round"][q] = self.round
                self.say(f"    P{q+1}: il Leader si Risveglia")

    # ------------------------------------------------------------------ setup / turn
    def setup(self, leader1, deck1, leader2, deck2, seed=None, mulligan=None):
        self.rng = random.Random(seed)
        for q, (lid, deck) in enumerate(((leader1, deck1), (leader2, deck2))):
            pl = Player(lid)
            pl.deck = list(deck)
            self.rng.shuffle(pl.deck)
            self.p[q] = pl
            self.draw(q, self.r.hand)
            (mulligan or default_mulligan)(self, q)
            if q == G2:
                self.draw(q, self.r.g2_hand_extra)
            for _ in range(LEADERS[lid].life or self.r.life):         # R-032: Vite per Leader
                pl.life.append(pl.deck.pop())
        self.active = G1
        if self.stats is not None:
            self.track = {"seen": set(), "attacked": set(), "opposed": set(), "cand": [set(), set()], "stancate": set()}
        self.begin_turn()
        return self

    def begin_turn(self):
        """Ripristino (7) and Pesca (8)."""
        a = self.active
        pl = self.p[a]
        if a == G1:
            self.round += 1
            if self.round > self.r.max_rounds:
                self.end_reason = "non_conclusa"
                return
            if self.round == 7 and self.stats is not None:
                self.stats["life_at_round6"] = (len(self.p[0].life), len(self.p[1].life))
            if self.stats is not None:
                self.stats["vite_round"].append((len(self.p[0].life), len(self.p[1].life)))   # R-028
        self.say(f"--- Round {self.round}, P{a+1} | Vite {len(self.p[0].life)}-{len(self.p[1].life)}")
        if a == G1 and self.round == self.r.crepuscolo_round:   # Q-019: diagnostica al primo controllo
            lv = (len(self.p[G1].life), len(self.p[G2].life))
            # Q-022: update, non riassegnazione: prima i dati dei R13–14 (atk, hits, guard) si perdevano qui
            self.crep.update({"r15_lives": lv, "pareggio": self.alle_corde(G1) and self.alle_corde(G2)})
        if a == G1 and self.round == self.r.crepuscolo_round + 1:
            self.crep["vivo_r16"] = True
        if self.round >= self.r.crepuscolo_round:          # 7b
            if self.r.crepuscolo_simultaneo:                # Q-019 B: nel Ripristino di G1, per entrambi
                if a == G1:
                    self._crepuscolo_both()
                    if self.over:
                        return
            else:
                if self.alle_corde(a):
                    self.lose(a, "crepuscolo")
                    return
                for _ in range(self.r.crepuscolo_loss):
                    self.lose_life(a, "crepuscolo", ignore_saldo=True)
        pl.guard = 0                                        # 7c
        self.burned = False                                 # R-028: Bruciare, una volta per turno
        self.risonati = set()                               # Q-035: Risonanza, una volta per turno per carta
        self.passati, self.raddrizzate, self.entrate = [], set(), set()
        self.reliquie_usate = set()                         # Q-035 giro 15: ⟳ delle Reliquie usate in questo turno
        self.eco_usato = False                              # Q-035 giro 19: Eco, una volta per turno
        self.richiamo_usato, self.giocate_turno = False, 0   # Q-035 giro 27: Richiamo
        self.tipi_turno = set()
        self.potenziato = False                             # Q-035 giro 23: Potenziare, una volta per turno
        self.fresche = {f for f in self.fresche if f[0] != a}   # Q-035 giro 6: le tue Unità non sono più Fresche
        self.rimmed = False                                 # Q-032: Rimarginare, una volta per turno se non ruota
        self.sfregiato = False                              # Q-033: Cicatrice che paga, una volta per turno
        self.rsconto = False                                # Q-034: sconto della Reazione, una volta per turno
        self.setacciato = False
        self.first_kw = {}                                  # R-031: primi attacchi per parola chiave, per turno
        if self.r.raddrizzo == "ripristino":                # 7d
            self._straighten(a)
        pl.brace = min(self.round + self.r.brace_base, self.r.brace_max)   # 7e (Q-034 giro 12: brace_base)
        if self.ferite[a]:                                  # Q-033: le gemme sulle Cicatrici entrano nella Brace
            pl.brace += self.ferite[a]
            self.ferite[a] = 0
        if a == G2 and self.round == 1:
            pl.brace += self.r.scintilla_g2_gems
        if a == G2 and (self.round == self.r.scintilla_extra_round or self.round in self.r.scintilla_extra_rounds):
            pl.brace += self.r.scintilla_extra_gems
        self.stat_add("brace_presa", a, n=pl.brace)
        self.state_checks()
        if not (a == G1 and self.round == 1):               # 8
            n = self.r.pesca_turno if self.r.pesca_turno_dal <= self.round and (not self.r.pesca_turno_fino or self.round <= self.r.pesca_turno_fino) else 1   # Q-035 giro 2: leva pesca_turno
            if self.r.ricarica_mano and len(self.p[a].hand) <= self.r.ricarica_soglia:   # Q-035 giro 15: ricarica a mano corta
                n += self.r.ricarica_mano
            self.draw(a, n)
        self.state_checks()
        self.phase = "main"
        if self.stats is not None and self.round >= self.r.crepuscolo_round - 1:   # Q-022 (critico): stato a inizio turno
            if self.alle_corde(G1) and self.alle_corde(G2) and len(self.p[G1].life) == len(self.p[G2].life):
                self.crep.setdefault("pari_inizio", []).append((self.round, a))
        if self.stats is not None:
            self.stats["turns"][a] += 1
            if len(pl.units) == 1:
                self.stats["solo_unit_turns"][a] += 1          # R-013: una sola Unità in campo a inizio fase principale

    def _crepuscolo_both(self):
        """Q-019 B: one Crepuscolo check for both players, in G1's Ripristino. Whoever is Alle Corde loses;
        if both are, crepuscolo_spareggio decides (V024: fewer Lives loses, then the active player, G1;
        "primo_colpo": nobody loses here and the next hit on a Leader ends the game)."""
        corde = [q for q in (G1, G2) if self.alle_corde(q)]
        if len(corde) == 1:
            self.lose(corde[0], "crepuscolo")
            return
        if len(corde) == 2:
            sp = self.r.crepuscolo_spareggio
            if sp == "primo_colpo":
                self.say("    Crepuscolo: entrambi Alle Corde, decide il primo colpo")
                return
            if sp == "attivo":                              # §7.4: perde il giocatore attivo
                loser = self.active
            elif sp in ("vite_attivo", "vite_difensore"):  # meno Vite; a parità l'attivo o il difensore
                l0, l1 = len(self.p[G1].life), len(self.p[G2].life)
                tie = self.active if sp == "vite_attivo" else 1 - self.active
                loser = G1 if l0 < l1 else G2 if l1 < l0 else tie
            elif sp in ("vite_leader", "vite_ruotato"):   # Q-022 (nero, rosso): a Vite pari perde chi ha il Leader Pronto
                l0, l1 = len(self.p[G1].life), len(self.p[G2].life)
                r0, r1 = self.p[G1].l_ready, self.p[G2].l_ready
                tie = self.active if sp == "vite_leader" else 1 - self.active
                loser = (G1 if l0 < l1 else G2 if l1 < l0 else
                         G1 if (r0 and not r1) else G2 if (r1 and not r0) else tie)
            elif sp == "vite_guardia":                      # Q-022 (ponti): a Vite pari perde chi ha più Guardia, poi l'attivo
                l0, l1 = len(self.p[G1].life), len(self.p[G2].life)
                g0, g1 = self.p[G1].guard, self.p[G2].guard
                loser = (G1 if l0 < l1 else G2 if l1 < l0 else
                         G1 if g0 > g1 else G2 if g1 > g0 else self.active)
            elif sp == "mazzo":                             # meno carte nel mazzo, a parità l'attivo
                d0, d1 = len(self.p[G1].deck), len(self.p[G2].deck)
                loser = G1 if d0 < d1 else G2 if d1 < d0 else self.active
            elif sp == "cicatrici":                         # più Cicatrici, a parità l'attivo
                c0, c1 = len(self.p[G1].scars), len(self.p[G2].scars)
                loser = G1 if c0 > c1 else G2 if c1 > c0 else self.active
            else:
                raise ValueError(f"crepuscolo_spareggio sconosciuto: {sp}")
            if self.stats is not None:                      # Q-019: pari esatti a ogni controllo
                self.crep["spareggio"] = {"round": self.round, "vite": [len(self.p[G1].life), len(self.p[G2].life)],
                                          "perde": loser,
                                          "pronto": [self.p[G1].l_ready, self.p[G2].l_ready],     # Q-022
                                          "guardia": [self.p[G1].guard, self.p[G2].guard]}
            self.lose(loser, "crepuscolo")
            return
        for q in (G1, G2):
            for _ in range(self.r.crepuscolo_loss):
                self.lose_life(q, "crepuscolo", ignore_saldo=True)
                if self.over:
                    return

    def _lrot(self, q, how):
        """Q-022: come si è ruotato il Leader nei round finali (atk, abil, rim), per la diagnostica dello spareggio."""
        if self.round >= 13 and self.stats is not None:
            self.crep.setdefault("lrot", {}).setdefault(f"{self.round}-{q}", []).append(how)

    def _straighten(self, q):
        pl = self.p[q]
        pl.l_ready = True
        for u in pl.units:
            u.ready = True

    def end_turn(self):
        """Fine (10)."""
        a = self.active
        pl = self.p[a]
        if self.stats is not None and self.round > self.r.no_attack_round:
            idle = sum(1 for u in pl.units if u.ready)
            if idle:
                self.stats["idle_turns"][a] += 1
            if idle >= 3:
                self.stats["idle3_turns"][a] += 1
        if self.track is not None:                          # M6: ferma = Pronta, non attacca e non si oppone
            tr = self.track
            self.stats["unit_idle"][1 - a] += len(tr["cand"][1 - a] - tr["opposed"])
            self.stats["unit_noatk"][1 - a] += len(tr["cand"][1 - a])                   # R-028: non ha attaccato ...
            self.stats["unit_noatk_opp"][1 - a] += len(tr["cand"][1 - a] & tr["opposed"])   # ... e poi si è opposta
            tr["cand"][1 - a] = set()
            if self.round > self.r.no_attack_round:
                self.stats["unit_turns"][a] += len(tr["seen"])
                tr["cand"][a] = {u.uid for u in pl.units if u.ready and u.uid in tr["seen"]} - tr["attacked"]
            tr["seen"], tr["attacked"], tr["opposed"], tr["stancate"] = set(), set(), set(), set()
            tr.pop("lead_act", None)
            if self.both_022(a):
                self.stat_add("turns_both022", a)              # R-009 #6
        for u in pl.units:                                  # Q-035: dal prossimo turno può attaccare
            u.nuova = False
        stored = min(pl.brace, self.guard_max(a))           # 10b
        if self.r.guardia_stop_round and self.round >= self.r.guardia_stop_round:
            stored = 0                                      # Q-019 C
        self.stat_add("brace_persa", a, n=pl.brace - stored)
        pl.guard = stored
        if a == G2 and self.round == 1:
            pl.guard += self.r.scintilla_guardia_g2          # oltre il massimo, per gli attacchi di G1 nel round 2
        pl.brace = 0
        self.stat_add("guard_stored", a, n=stored)
        if self.round >= 13 and self.stats is not None:     # Q-019: Guardia formata nei round finali
            self.crep.setdefault("guard", {})[f"{self.round}-{a}"] = pl.guard
        if self.r.raddrizzo == "fine":                      # 10c
            self._straighten(a)
        for q in (G1, G2):                                  # 10d
            for sc in self.p[q].scars:
                sc[1] = False
        if len(pl.hand) > self.r.hand_limit:                # 10e
            pl.hand.sort(key=lambda c: CARDS[c].cost)
            while len(pl.hand) > self.r.hand_limit:
                pl.discard.append(pl.hand.pop())
                self.say(f"    P{a+1} scarta {CARDS[pl.discard[-1]].name}: mano oltre {self.r.hand_limit}")
        self.state_checks()
        self.active = 1 - a
        self.combat = None
        self.begin_turn()

    # ------------------------------------------------------------------ legal actions
    def legal_actions(self):
        if self.over:
            return []
        ph = self.phase
        a, d = self.active, 1 - self.active
        if ph == "main":
            return self._main_actions()
        if ph == "brucia":                                  # R-028: quale carta brucia (ogni carta è un'azione a sé)
            rest = list(self.p[a].hand)
            rest.remove(self.pending[0])
            return [("brucia", cid) for cid in sorted(set(rest))]
        if ph in ("impeto", "pugno_att"):
            return [("gems", k) for k in range(self.p[a].brace + 1)]
        if ph in ("fianco_att", "fianco_def"):              # Q-035
            q = a if ph == "fianco_att" else d
            return [("fianco", None)] + [("fianco", uid) for uid in self.fianco_options(q)]
        if ph in ("oppose", "oppose_after"):
            return [("no_oppose",)] + [("oppose", uid) for uid in self.opposer_options()]
        if ph == "pugno_def":
            return self._parry_options(d)
        if ph == "risposta":
            return ([("oppose", uid) for uid in self.opposer_options()] + self._parry_options(d))
        return []

    def opposer_options(self):
        """C2: ready Units of the defender, except the Unit hunted with Caccia."""
        hunted = self.combat.hunted if self.combat else None
        d = 1 - self.active
        return [u.uid for u in self.p[d].units if u.ready and u.uid != hunted and (d, u.uid) not in self.fresche]

    def reaction_options(self, d):
        pl = self.p[d]
        out, seen = [], set()
        for src, pile in (("hand", pl.hand), ("scar", [sc[0] for sc in pl.scars if not sc[1]]),
                          ("relic", [r for r in pl.relics if CARDS[r].react])):     # Q-034: Spezza in C4
            for cid in pile:
                if (CARDS[cid].type == "reaction" or src == "relic") and (cid, src) not in seen:
                    seen.add((cid, src))
                    out.append((cid, src))
        return out

    def _parry_options(self, d):
        g = self.p[d].guard
        acts = [("parry", k, None) for k in range(g + 1)]
        for r0 in self.reaction_options(d):
            # Q-034: la Cicatrice che para è una scelta: (cid, src) paga tutto in gemme, (cid, src, cicatrice) ne paga 1 con quella
            for r in [r0] + [r0 + (p,) for p in self.react_payers(*r0)]:
                for k in range(self.react_cost(*r), g + 1):
                    if self.react_paid(r, k, self.combat.opposer if self.combat else None):
                        acts.append(("parry", k, r))
        return acts

    def eco_extra(self):
        """Q-035 giro 31: gemme in più di una giocata con Eco."""
        return self.r.eco_costo if self.r.eco_extra < 0 else self.r.eco_extra

    def _unit_modes(self, a, c):
        """Q-035 giro 16, Ingresso a scelta: un'Unità con play.modes entra con uno dei modi, a scelta.
        Se nessun modo ha effetto entra senza (None)."""
        modes = (c.play or {}).get("modes")
        if not modes:
            return [None]
        out = [("modo", i, t) for i, sp in enumerate(modes) if self._mode_does_something(a, sp)
               for t in self._targets(a, sp.get("target"), sp.get("do"))]
        return out or [None]

    def _mode_does_something(self, a, sp):
        """Q-034: a Tactic (or a mode) can't be played to no effect. Always for Esumare / Stritola una Reliquia / Sigilla;
        with no_giocate_a_vuoto (1.3) also for Riprendi, pescate and ops whose condition (e.g. Scia) is off."""
        ops = sp.get("do", [])
        if not self.cond_ok(a, sp.get("if"), {}):           # Q-035 giro 29: modo che si apre solo con una condizione
            return False
        if "target" in sp:
            return True
        full = self.r.no_giocate_a_vuoto
        if not full and any(o["op"] not in ("reanimate", "defeat_relic", "seal") for o in ops):
            return True
        ctx = {"chosen": None, "chosen_owner": a}
        for o in ops:
            if full and not self.cond_ok(a, o.get("if"), ctx):
                continue
            k = o["op"]
            if k == "reanimate":
                if len(self.p[a].units) < self.r.max_units \
                        and self.recover_choice(a, dict(o.get("sel", {}), kind="unit")) is not None:
                    return True
            elif k == "defeat_relic":
                cl = o.get("sel", {}).get("cost_le")
                if any(cl is None or CARDS[r].cost <= self.num(cl, a) for r in self.p[1 - a].relics):
                    return True
            elif k == "seal":
                if self.p[1 - a].discard:
                    return True
            elif k == "recover":
                if self.recover_choice(a, o.get("sel", {})) is not None:
                    return True
            elif k == "draw":
                if self.p[a].deck:
                    return True
            else:
                return True
        return False

    def react_cost(self, cid, src="hand", payer=None):
        """Gems the Reaction costs; from a Scar, reazione_da_cicatrice_costo more (R-027 P9b: -1), never under react_min_cost.
        Q-034: with reazione_paga, 1 gem less when a Scar (or a card in hand) can pay it."""
        if src == "relic":
            return self.r.spezza_c4_costo                   # Q-034: Spezza in C4 (0 = gratis; 1 = una gemma come una Reazione)
        base = max(CARDS[cid].cost + (self.r.reazione_da_cicatrice_costo if src == "scar" else 0), self.r.react_min_cost)
        return base - (base >= 1 and payer is not None)

    def react_payers(self, cid, src):
        """Q-034: the cards that can pay 1 gem of the Reaction (straight Scars, or hand cards), one per distinct card."""
        if src == "relic" or not self.r.reazione_paga or self.rsconto:
            return []
        base = max(CARDS[cid].cost + (self.r.reazione_da_cicatrice_costo if src == "scar" else 0), self.r.react_min_cost)
        if base < 1:
            return []
        pd = self.p[1 - self.active]
        pool = [sc[0] for sc in pd.scars if not sc[1]] if self.r.reazione_paga == "cicatrice" else list(pd.hand)
        if cid in pool and (src == "scar" if self.r.reazione_paga == "cicatrice" else src == "hand"):
            pool.remove(cid)
        return sorted(set(pool))

    def react_paid(self, react, d_gems, opposer, cb=None):
        """The Reaction is played: the committed gems pay its cost (C4 a) and its "play_if" holds (R-026)."""
        if react is None or d_gems < self.react_cost(*react):
            return False
        cond = CARDS[react[0]].react.get("play_if")
        if not cond:
            return True
        cb = cb or self.combat
        ctx = self.combat_ctx(cb, opposer, pugno=d_gems - self.react_cost(*react), react_src=react[1])
        return self.cond_ok(1 - self.active, cond, dict(ctx, impegno=d_gems))

    def can_attack(self, q):
        return self.round > self.r.no_attack_round

    def _main_actions(self):
        a = self.active
        pl = self.p[a]
        acts = [("end",)]
        seen = set()
        for cid in pl.hand:
            if cid in seen:
                continue
            seen.add(cid)
            c = CARDS[cid]
            if c.type == "reaction":
                continue
            normal = self.cost_of(a, c) <= pl.brace
            burn = self.can_burn(a, c)                      # R-028: la stessa giocata, con 1 gemma pagata da una carta bruciata
            sfregio = self.can_sfregio(a, c)                # Q-033: la stessa giocata, con 1 gemma pagata da una Cicatrice dritta
            if not (normal or burn or sfregio):
                continue
            spec = (c.play or {}) if c.type == "tactic" else {}
            plans = self.cost_plans(a, tuple(c.costs or ()) + tuple(spec.get("costs") or ()))
            if not plans:
                continue
            plays = []
            if c.type == "unit" and len(pl.units) < self.r.max_units:
                plays = [("play", cid, tt) + _plan(pp) for tt in self._unit_modes(a, c) for pp in plans
                         if tt is None or tt[2] is None or pp is None or ("sacrifica", tt[2]) not in pp]
            elif c.type == "unit" and self.r.congedo and normal:   # Q-034 giro 7, Congedo: a campo pieno una tua Unità
                plays = [("play", cid, None, pp, ("congedo", u.uid))   # va negli Scarti per far posto
                         for pp in plans for u in pl.units
                         if not pp or all(x[1] != u.uid for x in pp if x[0] in ("stanca", "sacrifica"))]
                normal = burn = sfregio = False
            elif c.type == "relic" and len(pl.relics) < self.r.max_relics:
                plays = [("play", cid, None) + _plan(pp) for pp in plans]
            elif c.type == "tactic":
                modes = spec.get("modes")
                for i, sp in enumerate(modes or [spec]):    # Q-034 F10: una giocata per modo
                    if not self._mode_does_something(a, sp):
                        continue
                    for t in self._targets(a, sp.get("target"), sp.get("do")):
                        tt = ("modo", i, t) if modes else t
                        plays += [("play", cid, tt) + _plan(pp) for pp in plans
                                  if t is None or pp is None or ("sacrifica", t) not in pp]
            if normal or (plays and len(plays[0]) > 4):
                acts += plays
            if burn:
                acts += [(x if len(x) > 3 else x + (None,)) + ("brucia",) for x in plays]
            if sfregio:
                acts += [(x if len(x) > 3 else x + (None,)) + ("cicatrice",) for x in plays]
            if normal and self.can_potenziare(a, c):       # Q-035 giro 23: Potenziare, la stessa giocata + la sua Cenere
                acts += [(x if len(x) > 3 else x + (None,)) + ("potenzia",) for x in plays if len(x) <= 4]
        acts += self._eco_actions(a)                        # Q-035 giro 19: Eco
        if self.r.attizza_senza_giocata and self.can_attizzare(a):   # Q-035 giro 5: Attizzare una Reazione da sola
            acts += [("attizza", cid) for cid in sorted({x for x in pl.hand if CARDS[x].type == "reaction"})]
        for rid in sorted(set(pl.relics)):                 # Q-034: Spezza nella tua fase principale
            sp = CARDS[rid].spezza
            if sp:
                for t in self._targets(a, sp.get("target"), sp.get("do")):
                    acts.append(("spezza", rid, t))
        if self.round <= self.r.setaccio_round and not self.setacciato and pl.brace >= 1 and pl.deck:
            for cid in sorted(set(pl.hand)):               # Q-034 giro 5, Setaccio: 1 Brace, scarta 1, pesca 1
                acts.append(("setaccio", cid))
        rim_cost = self.modifier(a, "rim_cost", self.r.rim_brace)
        if (pl.l_ready if self.r.rim_ruota else not self.rimmed) and pl.brace >= rim_cost:
            for cid in sorted({sc[0] for sc in pl.scars if not sc[1]}):
                acts.append(("rim", cid))
        if pl.l_ready:
            for i, ab in enumerate(self.leader_abilities(a)):
                if ab.get("activated") and pl.brace >= ab.get("cost", 0):
                    plans = self.cost_plans(a, ab.get("costs"))
                    for t in self._targets(a, ab.get("target"), ab.get("do")) if plans else ():
                        acts += [("ability", "L", i, t) + _plan(pp) for pp in plans]
        if self.r.reliquia_azione:                         # Q-035 giro 15: ⟳ delle Reliquie, una volta per turno per carta
            for rid in sorted(set(pl.relics) - self.reliquie_usate):
                for i, ab in enumerate(CARDS[rid].abilities):
                    if ab.get("activated") and pl.brace >= ab.get("cost", 0):
                        plans = self.cost_plans(a, ab.get("costs"))
                        for t in self._targets(a, ab.get("target"), ab.get("do")) if plans else ():
                            acts += [("ability", "R:" + rid, i, t) + _plan(pp) for pp in plans]
        for u in pl.units:
            if u.ready:
                for i, ab in enumerate(CARDS[u.cid].abilities):
                    if ab.get("activated") and pl.brace >= ab.get("cost", 0):
                        plans = self.cost_plans(a, ab.get("costs"), exclude=u.uid)
                        for t in self._targets(a, ab.get("target"), ab.get("do")) if plans else ():
                            acts += [("ability", u.uid, i, t) + _plan(pp) for pp in plans]
        if self.can_attack(a):
            if pl.l_ready:
                acts.append(("attack", "L"))
            foes = [v.uid for v in self.p[1 - a].units]
            for u in pl.units:
                if u.ready and not u.nuova:
                    acts.append(("attack", u.uid))
                    if CARDS[u.cid].has("caccia"):          # Caccia: bersaglio un'Unità, Pronta o Ruotata
                        acts += [("attack", u.uid, t) for t in foes]
        return acts

    def _eco_actions(self, a):
        """Q-035 giro 19, Eco: una volta per turno la Tattica o la Reliquia in cima ai tuoi Scarti si gioca
        come dalla mano, pagando eco_costo gemme in più (niente Attizzare né Cicatrice su questa giocata)."""
        pl = self.p[a]
        if not self.r.eco_costo or self.eco_usato or not pl.discard:
            return []
        d = self.r.eco_profondita
        out = []
        for cid in sorted(set(pl.discard[-d:] if d else pl.discard)):
            c = CARDS[cid]
            if (self.r.eco_solo_parola and not c.has("eco")) or c.type not in self.r.eco_tipi or c.type == "reaction" or c.cost < self.r.eco_costo_min or c.cost + self.eco_extra() > pl.brace:
                continue
            if c.type == "unit":
                if len(pl.units) < self.r.max_units:
                    out += [("eco", cid, tt) + _plan(pp) for tt in self._unit_modes(a, c)   # Ingresso a scelta anche con Eco
                            for pp in self.cost_plans(a, tuple(c.costs or ()))
                            if tt is None or tt[2] is None or pp is None or ("sacrifica", tt[2]) not in pp]
                continue
            spec = (c.play or {}) if c.type == "tactic" else {}
            plans = self.cost_plans(a, tuple(c.costs or ()) + tuple(spec.get("costs") or ()))
            if not plans:
                continue
            if c.type == "relic":
                if len(pl.relics) < self.r.max_relics:
                    out += [("eco", cid, None) + _plan(pp) for pp in plans]
                continue
            modes = spec.get("modes")
            for i, sp in enumerate(modes or [spec]):
                if not self._mode_does_something(a, sp):
                    continue
                for t in self._targets(a, sp.get("target"), sp.get("do")):
                    tt = ("modo", i, t) if modes else t
                    out += [("eco", cid, tt) + _plan(pp) for pp in plans if t is None or pp is None or ("sacrifica", t) not in pp]
        return out

    def can_burn(self, a, c):
        """R-028 V1, Bruciare: una volta per turno, una carta con costo ≥1 si gioca con 1 gemma in meno
        scartando un'altra carta dalla mano (con bruciare_min_mano: solo con almeno N carte in mano)."""
        pl = self.p[a]
        return (self.can_attizzare(a) and c.cost >= 1 and c.cost - 1 <= pl.brace
                and len(pl.hand) >= max(2, self.r.bruciare_min_mano))

    def richiamo_ok(self, a, c):
        """Q-035 giro 27, Richiamo: una volta per turno una carta costa 1 gemma in meno ("seconda": se hai già
        giocato una carta in questo turno; "razza": un'Unità, se controlli già un'Unità della sua razza)."""
        m = self.r.richiamo
        if not m or self.richiamo_usato or c.cost < 1 or c.type == "reaction":
            return False
        if m == "seconda":
            return self.giocate_turno >= 1
        if m in ("razza", "intreccio"):                     # giro 28, "intreccio": solo dopo una Tattica o una Reliquia nel turno
            if m == "intreccio" and not self.tipi_turno & {"tactic", "relic"}:
                return False
            return c.type == "unit" and bool(c.race) and any(CARDS[u.cid].race == c.race for u in self.p[a].units)
        return False

    def cost_of(self, a, c):
        return c.cost - self.r.richiamo_sconto * int(self.richiamo_ok(a, c))

    def can_potenziare(self, a, c):
        """Q-035 giro 23, Potenziare: una volta per turno, una carta con Cenere si gioca pagando
        potenzia_extra gemme in più, e dopo il suo effetto si risolve anche la sua Cenere."""
        return (self.r.potenzia_extra > 0 and not self.potenziato and bool(c.cenere) and c.type in self.r.potenzia_tipi
                and c.cost + self.r.potenzia_extra <= self.p[a].brace)

    def can_attizzare(self, a):
        """Q-035: l'Attizzare del turno è ancora libero (G1 mai nel round 1 con attizzare_no_g1_r1)."""
        if self.r.attizzare_no_g1_r1 and a == G1 and self.round == 1:
            return False
        return self.r.bruciare and int(self.burned) < self.r.attizza_per_turno

    def can_sfregio(self, a, c):
        """Q-033 V1, Cicatrice che paga: una volta per turno, una Cicatrice dritta va negli Scarti
        e paga 1 gemma della carta giocata."""
        pl = self.p[a]
        return (self.r.cicatrice_paga and not self.sfregiato and c.cost >= 1 and c.cost - 1 <= pl.brace
                and any(not sc[1] for sc in pl.scars))

    def scar_to_spend(self, a):
        """La Cicatrice dritta che costa meno tenere: prima le non-Reazioni, poi la più economica."""
        dritte = [sc for sc in self.p[a].scars if not sc[1]]
        return min(dritte, key=lambda sc: (CARDS[sc[0]].type == "reaction", CARDS[sc[0]].cost, sc[0]))

    def _targets(self, a, sel, ops=None):
        if sel is None:
            return [None]
        side = a if sel.get("side", "own") == "own" else 1 - a
        out = [u.uid for u in self.p[side].units if self.matches(side, u, sel, chooser=a)]
        if self.r.raddrizza_una_volta and ops and any(o.get("op") == "raddrizza" and o.get("target", "chosen") == "chosen"
                                                      for o in ops):
            out = [uid for uid in out if (side, uid) not in self.raddrizzate]   # Q-035 giro 7: niente bersagli già raddrizzati
        return out

    def pay_costs(self, q, costs, check_only=False):
        for c in costs or ():
            if "lose_life" in c and not self.can_pay_life(q, c["lose_life"], c.get("floor", 0)):
                return False
        if not check_only:
            for c in costs or ():
                for _ in range(c.get("lose_life", 0)):
                    self.lose_life(q, "costo")
                    self.stat_add("life_costs", q)
                    self.stat_add("life_costs_round", q, self.round)
        return True

    def cost_plans(self, q, costs, exclude=None):
        """Ways to pay costs. [None]: only fixed costs (Vita), payable as before; []: not payable.
        With stanca_own or any (Q-026 M1) every way is its own plan, a tuple of ("vita", n, floor)
        and ("stanca", uid), offered as a separate legal action: no way is tried before another."""
        costs = tuple(costs or ())
        if not any("stanca_own" in c or "any" in c or "sacrifice" in c for c in costs):
            return [None] if self.pay_costs(q, costs, check_only=True) else []
        ready = [u.uid for u in self.p[q].units if u.ready and u.uid != exclude]
        victims = [u.uid for u in self.p[q].units if u.ready and u.uid != exclude and not CARDS[u.cid].has("assalto")]

        def ways(c):
            if "any" in c:
                return [w for x in c["any"] for w in ways(x)]
            if "stanca_own" in c:
                return [tuple(("stanca", uid) for uid in comb) for comb in itertools.combinations(ready, c["stanca_own"])]
            if "sacrifice" in c:                            # G1: una tua Unità Pronta senza Assalto
                return [tuple(("sacrifica", uid) for uid in comb) for comb in itertools.combinations(victims, c["sacrifice"])]
            return [(("vita", c["lose_life"], c.get("floor", 0)),)]
        plans = [()]
        for c in costs:
            plans = [p + w for p in plans for w in ways(c)]
        out = []
        for p in plans:
            uids = [x[1] for x in p if x[0] in ("stanca", "sacrifica")]
            life = sum(x[1] for x in p if x[0] == "vita")
            floor = max([x[2] for x in p if x[0] == "vita"] or [0])
            if len(uids) == len(set(uids)) and (not life or self.can_pay_life(q, life, floor)) and p not in out:
                out.append(p)
        return out

    def pay_plan(self, q, plan, cid):
        """Pays a plan of cost_plans; the cost chosen is counted per card (Q-026 M1)."""
        for x in plan:
            if x[0] == "vita":
                for _ in range(x[1]):
                    self.lose_life(q, "costo")
                    self.stat_add("life_costs", q)
                    self.stat_add("life_costs_round", q, self.round)
            elif x[0] == "sacrifica":
                u = self.unit(q, x[1])
                self.p[q].units.remove(u)
                self.p[q].discard.append(u.cid)
                self.stat_add("sacrifices", q)
                self.stat_add("removals_src", q, "sacrificio")
                if CARDS[u.cid].has("scudo"):
                    self.stat_add("scudo_rimossa", q, "sacrificio")
                self.say(f"    P{q+1} sacrifica {CARDS[u.cid].name} per pagare il costo")
            else:
                u = self.unit(q, x[1])
                u.ready = False
                self.say(f"    P{q+1} Stanca {CARDS[u.cid].name} per pagare il costo")
            self.stat_add("cost_paid", q, f"{cid} {x[0]}")

    # ------------------------------------------------------------------ step
    def step(self, act):
        if self.stats is not None:
            q = self.decider()
            self.stats["decisions"][q] += 1
            legal = self.legal_actions()
            self.stats["legal_actions"][q] += len(legal)
            if self.phase == "main" and self.track is not None and self.can_attack(q):
                self.track["seen"].update(u.uid for u in self.p[q].units if u.ready)
            if self.phase == "main":
                self._ritmo(legal, act)
        ph = self.phase
        if ph == "main":
            self._main_step(act)
        elif ph == "brucia":
            self._burn_step(act)
        elif ph in ("fianco_att", "fianco_def"):            # Q-035
            self._fianco(self.active if ph == "fianco_att" else 1 - self.active, act[1])
        elif ph == "impeto":
            self.combat.a = act[1]
            self.combat.a_visible = True
            self.phase = "risposta"
        elif ph == "risposta":
            if act[0] == "oppose":
                self._oppose(act[1])
                self.combat.d = 0
            else:
                self.combat.d, self.combat.react = act[1], act[2]
            self._open_and_resolve()
        elif ph == "oppose":
            if act[0] == "oppose":
                self._oppose(act[1])
            self.phase = "pugno_att"
        elif ph == "pugno_att":
            self.combat.a = act[1]
            self.combat.a_visible = self.r.pugno == "sequenziale"
            self.phase = "pugno_def"
        elif ph == "pugno_def":
            self.combat.d, self.combat.react = act[1], act[2]
            self.combat.opened = True
            if self.r.opposizione == "dopo" and any(u.ready for u in self.p[1 - self.active].units):
                self.phase = "oppose_after"
            else:
                self._open_and_resolve()
        elif ph == "oppose_after":
            if act[0] == "oppose":
                self._oppose(act[1])
            self._open_and_resolve()
        if not self.over and self.phase == "main":
            self.state_checks()

    def _main_step(self, act):
        a = self.active
        pl = self.p[a]
        k = act[0]
        if k == "end":
            self.end_turn()
        elif k == "play":
            self._rich = self.richiamo_ok(a, CARDS[act[1]])  # Q-035 giro 27: lo sconto vale com'era quando l'hai scelta
            if len(act) > 4 and act[4] == "cicatrice":      # Q-033: una Cicatrice dritta paga 1 gemma
                sc = self.scar_to_spend(a)
                pl.scars.remove(sc)
                pl.discard.append(sc[0])
                self.sfregiato = True
                self.stat_add("cicatrici_spese", a)
                self.say(f"  P{a+1} spende la Cicatrice {CARDS[sc[0]].name}")
                self._play(a, act[1], act[2], act[3], burn=1)
            elif len(act) > 4 and isinstance(act[4], tuple) and act[4][0] == "congedo":
                u = self.unit(a, act[4][1])
                pl.units.remove(u)
                pl.discard.append(u.cid)
                self.stat_add("congedi", a)
                self.say(f"  P{a+1} congeda {CARDS[u.cid].name} per far posto")
                self._play(a, act[1], act[2], act[3])
            elif len(act) > 4 and act[4] == "potenzia":     # Q-035 giro 23: effetto, poi la Cenere
                self.potenziato = True
                pl.brace -= self.r.potenzia_extra
                self.stat_add("potenziate", a, act[1])
                self.say(f"  P{a+1} potenzia {CARDS[act[1]].name}")
                self._play(a, act[1], act[2], act[3])
                self._cenere(a, act[1])
            elif len(act) > 4 and act[4] == "brucia":       # R-028: prima si sceglie la carta da bruciare
                self.pending = (act[1], act[2], act[3])
                self.phase = "brucia"
            else:
                self._play(a, act[1], act[2], act[3] if len(act) > 3 else None)
        elif k == "eco":                                    # Q-035 giro 19: dagli Scarti, poi la Tattica in fondo al mazzo
            cid = act[1]
            del pl.discard[len(pl.discard) - 1 - pl.discard[::-1].index(cid)]   # la copia più in alto
            pl.hand.append(cid)
            pl.brace -= self.eco_extra()
            self.eco_usato = True
            self.stat_add("eco", a, cid)
            self.say(f"  P{a+1} fa Eco: {CARDS[cid].name} dagli Scarti")
            self._play(a, cid, act[2], act[3] if len(act) > 3 else None)
            if CARDS[cid].type == "tactic" and pl.discard and pl.discard[-1] == cid:
                pl.discard.pop()
                pl.deck.insert(0, cid)
        elif k == "spezza":                                 # Q-034: la Reliquia va negli Scarti per il suo effetto
            pl.relics.remove(act[1])
            self.stat_add("spezza", a, "main")
            self.say(f"  P{a+1} spezza {CARDS[act[1]].name}")
            sp = CARDS[act[1]].spezza
            self.run_ops(a, sp.get("do", []), self._chosen(a, sp.get("target"), act[2]))
            pl.discard.append(act[1])                       # negli Scarti dopo il suo effetto, come una Tattica
        elif k == "attizza":                                # Q-035 giro 5: una Reazione Attizzata senza giocare altro
            self.burned = int(self.burned) + 1
            self.stat_add("attizza_sola", a)
            self._attizza(a, act[1], sola=True)
        elif k == "setaccio":
            pl.brace -= 1
            pl.hand.remove(act[1])
            pl.discard.append(act[1])
            self.setacciato = True
            self.stat_add("setacci", a)
            self.say(f"  P{a+1} setaccia: scarta {CARDS[act[1]].name} e pesca 1")
            self.draw(a, 1)
        elif k == "rim":
            if self.r.rim_ruota:
                pl.l_ready = False
                self._lrot(a, "rim")
            else:
                self.rimmed = True
            pl.brace -= self.modifier(a, "rim_cost", self.r.rim_brace)
            for sc in pl.scars:
                if sc[0] == act[1] and not sc[1]:
                    pl.scars.remove(sc)
                    break
            if self.r.rim_cura and len(pl.life) < (LEADERS[pl.leader].life or self.r.life):   # Q-033: la Cicatrice torna Vita
                pl.life.append(act[1])
            else:
                pl.hand.append(act[1])
            self.stat_add("rim_used", a)
            self.stat_add("rim_round", a, self.round)
            self.say(f"  P{a+1} Rimargina {CARDS[act[1]].name}")
            self.fire_global(a, "on_rim", {})              # R-026: "Quando il tuo Leader Rimargina", a Cicatrice già ripresa
        elif k == "ability":
            src, i, t = act[1], act[2], act[3]
            if src == "L":
                ab = self.leader_abilities(a)[i]
                pl.l_ready = False
                self._lrot(a, "abil")
            elif isinstance(src, str) and src.startswith("R:"):    # Q-035 giro 15: Reliquia
                ab = CARDS[src[2:]].abilities[i]
                self.reliquie_usate.add(src[2:])
            else:
                u = self.unit(a, src)
                ab = CARDS[u.cid].abilities[i]
                u.ready = False
            pl.brace -= ab.get("cost", 0)
            if len(act) > 4:
                self.pay_plan(a, act[4], self.ability_cid(a, src))
            else:
                self.pay_costs(a, ab.get("costs"))          # Cicatrici contate prima (bersaglio già scelto)
            self.stat_add("activations", a, self.ability_cid(a, src))
            if src == "L" and self.track is not None:
                self.track.setdefault("lead_act", []).append(LEADERS[pl.leader].id)
            if self.log is not None:
                who = "del Leader" if src == "L" else f"di {CARDS[self.ability_cid(a, src)].name}"
                tgt = f" su {self.describe(self._chosen(a, ab.get('target'), t)['chosen_owner'], t)}" if t is not None else ""
                self.say(f"  P{a+1} usa ⟳ {who}{tgt}")
            self.run_ops(a, ab["do"], dict(self._chosen(a, ab.get("target"), t), self=src))
        elif k == "attack":
            self._declare(a, act[1], act[2] if len(act) > 2 else None)
        else:
            raise ValueError(f"azione sconosciuta: {act}")

    def ability_cid(self, a, src):
        """Q-035 giro 15: la carta di un'abilità ⟳: Leader ("L"), Reliquia ("R:<id>") o Unità (uid)."""
        if src == "L":
            return LEADERS[self.p[a].leader].id
        if isinstance(src, str) and src.startswith("R:"):
            return src[2:]
        return self.unit(a, src).cid

    def ability_of(self, a, src, i):
        return self.leader_abilities(a)[i] if src == "L" else CARDS[self.ability_cid(a, src)].abilities[i]

    def _chosen(self, a, sel, t):
        owner = a if (sel or {}).get("side", "own") == "own" else 1 - a
        return {"chosen": t, "chosen_owner": owner}

    def _ritmo(self, legal, act):
        """R-028 (Q-028): per turno del giocatore attivo, alla prima scelta della fase principale: nessuna carta
        giocabile, mano ≥6; poi se gioca una carta e, nei round 1–3, se fa qualcosa (carta, attacco, Rimarginare, ⟳)."""
        a = self.active
        R = self.stats["ritmo"][a]
        key = (self.round, a)
        t = self._turn
        if t is None or t[0] != key:
            canplay = any(x[0] == "play" for x in legal)
            full = len(self.p[a].hand) >= 6
            for k, ok in (("turni", True), ("blocc", not canplay), ("piena", full), ("piena_blocc", full and not canplay),
                          ("r13", self.round <= 3)):
                if ok:
                    R[k] = R.get(k, 0) + 1
            t = self._turn = [key, False, False, False, set()]
        if act[0] in ("play", "attizza") and not t[1]:    # Q-035 giro 5: anche una Reazione Attizzata da sola
            t[1] = True
            R["giocata"] = R.get("giocata", 0) + 1
        if act[0] == "play" and not t[3]:                   # ... e a parte i turni con una carta giocata davvero
            t[3] = True
            R["giocata_carta"] = R.get("giocata_carta", 0) + 1
        if act[0] == "end":                                 # Q-035 giro 19: Brace rimasta a fine fase principale
            R["brace_fine"] = R.get("brace_fine", 0) + self.p[a].brace
            if any(x[0] == "eco" for x in legal):           # Q-035 giro 31: Eco possibile ma non usata a fine turno
                R["eco_lasciata"] = R.get("eco_lasciata", 0) + 1
            if any(CARDS[x].has("eco") for x in self.p[a].discard):
                R["eco_in_scarti"] = R.get("eco_in_scarti", 0) + 1
        uso = ("play:" + CARDS[act[1]].type if act[0] == "play" else act[0]) if act[0] in ("play", "attizza", "ability", "spezza", "eco") else None
        if uso:                                             # Q-035 giro 16: usi diversi della mano nello stesso turno
            us = (uso,) + (("modo",) if act[0] == "play" and isinstance(act[2], tuple) and act[2] and act[2][0] == "modo" else ()) \
                + (("attizza",) if "brucia" in act[3:] else ()) + (("potenzia",) if "potenzia" in act[3:] else ())
            for u_ in us:
                if u_ not in t[4]:
                    t[4].add(u_)
                    R["usi"] = R.get("usi", 0) + 1
        if act[0] in ("play", "attack", "rim", "ability", "attizza") and not t[2]:
            t[2] = True
            if self.round <= 3:
                R["r13_attivo"] = R.get("r13_attivo", 0) + 1

    def _burn_step(self, act):
        """R-028: the chosen card goes to the Scarti and pays 1 gem of the pending play."""
        a = self.active
        pl = self.p[a]
        cid, target, plan = self.pending
        self.pending, self.phase, self.burned = None, "main", int(self.burned) + 1
        self._attizza(a, act[1])
        self._play(a, cid, target, plan, burn=1)

    def _attizza(self, a, cid, sola=False):
        """La carta Attizzata va negli Scarti (passaggio unico) e si risolve la sua Cenere, se ha un bersaglio."""
        pl = self.p[a]
        pl.hand.remove(cid)
        pl.discard.append(cid)
        self.passati.append(cid)
        self.stat_add("ritmo", a, "bruciate")
        self.say(f"  P{a+1} brucia {CARDS[cid].name}" + (" senza giocare altro" if sola else ""))
        self._cenere(a, cid)

    def _cenere(self, a, cid):
        """Q-035 Cenere: l'effetto della carta Attizzata (o Potenziata, giro 23), se ha un bersaglio."""
        ce = CARDS[cid].cenere
        if ce:
            ctx = {}
            cands = self._targets(a, ce.get("target"), ce.get("do")) if "target" in ce else [None]
            if cands:
                if "target" in ce:
                    ctx = self._chosen(a, ce["target"], self.trigger_target(a, ce["target"], cands))
                self.stat_add("cenere", a, cid)
                self.run_ops(a, ce.get("do", []), ctx)

    def _play(self, a, cid, target, plan=None, burn=0):
        pl = self.p[a]
        c = CARDS[cid]
        pl.hand.remove(cid)
        sc = self.r.richiamo_sconto
        sl = (self.richiamo_ok(a, c) if self._rich is None else self._rich) and c.cost - burn >= sc   # Q-035 giro 27: Richiamo
        self._rich = None
        if sl:
            self.richiamo_usato = True
            self.stat_add("richiamo", a, cid)
        pl.brace -= c.cost - burn - sc * int(sl)
        if sl and self.r.richiamo_pesca and pl.deck and len(pl.hand) <= self.r.richiamo_pesca_mano:   # giro 36-37: Richiamo che pesca
            self.draw(a, self.r.richiamo_pesca)
        self.giocate_turno += 1
        self.tipi_turno.add(c.type)
        self.stat_add("cards_played", a, cid)
        if self.stats is not None:                          # Q-034: la Scia della carta è accesa quando la giochi?
            for t in scia_types(cid):
                dis = pl.discard[-self.scia_depth(t):]
                acc = "accesa" if any(CARDS[x].type == t for x in dis) else "spenta"
                self.stat_add("scia", a, acc)
                self.stat_add("scia", a, f"{t}:{acc}")       # Q-034 giro 11: per tipo
                self.stat_add("scia", a, f"{cid}|{acc}")      # e per carta
        self.say(f"  P{a+1} gioca {c.name}")
        if plan is not None:
            self.pay_plan(a, plan, cid)                     # tutti i costi della carta, nel modo scelto
        else:
            self.pay_costs(a, c.costs)
        if c.type == "unit":
            pronta = self.r.entra_pronta and not c.has("assalto")   # Q-035 Ingresso pronto
            u = Unit(self.next_uid, cid, ready=c.has("assalto") or pronta, nuova=pronta)
            self.next_uid += 1
            pl.units.append(u)
            self.entrate.add(u.uid)
            if self.r.fresca:
                self.fresche.add((a, u.uid))                # Q-035 giro 6, Fresca: non si oppone fino al tuo prossimo turno
            self.fire(a, CARDS[cid].abilities, "on_enter", {"self": u.uid})
            if c.play and isinstance(target, tuple):        # Q-035 giro 16: Ingresso a scelta
                sp, t = split_target(cid, target)
                self.stat_add("modi", a, f"{cid}|{target[1]}")
                self.run_ops(a, sp.get("do", []), dict(self._chosen(a, sp.get("target"), t), self=u.uid))
        elif c.type == "relic":
            pl.relics.append(cid)
        else:
            spec = c.play or {}
            if plan is None:
                self.pay_costs(a, spec.get("costs"))
            sp, t = split_target(cid, target)
            if isinstance(target, tuple) and target and target[0] == "modo":
                self.stat_add("modi", a, f"{cid}|{target[1]}")
            self.run_ops(a, sp.get("do", []), self._chosen(a, sp.get("target"), t))
            pl.discard.append(cid)
        self._risuona(a, c, u.uid if c.type == "unit" else None)

    def _risuona(self, a, c, played_uid=None):
        """Q-035 Risonanza [tipo]: le tue carte in campo con on_own_play di quel tipo scattano, una volta per turno per carta."""
        if self.over:
            return
        pl = self.p[a]
        srcs = [((a, "U", u.uid), u.cid, {"self": u.uid, "played_cost": c.cost}) for u in pl.units if u.uid != played_uid]
        srcs += [((a, "R", r), r, {"played_cost": c.cost}) for r in dict.fromkeys(pl.relics) if not (c.type == "relic" and r == c.id and pl.relics.count(r) == 1)]
        for key, cid, ctx in srcs:
            if key in self.risonati:
                continue
            if key[1] == "U":
                self._stirpe_stat(a, CARDS[cid].abilities, "on_own_play", ctx, cid, tipo=c.type)
            abs_ = [ab for ab in CARDS[cid].abilities if ab.get("trigger") == "on_own_play" and ab.get("tipo") == c.type
                    and self.cond_ok(a, ab.get("if"), ctx) and ("target" not in ab or self._targets(a, ab["target"], ab.get("do")))]
            if not abs_:                                    # senza bersaglio non scatta e non si consuma
                continue
            if key[1] == "U" and self.unit(a, key[2]) is None:
                continue
            self.risonati.add(key)
            self.stat_add("risonanze", a, cid)
            self.say(f"    P{a+1}: {CARDS[cid].name} risuona")
            self.fire(a, abs_, "on_own_play", ctx, src=cid)

    # ------------------------------------------------------------------ effects (small DSL)
    def _stancata_rimossa(self, q, owner, u):
        """R-009 #5: q removes an opposing Unit it made Stanca (from Ready) in this same turn."""
        if self.track is not None and (owner, u.uid) in self.track["stancate"]:
            self.stat_add("stanca_removed", q)

    def both_022(self, q):
        ids = {u.cid for u in self.p[q].units}
        return "ROS-022" in ids and "VER-022" in ids

    def tempra(self, q):
        """Tempra of q's Leader: tempra_awakened when set and q is Awakened, else the Leader's own (R-032) or the rules'."""
        t = self.r.tempra_awakened if self.p[q].awakened and self.r.tempra_awakened else (LEADERS[self.p[q].leader].tempra or self.r.tempra)   # R-032
        if self.r.tempra_tardo and self.round >= self.r.tempra_tardo and not LEADERS[self.p[q].leader].tempra_fissa:   # R-028 V2 A (R-032: non se fissa)
            t -= 1
        if self.r.allo_scoperto and not self.p[q].life:                     # R-028 V2 B
            t -= 1
        return t

    def _stirpe_stat(self, q, abilities, event, ctx, src, tipo=None):
        """Q-035 giro 8 (metrica, solo lettura): una volta per carta e per evento, se uno dei suoi trigger di quell'evento
        chiede la Stirpe, conta se è accesa (c'è un'altra tua Unità della sua razza) o spenta."""
        if self.stats is None:
            return
        if src is None and ctx.get("self") not in (None, "L"):
            mu = self.unit(q, ctx["self"])
            src = mu.cid if mu else None
        if src not in CARDS or not CARDS[src].race:
            return
        abs_ = [ab for ab in abilities if ab.get("trigger") == event and (tipo is None or ab.get("tipo") == tipo)]
        kinds = {k for ab in abs_ for k in ("stirpe", "stirpe_turno") if f'"{k}"' in json.dumps(ab)}
        if kinds:
            on = all(self.cond_ok(q, [{k: True}], ctx) for k in kinds)
            self.stat_add("stirpe", q, f"{CARDS[src].race}|{src}|{'accesa' if on else 'spenta'}")

    def fire(self, q, abilities, event, ctx, src=None, once=None):
        """once: set shared by one fire_global call; a trigger with "stack": false fires once
        per card id there ("Più copie non si sommano", R-007)."""
        if event != "on_own_play":                          # la Risonanza la conta _risuona
            self._stirpe_stat(q, abilities, event, ctx, src)
        for i, ab in enumerate(abilities):
            if ab.get("trigger") == event and self.cond_ok(q, ab.get("if"), ctx):
                if ab.get("stack") is False and once is not None:
                    if (src, i) in once:
                        continue
                    once.add((src, i))
                ops = [o for o in ab["do"] if o["op"] not in ("att_mod", "def_mod")]
                c = ctx
                if "target" in ab:                          # N1: bersaglio scelto dal motore
                    cands = self._targets(q, ab["target"], ab.get("do"))
                    if not cands:
                        continue
                    c = dict(ctx, **self._chosen(q, ab["target"], self.trigger_target(q, ab["target"], cands)))
                if ops and src is not None:
                    self.stat_add("activations", q, src)
                self.run_ops(q, ops, c)

    def trigger_target(self, q, sel, cands):
        """Deterministic choice for a trigger's target (not a decision point): the candidate with
        the highest (Forza, cost), then the lowest uid."""
        side = q if sel.get("side", "own") == "own" else 1 - q
        return max(cands, key=lambda uid: (self.unit_power(side, self.unit(side, uid)),
                                           CARDS[self.unit(side, uid).cid].cost, -uid))

    def fire_global(self, q, event, ctx, gone=()):
        """gone: Units of q defeated in this combat, whose look-back triggers still fire (§7.5)."""
        once = set()
        for u in list(self.p[q].units) + list(gone):
            self.fire(q, CARDS[u.cid].abilities, event, dict(ctx, self=u.uid), src=u.cid, once=once)
        self.fire(q, self.leader_abilities(q), event, dict(ctx, self="L"), src=self.p[q].leader)
        for rid in list(self.p[q].relics):                  # N3: anche le Reliquie
            self.fire(q, CARDS[rid].abilities, event, dict(ctx, self=rid), src=rid, once=once)

    def op_target(self, q, op, ctx):
        """(owner, Unit) named by op["target"]: "chosen" (default), "self", "opposer", "attacker";
        "sel" (optional) is a selector the Unit must match, read by q."""
        t = op.get("target", "chosen")
        if t == "self":
            owner, uid = q, ctx.get("self")
        elif t == "opposer":
            owner, uid = q, ctx.get("opposer_uid")
        elif t == "attacker":
            owner, uid = 1 - q, ctx.get("attacker_uid")
        elif t == "chosen":
            owner, uid = ctx.get("chosen_owner"), ctx.get("chosen")
        else:
            raise ValueError(f"bersaglio di op sconosciuto in v0.2: {t}")
        u = self.unit(owner, uid) if owner is not None and uid not in (None, "L") else None
        if u is not None and "sel" in op and not self.matches(owner, u, op["sel"], chooser=q):
            u = None
        return owner, u

    def run_ops(self, q, ops, ctx):
        for op in ops:
            if self.over:
                return
            if not self.cond_ok(q, op.get("if"), ctx):      # condizione sulla singola op
                continue
            k = op["op"]
            n = self.num(op.get("n", 0), q)
            if k == "draw":
                self.draw(q, n)
            elif k in ("stanca", "defeat", "raddrizza", "bounce"):
                if k == "stanca" and q != self.active:      # Q-016: Stanca solo nel tuo turno
                    continue
                if k == "raddrizza" and self.r.raddrizza_solo_tuo_turno and q != self.active:   # Q-035 giro 6
                    continue
                owner, u = self.op_target(q, op, ctx)
                if u is None:
                    continue
                if k == "raddrizza" and self.r.raddrizza_una_volta and (owner, u.uid) in self.raddrizzate:
                    continue                                # Q-035: già raddrizzata in questo turno (prima del registro)
                self.say(f"    {CARDS[u.cid].name} di P{owner+1}: " + {"stanca": "Stancata", "raddrizza": "raddrizzata", "defeat": "sconfitta da un effetto",
                                                                        "bounce": "torna in mano"}[k])
                if k == "stanca":
                    if self.track is not None and u.ready:
                        self.track["stancate"].add((owner, u.uid))  # R-009 #5
                    u.ready = False
                elif k == "raddrizza":
                    if self.r.raddrizza_una_volta:          # Q-035: una volta per turno per Unità
                        if (owner, u.uid) in self.raddrizzate:
                            continue
                        self.raddrizzate.add((owner, u.uid))
                    u.ready = True
                else:                                       # defeat: negli Scarti; bounce: in mano al proprietario
                    self.p[owner].units.remove(u)
                    (self.p[owner].hand if k == "bounce" else self.p[owner].discard).append(u.cid)
                    if owner != q and CARDS[u.cid].has("scudo"):
                        self.stat_add("scudo_rimossa", owner, "rimbalzo" if k == "bounce" else "sconfiggi")
                    if owner != q:
                        self.stat_add("removals", q)
                        self.stat_add("removals_src", q, "rimbalzo" if k == "bounce" else "sconfiggi")
                        self._stancata_rimossa(q, owner, u)
            elif k == "recover":
                for _ in range(max(n, 1)):
                    cid = self.recover_choice(q, op.get("sel", {}))
                    if cid is None:
                        break
                    self.p[q].discard.remove(cid)
                    self.p[q].hand.append(cid)
                    self.stat_add("recovers", q)
                    self.say(f"    P{q+1} riprende {CARDS[cid].name} dagli Scarti")
            elif k == "reanimate":                          # Q-034 F9: dagli Scarti in gioco, Ruotata
                for _ in range(max(n, 1)):
                    pl = self.p[q]
                    if len(pl.units) >= self.r.max_units:
                        break
                    cid = self.recover_choice(q, dict(op.get("sel", {}), kind="unit"))
                    if cid is None:
                        break
                    pl.discard.remove(cid)
                    u = Unit(self.next_uid, cid, ready=False, nuova=self.r.entra_pronta)   # Q-035: entrata in questo turno
                    self.next_uid += 1
                    pl.units.append(u)
                    self.entrate.add(u.uid)
                    if self.r.fresca:
                        self.fresche.add((q, u.uid))
                    self.stat_add("recovers", q)
                    self.stat_add("rianimate", q)
                    self.say(f"    P{q+1} rimette in gioco {CARDS[cid].name} dagli Scarti")
                    self.fire(q, CARDS[cid].abilities, "on_enter", {"self": u.uid})
            elif k == "defeat_relic":                       # Q-034 F8: la Reliquia avversaria più cara che rispetta sel
                op_pl = self.p[1 - q]
                cl = op.get("sel", {}).get("cost_le")
                cands = [r for r in op_pl.relics if cl is None or CARDS[r].cost <= self.num(cl, q)]
                if cands:
                    rid = max(cands, key=lambda r: (CARDS[r].cost, r))
                    op_pl.relics.remove(rid)
                    op_pl.discard.append(rid)
                    self.stat_add("removals", q)
                    self.stat_add("removals_src", q, "reliquia")
                    self.say(f"    {CARDS[rid].name} di P{2-q}: sconfitta")
            elif k == "seal":                               # Q-034 F8: spegne la Scia avversaria
                op_pl = self.p[1 - q]
                if op_pl.discard:
                    cid = op_pl.discard.pop()
                    op_pl.deck.insert(0, cid)              # pesca da deck[-1]: il fondo è deck[0]
                    self.stat_add("sigilli", q)
                    self.say(f"    {CARDS[cid].name} di P{2-q}: in fondo al mazzo")
            elif k == "att_mod" and self.combat:
                self.combat.att_mod += n
            elif k == "def_mod" and self.combat:
                self.combat.def_mod += n
            else:
                raise ValueError(f"operazione sconosciuta in v0.2: {k}")

    def recover_choice(self, q, flt):
        """R-026 recover: card of q's Scarti matching flt ("kind" = card type, "cost_le", "without_trigger" = an
        event it must not have); with g2_recupero, never a card that takes from the Scarti. Deterministic, like the
        triggers' targets: the highest (cost, Forza), then the latest to arrive."""
        best = None
        for i, cid in enumerate(self.p[q].discard):
            c = CARDS[cid]
            if "kind" in flt and c.type != flt["kind"]:
                continue
            if "cost_le" in flt and c.cost > self.num(flt["cost_le"], q):
                continue
            if "without_trigger" in flt and any(ab.get("trigger") == flt["without_trigger"] for ab in c.abilities):
                continue
            if self.r.g2_recupero and takes_from_scarti(c):
                continue
            if self.r.passaggio_unico and q == self.active and cid in self.passati:
                continue                                    # Q-035: Attizzata in questo turno, non torna ora
            key = (c.cost, c.power or 0, i)
            if best is None or key > best[0]:
                best = (key, cid)
        return best[1] if best else None

    def trigger_mods(self, q, abilities, event, ctx):
        """att_mod / def_mod written in triggers are read as fixed combat modifiers."""
        am = dm = 0
        for ab in abilities:
            if ab.get("trigger") == event and self.cond_ok(q, ab.get("if"), ctx):
                for o in ab["do"]:
                    if o["op"] in ("att_mod", "def_mod") and self.cond_ok(q, o.get("if"), ctx):
                        if o["op"] == "att_mod":
                            am += self.num(o.get("n", 0), q)
                        else:
                            dm += self.num(o.get("n", 0), q)
        return am, dm

    # ------------------------------------------------------------------ combat
    def _declare(self, a, att, hunted=None):
        self.rsconto = False                                # Q-034: Cicatrice che para, una volta per scontro
        pl = self.p[a]
        d = 1 - a
        self.combat = Combat(att, hunted, self.unit(d, hunted).ready if hunted is not None else None)
        if att == "L":
            # Q-017 (Ne, An): attaccando, il Leader rinuncia a un Rimarginare legale?
            self.combat.rim_legal = pl.brace >= self.modifier(a, "rim_cost", self.r.rim_brace) and any(not sc[1] for sc in pl.scars)
            pl.l_ready = False
            self._lrot(a, "atk")
            self.stat_add("leader_attacks", a)
            before = self.stats["activations"][a].get(pl.leader, 0) if self.stats is not None else 0
            self.fire(a, self.leader_abilities(a), "on_attack", dict(self.combat_ctx(self.combat), self="L"), src=pl.leader)
            if self.stats is not None:                      # R-012 primitiva 1: on_attack del Leader eseguiti
                self.stats["leader_on_attack"][a] += self.stats["activations"][a].get(pl.leader, 0) - before
        else:
            u = self.unit(a, att)
            u.ready = False
            for kw in CARDS[u.cid].keywords:                # R-031: first_attack_kw
                self.first_kw.setdefault(kw, att)
            self.fire(a, CARDS[u.cid].abilities, "on_attack", dict(self.combat_ctx(self.combat), self=att), src=u.cid)
        self.stat_add("attacks", a)
        if self.round >= 13 and self.stats is not None:     # Q-019 R-1: attacchi dichiarati nei round finali
            self.crep.setdefault("atk", []).append((self.round, a))
        if self.track is not None:
            self.track["attacked"].add(att)
            if hunted is None and self.both_022(a):
                self.stat_add("atk_leader_both022", a)         # R-009 #6 (bersaglio dichiarato: il Leader)
        if hunted is None and att != "L" and CARDS[self.unit(a, att).cid].has("caccia"):
            self.stat_add("caccia_leader_atk", a)               # R-013: Unità con Caccia che attacca il Leader
        if hunted is not None:
            self.stat_add("hunt", a)
            self.stat_add("hunt_ready" if self.unit(d, hunted).ready else "hunt_rotated", a)
            self.stat_add("activations", a, self.unit(a, att).cid)
        self.say(f"  P{a+1} attacca con {self.describe(a, att)}"
                 + (f" (Caccia: {self.describe(d, hunted)})" if hunted is not None else ""))
        if self.over:
            return
        if self.r.pugno == "nessuno":
            self.phase = "impeto"
        elif self.r.opposizione == "prima" and self.opposer_options():
            self.phase = "oppose"
        else:
            self.phase = "pugno_att"
        if self.stats is not None and (self.phase in ("oppose", "impeto") or self.r.opposizione == "dopo"):
            opts = self.opposer_options()                   # M9: Unità che potrebbero opporsi
            self.stats["opp_elig"][d] += len(opts)
            self.stats["opp_elig_impeto"][d] += sum(CARDS[self.unit(d, x).cid].has("impeto") for x in opts)
        if self.r.fianco:                                   # Q-035: prima il Fianco dell'attaccante, poi quello del difensore
            self.combat.dopo_fianco = self.phase
            if self.fianco_options(a):
                self.phase = "fianco_att"
            elif self.fianco_options(d):
                self.phase = "fianco_def"

    def fianco_options(self, q):
        """Q-035: Unità Pronte di q con una riga Fianco, tranne chi attacca e l'Unità cacciata."""
        cb = self.combat
        return [u.uid for u in self.p[q].units
                if u.ready and CARDS[u.cid].fianco and u.uid != cb.att and u.uid != cb.hunted
                and self._fianco_utile(q, CARDS[u.cid].fianco)]

    def _fianco_utile(self, q, f):
        """Q-035: un Fianco senza Forza e senza bersaglio non si offre."""
        if f.get("power", 0):
            return True
        return "target" not in f or bool(self._targets(q, f["target"], f.get("do")))

    def _fianco(self, q, uid):
        """Q-035: l'Unità si ruota e presta la sua riga Fianco a chi combatte per il lato q."""
        cb = self.combat
        a = self.active
        if uid is not None:
            u = self.unit(q, uid)
            u.ready = False
            f = CARDS[u.cid].fianco
            if q == a:
                cb.fianco_a = uid
                cb.att_mod += f.get("power", 0)
            else:
                cb.fianco_d = uid
                cb.def_mod += f.get("power", 0)
            self.stat_add("fianco", q, "att" if q == a else "def")
            self.stat_add("activations", q, u.cid)
            self.say(f"    P{q+1}: {CARDS[u.cid].name} fa Fianco")
            ctx = dict(self.combat_ctx(cb), self=cb.att if q == a else None, fianco=uid)   # Q-035 giro 13: la Stirpe del Fianco guarda chi fa Fianco
            ok = True
            if "target" in f:
                cands = self._targets(q, f["target"], f.get("do"))
                ok = bool(cands)
                if ok:
                    ctx.update(self._chosen(q, f["target"], self.trigger_target(q, f["target"], cands)))
            if ok:
                self.run_ops(q, f.get("do", []), ctx)
        if self.over:
            return
        if cb.att != "L" and self.unit(a, cb.att) is None:      # il Fianco ha tolto chi attaccava: niente scontro
            self.say("    l'attacco svanisce")
            self.combat = None
            self.phase = "main"
            return
        if cb.hunted is not None and self.unit(1 - a, cb.hunted) is None:
            cb.hunted = cb.hunted_ready = None                  # la preda è sparita: si attacca il Leader
        if q == a and self.fianco_options(1 - a):
            self.phase = "fianco_def"
            return
        nxt = cb.dopo_fianco
        if nxt == "oppose" and not self.opposer_options():
            nxt = "pugno_att"
        self.phase = nxt

    def _oppose(self, uid):
        a, d = self.active, 1 - self.active
        u = self.unit(d, uid)
        self.combat.opposer = uid
        if not (CARDS[u.cid].has("scudo") and self.r.scudo == "oppone_senza_ruotarsi"):
            u.ready = False
        self.stat_add("opposed", a)
        if self.stats is not None:
            self.stats["opp_impeto"][d] += CARDS[u.cid].has("impeto")
            if self.track is not None:
                self.stats["opp_repeat"][d] += uid in self.track["opposed"]     # M7
                if CARDS[u.cid].has("scudo"):
                    self.stats["scudo_opp"][d] += 1
                    self.stats["scudo_opp_rep"][d] += uid in self.track["opposed"]
                self.track["opposed"].add(uid)
        self.say(f"    P{d+1} oppone {CARDS[u.cid].name}")
        self.fire(d, CARDS[u.cid].abilities, "on_oppose", dict(self.combat_ctx(self.combat), self=uid), src=u.cid)

    def combat_ctx(self, cb, opposer="current", pugno=None, react_src=None):
        """Condition context of a combat: attacker, opposer, target (Unit uid or None = Leader),
        hunted_ready (only if the hunted Unit is still the target), source of the Reaction."""
        att = None if cb.att == "L" else self.unit(self.active, cb.att)
        opp = cb.opposer if opposer == "current" else opposer
        ctx = {"attacker_uid": cb.att, "attacker_cid": att.cid if att else None,
               "opposer_uid": opp, "target_uid": opp if opp is not None else cb.hunted,
               "hunted_ready": cb.hunted_ready if opp is None and cb.hunted is not None else None,
               "react_src": react_src}
        if pugno is not None:
            ctx["pugno"] = pugno
        return ctx

    def compute(self, a_gems, d_gems, react, opposer, count_mods=False, cb=None, trace=None):
        """Q-034, "prima si paga, poi si legge tutto": a Relic broken in C4 stops giving its effects in that very
        combat, and the Scar that pays 1 gem of the Reaction is already on top of the Scarti (Scia, scars_ge)."""
        pd = self.p[1 - self.active]
        undo = []
        if react and self.react_paid(react, d_gems, opposer, cb):
            if react[1] == "relic" and react[0] in pd.relics:
                pd.relics.remove(react[0])
                undo.append(lambda: pd.relics.append(react[0]))
            if len(react) > 2 and self.r.reazione_paga == "cicatrice":
                sc = next((x for x in pd.scars if x[0] == react[2] and not x[1]), None)
                if sc is not None:
                    i = pd.scars.index(sc)
                    pd.scars.remove(sc)
                    pd.discard.append(sc[0])
                    undo.append(lambda: (pd.discard.pop(), pd.scars.insert(i, sc)))
            # Sigilla e Stritola una Reliquia della Reazione cambiano il tavolo prima dei numeri dello scontro
            c = CARDS[react[0]]
            ops = (c.react or {}).get("do_from_scars", (c.react or {}).get("do", [])) if react[1] == "scar" \
                else (c.react or {}).get("do", [])
            pa_ = self.p[self.active]
            for o in ops:
                if o["op"] == "seal" and pa_.discard:
                    top = pa_.discard.pop()
                    undo.append(lambda top=top: pa_.discard.append(top))
                elif o["op"] == "defeat_relic":
                    cl = o.get("sel", {}).get("cost_le")
                    cands = [r for r in pa_.relics if cl is None or CARDS[r].cost <= self.num(cl, 1 - self.active)]
                    if cands:
                        rid = max(cands, key=lambda r: (CARDS[r].cost, r))
                        j = pa_.relics.index(rid)
                        pa_.relics.remove(rid)
                        undo.append(lambda rid=rid, j=j: pa_.relics.insert(j, rid))
        try:
            return self._compute(a_gems, d_gems, react, opposer, count_mods, cb, trace)
        finally:
            for f in reversed(undo):
                f()

    def _compute(self, a_gems, d_gems, react, opposer, count_mods=False, cb=None, trace=None):
        """(Fa, Db, modifiers) for given pugno contents. Pure: used by the engine and by the AI.
        opposer: the opposing Unit (None = nobody opposes: target = hunted Unit or Leader).
        cb: a Combat other than the current one (AI previews). trace: dict filled for the metrics."""
        a, d = self.active, 1 - self.active
        cb = cb or self.combat
        tgt = cb.target(opposer)
        src = trace["src"] if trace is not None else None
        mods = 0
        played = self.react_paid(react, d_gems, opposer, cb)
        rs = react[1] if played else None
        ctx_a = self.combat_ctx(cb, opposer, pugno=a_gems, react_src=rs)
        if cb.att == "L":
            base_a = self.r.leader_power_awakened if self.p[a].awakened else self.r.leader_power
            fa = self.leader_power(a, ctx_a)
            mods += fa != base_a
            if src is not None and fa != base_a:
                src.append((a, self.p[a].leader))
            am, _ = self.trigger_mods(a, self.leader_abilities(a), "on_attack", dict(ctx_a, self="L"))
            fa += am
            mods += am != 0
        else:
            u = self.unit(a, cb.att)
            fa = self.unit_power(a, u, ctx_a, src)
            mods += fa != CARDS[u.cid].power
            if tgt is not None and CARDS[u.cid].has("bracconiere"):     # attacca un'Unità
                fa += CARDS[u.cid].kw("bracconiere")
                mods += 1
                if src is not None:
                    src.append((a, u.cid))
            am, _ = self.trigger_mods(a, CARDS[u.cid].abilities, "on_attack", dict(ctx_a, self=cb.att))
            fa += am
            mods += am != 0
        fpg = self.r.forza_per_gemma
        if self.r.marea_round and self.round >= self.r.marea_round:
            fpg = max(fpg, self.parata_per_gemma(1 - self.active))          # Q-033: la marea tardiva
        fa += a_gems * fpg
        mods += a_gems > 0
        parry = d_gems
        r_att = r_def = 0
        if played:
            cid, rsrc = react[:2]
            c = CARDS[cid]
            cost = self.react_cost(*react)
            parry -= cost
            ops = c.react.get("do_from_scars", c.react["do"]) if rsrc == "scar" else c.react["do"]
            rctx = self.combat_ctx(cb, opposer, pugno=parry, react_src=rs)
            for o in ops:
                if o["op"] in ("att_mod", "def_mod") and self.cond_ok(d, o.get("if"), rctx):
                    if o["op"] == "att_mod":
                        r_att += self.num(o["n"], d)
                    else:
                        r_def += self.num(o["n"], d)
            mods += 1
            if src is not None:
                src.append((d, cid))
        ctx_d = dict(self.combat_ctx(cb, opposer, pugno=parry, react_src=rs), role="defense",
                     impegno=d_gems)                    # Q-034: no_own_gems anche nelle statiche di difesa   # Q-015 S-2: solo Parata
        if tgt is None:
            db = self.tempra(d)
        else:
            tu = self.unit(d, tgt)
            if tu is None:                                  # il bersaglio ha lasciato il gioco
                return fa, 0, mods
            ctx_t = self.combat_ctx(cb, opposer, pugno=parry, react_src=rs)    # Impeto in difesa: solo la Parata
            db = self.unit_power(d, tu, ctx_t, src)
            mods += db != CARDS[tu.cid].power
            if trace is not None:
                trace["pugno_target"] = parry
            if opposer is not None:
                _, dm = self.trigger_mods(d, CARDS[tu.cid].abilities, "on_oppose", dict(ctx_t, self=opposer))
                db += dm
                mods += dm != 0
                if src is not None and dm:
                    src.append((d, tu.cid))
        per = self.parata_per_gemma(d)
        if tgt is not None and self.r.parata_unita:         # Q-032: Parata a due velocità (bersaglio Unità)
            per += self.r.parata_unita - self.r.parata_per_gemma
        db += parry * per
        mods += parry > 0
        for sid, ab in self.sources(d):
            if ab.get("static") == "combat" and ab.get("role") == "defense" \
                    and self.cond_ok(d, ab.get("if"), dict(ctx_d, self=sid)):
                fa += ab.get("att_mod", 0)
                db += ab.get("def_mod", 0)
                mods += 1
                if src is not None:
                    src.append((d, sid))
        fa += r_att + cb.att_mod
        db += r_def + cb.def_mod
        return fa, db, mods

    def outcome(self, fa, db, opposer, cb=None, a_gems=None):
        """(leader_hit, attacker_unit_defeated, target_unit_defeated). a_gems: attacker's gems
        (default cb.a), read only by leader_min_gems (Q-017 B3)."""
        a, d = self.active, 1 - self.active
        cb = cb or self.combat
        tgt = cb.target(opposer)
        if tgt is None:
            if cb.att == "L" and self.r.leader_min_gems:
                g = cb.a if a_gems is None else a_gems
                if (g or 0) < self.r.leader_min_gems:
                    return False, False, False
            return fa >= db, False, False
        tu = self.unit(d, tgt)
        if tu is None:
            return False, False, False
        pareggi = CARDS[tu.cid].has("scudo") and (                                   # "quando è il bersaglio"
            self.r.scudo == "vince_pareggi"
            or (self.r.scudo == "vince_pareggi_se_pronta"                            # R-027 P7 (c): solo se è Pronta allo scontro;
                and tgt == cb.hunted and tu.ready))                                   # chi si oppone si è ruotato in C2
        if cb.att == "L":
            return False, False, (fa > db) if pareggi else (db <= fa)
        if fa > db:
            return False, False, True
        if fa < db:
            return False, True, False
        return False, True, not pareggi

    def preview(self, att, hunted, a_gems, d_gems, react=None, opposer=None):
        """Pure: (Fa, Db, outcome) of an attack not yet declared (AI heuristics)."""
        cb = Combat(att, hunted, self.unit(1 - self.active, hunted).ready if hunted is not None else None)
        fa, db, _ = self.compute(a_gems, d_gems, react, opposer, cb=cb)
        return fa, db, self.outcome(fa, db, opposer, cb=cb, a_gems=a_gems)

    def decided_before_commit(self):
        """M4: no legal commitment of either player changes the outcome. Fa grows with the
        attacker's gems, so for each answer of the defender 0 and all gems bound the outcomes."""
        cb = self.combat
        B = self.p[self.active].brace
        first = None
        for _, d_gems, react in self._parry_options(1 - self.active):
            for a_gems in (0, B):
                fa, db, _ = self.compute(a_gems, d_gems, react, cb.opposer)
                o = self.outcome(fa, db, cb.opposer, a_gems=a_gems)
                if first is None:
                    first = o
                elif o != first:
                    return False
        return True

    def _open_and_resolve(self):
        a, d = self.active, 1 - self.active
        cb = self.combat
        pa, pd = self.p[a], self.p[d]
        cb.opened = True
        trace = {"src": [], "pugno_target": None} if self.stats is not None else None
        fa, db, mods = self.compute(cb.a, cb.d, cb.react, cb.opposer, trace=trace)
        hit, att_dead, tgt_dead = self.outcome(fa, db, cb.opposer)
        tgt = cb.target()
        r_cost = self.react_cost(*cb.react) if cb.react else 0
        paid = self.react_paid(cb.react, cb.d, cb.opposer)
        if self.stats is not None:
            st_all = self.stats
            for side, key, gems, avail in ((a, "pugno_att", cb.a, pa.brace), (d, "pugno_def", cb.d, pd.guard)):
                st = st_all[key][side]
                if avail > 0:
                    st[0] += 1
                    st[1] += gems == 0
                    st[2] += gems == avail
                st[3] += gems
            st_all["mods"][mods] = st_all["mods"].get(mods, 0) + 1
            acid = LEADERS[pa.leader].id if cb.att == "L" else self.unit(a, cb.att).cid
            if cb.att != "L":
                if self.static_sum(a, "furia_bonus") > 0:
                    st_all["furia_bonus_combats"][a] += 1
                if CARDS[acid].has("scudo") and cb.a >= 2:
                    st_all["scudo_atk2"][a] += 1
            if cb.a == 2:
                st_all["peak2"][a] = max(st_all["peak2"][a], fa)
            if hit:
                self.stat_add("hits_by", a, acid)
                if self.round >= 13:                            # Q-019: colpi a segno sul Leader nei round finali
                    self.crep.setdefault("hits", []).append((self.round, a))
                if st_all["first_hit_round"][a] is None:
                    st_all["first_hit_round"][a] = self.round
                if self.track is not None and self.track.get("lead_act"):
                    for lid in self.track.pop("lead_act"):
                        self.stat_add("act_then_hit", a, lid)
            if tgt_dead:
                self.stat_add("kills_by", a, acid)
            if (hit or tgt_dead) and fa >= FA_ALTA:                     # R-017: scontro vinto (colpo a segno o bersaglio sconfitto)
                self.stat_add("fa_alta_wins", a)
                if self.round <= 6:
                    self.stat_add("fa_alta_r6", a)                      # R-028
                self.stat_add("fa_alta_by", a, acid)
            if cb.react:
                st_all["reactions"][d] += 1
            if any(self.react_cost(c, src) - bool(self.react_payers(c, src)) <= pd.guard for c, src in self.reaction_options(d)):
                st_all["react_avail"][d] += 1                          # M1
            opts = [x[2] for x in self._parry_options(d) if x[2]]
            if opts:
                st_all["react_legal"][d] += 1                          # R-027 P9b
            g = "gemme" if cb.d else "zero"                            # P9b: il difensore ha impegnato gemme?
            diag = st_all["react_diag"][d]
            diag[f"scontri|{g}"] = diag.get(f"scontri|{g}", 0) + 1
            held = self.reaction_options(d)
            for src in ("hand", "scar"):
                levels = (("disp", any(r[1] == src for r in held)),          # in mano o su una Cicatrice dritta
                          ("guardia", any(r[1] == src for r in opts)),       # giocabile con tutta la Guardia (costo e play_if)
                          ("impegno", any(r[1] == src and self.react_paid(r, cb.d, cb.opposer) for r in held)),   # con le gemme impegnate
                          ("giocata", paid and cb.react[1] == src))
                for lev, ok in levels:
                    if ok:
                        key = f"{src}|{lev}|{g}"
                        diag[key] = diag.get(key, 0) + 1
            if paid:
                self.stat_add("react_by", d, f"{cb.react[0]}|{cb.react[1]}")
            if paid:                                                    # M2: stesse gemme di Parata, senza Reazione
                fa2, db2, _ = self.compute(cb.a, cb.d - r_cost, None, cb.opposer)
                st_all["react_decisive"][d] += self.outcome(fa2, db2, cb.opposer) != (hit, att_dead, tgt_dead)
                if cb.react[1] == "scar":                               # M3
                    st_all["react_scar"][d] += 1
                    sc = next((x for x in pd.scars if x[0] == cb.react[0] and not x[1]), None)
                    st_all["react_scar_life"][d] += sc is not None and sc[2] == "costo"
            st_all["decided_pre"][a] += self.decided_before_commit()   # M4
            st_all["target_leader"][a] += tgt is None                   # M5
            if trace["pugno_target"] is not None and paid:              # M8: gemme contate due volte
                st_all["double_gems"][d] += max(0, min(r_cost, trace["pugno_target"] - (cb.d - r_cost)))
            for q, sid in trace["src"]:                                 # M11
                self.stat_add("activations", q, sid)
        self.say(f"    pugni: attaccante {cb.a}, difensore {cb.d}" + (f" + {CARDS[cb.react[0]].name}" if cb.react else "")
                 + f" -> {fa} contro {db}")
        pa.brace -= cb.a
        pd.guard -= cb.d
        rctx = self.combat_ctx(cb)
        late_ops = []
        if paid:
            cid, rsrc = cb.react[:2]
            payer = cb.react[2] if len(cb.react) > 2 else None
            if payer is not None:                                       # Q-034: una carta paga 1 gemma della Reazione
                if self.r.reazione_paga == "cicatrice":
                    pd.scars.remove(next(sc for sc in pd.scars if sc[0] == payer and not sc[1]))
                    self.say(f"    P{d+1} spende la Cicatrice {CARDS[payer].name} per pagare 1 gemma")
                else:
                    pd.hand.remove(payer)
                    self.say(f"    P{d+1} scarta {CARDS[payer].name} per pagare 1 gemma")
                pd.discard.append(payer)
                self.rsconto = True
                self.stat_add("reazioni_scontate", d)
            if rsrc == "hand":
                pd.hand.remove(cid)
            elif rsrc == "relic":                                       # Q-034: Spezza in C4
                pd.relics.remove(cid)
                self.stat_add("spezza", d, "c4")
                self.say(f"    P{d+1} spezza {CARDS[cid].name} in difesa")
            else:
                for sc in pd.scars:
                    if sc[0] == cid and not sc[1]:
                        pd.scars.remove(sc)
                        break
            c = CARDS[cid]
            ops = c.react.get("do_from_scars", c.react["do"]) if rsrc == "scar" else c.react["do"]
            ops = [o for o in ops if o["op"] not in ("att_mod", "def_mod")]
            late_ops = [o for o in ops if "target" in o]                # sulle Unità: dopo lo scontro (C6e)
            self.run_ops(d, [o for o in ops if "target" not in o], rctx)     # C4 (d): pesca
            pd.discard.append(cid)                                      # Q-034: negli Scarti dopo il suo effetto (Scia)
            if self.over:
                return
        att_unit = self.unit(a, cb.att) if cb.att != "L" else None
        tgt_unit = self.unit(d, tgt) if tgt is not None else None
        if tgt_dead:
            pd.units.remove(tgt_unit)
            pd.discard.append(tgt_unit.cid)
            self.say(f"    {CARDS[tgt_unit.cid].name} di P{d+1} è sconfitta")
            self.stat_add("units_defeated_in_combat", a)
            if CARDS[tgt_unit.cid].has("scudo"):
                self.stat_add("scudo_rimossa", d, "caccia" if cb.opposer is None else "scontro")
            self._stancata_rimossa(a, d, tgt_unit)
            if cb.opposer is None:
                self.stat_add("removals", a)                             # M12: sconfitta da Caccia
                self.stat_add("removals_src", a, "caccia")
            elif att_unit is not None and CARDS[att_unit.cid].has("breccia"):
                self.stat_add("breccia_by", a, f"{att_unit.cid}|tent")
                if self.lose_life(d, "breccia"):
                    self.stat_add("breccia", a)                          # R-028 V3: batte chi si oppone, nel rispetto del Saldo
                    self.stat_add("breccia_by", a, f"{att_unit.cid}|ok")
                    if att_dead:
                        self.stat_add("breccia_by", a, f"{att_unit.cid}|ok_pari")
        if att_dead:
            pa.units.remove(att_unit)
            pa.discard.append(att_unit.cid)
            self.say(f"    {CARDS[att_unit.cid].name} di P{a+1} è sconfitta")
            if CARDS[att_unit.cid].has("scudo"):
                self.stat_add("scudo_rimossa", a, "attacco")
        if hit:
            self.stat_add("attacks_leader_hit", a)
            if cb.att == "L" and self.stats is not None:
                lh = self.stats["leader_hits"][a]
                k = 2 if pa.awakened else 0
                lh[k] += 1
                lh[k + 1] += not cb.a
                if not cb.a:
                    side = "Risvegliato" if pa.awakened else "Base"
                    self.stat_add("leader_free_rim", a, f"{pa.leader}|{side}|tot")
                    if getattr(cb, "rim_legal", False):
                        self.stat_add("leader_free_rim", a, f"{pa.leader}|{side}|rim")
            if self.alle_corde(d) and pd.fresh() == 0:
                self.lose(d, "colpo_finale")
            else:
                self.lose_life(d, "attacco_leader" if cb.att == "L" else "attacco")
        elif not tgt_dead:
            self.stat_add("stopped", a)
        self.combat = None
        self.phase = "main"
        if self.over:
            return
        self.state_checks()
        # C6 (e): prima i trigger del giocatore attivo, poi quelli del difensore
        # §7.5 (R-007 T-8): i trigger "quando sconfigge" guardano indietro e scattano anche se la loro
        # fonte è stata sconfitta nello stesso scontro; {"survived": true} li limita a chi è ancora in gioco
        if tgt_dead:
            abil, sid = (CARDS[att_unit.cid].abilities, att_unit.cid) if att_unit else (self.leader_abilities(a), pa.leader)
            self.fire(a, abil, "on_attack_defeats_unit", dict(rctx, self=cb.att, survived=not att_dead), src=sid)    # Rinnovo
            if att_unit is not None:
                gone = [att_unit] if att_dead else []
                self.fire_global(a, "on_own_unit_defeats_unit", {"survived": not att_dead}, gone)
                self.fire_global(a, "on_own_unit_attack_defeats_unit", {"survived": not att_dead}, gone)   # N4
        if att_dead and tgt_unit is not None:
            self.fire(d, CARDS[tgt_unit.cid].abilities, "on_defeats_attacker",
                      {"self": tgt_unit.uid, "survived": not tgt_dead}, src=tgt_unit.cid)
            self.fire_global(d, "on_own_unit_defeats_unit", {"survived": not tgt_dead}, [tgt_unit] if tgt_dead else [])
        if late_ops and not self.over:
            self.run_ops(d, late_ops, rctx)                             # es. raddrizza l'Unità che si opponeva
        if paid and not self.over and cb.react[1] != "relic":          # Q-034: Spezzare non è giocare una Reazione
            self.fire_global(d, "on_own_reaction", {})                  # N4: dopo lo scontro
            self._risuona(d, CARDS[cb.react[0]])                         # Q-035: Risonanza Reazione


_SCIA_T = {}


def scia_types(cid):
    """Q-034: the Scia types a card asks for, read from its data."""
    if cid not in _SCIA_T:
        out = set()

        def walk(x):
            if isinstance(x, dict):
                for k, v in x.items():
                    if k == "scia":
                        out.add(v)
                    else:
                        walk(v)
            elif isinstance(x, (list, tuple)):
                for y in x:
                    walk(y)
        c = CARDS[cid]
        walk([c.abilities, c.play, c.react, c.spezza])
        _SCIA_T[cid] = out
    return _SCIA_T[cid]


def split_target(cid, target):
    """Q-034 F10: (play spec of the chosen mode, real target) of a Tactic action's target."""
    spec = CARDS[cid].play or {}
    if spec.get("modes") and isinstance(target, tuple) and target and target[0] == "modo":
        return spec["modes"][target[1]], target[2]
    return spec, target


def takes_from_scarti(c):
    """The card has an op that takes cards from the Scarti (G2)."""
    blocks = [ab.get("do", []) for ab in c.abilities] + [(c.play or {}).get("do", [])]
    blocks += [(c.react or {}).get(k, []) for k in ("do", "do_from_scars")] + [(c.spezza or {}).get("do", [])]
    blocks += [m.get("do", []) for m in (c.play or {}).get("modes") or []]
    blocks += [(c.fianco or {}).get("do", []), (c.cenere or {}).get("do", [])]     # Q-035
    return any(o.get("op") in ("recover", "reanimate") for ops in blocks for o in ops)


def default_mulligan(s, q):
    pl = s.p[q]
    bottom = [c for c in pl.hand if CARDS[c].cost >= 5][: s.r.mulligan_max]
    for c in bottom:
        pl.hand.remove(c)
        pl.deck.insert(0, c)
    s.draw(q, len(bottom))


def new_game(leader1, deck1, leader2, deck2, rules=B0, seed=None, log=False, mulligan=None):
    s = GameState(rules)
    if log:
        s.log = []
    return s.setup(leader1, deck1, leader2, deck2, seed=seed, mulligan=mulligan)
