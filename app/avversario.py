"""L'avversario del computer nell'app: gli agenti di sim/v02, senza le mosse che al tavolo sembrano assurde.

- normale: l'agente semplice (euristiche, scontri all'equilibrio);
- difficile: l'agente forte (cerca fra le mosse provando molte continuazioni), con un tempo massimo per turno.

A tutti e due si tolgono gli attacchi al Leader che non possono dare niente: quelli che falliscono anche con
tutte le gemme e quelli contro un Leader che in questo turno non può perdere altre Vite. Le Unità restano
così dritte, pronte a opporsi."""
import math
import time

from sim.v02.agents import MCTSAgent2, determinize, evaluate
from sim.v02.engine import CARDS

LIVELLI = {"normale": "Normale", "difficile": "Difficile"}
TEMPO_MOSSA, TEMPO_TURNO = 0.6, 2.0         # secondi: il server risponde quando il computer ha finito il turno


def protetto(s, d):
    """Il Leader di d non può perdere Vite adesso: Saldo pieno (§9.3) o 0 Vite con una Cicatrice fresca (§9.2)."""
    p = s.p[d]
    return p.fresh() >= s.saldo_cap() or (not p.life and p.fresh() > 0)


def _furia_piu_alta(cid):
    """La Furia più esigente scritta sulla carta: quante Cicatrici chiede (0 se non ne ha)."""
    def cerca(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k in ("furia", "scars_ge") and isinstance(v, int):
                    yield v
                yield from cerca(v)
        elif isinstance(x, (list, tuple)):
            for y in x:
                yield from cerca(y)
    return max(cerca(CARDS[cid].abilities), default=0)


class Avversario(MCTSAgent2):
    def __init__(self, livello="normale", seed=None):
        super().__init__(seed=seed)
        self.livello = livello
        self.turno, self.speso = None, 0.0

    def _sensate(self, s):
        acts = s.legal_actions()
        if s.phase in ("pugno_att", "impeto"):
            return self._impegni(s, acts)
        if s.phase == "brucia":                             # non butta una copia della carta che sta giocando
            return [a for a in acts if a[1] != s.pending[0]] or acts
        if s.phase != "main":
            return self._salvezza(s, acts)
        inutile = protetto(s, 1 - s.active)
        me = s.p[s.active]
        furia = max((_furia_piu_alta(u.cid) for u in me.units), default=0)
        # Alle Corde contro chi non lo è: le carte non mangiano le gemme della Guardia, e le Unità restano dritte a
        # difendere, salvo un colpo al Leader che va a segno di sicuro con le gemme che avanzano
        in_bilico = s.alle_corde(s.active) and not s.alle_corde(1 - s.active)
        tenere = min(s.guard_max(s.active), me.brace)
        altro = s.p[1 - s.active]
        nessuno_si_oppone = not any(u.ready for u in altro.units)

        def scopre(act):
            c = s.clone()
            c.step(act)
            while c.phase == "brucia":
                c.step(c.legal_actions()[0])
            return not c.over and c.phase == "main" and c.p[s.active].brace < tenere

        def scopre_attaccando(act):
            sicuro = len(act) == 2 and nessuno_si_oppone and s.preview(act[1], None, max(0, me.brace - tenere), altro.guard)[2][0]
            return act[1] != "L" and not sicuro

        def vana(act):
            if act[0] == "rim":                             # la Reazione si gioca anche da lì, e la Furia si spegnerebbe
                return CARDS[act[1]].type == "reaction" or len(me.scars) <= furia
            if in_bilico and (act[0] == "attack" and scopre_attaccando(act) or act[0] in ("play", "eco") and scopre(act)):
                return True
            if act[0] == "spezza":                          # riprende una carta che negli Scarti non c'è
                rec = [x.get("sel") or {} for x in CARDS[act[1]].spezza.get("do", ()) if x.get("op") == "recover"]
                return bool(rec) and all(s.recover_choice(s.active, {**f, **({"cost_le": s.num(f["cost_le"], s.active)} if "cost_le" in f else {})}) is None for f in rec)
            if act[0] == "attack" and len(act) > 2:        # una Caccia che non abbatte neanche con tutte le gemme
                return not s.preview(act[1], act[2], s.p[s.active].brace, 0)[2][2] and self._senza_effetti(s, act)
            if act[0] == "attizza":                         # una Reazione buttata senza che la sua Cenere faccia qualcosa
                return self._cenere_vuota(s, act[1])
            if act[0] == "play" and len(act) > 4 and isinstance(act[4], tuple) and act[4][0] == "congedo":
                u = s.unit(s.active, act[4][1])             # manda via un'Unità dritta più forte di quella che entra
                return u.ready and s.unit_power(s.active, u, outside=True) > (CARDS[act[1]].power or 0)
            if act[0] != "attack":
                return False
            if self._null_attack(s, act):
                return True
            return (inutile or not s.preview(act[1], None, s.p[s.active].brace, 0)[2][0]) and self._senza_effetti(s, act)
        buone = [a for a in acts if not vana(a)] or acts
        # il Leader non serve a difendere: se colpisce con le gemme che avanzano oltre la Guardia piena e nessuno
        # può opporsi, il turno non finisce lì
        if ("attack", "L") in buone and not inutile and not any(u.ready for u in s.p[1 - s.active].units):
            c = s.clone()
            c.step(("attack", "L"))
            if c.phase in ("pugno_att", "impeto") and self._riesce(c, max(0, s.p[s.active].brace - s.guard_max(s.active))):
                buone = [a for a in buone if a[0] != "end"]
        return buone

    @staticmethod
    def _cenere_vuota(s, cid):
        from .core import cenere_a_vuoto
        return not CARDS[cid].cenere or cenere_a_vuoto(s, cid)

    @staticmethod
    def _riesce(s, a, k=0):
        """L'impegno di a gemme colpisce, se chi difende mette k gemme di Guardia e nessuna carta."""
        cb = s.combat
        fa, db, _ = s.compute(a, k, None, cb.opposer)
        hit, _, dif_ko = s.outcome(fa, db, cb.opposer, a_gems=a)
        return hit or dif_ko

    def _impegni(self, s, acts):
        """Via gli impegni che falliscono anche contro chi non si difende, quando un altro riesce. Sul colpo
        finale si mette quanto basta a superare tutta la Guardia, o almeno a costringere a usarla."""
        d = 1 - s.active
        utili = [x for x in acts if x[0] == "gems" and self._riesce(s, x[1])]
        if not utili:
            return acts
        if s.combat.target() is None and s.alle_corde(d) and not protetto(s, d):
            return [x for x in utili if self._riesce(s, x[1], s.p[d].guard)][:1] or utili[-1:]
        return utili

    def _salvezza(self, s, acts):
        """Se il colpo chiuderebbe la partita, restano solo le difese che lo fermano (quando ce ne sono)."""
        cb, d = s.combat, 1 - s.active
        if s.decider() != d or cb.hunted is not None or cb.opposer is not None or not s.alle_corde(d) or protetto(s, d):
            return acts

        def ferma(a, k, react):
            fa, db, _ = s.compute(a, k, react, None)
            return not s.outcome(fa, db, None, a_gems=a)[0]
        parate = [x for x in acts if x[0] == "parry"]
        if parate and cb.a is not None:
            return [x for x in parate if ferma(cb.a, x[1], x[2])] or [x for x in acts if x[0] != "parry"] or acts
        opposte = [x for x in acts if x[0] == "oppose"]
        if s.phase == "oppose" and opposte:                 # si oppone, se senza non fermerebbe ogni impegno possibile
            difese = s._parry_options(d)
            if not all(any(ferma(a, x[1], x[2]) for x in difese) for a in range(s.p[s.active].brace + 1)):
                return opposte
        return acts

    def _senza_effetti(self, s, act):
        """L'attaccante non ha un'abilità che scatta attaccando, o non ha su chi usarla: se il colpo non può
        togliere Vite non ottiene niente."""
        from sim.v02.engine import CARDS
        a = s.active
        ab = s.leader_abilities(a) if act[1] == "L" else CARDS[s.unit(a, act[1]).cid].abilities
        return not any(x.get("trigger") == "on_attack" and s._targets(a, x.get("target")) for x in ab)

    def _semplice(self, s, acts):
        c = s.clone()
        c.legal_actions = lambda: acts
        return self.base.act(c)

    def act(self, s):
        acts = self._sensate(s)
        if len(acts) == 1:
            return acts[0]
        mossa = self._semplice(s, acts)
        if mossa not in acts:                   # l'agente semplice pesa le difese da sé: fra quelle rimaste, la meno cara
            spesa = lambda x: x[1] + (0 if x[0] != "parry" or x[2] is None else 1.5 if x[2][1] == "relic" else 1 + 0.5 * (len(x[2]) > 2))
            return min((x for x in acts if x[0] == "parry"), key=spesa, default=acts[0])     # negli impegni: il primo che colpisce
        if self.livello != "difficile" or s.phase not in ("main", "oppose", "oppose_after"):
            return mossa
        turno = (s.round, s.active)
        if turno != self.turno:
            self.turno, self.speso = turno, 0.0
        inizio = time.monotonic()
        fine = inizio + min(TEMPO_MOSSA, TEMPO_TURNO - self.speso)
        acts = [mossa] + [a for a in acts if a != mossa]        # come forte3: la mossa semplice si prova per prima
        me, stats, tot = s.decider(), {a: [0, 0.0] for a in acts}, 0
        while time.monotonic() < fine:
            tot += 1
            a = max(acts, key=lambda x: stats[x][1] / stats[x][0] + self.c * math.sqrt(math.log(tot) / stats[x][0])
                    if stats[x][0] else float("inf"))
            c = determinize(s, me, self.rng)
            c.step(a)
            for _ in range(400):
                if c.over:
                    break
                c.step(self.fast.act(c))
            stats[a][0] += 1
            stats[a][1] += evaluate(c, me)
        self.speso += time.monotonic() - inizio
        if tot < 2 * len(acts):                 # troppo poco tempo per fidarsi
            return mossa
        media = lambda x: stats[x][1] / stats[x][0]
        migliore = max(acts, key=lambda x: (stats[x][0], media(x)))     # a pari prove, quella che è andata meglio
        if stats[mossa][0] and media(migliore) - media(mossa) < self.margin:
            return mossa
        return migliore
