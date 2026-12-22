"""Vaglio delle carte fuori dalle liste (1.1, Q-032): una carta X entra in una lista ospite al posto di Y
(stesse copie), e si confronta la lista ospite contro le altre liste rif_ con gli stessi semi.

    python3 -m sim.v02.vaglio11 --prove prove.json --ia semplice --incroci 200 --out DIR

prove.json: [{"x": "ROS-022", "ospite": "rif_LDR01_puntata_e_preda", "via": ["ROS-021", "ROS-021"]}, ...]
`carte` (facoltativo, per prova o globale) è un file di carte: serve a provare una versione ritoccata di X.
Δ = vittorie della lista ospite con X − senza X (punti), con IC 95% appaiato per partita."""
import argparse
import json
import os
import random
import statistics
import tempfile

from . import run as R

SET = "/mnt/project-files/tcg/set/v1.0"


def host_jobs(spec, agent, games, host_ref, others, seed0):
    jobs = []
    for k, o in enumerate(others):
        for g in range(games):
            s = seed0 * 1_000_000 + 10_000 * k + g
            jobs.append((((host_ref, o) if g % 2 == 0 else (o, host_ref)), (agent, agent), spec, s, False))
    return jobs


def host_score(recs, host_ref):
    return [1.0 if r["winner"] is not None and r["decks"][r["winner"]] == host_ref else 0.0 for r in recs]


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--prove", required=True)
    p.add_argument("--carte", default=os.path.join(SET, "set_v1.0.json"))
    p.add_argument("--mazzi", default=os.path.join(SET, "mazzi_v1.0.json"))
    p.add_argument("--variante", default="V10")
    p.add_argument("--ia", default="semplice")
    p.add_argument("--incroci", type=int, default=200)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--out", required=True)
    a = p.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    prove = json.load(open(a.prove, encoding="utf-8"))
    ms = json.load(open(a.mazzi, encoding="utf-8"))["mazzi"]
    rif = [m["name"] for m in ms if m["name"].startswith("rif_")]
    cache = {}
    L = [f"# Vaglio carte 1.1, IA `{a.ia}`, {a.incroci} partite per incrocio, seed {a.seed}", "",
         "| X | ospite | via | V ospite senza X | con X | Δ [IC 95%] |", "|---|---|---|---|---|---|"]
    tmpdir = tempfile.mkdtemp(prefix="vaglio_")
    for i, pr in enumerate(prove):
        carte = os.path.abspath(pr.get("carte", a.carte))
        R.CARTE[0] = carte
        R.use_cards(carte)
        host = pr["ospite"]
        others = [f"{a.mazzi}#{n}" for n in rif if n != host]
        key = (host, carte)
        if key not in cache:
            base = R.run_jobs(host_jobs(a.variante, a.ia, a.incroci, f"{a.mazzi}#{host}", others, a.seed))
            cache[key] = host_score(base, f"{a.mazzi}#{host}")
        sa = cache[key]
        hm = json.loads(json.dumps(next(m for m in ms if m["name"] == host)))
        for y in pr["via"]:
            hm["cards"].remove(y)
        hm["cards"] += [pr["x"]] * len(pr["via"])
        path = os.path.join(tmpdir, f"p{i}.json")
        json.dump({"mazzi": [hm]}, open(path, "w", encoding="utf-8"))
        ref = f"{path}#{host}"
        recs = R.run_jobs(host_jobs(a.variante, a.ia, a.incroci, ref, others, a.seed))
        sb = host_score(recs, ref)
        d = [y - x for x, y in zip(sa, sb)]
        rng = random.Random(i)
        boots = sorted(statistics.mean(rng.choices(d, k=len(d))) for _ in range(400))
        L.append(f"| {pr['x']}{' (' + os.path.basename(os.path.dirname(carte)) + ')' if 'carte' in pr else ''} | {host} | "
                 f"{', '.join(pr['via'])} | {100 * statistics.mean(sa):.1f} | {100 * statistics.mean(sb):.1f} | "
                 f"{100 * statistics.mean(d):+.1f} [{100 * boots[10]:+.1f}, {100 * boots[389]:+.1f}] |")
        print(L[-1], flush=True)
    text = "\n".join(L) + "\n"
    with open(os.path.join(a.out, f"vaglio_{a.ia.replace(':', '')}.md"), "w", encoding="utf-8") as f:
        f.write(text)


if __name__ == "__main__":
    main()
