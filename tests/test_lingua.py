"""La versione inglese dell'app resta al passo con quella italiana.

Se uno di questi test fallisce dopo un cambio di carte o di regole, la procedura è in docs/lingua/LEGGIMI.md:
carte e Leader con `python3 tools/lingua/carte.py --bozza` (poi si rilegge la bozza), regolamento e lezioni
riportando la modifica in docs/manuale/en/ e rilanciando tools/manuale/build.py."""
import json
import os
import re
import shutil
import subprocess
import sys

import pytest

RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RADICE)
sys.path.insert(0, os.path.join(RADICE, "tools", "lingua"))
sys.path.insert(0, os.path.join(RADICE, "tools", "manuale"))
STATIC = os.path.join(RADICE, "app", "static")


def leggi(*p):
    with open(os.path.join(RADICE, *p), encoding="utf-8") as fh:
        return json.load(fh)


def esegui(*argomenti):
    """Uno strumento di tools/lingua in un processo a parte: altri test cambiano il catalogo dell'app in memoria."""
    return subprocess.run([sys.executable, *argomenti], capture_output=True, text=True, cwd=RADICE)


def test_ogni_carta_e_ogni_leader_ha_il_suo_inglese_aggiornato():
    r = esegui(os.path.join("tools", "lingua", "carte.py"))
    assert r.returncode == 0, (r.stdout + r.stderr)[-3000:] + (
        "\nLancia python3 tools/lingua/carte.py --bozza e rileggi le voci con \"bozza\": true (docs/lingua/LEGGIMI.md).")


def test_i_nomi_inglesi_delle_carte_sono_tutti_diversi():
    d = leggi("app", "static", "lingua", "en_carte.json")
    nomi = [v["nome"] for v in d["carte"].values()] + [v["nome"] for v in d["leader"].values()]
    doppi = sorted({n for n in nomi if nomi.count(n) > 1})
    assert not doppi, f"due carte con lo stesso nome inglese: {doppi}"


def test_le_carte_tradotte_non_hanno_parole_italiane():
    from regole_carte import resta_italiano
    d = leggi("app", "static", "lingua", "en_carte.json")
    resti = {k: resta_italiano(v["testo"]) for k, v in d["carte"].items()}
    resti |= {k: resta_italiano(" ".join(v["base"] + v["risvegliato"])) for k, v in d["leader"].items()}
    resti = {k: v for k, v in resti.items() if v}
    assert not resti, f"parole italiane nei testi inglesi: {resti}"


def test_le_intestazioni_delle_carte_corrispondono():
    """Il client ritrova nelle frasi del server i pezzi di carta (Fianco, Cenere, voci •) contando intestazioni e voci:
    il testo inglese deve averne tante quante l'italiano."""
    d = leggi("app", "static", "lingua", "en_carte.json")
    conta = lambda t: (len(re.findall(r"\*\*[^*]+:\*\*", t)), t.count("•"))
    diverse = [k for k, v in d["carte"].items() if conta(v["it"]) != conta(v["testo"])]
    assert not diverse, f"intestazioni **…:** o voci • diverse fra italiano e inglese: {diverse}"


def test_il_catalogo_delle_scritte_e_valido():
    d = leggi("app", "static", "lingua", "en.json")
    for k, v in d["frasi"].items():
        assert isinstance(v, str) and v.strip(), f"traduzione vuota per {k!r}"
        segnaposto = set(re.findall(r"\{#?(\d)\}", k))
        usati = set(re.findall(r"\{(?:#|=|\w+:)?(\d)\}", v))
        assert usati <= segnaposto, f"{k!r}: la traduzione usa pezzi che la frase non ha ({v!r})"


def test_regole_inglesi_generate_dalla_stessa_versione():
    import build
    it, en = leggi("app", "static", "regole.json"), leggi("app", "static", "regole_en.json")
    assert en.get("lingua") == "en"
    assert en["preset"] == it["preset"], "regole_en.json è di un'altra versione: rilancia tools/manuale/build.py"
    assert [c["id"] for c in en["sezioni"]] == [c["id"] for c in it["sezioni"]], "i capitoli inglesi non sono gli stessi"
    assert [l["id"] for l in en["lezioni"]] == [l["id"] for l in it["lezioni"]], "le lezioni inglesi non sono le stesse"
    with open(os.path.join(RADICE, "docs", "manuale", "en", "manuale.md"), encoding="utf-8") as fh:
        meta, _ = build.front_matter(fh.read())
    attesa = f"{build.impronta(os.path.join(build.SORGENTE, 'manuale.md'))} {build.impronta(build.TESTI_APP)}"
    assert meta.get("tradotto_da") == attesa, (
        f"il manuale italiano o docs/manuale/app.json sono cambiati dopo la traduzione inglese (tradotto_da "
        f"{meta.get('tradotto_da')}, ora {attesa}): riporta la modifica in docs/manuale/en/ e aggiorna tradotto_da "
        "(docs/lingua/LEGGIMI.md).")


def test_figure_del_regolamento_tutte_tradotte():
    import build
    with open(os.path.join(build.SORGENTE, "manuale.md"), encoding="utf-8") as fh:
        meta, testo = build.front_matter(fh.read())
    testi = leggi("docs", "manuale", "en", "figure_testi.json")["testi"]
    mancanti = set()
    build.figure(testo, build.parametri(meta.get("preset", "V026"), "en"), testi, mancanti)
    assert not mancanti, f"scritte delle figure senza inglese in docs/manuale/en/figure_testi.json: {sorted(mancanti)[:10]}"


PROVA_CLIENT = """
import json, sys
sys.path.insert(0, "tools/lingua")
import controlla
d = json.load(open("app/static/lingua/en_carte.json", encoding="utf-8"))
cid, c = next((k, v) for k, v in d["carte"].items() if "**" not in v["it"] and "•" not in v["it"])
attese = {
    "Impegna 1 gemme di Guardia → attacco 5 contro difesa 6": "Commit 1 Guard gem → attack 5 vs defense 6",
    "La Reliquia di Maera va negli Scarti": "Maera's Relic goes to the discard pile",
    f"Gioca {c['nome_it']} (1 Brace): {c['it']}": f"Play {c['nome']} (1 Embers): {c['testo']}",
}
out = controlla.traduci_con_client(list(attese))
sbagliate = {k: out[k] for k in attese if out[k] != attese[k]}
print(json.dumps(sbagliate, ensure_ascii=False, indent=1))
sys.exit(1 if sbagliate else 0)
"""


@pytest.mark.skipif(not shutil.which("node"), reason="serve node")
def test_il_client_traduce_le_frasi_del_server():
    r = esegui("-c", PROVA_CLIENT)
    assert r.returncode == 0, "frasi tradotte male dal client:\n" + (r.stdout + r.stderr)[-3000:]


@pytest.mark.skipif(not shutil.which("node"), reason="serve node")
def test_poche_scritte_della_partita_restano_italiane():
    r = esegui(os.path.join("tools", "lingua", "controlla.py"), "--partite", "4", "--soglia", "3")
    assert r.returncode == 0, "troppe scritte della partita restano italiane in inglese:\n" + r.stdout[-3000:]
