"""Checks of the v0.2 candidate core (sim/v02, Q-013 B0)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np

from sim.run import load_deck
from sim.v02.agents import RuleAgent2, regret_matching
from sim.v02.config import B0, PRESETS, rules_from
from sim.v02 import engine as E
from sim.v02.engine import Unit, new_game
from sim.cards import Card, LeaderCard


def _game(rules=B0, seed=0):
    (l1, d1), (l2, d2) = load_deck("arden_rosso_verde"), load_deck("maera_blu_nero")
    return new_game(l1, d1, l2, d2, rules=rules, seed=seed)


def _play(s, agents):
    n = 0
    while not s.over and n < 5000:
        s.step(agents[s.decider()].act(s))
        n += 1
    return s


def test_games_terminate_under_every_preset():
    for name in PRESETS:
        for seed in range(3):
            s = _play(_game(rules_from(name), seed), [RuleAgent2(seed), RuleAgent2(seed + 1)])
            assert s.end_reason in ("colpo_finale", "crepuscolo", "mazzo_vuoto"), (name, s.end_reason)
            assert s.round <= 17


def test_brace_follows_round_and_scintilla():
    s = _game()
    assert s.round == 1 and s.p[0].brace == 1
    s.step(("end",))
    assert s.p[1].brace == 1 + B0.scintilla_g2_gems
    assert s.p[0].guard == 1                     # unspent Brace became Guardia


def test_no_attack_in_round_one():
    s = _game()
    assert not any(a[0] == "attack" for a in s.legal_actions())


def test_fresh_scars_cap_and_colpo_finale():
    s = _game()
    s.round = 3
    d = s.p[1]
    assert s.lose_life(1, "test") and s.lose_life(1, "test")
    assert not s.lose_life(1, "test")            # Saldo: 2 fresh Scars
    for sc in d.scars:
        sc[1] = False
    d.life.clear()
    d.guard = 0
    s.p[0].brace = 4                             # Leader 3 + 4 gems beats Tempra 5
    s.combat = None
    s.step(("attack", "L"))
    while s.phase != "main" and not s.over:
        acts = s.legal_actions()
        if s.phase == "pugno_att":
            s.step(("gems", s.p[0].brace))
        else:
            s.step(acts[0])
    assert s.over and s.winner == 0              # Leader Alle Corde without fresh Scars: colpo finale


def test_opposer_takes_the_attack_and_scudo_does_not_rotate():
    s = _game()
    s.round = 3
    s.p[0].units.append(Unit(900, "t_r6", True))
    s.p[1].units.append(Unit(901, "sentinella", True))
    s.step(("attack", 900))
    assert s.phase == "oppose"
    s.step(("oppose", 901))
    assert s.unit(1, 901).ready                  # Scudo: opposes without rotating
    s.step(("gems", 0))
    s.step(("parry", 0, None))
    assert s.unit(1, 901) is None                # 6 vs 3+2: the opposer is defeated
    assert len(s.p[1].life) == 5                 # the Leader was not hit


def test_regret_matching_finds_matching_pennies():
    x, y = regret_matching(np.array([[1.0, 0.0], [0.0, 1.0]]), 2000)
    assert abs(x[0] - 0.5) < 0.05 and abs(y[0] - 0.5) < 0.05


# ---------------------------------------------------------------------------- R-005 primitives
def _card(cid, **kw):
    """Registers a throw-away test card in the v0.2 database."""
    c = dict(id=cid, name=cid, type="unit", cost=2, colors=("G",), power=2)
    c.update(kw)
    c["keywords"] = frozenset(c.get("keywords", ()))
    c["abilities"] = tuple(c.get("abilities", ()))
    c["costs"] = tuple(c.get("costs", ()))
    E.CARDS[cid] = Card(**c)
    return cid


def _arena(seed=0):
    """V02 game in round 3, no Units, no gems, defender's hand without Reactions."""
    s = _game(rules_from("V02"), seed)
    s.round = 3
    for pl in s.p:
        pl.units.clear()
        pl.guard = pl.brace = 0
        pl.hand = [c for c in pl.hand if E.CARDS[c].type != "reaction"]
    return s


def _fight(s, act, a_gems=0, parry=("parry", 0, None), oppose=None):
    s.step(act)
    if s.phase == "oppose":
        s.step(("oppose", oppose) if oppose else ("no_oppose",))
    s.step(("gems", a_gems))
    s.step(parry)


def test_caccia_targets_any_unit_and_opposer_must_differ():
    hunter = _card("_hunter", power=4, keywords=["caccia"])
    prey, other = _card("_prey", power=3, abilities=[{"trigger": "on_oppose", "do": [{"op": "def_mod", "n": 5}]}]), _card("_other", power=2)
    s = _arena()
    s.p[0].units = [Unit(900, hunter, True)]
    s.p[1].units = [Unit(901, prey, False), Unit(902, other, True)]
    acts = s.legal_actions()
    assert ("attack", 900, 901) in acts and ("attack", 900, 902) in acts and ("attack", 900) in acts
    s.step(("attack", 900, 901))
    assert s.legal_actions() == [("no_oppose",), ("oppose", 902)]       # the hunted Unit cannot oppose
    s.step(("no_oppose",))
    s.step(("gems", 0))
    s.step(("parry", 0, None))
    assert s.unit(1, 901) is None and len(s.p[1].life) == 5               # 4 vs 3, no on_oppose (+5)
    assert s.stats["hunt_rotated"][0] == 1 and s.stats["removals"][0] == 1 and s.stats["target_leader"][0] == 0
    # Parata defends the hunted Unit: 3 + 2 > 4, the hunter is defeated
    s = _arena()
    s.p[0].units = [Unit(900, hunter, True)]
    s.p[1].units = [Unit(901, prey, True)]
    s.p[1].guard = 1
    _fight(s, ("attack", 900, 901), parry=("parry", 1, None))
    assert s.unit(0, 900) is None and s.unit(1, 901) is not None and s.unit(1, 901).ready   # not rotated
    # opposition by another Unit: it becomes the target
    s = _arena()
    s.p[0].units = [Unit(900, hunter, True)]
    s.p[1].units = [Unit(901, prey, False), Unit(902, other, True)]
    _fight(s, ("attack", 900, 901), oppose=902)
    assert s.unit(1, 902) is None and s.unit(1, 901) is not None


def test_caccia_scudo_of_the_hunted_target_wins_ties():
    hunter = _card("_hunter", power=4, keywords=["caccia"])
    wall = _card("_wall", power=4, keywords=["scudo"])
    s = _arena()
    s.p[0].units = [Unit(900, hunter, True)]
    s.p[1].units = [Unit(901, wall, False)]
    _fight(s, ("attack", 900, 901))
    assert s.unit(0, 900) is None and s.unit(1, 901) is not None


def test_bracconiere_when_attacking_a_unit_never_when_opposing():
    poacher = _card("_poacher", power=2, keywords=["caccia", "bracconiere"], kw_params={"bracconiere": 2})
    prey, raider = _card("_prey3", power=3), _card("_raider", power=3)
    s = _arena()
    s.p[0].units = [Unit(900, poacher, True)]
    s.p[1].units = [Unit(901, prey, False)]
    _fight(s, ("attack", 900, 901))
    assert s.unit(1, 901) is None and s.unit(0, 900) is not None        # 2 + 2 > 3
    s = _arena()
    s.p[0].units = [Unit(900, raider, True)]
    s.p[1].units = [Unit(901, poacher, True)]
    _fight(s, ("attack", 900), oppose=901)
    assert s.unit(1, 901) is None                                        # opposing: no +2


def test_impeto_in_defence_counts_only_parata_and_alias():
    hunter = _card("_hunter6", power=6, keywords=["caccia"])
    ardent = _card("_ardent", power=3, keywords=["impeto"],
                   abilities=[{"static": "power", "if": [{"pugno_ge": 1}], "value": 2}])
    react = _card("_r0", type="reaction", cost=1, power=0, react={"do": [{"op": "def_mod", "n": 0}]})
    s = _arena()
    s.p[0].units = [Unit(900, hunter, True)]
    s.p[1].units = [Unit(901, ardent, False)]
    s.p[1].guard = 2
    s.p[1].hand.append(react)
    s.step(("attack", 900, 901))
    s.step(("gems", 0))
    assert s.compute(0, 1, (react, "hand"), None)[1] == 3               # the gem paid the Reaction
    assert s.compute(0, 2, (react, "hand"), None)[1] == 3 + 2 + 2       # 1 gem of Parata: Impeto on
    s.step(("parry", 2, (react, "hand")))
    assert s.unit(0, 900) is None and s.stats["double_gems"][1] == 0     # M8
    assert s.matches(1, Unit(1, ardent, True), {"keyword": "infuso"})    # old selector name


def test_infuso_keyword_is_read_as_impeto(tmp=None):
    import json
    import tempfile
    raw = {"cards": [{"id": "_old", "name": "old", "type": "unit", "cost": 1, "colors": ["R"], "power": 1,
                      "keywords": ["infuso"]}], "leaders": []}
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(raw, f)
    try:
        E.load_cards(f.name)
        assert E.CARDS["_old"].has("impeto") and not E.CARDS["_old"].has("infuso")
    finally:
        E.load_cards()
        os.unlink(f.name)


def test_rinnovo_only_when_attacking_and_defeating_a_unit():
    renew = _card("_renew", power=5, cost=3, abilities=[
        {"trigger": "on_attack_defeats_unit", "do": [{"op": "raddrizza", "target": "self"}]}])
    small, hunter = _card("_small", power=2), _card("_hunter_r", power=3, keywords=["caccia"])
    s = _arena()
    s.p[0].units = [Unit(900, renew, True), Unit(902, hunter, True)]
    s.p[1].units = [Unit(901, small, True)]
    _fight(s, ("attack", 900), oppose=901)
    assert s.unit(1, 901) is None and s.unit(0, 900).ready               # defeated the opposer: straightens
    s.p[1].units = [Unit(903, small, False)]
    _fight(s, ("attack", 900))
    assert not s.unit(0, 900).ready                                      # hit the Leader: stays rotated
    # opposing and defeating the attacker: no Rinnovo
    s.p[0].units = [Unit(904, small, True)]
    s.p[1].units = [Unit(905, renew, True)]
    s.active, s.phase = 0, "main"
    _fight(s, ("attack", 904), oppose=905)
    assert s.unit(0, 904) is None and not s.unit(1, 905).ready


def _ldr06():
    E.LEADERS["_l06"] = LeaderCard(id="_l06", name="l06", colors=("K", "G"), base=(
        {"activated": True, "cost": 0, "costs": [{"lose_life": 1, "floor": 2}],
         "target": {"side": "opp", "ready": True, "power_le": {"scars": "own"}},
         "do": [{"op": "stanca", "target": "chosen"}]},), awakened=())
    return "_l06"


def test_life_cost_on_activated_and_dynamic_selector():
    s = _arena()
    s.p[0].leader = _ldr06()
    one, two = _card("_p1", power=1), _card("_p2", power=2)
    s.p[1].units = [Unit(901, one, True), Unit(902, two, True)]
    s.p[0].scars.append([s.p[0].life.pop(), False, "attacco"])            # 1 Scar, 4 Vite
    abil = [a for a in s.legal_actions() if a[0] == "ability"]
    assert abil == [("ability", "L", 0, 901)]                            # Forza <= 1 Cicatrice (counted before paying)
    s.step(abil[0])
    assert not s.unit(1, 901).ready and len(s.p[0].life) == 3 and s.p[0].fresh() == 1
    assert s.stats["life_costs"][0] == 1
    s.p[0].l_ready = True
    s.p[0].life = s.p[0].life[:2]                                        # 2 Vite: floor 2 makes it illegal
    assert not [a for a in s.legal_actions() if a[0] == "ability"]
    s.p[0].life = [s.p[0].deck.pop() for _ in range(4)]
    s.p[0].scars.append([s.p[0].deck.pop(), True, "attacco"])            # 2 fresh Scars: Saldo full
    assert not [a for a in s.legal_actions() if a[0] == "ability"]


def test_selector_any_and_if_for_conditional_thresholds():
    kill = _card("_ros013", type="tactic", cost=2, power=0, play={
        "target": {"side": "opp", "ready": False, "cost_le": 4,
                   "any": [{"power_le": 2}, {"power_le": 3, "if": [{"scars_ge": 1}]}]},
        "do": [{"op": "defeat", "target": "chosen"}]})
    three = _card("_p3", power=3)
    s = _arena()
    s.p[0].brace = 2
    s.p[0].hand.append(kill)
    s.p[1].units = [Unit(901, three, False)]
    assert not [a for a in s.legal_actions() if a[0] == "play" and a[1] == kill]
    s.p[0].scars.append([s.p[0].life.pop(), False, "attacco"])
    assert ("play", kill, 901) in s.legal_actions()
    s.step(("play", kill, 901))
    assert not s.p[1].units and s.stats["removals"][0] == 1


def test_reaction_draw_with_op_condition_and_raddrizza_opposer():
    draw = _card("_rdraw", type="reaction", cost=1, power=0, react={"do": [
        {"op": "def_mod", "n": 3}, {"op": "draw", "n": 1, "if": [{"deck_nonempty": True}]}]})
    for empty in (False, True):
        s = _arena()
        s.p[0].units = [Unit(900, _card("_a4", power=4), True)]
        s.p[1].guard = 1
        s.p[1].hand.append(draw)
        if empty:
            s.p[1].deck.clear()
        n_hand, n_life = len(s.p[1].hand), len(s.p[1].life)
        _fight(s, ("attack", 900), parry=("parry", 1, (draw, "hand")))
        assert len(s.p[1].hand) == n_hand - 1 + (0 if empty else 1)
        assert len(s.p[1].life) == n_life                               # 4 vs 4 + 3: stopped, no life lost to the empty deck
        assert s.stats["react_decisive"][1] == 1                         # without it 4 >= 4 hits
    up = _card("_blu002", type="reaction", cost=1, power=0, react={"do": [
        {"op": "def_mod", "n": 3}, {"op": "raddrizza", "target": "opposer"}]})
    s = _arena()
    s.p[0].units = [Unit(900, _card("_a3", power=3), True)]
    s.p[1].units = [Unit(901, _card("_d2", power=2), True)]
    s.p[1].guard = 1
    s.p[1].hand.append(up)
    _fight(s, ("attack", 900), oppose=901, parry=("parry", 1, (up, "hand")))
    assert s.unit(0, 900) is None and s.unit(1, 901).ready              # straightened after the combat


