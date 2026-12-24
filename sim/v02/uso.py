"""Uso di carte e meccaniche (1.1, Q-040): quali carte si giocano, quali restano in mano,
quanto pesano sulla vittoria, e quanto si usano le meccaniche del nucleo.

    python3 -m sim.v02.uso --carte SET.json --mazzi MAZZI.json --ia semplice --incroci 200 --out DIR
    python3 -m sim.v02.uso ... --solo-rif            # solo le liste rif_
    python3 -m sim.v02.uso --da DIR/partite.pkl      # rifà il report da partite già giocate

Per carta (somma delle due parti di ogni partita):
- `pescate`: copie viste (mano iniziale compresa), `giocate`: copie giocate (Reazioni comprese);
- `% giocata` = giocate / pescate;
- `V gioc.`: vittorie nelle partite in cui la parte l'ha giocata almeno una volta;
- `V ferma`: vittorie nelle partite in cui l'ha pescata ma non giocata;
- `Δ` = V gioc. − V ferma (indicativo: chi vince gioca di più, ma confronta carte simili).
Solo lettura: non cambia le partite."""
import argparse
import json
import os
import time
from collections import defaultdict

from . import decks as D
from . import engine
from . import run as R


def pct(k, n):
    return 100.0 * k / n if n else float("nan")


def side_rows(recs):
    """One row per (game, side): deck, won, drawn, played, stats slice."""
    for r in recs:
        st = r["stats"]
        for q in (0, 1):
            played = dict(st["cards_played"][q])
            for k, v in st.get("react_by", [{}, {}])[q].items():
                cid = k.split("|")[0]
                played[cid] = played.get(cid, 0) + v
            yield {"deck": D.label(r["decks"][q]), "won": r["winner"] == q, "drawn": st["drawn"][q],
                   "played": played, "q": q, "r": r}


def card_table(recs, decks):
    lists = {}
    for ref in decks:
        path, _, name = ref.partition("#")
        for d in json.load(open(path, encoding="utf-8"))["mazzi"]:
            if d["name"] == name:
                lists[name] = d["cards"]
    copies = defaultdict(int)
    in_decks = defaultdict(set)
    for name, cards in lists.items():
        for c in cards:
            copies[c] += 1
            in_decks[c].add(name)
    agg = defaultdict(lambda: {"pesc": 0, "gioc": 0, "g_n": 0, "g_w": 0, "f_n": 0, "f_w": 0})
    for row in side_rows(recs):
        for cid, n in row["drawn"].items():
            a = agg[cid]
            a["pesc"] += n
            p = row["played"].get(cid, 0)
            a["gioc"] += min(p, n) if p else 0
            if p:
                a["g_n"] += 1
                a["g_w"] += row["won"]
            else:
                a["f_n"] += 1
                a["f_w"] += row["won"]
    out = []
    for cid, a in agg.items():
        if cid not in engine.CARDS:
            continue
        rate = 100.0 * a["gioc"] / a["pesc"] if a["pesc"] else float("nan")
        vg = pct(a["g_w"], a["g_n"])
        vf = pct(a["f_w"], a["f_n"])
        out.append({"id": cid, "copie": copies.get(cid, 0), "mazzi": len(in_decks.get(cid, ())),
                    "pesc": a["pesc"], "gioc": a["gioc"], "rate": rate, "vg": vg, "vf": vf,
                    "gn": a["g_n"], "fn": a["f_n"],
                    "delta": (vg - vf) if a["g_n"] >= 20 and a["f_n"] >= 20 else float("nan")})
    out.sort(key=lambda x: x["rate"])
    return out


def stirpe_table(recs, decks=()):
    """Q-035 giro 8: per razza, copie di Unità nelle liste, volte in cui una Stirpe ha contato, % accesa; e per carta.
    Restituisce (razze, carte): razze[r] = {"unita", "accesa", "spenta", "pct"}, carte[cid] = {"razza", "accesa", "spenta", "pct"}."""
    races = defaultdict(lambda: {"unita": 0, "accesa": 0, "spenta": 0})
    cards = defaultdict(lambda: {"razza": "", "accesa": 0, "spenta": 0})
    for ref in decks:
        path, _, name = ref.partition("#")
        for d in json.load(open(path, encoding="utf-8"))["mazzi"]:
            if d["name"] == name:
                for cid in d["cards"]:
                    c = engine.CARDS.get(cid)
                    if c is not None and c.type == "unit" and c.race:
                        races[c.race]["unita"] += 1
    for r in recs:
        for q in (0, 1):
            for key, v in r["stats"].get("stirpe", [{}, {}])[q].items():
                race, cid, state = key.split("|")
                races[race][state] += v
                cards[cid]["razza"] = race
                cards[cid][state] += v
    for d in list(races.values()) + list(cards.values()):
        d["pct"] = pct(d["accesa"], d["accesa"] + d["spenta"])
    return dict(races), dict(cards)


