"""Checks of the online app (app/): rooms, deck building, draft and full games through the API."""
import itertools
import json
import random
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tempfile
os.environ.setdefault("CICATRICI_DIARIO", os.path.join(tempfile.mkdtemp(), "partite.jsonl"))   # il diario dei test non va in app/
import pytest

from app import core, server
from sim.v02 import decks, engine as E


def _api(path, body=None, method="POST"):
    code, out = server.api(method, path, {}, body or {})
    assert code == 200, (path, out)
    return out


def _play_out(code, tokens, limit=3000):
    """Both humans pick the first legal action until the game ends."""
    for _ in range(limit):
        views = [_api("/api/stato", {"codice": code, "token": t}, "GET") for t in tokens]
        p = [v["partita"] for v in views]
        if "fine" in p[0]:
            return p
        for t, v in zip(tokens, p):
            if "mulligan" in v:
                if not v["mulligan"]["fatto"]:
                    _api("/api/mulligan", {"codice": code, "token": t, "carte": v["mulligan"]["mano"][:2]})
                continue
            if v.get("bersaglio"):
                if v["bersaglio"]["tuo"]:
                    _api("/api/bersaglio", {"codice": code, "token": t, "versione": v["versione"],
                                            "uid": v["bersaglio"]["cands"][-1]["uid"]})
                    break
                continue
            if v["tocca_a_te"]:
                acts = v["azioni"]
                pick = next((a for a in acts if a["gruppo"] != "turno"), acts[0])
                _api("/api/azione", {"codice": code, "token": t, "versione": v["versione"], "indice": pick["i"]})
                break
    raise AssertionError("partita non finita")


def test_catalogo_and_reference_decks_are_legal():
    cat = _api("/api/catalogo", method="GET")
    lim = decks.limits(core.dati().rules)
    assert cat["costruzione"]["carte"] == lim["deck_size"] and cat["costruzione"]["copie"] == lim["max_copies"]
    assert len(cat["leader"]) >= 2 and len(cat["carte"]) >= 40 and cat["mazzi"]
    for m in cat["mazzi"]:
        assert not core.dati().problemi(m["leader"], m["carte"])


def test_constructed_room_two_humans():
    cat = core.dati().catalogo()
    a = _api("/api/stanza", {"nome": "A", "modalita": "costruito"})
    b = _api("/api/entra", {"nome": "B", "codice": a["codice"]})
    m = cat["mazzi"][0]
    bad = dict(m["carte"]); bad[next(iter(bad))] += 5
    code, out = server.api("POST", "/api/mazzo", {}, {**a, "leader": m["leader"], "carte": bad})
    assert code == 400 and "illegale" in out["errore"]
    _api("/api/mazzo", {**a, "leader": m["leader"], "carte": m["carte"]})
    v = _api("/api/mazzo", {**b, "leader": cat["mazzi"][1]["leader"], "carte": cat["mazzi"][1]["carte"]})
    assert v["fase"] == "partita" and len(v["partita"]["mulligan"]["mano"]) == 5
    code, out = server.api("POST", "/api/mulligan", {}, {**a, "carte": ["XXX-999"]})
    assert code == 400
    _api("/api/mulligan", {**a, "carte": _api("/api/stato", a, "GET")["partita"]["mulligan"]["mano"][:3]})
    v = _api("/api/mulligan", {**b, "carte": []})
    # hidden information: no opponent hand, no Life cards
    assert "mano" in v["partita"]["io"] and "mano" not in v["partita"]["avversario"]
    p = _play_out(a["codice"], [a["token"], b["token"]])
    assert p[0]["fine"]["hai_vinto"] != p[1]["fine"]["hai_vinto"]
    assert _api("/api/rivincita", a)["giocatori"][0]["rivincita"]        # serve il sì di tutti e due
    v = _api("/api/rivincita", b)
    assert v["fase"] == "preparazione"


def test_v027_limits_two_copies_and_rarity():
    D = core.dati()
    assert D.limiti["max_copies"] == 2 and D.limiti["max_copies_rarity"].get("L") == 1
    rif = [m for m in D.riferimento if m["nome"].startswith("rif_")]          # più eventuali liste mix_ legali
    assert len(rif) == 6 and all(max(m["carte"].values()) <= 2 for m in D.riferimento)
    m = D.riferimento[0]
    tre = dict(m["carte"]); cid = next(iter(tre)); tre[cid] = 3
    tre[next(c for c in tre if c != cid)] -= 1
    a = _api("/api/stanza", {"nome": "A", "modalita": "costruito"})
    code, out = server.api("POST", "/api/mazzo", {}, {**a, "leader": m["leader"], "carte": tre})
    assert code == 400 and "massimo 2" in out["errore"]
    # una Leggendaria vale 1 copia, anche nel draft
    D.info[cid] = (D.info[cid][0], "L")
    try:
        assert D.copie_max(cid) == 1
    finally:
        D.info[cid] = (D.info[cid][0], D.rarity.get(cid))


def test_draft_respects_leader_colours_and_copies():
    a = _api("/api/stanza", {"nome": "A", "modalita": "draft", "contro_ia": True})
    v = _api("/api/stato", a, "GET")
    assert len(v["draft"]["leader_offerta"]) == 3
    v = _api("/api/draft/leader", {**a, "leader": v["draft"]["leader_offerta"][0]})
    leader = v["draft"]["leader"]
    while v["fase"] == "preparazione":
        offer = v["draft"]["offerta"]
        assert 1 <= len(offer) <= 3 and all(core.legale_per(leader, c) for c in offer)
        v = _api("/api/draft/scelta", {**a, "carta": offer[0]})
    st = server.REG.get(a["codice"])
    me = st.posti[0]
    assert not core.dati().problemi(me.leader, me.carte)
    assert max(me.carte.values()) <= core.dati().limiti["max_copies"]
    assert "partita" in v and v["giocatori"][1]["ia"]


def test_wrong_turn_and_stale_version_are_rejected():
    a = _api("/api/stanza", {"nome": "A", "modalita": "costruito", "contro_ia": True})
    m = core.dati().catalogo()["mazzi"][0]
    _api("/api/mazzo", {**a, "leader": m["leader"], "carte": m["carte"]})
    v = _api("/api/mulligan", {**a, "carte": []})["partita"]
    code, _ = server.api("POST", "/api/azione", {}, {**a, "versione": v["versione"] + 1, "indice": 0})
    assert code == 400


def test_mulligan_puts_cards_at_the_bottom_and_redraws():
    a = _api("/api/stanza", {"nome": "A", "modalita": "costruito", "contro_ia": True})
    m = core.dati().catalogo()["mazzi"][0]
    mano = _api("/api/mazzo", {**a, "leader": m["leader"], "carte": m["carte"]})["partita"]["mulligan"]["mano"]
    _api("/api/mulligan", {**a, "carte": mano[:3]})
    st = server.REG.get(a["codice"])
    s, q = st.partita["s"], st.q_di(0)
    assert s.p[q].deck[:3] == list(reversed(mano[:3]))         # in fondo al mazzo
    assert all(c in s.p[q].hand for c in mano[3:])


def test_trigger_targets_are_asked_and_applied():
    """Players answer every trigger with several targets; the chosen Unit is the one affected."""
    import random
    rng = random.Random(7)
    asked = pagate = 0
    for g in range(120):
        a = _api("/api/stanza", {"nome": "A", "modalita": "costruito", "contro_ia": True})
        mz = core.dati().catalogo()["mazzi"]
        m = mz[g % len(mz)]
        _api("/api/mazzo", {**a, "leader": m["leader"], "carte": m["carte"]})
        _api("/api/mulligan", {**a, "carte": []})
        st = server.REG.get(a["codice"])
        for _ in range(3000):
            v = _api("/api/stato", a, "GET")["partita"]
            if "fine" in v:
                break
            if v.get("bersaglio"):
                d = st.partita["attesa"]["domanda"]
                alt = next(u for u in d["cands"] if u != d["default"])
                if d["tipo"] == "cicatrice":               # 1.2, §9.9: la Cicatrice che paga la sceglie il giocatore
                    n0 = len(st.partita["s"].log)
                    _api("/api/bersaglio", {**a, "versione": v["versione"], "uid": alt})
                    if not st.partita["attesa"]:          # può seguire un'altra domanda, per la carta giocata
                        assert f"spende la Cicatrice {E.CARDS[alt].name}" in "\n".join(st.partita["s"].log[n0:])
                        pagate += 1
                    continue
                if d["tipo"] == "scarto":                  # mano oltre il limite a fine turno
                    _api("/api/bersaglio", {**a, "versione": v["versione"], "uid": alt})
                    continue
                if d["tipo"] == "recupero":                # la carta da riprendere dagli Scarti
                    n0 = len(st.partita["s"].log)
                    _api("/api/bersaglio", {**a, "versione": v["versione"], "uid": alt})
                    if not st.partita["attesa"]:
                        assert f" {E.CARDS[alt].name} dagli Scarti" in "\n".join(st.partita["s"].log[n0:]), (st.partita["mosse"][-1], d, st.partita["s"].log[n0:])
                    continue
                cid = st.partita["s"].unit(d["side"], alt).cid
                gia = (d["side"], alt) in st.partita["s"].raddrizzate     # una volta per turno: un secondo raddrizza non scrive niente
                n0 = len(st.partita["s"].log)
                _api("/api/bersaglio", {**a, "versione": v["versione"], "uid": alt})
                if not st.partita["attesa"]:                  # la stessa mossa può chiedere un secondo bersaglio prima di scattare
                    assert any(ln.strip().startswith(f"{E.CARDS[cid].name} di P{d['side'] + 1}") for ln in st.partita["s"].log[n0:]) or gia, (cid, d, st.partita["mosse"][-1], st.partita["s"].log[max(0, n0 - 6):])
                    asked += 1
                continue
            _api("/api/azione", {**a, "versione": v["versione"], "indice": rng.choice(v["azioni"])["i"]})
        paga = core.dati().rules.cicatrice_paga
        if asked >= 3 and (pagate >= 3 or not paga):
            break
    assert asked >= 3 and (pagate >= 3 or not paga)


def test_marea_is_shown_with_the_right_numbers():
    """Se le regole hanno la Marea (preset V12), dal suo round il conto mostra le gemme d'attacco a +2, come le calcola il motore."""
    st = core.Stanza("guidata", "V", True)
    s = st.partita["s"]
    import dataclasses
    m = 8
    s.r = dataclasses.replace(s.r, marea_round=m)
    assert core.gemma_attacco(s) == s.r.forza_per_gemma
    s.round, s.p[0].brace, s.active = m, 3, 0
    s.step(("attack", "L"))
    while s.phase != "pugno_att":
        s.step(s.legal_actions()[0])
    assert core.gemma_attacco(s) == s.parata_per_gemma(1)
    s.combat.a = 2
    conto = core.vista_scontro(s, 0)["conto"]
    assert {"t": "2 gemme di Brace", "v": 2 * s.parata_per_gemma(1)} in conto["att"], conto
    assert sum(x["v"] for x in conto["att"]) == conto["fa"]