def test_op_condition_scars_ge_changes_a_value():
    bonus = _card("_blu022", type="reaction", cost=1, power=0, react={"do": [
        {"op": "def_mod", "n": 3}, {"op": "def_mod", "n": 1, "if": [{"scars_ge": 2}]}]})
    s = _arena()
    s.p[0].units = [Unit(900, _card("_a4", power=4), True)]
    s.step(("attack", 900))
    assert s.compute(0, 1, (bonus, "hand"), None)[1] == 4 + 3
    for _ in range(2):
        s.p[1].scars.append([s.p[1].life.pop(), False, "attacco"])
    assert s.compute(0, 1, (bonus, "hand"), None)[1] == 4 + 4


def test_guard_max_cap_applies_last():
    cap = _card("_neu002", type="relic", cost=2, power=0, colors=(), abilities=[{"static": "guard_max", "value": 1, "cap": 4}])
    s = _arena()
    s.p[0].relics = [cap, "lanterna"]
    assert s.guard_max(0) == 4                                           # 2 + 1 + 1
    s.p[0].awakened = True
    s.p[0].life = []                                                     # Alle Corde: 3 + 2 + 1 = 6 -> 4
    assert s.guard_max(0) == 4
    s.p[0].relics = ["lanterna"]
    assert s.guard_max(0) == 5


def test_combat_conditions_target_is_unit_opposing_attacker_has():
    E.LEADERS["_thorn"] = LeaderCard(id="_thorn", name="thorn", colors=("G", "B"), base=(
        {"static": "power", "applies_to": {"side": "own"}, "if": [{"attacking": True}, {"target_is_unit": True}], "value": 1},
        {"static": "power", "applies_to": {"side": "own"}, "if": [{"opposing": True}], "value": 1}), awakened=())
    neu009 = _card("_neu009", power=2, keywords=["scudo"],
                   abilities=[{"static": "power", "if": [{"opposing": True}, {"attacker_has": "caccia"}], "value": 2}])
    hunter, plain = _card("_hunter3", power=3, keywords=["caccia"]), _card("_plain3", power=3)
    s = _arena()
    s.p[0].leader = s.p[1].leader = "_thorn"
    s.p[0].units = [Unit(900, hunter, True), Unit(902, plain, True)]
    s.p[1].units = [Unit(901, neu009, True), Unit(903, plain, False)]
    s.step(("attack", 900, 903))
    fa, db, _ = s.compute(0, 0, None, None)
    assert (fa, db) == (3 + 1, 3)                                        # attacker +1 (target is a Unit); hunted: no "opposing"
    fa, db, _ = s.compute(0, 0, None, 901)
    assert (fa, db) == (3 + 1, 2 + 1 + 2)                                # opposer +1 (Thorn) +2 (attacker has Caccia)
    s.combat = E.Combat(902)
    fa, db, _ = s.compute(0, 0, None, None)
    assert fa == 3 and db == 4                                           # Leader target: no bonus
    fa, db, _ = s.compute(0, 0, None, 901)
    assert (fa, db) == (4, 2 + 1)                                        # attacker without Caccia: no +2


def _snap(s):
    return [(p.life[:], p.hand[:], p.deck[:], [x[:] for x in p.scars], [(u.uid, u.ready) for u in p.units],
             p.brace, p.guard, p.l_ready) for p in s.p] + [s.phase, tuple(getattr(s.combat, k) for k in E.Combat.__slots__)]


def test_ai_hunts_and_pugno_game_stays_pure():
    from sim.v02.agents import PugnoGame
    hunter = _card("_hunter5", power=5, keywords=["caccia"])
    s = _arena()
    s.p[0].units = [Unit(900, hunter, True)]
    s.p[1].units = [Unit(901, _card("_p2b", power=2, cost=3), False)]
    s.p[1].guard = 2                                     # Maera: -2 with a gem in the pugno; 5 - 2 < 2 + 4
    assert RuleAgent2(0).act(s) != ("attack", 900, 901)
    s.p[1].guard = 0
    act = RuleAgent2(0).act(s)
    assert act == ("attack", 900, 901)                                   # 5 > 2: hunts
    s.p[1].guard = 1
    s.step(act)
    s.step(("gems", 0))
    before = _snap(s)
    PugnoGame(s).matrix("after")
    RuleAgent2(1).act(s)
    assert _snap(s) == before


def test_games_with_caccia_cards_terminate():
    import dataclasses
    old = E.CARDS["t_g3"]
    E.CARDS["t_g3"] = dataclasses.replace(old, keywords=old.keywords | {"caccia"})
    try:
        hunts = 0
        for seed in range(12):                                          # hunting depends on the draw
            s = _play(_game(rules_from("V02"), seed), [RuleAgent2(seed), RuleAgent2(seed + 1)])
            assert s.end_reason in ("colpo_finale", "crepuscolo", "mazzo_vuoto")
            hunts += sum(s.stats["hunt"])
        assert hunts > 0
    finally:
        E.CARDS["t_g3"] = old


def test_decided_before_commitment_metric():
    s = _arena()
    s.p[0].units = [Unit(900, _card("_big", power=9), True)]
    _fight(s, ("attack", 900))
    assert s.stats["decided_pre"][0] == 1


def test_report_has_r005_metrics_and_slot_presence():
    from sim.v02 import run as R
    recs = [R.play_game((("arden_rosso_verde", "thorn_verde_blu"), ("semplice", "semplice"), "V02", k, False)) for k in range(2)]
    E.META["lince"] = {"slot": ["11.1"]}
    try:
        m = R.metrics(recs)
        text = R.render("t", m, "V02", "semplice", 0)
        assert "M1 " in text and "M15 " in text and m["double_gems"] == 0
        assert "11.1" in m["slot_presence"] and R.minor_colour("arden_rosso_verde")[0] in ("R", "G")
    finally:
        E.META["lince"] = {}


# ---------------------------------------------------------------------------- R-006
def test_validator_names_card_and_unknown_fields():
    from sim.v02.validate import validate
    raw = {"cards": [
        {"id": "A", "type": "unit", "cost": 1, "power": 1, "colors": [], "_pending": "x", "intent": "ok", "tags": ["11.1"],
         "abilities": [{"static": "power", "if": [{"opposed": True}], "value": 1}]},
        {"id": "B", "type": "tactic", "cost": 1, "colors": [], "play": {"target": {"side": "opp", "type": "unit"},
                                                                      "do": [{"op": "zap", "target": "chosen"}]}},
        {"id": "C", "type": "unit", "cost": 1, "power": 1, "colors": [], "abilities": [
            {"trigger": "on_fly", "do": [{"op": "stanca", "target": "chosen"}]},
            {"static": "power", "value": 1, "unique": True}]},
        {"id": "D", "type": "reaction", "cost": 1, "colors": [], "react": {"do": [{"op": "defeat", "target": "attacker",
                                                                                  "sel": {"cost_le": 4}}]}}],
        "leaders": [{"id": "L", "colors": ["R"], "base": [{"static": "power", "applies_to": {"side": "own", "kind": "unit"}, "value": 1}]}]}
    errs = validate(raw)
    want = ["A.abilities[0].if: condizione sconosciuta 'opposed'", "B.play.target: chiave sconosciuta 'type'",
            "B.play.do[0]: op sconosciuta 'zap'", "C.abilities[0]: evento sconosciuto 'on_fly'",
            "C.abilities[0].do[0]: target 'chosen' senza un selettore 'target' nell'abilità",
            "C.abilities[1]: chiave sconosciuta 'unique'"]
    assert sorted(errs) == sorted(want), errs
    s = _arena()
    try:
        s.cond_ok(0, [{"opposed": True}], {})
        assert False
    except ValueError:
        pass
    try:
        s.matches(0, Unit(1, "recluta", True), {"type": "unit"})
        assert False
    except ValueError:
        pass


def test_load_cards_rejects_invalid_file():
    import json
    import tempfile
    raw = {"cards": [{"id": "X1", "type": "unit", "cost": 1, "colors": [], "power": 1,
                      "abilities": [{"trigger": "on_enter", "do": [{"op": "draw", "n": 1, "if": [{"nope": 1}]}]}]}],
           "leaders": []}
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(raw, f)
    try:
        E.load_cards(f.name)
        assert False
    except ValueError as e:
        assert "X1.abilities[0].do[0].if: condizione sconosciuta 'nope'" in str(e)
    finally:
        os.unlink(f.name)
    assert "recluta" in E.CARDS                                          # the old database is untouched


def test_trigger_target_chosen_by_engine():
    tirer = _card("_ver009", abilities=[{"trigger": "on_enter", "target": {"side": "opp", "ready": True, "cost_le": 3},
                                         "do": [{"op": "stanca", "target": "chosen"}]}])
    s = _arena()
    s.p[0].brace = 2
    s.p[0].hand.append(tirer)
    s.p[1].units = [Unit(901, _card("_s2", power=2, cost=2), True), Unit(902, _card("_s4", power=4, cost=3), True),
                    Unit(903, _card("_s9", power=9, cost=6), True)]
    s.step(("play", tirer, None))
    assert [u.ready for u in s.p[1].units] == [True, False, True]       # highest Forza among cost <= 3
    s = _arena()                                                         # no legal target: nothing happens
    s.p[0].brace = 2
    s.p[0].hand.append(tirer)
    s.step(("play", tirer, None))
    assert len(s.p[0].units) == 1
    raider = _card("_neu018", power=5, abilities=[{"trigger": "on_attack", "target": {"side": "opp", "ready": True},
                                                   "do": [{"op": "stanca", "target": "chosen"}]}])
    s = _arena()
    s.p[0].units = [Unit(900, raider, True)]
    s.p[1].units = [Unit(901, _card("_s2", power=2), True)]
    s.step(("attack", 900))
    assert not s.unit(1, 901).ready and s.phase == "pugno_att"           # nobody left to oppose


def test_stack_false_and_kind_unit():
    aura = _card("_ner016", type="relic", cost=3, power=0, colors=("K",), abilities=[
        {"static": "power", "applies_to": {"side": "own", "attacker": True}, "value": 1, "stack": False}])
    unit_only = _card("_ver018", type="relic", cost=3, power=0, colors=("G",), abilities=[
        {"static": "power", "applies_to": {"side": "own", "attacker": True, "kind": "unit"}, "value": 1}])
    s = _arena()
    s.p[0].units = [Unit(900, _card("_a3", power=3), True)]
    s.p[0].relics = [aura, aura]
    s.step(("attack", 900))
    assert s.compute(0, 0, None, None)[0] == 4                           # two copies: +1 once
    s = _arena()
    s.p[0].relics = [unit_only]
    s.step(("attack", "L"))
    assert s.compute(0, 0, None, None)[0] == 3                           # "kind": "unit": not the Leader
    s = _arena()
    s.p[0].relics = [aura]
    s.step(("attack", "L"))
    assert s.compute(0, 0, None, None)[0] == 4


def test_relic_triggers_on_own_reaction_and_attack_defeats_unit():
    blu018 = _card("_blu018", type="relic", cost=4, power=0, colors=("B",), abilities=[
        {"trigger": "on_own_reaction", "do": [{"op": "draw", "n": 1, "if": [{"deck_nonempty": True}]}]}])
    r = _card("_r3", type="reaction", cost=1, power=0, react={"do": [{"op": "def_mod", "n": 3}]})
    s = _arena()
    s.p[0].units = [Unit(900, _card("_a4", power=4), True)]
    s.p[1].relics = [blu018]
    s.p[1].guard = 1
    s.p[1].hand.append(r)
    n = len(s.p[1].hand)
    _fight(s, ("attack", 900), parry=("parry", 1, (r, "hand")))
    assert len(s.p[1].hand) == n                                         # -1 Reaction, +1 drawn after the combat
    ver022 = _card("_ver022", type="relic", cost=5, power=0, abilities=[
        {"trigger": "on_own_unit_attack_defeats_unit", "target": {"side": "opp", "ready": True, "cost_le": 4},
         "do": [{"op": "stanca", "target": "chosen"}]}])
    s = _arena()
    s.p[0].relics = [ver022]
    s.p[0].units = [Unit(900, _card("_hunter5", power=5, keywords=["caccia"]), True)]
    s.p[1].units = [Unit(901, _card("_s2", power=2), False), Unit(902, _card("_s1", power=1, cost=1), True)]
    _fight(s, ("attack", 900, 901), oppose=None)
    assert s.unit(1, 901) is None and not s.unit(1, 902).ready
    s = _arena()                                                         # opposing and defeating: no trigger
    s.active = 1
    s.p[0].relics = [ver022]
    s.p[0].units = [Unit(904, _card("_s9", power=9), True), Unit(906, _card("_s1", power=1, cost=1), True)]
    s.p[1].units = [Unit(905, _card("_a4", power=4), True)]
    _fight(s, ("attack", 905), oppose=904)
    assert s.unit(1, 905) is None and s.unit(1, 905) is None and s.unit(0, 906).ready


def test_dynamic_value_n_plus_if():
    s = _arena()
    sel = {"side": "opp", "ready": False, "power_le": {"n": 2, "plus": 1, "if": [{"scars_ge": 1}]}}
    s.p[1].units = [Unit(901, _card("_p3", power=3), False)]
    assert s._targets(0, sel) == []
    s.p[0].scars.append([s.p[0].life.pop(), False, "attacco"])
    assert s._targets(0, sel) == [901]


def test_reaction_defeats_attacker_with_sel():
    blu025 = _card("_blu025", type="reaction", cost=2, power=0, react={"do": [
        {"op": "att_mod", "n": -5}, {"op": "defeat", "target": "attacker", "sel": {"cost_le": 4}}]})
    for cost, gone in ((4, True), (5, False)):
        s = _arena()
        s.p[0].units = [Unit(900, _card(f"_a{cost}", power=6, cost=cost), True)]
        s.p[1].guard = 2
        s.p[1].hand.append(blu025)
        _fight(s, ("attack", 900), parry=("parry", 2, (blu025, "hand")))
        assert (s.unit(0, 900) is None) == gone
        assert s.stats["removals"][1] == (1 if gone else 0)


