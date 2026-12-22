"""L'avversario del computer nell'app: gli agenti di sim/v02, senza le mosse che al tavolo sembrano assurde.

- normale: l'agente semplice (euristiche, scontri all'equilibrio);
- difficile: l'agente forte (cerca fra le mosse provando molte continuazioni), con un tempo massimo per turno.

A tutti e due si tolgono gli attacchi al Leader che non possono dare niente: quelli che falliscono anche con
tutte le gemme e quelli contro un Leader che in questo turno non può perdere altre Vite. Le Unità restano
così dritte, pronte a opporsi."""
import math
import time

from sim.v02.agents import MCTSAgent2, determinize, evaluate

LIVELLI = {"normale": "Normale", "difficile": "Difficile"}
TEMPO_MOSSA, TEMPO_TURNO = 0.6, 2.0         # secondi: il server risponde quando il computer ha finito il turno


def protetto(s, d):
    """Il Leader di d non può perdere Vite adesso: Saldo pieno (§9.3) o 0 Vite con una Cicatrice fresca (§9.2)."""
    p = s.p[d]
    return p.fresh() >= s.saldo_cap() or (not p.life and p.fresh() > 0)


class Avversario(MCTSAgent2):
    def __init__(self, livello="normale", seed=None):
        super().__init__(seed=seed)
        self.livello = livello
        self.turno, self.speso = None, 0.0

    def _sensate(self, s):
        acts = s.legal_actions()
        if s.phase != "main":
            return acts
        inutile = protetto(s, 1 - s.active)

        def vana(act):
            if act[0] != "attack" or len(act) != 2:
                return False
            if self._null_attack(s, act):
                return True
            return inutile and self._senza_effetti(s, act)
        return [a for a in acts if not vana(a)] or acts

    def _senza_effetti(self, s, act):
        """L'attaccante non ha un'abilità che scatta attaccando: senza Vite da togliere non ottiene niente."""
        from sim.v02.engine import CARDS
        a = s.active
        ab = s.leader_abilities(a) if act[1] == "L" else CARDS[s.unit(a, act[1]).cid].abilities
        return not any(x.get("trigger") == "on_attack" for x in ab)

    def _semplice(self, s, acts):
        c = s.clone()
        c.legal_actions = lambda: acts
        return self.base.act(c)

    def act(self, s):
        acts = self._sensate(s)
        if len(acts) == 1:
            return acts[0]
        mossa = self._semplice(s, acts)
        if self.livello != "difficile" or s.phase not in ("main", "oppose", "oppose_after"):
            return mossa
        turno = (s.round, s.active)
        if turno != self.turno:
            self.turno, self.speso = turno, 0.0
        inizio = time.monotonic()
        fine = inizio + min(TEMPO_MOSSA, TEMPO_TURNO - self.speso)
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
        migliore = max(acts, key=lambda x: stats[x][0])
        if stats[mossa][0] and media(migliore) - media(mossa) < self.margin:
            return mossa
        return migliore