def test_premade_decks_mode():
    a = _api("/api/stanza", {"nome": "A", "modalita": "pronti"})
    b = _api("/api/entra", {"nome": "B", "codice": a["codice"]})
    mz = core.dati().catalogo()["mazzi"]
    code, out = server.api("POST", "/api/mazzo", {}, {**a, "leader": mz[0]["leader"], "carte": mz[0]["carte"]})
    assert code == 400
    code, out = server.api("POST", "/api/mazzo/pronto", {}, {**a, "nome": "non esiste"})
    assert code == 400
    _api("/api/mazzo/pronto", {**a, "nome": mz[0]["nome"]})
    _api("/api/mazzo/annulla", a)
    _api("/api/mazzo/pronto", {**a, "nome": mz[2]["nome"]})
    v = _api("/api/mazzo/pronto", {**b, "nome": mz[1]["nome"]})
    assert v["fase"] == "partita"
    st = server.REG.get(a["codice"])
    assert st.posti[0].carte == mz[2]["carte"] and st.posti[1].leader == mz[1]["leader"]
    ia = _api("/api/stanza", {"nome": "C", "modalita": "pronti", "contro_ia": True})
    v = _api("/api/mazzo/pronto", {**ia, "nome": mz[3]["nome"]})
    assert v["fase"] == "partita"


def test_hits_that_take_no_life_say_why():
    """§9.2-9.5: every attack on the Leader with Fa >= Db takes a Life, wins, or the log says why not."""
    import random, re
    rx = re.compile(r"-> (-?\d+) contro (-?\d+)")
    told = 0
    for seed in range(60):
        rng = random.Random(seed)
        L = lambda m: [c for c, k in m["carte"].items() for _ in range(k)]
        a, b = rng.choice(core.dati().riferimento), rng.choice(core.dati().riferimento)
        s = E.new_game(a["leader"], L(a), b["leader"], L(b), rules=core.dati().rules, seed=seed, log=True)
        for _ in range(4000):
            if s.over:
                break
            acts = s.legal_actions()
            pool = [x for x in acts if x[0] != "end_turn"] if rng.random() < .85 else acts
            core.passo(s, rng.choice(pool or acts))
        log = s.log
        for n, ln in enumerate(log):
            m = rx.search(ln)
            if not m or int(m[1]) < int(m[2]):
                continue
            # fra l'attacco e il confronto possono esserci i Fianchi con i loro effetti
            prima = log[next(k for k in range(n, -1, -1) if "attacca con" in log[k]):n]
            if any("oppone" in x for x in prima) or "(Caccia" in prima[0]:
                continue
            # fra lo scontro e la Vita persa possono esserci i pagamenti e gli effetti della Reazione
            dopo = list(itertools.takewhile(lambda x: "attacca con" not in x and not x.startswith("---"), log[n + 1:]))
            nxt = next((x for x in dopo if "perde 1 Vita" in x or "non perde Vite" in x or x.startswith("***")), "")
            assert nxt, (seed, ln, dopo)
            told += "non perde Vite" in nxt
    assert told > 0


def test_undo_own_choice_until_something_is_revealed():
    import random
    rng = random.Random(3)
    undone = 0
    for g in range(30):
        a = _api("/api/stanza", {"nome": "A", "modalita": "pronti", "contro_ia": True})
        mz = core.dati().catalogo()["mazzi"]
        _api("/api/mazzo/pronto", {**a, "nome": mz[g % len(mz)]["nome"]})
        _api("/api/mulligan", {**a, "carte": []})
        st = server.REG.get(a["codice"])
        for _ in range(400):
            v = _api("/api/stato", a, "GET")["partita"]
            if "fine" in v or undone >= 5:
                break
            if v.get("bersaglio"):
                _api("/api/bersaglio", {**a, "versione": v["versione"], "uid": v["bersaglio"]["cands"][0]["uid"]})
                continue
            s0 = st.partita["s"]
            before = (list(s0.p[0].hand), list(s0.p[1].hand), [u.uid for p in s0.p for u in p.units],
                      [p.brace for p in s0.p], s0.phase)
            act = rng.choice(v["azioni"])
            v2 = _api("/api/azione", {**a, "versione": v["versione"], "indice": act["i"]})["partita"]
            # una mossa obbligata non si annulla da sola: si torna alla scelta che la precede
            if len(v["azioni"]) > 1 and v2.get("puoi_annullare") and rng.random() < .5:
                v3 = _api("/api/annulla", a)["partita"]
                s1 = st.partita["s"]
                assert (list(s1.p[0].hand), list(s1.p[1].hand), [u.uid for p in s1.p for u in p.units],
                        [p.brace for p in s1.p], s1.phase) == before
                assert v3["versione"] > v2["versione"] and "torna indietro" in s1.log[-1]
                undone += 1
    assert undone >= 5
    # contro un umano: dopo una sua scelta non si torna indietro
    a = _api("/api/stanza", {"nome": "A", "modalita": "pronti"})
    b = _api("/api/entra", {"nome": "B", "codice": a["codice"]})
    _api("/api/mazzo/pronto", {**a, "nome": mz[0]["nome"]})
    _api("/api/mazzo/pronto", {**b, "nome": mz[1]["nome"]})
    _api("/api/mulligan", {**a, "carte": []})
    _api("/api/mulligan", {**b, "carte": []})
    st = server.REG.get(a["codice"])
    ripensa = obbligate = 0
    for _ in range(200):
        va, vb = (_api("/api/stato", t, "GET")["partita"] for t in (a, b))
        if "fine" in va:
            break
        me, other, v = (a, b, va) if va["tocca_a_te"] else (b, a, vb)
        posto = {x["token"]: k for k, x in enumerate((a, b))}
        assert not st.annullabile(posto[other["token"]])        # tocca all'altro: il tavolo non gli cambia sotto
        ripensa += v["puoi_annullare"]
        if v.get("bersaglio"):
            _api("/api/bersaglio", {**me, "versione": v["versione"], "uid": v["bersaglio"]["cands"][0]["uid"]})
        else:
            if len(v["azioni"]) == 1:
                obbligate += 1
            pick = next((x for x in v["azioni"] if x["gruppo"] != "turno"), v["azioni"][0])
            prima = len(st.partita["storia"])
            _api("/api/azione", {**me, "versione": v["versione"], "indice": pick["i"]})
            if len(v["azioni"]) == 1:                           # una mossa obbligata non è un ripensamento in più
                assert len(st.partita["storia"]) <= prima
    assert ripensa and obbligate


def test_live_modifiers_add_up():
    import random
    rng = random.Random(5)
    seen = combats = 0
    for g in range(25):
        a = _api("/api/stanza", {"nome": "A", "modalita": "pronti", "contro_ia": True})
        mz = core.dati().catalogo()["mazzi"]
        _api("/api/mazzo/pronto", {**a, "nome": mz[g % len(mz)]["nome"]})
        _api("/api/mulligan", {**a, "carte": []})
        for _ in range(500):
            v = _api("/api/stato", a, "GET")["partita"]
            if "fine" in v:
                break
            for side in ("io", "avversario"):
                for u in v[side]["unita"]:
                    assert u["forza_stampata"] + sum(m["v"] for m in u["mod"] if not m.get("scontro")) == u["forza"]
                    seen += bool(u["mod"])
            c = (v["combattimento"] or {}).get("conto")
            if c:
                combats += 1
                assert sum(x["v"] for x in c["att"]) == c["fa"]
                assert sum(x["v"] or 0 for x in c["dif"]) == c["db"]
            if v.get("bersaglio"):
                _api("/api/bersaglio", {**a, "versione": v["versione"], "uid": v["bersaglio"]["cands"][0]["uid"]})
            elif v["tocca_a_te"]:
                pool = [x for x in v["azioni"] if x["gruppo"] != "turno"] if rng.random() < .8 else v["azioni"]
                _api("/api/azione", {**a, "versione": v["versione"], "indice": rng.choice(pool or v["azioni"])["i"]})
    assert seen > 0 and combats > 0


# ---------------------------------------------------------------- R-026 (Q-027) nell'app
def _r026():
    """Carte di prova di Q-027 sul set del motore di test (l'app lo ricarica dopo, vedi _set_app)."""
    from tests import test_v02 as T
    E.load_cards()
    return T, T._q027_cards()


def _set_app():
    core._DATI.clear()
    core.dati()


def test_r026_each_way_to_pay_is_its_own_labelled_action():
    T, k = _r026()
    try:
        s = T._arena()
        s.p[0].brace, s.p[0].hand = 3, [k["I03"], k["I02"]]
        s.p[0].units = [E.Unit(900, "t_r6", True), E.Unit(901, "t_r6", True)]
        s.p[1].units = [E.Unit(910, T._card("_u2", cost=2, power=2), True)]
        lab = [core.etichetta(s, 0, a) for a in s.legal_actions() if a[0] == "play"]
        assert sorted(x["pagamento"] for x in lab if x["carta"] == k["I03"]) == \
            sorted(f"Stanca {s.describe(0, u)}" for u in (900, 901))
        sac = [x for x in lab if x["carta"] == k["I02"]]
        assert len(sac) == 2 and all(x["pagamento"].startswith("sacrifica ") for x in sac)
        assert all(x["paga"][0]["come"] == "sacrifica" and "paghi: sacrifica" in x["testo"] for x in sac)
        assert all(x["bersaglio"] == {"lato": "avv", "uid": 910} for x in lab)
    finally:
        _set_app()


def test_r026_recover_is_a_question_when_more_cards_qualify():
    T, k = _r026()
    try:
        a2, b2 = T._card("_a2", cost=2, power=2), T._card("_b2", cost=2, power=1)
        s = T._arena()
        s.log = []
        pl = s.p[0]
        pl.brace, pl.hand = 3, [k["I08"]]
        pl.discard = [a2, b2, T._card("_big5", cost=5, power=5)]
        pl.scars = [[c, False, "test"] for c in pl.life[:2]]
        act = ("play", k["I08"], None)
        extra, need = core.prova(s, act, [])
        assert need["tipo"] == "recupero" and sorted(need["cands"]) == sorted([a2, b2]) and need["default"] == a2
        assert need["fonte"] == k["I08"] and need["q"] == 0
        assert core.prova(s, act, [b2]) == ([], None)
        core.esegui_con_scelte(s, act, [b2])                    # non la scelta del motore: decide il giocatore
        assert pl.hand == [b2] and a2 in pl.discard and "riprende _b2" in " ".join(s.log)
        assert "trigger_target" not in vars(s) and "recover_choice" not in vars(s)
        assert any(e["t"] == "riprende" and e["carta"] == b2 and e["chi"] == "io" for e in core.eventi(s.log, 0, 0))
        pl.brace, pl.hand, pl.discard = 3, [k["I08"]], [a2, T._card("_big5", cost=5, power=5)]
        assert core.prova(s, act, []) == ([a2], None)            # una sola carta valida: niente domanda
    finally:
        _set_app()