def test_combat_conditions_opposing_relic_react_from_scars_hunted_ready():
    neu014 = _card("_neu014", type="relic", cost=3, power=0, colors=(), abilities=[
        {"static": "combat", "role": "defense", "if": [{"opposing": True}], "def_mod": 1}])
    ner021 = _card("_ner021", type="relic", cost=5, power=0, colors=("K",), abilities=[
        {"static": "combat", "role": "defense", "if": [{"react_from_scars": True}], "att_mod": -2}])
    ver008 = _card("_ver008", power=1, keywords=["caccia"],
                   abilities=[{"static": "power", "if": [{"attacking": True}, {"hunted_ready": False}], "value": 2}])
    r = _card("_r0b", type="reaction", cost=1, power=0, react={"do": [{"op": "def_mod", "n": 0}]})
    E.LEADERS["_blank"] = LeaderCard(id="_blank", name="blank", colors=("R",), base=(), awakened=())
    s = _arena()
    s.p[1].leader = "_blank"
    s.p[0].units = [Unit(900, ver008, True)]
    s.p[1].relics = [neu014, ner021]
    s.p[1].units = [Unit(901, _card("_s2", power=2), False), Unit(902, _card("_s2", power=2), True)]
    s.step(("attack", 900, 901))
    assert s.compute(0, 0, None, None)[:2] == (1 + 2, 2)                 # hunted Rotated: +2; not opposing: no +1
    assert s.compute(0, 0, None, 902)[:2] == (1, 2 + 1)                  # replaced by an opposer: no +2; +1
    assert s.compute(0, 1, (r, "scar"), None)[0] == 3 - 2                # Reaction from a Scar: -2
    assert s.compute(0, 1, (r, "hand"), None)[0] == 3
    s = _arena()
    s.p[0].units = [Unit(900, ver008, True)]
    s.p[1].relics = [neu014]
    s.step(("attack", 900))
    assert s.compute(0, 0, None, None)[:2] == (1, 4)                     # Leader target: no +1, no +2


def test_hunted_target_fires_on_defeats_attacker():
    wall = _card("_blu003", power=5, keywords=["scudo"], abilities=[
        {"trigger": "on_defeats_attacker", "do": [{"op": "draw", "n": 1, "if": [{"deck_nonempty": True}]}]}])
    s = _arena()
    s.p[0].units = [Unit(900, _card("_hunter3", power=3, keywords=["caccia"]), True)]
    s.p[1].units = [Unit(901, wall, False)]
    n = len(s.p[1].hand)
    _fight(s, ("attack", 900, 901))
    assert s.unit(0, 900) is None and len(s.p[1].hand) == n + 1


def test_v02_decks_checked_against_v02_database():
    import json
    import tempfile
    from sim.v02 import decks as D
    leader, cards = D.load("arden_rosso_verde")
    assert leader == "arden" and len(cards) == 40
    multi = {"mazzi": [{"name": "ok", "leader": "arden", "cards": ["scudiera"] * 3 + ["t_r2"] * 3 + ["vesh"] * 3 + ["lince"] * 3
                        + ["esca"] * 3 + ["t_r3"] * 3 + ["t_g3"] * 3 + ["t_g4"] * 3 + ["t_n2"] * 3 + ["t_n4"] * 3
                        + ["carica"] * 2 + ["matriarca"] * 2 + ["colpo"] * 2 + ["recluta"] * 2 + ["t_r6"] * 2},
                       {"name": "bad", "leader": "arden", "cards": ["ROS-999"] * 40}]}
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(multi, f)
    try:
        assert D.expand([f.name]) == [f.name + "#ok", f.name + "#bad"]
        assert len(D.load(f.name + "#ok")[1]) == 40
        try:
            D.load(f.name + "#bad")
            assert False
        except ValueError as e:
            assert "id sconosciuti: ROS-999" in str(e)
    finally:
        os.unlink(f.name)


def test_ai_uses_targetless_activated_ability():
    drawer = _card("_blu016", power=4, abilities=[{"activated": True, "cost": 1, "do": [{"op": "draw", "n": 1}]}])
    s = _arena()
    s.round = 2
    s.p[0].units = [Unit(900, drawer, True)]
    s.p[0].brace = 1
    s.p[0].hand = []
    s.p[1].guard = 3                                                     # 4 + 1 < 4 + 2: no credible attack
    assert RuleAgent2(0).act(s) == ("ability", 900, 0, None)


def test_defeat_triggers_look_back_on_mutual_defeat():
    """§7.5 (R-007 T-8): "quando sconfigge" fires even if its source died in the same combat;
    {"survived": true} restricts it to a source still in play."""
    drawer = _card("_drawer", power=3, abilities=[
        {"trigger": "on_own_unit_defeats_unit", "do": [{"op": "draw", "n": 1}]}])
    picky = _card("_picky", power=3, abilities=[
        {"trigger": "on_own_unit_defeats_unit", "if": [{"survived": True}], "do": [{"op": "draw", "n": 1}]}])
    for cid, drawn in ((drawer, 1), (picky, 0)):
        s = _arena()
        s.p[0].units = [Unit(900, cid, True)]
        s.p[1].units = [Unit(901, _card("_s3", power=3), True)]
        n = len(s.p[0].hand)
        _fight(s, ("attack", 900), oppose=901)
        assert s.unit(0, 900) is None and s.unit(1, 901) is None          # 3 contro 3: sconfitte entrambe
        assert len(s.p[0].hand) == n + drawn, cid
    guard = _card("_guard", power=3, abilities=[
        {"trigger": "on_defeats_attacker", "do": [{"op": "draw", "n": 1}]}])
    s = _arena()
    s.p[0].units = [Unit(900, _card("_s3", power=3), True)]
    s.p[1].units = [Unit(901, guard, True)]
    n = len(s.p[1].hand)
    _fight(s, ("attack", 900), oppose=901)
    assert len(s.p[1].hand) == n + 1


def test_global_trigger_stack_false_fires_once_per_id():
    """R-007: "stack": false on a global trigger = "Più copie non si sommano"."""
    for stack, drawn in ((True, 2), (False, 1)):
        payoff = _card(f"_payoff_{stack}", power=0, abilities=[
            {"trigger": "on_own_unit_defeats_unit", "stack": stack, "do": [{"op": "draw", "n": 1}]}])
        s = _arena()
        s.p[0].units = [Unit(900, _card("_s5", power=5), True), Unit(902, payoff, False), Unit(903, payoff, False)]
        s.p[1].units = [Unit(901, _card("_s1", power=1), True)]
        n = len(s.p[0].hand)
        _fight(s, ("attack", 900), oppose=901)
        assert len(s.p[0].hand) == n + drawn, stack


def test_q017_levers_tempra_awakened_and_leader_min_gems():
    """Q-017: tempra_awakened is the Db of an Awakened Leader; leader_min_gems stops a Leader
    hit with fewer gems than N."""
    s = _arena()
    s.r = s.r.with_(tempra_awakened=5)
    s.p[1].awakened = True
    assert s.tempra(1) == 5 and s.tempra(0) == 4
    s = _arena()
    s.p[0].awakened = True                                  # Risvegliato F4 contro Tempra 4
    assert s.preview("L", None, 0, 0)[2][0] is True
    s.r = s.r.with_(leader_min_gems=1)
    assert s.preview("L", None, 0, 0)[2][0] is False
    assert s.preview("L", None, 1, 0)[2][0] is True


def test_filters_read_forza_attuale_without_combat_bonuses():
    """R-009 T-9: "Forza ≤N" filters read printed Forza + auras; Furia and other conditional
    bonuses of the Unit itself are combat bonuses."""
    furioso = _card("_furioso", power=1, keywords=("furia",), abilities=[{"static": "power", "if": [{"furia": 1}], "value": 1}])
    s = _arena()
    s.p[1].units = [Unit(901, furioso, True)]
    s.p[1].scars = [("x", False), ("y", False)]
    u = s.unit(1, 901)
    assert s.unit_power(1, u) == 2                       # in uno scontro conta
    assert s.matches(1, u, {"side": "own", "power_le": 1}, {}, 1)



def test_q019_crepuscolo_simultaneo():
    """Q-019 B: one Crepuscolo check in G1's Ripristino for both players; only the one Alle Corde loses,
    with both Alle Corde nobody loses there."""
    s = _arena()
    s.r = s.r.with_(crepuscolo_simultaneo=True)
    s.round = 15
    n0, n1 = len(s.p[0].life), len(s.p[1].life)
    s._crepuscolo_both()
    assert len(s.p[0].life) == n0 - 2 and len(s.p[1].life) == n1 - 2 and not s.over
    s = _arena()
    s.r = s.r.with_(crepuscolo_simultaneo=True)
    s.round = 15
    s.p[1].life = s.p[1].life[:1]
    s._crepuscolo_both()
    assert s.over and s.winner == 0


def test_r012_leader_on_attack_trigger_and_att_mod():
    """R-012 primitiva 1: "quando il tuo Leader attacca" fires like a Unit's on_attack; an att_mod
    on the Leader counts in the combat."""
    E.LEADERS["_v2"] = LeaderCard(id="_v2", name="v2", colors=("G", "B"), base=(
        {"trigger": "on_attack", "target": {"side": "opp", "ready": True, "cost_le": 3},
         "do": [{"op": "stanca", "target": "chosen"}]},
        {"trigger": "on_attack", "do": [{"op": "att_mod", "n": 1}]}), awakened=())
    small = _card("_small2", power=2, cost=2)
    s = _arena()
    s.p[0].leader = "_v2"
    s.p[1].units = [Unit(901, small, True)]
    s.step(("attack", "L"))
    assert not s.unit(1, 901).ready                                      # Stancata quando il Leader attacca
    fa, _, _ = s.compute(0, 0, None, None)
    assert fa == s.r.leader_power + 1


def test_q019_v024_spareggio_vite_attivo():
    """Q-019 (V024): both Alle Corde in G1's Ripristino of round 15 -> fewer Lives loses, then the active player (G1)."""
    s = _arena()
    s.r = rules_from("V024")
    s.round, s.active = 15, 0
    s.p[0].life, s.p[1].life = s.p[0].life[:1], []
    s._crepuscolo_both()
    assert s.over and s.winner == 0                     # G2 a 0 Vite perde
    s = _arena()
    s.r = rules_from("V024")
    s.round, s.active = 15, 0
    s.p[0].life, s.p[1].life = s.p[0].life[:1], s.p[1].life[:1]
    s._crepuscolo_both()
    assert s.over and s.winner == 1                     # a Vite pari perde l'attivo (G1)


def test_q022_v026_p6_round_1_3():
    """Q-022 (V026): V024 with G2's extra gem in rounds 1 and 3 only, nothing else changed."""
    a, b = rules_from("V024"), rules_from("V026")
    assert b.scintilla_extra_rounds == () and a.scintilla_extra_rounds == (5,)
    assert b.with_(scintilla_extra_rounds=(5,)) == a
    extra = [r for r in range(1, 16) if r == b.scintilla_extra_round or r in b.scintilla_extra_rounds]
    assert b.scintilla_g2_gems == 1 and extra == [3]       # round 1 via scintilla_g2_gems, round 3 via extra_round


def test_q026_stanca_own_cost_and_choice():
    """Q-026 M1: "perdi 1 Vita oppure Stanca una tua Unità Pronta"; every way is its own action, none tried first."""
    t = _card("_ner019", type="tactic", cost=1, colors=("K",), power=0,
              play={"costs": [{"any": [{"lose_life": 1, "floor": 1}, {"stanca_own": 1}]}], "do": [{"op": "draw", "n": 1}]})
    only = _card("_ner002", type="tactic", cost=1, colors=("K",), power=0,
                 play={"costs": [{"stanca_own": 1}], "do": [{"op": "draw", "n": 1}]})
    s = _arena()
    s.p[0].brace = 2
    s.p[0].hand = [t]
    s.p[0].units = [Unit(900, "t_r6", True), Unit(901, "t_r6", False)]
    plays = [x for x in s.legal_actions() if x[0] == "play"]
    assert sorted(p[3] for p in plays) == [(("stanca", 900),), (("vita", 1, 1),)]
    life, hand = len(s.p[0].life), len(s.p[0].hand)
    s.step([p for p in plays if p[3][0][0] == "stanca"][0])
    assert not s.unit(0, 900).ready and len(s.p[0].life) == life and len(s.p[0].hand) == hand   # giocata -1, pescata +1
    assert s.stats["cost_paid"][0] == {f"{t} stanca": 1} and s.stats["life_costs"][0] == 0
    s.p[0].hand, s.p[0].brace = [only], 2
    assert not [x for x in s.legal_actions() if x[0] == "play"]       # nessuna Unità Pronta: non si paga
    s.p[0].hand = [t]
    plays = [x for x in s.legal_actions() if x[0] == "play"]
    assert [p[3] for p in plays] == [(("vita", 1, 1),)]
    s.step(plays[0])
    assert len(s.p[0].life) == life - 1 and s.stats["cost_paid"][0][f"{t} vita"] == 1
    assert s.stats["life_costs_round"][0] == {s.round: 1}


def test_q026_stanca_own_on_abilities_and_without_life():
    """A ⟳ with stanca_own never Stancas its own source; with Vita not payable only the Stanca ways remain."""
    src = _card("_ab", power=3, abilities=[{"activated": True, "cost": 0, "costs": [{"stanca_own": 1}],
                                            "do": [{"op": "draw", "n": 1}]}])
    t = _card("_any", type="tactic", cost=1, colors=("K",), power=0,
              play={"costs": [{"any": [{"lose_life": 1, "floor": 1}, {"stanca_own": 1}]}], "do": [{"op": "draw", "n": 1}]})
    s = _arena()
    s.p[0].brace = 1
    s.p[0].units = [Unit(900, src, True), Unit(901, "t_r6", True)]
    abil = [x for x in s.legal_actions() if x[0] == "ability" and x[1] == 900]
    assert [x[4] for x in abil] == [(("stanca", 901),)]
    s.step(abil[0])
    assert not s.unit(0, 900).ready and not s.unit(0, 901).ready
    assert not [x for x in s.legal_actions() if x[0] == "ability"]       # nessun'altra Unità Pronta
    s = _arena()
    s.p[0].brace, s.p[0].hand = 1, [t]
    s.p[0].units = [Unit(900, "t_r6", True)]
    s.p[0].life = s.p[0].life[:1]                                         # 1 Vita: floor 1, la Vita non si paga
    assert [x[3] for x in s.legal_actions() if x[0] == "play"] == [(("stanca", 900),)]


