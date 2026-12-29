"""Genera il print-and-play di CICATRICI: HTML e PDF A4 con i 6 mazzi iniziali, i Leader, la scheda del turno
e il tracciato del round.

Niente è scritto a mano: carte, nomi, mazzi e titoli vengono dagli stessi dati dell'app (app/dati/versione.json,
quindi oggi il set 1.5), i numeri delle regole dal preset del simulatore tramite tools/manuale/build.py.
Quando cambia la versione (per esempio alla 1.1) basta rilanciare lo script.

Uso (dalla radice del repo):
    python3 tools/stampa/genera_pnp.py                    # HTML in docs/stampa/build/
    python3 tools/stampa/genera_pnp.py --pdf              # anche il PDF (Chromium headless)
    python3 tools/stampa/genera_pnp.py --pdf --copia /mnt/project-files/tcg/giocabile

Formato: carte 63 × 88 mm, 9 per foglio A4, stampa al 100% (senza "adatta alla pagina")."""
import argparse
import html
import os
import re
import shutil
import sys

RADICE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, RADICE)
sys.path.insert(0, os.path.join(RADICE, "tools", "manuale"))
os.environ.setdefault("CICATRICI_DIARIO", os.devnull)

from app import core  # noqa: E402
from build import parametri, pdf  # noqa: E402  (tools/manuale/build.py)

USCITA = os.path.join(RADICE, "docs", "stampa", "build")
NOME = "cicatrici_print_and_play"
COLORE = {"R": "#b3372b", "B": "#2a62b0", "K": "#4b3d5e", "G": "#2f8a3d", "N": "#7d7363"}
RARITA = {"C": "Comune", "R": "Rara", "E": "Epica", "L": "Leggendaria"}
ORDINE_TIPI = ["Unità", "Tattica", "Reliquia", "Reazione"]
e = html.escape


