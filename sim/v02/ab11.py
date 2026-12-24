"""A/B appaiato per la 1.1 (Q-032): ogni braccio è regole + carte + mazzi, stesse partite (stessi semi).

    python3 -m sim.v02.ab11 --bracci A=bracci/base.json B=bracci/rim0.json --ia semplice --incroci 200 --out DIR

Un file braccio è {"regole": preset o file, "carte": file del set, "mazzi": file dei mazzi, "solo_rif": true}.
Le liste si abbinano per nome fra i bracci (un braccio può cambiare una lista tenendone il nome).
Il report dà, per braccio: vittorie per Leader, somma delle distanze dalla fascia 45–55, durata,
round 13+, Crepuscolo, vittorie entro il R5, e l'uso delle meccaniche (sim.v02.uso)."""
import argparse
import json
import os
import random
import statistics
import time
from collections import defaultdict

from . import decks as D
from . import run as R
from . import uso as U


def load_arm(spec):
    if os.path.exists(spec):
        with open(spec, encoding="utf-8") as f:
            return json.load(f)
    raise ValueError(f"braccio sconosciuto: {spec}")


def arm_decks(arm):
    path = arm["mazzi"]
    with open(path, encoding="utf-8") as f:
        ms = json.load(f)["mazzi"]
    out = [(m["name"], m["leader"]) for m in ms if not arm.get("solo_rif", True) or m["name"].startswith("rif_")]
    return [f"{path}#{n}" for n, _ in out], dict(out)


def run_arm(arm, agent, games, seed, out, tag):
    R.CARTE[0] = os.path.abspath(arm["carte"])
    R.use_cards(R.CARTE[0])
    decks, leaders = arm_decks(arm)
    jobs = R.cross_jobs(arm.get("regole", "V10"), agent, games, decks, seed)
    recs = R.run_jobs(jobs, ckpt=os.path.join(out, f"{tag}.ckpt"))
    for r in recs:
        r["log"] = None
    return recs, decks, leaders


def leader_wins(recs, leaders):
    w, n = defaultdict(int), defaultdict(int)
    for r in recs:
        for q in (0, 1):
            ld = leaders[D.label(r["decks"][q])]
            n[ld] += 1
            w[ld] += r["winner"] == q
    return {ld: 100.0 * w[ld] / n[ld] for ld in sorted(n)}, n


def dist(wins):
    return sum(max(0, 45 - v) + max(0, v - 55) for v in wins.values())


def summary(recs):
    n = len(recs)
    rounds = [r["rounds"] for r in recs]
    win_rounds = [r["rounds"] for r in recs if r["winner"] is not None]
    return {"n": n, "media": statistics.mean(rounds), "mediana": statistics.median(rounds),
            "r13": 100.0 * sum(x >= 13 for x in rounds) / n,
            "crep": 100.0 * sum(r["end_reason"] == "crepuscolo" for r in recs) / n,
            "r5": 100.0 * sum(x <= 5 for x in win_rounds) / n,
            "loop": sum(r["end_reason"] == "loop" for r in recs),
            "g1": 100.0 * sum(r["winner"] == 0 for r in recs) / n}


def paired_ci(xa, xb, reps=400, seed=0):
    rng = random.Random(seed)
    pairs = list(zip(xa, xb))
    boots = sorted(statistics.mean(b - a for a, b in rng.choices(pairs, k=len(pairs))) for _ in range(reps))
    return statistics.mean(b - a for a, b in pairs), boots[int(reps * .025)], boots[int(reps * .975) - 1]