def test_q026_fixed_costs_keep_their_actions():
    """Cards with only a Vita cost keep the actions of before (3 elements): old results replay identically."""
    c = _card("_ros008", cost=1, colors=("R",), costs=[{"lose_life": 1, "floor": 1}])
    s = _arena()
    s.p[0].brace, s.p[0].hand = 2, [c]
    assert [x for x in s.legal_actions() if x[0] == "play"] == [("play", c, None)]


def test_q026_v027_deckbuilding():
    from sim.v02 import decks as D
    v26, v27 = rules_from("V026"), rules_from("V027")
    fill = {f"F{i}": 2 for i in range(17)}
    fill["F17"] = 1
    colors = dict({"A": ("R",), "B": ("R",), "T": ("R",), "LEG": ("R",), "RK": ("R", "K")}, **{f: () for f in fill})
    leaders = {"L": ("R", "G")}
    info = dict({"A": ("Gemella", "C"), "B": ("Gemella", "C"), "T": ("T", "C"), "LEG": ("LEG", "L"), "RK": ("RK", "R")},
                **{f: (f, "C") for f in fill})
    ok = dict({"A": 1, "B": 1, "T": 2, "LEG": 1}, **fill)                                   # 40 carte
    less = dict(ok, F17=0)

    def pr(rules, **kw):
        return D.problems("L", dict(less, **kw), colors, leaders, rules, info)
    assert D.problems("L", ok, colors, leaders, v27, info) == [] and D.problems("L", ok, colors, leaders, v26, info) == []
    assert pr(v27, B=2) == ["Gemella (A, B): 3 copie (massimo 2)"]
    assert pr(v27, T=3) == ["T: 3 copie (massimo 2)"] and pr(v26, T=3) == []               # V026: 3 per ID
    assert pr(v27, LEG=2) == ["LEG: 2 copie (massimo 1)"]
    assert pr(v27, RK=1) == ["RK: carta multicolore, il Leader non ha tutti i suoi colori"]
    assert pr(v26, RK=1) == []                                                              # V026: basta un colore
    assert D.limits(v27)["max_copies"] == 2 and D.limits(None)["max_copies"] == D.MAX_COPIES == 3
    assert D.rarity_warnings(v27, {"X": ("X", "NC")}) and not D.rarity_warnings(v26, {"X": ("X", "NC")})
    assert {k: v for k, v in v27.as_dict().items() if k not in D.limits(v27)} \
        == {k: v for k, v in v26.as_dict().items() if k not in D.limits(v26)}          # le partite sono quelle di V026


# ---------------------------------------------------------------- R-026 (Q-027): primitive
def _q027_cards():
    return {
        "I03": _card("_i03", type="tactic", cost=3, colors=("B",), power=0,
                     play={"costs": [{"stanca_own": 1}], "target": {"side": "opp", "ready": True, "cost_le": 4},
                           "do": [{"op": "bounce"}]}),
        "I02": _card("_i02", type="tactic", cost=2, colors=("K",), power=0,
                     play={"costs": [{"sacrifice": 1}], "target": {"side": "opp", "cost_le": 4}, "do": [{"op": "defeat"}]}),
        "I09": _card("_i09", cost=3, colors=("K",), power=2, abilities=[
            {"trigger": "on_rim", "target": {"side": "opp", "ready": True, "power_le": {"scars": "own"}}, "do": [{"op": "stanca"}]}]),
        "I10": _card("_i10", cost=2, colors=("G",), power=2, abilities=[
            {"trigger": "on_rim", "do": [{"op": "raddrizza", "target": "self", "sel": {"ready": False}}]}]),
        "I08": _card("_i08", cost=3, colors=("K",), power=2, abilities=[
            {"trigger": "on_enter", "if": [{"scars_ge": 2}],
             "do": [{"op": "recover", "from": "discard", "sel": {"kind": "unit", "cost_le": 2, "without_trigger": "on_enter"}}]}]),
        "I04": _card("_i04", type="reaction", cost=0, colors=(), power=0,
                     react={"play_if": [{"target_is_unit": True}, {"no_own_gems": True}], "do": [{"op": "def_mod", "n": 2}]}),
    }


def test_r026_bounce_ready_units_cost_le_4():
    k = _q027_cards()
    big = _card("_big5", cost=5, power=5)
    s = _arena()
    s.p[0].brace, s.p[0].hand = 3, [k["I03"]]
    s.p[0].units = [Unit(900, "t_r6", True)]
    u2 = _card("_u2", cost=2, power=2)
    s.p[1].units = [Unit(901, u2, True), Unit(902, u2, False), Unit(903, big, True)]
    plays = [x for x in s.legal_actions() if x[0] == "play"]
    assert [(x[2], x[3]) for x in plays] == [(901, (("stanca", 900),))]     # solo Pronta con costo ≤4
    s.step(plays[0])
    assert s.unit(1, 901) is None and s.p[1].hand[-1] == u2 and u2 not in s.p[1].discard
    assert s.stats["removals_src"][0] == {"rimbalzo": 1} and s.stats["removals"][0] == 1


def test_r026_on_rim_triggers_after_the_scar_returns():
    k = _q027_cards()
    weak, mid = _card("_w2", power=2), _card("_m3", power=3)
    s = _arena()
    pl = s.p[0]
    pl.brace, pl.l_ready = 1, True
    pl.scars = [[c, False, "test"] for c in pl.life[:3]]
    pl.life = pl.life[3:]
    pl.units = [Unit(900, k["I09"], True), Unit(901, k["I10"], False)]
    s.p[1].units = [Unit(910, mid, True), Unit(911, weak, True)]
    s.step([x for x in s.legal_actions() if x[0] == "rim"][0])
    assert len(pl.scars) == 2                                              # la soglia è letta dopo il Rimarginare
    assert s.unit(1, 911).ready is False and s.unit(1, 910).ready is True
    assert s.unit(0, 901).ready is True                                    # I10 raddrizza sé stessa
    assert ("attack", 901) in s.legal_actions()


def test_r026_sacrifice_g1():
    k = _q027_cards()
    rush = _card("_rush", power=3, keywords=["assalto"])
    s = _arena()
    s.p[0].brace, s.p[0].hand = 2, [k["I02"]]
    s.p[0].units = [Unit(900, "t_r6", True), Unit(901, rush, True), Unit(902, "t_r6", False)]
    s.p[1].units = [Unit(910, _card("_u2", cost=2, power=2), False)]
    plays = [x for x in s.legal_actions() if x[0] == "play"]
    assert [x[3] for x in plays] == [(("sacrifica", 900),)]               # Pronta e senza Assalto
    s.step(plays[0])
    assert s.unit(0, 900) is None and "t_r6" in s.p[0].discard and s.unit(1, 910) is None
    assert s.stats["sacrifices"][0] == 1 and s.stats["removals_src"][0] == {"sacrificio": 1, "sconfiggi": 1}
    s.p[0].hand, s.p[0].brace = [k["I02"]], 2
    s.p[1].units = [Unit(911, "t_r6", True)]
    s.p[0].units = [Unit(901, rush, True)]
    assert not [x for x in s.legal_actions() if x[0] == "play"]           # niente da sacrificare
    from sim.v02.validate import validate
    base = {"id": "X", "cost": 1, "colors": [], "power": 1}
    errs = validate({"cards": [dict(base, type="unit", costs=[{"sacrifice": 1}]),
                               dict(base, id="Y", type="unit", abilities=[{"activated": True, "costs": [{"sacrifice": 1}], "do": []}]),
                               dict(base, id="Z", type="tactic", play={"costs": [{"sacrifice": 1}], "do": [{"op": "draw", "n": 1}]}),
                               dict(base, id="W", type="tactic", play={"costs": [{"sacrifice": 1}], "do": []})]})
    assert [e.split(":")[0] for e in errs] == ["X.costs[0]", "Y.abilities[0].costs[0]", "Z"], errs


def test_r026_recover_and_g2():
    k = _q027_cards()
    cheap = _card("_c2", cost=2, power=2)
    enter = _card("_e2", cost=2, power=3, abilities=[{"trigger": "on_enter", "do": [{"op": "draw", "n": 1}]}])
    taker = _card("_t2", cost=2, power=4, abilities=[{"trigger": "on_attack", "do": [
        {"op": "recover", "sel": {"kind": "unit"}}]}])
    s = _arena()
    pl = s.p[0]
    pl.brace, pl.hand = 3, [k["I08"]]
    pl.discard = [cheap, enter, taker, "_big5", k["I03"]]
    pl.scars = [[c, False, "test"] for c in pl.life[:1]]
    s.step(("play", k["I08"], None))
    assert pl.hand == [] and s.stats["recovers"][0] == 0                   # 1 Cicatrice: niente
    pl.scars.append([pl.life[1], False, "test"])
    pl.brace, pl.hand = 3, [k["I08"]]
    s.step(("play", k["I08"], None))
    assert pl.hand == [cheap] and cheap not in pl.discard and s.stats["recovers"][0] == 1   # né "Quando entra" né G2
    s.r = s.r.with_(g2_recupero=False)
    pl.brace, pl.hand, pl.discard = 3, [k["I08"]], [cheap, taker]
    pl.units = []
    s.step(("play", k["I08"], None))
    assert pl.hand == [taker]


def test_r026_reaction_cost_0_with_play_if():
    k = _q027_cards()
    s = _arena()
    s.p[0].units = [Unit(900, "t_r6", True)]
    s.p[1].units = [Unit(901, "t_r6", True)]
    s.p[1].guard, s.p[1].hand = 2, [k["I04"]]
    s.step(("attack", 900))
    s.step(("no_oppose",))
    s.step(("gems", 0))
    assert not [x for x in s.legal_actions() if x[2]]                      # bersaglio il Leader: non si gioca
    s = _arena()
    s.p[0].units = [Unit(900, "t_r6", True)]
    s.p[1].units = [Unit(901, "t_r6", True)]
    s.p[1].guard, s.p[1].hand = 2, [k["I04"]]
    s.step(("attack", 900))
    s.step(("oppose", 901))
    s.step(("gems", 0))
    assert [x[1] for x in s.legal_actions() if x[2]] == [0]                # costo 0, e nessuna gemma nell'impegno
    assert s.compute(0, 0, (k["I04"], "hand"), 901)[:2] == (7, 9)
    s.step(("parry", 0, (k["I04"], "hand")))
    assert s.unit(0, 900) is None and k["I04"] in s.p[1].discard and s.stats["reactions"][1] == 1
    assert s.stats["react_legal"][1] == 1 and s.stats["react_avail"][1] == 1


def test_r027_reazione_da_cicatrice_costo():
    """P9b: con −1 una Reazione da 1 gemma giocata da una Cicatrice dritta costa 0; dalla mano costa sempre 1."""
    r = _card("_r027", type="reaction", cost=1, colors=(), power=0, react={"do": [{"op": "def_mod", "n": 3}]})
    for delta, from_scar, from_hand in ((0, 1, 1), (-1, 0, 1)):
        s = _arena()
        s.r = s.r.with_(reazione_da_cicatrice_costo=delta)
        s.p[0].units = [Unit(900, "t_r6", True)]
        s.p[1].guard, s.p[1].hand = 1, [r]
        s.p[1].scars = [[r, False, "test"]]
        s.step(("attack", 900))
        s.step(("gems", 0))
        acts = [x for x in s.legal_actions() if x[2]]
        assert min(x[1] for x in acts if x[2][1] == "scar") == from_scar
        assert min(x[1] for x in acts if x[2][1] == "hand") == from_hand
        assert s.react_cost(r, "scar") == from_scar


def test_r027_valida_set_laws():
    """§14, leggi 12, 13 e 15 (Q-029) in `valida`."""
    from sim.v02.validate import validate
    base = {"cost": 1, "colors": [], "power": 0}
    bad = [dict(base, id="V1", type="reaction", costs=[{"any": [{"lose_life": 1}, {"stanca_own": 1}]}],
                react={"do": [{"op": "def_mod", "n": 2}]}),
           dict(base, id="V2", type="reaction", react={"do": [{"op": "def_mod", "n": 2}], "do_from_scars": [{"op": "draw", "n": 1}]}),
           dict(base, id="V3", type="unit", abilities=[{"trigger": "on_oppose", "do": [{"op": "draw", "n": 1}]}]),
           dict(base, id="V4", type="reaction", cost=0, react={"do": [{"op": "def_mod", "n": 2}]}),
           dict(base, id="V5", type="reaction", cost=0, react={"play_if": [{"target_is_unit": True}],
                                                              "do": [{"op": "raddrizza", "target": "opposer"}]})]
    good = [dict(base, id="G1", type="reaction", react={"do": [{"op": "draw", "n": 1, "if": [{"deck_nonempty": True}]}]}),
            dict(base, id="G2", type="unit", abilities=[{"trigger": "on_oppose", "if": [{"deck_nonempty": True}],
                                                          "do": [{"op": "draw", "n": 1}]}]),
            dict(base, id="G3", type="unit", abilities=[{"trigger": "on_enter", "do": [{"op": "draw", "n": 1}]}]),
            dict(base, id="G4", type="unit", costs=[{"lose_life": 1}])]
    errs = validate({"cards": bad + good})
    assert sorted({e.split(":")[0].split(".")[0] for e in errs}) == ["V1", "V2", "V3", "V4", "V5"], errs


def test_r027_p9b_diagnostic():
    """La diagnostica conta per fonte: disponibile, giocabile con la Guardia, legale con l'impegno, giocata."""
    r = _card("_r027d", type="reaction", cost=1, colors=(), power=0, react={"do": [{"op": "def_mod", "n": 3}]})
    s = _arena()
    s.p[0].units = [Unit(900, "t_r6", True)]
    s.p[1].guard, s.p[1].hand = 1, [r]
    s.step(("attack", 900))
    s.step(("gems", 0))
    s.step(("parry", 0, None))                                            # la tiene in mano, nessuna gemma
    assert s.stats["react_diag"][1] == {"scontri|zero": 1, "hand|disp|zero": 1, "hand|guardia|zero": 1}


