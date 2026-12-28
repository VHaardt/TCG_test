"""Strict schema of the v0.2 card language (R-006 §0).

Every key, condition, event, op and selector field the engine reads is listed here; anything
else is an error naming the card. Keys starting with "_" and descriptive fields are free.
Used by engine.load_cards() and by `python3 -m sim.v02.run valida <file>`."""
import numbers

DESCRIPTIVE = {"text", "name", "rarity", "slot", "tags", "intent", "vanilla_delta", "note", "notes", "test"}
CARD_KEYS = {"id", "type", "cost", "colors", "power", "keywords", "kw_params", "abilities", "play", "react", "costs",
             "spezza", "fianco", "cenere", "race"}               # Q-035: Fianco, Cenere, razza (Stirpe)                                   # Q-034: Spezza, la Reliquia va negli Scarti per un effetto
LEADER_KEYS = {"id", "colors", "base", "awakened", "life", "tempra", "tempra_fissa"}   # life, tempra, tempra_fissa: R-032
TYPES = {"unit", "tactic", "reaction", "relic"}
KEYWORDS = {"assalto", "scudo", "bracconiere", "caccia", "impeto", "infuso", "furia", "rinnovo", "breccia", "eco"}
KW_PARAMS = {"bracconiere"}
EVENTS = {"on_enter", "on_attack", "on_oppose", "on_defeats_attacker", "on_own_unit_defeats_unit",
          "on_attack_defeats_unit", "on_own_unit_attack_defeats_unit", "on_own_reaction", "on_rim",
          "on_own_play"}                                 # Q-035 Risonanza: giochi un'altra carta del tipo "tipo"
COMBAT_EVENTS = {"on_attack", "on_oppose"}           # where att_mod / def_mod are read
STATICS = {"power": {"value", "if", "applies_to", "stack"},
           "guard_max": {"value", "cap", "if", "stack"},
           "furia_bonus": {"value", "if", "stack"},
           "combat": {"role", "if", "att_mod", "def_mod", "stack"},
           "parata_per_gemma": {"value"}}
MODIFIERS = {"rim_cost"}
# condition -> type of its value
CONDITIONS = {"furia": int, "scars_ge": int, "awakened": bool, "attacking": bool, "pugno_ge": int, "no_own_gems": bool,
              "deck_nonempty": bool, "target_is_unit": bool, "opposing": bool, "attacker_has": str,
              "target_has": str, "first_attack_kw": str,                   # R-031
              "react_from_scars": bool, "hunted_ready": bool, "survived": bool,
              "scia": str,
              "stirpe": bool,                                              # Q-035: controlli un'altra Unità della stessa razza
              "stirpe_turno": bool,      # Q-035 giro 5: un'altra tua Unità della stessa razza è entrata in questo turno
              "units_le_opp": bool,      # Q-035 giro 5: controlli al più tante Unità quante l'avversario
              "played_cost_ge": int,
              "has_race": str}           # Q-035 giro 29: controlli un'Unità di questa razza     # Q-035 giro 5 (Risonanza): la carta giocata che la fa scattare costa almeno N                                              # Q-035: controlli un'altra Unità della stessa razza                                                 # Q-034: tipo della carta in cima ai tuoi Scarti
SELECTOR = {"side", "cost_le", "ready", "power_le", "keyword", "attacker", "kind", "any", "if"}
OPS = {"draw": {"n"}, "att_mod": {"n"}, "def_mod": {"n"},
       "stanca": {"target", "sel"}, "defeat": {"target", "sel"}, "raddrizza": {"target", "sel"},
       "bounce": {"target", "sel"},                  # R-026: l'Unità torna in mano al suo proprietario
       "recover": {"from", "sel", "n"},   # R-026: riprendi in mano dai tuoi Scarti una carta che soddisfa "sel"
       "reanimate": {"sel", "n"},                    # Q-034 F9: rimetti in gioco Ruotata un'Unità dai tuoi Scarti
       "defeat_relic": {"sel"},                      # Q-034 F8: sconfiggi una Reliquia avversaria (sel: cost_le)
       "seal": set()}                                # Q-034 F8: la carta in cima agli Scarti avversari va in fondo al suo mazzo