def mech_totals(recs):
    per, games = U.mech_table(recs)
    tot = defaultdict(float)
    for k, g in per.items():
        for kk, v in g.items():
            tot[kk] += v
    m = sum(games.values())
    f = lambda key: tot[key] / m
    return {
        "Rimarginare per partita": f("rim"),
        "Reazioni per partita": f("reaz"),
        "Reazioni da Cicatrice per partita": f("reaz_cic"),
        "Guardia impegnata / formata %": 100 * tot["guard_us"] / max(1, tot["guard_st"]),
        "Gemme impegnate in attacco per partita": f("att_gems"),
        "Attacchi per partita": f("attacks"),
        "Attacchi del Leader per partita": f("l_att"),
        "Opposizioni per partita": f("opp"),
        "Brace persa %": 100 * tot["persa"] / max(1, tot["presa"]),
        "Turni senza carte giocate %": 100 * tot["vuoti"] / max(1, tot["turni"]),
        "Turni senza carte giocate, senza contare l'Attizzare da solo % (Q-035 giro 5)": 100 * tot["vuoti_carta"] / max(1, tot["turni"]),
        "Attizzare senza giocata per partita (Q-035 giro 5)": f("attizza_sola"),
        "Turni R1–3 senza azioni %": 100 * tot["r13_vuoti"] / max(1, tot["r13"]),
        "Unità ferme (M6) %": 100 * tot["unit_idle"] / max(1, tot["unit_turns"]),
        "Vita pagata come costo per partita": f("vita_costi"),
        "Vita persa per partita (tutte le cause)": f("vita_persa"),
        "Gemme da ferita per partita (Q-033)": f("ferita"),
        "Gemme da slancio per partita (Q-033)": f("slancio"),
        "Cicatrici spese come gemma per partita (Q-033)": f("cic_spese"),
        "Recuperi dagli Scarti per partita (Q-034)": f("recuperi"),
        "Setacci per partita (Q-034)": f("setacci"),
        "Congedi per partita (Q-034)": f("congedi"),
        "Carte con Scia giocate accese per partita (Q-034)": f("scia_on"),
        "Carte con Scia giocate spente per partita (Q-034)": f("scia_off"),
        **{f"Scia {n} accesa % (Q-034 giro 11)": 100 * tot[f"scia_{t}:accesa"] / max(1, tot[f"scia_{t}:accesa"] + tot[f"scia_{t}:spenta"])
           for t, n in (("unit", "Unità"), ("tactic", "Tattica"), ("relic", "Reliquia"), ("reaction", "Reazione"))},
        "Reliquie spezzate per partita (Q-034)": f("spezza"),
        "Fianco per partita (Q-035)": f("fianco"),
        "Risonanze per partita (Q-035)": f("risonanze"),
        "Cenere per partita (Q-035)": f("cenere"),
        "Carte giocate per turno (Q-035)": tot["giocate"] / max(1, tot["turni_g"]),
        "Stirpe che conta per partita (Q-035 giro 8)": f("stirpe_on") + f("stirpe_off"),
        "Stirpe accesa % (Q-035 giro 8)": 100 * tot["stirpe_on"] / max(1, tot["stirpe_on"] + tot["stirpe_off"]),
        "Reazioni pagate anche con una Cicatrice per partita (Q-034)": f("r_scontate"),
        "Unità sulle carte giocate % (Q-034)": 100 * tot["unit_pl"] / max(1, tot["unit_pl"] + tot["reaz"] + tot["relic"] + tot["tactic"]),
        "Reliquie giocate per partita": f("relic"),
        "Tattiche giocate per partita": f("tactic"),
    }


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--bracci", nargs="+", required=True, help="NOME=file.json")
    p.add_argument("--ia", default="semplice")
    p.add_argument("--incroci", type=int, default=200)
    p.add_argument("--seed", type=int, default=41)
    p.add_argument("--out", required=True)
    p.add_argument("--carte-traccia", default="", help="ID di carte di cui riportare % giocata e Δ")
    a = p.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    res = {}
    t0 = time.time()
    for item in a.bracci:
        name, _, spec = item.partition("=")
        arm = load_arm(spec)
        recs, decks, leaders = run_arm(arm, a.ia, a.incroci, a.seed, a.out, name)
        wins, n = leader_wins(recs, leaders)
        res[name] = {"spec": spec, "arm": arm, "recs": recs, "wins": wins, "sum": summary(recs),
                     "mech": mech_totals(recs), "decks": decks,
                     "cards": {c["id"]: c for c in U.card_table(recs, decks)}}
    names = list(res)
    A = res[names[0]]
    L = [f"# A/B 1.1: {' vs '.join(names)}", "",
         f"IA `{a.ia}`, {a.incroci} partite per incrocio, seed {a.seed}, {len(A['recs'])} partite per braccio, "
         f"{time.time() - t0:.0f}s.", ""]
    for nm in names:
        L.append(f"- **{nm}**: `{res[nm]['spec']}` → {json.dumps(res[nm]['arm'], ensure_ascii=False)}")
    L += ["", "## Leader (vittorie %)", "", "| Leader | " + " | ".join(names) + " | " +
          " | ".join(f"{nm} − {names[0]}" for nm in names[1:]) + " |", "|---" * (1 + 2 * len(names) - 1) + "|"]
    for ld in A["wins"]:
        row = [f"{res[nm]['wins'].get(ld, float('nan')):.1f}" for nm in names]
        row += [f"{res[nm]['wins'].get(ld, float('nan')) - A['wins'][ld]:+.1f}" for nm in names[1:]]
        L.append(f"| {ld} | " + " | ".join(row) + " |")
    L.append("| **distanza da 45–55** | " + " | ".join(f"{dist(res[nm]['wins']):.1f}" for nm in names) + " |" +
             " |" * (len(names) - 1))
    L += ["", "## Ritmo", "", "| Metrica | " + " | ".join(names) + " |", "|---" * (1 + len(names)) + "|"]
    for key, lab in (("media", "Durata media"), ("mediana", "Durata mediana"), ("r13", "Round 13+ %"),
                     ("crep", "Chiuse dal Crepuscolo %"), ("r5", "Vinte entro il R5 %"), ("g1", "G1 vince %"),
                     ("loop", "Non concluse")):
        L.append(f"| {lab} | " + " | ".join(f"{res[nm]['sum'][key]:.2f}" if isinstance(res[nm]['sum'][key], float)
                                             else str(res[nm]['sum'][key]) for nm in names) + " |")
    if len(names) > 1:
        ra = [r["rounds"] for r in A["recs"]]
        for nm in names[1:]:
            d, lo, hi = paired_ci(ra, [r["rounds"] for r in res[nm]["recs"]])
            L.append(f"| Δ durata {nm} − {names[0]} [IC 95%] | {d:+.2f} [{lo:+.2f}, {hi:+.2f}] |" + " |" * (len(names) - 1))
    L += ["", "## Meccaniche", "", "| Metrica | " + " | ".join(names) + " |", "|---" * (1 + len(names)) + "|"]
    for key in A["mech"]:
        L.append(f"| {key} | " + " | ".join(f"{res[nm]['mech'][key]:.2f}" for nm in names) + " |")
    st = {nm: U.stirpe_table(res[nm]["recs"], res[nm]["decks"]) for nm in names}     # Q-035 giro 8
    L += ["", "## Stirpe per razza (Unità nelle liste; volte che conta per partita; % accesa)", "",
          "| Razza | " + " | ".join(names) + " |", "|---" * (1 + len(names)) + "|"]
    for race in sorted(set().union(*(st[nm][0] for nm in names))):
        cells = []
        for nm in names:
            d = st[nm][0].get(race)
            n = len(res[nm]["recs"])
            cells.append("—" if d is None else f"{d['unita']} Unità; {(d['accesa'] + d['spenta']) / n:.2f}; "
                         + ("—" if d["pct"] != d["pct"] else f"{d['pct']:.0f}%"))
        L.append(f"| {race} | " + " | ".join(cells) + " |")
    L += ["", "## Stirpe per carta (% accesa, volte)", "", "| Braccio | Carte |", "|---|---|"]
    for nm in names:
        cs = sorted(st[nm][1].items(), key=lambda kv: (kv[1]["razza"], kv[0]))
        L.append(f"| {nm} | " + ", ".join(f"{cid} ({d['razza']}) {d['pct']:.0f}% di {d['accesa'] + d['spenta']}"
                                          for cid, d in cs) + " |")
    track = [x for x in a.carte_traccia.split(",") if x]
    if track:
        L += ["", "## Carte tracciate (% giocata; Δ vittorie giocata − ferma)", "", "| Carta | " + " | ".join(names) + " |",
              "|---" * (1 + len(names)) + "|"]
        for cid in track:
            cells = []
            for nm in names:
                c = res[nm]["cards"].get(cid)
                cells.append("—" if c is None else f"{c['rate']:.0f}% ({c['delta']:+.0f})" if c["delta"] == c["delta"]
                             else f"{c['rate']:.0f}%")
            L.append(f"| {cid} | " + " | ".join(cells) + " |")
    L += ["", "## Carte che vincono più del 60% quando giocate (almeno 40 partite con la carta giocata)", "",
          "| Braccio | Carte (vittorie giocata %, Δ giocata − ferma) |", "|---|---|"]
    for nm in names:                                    # Q-035 giro 5
        hot = sorted((c for c in res[nm]["cards"].values() if c["gn"] >= 40 and c["vg"] == c["vg"] and c["vg"] > 60),
                     key=lambda c: -c["vg"])
        L.append(f"| {nm} | " + (", ".join(f"{c['id']} {c['vg']:.0f}% ({c['delta']:+.0f})" if c["delta"] == c["delta"]
                                           else f"{c['id']} {c['vg']:.0f}%" for c in hot) or "nessuna") + " |")
    text = "\n".join(L) + "\n"
    with open(os.path.join(a.out, "ab.md"), "w", encoding="utf-8") as f:
        f.write(text)
    print(text)


if __name__ == "__main__":
    main()