def test_r028_bruciare():
    """V1: la stessa giocata con 1 gemma in meno, scartando una carta scelta come azione a sé; una volta per turno."""
    big, a, b = _card("_r028u3", cost=3, power=3), _card("_r028a", cost=1, power=1), _card("_r028b", cost=2, power=2)
    s = _arena()
    s.p[0].brace, s.p[0].hand = 2, [big, a, b]
    assert not any(x[1] == big for x in s.legal_actions() if x[0] == "play")          # default: spento
    s.r = s.r.with_(bruciare=True)
    plays = [x for x in s.legal_actions() if x[0] == "play"]
    assert ("play", big, None, None, "brucia") in plays and ("play", big, None) not in plays
    assert ("play", a, None) in plays and ("play", a, None, None, "brucia") in plays
    s.step(("play", big, None, None, "brucia"))
    assert s.phase == "brucia" and s.decider() == 0
    assert s.legal_actions() == [("brucia", a), ("brucia", b)]
    s.step(("brucia", b))
    assert s.phase == "main" and s.p[0].brace == 0 and b in s.p[0].discard and s.p[0].hand == [a]
    assert [u.cid for u in s.p[0].units] == [big] and s.stats["ritmo"][0]["bruciate"] == 1
    s.p[0].brace, s.p[0].hand = 1, [a, b]
    assert not any(len(x) > 4 for x in s.legal_actions())                             # una volta per turno
    s2 = _arena()
    s2.r = s2.r.with_(bruciare=True, bruciare_min_mano=4)
    s2.p[0].brace, s2.p[0].hand = 2, [big, a, b]
    assert not any(len(x) > 4 for x in s2.legal_actions())                            # V1b: servono 4 carte in mano


def test_r028_tempra_tardo_e_allo_scoperto():
    s = _arena()
    s.r = s.r.with_(tempra_tardo=10)
    s.round = 9
    assert s.tempra(0) == s.tempra(1) == 4
    s.round = 10
    assert s.tempra(0) == s.tempra(1) == 3
    s = _arena()
    s.r = s.r.with_(allo_scoperto=True)
    s.p[1].life = []
    assert s.tempra(1) == 3 and s.tempra(0) == 4


def test_r028_breccia():
    """V3: se l'Unità con Breccia batte chi si oppone, il Leader avversario perde 1 Vita, nel rispetto del Saldo."""
    br, small = _card("_r028br", power=5, keywords=["breccia"]), _card("_r028sm", power=1)
    for fresh, lost in ((0, 1), (2, 0)):
        s = _arena()
        s.p[0].units = [Unit(900, br, True)]
        s.p[1].units = [Unit(901, small, True)]
        s.p[1].scars = [[c, True, "test"] for c in s.p[1].life[:fresh]]
        n = len(s.p[1].life)
        _fight(s, ("attack", 900), oppose=901)
        assert s.unit(1, 901) is None and n - len(s.p[1].life) == lost
        assert s.stats["breccia"][0] == lost
        assert s.stats["breccia_by"][0] == ({"_r028br|tent": 1, "_r028br|ok": 1} if lost else {"_r028br|tent": 1})
    s = _arena()                                                    # sconfitta reciproca: la Breccia scatta e si conta a parte
    eq = _card("_r028eq", power=5)
    s.p[0].units = [Unit(900, br, True)]
    s.p[1].units = [Unit(901, eq, True)]
    _fight(s, ("attack", 900), oppose=901)
    assert s.unit(0, 900) is None and s.unit(1, 901) is None
    assert s.stats["breccia_by"][0] == {"_r028br|tent": 1, "_r028br|ok": 1, "_r028br|ok_pari": 1}


def test_r028_partite_con_le_leve():
    """Partite intere con tutte le leve accese: finiscono e riempiono i contatori di ritmo."""
    rules = rules_from("V02").with_(bruciare=True, tempra_tardo=10, allo_scoperto=True)
    for seed in range(4):
        s = _play(_game(rules, seed), [RuleAgent2(seed=1), RuleAgent2(seed=2)])
        assert s.over and s.stats["ritmo"][0]["turni"] > 0 and len(s.stats["vite_round"]) == s.round
    assert any(sum(_play(_game(rules, k), [RuleAgent2(seed=1), RuleAgent2(seed=2)]).stats["ritmo"][q].get("bruciate", 0)
                   for q in (0, 1)) for k in range(4))


def test_r027_scudo_vince_pareggi_se_pronta():
    """P7 (c): lo Scudo vince i pareggi solo se è Pronto allo scontro: da bersaglio cacciato Pronto; chi si oppone si è ruotato."""
    hunter, shield = _card("_r027h", power=3, keywords=["caccia"]), _card("_r027s", power=3, keywords=["scudo"])
    for mode, ready, survives in (("vince_pareggi", False, True), ("vince_pareggi_se_pronta", True, True),
                                  ("vince_pareggi_se_pronta", False, False)):
        s = _arena()
        s.r = s.r.with_(scudo=mode)
        s.p[0].units = [Unit(900, hunter, True)]
        s.p[1].units = [Unit(901, shield, ready)]
        _fight(s, ("attack", 900, 901))
        assert (s.unit(1, 901) is not None) == survives and s.unit(0, 900) is None
    s = _arena()
    s.r = s.r.with_(scudo="vince_pareggi_se_pronta")
    s.p[0].units = [Unit(900, _card("_r027a", power=3), True)]
    s.p[1].units = [Unit(901, shield, True)]
    _fight(s, ("attack", 900), oppose=901)
    assert s.unit(1, 901) is None and s.unit(0, 900) is None                         # chi si oppone è Ruotato: pareggio senza Scudo

def test_r027_p7_contatori_scudo():
    """P7: i contatori dello Scudo (solo lettura) contano opposizioni, ripetute e rimozioni subite per fonte."""
    shield = _card("_r027c", power=3, keywords=["scudo"])
    s = _arena()
    assert s.stats is not None and s.track is not None
    s.p[0].units = [Unit(900, _card("_r027b", power=5), True)]
    s.p[1].units = [Unit(901, shield, True)]
    _fight(s, ("attack", 900), oppose=901)
    assert s.unit(1, 901) is None
    assert s.stats["scudo_opp"][1] == 1 and s.stats["scudo_opp_rep"][1] == 0
    assert s.stats["scudo_rimossa"][1] == {"scontro": 1}
    s = _arena()
    s.p[0].units = [Unit(900, _card("_r027d", power=5, keywords=["caccia"]), True)]
    s.p[1].units = [Unit(901, shield, False)]
    _fight(s, ("attack", 900, 901))
    assert s.unit(1, 901) is None and s.stats["scudo_rimossa"][1] == {"caccia": 1} and s.stats["scudo_opp"][1] == 0


def test_r031_first_attack_kw():
    """R-031 n.1: +1 solo alla prima Unità con Scudo che attacca nel turno; si azzera a ogni turno e passa ai cloni."""
    E.LEADERS["_r031l"] = LeaderCard(id="_r031l", name="r031", colors=("B", "R"), base=(
        {"static": "power", "applies_to": {"side": "own", "attacker": True, "keyword": "scudo"},
         "if": [{"first_attack_kw": "scudo"}], "value": 1},), awakened=())
    sh, plain = _card("_r031s", power=3, keywords=["scudo"]), _card("_r031p", power=3)
    s = _arena()
    s.p[0].leader = "_r031l"
    s.p[0].units = [Unit(900, sh, True), Unit(902, sh, True), Unit(904, plain, True)]
    s.step(("attack", 904))
    assert s.compute(0, 0, None, None)[0] == 3 and s.first_kw == {}       # senza Scudo: non conta
    s.step(("gems", 0)); s.step(("parry", 0, None))
    s.step(("attack", 900))
    assert s.compute(0, 0, None, None)[0] == 3 + 1                       # prima Unità con Scudo del turno
    c = s.clone()
    assert c.first_kw == s.first_kw and c.first_kw is not s.first_kw
    s.step(("gems", 0)); s.step(("parry", 0, None))
    s.step(("attack", 902))
    assert s.compute(0, 0, None, None)[0] == 3                           # seconda: niente bonus
    s.step(("gems", 0)); s.step(("parry", 0, None))
    s.step(("end",))
    assert s.first_kw == {}                                              # nuovo turno


def test_r031_target_has():
    """R-031 n.2: target_has legge il bersaglio finale (preda di Caccia o chi si oppone)."""
    p31 = _card("_r031h", power=3, keywords=["caccia"],
                abilities=[{"static": "power", "if": [{"attacking": True}, {"target_has": "scudo"}], "value": 2}])
    sh, plain = _card("_r031t", power=1, keywords=["scudo"]), _card("_r031u", power=1)
    s = _arena()
    s.p[0].units = [Unit(900, p31, True)]
    s.p[1].units = [Unit(901, sh, False), Unit(903, plain, True), Unit(905, sh, True)]
    s.step(("attack", 900, 901))
    assert s.compute(0, 0, None, None)[0] == 3 + 2                       # preda con Scudo
    assert s.compute(0, 0, None, 903)[0] == 3                            # si oppone un'Unità senza Scudo
    s.combat = E.Combat(900)
    assert s.compute(0, 0, None, None)[0] == 3                           # bersaglio: il Leader
    assert s.compute(0, 0, None, 905)[0] == 3 + 2                        # si oppone un'Unità con Scudo
    from sim.v02.validate import validate
    db = {"cards": [{"id": "_x", "type": "unit", "cost": 1, "colors": ["G"], "power": 1,
                     "abilities": [{"static": "power", "if": [{"target_has": "volo"}], "value": 1}]}]}
    assert any("volo" in e for e in validate(db))                        # parola chiave sconosciuta
    db["cards"][0]["abilities"][0]["if"] = [{"target_has": "scudo"}, {"first_attack_kw": "scudo"}]
    assert not any("condizione" in e or "parola chiave" in e for e in validate(db))


def test_r031_leader_act_side_sums_to_leader_activations():
    """R-031 n.3: le attivazioni del Leader divise per lato sommano a quelle di M11."""
    for seed in range(3):
        s = _play(_game(rules_from("V027"), seed), [RuleAgent2(seed), RuleAgent2(seed + 1)])
        for q in (0, 1):
            pl = s.p[q]
            tot = sum(v for k, v in s.stats["activations"][q].items() if k in (pl.leader, E.LEADERS[pl.leader].id))
            assert sum(s.stats["leader_act_side"][q].values()) == tot, (seed, q)


def test_r032_leader_life_and_tempra_override():
    """R-032: Vite e Tempra per Leader come dato; senza i campi non cambia nulla, A toglie 1 dal suo round."""
    import dataclasses
    s0 = _game(rules_from("V027"), 1)
    lid = s0.p[0].leader
    keep = E.LEADERS[lid]
    try:
        E.LEADERS[lid] = dataclasses.replace(keep, life=6, tempra=5)
        s = _game(rules_from("V027"), 1)
        assert len(s.p[0].life) == 6 and len(s.p[1].life) == 5
        assert s.tempra(0) == 5 and s.tempra(1) == 4
        a = _game(rules_from("V027").with_(tempra_tardo=10), 1)
        a.round = 10
        assert a.tempra(0) == 4 and a.tempra(1) == 3
        E.LEADERS[lid] = dataclasses.replace(keep, tempra=3, tempra_fissa=True)
        f = _game(rules_from("V027").with_(tempra_tardo=10), 1)
        f.round = 10
        assert f.tempra(0) == 3 and f.tempra(1) == 3
    finally:
        E.LEADERS[lid] = keep
    s1 = _game(rules_from("V027"), 1)
    assert len(s1.p[0].life) == 5 and s1.tempra(0) == 4


def test_r032_validate_leader_fields():
    from sim.v02.validate import validate
    db = {"cards": [], "leaders": [{"id": "LDR-X", "name": "x", "colors": ["R"], "life": 6, "tempra": 3}]}
    assert validate(db) == []
    for bad in (0, "6", True, -1):
        db["leaders"][0]["life"] = bad
        assert any("R-032" in e for e in validate(db)), bad
    db["leaders"][0]["life"] = 6
    db["leaders"][0]["tempra_fissa"] = 1
    assert any("tempra_fissa" in e for e in validate(db))
    db["leaders"][0]["tempra_fissa"] = True
    assert validate(db) == []


def test_v0212_preset_is_v027_plus_tempra_tardo():
    """v0.2.12 (Q-028/Q-031): V0212 = V027 + tempra_tardo 10, nothing else; it is the runner default."""
    a, b = rules_from("V027").as_dict(), rules_from("V0212").as_dict()
    assert {k for k in a if a[k] != b[k]} == {"tempra_tardo"} and b["tempra_tardo"] == 10
    import inspect
    from sim.v02 import run
    src = inspect.getsource(run)
    assert 'default="V026"' not in src and src.count('default="V10"') == 3


# ---------------------------------------------------------------------------- Q-032 (1.1): leve spente per default
def test_q032_defaults_leave_v10_unchanged():
    r = rules_from("V10")
    assert (r.rim_brace, r.rim_ruota, r.parata_unita) == (1, True, 0)


def test_q032_v11_rules_equal_v10():
    assert rules_from("V11") == rules_from("V10")


def test_q032_rim_libero_once_per_turn_without_rotating():
    s = _arena()
    s.r = rules_from("V02").with_(rim_ruota=False)
    pl = s.p[0]
    pl.brace, pl.l_ready = 2, True
    pl.scars = [[c, False, "test"] for c in pl.life[:2]]
    pl.life = pl.life[2:]
    s.step([x for x in s.legal_actions() if x[0] == "rim"][0])
    assert pl.l_ready and pl.brace == 1 and len(pl.scars) == 1
    assert not [x for x in s.legal_actions() if x[0] == "rim"]          # una volta per turno
    assert ("attack", "L") in s.legal_actions()                           # il Leader può ancora attaccare


def test_q032_parata_unita_only_when_a_unit_is_the_target():
    s = _arena()
    s.r = rules_from("V02").with_(parata_unita=1)
    s.p[0].units = [Unit(900, "t_r6", True)]
    s.p[1].units = [Unit(901, "t_r6", True)]
    s.p[1].guard = 2
    s.step(("attack", 900))
    s.step(("oppose", 901))
    _, db_unit, _ = s.compute(0, 2, None, 901)
    _, db_leader, _ = s.compute(0, 2, None, None)
    assert db_unit == E.CARDS["t_r6"].power + 2 * 1
    assert db_leader == s.tempra(1) + 2 * 2


def test_q033_defaults_off():
    r = rules_from("V11")
    assert (r.ferita_brace, r.rim_cura, r.cicatrice_paga, r.slancio, r.marea_round) == ("", False, False, False, 0)


def test_q033_v12_is_v11_plus_four_rules():
    v11, v12 = rules_from("V11"), rules_from("V12")
    assert v12 == v11.with_(ferita_brace="costo", cicatrice_paga=True, rim_ruota=False, marea_round=8)