def test_r026_free_reaction_shows_cost_0_and_counts():
    T, k = _r026()
    try:
        s = T._arena()
        s.p[0].units = [E.Unit(900, "t_r6", True)]
        s.p[1].units = [E.Unit(901, "t_r6", True)]
        s.p[1].guard, s.p[1].hand = 2, [k["I04"]]
        for a in (("attack", 900), ("oppose", 901), ("gems", 0)):
            s.step(a)
        lab = [core.etichetta(s, 1, a) for a in s.legal_actions() if a[2]]
        assert len(lab) == 1 and "(costo 0)" in lab[0]["testo"] and lab[0]["db"] == 9
        s.combat.d, s.combat.react = 0, (k["I04"], "hand")
        conto = core.conto_scontro(s, s.combat, 0, 0)
        assert conto["db"] == 9 and any(x["t"] == f"Reazione {k['I04']} (gratis)" for x in conto["dif"])
        assert sum(x["v"] for x in conto["dif"] if x["v"]) == conto["db"]
    finally:
        _set_app()


def test_q030_names_replace_ids_and_twins_share_the_copy_limit():
    d = core.dati()
    if not d.nomi:
        return                                      # nessuna mappa dei nomi: l'app mostra gli ID
    cat = d.catalogo()
    nomi = {c["id"]: c["nome"] for c in cat["carte"]}
    assert all(nomi[i] == d.nomi["carte"][i] for i in nomi if i in d.nomi["carte"])
    assert all(l["nome"] != l["id"] for l in cat["leader"])
    # stesso nome (le gemelle di Q-026, se il set ne ha), stesso gruppo del limite di copie
    if d.limiti["copies_by_name"]:
        gruppi = {}
        for c in cat["carte"]:
            gruppi.setdefault(c["nome"], set()).add(c["gruppo"])
        assert all(len(g) == 1 for g in gruppi.values())
    # un nome diverso per ogni carta che non è gemella
    per_nome = {}
    for c in cat["carte"]:
        per_nome.setdefault(c["nome"], set()).add(c["testo"])
    assert all(len(t) == 1 for t in per_nome.values()), [n for n, t in per_nome.items() if len(t) > 1]
    # i problemi di costruzione nominano la carta, non l'ID
    probs = d.problemi("LDR-01", {"NER-001": 1})
    assert any(p.startswith(nomi["NER-001"] + ":") for p in probs), probs


def test_any_cost_menu_on_ner002_ner019_and_cycle04_names():
    """Ciclo 04: NER-002/NER-019 si pagano perdendo 1 Vita oppure Stancando una tua Unità Pronta (una voce per modo);
    le carte nuove hanno il nome di Q-029 e i mazzi di riferimento sono le liste rif_ a 2 copie del set."""
    d = core.dati()
    C = {c["id"]: c for c in d.catalogo()["carte"]}
    assert C["NEW-V05"]["nome"] != "NEW-V05" and C["NEW-B06"]["nome"] != "NEW-B06" and C["NEW-B06"]["max"] == 1
    assert sum(m["nome"].startswith("rif_") for m in d.riferimento) == 6
    r0, r1 = d.riferimento[0], d.riferimento[1]
    L = lambda m: [c for c, k in m["carte"].items() for _ in range(k)]
    s = E.new_game(r0["leader"], L(r0), r1["leader"], L(r1), rules=d.rules, seed=1, log=True)
    s.round = 3
    q = s.active
    s.p[q].hand, s.p[q].brace = ["NER-002", "NER-019"], 6
    s.p[q].units = [E.Unit(950 + k, "NEW-V05", True) for k in range(3)] + [E.Unit(953, "NEW-B06", False)]
    s.p[1 - q].units = [E.Unit(960, "NEW-V05", False)]
    for cid in ("NER-002", "NER-019"):
        pag = {core.etichetta(s, q, a)["pagamento"] for a in s.legal_actions() if a[0] == "play" and a[1] == cid and len(a) < 5}
        quante = next(x["stanca_own"] for x in E.CARDS[cid].play["costs"][0]["any"] if "stanca_own" in x)
        assert "perdi 1 Vita" in pag and all(x.count("Stanca") == quante and s.describe(q, 953) not in x for x in pag - {"perdi 1 Vita"}) and len(pag) > 1, (cid, pag)    # solo le Unità Pronte


def test_q027_new_i04_free_reaction_only_with_no_gems_on_own_unit():
    """NEW-I04 (costo 0) si offre solo quando il bersaglio è una tua Unità, dalla 1.4 anche con gemme di Parata;
    nell'app risulta "costo 0" e il conto dello scontro la conta (gratis)."""
    d = core.dati()
    C = {c["id"]: c for c in d.catalogo()["carte"]}
    assert C["NEW-I04"]["nome"] != "NEW-I04" and C["NEW-I04"]["costo"] == 0
    r0, r1 = d.riferimento[0], d.riferimento[1]
    L = lambda m: [c for c, k in m["carte"].items() for _ in range(k)]

    def scontro(bersaglio):
        s = E.new_game(r0["leader"], L(r0), r1["leader"], L(r1), rules=d.rules, seed=3, log=True)
        s.round = 3
        a = s.active
        s.p[a].units = [E.Unit(900, "NEW-V05", True)]
        s.p[1 - a].units = [E.Unit(901, "NEW-V05", True)]
        s.p[1 - a].guard, s.p[1 - a].hand = 2, ["NEW-I04"]
        s.step(("attack", 900))
        if s.phase == "oppose":
            s.step(("oppose", 901) if bersaglio == "unita" else ("no_oppose",))
        s.step(("gems", 0))
        return s, 1 - a
    s, q = scontro("leader")
    assert not [x for x in s.legal_actions() if x[0] == "parry" and x[2]]          # bersaglio il Leader
    s, q = scontro("unita")
    con = [x for x in s.legal_actions() if x[0] == "parry" and x[2]]
    assert [x[1] for x in con] == [0, 1, 2]
    lab = core.etichetta(s, q, con[0])
    assert "(costo 0)" in lab["testo"] and lab["carta"] == "NEW-I04"
    s.combat.d, s.combat.react = 0, None
    senza = core.conto_scontro(s, s.combat, 0, 0)
    s.combat.react = con[0][2]
    conto = core.conto_scontro(s, s.combat, 0, 0)
    assert any(x["t"] == f"Reazione {E.CARDS['NEW-I04'].name} (gratis)" for x in conto["dif"]) and conto["db"] == senza["db"] + 1


def test_log_events_find_cards_by_their_q029_names():
    """Il registro scrive i nomi (anche di più parole): ogni giocata, opposizione e Reazione diventa un evento
    con l'ID della carta, così il client può animarla."""
    import random
    d = core.dati()
    r0, r1 = d.riferimento[1], d.riferimento[3]
    L = lambda m: [c for c, k in m["carte"].items() for _ in range(k)]
    seen = {"gioca": 0, "scontro": 0}
    for seed in range(20):
        rng = random.Random(seed)
        s = E.new_game(r0["leader"], L(r0), r1["leader"], L(r1), rules=d.rules, seed=seed, log=True)
        for _ in range(3000):
            if s.over:
                break
            acts = s.legal_actions()
            core.passo(s, rng.choice(acts))
        ev = {e["n"]: e for e in core.eventi(s.log, 0, 0)}
        for n, ln in enumerate(s.log):
            if " gioca " in ln and ln.startswith("  P"):
                assert ev[n]["t"] == "gioca" and ev[n]["carta"] in E.CARDS, ln
                seen["gioca"] += 1
            if "pugni:" in ln and " + " in ln:
                assert ev[n]["t"] == "scontro" and ev[n]["carta"] in E.CARDS, ln
                seen["scontro"] += 1
    assert seen["gioca"] and seen["scontro"], seen


def test_r032_hearts_and_tempra_follow_the_leader():
    """R-032: un Leader con Vite proprie (es. 4 o 6) mostra quei cuori e quella Tempra, non i valori delle regole."""
    import dataclasses
    d = core.dati()
    r5 = next(m for m in d.riferimento if m["leader"] == "LDR-05")
    orig = E.LEADERS["LDR-05"]
    E.LEADERS["LDR-05"] = dataclasses.replace(orig, life=4, tempra=3)
    try:
        lv = core.leader_dict(E.LEADERS["LDR-05"], d.rules)
        assert (lv["vite"], lv["tempra"]) == (4, 3)
        L = [c for c, k in r5["carte"].items() for _ in range(k)]
        s = E.new_game("LDR-05", L, "LDR-05", L, rules=d.rules, seed=1, log=True)
        v = core.vista_giocatore(s, 0, True)
        assert v["vite"] == 4 and v["leader"]["vite_iniziali"] == 4
    finally:
        E.LEADERS["LDR-05"] = orig


def test_ldr06_base_two_ways_to_pay_are_two_labelled_entries():
    """Ciclo 05: la Base di LDR-06 sono due ⟳ gemelle, una si paga perdendo 1 Vita e l'altra Stancando un'Unità
    Pronta; l'app le mostra come due voci, ognuna con il suo pagamento."""
    d = core.dati()
    L = {l["id"]: l for l in d.catalogo()["leader"]}
    assert L["LDR-06"]["vite"] == 5 and L["LDR-05"]["vite"] == 5   # Q-035 giro 9
    r = next(m for m in d.riferimento if m["leader"] == "LDR-06")
    cards = [c for c, k in r["carte"].items() for _ in range(k)]
    s = E.new_game("LDR-06", cards, "LDR-06", cards, rules=d.rules, seed=2, log=True)
    s.round = 3
    q = s.active
    p = s.p[q]
    assert len(p.life) == 5
    p.scars = [[p.life.pop(), False, "t"] for _ in range(2)]   # Q-035 giro 9: Vita 5, ne restano 3 come prima
    p.scars.append(list(p.scars[0]))
    p.units = [E.Unit(950, "NEW-V05", True)]
    s.p[1 - q].units = [E.Unit(960, "NEW-V05", True)]
    pag = sorted(core.etichetta(s, q, a)["pagamento"] for a in s.legal_actions() if a[0] == "ability" and a[1] == "L")
    assert pag == ["Stanca " + s.describe(q, 950), "perdi 1 Vita"], pag