def testo_carta(t):
    """Il testo del set, con le spiegazioni *(…)* in corsivo piccolo, le parole **…** in grassetto e ⟳ come simbolo."""
    t = e(t)
    t = re.sub(r"\*\((.*?)\)\*", r'<span class="spieg">(\1)</span>', t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    return t.replace("\n", "<br>")


def sfondo(colori):
    cs = [COLORE[c] for c in (colori or ["N"])]
    return cs[0] if len(cs) == 1 else f"linear-gradient(90deg, {cs[0]} 0 50%, {cs[1]} 50% 100%)"


def carta_html(c, etichetta, colori_nomi):
    col = " / ".join(colori_nomi[x] for x in c["colori"]) or "Neutrale"
    forza = f'<div class="forza"><small>Forza</small>{c["forza"]}</div>' if c["forza"] is not None else ""
    return f"""<div class="carta">
  <div class="testa" style="background:{sfondo(c['colori'])}"><div class="costo" title="costo in gemme">{c['costo']}</div>
    <div class="nome">{e(c['nome'])}</div></div>
  <div class="tipo">{e(c['tipo'])}{f", <b>{e(c['razza'])}</b>" if c.get('razza') else ''} · {e(col)} · {e(RARITA.get(c.get('rarita'), c.get('rarita') or ''))}</div>
  <div class="testo">{testo_carta(c['testo'])}</div>
  {forza}
  <div class="piede">{e(c['id'])} · {e(etichetta)}</div>
</div>"""


def leader_html(L, lato, p, etichetta, colori_nomi):
    risv = lato == "risvegliato"
    forza = p["leader_power_awakened"] if risv else p["leader_power"]
    tempra = p["tempra_risv"] if risv else L["tempra"]
    guardia = p["guard_max_awakened"] if risv else p["guard_max"]
    abil = "".join(f"<p>{testo_carta(t)}</p>" for t in L[lato])
    vite = (f'<div class="vite">Vite iniziali <b>{L["vite"]}</b>: mettine {L["vite"]} coperte sotto il Leader</div>'
            if not risv else f'<div class="vite">Si gira qui con <b>{p["awaken_at_life"]} Vite o meno</b>, per sempre</div>')
    col = " / ".join(colori_nomi[x] for x in L["colori"])
    return f"""<div class="carta leader {'risv' if risv else ''}">
  <div class="testa" style="background:{sfondo(L['colori'])}"><div class="nome">{e(L['nome'])}</div></div>
  <div class="tipo">Leader · {e(col)} · lato <b>{'Risvegliato' if risv else 'Base'}</b></div>
  <div class="stat"><span>Forza <b>{forza}</b></span><span>Tempra <b>{tempra}</b> <small>({p['tempra_tarda']} dal round {p['tempra_tardo']})</small></span><span>Guardia max <b>{guardia}</b></span></div>
  <div class="testo">{abil}<p class="rim"><b>Rimarginare</b>: una volta per turno, con 1 gemma e senza ruotare il Leader, riprendi in mano una tua Cicatrice dritta.</p></div>
  {vite}
  <div class="piede">{e(L['id'])} · {e(etichetta)}</div>
</div>"""


def fogli(carte_html):
    """Raggruppa le carte in fogli da 9 (3 × 3)."""
    out = []
    for i in range(0, len(carte_html), 9):
        blocco = carte_html[i:i + 9]
        out.append('<section class="foglio carte">' + "".join(blocco) + "</section>")
    return out


def lista_mazzo(m, carte):
    righe = []
    for tipo in ORDINE_TIPI:
        xs = sorted(((carte[cid], k) for cid, k in m["carte"].items() if carte[cid]["tipo"] == tipo),
                    key=lambda x: (x[0]["costo"], x[0]["nome"]))
        if xs:
            n = sum(k for _, k in xs)
            doppi = {c["nome"] for c, _ in xs if sum(1 for d, _ in xs if d["nome"] == c["nome"]) > 1}
            righe.append(f"<h3>{tipo} ({n})</h3><ul>" + "".join(
                f"<li>{k}× {e(c['nome'])}{' ' + e(c['id']) if c['nome'] in doppi else ''} <small>({c['costo']})</small></li>"
                for c, k in xs) + "</ul>")
    return "".join(righe)


def tracciato(p):
    celle = []
    g2 = set(p["round_g2_lista"])
    for r in range(1, p["max_rounds"] + 1):
        note = []
        if r == p["no_attack_round"]:
            note.append("niente attacchi")
        if r in g2:
            note.append("G2 +1 gemma")
        if r == p["saldo_late_round"]:
            note.append(f"Saldo {p['saldo_late']}")
        if r == p["tempra_tardo"]:
            note.append(f"Tempra {p['tempra_tarda']}")
        if r == p["corde_one_life_round"]:
            note.append("Alle Corde a 1 Vita")
        if r >= p["crepuscolo_round"]:
            note.append("Crepuscolo")
        celle.append(f'<td class="{"ev" if note else ""}"><div class="rn">{r}</div><div class="br">◆ {min(r, p["brace_max"])}</div>'
                     f'<div class="nt">{"<br>".join(note)}</div></td>')
    meta = len(celle) // 2
    return (f'<table class="tracciato"><tr>{"".join(celle[:meta])}</tr><tr>{"".join(celle[meta:])}</tr></table>'
            '<p class="nota">Il segnalino avanza all\'inizio di ogni turno di G1. Numero = round, ◆ = gemme di Brace del round.</p>')


def scheda_turno(p):
    return f"""<div class="scheda">
<h3>Il turno</h3>
<ol>
<li><b>Ripristino</b>: (G1) avanza il round · Crepuscolo dal {p['crepuscolo_round']} · Guardia nella scorta · raddrizza · prendi la Brace (= round, max {p['brace_max']})</li>
<li><b>Pesca</b> 1 (G1 non pesca nel round 1)</li>
<li><b>Azioni</b>: Unità (max {p['max_units']}), Reliquie (max {p['max_relics']}), Tattiche, abilità ⟳, attacchi, Rimarginare (1 gemma, una volta per turno)</li>
<li><b>Fine</b>: Brace avanzata → Guardia (max {p['guard_max']}/{p['guard_max_awakened']}, +{p['guard_alle_corde_bonus']} Alle Corde) · Cicatrici fresche dritte · mano max {p['hand_limit']}</li>
</ol>
<ul>
<li>Un'Unità appena giocata è <b>Fresca</b>: non attacca in questo turno (salvo Assalto) e non si oppone fino al tuo prossimo turno, ma può fare Fianco</li>
<li><b>Attizzare</b>, una volta per turno: una carta dalla mano va negli Scarti e paga 1 gemma di quella che giochi; se ha <b>Cenere</b>, ne hai l'effetto. Una Reazione si può Attizzare anche da sola, senza gemma. G1 non Attizza nel round 1</li>
<li><b>Risonanza</b>: scatta la prima volta in ogni turno in cui giochi un'altra carta di quel tipo. <b>Stirpe</b>: vale se controlli un'altra Unità della stessa razza. <b>Ingresso a scelta</b>: quando giochi l'Unità scegli una delle voci con il pallino, che si risolve appena entra</li>
<li><b>Richiamo</b>: una volta per turno un'Unità costa 1 gemma in meno se controlli già un'Unità della sua razza, e peschi 1 carta se poi in mano ne hai al massimo 4</li>
<li><b>Eco</b>: puoi giocare la carta anche dai tuoi Scarti con 1 gemma in più, una volta per turno; una Tattica va poi in fondo al mazzo</li>
<li><b>Congedo</b>: a campo pieno puoi mettere una tua Unità negli Scarti per far posto alla nuova, pagata per intero con gemme</li>
<li>Un'Unità si raddrizza per un effetto solo nel tuo turno e una volta sola. Mazzo vuoto: non peschi, e basta</li>
</ul>
<h3>L'attacco</h3>
<ol>
<li>Dichiara e ruota l'attaccante: il bersaglio è il Leader</li>
<li><b>Fianco</b>: prima l'attaccante, poi il difensore, può ruotare un'altra sua Unità dritta che ha una riga Fianco</li>
<li>Il difensore può opporre una sua Unità dritta e non Fresca</li>
<li>Attaccante: gemme di Brace a vista, <b>+{p['forza_per_gemma']}</b> l'una</li>
<li>Difensore: gemme di Guardia, <b>+{p['parata_per_gemma']}</b> l'una, e al massimo 1 Reazione (una Cicatrice dritta può pagarne 1 gemma) oppure <b>Spezza</b></li>
<li>Attacco ≥ difesa: a segno (sul Leader: perde 1 Vita). Unità contro Unità: muore la più bassa, a pari entrambe (Scudo vince i pari in difesa)</li>
</ol>
<h3>Ferite e vittoria</h3>
<ul>
<li>Vita persa → Cicatrice fresca (ruotata) fino alla Fine · Saldo: max {p['saldo']} fresche per turno ({p['saldo_late']} dal round {p['saldo_late_round']})</li>
<li>Con {p['awaken_at_life']} Vite o meno il Leader si Risveglia</li>
<li><b>Alle Corde</b> a 0 Vite (a 1 dal round {p['corde_one_life_round']}) · <b>colpo finale</b>: a segno su un Leader Alle Corde senza Cicatrici fresche</li>
<li>Crepuscolo (dal {p['crepuscolo_round']}, turno di G1): perde chi è Alle Corde; se nessuno, entrambi perdono {p['crepuscolo_loss']} Vite</li>
</ul>
</div>"""


STILE = """
@page { size: A4; margin: 0; }
* { box-sizing: border-box; }
body { margin: 0; font-family: "Segoe UI", system-ui, sans-serif; color: #1d1a15; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
.foglio { width: 210mm; height: 297mm; padding: 14mm 14mm; page-break-after: always; position: relative; overflow: hidden; }
.foglio.carte { padding: 16.5mm 10.5mm; display: grid; grid-template-columns: repeat(3, 63mm); grid-auto-rows: 88mm; }
.foglio h1 { font-size: 26pt; letter-spacing: .15em; margin: 0 0 2mm; }
.foglio h2 { font-size: 15pt; margin: 6mm 0 2mm; border-bottom: 1.5pt solid #b08a2e; }
.foglio h3 { font-size: 10.5pt; margin: 3mm 0 1mm; }
.foglio p, .foglio li { font-size: 9.5pt; line-height: 1.35; }
.foglio ul, .foglio ol { margin: 0 0 1mm; padding-left: 5mm; }
.etichetta { display: inline-block; border: 1pt solid #8a2c2c; color: #8a2c2c; padding: .5mm 2mm; border-radius: 2mm; font-size: 9pt; font-weight: 700; text-transform: uppercase; letter-spacing: .05em; }
.nota { color: #5d5444; font-size: 8.5pt !important; }
.carta { width: 63mm; height: 88mm; border: .2mm dashed #999; padding: 2.5mm; position: relative; display: flex; flex-direction: column; background: #fbf7ec; }
.testa { border-radius: 2mm; color: #fff; padding: 1.5mm 2mm; min-height: 11mm; display: flex; align-items: center; gap: 2mm; }
.costo { flex: none; width: 7.5mm; height: 7.5mm; border-radius: 50%; background: #f0c24b; color: #3a2a05; font-weight: 800; font-size: 12pt; display: flex; align-items: center; justify-content: center; border: .4mm solid #fff; }
.nome { font-weight: 800; font-size: 10pt; line-height: 1.1; text-shadow: 0 .2mm .4mm rgba(0,0,0,.5); }
.tipo { font-size: 6.8pt; color: #5d5444; margin: 1mm .5mm 1.2mm; }
.testo { font-size: 8.2pt; line-height: 1.28; flex: 1; padding: 0 .5mm; }
.testo p { margin: 0 0 1.2mm; font-size: 8pt; }
.spieg { font-style: italic; font-size: 6.8pt; color: #5d5444; }
.forza { position: absolute; right: 3mm; bottom: 6mm; width: 11mm; height: 11mm; border-radius: 2mm; background: #2b2620; color: #fff; font-weight: 800; font-size: 14pt; line-height: 1; display: flex; flex-direction: column; align-items: center; justify-content: center; }
.forza small { font-size: 5pt; font-weight: 600; letter-spacing: .05em; text-transform: uppercase; }
.piede { font-size: 5.5pt; color: #8b8170; margin-top: auto; padding-top: .5mm; }
.leader .testa { min-height: 13mm; }
.leader.risv { background: #f3ead2; }
.stat { display: flex; flex-wrap: wrap; gap: .4mm 2.5mm; font-size: 7.4pt; margin: 0 .5mm 1.2mm; }
.stat small { font-size: 6pt; color: #5d5444; }
.vite { font-size: 7pt; background: #fff; border: .2mm solid #d8cfb8; border-radius: 1mm; padding: .8mm 1.2mm; margin: 1mm 0 .5mm; }
.rim { font-size: 7pt !important; color: #3d3527; }
.mazzo-colonne { columns: 2; column-gap: 8mm; }
.mazzo-colonne h3 { break-after: avoid; }
.mazzo-colonne ul { list-style: none; padding: 0; break-inside: avoid; }
.tracciato { border-collapse: collapse; width: 100%; margin: 2mm 0; table-layout: fixed; }
.tracciato td { border: .3mm solid #b08a2e; padding: 1mm; vertical-align: top; height: 17mm; }
.tracciato td.ev { background: #fbf1d6; }
.tracciato .rn { font-weight: 800; font-size: 13pt; }
.tracciato .br { font-size: 8pt; color: #b0641e; }
.tracciato .nt { font-size: 6.2pt; line-height: 1.15; margin-top: .5mm; }
.scheda { border: .4mm solid #b08a2e; border-radius: 2mm; padding: 2mm 4mm; margin: 2mm 0; }
.scheda li { font-size: 8.6pt; }
.copertina .grande { font-size: 11pt; }
"""


def costruisci(args):
    d = core.dati()
    cat = d.catalogo()
    p = parametri(d.regole_spec)
    etichetta = cat.get("etichetta") or f"versione {cat.get('versione')}"
    carte = {c["id"]: c for c in cat["carte"]}
    leader = {L["id"]: L for L in cat["leader"]}
    colori_nomi = dict(cat["colori"], N="Neutrale")
    mazzi = [m for m in cat["mazzi"] if m.get("gruppo") != "sfida"]

    pagine = [f"""<section class="foglio copertina">
<h1>CICATRICI</h1>
<p><span class="etichetta">{e(etichetta)}</span></p>
<p class="grande">Print-and-play per giocare su carta con gli amici: {len(mazzi)} mazzi iniziali pronti, uno per Leader, i Leader a due lati, la scheda del turno e il tracciato del round.</p>
<h2>Cosa stampare</h2>
<ul>
<li>Stampa al <b>100%</b> su A4 (disattiva "adatta alla pagina"): ogni carta misura 63 × 88 mm, come le carte da gioco standard.</li>
<li>Per una partita bastano due mazzi: il foglio del mazzo più i suoi fogli di carte. Ritaglia lungo le linee tratteggiate.</li>
<li>Consiglio: infila ogni carta in una bustina protettiva davanti a una carta da gioco qualsiasi, così si mescola bene.</li>
<li>Leader: ritaglia i due lati (Base e Risvegliato) e mettili schiena contro schiena nella stessa bustina.</li>
</ul>
<h2>Cosa serve oltre alle carte</h2>
<ul>
<li><b>Gemme</b>: circa {p['gemme_totali']} pedine tutte uguali (perline, monete, fagioli) in una scorta comune.</li>
<li><b>1 segnalino</b> per il tracciato del round (pagina 2).</li>
<li>Niente dadi né contatori: gli stati si mostrano ruotando le carte.</li>
</ul>
<h2>Mazzi</h2>
<ul>{''.join(f"<li><b>{e(m.get('titolo') or m['nome'])}</b> ({e(leader[m['leader']]['nome'])}, {e(m.get('difficolta') or '')}): {e(m.get('descrizione') or '')}</li>" for m in mazzi)}</ul>
<h2>Regole</h2>
<p>La pagina 2 riassume turno e attacco. Le regole complete, con figure ed esempi, sono nel regolamento illustrato. Questa è un'anteprima per il playtest: carte e regole possono ancora cambiare.</p>
</section>""",
              f"""<section class="foglio">
<h2>Il tracciato del round</h2>
{tracciato(p)}
<h2>Scheda del turno</h2>
{scheda_turno(p)}
<h2>Preparazione</h2>
<ol>
<li>A caso chi inizia (G1). Leader in campo sul lato Base, dritto.</li>
<li>Mescola il mazzo e pesca {p['hand']} carte. Mulligan una volta (prima G1): metti in fondo da 0 a {p['mulligan_max']} carte e pescane altrettante.</li>
<li>Metti coperte sotto il Leader, senza guardarle, tante carte dalla cima del mazzo quante le sue Vite.</li>
<li>Segnalino prima della casella 1, tutte le gemme nella scorta. Comincia G1.</li>
</ol>
</section>"""]

    for m in mazzi:
        L = leader[m["leader"]]
        n = sum(m["carte"].values())
        pagine.append(f"""<section class="foglio">
<p><span class="etichetta">{e(etichetta)}</span></p>
<h1 style="font-size:20pt;letter-spacing:.04em">{e(m.get('titolo') or m['nome'])}</h1>
<p><b>{e(L['nome'])}</b> · {' / '.join(colori_nomi[x] for x in L['colori'])} · {n} carte · difficoltà {e(m.get('difficolta') or '')}</p>
<p>{e(m.get('descrizione') or '')}</p>
{f"<p><b>Consiglio:</b> {e(m['consiglio'])}</p>" if m.get('consiglio') else ''}
<h2>Lista</h2>
<div class="mazzo-colonne">{lista_mazzo(m, carte)}</div>
</section>""")
        fronte = [leader_html(L, "base", p, etichetta, colori_nomi), leader_html(L, "risvegliato", p, etichetta, colori_nomi)]
        mazzo = []
        for tipo in ORDINE_TIPI:
            for cid, k in sorted(m["carte"].items(), key=lambda x: (carte[x[0]]["costo"], carte[x[0]]["nome"])):
                if carte[cid]["tipo"] == tipo:
                    mazzo += [carta_html(carte[cid], etichetta, colori_nomi)] * k
        pagine += fogli(fronte + mazzo)

    corpo = "\n".join(pagine)
    doc = f"""<!doctype html><html lang="it"><head><meta charset="utf-8"><title>CICATRICI · print-and-play ({e(etichetta)})</title>
<style>{STILE}</style></head><body>{corpo}</body></html>"""
    os.makedirs(USCITA, exist_ok=True)
    dest = os.path.join(USCITA, NOME + ".html")
    with open(dest, "w", encoding="utf-8") as f:
        f.write(doc)
    print(f"scritto {os.path.relpath(dest, RADICE)}: {len(pagine)} pagine, {len(mazzi)} mazzi ({etichetta})")
    uscite = [dest]
    if args.pdf:
        uscite.append(pdf(dest))
    if args.copia:
        os.makedirs(args.copia, exist_ok=True)
        for u in uscite:
            shutil.copy2(u, args.copia)
        print(f"copiato in {args.copia}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pdf", action="store_true", help="genera anche il PDF")
    ap.add_argument("--copia", metavar="CARTELLA", help="copia le uscite in questa cartella")
    costruisci(ap.parse_args())


if __name__ == "__main__":
    main()