def test_q033_ferita_costo_gives_one_brace_now():
    s = _arena()
    s.r = rules_from("V02").with_(ferita_brace="costo")
    pl = s.p[0]
    assert s.lose_life(0, "costo") and pl.brace == 1
    assert s.lose_life(1, "attacco") is not None and s.p[1].brace == 0 and s.ferite[1] == 0   # solo i costi


def test_q033_cicatrice_paga_once_per_turn():
    s = _arena()
    s.r = rules_from("V02").with_(cicatrice_paga=True)
    pl = s.p[0]
    pl.scars = [[c, False, "test"] for c in pl.life[:2]]
    pl.life = pl.life[2:]
    cid = "t_r6"
    pl.hand = [cid, cid]
    cost = E.CARDS[cid].cost
    pl.brace = cost - 1
    acts = [x for x in s.legal_actions() if x[0] == "play" and x[-1] == "cicatrice"]
    assert acts and not [x for x in s.legal_actions() if x[0] == "play" and x[-1] != "cicatrice"]
    s.step(acts[0])
    assert pl.brace == 0 and len(pl.scars) == 1 and len(pl.units) == 1
    pl.brace = cost - 1
    assert not [x for x in s.legal_actions() if x[0] == "play"]          # una volta per turno


def test_q033_marea_attack_gems_count_like_parata():
    s = _arena()
    s.r = rules_from("V02").with_(marea_round=10)
    s.step(("attack", "L"))
    fa_early, _, _ = s.compute(2, 0, None, None)
    s.round = 10
    fa_late, _, _ = s.compute(2, 0, None, None)
    assert fa_late - fa_early == 2 * (s.parata_per_gemma(1) - 1)


def test_q032_patch11_changes_only_what_the_patch_says():
    from sim.v02.patch11 import apply
    setd = {"cards": [{"id": "A", "cost": 2, "text": "x"}, {"id": "B", "cost": 1}], "leaders": [{"id": "L1"}]}
    mazzi = {"mazzi": [{"name": "m", "leader": "L1", "cards": ["A", "A", "B"]}]}
    out, mz, nm = apply(setd, mazzi, {"carte": {}}, {"carte": {"A": {"cost": 1}}, "via": [],
                                                    "mazzi": {"m": {"-": ["B"], "+": ["A"]}}, "nomi": {"A": "Asso"}})
    assert [c["cost"] for c in out["cards"]] == [1, 1] and out["cards"][0]["text"] == "x"
    assert mz["mazzi"][0]["cards"] == ["A", "A", "A"] and nm["carte"]["A"] == "Asso"


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            print("ok", k)


# ---------------------------------------------------------------------------- Q-034 tavolo: Spezza, Scia, F8–F10
def test_q034_defaults_off():
    r = rules_from("V12")
    assert r.spezza_c4_costo == 0 and r.ia_valore_reliquia == 0.0 and r.reazione_paga == ""


def test_q034_spezza_main_discards_relic_and_runs_effect():
    s = _arena()
    rid = _card("t_spz", type="relic", cost=1, power=None, spezza={"do": [{"op": "draw", "n": 2}]})
    pl = s.p[0]
    pl.relics = [rid]
    n = len(pl.hand)
    act = [x for x in s.legal_actions() if x[0] == "spezza"]
    assert act
    s.step(act[0])
    assert pl.relics == [] and pl.discard[-1] == rid and len(pl.hand) == n + 2


def test_q034_scia_reads_top_of_own_scarti():
    s = _arena()
    tac = _card("t_sciat", type="tactic", cost=0, power=None,
                play={"do": [{"op": "draw", "n": 1, "if": [{"scia": "relic"}]}]})
    rel = _card("t_sciar", type="relic", cost=1, power=None)
    pl = s.p[0]
    pl.discard = [rel]
    pl.hand = [tac]
    n = len(pl.deck)
    s.step(("play", tac, None))
    assert len(pl.deck) == n - 1
    pl.hand = [tac]
    s.step(("play", tac, None))                          # ora in cima c'è la Tattica stessa: niente Scia
    assert len(pl.deck) == n - 1


def test_q034_reanimate_puts_unit_rotated_and_skips_recursion():
    s = _arena()
    u = _card("t_rean_u", cost=3, power=3)
    rec = _card("t_rean_r", cost=4, power=1, abilities=({"trigger": "on_enter", "do": [{"op": "reanimate"}]},))
    tac = _card("t_rean_t", type="tactic", cost=0, power=None, play={"do": [{"op": "reanimate", "sel": {"cost_le": 3}}]})
    s.r = s.r.with_(g2_recupero=True)
    pl = s.p[0]
    pl.discard = [u, rec]
    pl.hand = [tac]
    s.step(("play", tac, None))
    assert [x.cid for x in pl.units] == [u] and not pl.units[0].ready and pl.discard == [rec, tac]


def test_q034_defeat_relic_and_seal_touch_the_opponent():
    s = _arena()
    r1 = _card("t_dr1", type="relic", cost=1, power=None)
    r3 = _card("t_dr3", type="relic", cost=3, power=None)
    tac = _card("t_dr_t", type="tactic", cost=0, power=None, play={"do": [{"op": "defeat_relic", "sel": {"cost_le": 2}}]})
    sea = _card("t_seal", type="tactic", cost=0, power=None, play={"do": [{"op": "seal"}]})
    op = s.p[1]
    op.relics = [r1, r3]
    s.p[0].hand = [tac, sea]
    s.step(("play", tac, None))
    assert op.relics == [r3] and op.discard[-1] == r1
    s.step(("play", sea, None))
    assert r1 not in op.discard and op.deck[0] == r1


def test_q034_modal_tactic_offers_one_action_per_mode():
    s = _arena()
    tac = _card("t_modal", type="tactic", cost=0, power=None,
                play={"modes": [{"do": [{"op": "draw", "n": 1}]}, {"do": [{"op": "seal"}]}]})
    pl = s.p[0]
    pl.hand = [tac]
    acts = [x for x in s.legal_actions() if x[0] == "play" and x[1] == tac]
    assert {x[2] for x in acts} == {("modo", 0, None)}      # Sigilla con gli Scarti avversari vuoti non si gioca a vuoto
    s.p[1].discard = [s.p[1].deck[-1]]
    acts = [x for x in s.legal_actions() if x[0] == "play" and x[1] == tac]
    assert {x[2] for x in acts} == {("modo", 0, None), ("modo", 1, None)}
    n = len(pl.hand)
    s.step(next(x for x in acts if x[2][1] == 0))
    assert len(pl.hand) == n                              # giocata 1, pescata 1


def test_q034_validate_new_keys():
    from sim.v02.validate import _V
    v = _V()
    v.card({"id": "X", "type": "tactic", "cost": 1, "colors": ["R"], "text": "x",
            "play": {"modes": [{"do": [{"op": "seal"}]}, {"do": [{"op": "defeat_relic", "sel": {"cost_le": 2}}]}]}})
    v.card({"id": "Y", "type": "unit", "cost": 1, "colors": ["R"], "power": 1, "text": "x", "spezza": {"do": []}})
    errs = " ".join(map(str, v.errors))
    assert "X" not in errs and "Y" in errs


def test_q034_opposing_inside_a_reaction():
    s = _arena()
    ctx = {"opposer_uid": 7, "react_src": "hand"}
    assert s.cond_ok(1, [{"opposing": True}], ctx)
    assert not s.cond_ok(1, [{"opposing": True}], dict(ctx, opposer_uid=None))


def test_q034_cicatrice_che_para_is_a_choice():
    s = _arena()
    s.r = s.r.with_(reazione_paga="cicatrice")
    rc = _card("t_cpr", type="reaction", cost=1, power=None, react={"do": [{"op": "def_mod", "n": 2}]})
    d = s.p[1]
    d.hand = [rc]
    d.scars = [[c, False, "test"] for c in d.life[:2]]
    d.life = d.life[2:]
    d.guard = 1
    s.step(("attack", "L"))
    while s.phase not in ("risposta", "pugno_def"):
        s.step(s.legal_actions()[0])
    reacts = {x[2] for x in s.legal_actions() if x[2]}
    assert (rc, "hand") in reacts and {r[2] for r in reacts if len(r) > 2} == {sc[0] for sc in d.scars}
    zero = [x for x in s.legal_actions() if x[2] and len(x[2]) > 2 and x[1] == 0]
    assert zero                                              # con la Cicatrice la Reazione costa 0 gemme
    pay = zero[0][2][2]
    s.step(zero[0])
    assert pay in d.discard and pay not in [sc[0] for sc in d.scars]


def test_q034_scar_payer_is_on_top_of_scarti_during_compute():
    s = _arena()
    s.r = s.r.with_(reazione_paga="cicatrice")
    rel = _card("t_pay_rel", type="relic", cost=1, power=None)
    rc = _card("t_pay_r", type="reaction", cost=1, power=None,
               react={"do": [{"op": "def_mod", "n": 2}, {"op": "def_mod", "n": 3, "if": [{"scia": "relic"}]}]})
    d = s.p[1]
    d.hand = [rc]
    d.scars = [[rel, False, "test"]]
    d.guard = 1
    s.step(("attack", "L"))
    while s.phase not in ("risposta", "pugno_def"):
        s.step(s.legal_actions()[0])
    _, db_gems, _ = s.compute(0, 1, (rc, "hand"), None)
    _, db_scar, _ = s.compute(0, 0, (rc, "hand", rel), None)
    assert db_scar == db_gems + 3 and d.scars == [[rel, False, "test"]] and rel not in d.discard


def test_q034_v13_is_v11_plus_table_rules():
    v11, v13 = rules_from("V11"), rules_from("V13")
    diff = {k for k in vars(v11) if getattr(v11, k) != getattr(v13, k)}
    assert diff == {"reazione_paga", "rim_ruota", "ia_valore_reliquia", "no_giocate_a_vuoto", "scia_profondita", "ia_scia",
                    "scintilla_extra_rounds"}
    extra = [r for r in range(1, 16) if r == 1 or r == v13.scintilla_extra_round or r in v13.scintilla_extra_rounds]
    assert extra == [1, 3, 7, 9, 11, 13, 15]                    # Q-034 giro 12: G2 +1 gemma nei round dispari dal 7
    assert v13.marea_round == 0 and not v13.ferita_brace and not v13.cicatrice_paga


def test_q034_no_empty_plays_with_scia_off_and_nothing_to_recover():
    s = _arena()
    s.r = s.r.with_(no_giocate_a_vuoto=True)
    t1 = _card("t_ev_s", type="tactic", cost=0, power=None, play={"do": [{"op": "draw", "n": 1, "if": [{"scia": "relic"}]}]})
    t2 = _card("t_ev_r", type="tactic", cost=0, power=None, play={"do": [{"op": "recover", "sel": {"kind": "unit"}}]})
    pl = s.p[0]
    pl.hand, pl.discard = [t1, t2], []
    assert not [x for x in s.legal_actions() if x[0] == "play"]
    pl.discard = [_card("t_ev_rel", type="relic", cost=1, power=None), _card("t_ev_u", cost=1, power=1)]
    assert {x[1] for x in s.legal_actions() if x[0] == "play"} == {t2}
    pl.discard.reverse()
    assert {x[1] for x in s.legal_actions() if x[0] == "play"} == {t1, t2}


def test_q034_seal_in_a_reaction_is_read_before_the_numbers():
    s = _arena()
    rel = _card("t_sb_rel", type="relic", cost=1, power=None)
    att = _card("t_sb_att", cost=1, power=1, abilities=({"static": "power", "value": 2, "if": [{"attacking": True}, {"scia": "relic"}]},))
    rc = _card("t_sb_r", type="reaction", cost=1, power=None, react={"do": [{"op": "seal"}]})
    a, d = s.p[0], s.p[1]
    s.round = 3
    a.units.append(E.Unit(900, att, ready=True))
    a.discard = [rel]
    d.hand, d.guard = [rc], 1
    s.step(("attack", 900))
    while s.phase not in ("risposta", "pugno_def"):
        s.step(s.legal_actions()[0])
    fa0, _, _ = s.compute(0, 0, None, None)
    fa1, _, _ = s.compute(0, 1, (rc, "hand"), None)
    assert fa0 == fa1 + 2 and a.discard == [rel]


def test_q034_setaccio_once_per_turn_in_early_rounds():
    s = _arena()
    s.r = s.r.with_(setaccio_round=3)
    pl = s.p[0]
    pl.brace = 2
    acts = [x for x in s.legal_actions() if x[0] == "setaccio"]
    assert {x[1] for x in acts} == set(pl.hand)
    n, top = len(pl.hand), acts[0][1]
    s.step(acts[0])
    assert pl.brace == 1 and len(pl.hand) == n and pl.discard[-1] == top
    assert not [x for x in s.legal_actions() if x[0] == "setaccio"]
    s.round = 4
    s.setacciato = False
    assert not [x for x in s.legal_actions() if x[0] == "setaccio"]


def test_q034_per_ogni_counts_own_scarti_with_a_cap():
    s = _arena()
    u = _card("t_po", cost=3, power=2, abilities=({"static": "power", "value": {"discard": "unit", "max": 3}},))
    pl = s.p[0]
    pl.units = [E.Unit(700, u, ready=True)]
    pl.discard = []
    assert s.unit_power(0, pl.units[0]) == 2
    pl.discard = [u, u, _card("t_po_t", type="tactic", cost=0, power=None, play={"do": []})]
    assert s.unit_power(0, pl.units[0]) == 4
    pl.discard += [u, u, u]
    assert s.unit_power(0, pl.units[0]) == 5


def test_q034_congedo_makes_room_on_a_full_board():
    s = _arena()
    s.r = s.r.with_(congedo=True)
    pl = s.p[0]
    small, big = _card("t_cg_s", cost=1, power=1), _card("t_cg_b", cost=2, power=3)
    pl.units = [E.Unit(800 + i, small, ready=True) for i in range(s.r.max_units)]
    pl.hand, pl.brace = [big], 2
    acts = [x for x in s.legal_actions() if x[0] == "play"]
    assert acts and all(len(x) > 4 and x[4][0] == "congedo" for x in acts)
    s.step(acts[0])
    assert len(pl.units) == s.r.max_units and pl.discard[-1] == small and pl.units[-1].cid == big
    s.r = s.r.with_(congedo=False)
    pl.hand, pl.brace = [big], 2
    assert not [x for x in s.legal_actions() if x[0] == "play"]


