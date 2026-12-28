"""Players for the v0.2 core.

The pugno is a small simultaneous zero-sum game. Every agent solves it the same way
(esperimento.md §3): a matrix M[a][(d, r)] of the attacker's value for each pair of
pugno contents, each cell = evaluate() of the state after the combat + a shadow price
`lam` for every gem left unspent, solved by regret matching. The mixed move is sampled
from the agent's own random source, separate from the game seed, so arms stay paired.

  RuleAgent2("semplice")  heuristics in the main phase, equilibrium pugno
  RuleAgent2(det=True)    same, but pure maxmin pugno (control for the exploitability test)
  BestResponseAgent       knows the opponent's pugno distribution and best-responds
  MCTSAgent2("forte")     ISMCTS in the main phase and for oppositions, equilibrium pugno
"""
import math
import random

import numpy as np

from .engine import CARDS, split_target, scia_types as _scia_types

LAMBDA = 0.03


# ---------------------------------------------------------------------------- evaluation
def raw_eval(s, q):
    me, op = s.p[q], s.p[1 - q]
    late = s.r.raddrizzo == "fine"

    def side(p, who):
        v = 1.6 * len(p.life)
        if not p.life:
            v -= 2.5
        v += 0.25 * min(len(p.hand), 7)
        v += 0.12 * sum(1 for sc in p.scars if not sc[1]) + 0.04 * len(p.scars)
        for u in p.units:
            v += 0.35 + 0.18 * s.unit_power(who, u)
            if u.ready or not late:
                v += 0.1
        v += 0.5 if p.awakened else 0
        v += s.r.ia_valore_reliquia * len(p.relics)       # Q-034: una Reliquia sul tavolo vale (Spezza non è gratis)
        return v
    return side(me, q) - side(op, 1 - q)


def evaluate(s, q):
    """Win estimate in [0, 1] for player q (gems excluded: they are priced by lam)."""
    if s.over:
        if s.winner is None:
            return 0.5
        return 1.0 if s.winner == q else 0.0
    return 1 / (1 + math.exp(-raw_eval(s, q) / 3.0))


# ---------------------------------------------------------------------------- the pugno game
def regret_matching(M, iters=300):
    """Zero-sum matrix game: row player maximises M, column player minimises.
    Saddle points are returned directly; otherwise regret matching+ with linear
    averaging (converges much faster than plain regret matching). Average strategies."""
    n, m = M.shape
    row_min = M.min(axis=1)
    col_max = M.max(axis=0)
    i, j = int(np.argmax(row_min)), int(np.argmin(col_max))
    if row_min[i] >= col_max[j] - 1e-12:
        x = np.zeros(n); y = np.zeros(m)
        x[i] = 1; y[j] = 1
        return x, y
    rx = np.zeros(n); ry = np.zeros(m)
    sx = np.zeros(n); sy = np.zeros(m)
    x = np.full(n, 1.0 / n); y = np.full(m, 1.0 / m)
    for t in range(1, iters + 1):
        u_rows = M @ y
        rx = np.maximum(rx + u_rows - x @ u_rows, 0)
        tx = rx.sum()
        x = rx / tx if tx > 0 else np.full(n, 1.0 / n)
        u_cols = x @ M
        ry = np.maximum(ry + (u_cols @ y) - u_cols, 0)
        ty = ry.sum()
        y = ry / ty if ty > 0 else np.full(m, 1.0 / m)
        sx += t * x; sy += t * y
    return sx / sx.sum(), sy / sy.sum()


