"""Genera il regolamento illustrato di CICATRICI (HTML, versione per artifact, PDF).

Sorgente: docs/manuale/ (manuale.md, figure/*.svg, stile.css, modello.html).
I numeri delle regole non sono scritti a mano: {{nome}} nel testo e nelle figure
si legge dal preset del simulatore indicato nel front matter di manuale.md
(sim/v02/config.py), compresi i limiti di costruzione del mazzo.

Uso (dalla radice del repo):
    python3 tools/manuale/build.py                 # HTML + versione artifact
    python3 tools/manuale/build.py --pdf           # anche il PDF (Chromium headless)
    python3 tools/manuale/build.py --copia /mnt/project-files/tcg/regolamento_illustrato
    python3 tools/manuale/build.py --parametri     # elenca i {{nomi}} disponibili
    python3 tools/manuale/build.py --lingua it     # solo l'italiano (di solito si fanno tutte e due)
Procedura completa: docs/manuale/LEGGIMI.md.

Inglese: docs/manuale/en/ (manuale.md, app.json, figure_testi.json) dà app/static/regole_en.json e
regolamento_illustrato_en.*; `tradotto_da` dice da quale testo italiano viene, e il build avvisa se è cambiato."""
import argparse
import datetime
import glob
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys

import markdown

RADICE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, RADICE)

from sim.v02.config import rules_from  # noqa: E402

SORGENTE = os.path.join(RADICE, "docs", "manuale")
USCITA = os.path.join(SORGENTE, "build")
REGOLAMENTO = os.path.join(RADICE, "docs", "regolamento_v1.5_variante.md")   # la 1.4 più tre differenze
NOME = "regolamento_illustrato"
TESTI_APP = os.path.join(RADICE, "docs", "manuale", "app.json")
REGOLE_APP = os.path.join(RADICE, "app", "static", "regole.json")
LINGUE = {
    "it": {"cartella": SORGENTE, "regole_app": REGOLE_APP, "nome": NOME},
    "en": {"cartella": os.path.join(SORGENTE, "en"), "regole_app": os.path.join(RADICE, "app", "static", "regole_en.json"),
           "nome": NOME + "_en"},
}
# le scritte fisse della pagina (modello.html) in inglese
MODELLO_EN = {
    'lang="it"': 'lang="en"',
    "Gioco di carte 1 contro 1 · regolamento per giocatori": "1 vs 1 card game · rules for players",
    "Ogni ferita resta sul tavolo. Usala.": "Every wound stays on the table. Use it.",
    "Manuale %%VERSIONE%% · regole <strong>%%REGOLAMENTO%%</strong> · numeri dal preset %%PRESET%% · generato il %%DATA%%":
        "Manual %%VERSIONE%% · rules <strong>%%REGOLAMENTO%%</strong> · numbers from preset %%PRESET%% · generated on %%DATA%%",
    'aria-label="Indice"': 'aria-label="Contents"', "<summary>Indice</summary>": "<summary>Contents</summary>",
    "Questo manuale presenta le regole del <strong>regolamento %%REGOLAMENTO%%</strong> (docs/regolamento_v1.0.md), che resta il testo di riferimento: se i due non dicono la stessa cosa, vale il regolamento.":
        "This manual presents the rules of <strong>rulebook %%REGOLAMENTO%%</strong> (docs/regolamento_v1.0.md, in Italian), which remains the reference text: if the two disagree, the rulebook wins.",
    "Si rigenera da": "It is regenerated from", "con <code>": "with <code>",
}
CHROMIUM = ["/opt/pw-browsers/chromium", "chromium", "chromium-browser", "google-chrome"]


# --- parametri -----------------------------------------------------------------

def elenco(numeri, cong="e"):
    numeri = [str(n) for n in numeri]
    return numeri[0] if len(numeri) == 1 else ", ".join(numeri[:-1]) + f" {cong} " + numeri[-1]


VITE_MAX_SET = 6   # 1.0: Sanguinella (LDR-06) parte con 6 Vite (Q-031)