def test_single_source_app_data_match_the_frozen_version():
    """app/dati holds byte copies of the frozen set named in versione.json: SHA256SUMS must match,
    and when the shared frozen folder is reachable the two SHA256SUMS must be the same file."""
    import hashlib
    v, dati = core.VERSIONE, core.DATI
    somme = {}
    with open(os.path.join(dati, "SHA256SUMS"), encoding="utf-8") as f:
        for riga in f:
            h, nome = riga.split()
            somme[nome] = h
    assert set(v["file"].values()) <= set(somme), "versione.json nomina file senza impronta"
    for nome in v["file"].values():
        with open(os.path.join(dati, nome), "rb") as f:
            assert hashlib.sha256(f.read()).hexdigest() == somme[nome], f"app/dati/{nome} diverge dal set congelato: usa app/aggiorna_dati.sh"
    with open(os.path.join(dati, v["file"]["set"]), encoding="utf-8") as f:
        assert json.load(f)["version"] == v["versione"]
    with open(os.path.join(dati, v["file"]["regole"]), encoding="utf-8") as f:
        assert json.load(f)["base"] == v["regole"]
    D = core.dati()
    assert D.set_path.endswith(v["file"]["set"]) and D.regole_spec == v["regole"]
    assert core.dati().catalogo()["versione"] == v["versione"]
    congelata = os.path.join(v["cartella"], "SHA256SUMS")
    if os.path.exists(congelata):
        with open(congelata, "rb") as a, open(os.path.join(dati, "SHA256SUMS"), "rb") as b:
            assert a.read() == b.read(), "app/dati non è la versione congelata: usa app/aggiorna_dati.sh"


def test_diary_records_start_end_and_three_questions():
    """Board 2026-12-22 step 3: the app logs started/ended games and the 3 end-of-game questions."""
    import tempfile
    from app import diario
    old = os.environ.get("CICATRICI_DIARIO")
    os.environ["CICATRICI_DIARIO"] = os.path.join(tempfile.mkdtemp(), "partite.jsonl")
    try:
        a = _api("/api/stanza", {"nome": "A", "modalita": "pronti", "contro_ia": True})
        m = next(m for m in core.dati().riferimento if m["gruppo"] == "iniziale")
        _api("/api/mazzo/pronto", {**a, "nome": m["nome"]})
        st = server.REG.get(a["codice"])
        ia = next(p for p in st.posti if p.ia)
        assert ia.mazzo in [x["nome"] for x in core.dati().riferimento if x["gruppo"] == "iniziale"]
        _api("/api/mulligan", {**a, "carte": []})
        v = _api("/api/resa", a)
        assert v["partita"]["fine"]["questionario"] is True
        code, _ = server.api("POST", "/api/questionario", {}, {**a, "capito": "forse"})
        assert code == 400
        v = _api("/api/questionario", {**a, "capito": "in parte", "divertito": "4", "rigiocheresti": "sì", "commento": "ok"})
        assert v["partita"]["fine"]["questionario"] is False
        code, _ = server.api("POST", "/api/questionario", {}, {**a, "capito": "sì"})
        assert code == 400
        ev = diario.leggi()
        assert [e["evento"] for e in ev] == ["iniziata", "conclusa", "questionario"], ev
        assert ev[1]["motivo"] == "resa" and ev[1]["contro_ia"] and ev[1]["versione"] == core.VERSIONE["versione"]
        assert ev[0]["mazzi"][ev[0]["ia"].index(False)] == m["nome"]
        r = diario.riepilogo(ev)
        assert r["iniziate"] == 1 and r["concluse"] == 1 and r["risposte"]["divertito"] == {"4": 1}
        code, _ = server.api("GET", "/api/diario", {}, {})
        assert code == 404                                  # lettura spenta senza CICATRICI_DIARIO_CHIAVE
        os.environ["CICATRICI_DIARIO_CHIAVE"] = "k"
        code, out = server.api("GET", "/api/diario", {"chiave": ["k"]}, {})
        assert code == 200 and out["riepilogo"]["questionari"] == 1
        b = _api("/api/stanza", {"nome": "B", "modalita": "pronti", "contro_ia": True})
        _api("/api/mazzo/pronto", {**b, "nome": m["nome"]})
        _api("/api/esci", b)
        assert diario.leggi()[-1]["evento"] == "abbandonata"
    finally:
        os.environ.pop("CICATRICI_DIARIO_CHIAVE", None)
        if old is None:
            os.environ.pop("CICATRICI_DIARIO", None)
        else:
            os.environ["CICATRICI_DIARIO"] = old


def test_frames_show_every_ai_step_in_order_and_hide_the_hand():
    """The client replays what happened since the last frame it showed: one frame per step, no hidden cards."""
    a = _api("/api/stanza", {"nome": "A", "modalita": "costruito", "contro_ia": True})
    m = next(m for m in core.dati().riferimento if m["gruppo"] == "iniziale")
    _api("/api/mazzo/pronto", {**a, "nome": m["nome"]})
    v = _api("/api/mulligan", {**a, "carte": [], "visto": 0})
    assert v["fotogrammi"][-1]["n"] == v["partita"]["n"]
    st = server.REG.get(a["codice"])
    viste = 0
    for _ in range(400):
        p = v["partita"]
        if "fine" in p:
            break
        if p.get("bersaglio"):
            v = _api("/api/bersaglio", {**a, "versione": p["versione"], "uid": p["bersaglio"]["cands"][0]["uid"], "visto": p["n"]})
        else:
            v = _api("/api/azione", {**a, "versione": p["versione"], "indice": p["azioni"][-1]["i"], "visto": p["n"]})
        f = v["fotogrammi"]
        assert [x["n"] for x in f] == list(range(p["n"] + 1, v["partita"]["n"] + 1)), "fotogrammi mancanti"
        assert all("mano" not in x["avversario"] and not x["azioni"] for x in f)
        assert f[-1]["io"] == v["partita"]["io"] and f[-1]["avversario"] == v["partita"]["avversario"]
        viste = max(viste, len(f))
    assert viste > 2 and "fine" in v["partita"]
    assert not any(re.search(r"#\d|P[12]\b|attacco_leader|pugni", r["testo"]) for r in v["partita"]["log"]), v["partita"]["log"]
    assert st.posti[1].nome == E.LEADERS[st.posti[1].leader].name.split(",")[0]
    assert "fotogrammi" not in _api("/api/stato", a, "GET")


def test_client_files_match_the_served_version():
    """Regole e illustrazioni del client sono generate: devono seguire il preset e i nomi serviti."""
    static = os.path.join(core.HERE, "static")
    with open(os.path.join(static, "regole.json"), encoding="utf-8") as f:
        regole = json.load(f)
    assert regole["preset"] == core.VERSIONE["regole"], "rilancia tools/manuale/build.py col preset di versione.json"
    capitoli = {x["id"] for x in regole["sezioni"]}
    assert len(regole["idee"]) == 8 and all(a["capitolo"] in capitoli for a in regole["aiuti"].values())
    with open(os.path.join(static, "arte.json"), encoding="utf-8") as f:
        arte = json.load(f)
    usate = {x for k in ("leader", "carte", "riserva", "interfaccia") for x in arte[k].values()}
    assert usate <= set(arte["figure"]) and set(E.LEADERS) <= set(arte["leader"])
    with open(os.path.join(static, "js", "tavolo.js"), encoding="utf-8") as f:
        js = f.read()
    assert set(re.findall(r'data-capitolo="([a-z-]+)"', js)) <= capitoli
    assert set(re.findall(r'"([a-z-]+)"', re.search(r"const CAPITOLO = \{(.*?)\}", js)[1])) <= capitoli


def test_end_numbers_come_from_the_log():
    log = ["--- Round 1, P1 ---", "  P1 attacca con X", "    pugni: attaccante 0, difensore 1 + Y -> 3 contro 5",
           "--- Round 2, P2 ---", "  P2 attacca con X", "    pugni: attaccante 1, difensore 0 -> 4 contro 4", "    P1 perde 1 Vita (attacco_leader): restano 4"]
    n = core.numeri_partita(log, 0)
    assert n["avv"]["reazioni"] == 1 and n["io"]["vita"] == 1 and n["io"]["quando"] == [2] and n["avv"]["attacco"] == 1


def test_guided_match_follows_its_script_to_victory():
    """Il copione di guida.json si gioca tutto con le regole e le carte della versione, e chi impara vince.
    Le mosse fuori copione sono rifiutate, finché il giocatore non sceglie di giocare senza guida."""
    ids = {l["id"] for l in json.load(open(os.path.join(core.HERE, "static", "regole.json"), encoding="utf-8"))["lezioni"]}
    a = _api("/api/stanza", {"nome": "V", "modalita": "guidata", "contro_ia": True})
    gruppi, passi = set(), 0
    for _ in range(200):
        v = _api("/api/stato", a, "GET")["partita"]
        if "fine" in v:
            break
        g = v["guida"]
        assert set(g["lezioni"]) <= ids and not v["puoi_annullare"]
        altra = next((x["i"] for x in v["azioni"] if x["bloccata"]), None)
        if altra is not None:
            assert server.api("POST", "/api/azione", {}, {**a, "versione": v["versione"], "indice": altra})[0] == 400
        gruppi.add(v["azioni"][g["mossa"]]["gruppo"])
        _api("/api/azione", {**a, "versione": v["versione"], "indice": g["mossa"]})
        passi += 1
    assert v["fine"]["hai_vinto"] and v["round"] <= 8 and len(server.REG.get(a["codice"]).partita["mosse"]) > len(core.GUIDA["copione"])
    assert gruppi == {"gioca", "attacca", "gemme", "parata", "opposizione", "rimargina", "turno", "fianco", "attizza"}
    assert core.GUIDA["copione"][-1]["io"] == "libero"
    tipi = {core.CARDS[x["io"].split()[1]].type for x in core.GUIDA["copione"] if x.get("io", "").startswith("gioca")}
    assert tipi == {"unit", "tactic", "relic"} and any(" con " in x.get("io", "") for x in core.GUIDA["copione"])
    a = _api("/api/stanza", {"nome": "V", "modalita": "guidata", "contro_ia": True})
    v = _api("/api/guida/lascia", a)["partita"]
    assert "guida" not in v
    _api("/api/azione", {**a, "versione": v["versione"], "indice": 0})
    assert server.api("POST", "/api/stanza", {}, {"nome": "V", "modalita": "guidata"})[0] == 400