def mech_table(recs):
    """Per deck, per game: how much each core mechanic is used."""
    per = defaultdict(lambda: defaultdict(float))
    games = defaultdict(int)
    for r in recs:
        st = r["stats"]
        for q in (0, 1):
            k = D.label(r["decks"][q])
            g = per[k]
            games[k] += 1
            g["V"] += r["winner"] == q
            g["rim"] += st["rim_used"][q]
            g["reaz"] += sum(st.get("react_by", [{}, {}])[q].values())
            g["reaz_cic"] += sum(v for kk, v in st.get("react_by", [{}, {}])[q].items() if kk.endswith("|scar"))
            g["guard_st"] += st["guard_stored"][q]
            g["guard_us"] += st["pugno_def"][q][3]
            g["att_gems"] += st["pugno_att"][q][3]
            g["attacks"] += st["attacks"][q]
            g["l_att"] += st["leader_attacks"][q]
            g["hunt"] += st["hunt"][q]
            g["opp"] += st["opposed"][1 - q]                    # opposizioni fatte da q (indice = attaccante)
            g["vita_costi"] += st["life_costs"][q]
            g["vita_persa"] += sum(st["lives_lost"][q].values())
            g["ferita"] += st.get("ferita_gemme", [0, 0])[q]
            g["slancio"] += st.get("slancio_gemme", [0, 0])[q]
            g["cic_spese"] += st.get("cicatrici_spese", [0, 0])[q]
            g["recuperi"] += st.get("recovers", [0, 0])[q]
            g["spezza"] += sum(st.get("spezza", [{}, {}])[q].values())
            g["r_scontate"] += st.get("reazioni_scontate", [0, 0])[q]
            g["setacci"] += st.get("setacci", [0, 0])[q]
            g["congedi"] += st.get("congedi", [0, 0])[q]
            g["attizza_sola"] += st.get("attizza_sola", [0, 0])[q]          # Q-035 giro 5
            g["scia_on"] += st.get("scia", [{}, {}])[q].get("accesa", 0)
            g["fianco"] += sum(st.get("fianco", [{}, {}])[q].values())          # Q-035
            g["risonanze"] += sum(st.get("risonanze", [{}, {}])[q].values())
            g["cenere"] += sum(st.get("cenere", [{}, {}])[q].values())
            for k, v in st.get("stirpe", [{}, {}])[q].items():      # Q-035 giro 8
                g["stirpe_on" if k.endswith("|accesa") else "stirpe_off"] += v
            g["giocate"] += sum(st["cards_played"][q].values())
            g["turni_g"] += st["turns"][q]
            for k, v in st.get("scia", [{}, {}])[q].items():    # Q-034 giro 11: per tipo ("unit:accesa", ...)
                if ":" in k:
                    g["scia_" + k] += v
            g["scia_off"] += st.get("scia", [{}, {}])[q].get("spenta", 0)
            g["unit_pl"] += sum(v for cid, v in st["cards_played"][q].items()
                                if cid in engine.CARDS and engine.CARDS[cid].type == "unit")
            g["sacr"] += st["sacrifices"][q]
            g["rimoz"] += st["removals"][q]
            g["persa"] += st.get("brace_persa", [0, 0])[q]
            g["presa"] += st.get("brace_presa", [0, 0])[q]
            g["turni"] += st["turns"][q]
            rt = st["ritmo"][q]
            g["vuoti"] += rt.get("turni", 0) - rt.get("giocata", 0)
            g["vuoti_carta"] += rt.get("turni", 0) - rt.get("giocata_carta", rt.get("giocata", 0))
            g["r13"] += rt.get("r13", 0)
            g["r13_vuoti"] += rt.get("r13", 0) - rt.get("r13_attivo", 0)
            g["unit_turns"] += st["unit_turns"][q]
            g["unit_idle"] += st["unit_idle"][q]
            g["crep"] += r["end_reason"] == "crepuscolo"
            g["rounds"] += r["rounds"]
            g["relic"] += sum(v for cid, v in st["cards_played"][q].items()
                              if cid in engine.CARDS and engine.CARDS[cid].type == "relic")
            g["tactic"] += sum(v for cid, v in st["cards_played"][q].items()
                               if cid in engine.CARDS and engine.CARDS[cid].type == "tactic")
    return per, games