RECOVER_SEL = {"kind", "cost_le", "without_trigger"}
G1_NO_REWARD = {"draw", "recover", "reanimate"}
# R-027 (Q-029), regole di set ratificate: eventi che possono scattare nel turno avversario
OPP_TURN_EVENTS = {"on_oppose", "on_defeats_attacker", "on_own_reaction", "on_own_unit_defeats_unit"}                    # G1: un sacrificio non dà mai come premio pescare o riprendere carte
OP_TARGETS = {"chosen", "self", "opposer", "attacker"}


def _free(k):
    return k.startswith("_") or k in DESCRIPTIVE


class _V:
    def __init__(self):
        self.errors = []

    def err(self, where, msg):
        self.errors.append(f"{where}: {msg}")

    def keys(self, where, d, allowed):
        if not isinstance(d, dict):
            self.err(where, f"atteso un oggetto, trovato {d!r}")
            return False
        for k in d:
            if k not in allowed and not _free(k):
                self.err(where, f"chiave sconosciuta '{k}'")
        return True

    def num(self, where, v, dyn=True):
        if isinstance(v, bool) or v is None:
            self.err(where, f"valore non numerico {v!r}")
        elif isinstance(v, numbers.Number):
            return
        elif isinstance(v, str):
            if not v.lstrip("-").startswith("@"):
                self.err(where, f"valore '{v}' (atteso numero o '@parametro')")
        elif isinstance(v, dict) and dyn:
            if "scars" in v:
                if set(v) != {"scars"} or v["scars"] not in ("own", "opp"):
                    self.err(where, f"valore dinamico {v!r} (atteso {{\"scars\": \"own\"|\"opp\"}})")
            elif "discard" in v:                            # Q-034 giro 8: per ogni carta di un tipo nei tuoi Scarti
                self.keys(where, v, {"discard", "max"})
                if v["discard"] != "any" and v["discard"] not in TYPES:
                    self.err(where, f"tipo '{v['discard']}' (atteso un tipo di carta o \"any\")")
                if "max" not in v:
                    self.err(where, "un valore \"per ogni\" vuole un tetto \"max\"")
                else:
                    self.num(where + ".max", v["max"], dyn=False)
            elif "n" in v:
                self.keys(where, v, {"n", "plus", "if"})
                self.num(where + ".n", v["n"])
                self.num(where + ".plus", v.get("plus", 0))
                self.conds(where + ".if", v.get("if"))
            else:
                self.err(where, f"valore dinamico sconosciuto {v!r}")
        else:
            self.err(where, f"valore {v!r}")

    def conds(self, where, conds):
        if conds is None:
            return
        if not isinstance(conds, list):
            self.err(where, "'if' deve essere una lista")
            return
        for c in conds:
            if not isinstance(c, dict) or len(c) != 1:
                self.err(where, f"condizione {c!r} (una chiave per condizione)")
                continue
            (k, v), = c.items()
            t = CONDITIONS.get(k)
            if t is None:
                self.err(where, f"condizione sconosciuta '{k}'")
            elif t is int and (isinstance(v, bool) or not isinstance(v, int)):
                self.err(where, f"condizione '{k}' vuole un intero")
            elif t is not int and not isinstance(v, t):
                self.err(where, f"condizione '{k}' vuole {t.__name__}")
            elif k in ("attacker_has", "target_has", "first_attack_kw") and v not in KEYWORDS:
                self.err(where, f"parola chiave sconosciuta '{v}'")

    def selector(self, where, sel):
        if not self.keys(where, sel, SELECTOR):
            return
        if sel.get("side", "own") not in ("own", "opp"):
            self.err(where, f"side '{sel['side']}'")
        for k in ("cost_le", "power_le"):
            if k in sel:
                self.num(f"{where}.{k}", sel[k])
        if "ready" in sel and not isinstance(sel["ready"], bool):
            self.err(where, "'ready' vuole true/false")
        if "keyword" in sel and sel["keyword"] not in KEYWORDS:
            self.err(where, f"parola chiave sconosciuta '{sel['keyword']}'")
        if "kind" in sel and sel["kind"] != "unit":
            self.err(where, f"kind '{sel['kind']}' (solo \"unit\")")
        self.conds(where + ".if", sel.get("if"))
        for i, s2 in enumerate(sel.get("any", [])):
            self.selector(f"{where}.any[{i}]", s2)

    def ops(self, where, ops, has_target, mods_ok):
        if not isinstance(ops, list):
            self.err(where, "'do' deve essere una lista")
            return
        for i, o in enumerate(ops):
            w = f"{where}[{i}]"
            if not isinstance(o, dict) or "op" not in o:
                self.err(w, "op senza 'op'")
                continue
            allowed = OPS.get(o["op"])
            if allowed is None:
                self.err(w, f"op sconosciuta '{o['op']}'")
                continue
            self.keys(w, o, allowed | {"op", "if"})
            self.conds(w + ".if", o.get("if"))
            if "n" in allowed:
                self.num(w + ".n", o.get("n", 0), dyn=False)
            if o["op"] in ("att_mod", "def_mod") and not mods_ok:
                self.err(w, f"'{o['op']}' vale solo in Reazioni e trigger on_attack/on_oppose")
            if o["op"] in ("reanimate", "defeat_relic"):
                f = o.get("sel", {})
                if self.keys(w + ".sel", f, {"cost_le"}) and "cost_le" in f:
                    self.num(w + ".sel.cost_le", f["cost_le"])
            if o["op"] == "recover":
                if o.get("from", "discard") != "discard":
                    self.err(w, f"from '{o['from']}' (solo \"discard\")")
                f = o.get("sel", {})
                if self.keys(w + ".sel", f, RECOVER_SEL):
                    if "kind" in f and f["kind"] not in TYPES:
                        self.err(w + ".sel", f"kind '{f['kind']}'")
                    if "cost_le" in f:
                        self.num(w + ".sel.cost_le", f["cost_le"])
                    if "without_trigger" in f and f["without_trigger"] not in EVENTS:
                        self.err(w + ".sel", f"evento sconosciuto '{f['without_trigger']}'")
            if "target" in allowed:
                t = o.get("target", "chosen")
                if t not in OP_TARGETS:
                    self.err(w, f"target '{t}' (ammessi: {sorted(OP_TARGETS)})")
                elif t == "chosen" and not has_target:
                    self.err(w, "target 'chosen' senza un selettore 'target' nell'abilità")
                if "sel" in o:
                    self.selector(w + ".sel", o["sel"])

    def safe_draws(self, where, ops, outer=None):
        """R-027 (2): fuori dal proprio turno ogni `draw` ha {"deck_nonempty": true} (mai Vita persa a mazzo vuoto)."""
        guard = any(c == {"deck_nonempty": True} for c in outer or [] if isinstance(c, dict))
        for i, o in enumerate(ops if isinstance(ops, list) else []):
            if isinstance(o, dict) and o.get("op") == "draw" and not guard \
                    and {"deck_nonempty": True} not in (o.get("if") or []):
                self.err(f"{where}[{i}]", "R-027 (2): una pesca fuori dal tuo turno vuole {\"deck_nonempty\": true}")

    def costs(self, where, costs, tactic=False):
        if costs is None:
            return
        if not isinstance(costs, list):
            self.err(where, "'costs' deve essere una lista")
            return
        for i, c in enumerate(costs):
            self.cost(f"{where}[{i}]", c, nested=False, tactic=tactic)

    def cost(self, where, c, nested, tactic=False):
        """One cost: {"lose_life": N, "floor": F}, {"stanca_own": N} (Stanca N tue Unità Pronte),
        {"sacrifice": N} (G1: N tue Unità Pronte senza Assalto negli Scarti; solo nelle Tattiche) or
        {"any": [cost, ...]} (paghi uno dei costi a scelta; Q-026 M1)."""
        if not isinstance(c, dict):
            self.err(where, "un costo è un oggetto")
            return
        if "any" in c and not nested:
            if self.keys(where, c, {"any"}):
                if not isinstance(c["any"], list) or len(c["any"]) < 2:
                    self.err(where, "'any' vuole una lista di almeno 2 costi")
                    return
                for j, x in enumerate(c["any"]):
                    self.cost(f"{where}.any[{j}]", x, nested=True, tactic=tactic)
        elif "sacrifice" in c:
            if self.keys(where, c, {"sacrifice"}) and (not isinstance(c["sacrifice"], int) or c["sacrifice"] < 1):
                self.err(where, "'sacrifice' vuole un intero ≥ 1")
            if not tactic:
                self.err(where, "G1: si sacrifica solo come costo aggiuntivo di una Tattica")
        elif "stanca_own" in c:
            if self.keys(where, c, {"stanca_own"}) and (not isinstance(c["stanca_own"], int) or c["stanca_own"] < 1):
                self.err(where, "'stanca_own' vuole un intero ≥ 1")
        elif self.keys(where, c, {"lose_life", "floor"}):
            if not isinstance(c.get("lose_life"), int):
                self.err(where, "'lose_life' vuole un intero")

    def ability(self, where, ab):
        if not isinstance(ab, dict):
            self.err(where, "abilità non è un oggetto")
            return
        kinds = [k for k in ("static", "trigger", "activated", "modifier") if k in ab]
        if len(kinds) != 1:
            self.err(where, f"un'abilità ha esattamente uno fra static/trigger/activated/modifier (trovati {kinds})")
            return
        kind = kinds[0]
        if kind == "static":
            allowed = STATICS.get(ab["static"])
            if allowed is None:
                self.err(where, f"statica sconosciuta '{ab['static']}'")
                return
            self.keys(where, ab, allowed | {"static"})
            if "value" in allowed:
                self.num(where + ".value", ab.get("value"))
            if "cap" in ab:
                self.num(where + ".cap", ab["cap"], dyn=False)
            if ab["static"] == "combat" and ab.get("role") != "defense":
                self.err(where, f"statica combat: role '{ab.get('role')}' (solo \"defense\")")
            if "stack" in ab and not isinstance(ab["stack"], bool):
                self.err(where, "'stack' vuole true/false")
            if "applies_to" in ab:
                self.selector(where + ".applies_to", ab["applies_to"])
            self.conds(where + ".if", ab.get("if"))
        elif kind == "trigger":
            self.keys(where, ab, {"trigger", "if", "target", "do", "stack", "tipo"})
            if ab.get("trigger") == "on_own_play" and ab.get("tipo") not in TYPES:
                self.err(where, "Risonanza: 'tipo' vuole unit/tactic/relic/reaction")
            if "stack" in ab and not isinstance(ab["stack"], bool):
                self.err(where, "'stack' vuole true/false")
            if ab["trigger"] not in EVENTS:
                self.err(where, f"evento sconosciuto '{ab['trigger']}'")
            if ab["trigger"] in OPP_TURN_EVENTS:
                self.safe_draws(where + ".do", ab.get("do", []), ab.get("if"))
            if (ab["trigger"] in OPP_TURN_EVENTS or (ab["trigger"] == "on_own_play" and ab.get("tipo") == "reaction")) \
                    and any(o.get("op") == "stanca" for o in ab.get("do", [])):
                self.err(where, "Stanca vale solo nel tuo turno (Q-016): qui scatterebbe nel turno avversario e non farebbe nulla")
            self.conds(where + ".if", ab.get("if"))
            if "target" in ab:
                self.selector(where + ".target", ab["target"])
            self.ops(where + ".do", ab.get("do", []), "target" in ab, ab["trigger"] in COMBAT_EVENTS)
        elif kind == "activated":
            self.keys(where, ab, {"activated", "cost", "costs", "target", "do"})
            self.num(where + ".cost", ab.get("cost", 0), dyn=False)
            self.costs(where + ".costs", ab.get("costs"))
            if "target" in ab:
                self.selector(where + ".target", ab["target"])
            self.ops(where + ".do", ab.get("do", []), "target" in ab, False)
        else:
            self.keys(where, ab, {"modifier", "value"})
            if ab["modifier"] not in MODIFIERS:
                self.err(where, f"modificatore sconosciuto '{ab['modifier']}'")

    def card(self, c):
        cid = c.get("id", "?")
        self.keys(cid, c, CARD_KEYS)
        if c.get("type") not in TYPES:
            self.err(cid, f"type '{c.get('type')}'")
        self.num(cid + ".cost", c.get("cost"), dyn=False)
        for k in c.get("keywords", []):
            if k not in KEYWORDS:
                self.err(cid, f"parola chiave sconosciuta '{k}'")
        for k, v in (c.get("kw_params") or {}).items():
            if k not in KW_PARAMS:
                self.err(cid, f"kw_params: chiave sconosciuta '{k}'")
            self.num(f"{cid}.kw_params.{k}", v, dyn=False)
        for i, ab in enumerate(c.get("abilities") or []):
            self.ability(f"{cid}.abilities[{i}]", ab)
        tactic = c.get("type") == "tactic"
        self.costs(cid + ".costs", c.get("costs"), tactic)
        if c.get("play") is not None:
            p = c["play"]
            if self.keys(cid + ".play", p, {"target", "do", "costs", "modes"}):
                if "target" in p:
                    self.selector(cid + ".play.target", p["target"])
                self.costs(cid + ".play.costs", p.get("costs"), tactic)
                self.ops(cid + ".play.do", p.get("do", []), "target" in p, False)
                for i, m in enumerate(p.get("modes") or []):     # Q-034 F10: carta modale, scegli uno
                    w = f"{cid}.play.modes[{i}]"
                    if self.keys(w, m, {"target", "do", "if"}):   # Q-035 giro 29: "if" = il modo si sceglie solo se vale
                        if "target" in m:
                            self.selector(w + ".target", m["target"])
                        self.ops(w + ".do", m.get("do", []), "target" in m, False)
        all_costs = list(c.get("costs") or []) + list((c.get("play") or {}).get("costs") or [])
        if tactic and any("sacrifice" in x or any("sacrifice" in y for y in x.get("any", [])) for x in all_costs
                          if isinstance(x, dict)):
            bad = sorted({o.get("op") for o in (c.get("play") or {}).get("do", []) if isinstance(o, dict)} & G1_NO_REWARD)
            if bad:
                self.err(cid, f"G1: una Tattica con sacrificio non pesca né riprende carte ({', '.join(bad)})")
        if c.get("react") is not None:
            r = c["react"]
            if self.keys(cid + ".react", r, {"do", "do_from_scars", "play_if"}):
                for k in ("do", "do_from_scars"):
                    if k in r:
                        self.ops(f"{cid}.react.{k}", r[k], False, True)
                        self.safe_draws(f"{cid}.react.{k}", r[k])
                self.conds(cid + ".react.play_if", r.get("play_if"))
                if c.get("cost") == 0:                       # R-027 (4)
                    if not r.get("play_if"):
                        self.err(cid, "R-027 (4): una Reazione a costo 0 vuole almeno una condizione in 'play_if'")
                    if any(isinstance(o, dict) and "target" in o for k in ("do", "do_from_scars") for o in r.get(k) or []):
                        self.err(cid, "R-027 (4): una Reazione a costo 0 non ha effetti dopo lo scontro (op con 'target')")
        if c.get("type") == "reaction":                      # R-027 (1): costi in Vita solo nella tua fase principale
            def life(x):
                return isinstance(x, dict) and ("lose_life" in x or any(life(y) for y in x.get("any") or []))
            if any(life(x) for x in c.get("costs") or []):
                self.err(cid, "R-027 (1): una Reazione non ha costi in Vita (si paga nel turno avversario)")
        for fld in ("fianco", "cenere"):                     # Q-035: Fianco (Unità) e Cenere (quando Attizzata)
            if c.get(fld) is not None:
                sp = c[fld]
                if fld == "fianco" and c.get("type") != "unit":
                    self.err(cid + ".fianco", "solo le Unità hanno Fianco")
                if self.keys(cid + "." + fld, sp, {"target", "do", "power"} if fld == "fianco" else {"target", "do"}):
                    if fld == "fianco" and not 0 <= sp.get("power", 0) <= 1:
                        self.err(cid + ".fianco.power", "al massimo +1 Forza (Q-035)")
                    if "target" in sp:
                        self.selector(cid + "." + fld + ".target", sp["target"])
                    self.ops(cid + "." + fld + ".do", sp.get("do", []), "target" in sp, False)
        if c.get("race") is not None and not isinstance(c.get("race"), str):
            self.err(cid + ".race", "testo")
        if c.get("spezza") is not None:                      # Q-034: Spezza nella tua fase principale
            sp = c["spezza"]
            if c.get("type") != "relic":
                self.err(cid, "Q-034: Spezza solo sulle Reliquie")
            if self.keys(cid + ".spezza", sp, {"target", "do"}):
                if "target" in sp:
                    self.selector(cid + ".spezza.target", sp["target"])
                self.ops(cid + ".spezza.do", sp.get("do", []), "target" in sp, False)
        if c.get("react") is not None and c.get("type") not in ("reaction", "relic"):
            self.err(cid, "Q-034: 'react' solo su Reazioni e Reliquie (Spezza in C4)")
        def scia_types(x):
            if isinstance(x, dict):
                for k, v in x.items():
                    if k == "scia":
                        yield v
                    else:
                        yield from scia_types(v)
            elif isinstance(x, list):
                for y in x:
                    yield from scia_types(y)
        for t in set(scia_types({k: c.get(k) for k in ("abilities", "play", "react", "spezza")})):
            if t not in TYPES:
                self.err(cid, f"Q-034: Scia di tipo sconosciuto '{t}'")
            elif t == c.get("type"):
                self.err(cid, "Q-034: nessuna carta ha Scia del proprio tipo")
        if c.get("type") == "reaction" and not c.get("react"):
            self.err(cid, "Reazione senza 'react'")

    def leader(self, l):
        lid = l.get("id", "?")
        self.keys(lid, l, LEADER_KEYS)
        for k in ("life", "tempra"):                         # R-032: valori per Leader, interi positivi
            if k in l and (not isinstance(l[k], int) or isinstance(l[k], bool) or l[k] < 1):
                self.err(lid, f"R-032: '{k}' del Leader deve essere un intero ≥ 1")
        if "tempra_fissa" in l and not isinstance(l["tempra_fissa"], bool):
            self.err(lid, "R-032: 'tempra_fissa' del Leader è true o false")
        for side in ("base", "awakened"):
            for i, ab in enumerate(l.get(side) or []):
                self.ability(f"{lid}.{side}[{i}]", ab)


def validate(raw):
    """List of error strings for a card file already parsed from JSON (empty = valid)."""
    v = _V()
    seen = set()
    for c in raw.get("cards", []):
        if c.get("id") in seen:
            v.err(c.get("id"), "id duplicato")
        seen.add(c.get("id"))
        v.card(c)
    for l in raw.get("leaders", []):
        v.leader(l)
    return v.errors