def test_ultimo_turno_della_guida_e_libero_e_si_vince_sempre():
    """Qualunque cosa faccia chi impara fra le mosse non bloccate, vince in quel turno; di solito ne può fare più d'una."""
    rng, numero = random.Random(1), []
    for _ in range(25):
        a = _api("/api/stanza", {"nome": "V", "modalita": "guidata", "contro_ia": True})
        libere = 0
        for _ in range(200):
            v = _api("/api/stato", a, "GET")["partita"]
            if "fine" in v:
                break
            if v.get("bersaglio"):
                _api("/api/bersaglio", {**a, "versione": v["versione"], "uid": rng.choice(v["bersaglio"]["cands"])["uid"]})
                continue
            si = [x["i"] for x in v["azioni"] if not x["bloccata"]]
            assert v["guida"]["mossa"] in si and v["round"] <= 6
            libere += v["guida"]["libero"]
            _api("/api/azione", {**a, "versione": v["versione"], "indice": rng.choice(si) if v["guida"]["libero"] else v["guida"]["mossa"]})
        assert v["fine"]["hai_vinto"]
        numero.append(libere)
    assert max(numero) >= 4


def test_guided_lessons_are_all_used_and_complete():
    """Ogni lezione è nel copione una volta, ha un punto dello schermo che guida.js conosce o una mossa, e nessun segnaposto."""
    r = json.load(open(os.path.join(core.HERE, "static", "regole.json"), encoding="utf-8"))
    js = open(os.path.join(core.HERE, "static", "js", "guida.js"), encoding="utf-8").read()
    punti = set(re.findall(r"[\"]?([\w-]+)[\"]?: \"#", js.split("const INDICA")[1].split("};")[0]))
    capitoli = {c["id"] for c in r["sezioni"]}
    usate = [x for p in core.GUIDA["copione"] for x in p.get("lezioni", [])]
    ultime = {p["lezioni"][-1] for p in core.GUIDA["copione"] if p.get("lezioni")}
    assert sorted(usate) == sorted(l["id"] for l in r["lezioni"]) and len(set(usate)) == len(usate)
    for l in r["lezioni"]:
        assert ("azione" in l) if l["id"] in ultime else (l.get("indica") in punti), l["id"]
        assert l.get("capitolo") in capitoli | {None}, l["id"]
        assert "{{" not in l["testo"] and "[[" not in l["testo"], l["id"]


def test_rooms_survive_a_server_restart(monkeypatch):
    """La busta consegnata al client rifà la stanza identica: partita, mulligan, attesa dell'amico e draft."""
    import random
    from app import salvataggio
    rng = random.Random(3)
    os.environ["CICATRICI_CHIAVE"] = "prova"
    try:
        for modalita, ia, n in (("costruito", True, 60), ("costruito", True, 7), ("guidata", True, 9), ("draft", True, 0)):
            a = _api("/api/stanza", {"nome": "A", "modalita": modalita, "contro_ia": ia})
            if modalita == "costruito":
                _api("/api/mazzo/pronto", {**a, "nome": core.dati().riferimento[n % 6]["nome"]})
                _api("/api/mulligan", {**a, "carte": []})
            if modalita == "draft":
                _api("/api/draft/leader", {**a, "leader": _api("/api/stato", a, "GET")["draft"]["leader_offerta"][0]})
                for _ in range(5):
                    _api("/api/draft/scelta", {**a, "carta": _api("/api/stato", a, "GET")["draft"]["offerta"][0]})
            for k in range(n):
                v = _api("/api/stato", a, "GET")["partita"]
                if "fine" in v:
                    break
                if v.get("bersaglio"):
                    _api("/api/bersaglio", {**a, "versione": v["versione"], "uid": rng.choice(v["bersaglio"]["cands"])["uid"]})
                elif v["puoi_annullare"] and rng.random() < .3:
                    _api("/api/annulla", a)
                else:
                    _api("/api/azione", {**a, "versione": v["versione"], "indice": rng.choice([x for x in v["azioni"] if not x.get("bloccata")])["i"]})
            for _ in range(5):                     # una domanda aperta non si salva: si rifà la mossa
                v = _api("/api/stato", a, "GET").get("partita") or {}
                if v.get("bersaglio"):
                    _api("/api/bersaglio", {**a, "versione": v["versione"], "uid": v["bersaglio"]["cands"][0]["uid"]})
            prima = server.api("GET", "/api/stato", {"salvato": ["-"], "codice": [a["codice"]], "token": [a["token"]]}, {})[1]
            busta = prima["salvataggio"]["busta"]
            assert "salvataggio" not in server.api("GET", "/api/stato", {"salvato": [prima["salvataggio"]["impronta"]], "codice": [a["codice"]], "token": [a["token"]]}, {})[1]
            server.REG.stanze.clear()
            assert server.api("GET", "/api/stato", {"codice": [a["codice"]], "token": [a["token"]]}, {})[0] == 404
            assert server.api("POST", "/api/riprendi", {}, {"busta": busta, "token": "altro"})[0] == 403
            _api("/api/riprendi", {"busta": busta, "token": a["token"]})
            dopo = _api("/api/stato", a, "GET")
            assert dopo.get("draft") == prima.get("draft")
            if prima.get("partita"):
                x, y = prima["partita"], dopo["partita"]
                assert y["versione"] > x["versione"] and y["n"] > x["n"]
                for z in ("io", "avversario", "round", "fase", "azioni", "tocca_a_te", "combattimento"):
                    assert x.get(z) == y.get(z), z
                testi = [r["testo"] for r in x["log"] if "torna indietro" not in r["testo"]]
                assert testi == [r["testo"] for r in y["log"]][-len(testi):]     # il registro ha un tetto di righe: senza i ripensamenti ne entra qualcuna in più
        # due giocatori: chi aspetta ritrova la stanza, l'amico entra dopo il riavvio
        a = _api("/api/stanza", {"nome": "A", "modalita": "costruito"})
        busta = salvataggio.chiudi(server.REG.get(a["codice"]).salva())
        server.REG.stanze.clear()
        _api("/api/riprendi", {"busta": busta, "token": a["token"]})
        b = _api("/api/entra", {"nome": "B", "codice": a["codice"]})
        for x in (a, b):
            _api("/api/mazzo/pronto", {**x, "nome": core.dati().riferimento[0]["nome"]})
        _api("/api/riprendi", {"busta": busta, "token": a["token"]})       # una busta vecchia non cancella la partita
        assert "mulligan" in _api("/api/stato", b, "GET")["partita"]
        falsa = busta[:40] + ("A" if busta[40] != "A" else "B") + busta[41:]
        assert server.api("POST", "/api/riprendi", {}, {"busta": falsa, "token": a["token"]})[0] == 400
        # in due: riprende per primo chi ha la busta vecchia, poi quella dell'altro riporta le mosse mancanti
        for x in (a, b):
            _api("/api/mulligan", {**x, "carte": []})

        def con_busta(x):
            return server.api("GET", "/api/stato", {"salvato": ["-"], "codice": [x["codice"]], "token": [x["token"]]}, {})[1]
        vecchia = con_busta(a)["salvataggio"]["busta"]
        for _ in range(6):
            x = next(x for x in (a, b) if _api("/api/stato", x, "GET")["partita"]["tocca_a_te"])
            v = _api("/api/stato", x, "GET")["partita"]
            if v["azioni"]:
                _api("/api/azione", {**x, "versione": v["versione"], "indice": v["azioni"][0]["i"]})
            else:
                _api("/api/bersaglio", {**x, "versione": v["versione"], "uid": v["bersaglio"]["cands"][0]["uid"]})
        nuova = con_busta(b)
        server.REG.stanze.clear()
        _api("/api/riprendi", {"busta": vecchia, "token": a["token"]})
        assert _api("/api/stato", b, "GET")["serve_busta"] and "serve_busta" not in _api("/api/stato", a, "GET")
        _api("/api/riprendi", {"busta": nuova["salvataggio"]["busta"], "token": b["token"]})
        dopo = _api("/api/stato", b, "GET")
        assert dopo["partita"]["io"] == nuova["partita"]["io"] and "serve_busta" not in dopo
        assert dopo["partita"]["versione"] > nuova["partita"]["versione"]
        _api("/api/riprendi", {"busta": vecchia, "token": a["token"]})     # la busta si restituisce una volta sola
        assert _api("/api/stato", b, "GET")["partita"]["avversario"] == nuova["partita"]["avversario"]
        # la rivincita chiesta due volte non azzera la preparazione
        _api("/api/resa", a)
        _api("/api/rivincita", a)
        _api("/api/rivincita", b)
        _api("/api/mazzo/pronto", {**a, "nome": core.dati().riferimento[0]["nome"]})
        assert _api("/api/rivincita", b)["giocatori"][0]["pronto"]
        # senza chiave: contro il computer si riprende sempre; fra due persone solo finché vive il processo,
        # e la chiave scritta nel codice non apre mai le buste con le carte dell'altro
        del os.environ["CICATRICI_CHIAVE"]
        if not os.environ.get("CICATRICI_DIARIO_CHIAVE"):
            due, una = ({"posti": [{"ia": False}, {"ia": x}]} for x in (False, True))
            chiuse = [salvataggio.chiudi(x) for x in (due, una)]
            assert [salvataggio.apri(x) for x in chiuse] == [due, una]
            monkeypatch.setattr(salvataggio, "A_CASO", "un altro avvio")
            assert salvataggio.apri(chiuse[1]) == una
            monkeypatch.setattr(salvataggio, "A_CASO", salvataggio.FISSA)
            con_fissa = salvataggio.chiudi(due)
            monkeypatch.setattr(salvataggio, "A_CASO", "un altro avvio")
            for busta in (chiuse[0], con_fissa):
                with pytest.raises(ValueError):
                    salvataggio.apri(busta)
    finally:
        os.environ.pop("CICATRICI_CHIAVE", None)


def test_a_friend_can_leave_and_another_can_join():
    a = _api("/api/stanza", {"nome": "A", "modalita": "costruito"})
    b = _api("/api/entra", {"nome": "B", "codice": a["codice"]})
    _api("/api/esci", b)
    b = _api("/api/entra", {"nome": "B2", "codice": a["codice"]})
    for x in (a, b):
        _api("/api/mazzo/pronto", {**x, "nome": core.dati().riferimento[0]["nome"]})
    for x in (a, b):
        _api("/api/mulligan", {**x, "carte": []})
    _api("/api/esci", b)                                                # a partita in corso è una resa
    v = _api("/api/stato", a, "GET")
    assert v["partita"]["fine"]["hai_vinto"] and v["giocatori"][1]["uscito"]
    c = _api("/api/entra", {"nome": "C", "codice": a["codice"]})        # il posto è di nuovo libero
    v = _api("/api/stato", c, "GET")
    assert v["fase"] == "preparazione" and [g["nome"] for g in v["giocatori"]] == ["A", "C"]