class PugnoGame:
    """Builds the payoff matrix for the current combat from attacker a's point of view."""

    def __init__(self, s, lam=LAMBDA, defender_hand=None, opposer="current", lam_cap=False):
        self.s = s
        self.lam = lam
        self.lam_cap = lam_cap      # R-011: the attacker's unspent gems are worth lam only up to its Guardia cap
        self.a, self.d = s.active, 1 - s.active
        self.cache = {}
        self.base = s
        if defender_hand is not None:            # determinization seen by the attacker
            self.base = s.clone()
            self.base.p[self.d].hand = list(defender_hand)
        self.opposer = s.combat.opposer if opposer == "current" else opposer
        st = self.base
        self.B = st.p[self.a].brace
        self.G = st.p[self.d].guard
        self.rows = list(range(self.B + 1))
        self.cols = [act for act in st._parry_options(self.d)]   # ("parry", k, react)
        self.opp_choices = [None] + st.opposer_options()

    def _value_outcome(self, a_gems, d_gems, react, opposer):
        st = self.base
        fa, db, _ = st.compute(a_gems, d_gems, react, opposer)
        hit, ad, od = st.outcome(fa, db, opposer, a_gems=a_gems)
        used = react if st.react_paid(react, d_gems, opposer) else None
        key = (hit, ad, od, used, opposer)
        v = self.cache.get(key)
        if v is None:
            c = st.clone()
            cb = c.combat
            if opposer is not None and cb.opposer is None:
                c._oppose(opposer)
            cb.a, cb.d, cb.react = a_gems, d_gems, react
            c.p[self.a].brace = max(c.p[self.a].brace, a_gems)
            c.p[self.d].guard = max(c.p[self.d].guard, d_gems)
            c._open_and_resolve()
            v = evaluate(c, self.a)
            self.cache[key] = v
        return v

    def cell(self, a_gems, col, opposer_mode):
        _, d_gems, react = col
        kept = self.B - a_gems
        if self.lam_cap:
            kept = min(kept, self.base.guard_max(self.a))
        gems = self.lam * kept - self.lam * (self.G - d_gems)
        if opposer_mode == "after":
            best = None
            for o in self.opp_choices:
                v = self._value_outcome(a_gems, d_gems, react, o) + (0.01 if o is not None else 0)
                best = v if best is None else min(best, v)
            return best if best in (0.0, 1.0) else best + gems
        v = self._value_outcome(a_gems, d_gems, react, self.opposer)
        return v if v in (0.0, 1.0) else v + gems        # Q-034: una partita finita vale più di qualsiasi gemma

    def matrix(self, opposer_mode="fixed"):
        M = np.empty((len(self.rows), len(self.cols)))
        for i, a_gems in enumerate(self.rows):
            for j, col in enumerate(self.cols):
                M[i, j] = self.cell(a_gems, col, opposer_mode)
        return M


def _opposer_mode(s):
    return "after" if (s.r.opposizione == "dopo" and s.combat.opposer is None and s.phase in ("pugno_att", "pugno_def")) \
        else "fixed"


# ---------------------------------------------------------------------------- determinization
def unseen_for(s, q):
    """Cards of player 1-q that q cannot see: hand + deck + Vita, as one pool."""
    op = s.p[1 - q]
    return op.hand + op.deck + op.life


def sample_hand(s, q, rng):
    pool = unseen_for(s, q)
    n = len(s.p[1 - q].hand)
    return rng.sample(pool, n) if n <= len(pool) else list(pool)


def determinize(s, q, rng):
    c = s.clone()
    op = c.p[1 - q]
    pool = op.hand + op.deck + op.life
    rng.shuffle(pool)
    nh, nl = len(op.hand), len(op.life)
    op.hand, op.life, op.deck = pool[:nh], pool[nh:nh + nl], pool[nh + nl:]
    me = c.p[q]
    pool = me.deck + me.life
    rng.shuffle(pool)
    me.life, me.deck = pool[:len(me.life)], pool[len(me.life):]
    if c.combat is not None and c.phase == "pugno_def" and not c.combat.a_visible and q == c.active:
        pass
    return c