def render(recs, decks, title, agent):
    n = len(recs)
    cards = card_table(recs, decks)
    per, games = mech_table(recs)
    names = {}
    try:
        nomi = json.load(open(os.environ.get("NOMI", "/mnt/project-files/tcg/set/v1.0/nomi_v1.0.json"), encoding="utf-8"))
        names = dict(nomi.get("carte", {}))
    except Exception:
        pass
    for cid, c in engine.CARDS.items():                # Q-034: il nome scritto nel set caricato vale più del file dei nomi
        if getattr(c, "name", None) and c.name != cid:
            names[cid] = c.name
    L = [f"# {title}", "", f"- IA {agent}, {n} partite (incroci), mazzi: {', '.join(D.label(d) for d in decks)}", ""]
    L += ["## Meccaniche, per partita del mazzo", "",
          "| Mazzo | V% | Rimarginare | Reazioni (da Cicatrice) | Guardia formata / impegnata | Gemme impegnate in attacco | "
          "Attacchi (Leader) | Caccia | Opposizioni | Costi in Vita | Brace persa / presa | Turni senza carte | "
          "R1–3 senza azioni | Unità ferme | Reliquie / Tattiche | Crepuscolo | Round |",
          "|" + "---|" * 17]
    tot = defaultdict(float)
    for k in sorted(per):
        g, m = per[k], games[k]
        for kk, v in g.items():
            tot[kk] += v
        L.append(_mrow(k, g, m))
    L.append(_mrow("**tutti**", tot, sum(games.values())))
    L += ["", "## Carte (ordinate per % giocata)", "",
          "| ID | Nome | Tipo | Costo | Copie nei mazzi | Pescate | % giocata | V gioc. (n) | V ferma (n) | Δ |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for c in cards:
        cc = engine.CARDS[c["id"]]
        delta = "" if c["delta"] != c["delta"] else f"{c['delta']:+.0f}"
        L.append(f"| {c['id']} | {names.get(c['id'], '')} | {cc.type} | {cc.cost} | {c['copie']} ({c['mazzi']}) | {c['pesc']} | "
                 f"{c['rate']:.0f} | {c['vg']:.0f} ({c['gn']}) | {c['vf']:.0f} ({c['fn']}) | {delta} |")
    return "\n".join(L) + "\n", cards, per, games


def _mrow(k, g, m):
    f = lambda key: g[key] / m if m else 0
    gu = 100 * g["guard_us"] / g["guard_st"] if g["guard_st"] else 0
    pr = 100 * g["persa"] / g["presa"] if g["presa"] else 0
    vt = 100 * g["vuoti"] / g["turni"] if g["turni"] else 0
    r13 = 100 * g["r13_vuoti"] / g["r13"] if g["r13"] else 0
    idle = 100 * g["unit_idle"] / g["unit_turns"] if g["unit_turns"] else 0
    return (f"| {k} | {100 * f('V'):.0f} | {f('rim'):.2f} | {f('reaz'):.2f} ({f('reaz_cic'):.2f}) | "
            f"{f('guard_st'):.1f} / {f('guard_us'):.1f} ({gu:.0f}%) | {f('att_gems'):.1f} | {f('attacks'):.1f} ({f('l_att'):.1f}) | "
            f"{f('hunt'):.2f} | {f('opp'):.1f} | {f('vita_costi'):.2f} | {pr:.0f}% | {vt:.0f}% | {r13:.0f}% | {idle:.0f}% | "
            f"{f('relic'):.2f} / {f('tactic'):.2f} | {100 * f('crep'):.0f}% | {f('rounds'):.1f} |")


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--carte")
    p.add_argument("--mazzi", nargs="*")
    p.add_argument("--variante", default="V10")
    p.add_argument("--ia", default="semplice")
    p.add_argument("--incroci", type=int, default=100)
    p.add_argument("--seed", type=int, default=40)
    p.add_argument("--solo-rif", action="store_true")
    p.add_argument("--out", default="reports/v02/uso")
    p.add_argument("--titolo", default="Uso di carte e meccaniche")
    a = p.parse_args(argv)
    R.CARTE[0] = os.path.abspath(a.carte) if a.carte else None
    R.use_cards(R.CARTE[0])
    decks = D.expand(a.mazzi)
    if a.solo_rif:
        decks = [d for d in decks if "#rif_" in d]
    os.makedirs(a.out, exist_ok=True)
    jobs = R.cross_jobs(a.variante, a.ia, a.incroci, decks, a.seed)
    t = time.time()
    recs = R.run_jobs(jobs, ckpt=os.path.join(a.out, "partite.ckpt"))
    for r in recs:
        r["log"] = None
    text, *_ = render(recs, decks, a.titolo, a.ia)
    text = text.replace("\n\n", f"\n\n- variante {a.variante}, {time.time() - t:.0f}s\n\n", 1)
    with open(os.path.join(a.out, "uso.md"), "w", encoding="utf-8") as f:
        f.write(text)
    print(os.path.join(a.out, "uso.md"))


if __name__ == "__main__":
    main()