def test_announced_outcomes_match_the_fight():
    """L'esito promesso a chi para (che decide per ultimo) è quello che succede davvero."""
    import random
    rng, visti = random.Random(5), 0
    for n in range(25):
        st = core.Stanza("costruito", "A", True)
        st.scegli_pronto(0, core.dati().riferimento[n % len(core.dati().riferimento)]["nome"])
        st.mulligan(0, [])
        for _ in range(400):
            v = st.vista(0)["partita"]
            if "fine" in v:
                break
            if v.get("bersaglio"):
                st.bersaglio(0, v["versione"], rng.choice(v["bersaglio"]["cands"])["uid"])
                continue
            x = rng.choice(v["azioni"])
            s, k = st.partita["s"], len(st.partita["s"].log)
            capo = x["gruppo"] == "parata" and s.combat.target() is None
            st.azione(0, v["versione"], x["i"])
            while st.partita["attesa"] and st.partita["attesa"]["domanda"]:
                st.bersaglio(0, st.partita["versione"], st.partita["attesa"]["domanda"]["cands"][0])
            if capo and x["esito"]:
                visti += 1
                perse = any(r.startswith(f"    P{st.q_di(0) + 1} perde 1 Vita (attacco") or "(colpo_finale)" in r for r in s.log[k:k + 7])
                assert perse == (x["esito"]["t"] in ("Va a segno", "Perdi la partita")), (x, s.log[k:k + 7])
    assert visti > 40


def test_the_computer_does_not_attack_for_nothing():
    from app.avversario import Avversario, protetto
    from sim.v02 import engine
    rif = [m for m in core.dati().riferimento][:6]
    for n in range(12):
        mz = [(m["leader"], [c for c, k in m["carte"].items() for _ in range(k)]) for m in (rif[n % 6], rif[(n + 1) % 6])]
        s, ia = engine.new_game(*mz[0], *mz[1], rules=core.dati().rules, seed=n), Avversario(seed=n)
        while not s.over:
            act = ia.act(s)
            if act[0] == "attack" and len(act) == 2 and ia._senza_effetti(s, act) and len(ia._sensate(s)) < len(s.legal_actions()):
                assert not protetto(s, 1 - s.active) and act in ia._sensate(s)
            s.step(act)


def test_malformed_requests_get_a_400():
    a = _api("/api/stanza", {"nome": "A", "modalita": "costruito"})
    for path, extra in (("/api/mazzo", {"leader": "LDR-01", "carte": [1]}), ("/api/mazzo", {"leader": "LDR-01", "carte": {"zz": float("inf")}}),
                        ("/api/draft/leader", {"leader": "LDR-01"}), ("/api/draft/scelta", {"carta": "x"})):
        assert server.api("POST", path, {}, {**a, **extra})[0] == 400, path
    assert server.api("POST", "/api/entra", {}, {"codice": 5, "nome": "B"})[0] == 404


def test_recovery_offers_see_the_real_top_of_the_discard():
    """Il limite di costo di un recupero può dipendere dalla Scia: i candidati si cercano uno per uno, ma il
    limite si legge dagli Scarti veri."""
    mz = _due_mazzi()
    s = E.new_game(*mz[0], *mz[1], rules=core.dati().rules, seed=1)
    unita = sorted((c for c in E.CARDS.values() if c.type == "unit" and not E.takes_from_scarti(c)), key=lambda c: c.cost)
    cara, cima = unita[-1], next(c for c in E.CARDS.values() if c.type == "reaction")
    s.p[0].discard = [cara.id, cima.id]
    flt = {"kind": "unit", "cost_le": {"n": cara.cost - 1, "plus": 1, "if": [{"scia": "reaction"}]}}
    if E.GameState.recover_choice(s, 0, flt) == cara.id:       # il motore conosce la Scia
        assert core.candidati_recupero(s, 0, flt) == [cara.id]
    assert s.p[0].discard == [cara.id, cima.id]


def test_computer_stops_the_final_blow_when_it_can():
    """Se una difesa ferma il colpo che chiude la partita, il computer non ne sceglie una che lo lascia passare."""
    from app.avversario import Avversario, protetto
    casi, mz = 0, _due_mazzi()
    for n in range(12):
        s, ia = E.new_game(*mz[0], *mz[1], rules=core.dati().rules, seed=n), Avversario(seed=n)
        while not s.over:
            act, d = ia.act(s), 1 - s.active
            if act[0] == "parry" and s.combat.target() is None and s.alle_corde(d) and not protetto(s, d):
                esito = lambda x: s.outcome(*s.compute(s.combat.a, x[1], x[2], None)[:2], None, a_gems=s.combat.a)[0]
                if any(x[0] == "parry" and not esito(x) for x in s.legal_actions()):
                    casi += 1
                    assert not esito(act), (n, act)
            s.step(act)
    assert casi


def test_hand_limit_discard_is_the_players_choice():
    mz = _due_mazzi()
    s = E.new_game(*mz[0], *mz[1], rules=core.dati().rules, seed=4)
    s.log, pl = [], s.p[s.active]
    while len(pl.hand) < s.r.hand_limit + 2:
        pl.hand.append(pl.deck.pop())
    act, q = ("end",), s.active
    _, need = core.prova(s, act, [])
    assert need["tipo"] == "scarto" and set(need["cands"]) == set(pl.hand)
    tieni = max(pl.hand, key=lambda c: E.CARDS[c].cost)
    via = [c for c in dict.fromkeys(pl.hand) if c != tieni][:2]
    assert core.prova(s, act, via) == ([], None)
    core.esegui_con_scelte(s, act, via)
    assert tieni in s.p[q].hand and len(s.p[q].hand) == s.r.hand_limit and s.p[q].discard[-2:] == via
    assert sum(" scarta " in x for x in s.log) == 2


def _due_mazzi():
    return [(m["leader"], [c for c, k in m["carte"].items() for _ in range(k)]) for m in core.dati().riferimento[:2]]


def teardown_module():
    E.load_cards()          # the app loads the set into the engine: restore the default for the other tests


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            print("ok", k)
    teardown_module()


def test_no_undo_after_the_computer_has_chosen():
    """Tornare indietro dopo una scelta del computer farebbe vedere le sue gemme: non si può, come fra due persone."""
    import random
    st = core.Stanza("pronti", "Prova", True)
    st.scegli_pronto(0, core.dati().riferimento[0]["nome"])
    st.mulligan(0, [])
    m, rng, visti = st.partita, random.Random(3), 0
    for _ in range(400):
        s = m["s"]
        if s.over or m["attesa"]:
            break
        prima = len(m["mosse"])
        st.azione(0, m["versione"], rng.randrange(len(s.legal_actions())))
        if len(m["mosse"]) > prima + 1:
            visti += 1
            assert not st.annullabile(0)
    assert visti


def test_win_by_abandonment_only_when_the_other_is_gone():
    st = core.Stanza("pronti", "Anna")
    st.entra("Bruno")
    for i in (0, 1):
        st.scegli_pronto(i, core.dati().riferimento[i]["nome"])
    for i in (0, 1):
        st.mulligan(i, [])
    try:
        st.abbandono(0)
        assert False, "l'altro è collegato"
    except ValueError:
        pass
    st.posti[1].visto -= core.SPARITO + 1
    st.abbandono(0)
    s = st.partita["s"]
    assert s.over and s.winner == st.q_di(0)


def test_rematch_keeps_the_computer_deck_unless_asked():
    st = core.Stanza("pronti", "Anna", True)
    for altro in (False, False, True):
        st.scegli_pronto(0, core.dati().riferimento[0]["nome"])
        prima = next(p for p in st.posti if p.ia).mazzo
        st.mulligan(0, [])
        st.resa(0)
        st.rivincita(0, altro)
        dopo = next(p for p in st.posti if p.ia).mazzo
        assert altro or dopo == prima


def test_scia_lights_with_the_number_of_cards_the_rules_say():
    st = core.Stanza("pronti", "Anna", True)
    st.scegli_pronto(0, core.dati().riferimento[0]["nome"])
    st.mulligan(0, [])
    n = core.dati().rules.scia_profondita
    assert st.vista(0)["partita"]["regole"]["scia"] == n
    with open(os.path.join(os.path.dirname(core.__file__), "static", "regole.json"), encoding="utf-8") as f:
        chiavi = json.load(f)["chiavi"]
    if any(core.tipi_scia(c) for c in core.CARDS.values() if c.id in {x["id"] for x in core.dati().catalogo()["carte"]}):
        assert f"prime {n} carte" in chiavi["Scia"]          # dalla 1.4 nessuna carta ha più la Scia


def test_computer_does_not_waste_attack_gems():
    """Se un impegno colpisce chi non si difende, il computer non ne sceglie uno che fallisce comunque."""
    from app.avversario import Avversario
    from sim.v02 import engine
    rif, visti = core.dati().riferimento, 0
    mazzo = lambda m: (m["leader"], [c for c, k in m["carte"].items() for _ in range(k)])
    for seme in range(6):
        s, ia = engine.new_game(*mazzo(rif[seme]), *mazzo(rif[seme + 1]), rules=core.dati().rules, seed=seme), Avversario("normale", seme)
        while not s.over:
            act = ia.act(s)
            if s.phase == "pugno_att" and any(ia._riesce(s, k) for k in range(s.p[s.active].brace + 1)):
                visti += 1
                assert ia._riesce(s, act[1])
            s.step(act)
    assert visti


def test_annullata_prima_di_cominciare():
    """Sparisce chi ha creato la stanza: l'altro la libera senza errori, e chi torna non la rimette in piedi."""
    a = _api("/api/stanza", {"modalita": "costruito", "nome": "Ada"})
    b = _api("/api/entra", {"codice": a["codice"], "nome": "Zeno"})
    for g in (b, a):
        _api("/api/mazzo/pronto", {"codice": a["codice"], "token": g["token"], "nome": core.dati().riferimento[0]["nome"]})
    busta = _api("/api/stato", {"codice": a["codice"], "token": a["token"], "salvato": "-"}, "GET")["salvataggio"]["busta"]
    st = server.REG.get(a["codice"])
    st.posti[0].visto -= core.SPARITO + 1
    v = _api("/api/abbandono", {"codice": a["codice"], "token": b["token"]})
    assert v["io"] == 0 and v["fase"] == "preparazione"
    code, out = server.api("POST", "/api/riprendi", {}, {"busta": busta, "token": a["token"]})
    assert code == 403 and "annullata" in out["errore"]