def test_q034_scia_profondita_reads_the_top_two():
    s = _arena()
    rel = _card("t_sp_rel", type="relic", cost=1, power=None)
    un = _card("t_sp_u", cost=1, power=1)
    s.p[0].discard = [rel, un]
    assert not s.cond_ok(0, [{"scia": "relic"}], {})
    s.r = s.r.with_(scia_profondita=2)
    assert s.cond_ok(0, [{"scia": "relic"}], {})
    s.p[0].discard = [rel, un, un]
    assert not s.cond_ok(0, [{"scia": "relic"}], {})


def test_q034_scia_profondita_reazione_only_for_reactions():
    s = _arena()
    rea = _card("t_spr_rea", type="reaction", cost=1, power=None)
    rel = _card("t_spr_rel", type="relic", cost=1, power=None)
    un = _card("t_spr_u", cost=1, power=1)
    s.r = s.r.with_(scia_profondita=2)
    s.p[0].discard = [rea, un, un]
    assert not s.cond_ok(0, [{"scia": "reaction"}], {})
    s.r = s.r.with_(scia_profondita=2, scia_profondita_reazione=3)
    assert s.cond_ok(0, [{"scia": "reaction"}], {})
    s.p[0].discard = [rel, un, un]
    assert not s.cond_ok(0, [{"scia": "relic"}], {})


def test_q034_brace_base_adds_to_round():
    s = _game(rules=B0.with_(brace_base=1))
    assert s.round == 1 and s.p[0].brace == 2
    s.step(("end",))
    assert s.p[1].brace == 2 + B0.scintilla_g2_gems


# ---------------------------------------------------------------- Q-035 rifondazione per le combo
def _q35(seed=0, **rules):
    s = _arena(seed)
    s.r = s.r.with_(**rules)
    return s


def test_q035_entra_pronta_cannot_attack_that_turn():
    s = _q35(entra_pronta=True)
    u = _card("t35_u", cost=0, power=2)
    s.p[0].hand.append(u)
    s.step(("play", u, None))
    nu = s.p[0].units[-1]
    assert nu.ready and nu.nuova
    assert ("attack", nu.uid) not in s.legal_actions()
    s.step(("end",))
    assert not nu.nuova


def test_q035_fianco_lends_power_and_rotates_helper():
    s = _q35(fianco=True)
    att = _card("t35_att", cost=0, power=2)
    hlp = _card("t35_hlp", cost=0, power=1, fianco={"power": 1, "do": [{"op": "draw", "n": 1}]})
    from sim.v02.engine import Unit
    s.p[0].units += [Unit(90, att, True), Unit(91, hlp, True)]
    hand = len(s.p[0].hand)
    s.step(("attack", 90))
    assert s.phase == "fianco_att" and ("fianco", 91) in s.legal_actions()
    s.step(("fianco", 91))
    assert not s.unit(0, 91).ready and s.combat.att_mod == 1 and len(s.p[0].hand) == hand + 1
    assert s.phase in ("oppose", "pugno_att")


def test_q035_defender_fianco_after_attacker():
    s = _q35(fianco=True)
    att = _card("t35_att2", cost=0, power=2)
    dh = _card("t35_dh", cost=0, power=1, fianco={"power": 1})
    from sim.v02.engine import Unit
    s.p[0].units.append(Unit(90, att, True))
    s.p[1].units.append(Unit(92, dh, True))
    s.step(("attack", 90))
    assert s.phase == "fianco_def" and s.decider() == 1
    s.step(("fianco", 92))
    assert s.combat.def_mod == 1 and s.phase == "pugno_att"     # l'Unità ruotata non può più opporsi


def test_q035_risonanza_once_per_turn():
    s = _q35()
    eng = _card("t35_eng", cost=0, power=1, abilities=({"trigger": "on_own_play", "tipo": "tactic", "do": [{"op": "draw", "n": 1}]},))
    t1 = _card("t35_t1", type="tactic", cost=0, power=None, play={"do": []})
    from sim.v02.engine import Unit
    s.p[0].units.append(Unit(93, eng, True))
    s.p[0].hand += [t1, t1]
    n = len(s.p[0].hand)
    s._play(0, t1, None)
    assert len(s.p[0].hand) == n           # -1 giocata +1 pescata
    s._play(0, t1, None)
    assert len(s.p[0].hand) == n - 1       # la seconda non risuona


def test_q035_cenere_and_no_g1_round1():
    s = _q35(bruciare=True, attizzare_no_g1_r1=True)
    s.round = 1
    c2 = _card("t35_c2", cost=1, power=1)
    assert not s.can_burn(0, E.CARDS[c2])
    s.round = 3
    s.p[0].brace = 0
    ce = _card("t35_ce", type="tactic", cost=3, power=None, play={"do": []}, cenere={"do": [{"op": "draw", "n": 1}]})
    s.p[0].hand += [c2, ce]
    n = len(s.p[0].hand)
    s.step(("play", c2, None, None, "brucia"))
    s.step(("brucia", ce))
    assert ce in s.p[0].discard and len(s.p[0].hand) == n - 2 + 1


def test_q035_attizza_senza_giocata():
    """Giro 5: una Reazione va negli Scarti senza giocare altro, la Cenere si risolve, conta come l'Attizzare del turno."""
    re_ = _card("t35_as", type="reaction", cost=1, power=None, react={"do": []},
                cenere={"do": [{"op": "draw", "n": 1}]})
    c2 = _card("t35_as2", cost=1, power=1)
    s = _q35(bruciare=True, attizzare_no_g1_r1=True, passaggio_unico=True)
    s.p[0].hand += [re_, c2]
    assert not any(x[0] == "attizza" for x in s.legal_actions())       # leva spenta: niente
    s = _q35(bruciare=True, attizzare_no_g1_r1=True, passaggio_unico=True, attizza_senza_giocata=True)
    s.p[0].hand += [re_, c2]
    s.p[0].brace = 0
    s.round = 1
    assert not any(x[0] == "attizza" for x in s.legal_actions())       # G1 non Attizza nel round 1
    s.round = 3
    assert ("attizza", re_) in s.legal_actions()
    assert ("attizza", c2) not in s.legal_actions()                    # solo Reazioni
    n = len(s.p[0].hand)
    s.step(("attizza", re_))
    assert re_ in s.p[0].discard and re_ in s.passati and len(s.p[0].hand) == n          # -1 la Reazione, +1 la Cenere
    assert s.stats["cenere"][0].get(re_) == 1 and s.stats["attizza_sola"][0] == 1
    s.p[0].hand.append(re_)
    s.p[0].brace = 1
    acts = s.legal_actions()
    assert not any(x[0] == "attizza" for x in acts)                    # una volta per turno
    assert not any(len(x) > 4 and x[4] == "brucia" for x in acts)      # e l'Attizzare del turno è usato


def test_q035_giro5_conditions():
    """stirpe_turno (un'altra Unità della razza entrata nel turno), units_le_opp, played_cost_ge (Risonanza)."""
    s = _q35()
    g1 = _card("t35_g1", cost=1, power=1, race="Goblin",
               abilities=({"trigger": "on_enter", "if": [{"stirpe_turno": True}], "do": [{"op": "draw", "n": 1}]},))
    s.p[0].units.append(Unit(97, g1, True))                 # in campo da prima: non è entrato in questo turno
    s.p[0].hand += [g1, g1]
    n = len(s.p[0].hand)
    s._play(0, g1, None)
    assert len(s.p[0].hand) == n - 1                         # il primo Goblin del turno non pesca
    s._play(0, g1, None)
    assert len(s.p[0].hand) == n - 1                         # il secondo sì (-1 +1)
    assert s.cond_ok(0, [{"units_le_opp": True}], {}) is (len(s.p[0].units) <= len(s.p[1].units))
    s.p[1].units.extend(Unit(200 + i, g1, True) for i in range(4))
    assert s.cond_ok(0, [{"units_le_opp": True}], {})
    assert s.cond_ok(0, [{"played_cost_ge": 2}], {"played_cost": 2})
    assert not s.cond_ok(0, [{"played_cost_ge": 2}], {"played_cost": 1})


def test_q035_stirpe_condition():
    s = _q35()
    a1 = _card("t35_r1", race="Goblin")
    a2 = _card("t35_r2", race="Goblin")
    from sim.v02.engine import Unit
    s.p[0].units.append(Unit(94, a1, True))
    assert not s.cond_ok(0, [{"stirpe": True}], {"self": 94})
    s.p[0].units.append(Unit(95, a2, True))
    assert s.cond_ok(0, [{"stirpe": True}], {"self": 94})


def test_q035_giro8_stirpe_metric():
    """Metrica Stirpe (solo lettura): ogni trigger con Stirpe che scatta conta una volta per carta, accesa o spenta;
    uso.stirpe_table la somma per razza e per carta."""
    from sim.v02 import uso
    s = _q35()
    e = _card("t35_e8", cost=0, power=1, race="Elfi",
              abilities=({"trigger": "on_enter", "if": [{"stirpe": True}], "do": [{"op": "draw", "n": 1}]},
                         {"trigger": "on_enter", "if": [{"stirpe": False}], "do": []}))
    s.p[0].hand += [e, e]
    s._play(0, e, None)                                      # da solo: spenta
    s._play(0, e, None)                                      # con un altro Elfo: accesa
    assert s.stats["stirpe"][0] == {"Elfi|t35_e8|spenta": 1, "Elfi|t35_e8|accesa": 1}
    races, cards = uso.stirpe_table([{"stats": s.stats}])
    assert races["Elfi"]["pct"] == 50.0 and cards["t35_e8"]["accesa"] == 1


def test_q035_v14_preset():
    v13, v14 = rules_from("V13"), rules_from("V14")
    assert v14.fianco and v14.entra_pronta and v14.bruciare and v14.attizzare_no_g1_r1 and v14.reazione_paga == "cicatrice"
    assert v14.scintilla_extra_rounds == () and v13.scintilla_extra_rounds   # Q-035 giro 9


def test_q035_raddrizza_once_per_turn_and_passaggio_unico():
    s = _q35(raddrizza_una_volta=True, passaggio_unico=True, bruciare=True)
    from sim.v02.engine import Unit
    u = _card("t35_rd", cost=0, power=1)
    s.p[0].units.append(Unit(96, u, False))
    op = [{"op": "raddrizza", "target": "self"}]
    s.run_ops(0, op, {"self": 96})
    assert s.unit(0, 96).ready
    s.unit(0, 96).ready = False
    s.run_ops(0, op, {"self": 96})
    assert not s.unit(0, 96).ready
    t = _card("t35_pu", type="tactic", cost=1, power=None, play={"do": []})
    s.p[0].discard.append(t)
    s.passati.append(t)
    assert s.recover_choice(0, {"kind": "tactic"}) is None
    s.passati.clear()
    assert s.recover_choice(0, {"kind": "tactic"}) == t


def test_la_risonanza_gia_scattata_si_vede_nell_app():
    """La vista legge le chiavi di s.risonati del motore: se cambiano forma, il segno in campo mentirebbe."""
    from app import core
    from sim.v02.engine import Unit
    s = _q35()
    eco = _card("tapp_eco", cost=0, power=1, abilities=({"trigger": "on_own_play", "tipo": "tactic", "do": [{"op": "draw", "n": 1}]},))
    rel = _card("tapp_rel", type="relic", cost=0, abilities=({"trigger": "on_own_play", "tipo": "tactic", "do": [{"op": "draw", "n": 1}]},))
    tat = _card("tapp_tat", type="tactic", cost=0, play={"do": []})
    s.p[0].units.append(Unit(90, eco, True))
    s.p[0].relics.append(rel)
    s.p[0].hand.append(tat)
    vista = lambda: core.vista_giocatore(s, 0, True)
    assert not vista()["unita"][-1]["risonata"] and vista()["reliquie_risonate"] == []
    s._play(0, tat, None)
    assert vista()["unita"][-1]["risonata"] and vista()["reliquie_risonate"] == [rel]


def test_il_congedo_nell_app_chiede_quale_unita_lascia_il_posto():
    from app import core
    from sim.v02.engine import Unit
    s = _q35(congedo=True, entra_pronta=True)
    u = _card("tapp_cg", cost=0, power=2)
    s.p[0].units[:] = [Unit(90 + k, u, True) for k in range(s.r.max_units)]
    s.p[0].hand.append(u)
    voci = [core.etichetta(s, 0, a) for a in s.legal_actions() if a[:2] == ("play", u)]
    assert [v["bersaglio"] for v in voci] == [{"lato": "io", "uid": 90 + k} for k in range(s.r.max_units)]
    s.log = []
    s.step(next(a for a in s.legal_actions() if a[:2] == ("play", u)))
    assert any(e["t"] == "congeda" for e in core.eventi(s.log, 0, 0))


def test_q035_giro6_fresca_e_raddrizza():
    """Fresca: un'Unità entrata non si oppone fino al prossimo turno del proprietario; raddrizza solo nel tuo turno."""
    u1 = _card("t36_f", cost=1, power=1)
    s = _q35(entra_pronta=True, fresca=True, raddrizza_solo_tuo_turno=True)
    s.p[0].hand.append(u1)
    s.p[0].brace = 3
    s.step(next(x for x in s.legal_actions() if x[0] == "play" and x[1] == u1))
    uid = s.p[0].units[-1].uid
    assert (0, uid) in s.fresche
    s.active = 1
    assert uid not in s.opposer_options()                               # nel turno avversario non si oppone
    s.p[0].units[-1].ready = False
    s.run_ops(0, [{"op": "raddrizza", "target": "self"}], {"self": uid})
    assert not s.p[0].units[-1].ready                                    # raddrizza fuori dal tuo turno: niente
    s.fresche = {f for f in s.fresche if f[0] != 0}                      # come all'inizio del tuo turno
    s.p[0].units[-1].ready = True
    assert uid in s.opposer_options()