# ---------------------------------------------------------------------------- agents
class RuleAgent2:
    name = "semplice"

    def __init__(self, seed=None, lam=LAMBDA, iters=300, k_det=4, det=False, pay_life=False, lam_cap=False):
        self.lam_cap = lam_cap
        self.rng = random.Random((seed or 0) * 7919 + 17)     # separate from the game seed
        self.lam = lam
        self.iters = iters
        self.k_det = k_det
        self.det = det
        self.pay_life = pay_life                               # M14: paga sempre i costi in Vita

    # ------------------------------------------------ pugno decisions
    def attacker_strategy(self, s):
        """Mixed strategy over 0..B gems for the attacker (determinized over the defender's hand)."""
        mode = _opposer_mode(s)
        acc = None
        for _ in range(max(1, self.k_det)):
            g = PugnoGame(s, self.lam, lam_cap=self.lam_cap, defender_hand=sample_hand(s, s.active, self.rng))
            M = g.matrix(mode)
            if self.det or s.r.pugno != "simultaneo":
                x = np.zeros(M.shape[0]); x[int(np.argmax(M.min(axis=1)))] = 1
            else:
                x, _ = regret_matching(M, self.iters)
            acc = x if acc is None else acc + x
        return acc / acc.sum()

    def defender_strategy(self, s, a_seen=None):
        mode = _opposer_mode(s)
        g = PugnoGame(s, self.lam, lam_cap=self.lam_cap)
        M = g.matrix(mode)
        if a_seen is not None:
            y = np.zeros(M.shape[1]); y[int(np.argmin(M[a_seen]))] = 1
            return g.cols, y
        if self.det:
            y = np.zeros(M.shape[1]); y[int(np.argmin(M.max(axis=0)))] = 1
            return g.cols, y
        _, y = regret_matching(M, self.iters)
        return g.cols, y

    def _sample(self, probs):
        r = self.rng.random()
        acc = 0.0
        for i, p in enumerate(probs):
            acc += p
            if r <= acc:
                return i
        return len(probs) - 1

    def game_value(self, s, opposer):
        """Attacker's value of the pugno game if `opposer` is chosen now (defender's view)."""
        g = PugnoGame(s, self.lam, lam_cap=self.lam_cap, opposer=opposer)
        M = g.matrix("fixed")
        if s.r.pugno == "simultaneo" and not self.det:
            x, y = regret_matching(M, max(100, self.iters // 3))
            return float(x @ M @ y)
        return float(M.min(axis=1).max())

    def act(self, s):
        acts = s.legal_actions()
        if len(acts) == 1:
            return acts[0]
        ph = s.phase
        if ph == "pugno_att":
            x = self.attacker_strategy(s)
            return ("gems", self._sample(x))
        if ph == "pugno_def":
            seen = s.combat.a if s.combat.a_visible else None
            cols, y = self.defender_strategy(s, seen)
            return cols[self._sample(y)]
        if ph == "oppose":
            best, best_v = ("no_oppose",), self.game_value(s, None)
            for act in acts[1:]:
                u = s.unit(1 - s.active, act[1])
                v = self.game_value(s, act[1]) + (0.01 if not CARDS[u.cid].has("scudo") else 0)
                if v < best_v:
                    best, best_v = act, v
            return best
        if ph == "oppose_after":
            g = PugnoGame(s, self.lam, lam_cap=self.lam_cap, opposer=None)
            cb = s.combat
            best, best_v = ("no_oppose",), g._value_outcome(cb.a, cb.d, cb.react, None)
            for act in acts[1:]:
                v = g._value_outcome(cb.a, cb.d, cb.react, act[1]) + 0.01
                if v < best_v:
                    best, best_v = act, v
            return best
        if ph == "impeto":
            return ("gems", self._impeto(s))
        if ph == "risposta":
            return self._risposta(s, acts)
        if ph == "brucia":
            return self._burn_choice(s, acts)
        if ph in ("fianco_att", "fianco_def"):
            return self._fianco(s, acts)
        return self._main(s, acts)

    def _fianco(self, s, acts):
        """Q-035: Fianco se cambia l'esito dello scontro più di quanto vale tenere l'Unità Pronta
        (attaccante: può ancora attaccare; difensore: può opporsi)."""
        att = s.phase == "fianco_att"
        q = s.active if att else 1 - s.active
        sign = 1 if att else -1
        def val(act):
            c = s.clone()
            c.step(act)
            if c.over:
                return sign * (1.0 if c.winner == s.active else 0.0)
            if c.combat is None or c.phase not in ("oppose", "pugno_att", "pugno_def", "fianco_def", "impeto", "oppose_after"):
                return sign * evaluate(c, s.active)
            return sign * self.game_value(c, c.combat.opposer if c.phase != "oppose" else None)
        best, best_v = acts[0], val(acts[0])
        for act in acts[1:]:
            u = s.unit(q, act[1])
            keep = 0.04 if (att and not u.nuova) or (not att and u.uid in s.opposer_options()) else 0.01
            v = val(act) - keep
            if v > best_v:
                best, best_v = act, v
        return best

    @staticmethod
    def _burn_choice(s, acts):
        """R-028: brucia una carta che non sia una Reazione; fino al round 5 la più cara (lontana dalla Brace), poi la meno cara."""
        late = s.round >= 6
        return min(acts, key=lambda act: (not CARDS[act[1]].cenere, CARDS[act[1]].type == "reaction",
                                          CARDS[act[1]].cost if late else -CARDS[act[1]].cost, act[1]))

    # ------------------------------------------------ V2 control: face-up single answer
    def _risposta_values(self, s, a_gems):
        out = []
        g = PugnoGame(s, self.lam, lam_cap=self.lam_cap, opposer=None)
        for act in s.legal_actions() if s.phase == "risposta" else [("parry", 0, None)] + \
                [("oppose", uid) for uid in s.opposer_options()] + s._parry_options(1 - s.active)[1:]:
            if act[0] == "oppose":
                v = g._value_outcome(a_gems, 0, None, act[1]) + g.lam * (g.B - a_gems) - g.lam * g.G + 0.01
            else:
                v = g.cell(a_gems, act, "fixed")
            out.append((v, act))
        return out

    def _impeto(self, s):
        best, best_v = 0, None
        hand = sample_hand(s, s.active, self.rng)
        c = s.clone()
        c.p[1 - s.active].hand = hand
        for a_gems in range(s.p[s.active].brace + 1):
            v = min(x for x, _ in self._risposta_values(c, a_gems))
            if best_v is None or v > best_v:
                best, best_v = a_gems, v
        return best

    def _risposta(self, s, acts):
        return min(self._risposta_values(s, s.combat.a), key=lambda t: t[0])[1]

    # ------------------------------------------------ main phase heuristics
    def _main(self, s, acts):
        a = s.active
        pl, op = s.p[a], s.p[1 - a]
        by_kind = {}
        for act in acts:
            by_kind.setdefault(act[0], []).append(act)
        reserve = 0 if s.round <= 2 else 1
        # 1. leader / unit abilities with a target (a cost in Vita only with a margin, or always with pay_life)
        for act in by_kind.get("ability", []):
            if act[3] is not None and not str(act[1]).startswith("R:") \
                    and (self.pay_life or not self._ability_life_cost(s, act) or len(pl.life) >= 4):
                return act
        # 2. cards: most expensive first, keeping a small reserve for the pugno
        plays = []
        for act in by_kind.get("play", []):
            c = CARDS[act[1]]
            if c.type == "tactic":
                if not self._tactic_ok(s, act):
                    continue
            elif self._play_life(s, act) and not self.pay_life and len(pl.life) < 4:
                continue                                       # costo in Vita su Unità/Reliquie: stesso freno delle ⟳
            if len(act) > 4 and isinstance(act[4], tuple):    # Q-034 Congedo: solo la tua Unità più debole, per una più forte
                victim = s.unit(a, act[4][1])
                weakest = min(pl.units, key=lambda u: (self._unit_value(s, a, u.uid), u.uid))
                if victim is not weakest or (c.power or 0) + c.cost <= self._unit_value(s, a, victim.uid):
                    continue
            burn = len(act) > 4 and act[4] == "brucia"       # R-028: Bruciare se serve per pagare o con la mano piena
            sfregio = len(act) > 4 and act[4] == "cicatrice"  # Q-033: Cicatrice che paga, solo se serve per pagare
            pot = len(act) > 4 and act[4] == "potenzia"     # Q-035 giro 23: Potenziare solo tenendo la riserva
            eff = c.cost - burn - sfregio + (s.r.potenzia_extra if pot else 0)
            if pot and pl.brace - eff < reserve:
                continue
            if pl.brace - eff < reserve and eff > 1:
                continue
            cenere = any(CARDS[x].cenere for x in pl.hand if x != act[1])   # Q-035: Attizzare anche per la Cenere
            if burn and not (pl.brace - c.cost < reserve or len(pl.hand) >= 6 or cenere):
                continue
            if sfregio and not pl.brace - c.cost < reserve:
                continue
            plays.append((c.cost, self._target_score(s, act), self._plan_score(s, act[3] if len(act) > 3 else None),
                          int(burn and len(pl.hand) >= 6) + int(pot), act))
        if plays:
            res = {ab.get("tipo") for key, cid in [(("U", u.uid), u.cid) for u in pl.units] + [(("R", r), r) for r in pl.relics]
                   if key not in s.risonati for ab in CARDS[cid].abilities if ab.get("trigger") == "on_own_play"}
            if res:                                            # Q-035: prima la carta che fa risuonare quelle in campo
                plays = [t for t in plays if CARDS[t[4][1]].type in res] + [t for t in plays if CARDS[t[4][1]].type not in res]
                top = [t for t in plays if CARDS[t[4][1]].type in res]
                if top:
                    top.sort(key=lambda t: (t[0], t[1], t[2], t[3]), reverse=True)
                    return top[0][4]
            if s.r.ia_scia:                                    # Q-034: prima la carta che accende la Scia delle altre
                wants = set()
                for cid in pl.hand:
                    wants |= _scia_types(cid)
                for u in pl.units:
                    wants |= _scia_types(u.cid)
                for r in pl.relics:
                    wants |= _scia_types(r)
                plays = [(int(CARDS[t[4][1]].type in wants and CARDS[t[4][1]].type not in _scia_types(t[4][1])),) + t[:4]
                         + (t[4],) for t in plays]
                plays.sort(key=lambda t: t[:5], reverse=True)
                return plays[0][5]
            plays.sort(key=lambda t: (t[0], t[1], t[2], t[3]), reverse=True)
            return plays[0][4]
        # 2b. Q-035 giro 5: nessuna carta da giocare, Attizzare da sola una Reazione con una Cenere che fa qualcosa
        att = self._attizza_sola(s, by_kind.get("attizza", []))
        if att:
            return att
        # 3. attacks: units first, then the Leader
        attacks = by_kind.get("attack", [])
        hunt = self._hunt(s, [act for act in attacks if len(act) > 2])
        if hunt and not s.alle_corde(1 - a):
            return hunt
        units = [act for act in attacks if act[1] != "L" and len(act) == 2]
        units.sort(key=lambda act: -s.unit_power(a, s.unit(a, act[1])))
        for act in units:
            # attack only with a credible threat: an attacker that cannot reach Tempra stays home to oppose
            pw = s.unit_power(a, s.unit(a, act[1]))
            if pw + pl.brace >= s.tempra(1 - a) + 2 * min(op.guard, 1) or (s.alle_corde(1 - a) and pw + pl.brace >= s.tempra(1 - a)):
                return act
        if hunt:
            return hunt
        # ⟳ without a target (e.g. draw) on Units that did not attack, keeping the reserve
        for act in by_kind.get("ability", []):
            if (act[3] is None or str(act[1]).startswith("R:")) and act[1] != "L":   # Q-035 giro 15: ⟳ delle Reliquie dopo gli attacchi
                ab = s.ability_of(a, act[1], act[2])
                keep = max(reserve, s.r.guard_max if str(act[1]).startswith("R:") else 0)   # la Reliquia non toglie la Guardia
                if pl.brace - ab.get("cost", 0) >= keep and (self.pay_life or not self._ability_life_cost(s, act)):
                    return act
        rim = by_kind.get("rim", [])
        lead = [act for act in attacks if act[1] == "L"]
        if lead:
            threat = s.leader_power(a) + pl.brace >= s.tempra(1 - a) + 2 * op.guard - 1 and pl.brace >= s.r.leader_min_gems
            if threat or s.alle_corde(1 - a) or not rim or len(pl.life) >= 4:
                return lead[0]
        eco = []                                           # Q-035 giro 19, Eco: la Brace che avanza dopo gli attacchi
        for act in by_kind.get("eco", []):
            c = CARDS[act[1]]
            if pl.brace - c.cost - s.r.eco_costo < reserve or (c.type == "tactic" and not self._tactic_ok(s, act)):
                continue
            eco.append((self._target_score(s, act), act))
        if eco:
            eco.sort(key=lambda t: t[0], reverse=True)
            return eco[0][1]
        for act in by_kind.get("spezza", []):               # Q-034: Spezza in fase principale, con un bersaglio o a mano corta
            sp = CARDS[act[1]].spezza
            if act[2] is not None or (any(o["op"] in ("draw", "recover") for o in sp.get("do", [])) and len(pl.hand) <= 2):
                return act
        for act in by_kind.get("setaccio", []):             # Q-034 giro 5: scarta la carta che non riesci a giocare presto
            if CARDS[act[1]].cost >= s.round + 3:
                return act
        if rim and len(pl.life) >= 1:
            rim.sort(key=lambda act: (CARDS[act[1]].type == "reaction", CARDS[act[1]].cost), reverse=True)
            return rim[0]
        return ("end",)

    @staticmethod
    def _attizza_sola(s, acts):
        """Q-035 giro 5 (attizza_senza_giocata): solo a mano ferma (non c'è una carta da giocare). Una Reazione con
        Cenere che pesca o riprende dagli Scarti (un filtro), tenendo in mano almeno un'altra Reazione; a mano piena (6+)
        anche l'ultima."""
        if not acts:
            return None
        pl = s.p[s.active]
        n_reaz = sum(1 for x in pl.hand if CARDS[x].type == "reaction")
        best = None
        for act in acts:
            ce = CARDS[act[1]].cenere
            if not ce or ("target" in ce and not s._targets(s.active, ce["target"])):
                continue
            do = ce.get("do", [])
            draws = any(o.get("op") == "draw" for o in do) and bool(pl.deck) or any(
                o.get("op") == "recover" and s.recover_choice(s.active, o.get("sel", {})) is not None for o in do)
            if not draws or (n_reaz < 2 and len(pl.hand) < 6):  # solo come filtro, e tiene una Reazione per il turno avversario
                continue
            key = (draws, -CARDS[act[1]].cost, act[1])        # prima la Cenere che pesca, poi la Reazione più economica
            if best is None or key > best[0]:
                best = (key, act)
        return best[1] if best else None

    @staticmethod
    def _plan_life(plan):
        return sum(x[1] for x in plan if x[0] == "vita")

    def _plan_score(self, s, plan):
        """Q-026 M1, costo a scelta: Stancare la tua Unità più debole prima di perdere Vita.
        R-026: sacrificare costa l'Unità intera (Forza + costo)."""
        if plan is None:
            return 0
        a = s.active
        return (-5 * self._plan_life(plan) - sum(s.unit_power(a, s.unit(a, x[1])) for x in plan if x[0] == "stanca")
                - sum(self._unit_value(s, a, x[1]) for x in plan if x[0] == "sacrifica"))

    @staticmethod
    def _unit_value(s, q, uid):
        u = s.unit(q, uid)
        return s.unit_power(q, u) + CARDS[u.cid].cost if u else 0

    def _play_life(self, s, act):
        """The play pays Vita: the plan chosen, or the fixed costs of the card."""
        if len(act) > 3 and act[3] is not None:
            return self._plan_life(act[3]) > 0
        c = CARDS[act[1]]
        return any("lose_life" in x for x in tuple((c.play or {}).get("costs") or ()) + tuple(c.costs))

    def _ability_life_cost(self, s, act):
        if len(act) > 4:
            return self._plan_life(act[4]) > 0
        src, i = act[1], act[2]
        ab = s.ability_of(s.active, src, i)
        return any("lose_life" in x for x in ab.get("costs", ()) or ())

    def _hunt(self, s, hunts):
        """Caccia (R-005 #1): hunt when the attack defeats the target with the expected gems
        (all of the attacker's Brace against all of the defender's Guardia as Parata) and the
        hunter survives; the most expensive target first."""
        a, d = s.active, 1 - s.active
        best = None
        for act in hunts:
            _, _, (_, att_dead, tgt_dead) = s.preview(act[1], act[2], s.p[a].brace, s.p[d].guard)
            if tgt_dead and not att_dead:
                key = (CARDS[s.unit(d, act[2]).cid].cost, s.unit_power(d, s.unit(d, act[2])))
                if best is None or key > best[0]:
                    best = (key, act)
        return best[1] if best else None

    def _tactic_ok(self, s, act):
        c = CARDS[act[1]]
        a = s.active
        if self._play_life(s, act):
            if self.pay_life:
                return True
            return len(s.p[a].hand) <= 3 and len(s.p[a].life) >= 3
        sp, tg = split_target(act[1], act[2])                  # Q-034 F10: modo scelto
        if tg is None:
            return True
        side = a if sp.get("target", {}).get("side", "own") == "own" else 1 - a
        u = s.unit(side, tg)
        if u is None or s.unit_power(side, u) < 2:
            return False
        plan = act[3] if len(act) > 3 else None                # R-026: sacrifica solo per un bersaglio che vale di più
        victims = [x[1] for x in plan or () if x[0] == "sacrifica"]
        return side == a or not victims or self._unit_value(s, side, tg) > sum(self._unit_value(s, a, v) for v in victims)

    def _target_score(self, s, act):
        sp, tg = split_target(act[1], act[2])
        bonus = 0.5 if "if" in sp else 0                        # Q-035 giro 29: il modo Intesa (entrambi) vale di più
        if tg is None:
            return bonus
        side = s.active if sp.get("target", {}).get("side", "own") == "own" else 1 - s.active
        u = s.unit(side, tg)
        if not u:
            return 0
        ops = {o.get("op") for o in sp.get("do", [])}         # Q-035 giro 5: fra i modi, sconfiggere vale più di Stancare
        return s.unit_power(side, u) + (3 if "defeat" in ops else 1 if "bounce" in ops else 0) + bonus


class BestResponseAgent(RuleAgent2):
    """Exploitability probe: knows the opponent's pugno distribution (computed on the true
    state) and plays the pure best response to it. opponent='eq' or 'det'."""
    name = "br"

    def __init__(self, seed=None, lam=LAMBDA, opponent="eq", **kw):
        super().__init__(seed, lam, **kw)
        self.opponent = opponent

    def act(self, s):
        if s.phase == "pugno_att" and s.r.pugno == "simultaneo":
            g = PugnoGame(s, self.lam, lam_cap=self.lam_cap)
            M = g.matrix(_opposer_mode(s))
            if self.opponent == "det":
                y = np.zeros(M.shape[1]); y[int(np.argmin(M.max(axis=0)))] = 1
            else:
                _, y = regret_matching(M, self.iters)
            return ("gems", int(np.argmax(M @ y)))
        if s.phase == "pugno_def" and s.r.pugno == "simultaneo":
            g = PugnoGame(s, self.lam, lam_cap=self.lam_cap)
            M = g.matrix(_opposer_mode(s))
            if self.opponent == "det":
                x = np.zeros(M.shape[0]); x[int(np.argmax(M.min(axis=1)))] = 1
            else:
                x, _ = regret_matching(M, self.iters)
            return g.cols[int(np.argmin(x @ M))]
        return super().act(s)


class MCTSAgent2:
    """IA forte: determinized UCT over main-phase and opposition decisions; pugno nodes are
    played with the equilibrium strategy (never by peeking at the hidden pugno)."""
    name = "forte"

    def __init__(self, iterations=100, c=0.9, seed=None, lam=LAMBDA, v2=True, margin=0.04, v3=False):
        self.iterations = iterations
        self.v3 = v3                # Q-035: con più mosse che iterazioni, la mossa della semplice si prova per prima e vince i pareggi
        self.c = c
        self.rng = random.Random((seed or 0) * 104729 + 3)
        self.v2 = v2                # R-011: lam cap, no null attacks, default to the simple AI's move
        self.margin = margin
        self.base = RuleAgent2(seed=seed, lam=lam, lam_cap=v2)
        self.fast = RuleAgent2(seed=(seed or 0) + 99991, lam=lam, iters=150, k_det=1, lam_cap=v2)

    def _null_attack(self, s, act):
        """An attack on the Leader that cannot hit even with all the Brace against no defence, from
        a character with no "quando attacca" trigger: the defender never needs to oppose it."""
        if act[0] != "attack" or len(act) != 2:
            return False
        a = s.active
        if act[1] == "L":
            if any(ab.get("trigger") == "on_attack" for ab in s.leader_abilities(a)):
                return False                                    # R-012: il trigger del Leader conta anche senza colpo
        else:
            u = s.unit(a, act[1])
            if u is None or any(ab.get("trigger") == "on_attack" for ab in CARDS[u.cid].abilities) \
                    or CARDS[u.cid].has("caccia"):
                return False
        return not s.preview(act[1], None, s.p[a].brace, 0)[2][0]

    def act(self, s):
        acts = s.legal_actions()
        if len(acts) == 1:
            return acts[0]
        if s.phase not in ("main", "oppose", "oppose_after"):
            return self.base.act(s)
        me = s.decider()
        default = None
        if self.v2:
            pruned = [a for a in acts if not (s.phase == "main" and self._null_attack(s, a))]
            acts = pruned or acts
            if len(acts) == 1:
                return acts[0]
            default = self.base.act(s)
            if default not in acts:
                default = None
        if self.v3 and default is not None:
            acts = [default] + [x for x in acts if x != default]
        stats = {a: [0, 0.0] for a in acts}
        for it in range(self.iterations):
            total = sum(n for n, _ in stats.values()) + 1
            act = max(acts, key=lambda a: (stats[a][1] / stats[a][0] + self.c * math.sqrt(math.log(total) / stats[a][0]))
                      if stats[a][0] else float("inf"))
            c = determinize(s, me, self.rng)
            c.step(act)
            steps = 0
            while not c.over and steps < 400:
                c.step(self.fast.act(c))
                steps += 1
            v = evaluate(c, me)
            stats[act][0] += 1
            stats[act][1] += v
        if self.v3:
            best = max(acts, key=lambda a: (stats[a][0], stats[a][1] / stats[a][0] if stats[a][0] else -1e9))
        else:
            best = max(acts, key=lambda a: stats[a][0])
        if default is not None and stats[default][0] and best != default:
            mean = lambda a: stats[a][1] / stats[a][0]
            if mean(best) - mean(default) < self.margin:
                return default
        return best


class SwitchAgent:
    """Q-019 R-1: one agent until round N, another from round N on (e.g. the strong AI only in the endgame)."""

    def __init__(self, early, late, from_round):
        self.early, self.late, self.from_round = early, late, from_round

    def act(self, s):
        return (self.late if s.round >= self.from_round else self.early).act(s)


def make_agent(spec, seed=None):
    """'semplice', 'semplice@0.08' (lam), 'vita', 'det', 'br', 'br:det', 'forte', 'forte:200',
    'cambio:14:forte:30' (semplice fino al round 13, poi forte:30)."""
    if spec.startswith("cambio:"):
        _, n, late = spec.split(":", 2)
        return SwitchAgent(make_agent("semplice", seed), make_agent(late, seed), int(n))
    name, _, rest = spec.partition(":")
    name, _, lam = name.partition("@")
    lam = float(lam) if lam else LAMBDA
    if name == "semplice":
        return RuleAgent2(seed=seed, lam=lam)
    if name == "vita":                                  # M14: semplice, ma paga sempre i costi in Vita
        return RuleAgent2(seed=seed, lam=lam, pay_life=True)
    if name == "det":
        return RuleAgent2(seed=seed, lam=lam, det=True)
    if name == "br":
        return BestResponseAgent(seed=seed, lam=lam, opponent=rest or "eq")
    if name == "forte":                                 # R-011: forte v2 (default)
        return MCTSAgent2(iterations=int(rest) if rest else 100, seed=seed, lam=lam)
    if name == "forte3":                                # Q-035: forte con la mossa della semplice provata per prima
        return MCTSAgent2(iterations=int(rest) if rest else 100, seed=seed, lam=lam, v3=True)
    if name == "forte1":                                # forte di E-000 v0.2, per confronto
        return MCTSAgent2(iterations=int(rest) if rest else 100, seed=seed, lam=lam, v2=False)
    raise ValueError(spec)