def test_cambia_mazzo_dopo_un_riavvio():
    """Contro il computer: «Cambia mazzo», il server si riavvia, si sceglie il mazzo e si gioca."""
    a = _api("/api/stanza", {"modalita": "costruito", "nome": "Ada", "contro_ia": True})
    chi = {"codice": a["codice"], "token": a["token"]}
    nome = core.dati().riferimento[0]["nome"]
    _api("/api/mazzo/pronto", {**chi, "nome": nome})
    _api("/api/mulligan", {**chi, "carte": []})
    _api("/api/resa", chi)
    v = _api("/api/rivincita", {**chi, "altro": True, "salvato": "-"})
    server.REG.stanze.clear()
    _api("/api/riprendi", {"busta": v["salvataggio"]["busta"], "token": a["token"]})
    assert _api("/api/mazzo/pronto", {**chi, "nome": nome})["fase"] == "partita"


def test_lo_scarto_dalla_mano_non_viaggia_verso_l_altro():
    """Chi aspetta sa che l'altro sta scegliendo, non fra quali carte."""
    st = core.Stanza("pronti", "Anna")
    st.entra("Bea")
    for i in (0, 1):
        st.scegli_pronto(i, core.dati().riferimento[i]["nome"])
    for i in (0, 1):
        st.mulligan(i, [])
    m = st.partita
    i = next(i for i in (0, 1) if st.q_di(i) == m["s"].decider())
    q = st.q_di(i)
    mano = list(m["s"].p[q].hand)
    m["attesa"] = {"act": ("end",), "scelte": [], "domanda": {"q": q, "side": q, "fonte": "", "testo": "", "tipo": "scarto", "cands": mano}}
    assert core.vista_partita(st, i)["bersaglio"]["carte"] == mano
    for leggera in (False, True):
        b = core.vista_partita(st, 1 - i, leggera)["bersaglio"]
        assert b["tuo"] is False and not {"carte", "cands", "testo"} & set(b)


def test_chi_cambia_app_ha_piu_tempo_prima_dell_abbandono():
    a = _api("/api/stanza", {"modalita": "pronti", "nome": "Ada"})
    invito = server.api("GET", "/api/invito", {"codice": [a["codice"]]}, {})[1]
    assert invito == {"nome": "Ada", "modalita": "pronti", "piena": False}
    b = _api("/api/entra", {"codice": a["codice"], "nome": "Bea"})
    assert server.api("GET", "/api/invito", {"codice": [a["codice"]]}, {})[1]["piena"]
    assert server.api("GET", "/api/invito", {"codice": ["ZZZZZ"]}, {})[0] == 404
    st = server.REG.get(a["codice"])
    chiedi = lambda t, **x: server.api("GET", "/api/stato", {"codice": [a["codice"]], "token": [t["token"]], **x}, {})[1]
    chiedi(b, nascosto=["1"])
    st.posti[1].altrove -= core.ALTROVE + 1
    st.posti[1].visto -= core.SPARITO + 1
    g = chiedi(a)["giocatori"][1]
    assert g["altrove"] and not g["sparito"]
    st.posti[1].visto -= core.SPARITO_ALTROVE
    assert chiedi(a)["giocatori"][1]["sparito"]
    chiedi(b)
    g = chiedi(a)["giocatori"][1]
    assert not g["altrove"] and not g["sparito"]


def test_arena_mai_due_reliquie_nella_stessa_scelta():
    for seme in range(40):
        d = core.Draft(seme)
        d.scegli_leader(d.leader_offerta[0])
        while not d.completo:
            assert len(set(d.offerta)) == core.DRAFT_OFFERTA
            assert sum(core.CARDS[c].type == "relic" for c in d.offerta) <= 1
            d.scegli(d.offerta[seme % core.DRAFT_OFFERTA])


def test_legami_vengono_dai_dati_delle_carte():
    """Combo e sinergie: ogni ricerca trova almeno una carta e i casi tipici ci sono."""
    cat = core.dati().catalogo()
    carte = {c["id"]: c for c in cat["carte"]}

    def trova(w, c):
        return (w.get("tipo") in (None, c["tipo"]) and (not w.get("parola") or w["parola"] in c["parole"])
                and w.get("razza") in (None, c.get("razza"))
                and c["costo"] <= w.get("costo", 99) and (not w.get("offre") or w["offre"] in c["legami"]["offre"]))
    for x in cat["carte"] + cat["leader"]:
        for w in x["legami"]["cerca"]:
            assert any(trova(w, c) for c in carte.values()), (x["id"], w)
    furia = [w for w in carte["NER-016"]["legami"]["cerca"] if w.get("parola") == "furia" and not w.get("offre")]
    assert len(furia) == 1 and trova(furia[0], carte["ROS-019"]) and not trova(furia[0], carte["VER-008"])
    ripresa = next(w for w in carte["ROS-025"]["legami"]["cerca"] if w.get("dove") == "scarti")
    assert (ripresa["tipo"], ripresa["costo"]) == ("Reliquia", 2)
    assert "cicatrici" in carte["NER-012"]["legami"]["offre"]
    legate = [c for c in carte.values() if c["legami"]["cerca"] or c["legami"]["offre"]
              or any(trova(w, c) for x in cat["carte"] for w in x["legami"]["cerca"])]
    assert len(legate) > 0.6 * len(carte)


def _campo(leader="LDR-01"):
    """Una partita al turno di chi muove, con tavolo e mani vuote da riempire."""
    from sim.v02 import engine
    from app.avversario import Avversario
    m = [m for m in core.dati().riferimento][0]
    mazzo = [c for c, k in m["carte"].items() for _ in range(k)]
    s = engine.new_game(m["leader"], mazzo, m["leader"], mazzo, rules=core.dati().rules, seed=3)
    ia = Avversario(seed=1)
    while s.round < 4 or s.phase != "main":
        s.step(ia.act(s))
    for p in s.p:
        p.units[:], p.hand[:], p.relics[:], p.scars[:] = [], [], [], []
    s.risonati.clear()
    s.p[s.active].brace = 6
    return s, s.active


def _unita(s, q, cid, pronta=True):
    from sim.v02 import engine
    u = engine.Unit(s.next_uid, cid, pronta)
    s.next_uid += 1
    s.p[q].units.append(u)
    return u


def test_fa_risuonare_solo_se_cambia_qualcosa():
    s, q = _campo()
    s.p[q].hand[:] = ["Q35-ROS-11", "ROS-004"]
    u = _unita(s, q, "Q34-VER-04")
    assert core.risuonano(s, q) == []                       # Domaorsi è già dritto: raddrizzarlo non fa niente
    u.ready = False
    assert core.risuonano(s, q) == ["Q35-ROS-11"]           # solo la Tattica
    prima = core._impronta(s)
    assert core.risuonano(s, q) and core._impronta(s) == prima


def test_effetto_d_entrata_sprecato_e_voci_senza_cenere():
    s, q = _campo()
    s.p[q].hand[:] = ["Q35-VER-04", "ROS-004"]
    voce = lambda cid: next(core.etichetta(s, q, a) for a in s.legal_actions() if a[0] == "play" and a[1] == cid)
    assert voce("Q35-VER-04").get("vuota") and not voce("ROS-004").get("vuota")
    _unita(s, q, "VER-014", False)                          # un'Elfa ruotata, come l'Arpista: la Stirpe si accende
    assert not voce("Q35-VER-04").get("vuota")
    assert [len(core.modi(core.CARDS["Q35-ROS-11"].text)), any("Cenere" in x for x in core.modi(core.CARDS["Q35-ROS-11"].text))] == [2, False]


def test_il_computer_non_attizza_e_non_congeda_per_niente():
    from app.avversario import Avversario
    s, q = _campo()
    ia = Avversario(seed=1)
    s.p[q].hand[:] = ["NER-025", "ROS-004"]
    assert ("attizza", "NER-025") in [a[:2] for a in s.legal_actions()]
    assert "attizza" not in [a[0] for a in ia._sensate(s)]  # senza Cicatrici la sua Cenere non pesca
    forti = [_unita(s, q, "Q34-VER-04") for _ in range(5)]
    congedi = lambda acts: [a for a in acts if a[0] == "play" and len(a) > 4 and isinstance(a[4], tuple)]
    assert congedi(s.legal_actions()) and not congedi(ia._sensate(s))
    forti[0].ready = False
    assert congedi(ia._sensate(s))


def test_l_avversario_a_caso_non_ha_il_tuo_leader():
    for m in [m for m in core.dati().riferimento if m.get("gruppo") != "sfida"] * 5:
        st = core.Stanza("pronti", "A", contro_ia=True)
        p = st.posti[0]
        p.leader, p.carte, p.mazzo, p.pronto = m["leader"], dict(m["carte"]), m["nome"], True
        st._forse_inizia()
        assert next(x for x in st.posti if x.ia).leader != m["leader"]


def test_legami_del_leader_solo_da_risvegliato():
    cat = core.dati().catalogo()
    assert any(w.get("risv") for x in cat["leader"] for w in x["legami"]["cerca"])
    assert "riprende" in next(c for c in cat["carte"] if c["id"] == "ROS-025")["legami"]["offre"]


def test_il_fianco_in_difesa_non_chiede_un_bersaglio_inutile():
    s, q = _campo()
    s.p[q].hand[:] = []
    att = _unita(s, q, "ROS-004")
    for _ in range(2):
        _unita(s, q, "VER-014")                             # due Unità con Scudo: Stancarle sarebbe una scelta
    aiuto = _unita(s, 1 - q, "VER-014")                     # "+1 Forza; nel tuo turno, Stanca un'Unità con Scudo"
    s.step(("attack", att.uid))
    while s.phase != "fianco_def":
        s.step(("fianco", None))
    assert core.prova(s, ("fianco", aiuto.uid), [])[1] is None