def fine_garantita(r):
    """Round in cui un Leader con v Vite perde al più tardi (Ripristino di G1), simulando il Crepuscolo."""
    righe = {}
    for vite in range(max(r.life, VITE_MAX_SET) + 1):
        v, rnd = vite, r.crepuscolo_round
        while True:
            corde = v == 0 or (v == 1 and rnd >= r.corde_one_life_round)
            if corde:
                break
            v, rnd = max(0, v - r.crepuscolo_loss), rnd + 1
        righe.setdefault(rnd, []).append(vite)
    return righe


def impronta(percorso):
    """Le prime 12 cifre dello SHA-256 di un file: dice se il testo italiano è cambiato dopo la traduzione."""
    with open(percorso, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()[:12]


def parametri(preset, lingua="it"):
    en = lingua == "en"
    r = rules_from(preset)
    p = {k: v for k, v in r.as_dict().items() if not isinstance(v, (tuple, list))}
    p["preset"] = preset
    p["mazzo"] = r.deck_size
    p["copie"] = r.max_copies
    p["copie_per"] = ("name" if en else "nome") if r.copies_by_name else "ID"
    p["copie_leggendarie"] = dict(r.max_copies_rarity).get("L", r.max_copies)
    p["tempra_risv"] = r.tempra_awakened or r.tempra
    p["tempra_tarda"] = r.tempra - 1 if r.tempra_tardo else r.tempra   # v0.2.12: dal round tempra_tardo
    p["forza_marea"] = max(r.forza_per_gemma, r.parata_per_gemma) if r.marea_round else r.forza_per_gemma
    p["gemme_leader_base"] = max(0, -(-(r.tempra - r.leader_power) // r.forza_per_gemma))
    p["gemme_leader_risv"] = max(0, -(-(p["tempra_risv"] - r.leader_power_awakened) // r.forza_per_gemma))
    extra = set(r.scintilla_extra_rounds)
    if r.scintilla_g2_gems:
        extra.add(1)
    if r.scintilla_extra_gems:
        extra.add(r.scintilla_extra_round)
    # una coda di round dispari fino al Crepuscolo si dice a parole: «1 e 3, e in tutti quelli dispari dal 7»
    coda = [x for x in sorted(extra) if x > 3]
    dispari = len(coda) > 2 and coda == list(range(coda[0], coda[-1] + 1, 2)) and coda[-1] >= r.crepuscolo_round
    if en:
        p["round_g2"] = (elenco(sorted(extra - set(coda)), "and") + f", and in every odd one from {coda[0]}") if dispari else elenco(sorted(extra), "and") if extra else "no round"
    else:
        p["round_g2"] = (elenco(sorted(extra - set(coda))) + f", e in tutti quelli dispari dal {coda[0]}") if dispari else elenco(sorted(extra)) if extra else "nessun round"
    p["round_g2_lista"] = sorted(extra)
    p["guard_max_corde"] = r.guard_max + r.guard_alle_corde_bonus
    p["guard_max_risv_corde"] = r.guard_max_awakened + r.guard_alle_corde_bonus
    p["vite_risveglio"] = r.life - r.awaken_at_life
    p["primo_attacco"] = r.no_attack_round + 1
    p["gemme_scorta"] = 12
    p["gemme_totali"] = 24
    fg = fine_garantita(r)
    p["fine_garantita"] = fg
    p["fine_garantita_righe"] = "\n".join(
        (f"| P1's Refresh of round {rnd} | {elenco(vite, 'or')} |" if en else f"| Ripristino di G1 del round {rnd} | {elenco(vite, 'o')} |")
        for rnd, vite in sorted(fg.items()))
    p["lingua"] = lingua
    return p


# --- figure e blocchi ----------------------------------------------------------

def sostituisci(testo, p, dove):
    def f(m):
        nome = m.group(1).strip()
        if nome not in p:
            raise SystemExit(f"{dove}: parametro sconosciuto {{{{{nome}}}}} (vedi --parametri)")
        return str(p[nome])
    return re.sub(r"\{\{\s*([a-z0-9_]+)\s*\}\}", f, testo)


def figura_tracciato(p):
    """Il tracciato del round, disegnato dai parametri (Brace, compensazione, soglie)."""
    n, w, h0 = 15, 52, 44
    larg = n * w + 20
    en = p.get("lingua") == "en"
    eventi = {p["saldo_late_round"]: f"{'Cap' if en else 'Saldo'} {p['saldo_late']}",
              p["corde_one_life_round"]: "On the Ropes at 1 Life" if en else "Alle Corde a 1 Vita",
              p["crepuscolo_round"]: "Twilight" if en else "Crepuscolo"}
    if p["marea_round"]:
        eventi[p["marea_round"]] = "Marea" + (" · " + eventi[p["marea_round"]] if p["marea_round"] in eventi else "")
    out = [f'<svg viewBox="0 0 {larg} 176" role="img" aria-label="{"Round track" if en else "Tracciato del round"}" class="fig-svg">']
    for i in range(1, n + 1):
        x = 10 + (i - 1) * w
        brace = min(i, p["brace_max"])
        cls = "trk-cella trk-ev" if i in eventi else "trk-cella"
        out.append(f'<rect x="{x}" y="{h0}" width="{w - 4}" height="56" rx="6" class="{cls}"/>')
        out.append(f'<text x="{x + (w - 4) / 2}" y="{h0 + 24}" class="trk-num">{i}</text>')
        out.append(f'<circle cx="{x + 14}" cy="{h0 + 41}" r="6" class="gemma"/>'
                   f'<text x="{x + 24}" y="{h0 + 46}" class="trk-brace">{brace}</text>')
        if i == p["no_attack_round"]:
            out.append(f'<text x="{x}" y="{h0 + 120}" class="trk-nota" style="text-anchor:start">{"no attacks" if en else "niente attacchi"}</text>')
        if i in p["round_g2_lista"]:
            out.append(f'<rect x="{x + 2}" y="{h0 + 64}" width="{w - 8}" height="22" rx="11" class="trk-g2"/>'
                       f'<text x="{x + (w - 4) / 2}" y="{h0 + 79}" class="trk-g2t">{"P2" if en else "G2"} +1</text>')
        if i in eventi:
            out.append(f'<line x1="{x + (w - 4) / 2}" y1="{h0 + 90}" x2="{x + (w - 4) / 2}" y2="{h0 + 104}" class="trk-linea"/>'
                       f'<text x="{x + w - 4}" y="{h0 + 120}" class="trk-ev-t" text-anchor="end">{eventi[i]}</text>')
    if en:
        out.append('<text x="10" y="20" class="trk-leg">The marker advances at the start of each P1 turn. '
                   '<tspan class="trk-leg-b">Number</tspan> = round · gem = Embers of the round</text>')
    else:
        out.append(f'<text x="10" y="20" class="trk-leg">Il segnalino avanza all\'inizio di ogni turno di G1. '
                   f'<tspan class="trk-leg-b">Numero</tspan> = round · gemma = Brace del round</text>')
    out.append("</svg>")
    return "\n".join(out)


FIGURE_PY = {"tracciato": figura_tracciato}

ICONE = {
    ":gemma:": '<span class="ic-gemma" aria-label="gemma"></span>',
    ":ruota:": '<span class="ic-ruota" aria-label="ruota">⟳</span>',
}

BLOCCO = re.compile(r"^::: *([a-z]+) *(.*)$")


def blocchi(testo):
    """::: tipo Titolo ... ::: diventa un riquadro (esempio, ricorda, attenzione, prova, riepilogo)."""
    righe, aperti = [], 0
    for riga in testo.split("\n"):
        m = BLOCCO.match(riga.strip())
        if m:
            tipo, titolo = m.group(1), m.group(2).strip()
            righe.append(f'\n<div class="box box-{tipo}" markdown="1">\n')
            if titolo:
                righe.append(f'<p class="box-tit">{html.escape(titolo)}</p>\n')
            aperti += 1
        elif riga.strip() == ":::":
            if not aperti:
                raise SystemExit("manuale.md: ':::' di chiusura senza apertura")
            righe.append("\n</div>\n")
            aperti -= 1
        else:
            righe.append(riga)
    if aperti:
        raise SystemExit("manuale.md: un blocco ':::' non è chiuso")
    return "\n".join(righe)


def traduci_figura(svg, testi, nome, mancanti):
    """Le scritte di una figura in un'altra lingua (testo dei <text>/<tspan> e aria-label)."""
    def t(m):
        x = m.group(2).strip()
        if not re.search(r"[A-Za-zÀ-ÿ]{2}", x) or re.fullmatch(r"(\{\{[a-z_]+\}\}|[A-Z]{3}-\d+|LDR-\d+|Leader)", x):
            return m.group(0)
        if x not in testi:
            mancanti.add(f"{nome}: {x}")
            return m.group(0)
        return m.group(1) + m.group(2).replace(x, testi[x]) + m.group(3)
    svg = re.sub(r"(>)([^<>]+)(<)", t, svg)
    return re.sub(r'(aria-label=")([^"]+)(")', t, svg)


def figure(testo, p, testi=None, mancanti=None):
    def f(m):
        nome, didascalia = m.group(1), (m.group(2) or "").strip()
        if nome in FIGURE_PY:
            svg = FIGURE_PY[nome](p)
        else:
            percorso = os.path.join(SORGENTE, "figure", nome + ".svg")
            if not os.path.exists(percorso):
                raise SystemExit(f"manuale.md: figura mancante figure/{nome}.svg")
            with open(percorso, encoding="utf-8") as fh:
                svg = fh.read()
            if testi is not None:
                svg = traduci_figura(svg, testi, nome, mancanti)
            svg = sostituisci(svg, p, f"figure/{nome}.svg")
            svg = re.sub(r"<\?xml[^>]*\?>", "", svg).strip()
        cap = f"<figcaption>{html.escape(didascalia)}</figcaption>" if didascalia else ""
        return f'\n<figure class="fig fig-{nome}"><div class="fig-scroll">{svg}</div>{cap}</figure>\n'
    return re.sub(r"^\[\[figura:([a-z0-9_]+)(?:\|([^\]]*))?\]\]$", f, testo, flags=re.M)


# --- composizione --------------------------------------------------------------

def front_matter(testo):
    m = re.match(r"^---\n(.*?)\n---\n", testo, re.S)
    if not m:
        raise SystemExit("manuale.md: manca il front matter (--- ... ---)")
    meta = dict(re.findall(r"^([a-z_]+):\s*(.*)$", m.group(1), re.M))
    return meta, testo[m.end():]


def versione_regolamento():
    with open(REGOLAMENTO, encoding="utf-8") as fh:
        m = re.search(r"^# CICATRICI ([0-9.]+[0-9])", fh.read(), re.M)
    return "v" + m.group(1) if m else "?"


def indice(corpo_html):
    voci = re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', corpo_html)
    return "\n".join(f'<li><a href="#{i}">{re.sub(r"<[^>]+>", "", t)}</a></li>' for i, t in voci)


def slug(valore, separatore):
    import unicodedata
    v = unicodedata.normalize("NFKD", valore).encode("ascii", "ignore").decode()
    v = re.sub(r"[^\w\s-]", "", v).strip().lower()
    return re.sub(r"[\s_-]+", separatore, v)


CHIAVI = {  # parole chiave senza spiegazione stampata sulle carte: parola sulla carta -> voce <dt> del manuale
    "it": {"Risonanza": "Risonanza Tipo", "Cenere": "Cenere", "Stirpe": "Stirpe", "Fianco": "Fianco", "Ingresso a scelta": "Ingresso a scelta",
           "Spezza in difesa": "Spezza in difesa", "Spezza": "Spezza", "Pronta": "Pronta"},
    "en": {"Resonance": "Type Resonance", "Ash": "Ash", "Kinship": "Kinship", "Flank": "Flank", "Choice on entry": "Choice on entry",
           "Break on defense": "Break on defense", "Break": "Break", "Ready": "Ready"},
}


def scrivi_regole_app(corpo, css, meta, p, lingua="it"):
    """Le stesse regole, divise per capitolo, per il pannello «Regole» dell'app (app/static/regole.json)."""
    pezzi = re.split(r'(?=<h2 id=")', corpo)
    sezioni = []
    for x in pezzi:
        m = re.match(r'<h2 id="([^"]+)">(.*?)</h2>', x, re.S)
        if m:
            sezioni.append({"id": m.group(1), "titolo": html.unescape(re.sub(r"<[^>]+>", "", m.group(2))), "html": x[m.end():].strip()})
    gloss = next(s for s in sezioni if s["id"] == "glossario")
    voci = {re.sub(r"<[^>]+>", "", a): b for a, b in re.findall(r"<tr>\s*<td>(.*?)</td>\s*<td>(.*?)</td>\s*</tr>", gloss["html"], re.S)}
    # parole chiave senza spiegazione stampata sulle carte
    dt = {re.sub(r"<[^>]+>", "", a): b for s in sezioni for a, b in re.findall(r"<dt>(.*?)</dt>\s*<dd>(.*?)</dd>", s["html"], re.S)}
    nudo = lambda h: html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", h))).strip()
    chiavi = {k: nudo(dt[v]) for k, v in CHIAVI[lingua].items()}
    with open(os.path.join(LINGUE[lingua]["cartella"], "app.json"), encoding="utf-8") as fh:
        brevi = json.loads(sostituisci(fh.read(), p, "app.json"))
    piano = lambda h: html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", re.sub(r'<span class="ic-ruota".*?</span>', "ruota", h)))).strip()
    for a in brevi["lezioni"]:
        def voce(m):
            if m[1] not in voci:
                raise SystemExit(f"app.json: la lezione {a['id']} cita {m[1]}, che non è nel glossario")
            t = piano(voci[m[1]])
            return t[:1].upper() + t[1:]
        a["testo"] = re.sub(r"\[\[voce:([^\]]+)\]\]", voce, a["testo"])
    noti = {s["id"] for s in sezioni}
    persi = [k for k, a in [*brevi["aiuti"].items(), *((a["id"], a) for a in brevi["lezioni"])] if a.get("capitolo", "glossario") not in noti]
    if persi:
        raise SystemExit(f"app.json: capitoli inesistenti per {persi} (capitoli: {sorted(noti)})")
    uscita = LINGUE[lingua]["regole_app"]
    with open(uscita, "w", encoding="utf-8") as fh:
        json.dump({"manuale": meta.get("versione"), "preset": p["preset"], "lingua": lingua, "css": css, "sezioni": sezioni, "glossario": voci, "chiavi": chiavi,
                   "idee": brevi["idee"], "aiuti": brevi["aiuti"], "lezioni": brevi["lezioni"], "promemoria": brevi["promemoria"]},
                  fh, ensure_ascii=False)
    print(f"scritto {os.path.relpath(uscita, RADICE)} ({len(sezioni)} capitoli, {len(voci)} voci di glossario)")


def costruisci(args, lingua="it"):
    L = LINGUE[lingua]
    with open(os.path.join(L["cartella"], "manuale.md"), encoding="utf-8") as fh:
        meta, testo = front_matter(fh.read())
    p = parametri(meta.get("preset", "V026"), lingua)
    testi, mancanti = None, set()
    if lingua != "it":
        with open(os.path.join(L["cartella"], "figure_testi.json"), encoding="utf-8") as fh:
            testi = json.load(fh)["testi"]
        with open(os.path.join(SORGENTE, "manuale.md"), encoding="utf-8") as fh:
            meta_it, _ = front_matter(fh.read())
        attesa = f"{impronta(os.path.join(SORGENTE, 'manuale.md'))} {impronta(TESTI_APP)}"
        if meta.get("tradotto_da") != attesa or meta_it.get("preset") != meta.get("preset"):
            print(f"ATTENZIONE ({lingua}): il manuale o docs/manuale/app.json italiani sono cambiati dopo la traduzione "
                  f"(tradotto_da {meta.get('tradotto_da')}, ora {attesa}). Riporta le modifiche in {os.path.relpath(L['cartella'], RADICE)}/ "
                  f"e aggiorna tradotto_da (LEGGIMI.md, passo 2b).", file=sys.stderr)
    reg = versione_regolamento()
    if meta.get("basato_su") != reg:
        msg = (f"ATTENZIONE: manuale.md dice basato_su {meta.get('basato_su')}, "
               f"ma {os.path.relpath(REGOLAMENTO, RADICE)} è {reg}. Rileggi il registro modifiche del regolamento "
               f"e aggiorna il testo (LEGGIMI.md, passo 2).")
        if args.rigido:
            raise SystemExit(msg)
        print(msg, file=sys.stderr)

    testo = sostituisci(testo, p, "manuale.md")
    testo = figure(testo, p, testi, mancanti)
    if mancanti:
        print(f"ATTENZIONE ({lingua}): scritte delle figure senza traduzione in figure_testi.json: " + "; ".join(sorted(mancanti)), file=sys.stderr)
    testo = blocchi(testo)
    for k, v in ICONE.items():
        testo = testo.replace(k, v)
    md = markdown.Markdown(extensions=["extra", "toc", "sane_lists"],
                           extension_configs={"toc": {"slugify": slug}})
    corpo = md.convert(testo)
    corpo = corpo.replace("<table>", '<div class="tab-scroll"><table>').replace("</table>", "</table></div>")

    with open(os.path.join(SORGENTE, "stile.css"), encoding="utf-8") as fh:
        css = fh.read()
    scrivi_regole_app(corpo, css, meta, p, lingua)
    with open(os.path.join(SORGENTE, "modello.html"), encoding="utf-8") as fh:
        modello = fh.read()
    if lingua == "en":
        for a, b in MODELLO_EN.items():
            modello = modello.replace(a, b)
    oggi = datetime.date.today().isoformat()
    sost = {"CSS": css, "CORPO": corpo, "INDICE": indice(corpo), "VERSIONE": meta.get("versione", "?"),
            "REGOLAMENTO": reg, "PRESET": p["preset"], "DATA": oggi}
    pagina = re.sub(r"%%([A-Z]+)%%", lambda m: sost[m.group(1)], modello)

    os.makedirs(USCITA, exist_ok=True)
    completo = os.path.join(USCITA, L["nome"] + ".html")
    with open(completo, "w", encoding="utf-8") as fh:
        fh.write(f"<!doctype html>\n<html lang=\"{lingua}\">\n<head>\n<meta charset=\"utf-8\">\n"
                 "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1, viewport-fit=cover\">\n"
                 + pagina.replace("<!--CORPO-->", "</head>\n<body>", 1) + "\n</body>\n</html>\n")
    # L'artifact riceve dal servizio il proprio scheletro (doctype, head, body): solo il contenuto.
    artifact = os.path.join(USCITA, L["nome"] + ".artifact.html")
    with open(artifact, "w", encoding="utf-8") as fh:
        fh.write(pagina.replace("<!--CORPO-->", "", 1))
    print(f"scritto {os.path.relpath(completo, RADICE)} e {os.path.relpath(artifact, RADICE)} "
          f"(regolamento {reg}, preset {p['preset']})")

    uscite = [completo, artifact]
    if args.pdf:
        uscite.append(pdf(completo))
    if args.copia:
        os.makedirs(args.copia, exist_ok=True)
        for f in uscite:
            shutil.copy2(f, args.copia)
        print(f"copiato in {args.copia}")


def pdf(completo):
    exe = next((c for c in CHROMIUM if shutil.which(c) or os.path.exists(c)), None)
    if exe is None:
        raise SystemExit("PDF: Chromium non trovato")
    dest = completo[:-5] + ".pdf"
    subprocess.run([exe, "--headless", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer",
                    "--virtual-time-budget=8000", f"--print-to-pdf={dest}", "file://" + completo],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"scritto {os.path.relpath(dest, RADICE)}")
    return dest


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pdf", action="store_true", help="genera anche il PDF stampabile")
    ap.add_argument("--copia", metavar="CARTELLA", help="copia le uscite in questa cartella")
    ap.add_argument("--rigido", action="store_true", help="errore se manuale e regolamento hanno versioni diverse")
    ap.add_argument("--parametri", action="store_true", help="elenca i parametri {{nome}} e i loro valori")
    ap.add_argument("--lingua", choices=sorted(LINGUE), action="append", help="costruisce solo questa lingua (ripetibile); di base tutte")
    args = ap.parse_args()
    if args.parametri:
        with open(os.path.join(SORGENTE, "manuale.md"), encoding="utf-8") as fh:
            meta, _ = front_matter(fh.read())
        for k, v in sorted(parametri(meta.get("preset", "V026")).items()):
            if not isinstance(v, (dict, list)) and k != "fine_garantita_righe":
                print(f"{{{{{k}}}}} = {v}")
        return
    for lingua in args.lingua or list(LINGUE):
        costruisci(args, lingua)


if __name__ == "__main__":
    main()