def test_q035_giro7_raddrizza_bersagli():
    """Con raddrizza_una_volta un'Unità già raddrizzata nel turno non è più bersaglio di raddrizza."""
    s = _q35(raddrizza_una_volta=True)
    u = _card("t37_r", cost=1, power=1)
    s.p[0].hand.append(u)
    s.p[0].brace = 3
    s.step(next(x for x in s.legal_actions() if x[0] == "play" and x[1] == u))
    uid = s.p[0].units[-1].uid
    s.p[0].units[-1].ready = False
    sel, ops = {"side": "own", "ready": False}, [{"op": "raddrizza"}]
    assert uid in s._targets(0, sel, ops)
    s.raddrizzate.add((0, uid))
    assert uid not in s._targets(0, sel, ops)
    assert uid in s._targets(0, sel, [{"op": "defeat"}])               # gli altri effetti non cambiano



def test_q035_valida_stanca_nel_turno_avversario():
    """valida rifiuta Stanca nei trigger che scattano nel turno avversario (Risonanza Reazione compresa)."""
    import copy, json
    from sim.v02.validate import validate
    raw = json.load(open(os.path.join(os.path.dirname(__file__), "..", "app", "dati", "set_v1.4.json")))
    assert not validate(copy.deepcopy(raw))
    c = next(c for c in raw["cards"] if c["id"] == "Q35-BLU-01")
    c["abilities"][1]["target"] = {"side": "opp", "ready": True, "cost_le": 2}
    c["abilities"][1]["do"] = [{"op": "stanca", "target": "chosen"}]
    assert any("Q-016" in e for e in validate(raw))


def test_q035_giro13_fianco_con_stirpe_sulla_singola_op():
    """Cacciatrice Elfica (giro 13): il Fianco sconfigge una Ruotata ≤1 solo con un'altra Elfa in campo."""
    from sim.v02.engine import Unit
    fz = {"power": 1, "target": {"side": "opp", "ready": False, "power_le": 1},
          "do": [{"op": "defeat", "target": "chosen", "if": [{"stirpe": True}]}]}
    for con_elfa in (False, True):
        s = _q35(fianco=True)
        att = _card("t35g13_att", cost=0, power=2)
        cac = _card("t35g13_cac", cost=0, power=2, race="Elfi", fianco=fz)
        elf = _card("t35g13_elf", cost=0, power=1, race="Elfi" if con_elfa else "Goblin")
        opp = _card("t35g13_opp", cost=0, power=1)
        s.p[0].units += [Unit(90, att, True), Unit(91, cac, True), Unit(92, elf, False)]
        s.p[1].units += [Unit(95, opp, False)]
        s.step(("attack", 90))
        acts = [a for a in s.legal_actions() if a[0] == "fianco" and a[1] == 91]
        assert acts
        s.step(acts[0] if len(acts) == 1 else [a for a in acts if 95 in a][0])
        assert (s.unit(1, 95) is None) == con_elfa


def test_q035_giro15_reliquia_azione_una_volta_per_turno():
    """Reliquie con ⟳ (giro 15, spenta di default): si usano una volta per turno pagando Brace."""
    rel = _card("t35g15_rel", type="relic", cost=0, power=None,
                abilities=({"activated": True, "cost": 1, "do": [{"op": "draw", "n": 1}]},))
    s = _q35()
    s.p[0].relics.append(rel)
    s.p[0].brace = 3
    assert not any(a[0] == "ability" and a[1] == "R:" + rel for a in s.legal_actions())
    s = _q35(reliquia_azione=True)
    s.p[0].relics.append(rel)
    s.p[0].brace = 3
    hand = len(s.p[0].hand)
    act = [a for a in s.legal_actions() if a[0] == "ability" and a[1] == "R:" + rel][0]
    s.step(act)
    assert len(s.p[0].hand) == hand + 1 and s.p[0].brace == 2
    assert not any(a[0] == "ability" and a[1] == "R:" + rel for a in s.legal_actions())
    assert s.clone().reliquie_usate == {rel}


def test_q035_giro15_ricarica_a_mano_corta():
    """Ricarica a mano corta (giro 15, spenta di default): con mano ≤ soglia si pesca 1 in più a inizio turno."""
    for ric, extra in ((0, 0), (1, 1)):
        s = _q35(ricarica_mano=ric)
        a = s.active
        s.p[a].hand = s.p[a].hand[:1]
        s.begin_turn()
        assert len(s.p[a].hand) == 2 + extra
        s = _q35(ricarica_mano=ric)
        a = s.active
        s.p[a].hand = s.p[a].hand[:2]
        s.begin_turn()
        assert len(s.p[a].hand) == 3


def test_q035_giro16_ingresso_a_scelta():
    """Unità con play.modes (giro 16): entra con uno dei modi, scelto da chi la gioca; senza modi utili entra senza effetto."""
    u = _card("t35g16_u", cost=0, power=2,
              play={"modes": [{"target": {"side": "opp", "ready": True, "cost_le": 5}, "do": [{"op": "stanca", "target": "chosen"}]},
                              {"do": [{"op": "draw", "n": 1, "if": [{"deck_nonempty": True}]}]}]})
    s = _q35()
    a = s.active
    s.p[a].hand.append(u)
    plays = [x for x in s.legal_actions() if x[0] == "play" and x[1] == u]
    assert plays and all(isinstance(x[2], tuple) and x[2][0] == "modo" for x in plays)
    assert {x[2][1] for x in plays} == ({0, 1} if s.p[1 - a].units else {1})
    hand = len(s.p[a].hand)
    s.step([x for x in plays if x[2][1] == 1][0])
    assert len(s.p[a].hand) == hand          # giocata la carta (-1), pescata una (+1)
    assert any(x.cid == u for x in s.p[a].units)


def test_q035_giro19_eco_rigioca_la_tattica_in_cima_agli_scarti():
    """Eco (giro 19, spenta di default): una volta per turno la Tattica in cima agli Scarti si rigioca pagando
    eco_costo in più; poi va in fondo al mazzo."""
    t = _card("t35g19_t", type="tactic", cost=1, power=None, play={"do": [{"op": "draw", "n": 1}]})
    s = _q35()
    a = s.active
    s.p[a].discard.append(t)
    s.p[a].brace = 5
    assert not any(x[0] == "eco" for x in s.legal_actions())
    s = _q35(eco_costo=2)
    a = s.active
    s.p[a].discard.append(t)
    s.p[a].brace = 5
    eco = [x for x in s.legal_actions() if x[0] == "eco"]
    assert eco and eco[0][1] == t
    hand = len(s.p[a].hand)
    s.step(eco[0])
    assert s.p[a].brace == 2 and s.p[a].deck[0] == t and t not in s.p[a].discard
    assert len(s.p[a].hand) == hand + 1
    assert not any(x[0] == "eco" for x in s.legal_actions())
    assert s.clone().eco_usato


def test_q035_giro20_eco_su_unita_con_ingresso_a_scelta():
    """Un'Unità con Eco e Ingresso a scelta giocata dagli Scarti fa scegliere il modo come dalla mano."""
    u = _card("t35g20_u", cost=1, power=2, keywords=("eco",),
              play={"modes": [{"target": {"side": "opp", "ready": True, "cost_le": 5}, "do": [{"op": "stanca", "target": "chosen"}]},
                              {"do": [{"op": "draw", "n": 1, "if": [{"deck_nonempty": True}]}]}]})
    s = _q35(eco_costo=1, eco_profondita=0, eco_solo_parola=True, eco_tipi=("tactic", "relic", "unit"))
    a = s.active
    s.p[a].discard.append(u)
    s.p[a].brace = 5
    eco = [x for x in s.legal_actions() if x[0] == "eco" and x[1] == u]
    assert eco and all(isinstance(x[2], tuple) and x[2][0] == "modo" for x in eco)
    hand = len(s.p[a].hand)
    s.step([x for x in eco if x[2][1] == 1][0])
    assert len(s.p[a].hand) == hand + 1 and any(x.cid == u for x in s.p[a].units)


def test_q035_giro23_potenziare_risolve_anche_la_cenere():
    """Potenziare (giro 23, spento di default): una volta per turno una carta con Cenere si gioca pagando
    potenzia_extra gemme in più, e dopo il suo effetto si risolve anche la sua Cenere."""
    t = _card("t35g23_t", type="tactic", cost=1, power=None, play={"do": [{"op": "draw", "n": 1}]},
              cenere={"do": [{"op": "draw", "n": 1}]})
    s = _q35()
    a = s.active
    s.p[a].hand.append(t)
    s.p[a].brace = 5
    assert not any("potenzia" in x[3:] for x in s.legal_actions())
    s = _q35(potenzia_extra=2)
    a = s.active
    s.p[a].hand.append(t)
    s.p[a].brace = 5
    pot = [x for x in s.legal_actions() if x[0] == "play" and x[1] == t and "potenzia" in x[3:]]
    assert pot
    hand = len(s.p[a].hand)
    s.step(pot[0])
    assert s.p[a].brace == 2 and len(s.p[a].hand) == hand + 1     # -1 giocata, +1 effetto, +1 Cenere
    assert s.clone().potenziato
    s.p[a].hand.append(t)
    assert not any("potenzia" in x[3:] for x in s.legal_actions())


def test_q035_giro27_richiamo_seconda_carta_costa_uno_in_meno():
    """Richiamo (giro 27, spento di default): una volta per turno, dalla seconda carta giocata nel turno, 1 gemma in meno."""
    u1 = _card("t35g27_a", cost=1, power=1)
    u2 = _card("t35g27_b", cost=2, power=2)
    s = _q35(richiamo="seconda")
    a = s.active
    s.p[a].units.clear()
    s.p[a].hand += [u1, u2]
    s.p[a].brace = 2
    s.step([x for x in s.legal_actions() if x[0] == "play" and x[1] == u1 and len(x) <= 4][0])
    assert s.p[a].brace == 1
    assert any(x[0] == "play" and x[1] == u2 for x in s.legal_actions())
    s.step([x for x in s.legal_actions() if x[0] == "play" and x[1] == u2 and len(x) <= 4][0])
    assert s.p[a].brace == 0 and s.richiamo_usato and s.clone().giocate_turno == 2


def test_q035_giro27_richiamo_razza():
    u1 = _card("t35g27_c", cost=1, power=1, race="Nani")
    u2 = _card("t35g27_d", cost=2, power=2, race="Nani")
    s = _q35(richiamo="razza")
    a = s.active
    s.p[a].hand += [u1, u2]
    s.p[a].brace = 2
    assert not s.richiamo_ok(a, E.CARDS[u2])
    s.step([x for x in s.legal_actions() if x[0] == "play" and x[1] == u1 and len(x) <= 4][0])
    assert s.richiamo_ok(a, E.CARDS[u2])


def test_q035_giro36_richiamo_che_pesca():
    u1 = _card("t35g36_a", cost=1, power=1, race="Nani")
    u2 = _card("t35g36_b", cost=2, power=2, race="Nani")
    for sconto, brace_dopo in ((1, 1), (0, 0)):
        s = _q35(richiamo="razza", richiamo_pesca=1, richiamo_sconto=sconto)
        a = s.active
        s.p[a].hand += [u1, u2]
        s.p[a].brace = 3
        gioca = lambda c: s.step([x for x in s.legal_actions() if x[0] == "play" and x[1] == c and len(x) <= 4][0])
        gioca(u1)
        mano, mazzo = len(s.p[a].hand), len(s.p[a].deck)
        gioca(u2)
        assert len(s.p[a].hand) == mano and len(s.p[a].deck) == mazzo - 1   # giocata la seconda Nana, pescata una carta
        assert s.p[a].brace == brace_dopo


def test_q035_giro37_richiamo_pesca_solo_con_la_mano_corta():
    u1 = _card("t35g37_a", cost=1, power=1, race="Nani")
    u2 = _card("t35g37_b", cost=2, power=2, race="Nani")
    for extra, pesca in ((0, 1), (5, 0)):
        s = _q35(richiamo="razza", richiamo_pesca=1, richiamo_pesca_mano=3)
        a = s.active
        s.p[a].hand = [u1, u2] + s.p[a].deck[:extra]
        s.p[a].brace = 3
        gioca = lambda c: s.step([x for x in s.legal_actions() if x[0] == "play" and x[1] == c and len(x) <= 4][0])
        gioca(u1)
        mazzo = len(s.p[a].deck)
        gioca(u2)
        assert len(s.p[a].deck) == mazzo - pesca


def test_q035_giro37_mazzo_vuoto_innocuo():
    s = _q35(mazzo_vuoto_innocuo=True)
    a = s.active
    s.p[a].deck = []
    vite, mano = len(s.p[a].life), len(s.p[a].hand)
    s.draw(a, 2)
    assert len(s.p[a].life) == vite and len(s.p[a].hand) == mano


def test_q035_giro28_richiamo_intreccio_dopo_una_tattica():
    u1 = _card("t35g28_a", cost=1, power=1, race="Nani")
    u2 = _card("t35g28_b", cost=2, power=2, race="Nani")
    t = _card("t35g28_t", type="tactic", cost=0, power=None, play={"do": [{"op": "draw", "n": 1}]})
    s = _q35(richiamo="intreccio")
    a = s.active
    s.p[a].hand += [u1, u2, t]
    s.p[a].brace = 3
    s.step([x for x in s.legal_actions() if x[0] == "play" and x[1] == u1 and len(x) <= 4][0])
    assert not s.richiamo_ok(a, E.CARDS[u2])
    s.step([x for x in s.legal_actions() if x[0] == "play" and x[1] == t][0])
    assert s.richiamo_ok(a, E.CARDS[u2]) and s.clone().tipi_turno >= {"tactic"}


def test_q035_giro29_intesa_modo_che_si_apre_con_la_razza():
    u = _card("t35g29_u", cost=1, power=1, race="Nani")
    t = _card("t35g29_t", type="tactic", cost=0, power=None, play={"modes": [
        {"do": [{"op": "draw", "n": 1}]}, {"do": [{"op": "draw", "n": 2}]},
        {"if": [{"has_race": "Nani"}], "do": [{"op": "draw", "n": 3}]}]})
    s = _q35()
    a = s.active
    s.p[a].hand += [u, t]
    s.p[a].brace = 3
    modi = lambda: {x[2][1] for x in s.legal_actions() if x[0] == "play" and x[1] == t and isinstance(x[2], tuple)}
    assert modi() == {0, 1}
    s.step([x for x in s.legal_actions() if x[0] == "play" and x[1] == u and len(x) <= 4][0])
    assert modi() == {0, 1, 2}


def test_q035_giro31_eco_extra_zero_rigioca_al_costo_stampato():
    assert _q35(eco_costo=1).eco_extra() == 1
    assert _q35(eco_costo=1, eco_extra=0).eco_extra() == 0