def test_defence_names_what_each_reaction_lights_up_and_the_count_names_its_sources():
    """In difesa si sa quali carte risuonerebbero; nel conto ogni ritocco di chi difende ha il suo nome e i totali tornano."""
    from app.avversario import Avversario
    mz = [m for m in core.dati().riferimento if m["gruppo"] == "iniziale"]
    lista = lambda m: [c for c, k in m["carte"].items() for _ in range(k)]
    maera = next(m for m in mz if m["leader"] == "LDR-02")
    accese = 0
    for g in range(12):
        s = E.new_game(maera["leader"], lista(maera), mz[g % 6]["leader"], lista(mz[g % 6]), rules=core.dati().rules, seed=g, log=True)
        ia = [Avversario("normale", seed=g + i) for i in (0, 1)]
        while not s.over:
            act = ia[s.decider()].act(s)
            if act[0] == "parry":
                for reazione, chi in core.accendono(s, s.decider()).items():
                    assert E.CARDS[reazione].type == "reaction" and chi
                    accese += 1
                cb = s.combat
                prima, (cb.d, cb.react) = (cb.d, cb.react), act[1:]
                c = core.conto_scontro(s, cb, cb.a, act[1])
                cb.d, cb.react = prima
                if c:
                    assert sum(x["v"] or 0 for x in c["att"]) == c["fa"] and sum(x["v"] or 0 for x in c["dif"]) == c["db"], c
            core.passo(s, act)
        n = core.numeri_partita(s.log, 0)
        assert n["io"]["sconfitte"] + n["avv"]["sconfitte"] == sum(bool(re.search(r" è sconfitta|: sconfitta da un effetto", x)) for x in s.log)
    assert accese
    # il −2 di Maera ha il suo nome, con le gemme di Parata che chiede e non con una di meno
    s = E.new_game(mz[0]["leader"], lista(mz[0]), maera["leader"], lista(maera), rules=core.dati().rules, seed=1, log=True)
    if s.p[s.active].leader == "LDR-02":
        s.active = 1 - s.active
    s.round, s.phase, s.combat = 4, "pugno_def", E.Combat("L", None, None)
    detta = lambda n: {"t": "Maera", "v": -2} in core.conto_scontro(s, s.combat, 3, n)["att"]
    assert detta(2) and not detta(1)


def test_the_question_for_the_other_player_does_not_name_the_card():
    """Finché l'altro sceglie un bersaglio, a chi aspetta non si manda la carta che lo chiede: può venire dalla sua mano."""
    src = core.vista_partita
    a = _api("/api/stanza", {"nome": "A", "modalita": "pronti"})
    b = _api("/api/entra", {"nome": "B", "codice": a["codice"]})
    for x, m in zip((a, b), core.dati().riferimento):
        _api("/api/mazzo/pronto", {**x, "nome": m["nome"]})
    for x in (a, b):
        _api("/api/mulligan", {**x, "carte": []})
    st = server.REG.get(a["codice"])
    q = st.partita["s"].decider()
    uid = st.partita["s"].p[q].hand[0]
    st.partita["attesa"] = {"act": None, "scelte": [], "domanda": {"q": q, "side": q, "cands": [uid], "default": uid, "fonte": uid, "testo": "", "tipo": "scarto"}}
    mia, sua = src(st, st.partita["seats"][q])["bersaglio"], src(st, st.partita["seats"][1 - q])["bersaglio"]
    assert mia["fonte"] == uid and "fonte" not in sua and "cands" not in sua


def test_the_log_says_when_a_race_bonus_fires():
    """Quando la Stirpe di una carta cambia qualcosa, il registro lo dice; quando è spenta tace. Le Elfe spiegano la loro Risonanza."""
    lista = lambda m: [c for c, k in m["carte"].items() for _ in range(k)]
    mz = [m for m in core.dati().riferimento if m["gruppo"] == "iniziale"]
    for compagno in (True, False):
        s = E.new_game(mz[0]["leader"], lista(mz[0]), mz[1]["leader"], lista(mz[1]), rules=core.dati().rules, seed=1, log=True)
        q = s.active
        for p, cid in [(q, "VER-019")] * compagno + [(1 - q, "BLU-001"), (1 - q, "BLU-007")]:
            s.p[p].units.append(E.Unit(s.next_uid, cid, ready=True))
            s.next_uid += 1
        s.p[q].hand[:], s.p[q].brace = ["VER-005"], 3
        core.passo(s, next(a for a in s.legal_actions() if a[0] == "play" and a[1] == "VER-005"))
        assert any("attiva la Stirpe" in x for x in s.log) == compagno
        assert len(s.p[q].hand) == 2 * compagno             # una carta dalla Stirpe e una dal Richiamo
        assert "fire" not in s.__dict__
    assert core.riga_eco(E.CARDS["Q35-VER-11"].text) and core.riga_eco(E.CARDS["Q35-VER-14"].text)


def test_the_computer_on_the_ropes_still_takes_a_sure_hit():
    from app.avversario import Avversario
    lista = lambda m: [c for c, k in m["carte"].items() for _ in range(k)]
    mz = [m for m in core.dati().riferimento if m["gruppo"] == "iniziale"]
    for guardia, attacca in ((0, True), (2, False)):
        s = E.new_game(mz[0]["leader"], lista(mz[0]), mz[1]["leader"], lista(mz[1]), rules=core.dati().rules, seed=1, log=True)
        q = s.active
        s.round, me, op = 6, s.p[q], s.p[1 - q]
        me.scars, me.life, me.hand[:], me.l_ready = [[c, False, "attacco"] for c in me.life], [], [], False
        op.units[:], op.guard, op.life, me.brace = [], guardia, op.life[:1], s.guard_max(q)
        me.units[:] = [E.Unit(900, "VER-019", ready=True)]
        me.units[0].nuova = False
        assert any(a[0] == "attack" and a[1] == 900 for a in Avversario("normale", seed=1)._sensate(s)) == attacca


def test_the_second_player_is_told_when_the_extra_gem_comes():
    """I round annunciati nella mano iniziale sono quelli in cui il motore dà davvero la gemma in più."""
    r, m = core.dati().rules, core.dati().riferimento[0]
    lista = [c for c, k in m["carte"].items() for _ in range(k)]
    s = E.new_game(m["leader"], lista, m["leader"], lista, rules=r, seed=1)
    brace, chi, visti = {}, s.active, set()
    while not s.over and s.round <= 9:
        if s.phase == "main" and (s.round, s.active) not in visti:
            visti.add((s.round, s.active))
            brace[s.round, s.active] = s.p[s.active].brace
        s.step(next((a for a in s.legal_actions() if a[0] == "end"), s.legal_actions()[0]))
    in_piu = [n for n in range(1, 10) if brace[n, 1 - chi] > brace[n, chi]]
    assert in_piu == [n for n in core.gemme_secondo(r) if n < 10]


def test_unita_con_ingresso_a_scelta_un_azione_per_voce_e_domanda_corta():
    s, q = _campo()
    s.p[q].hand[:] = ["Q34-NER-04"]
    s.p[q].discard[:] = ["VER-005", "Q35-VER-14"]
    acts = [a for a in s.legal_actions() if a[0] == "play" and len(a) < 5]
    voci = [core.etichetta(s, q, a)["modo"] for a in acts]
    assert len(voci) == 2 and voci[0].startswith("Riprendi") and "pesca" in voci[1] and not any("Fianco" in v for v in voci)
    _, need = core.prova(s, acts[0], [])
    assert need["tipo"] == "recupero" and need["testo"] == voci[0]      # chiede quale carta con la sola voce scelta


def test_eco_si_gioca_dagli_scarti_con_i_suoi_modi():
    s, q = _campo()
    s.p[q].hand[:] = ["VER-012"]
    s.p[q].discard[:] = ["VER-005", "Q34-NER-04", "VER-012"]
    _unita(s, 1 - q, "BLU-001", True)
    voci = [(a, core.etichetta(s, q, a)) for a in s.legal_actions() if a[0] in ("play", "eco")]
    eco = [e for a, e in voci if a[0] == "eco"]
    assert {e["carta"] for e in eco} == {"VER-012", "Q34-NER-04"} and all(e["gruppo"] == "gioca" and e["costo"] == 3 for e in eco)
    assert sum(e["carta"] == "Q34-NER-04" for e in eco) == 2 and all(e.get("modo") for e in eco)      # anche con Eco si sceglie la voce
    assert not any(e.get("eco") for a, e in voci if a[0] == "play")
    s.log = s.log or []
    k = len(s.log)
    core.passo(s, next(a for a, e in voci if e.get("eco") and e["carta"] == "VER-012" and e["bersaglio"]))
    assert [e["t"] for e in core.eventi(s.log, q, k)][:2] == ["eco", "gioca"]
    assert "VER-012" not in s.p[q].discard and s.p[q].deck[0] == "VER-012" and not any(a[0] == "eco" for a in s.legal_actions())


def test_richiamo_pesca_solo_con_poche_carte_in_mano():
    for altre, pesca in ((4, True), (5, False)):
        s, q = _campo()
        s.log = []
        s.p[q].hand[:] = ["ROS-015"] + ["VER-005"] * altre
        _unita(s, q, "ROS-011", True)
        mazzo = len(s.p[q].deck)
        core.passo(s, next(a for a in s.legal_actions() if a[0] == "play" and a[1] == "ROS-015" and "brucia" not in a))
        assert (mazzo - len(s.p[q].deck) == 1) is pesca
        righe = [x["testo"] for x in core.cronaca(s.log, ["Anna", "Anna"], q)]
        assert ("Richiamo: Anna paga 1 gemma in meno e pesca 1 carta" in righe) is pesca
        assert core.vista_giocatore(s, q, True)["costo_mano"] == {}


def test_una_partita_salvata_con_un_altra_versione_non_riprende():
    st = core.Stanza("pronti", "Anna", contro_ia=True)
    assert core.Stanza.riprendi(st.salva())
    d = st.salva()
    d["partita"] = {"gioco": "1.4"}
    with pytest.raises(ValueError, match="aggiornato"):
        core.Stanza.riprendi(d)


def test_richiamo_il_costo_scontato_e_quello_che_si_paga():
    s, q = _campo()
    s.log = []
    s.p[q].hand[:] = ["ROS-005", "ROS-011", "ROS-015", "VER-005"]
    assert core.vista_giocatore(s, q, True)["costo_mano"] == {}
    _unita(s, q, "ROS-011", True)
    assert core.vista_giocatore(s, q, True)["costo_mano"] == {"ROS-005": 0, "ROS-011": 1, "ROS-015": 2}
    for act in [a for a in s.legal_actions() if a[0] == "play"]:             # l'etichetta dice sempre quello che si paga
        c = s.clone()
        prima = c.p[q].brace
        c.step(act)
        if c.phase == "brucia":
            c.step(c.legal_actions()[0])
        assert core.etichetta(s, q, act)["costo"] == prima - c.p[q].brace, act
    core.passo(s, next(a for a in s.legal_actions() if a[0] == "play" and a[1] == "ROS-015"))
    assert "Richiamo: Anna paga 1 gemma in meno e pesca 1 carta" in [x["testo"] for x in core.cronaca(s.log, ["Anna", "Anna"], q)]
    assert core.vista_giocatore(s, q, True)["costo_mano"] == {}
