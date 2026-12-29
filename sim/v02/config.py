"""Rule configuration for the v0.2 candidate core (B0 of Q-013).

Every rule choice still open in the debate is a parameter here, so each variant of
tcg/swarm/questioni/Q-013_rework_nucleo_v0.2/esperimento.md is a preset, not code."""
from dataclasses import dataclass, asdict, replace


@dataclass(frozen=True)
class Rules2:
    # open choices (esperimento.md §4)
    pugno: str = "simultaneo"          # "sequenziale" (V1-B) | "nessuno" (V2-B: risposta unica a carte scoperte)
    opposizione: str = "prima"         # "dopo" (V3-B: dopo l'apertura del pugno)
    raddrizzo: str = "ripristino"      # "fine" (V4-B)
    scudo: str = "oppone_senza_ruotarsi"   # "vince_pareggi" | "vince_pareggi_se_pronta" (R-027 P7: solo se il bersaglio è Pronto allo scontro: chi si oppone si è ruotato)

    forza_per_gemma: int = 1
    parata_per_gemma: int = 2

    # Leader
    leader_power: int = 3
    leader_power_awakened: int = 4
    tempra: int = 5
    tempra_awakened: int = 0           # Tempra del Leader Risvegliato; 0 = uguale a tempra
    leader_min_gems: int = 0           # Q-017 B3: il Leader va a segno solo con almeno N gemme impegnate
    life: int = 5
    awaken_at_life: int = 2
    guard_max: int = 2
    guard_max_awakened: int = 3
    guard_alle_corde_bonus: int = 1    # ex Ultimo respiro

    # setup and turn
    hand: int = 5
    mulligan_max: int = 3
    brace_max: int = 8                 # Brace = min(round, brace_max)
    brace_base: int = 0                # Q-034 giro 12: Brace = min(round + brace_base, brace_max)
    scintilla_g2_gems: int = 1         # G2 +1 gemma nel round 1
    scintilla_extra_gems: int = 0      # Scintilla divisa: gemme in più per G2 ...
    scintilla_extra_round: int = 2     # ... in questo round
    scintilla_extra_rounds: tuple = ()  # ... e in questi round (Q-019: P6 ritarata, es. (3, 5))
    scintilla_guardia_g2: int = 0      # gemme di Guardia in più per G2 nella Fine del round 1
    g2_hand_extra: int = 0             # carte in più nella mano iniziale di G2 (dopo il mulligan)
    no_attack_round: int = 1

    # Vita, Saldo, Clessidra, Crepuscolo
    saldo: int = 2
    saldo_late: int = 3
    saldo_late_round: int = 10
    corde_one_life_round: int = 13
    crepuscolo_round: int = 15
    crepuscolo_loss: int = 2
    crepuscolo_simultaneo: bool = False   # Q-019 B: un solo controllo, nel Ripristino di G1, per entrambi
    crepuscolo_spareggio: str = "primo_colpo"  # Q-019 B con entrambi Alle Corde: primo_colpo, attivo, vite_attivo, vite_difensore, mazzo, cicatrici; Q-022: vite_leader, vite_ruotato, vite_guardia
    guardia_stop_round: int = 0           # Q-019 C: da questo round non si forma la Guardia (0 = mai)

    # deckbuilding (§2.3): Q-026 V1 rende il limite di copie una regola
    deck_size: int = 40
    max_copies: int = 3
    copies_by_name: bool = False       # il limite conta le carte con lo stesso nome (gemelle), non solo lo stesso ID
    max_copies_rarity: tuple = ()      # limiti per rarità, es. (("L", 1),): Leggendarie in 1 copia
    multicolor_all: bool = False       # una carta multicolore richiede tutti i suoi colori nel Leader (False: ne basta uno)
    rarity_scale: tuple = ()           # rarità ammesse; fuori scala è solo un avviso di `valida` (la rarità non cambia le partite)
    # R-026 (Q-027)
    react_min_cost: int = 0            # costo minimo di una Reazione in gemme; §8 C4 (a) non ne fissa uno (prima il motore usava 1)
    reazione_da_cicatrice_costo: int = 0   # R-027 P9b: gemme in più (−1 = una in meno) per una Reazione giocata da una Cicatrice
    g2_recupero: bool = True           # G2: un effetto che prende carte dagli Scarti non prende una carta che prende dagli Scarti
    # R-028 (Q-028), leve di ritmo in prova: tutte spente per default (replay identici)
    bruciare: bool = False             # V1: una volta per turno, giocando una carta, scarti un'altra carta dalla mano che paga 1 gemma del costo
    bruciare_min_mano: int = 0         # V1b: Bruciare solo con almeno N carte in mano (contando la carta giocata)
    tempra_tardo: int = 0              # V2 A: da questo round la Tempra di entrambi i Leader scende di 1 (0 = mai)
    allo_scoperto: bool = False        # V2 B: un Leader a 0 Vite ha Tempra −1
    # 1.1 (Q-032): leve sulle meccaniche poco usate, tutte spente per default (replay identici a V10)
    rim_brace: int = 1                 # costo in Brace di Rimarginare (Vey Risvegliato lo porta a 0 con rim_cost)
    rim_ruota: bool = True             # Rimarginare ruota il Leader; falso: non lo ruota, una volta per turno
    parata_unita: int = 0              # Parata per gemma quando il bersaglio è una tua Unità (0 = come parata_per_gemma)
    # Q-033: perdere Vita e Rimarginare come scelte (spente per default)
    ferita_brace: str = ""             # "costo": ogni Vita pagata come costo dà 1 Brace subito; "tutte": anche i colpi subiti
                                       # (nel turno avversario la gemma va sulla Cicatrice ed entra nella tua prossima Brace)
    rim_cura: bool = False             # Rimarginare rimette la Cicatrice in cima alla Vita invece che in mano
    cicatrice_paga: bool = False       # una volta per turno, una Cicatrice dritta va negli Scarti e paga 1 gemma della carta giocata
    slancio: bool = False              # quando un tuo attacco fa perdere Vita all'avversario, prendi 1 Brace subito
    # Q-034: Reazioni giocate poco (spente per default)
    spezza_c4_costo: int = 0           # gemme di Guardia che costa Spezzare una Reliquia in C4
    ia_valore_reliquia: float = 0.0    # IA: valore di una Reliquia sul tavolo nella valutazione (0 = come prima)
    ia_scia: bool = False              # Q-034: l'IA semplice gioca prima la carta che accende la Scia delle altre (solo IA)
    entra_pronta: bool = False         # Q-035 Ingresso pronto: le Unità entrano Pronte ma non attaccano nel turno in cui entrano
    fianco: bool = False               # Q-035 Fianco: un'Unità Pronta si ruota per prestare la sua riga Fianco a chi combatte
    attizzare_no_g1_r1: bool = False
    passaggio_unico: bool = False      # Q-035: una carta Attizzata non si riprende né si Esuma nello stesso turno
    raddrizza_una_volta: bool = False  # Q-035: un'Unità si raddrizza per effetto di carta al massimo una volta per turno
    attizza_per_turno: int = 1
    fresca: bool = False               # Q-035 giro 6: un'Unità entrata non si oppone fino al prossimo turno del suo proprietario
    raddrizza_solo_tuo_turno: bool = False  # Q-035 giro 6: gli effetti raddrizza valgono solo nel tuo turno (come Stanca, Q-016)
    attizza_senza_giocata: bool = False  # Q-035 giro 5: nella fase principale una Reazione dalla mano va negli Scarti senza giocare
                                       # un'altra carta e si risolve la sua Cenere; conta come l'Attizzare del turno (niente gemma)
    ricarica_mano: int = 0             # Q-035 giro 15: carte in più a inizio turno se la mano è corta (0 = spenta)
    ricarica_soglia: int = 1           # ... con al massimo tante carte in mano
    reliquia_azione: bool = False      # Q-035 giro 15: le Reliquie con un'abilità ⟳ la usano una volta per turno (la carta si gira)
    eco_costo: int = 0                 # Q-035 giro 19, Eco: >0 = una volta per turno rigiochi la Tattica o Reliquia in cima ai tuoi Scarti
                                       # pagando questo in più; la Tattica poi va in fondo al mazzo (0 = spenta)
    eco_profondita: int = 1            # Q-035 giro 19: Eco guarda le prime N carte degli Scarti (0 = tutti)
    eco_tipi: tuple = ("tactic", "relic")   # Q-035 giro 19: tipi di carta che Eco può rigiocare
    eco_extra: int = -1                # Q-035 giro 31: gemme in più per Eco (-1 = eco_costo; 0 = Eco al costo stampato)
    eco_costo_min: int = 0             # Q-035 giro 19: Eco solo su carte con costo stampato ≥ questo
    eco_solo_parola: bool = False      # Q-035 giro 20: Eco solo sulle carte con la parola chiave "eco"
    potenzia_extra: int = 0            # Q-035 giro 23, Potenziare: >0 = una volta per turno, giocando una carta con Cenere paghi N gemme in più e ne risolvi anche la Cenere
    potenzia_tipi: tuple = ("unit", "relic", "tactic")   # Q-035 giro 24: tipi di carta che si possono Potenziare
    richiamo: str = ""                 # Q-035 giro 27, Richiamo: una volta per turno 1 gemma in meno: "seconda" = dalla seconda carta giocata nel turno; "razza" = un'Unità se controlli già un'Unità della sua razza; "intreccio" (giro 28) = come "razza", ma solo dopo una Tattica o Reliquia giocata nel turno
    richiamo_sconto: int = 1           # Q-035 giro 36: gemme di sconto di Richiamo
    richiamo_pesca: int = 0            # Q-035 giro 36: carte pescate quando scatta Richiamo (se il mazzo non è vuoto)
    richiamo_pesca_mano: int = 99      # Q-035 giro 37: ... solo se dopo averla giocata hai al massimo N carte in mano
    pesca_turno: int = 1               # Q-035 giro 2 (A/B): carte pescate a inizio turno ...
    pesca_turno_fino: int = 0          # Q-035 giro 3 (A/B): ... fino al round N (0 = sempre)
    mazzo_vuoto_per_turno: bool = False  # Q-035 giro 3 (A/B): a mazzo vuoto si perde 1 Vita per pesca, non per carta
    mazzo_vuoto_innocuo: bool = False  # Q-035 giro 37 (A/B): a mazzo vuoto semplicemente non peschi (niente Vita persa)
    pesca_turno_dal: int = 1           # ... dal round N (prima 1)         # Q-035 giro 2 (A/B): quante volte per turno si Attizza   # Q-035 Attizzare (= bruciare): G1 non Attizza nel round 1
    scia_profondita_reazione: int = 0  # Q-034 giro 11: la Scia Reazione guarda N carte (0 = come scia_profondita)
    scia_profondita: int = 1           # Q-034 giro 9: la Scia guarda le prime N carte dei tuoi Scarti
    setaccio_round: int = 0            # Q-034 giro 5: fino a questo round, 1 Brace per scartare 1 carta e pescarne 1 (una volta per turno)
    congedo: bool = False              # Q-034 giro 7: a campo pieno, giocando un'Unità ne metti una tua negli Scarti
    no_giocate_a_vuoto: bool = False   # Q-034: una Tattica (o un modo) che non farebbe nulla non si gioca
    reazione_paga: str = ""            # "cicatrice": una Cicatrice dritta paga 1 gemma di una Reazione; "mano": una carta scartata dalla mano; una volta per scontro, a scelta del difensore
    marea_round: int = 0               # da questo round ogni gemma d'attacco vale +2 come la Parata (0 = mai)

    # limits
    max_units: int = 5
    max_relics: int = 2
    hand_limit: int = 8
    max_rounds: int = 17

    # card values referenced as @name
    grido_hand: int = 3
    grido_scars: int = 5
    muro_bonus: int = 4

    def with_(self, **kw):
        return replace(self, **kw)

    def as_dict(self):
        return asdict(self)


B0 = Rules2()

PRESETS = {
    "B0": {},
    "V1B_sequenziale": {"pugno": "sequenziale"},
    "V2B_scoperto": {"pugno": "nessuno"},
    "V3B_opposizione_dopo": {"opposizione": "dopo"},
    "V4B_raddrizzo_fine": {"raddrizzo": "fine"},
    "S_scudo_pareggi": {"scudo": "vince_pareggi"},
    # nucleo v0.2 ratificato (Q-013 esito.md, 2026-10-08); G1 e Scudo sono default di punti aperti
    "V02": {"tempra": 4, "pugno": "sequenziale", "scudo": "vince_pareggi",
            "scintilla_extra_gems": 1, "scintilla_extra_round": 3},
    # v0.2.4: V02 + Q-019 ratificata (2026-10-12): Crepuscolo di round, spareggio vite → attivo, G2 +1 gemma anche nel round 5
    "V024": {"tempra": 4, "pugno": "sequenziale", "scudo": "vince_pareggi",
             "scintilla_extra_gems": 1, "scintilla_extra_round": 3, "scintilla_extra_rounds": (5,),
             "crepuscolo_simultaneo": True, "crepuscolo_spareggio": "vite_attivo"},
    # v0.2.6: V024 + P6 ritarata da Q-022 sull'IA forte (scelta di Vittorio, 2026-10-18): G2 +1 gemma nei soli round 1 e 3
    "V026": {"tempra": 4, "pugno": "sequenziale", "scudo": "vince_pareggi",
             "scintilla_extra_gems": 1, "scintilla_extra_round": 3, "scintilla_extra_rounds": (),
             "crepuscolo_simultaneo": True, "crepuscolo_spareggio": "vite_attivo"},
    # v0.2.7: V026 + deckbuilding di Q-026 (V1 e V2, 8/8): 2 copie per nome, Leggendarie in 1 copia,
    # multicolore con tutti i colori nel Leader, scala delle rarità C/R/E/L. Le partite sono quelle di V026.
    "V027": {"tempra": 4, "pugno": "sequenziale", "scudo": "vince_pareggi",
             "scintilla_extra_gems": 1, "scintilla_extra_round": 3, "scintilla_extra_rounds": (),
             "crepuscolo_simultaneo": True, "crepuscolo_spareggio": "vite_attivo",
             "max_copies": 2, "copies_by_name": True, "max_copies_rarity": (("L", 1),),
             "multicolor_all": True, "rarity_scale": ("C", "R", "E", "L")},
    # v0.2.12: V027 + Tempra 3 dal round 10 (Q-028 V2 A, ratificata nel ciclo 05, Q-031 F2, 8/8).
    # La Vita iniziale per Leader (Q-031 F1) è un dato del set (campo life del Leader, R-032), non del preset.
    "V0212": {"tempra": 4, "pugno": "sequenziale", "scudo": "vince_pareggi",
              "scintilla_extra_gems": 1, "scintilla_extra_round": 3, "scintilla_extra_rounds": (),
              "crepuscolo_simultaneo": True, "crepuscolo_spareggio": "vite_attivo",
              "max_copies": 2, "copies_by_name": True, "max_copies_rarity": (("L", 1),),
              "multicolor_all": True, "rarity_scale": ("C", "R", "E", "L"),
              "tempra_tardo": 10},
}
# CICATRICI 1.0 (2026-11-18): le regole di v0.2.12, congelate. Unica differenza tecnica: il limite di
# sicurezza sale a 18 round, perché Sanguinella (LDR-06, 6 Vite) con 6 Vite al round 15 perde al più
# tardi nel Ripristino di G1 del round 18 (§9.10). Le partite che finiscono entro il round 17 sono identiche.
PRESETS["V10"] = dict(PRESETS["V0212"], max_rounds=18)
# CICATRICI 1.1 (2026-12-22, Q-032): regole della 1.0 invariate, cambia solo il set (tcg/set/v1.1/: R1 + C1).
PRESETS["V11"] = dict(PRESETS["V10"])
# CICATRICI 1.2 (2026-12-22, Q-033): regole della 1.1 + il sangue paga, Cicatrice che paga, Rimarginare rapido, Marea dal round 8.
# Carte: quelle della 1.1 (tcg/set/v1.2/ = copia di tcg/set/v1.1/).
PRESETS["V12"] = dict(PRESETS["V11"], ferita_brace="costo", cicatrice_paga=True, rim_ruota=False, marea_round=8)
# CICATRICI 1.3 (Q-034, tavolo dei 7, 2026-12-22, bozza per playtest): regole della 1.1 (niente Marea, niente "il sangue
# paga", niente Cicatrice che paga) + Cicatrice che para, Rimarginare rapido, Spezza in difesa gratis (a 1 gemma non conveniva mai); compensazione di G2
# come la 1.1 (tarata sull'IA forte, scelta di Vittorio); set tcg/set/v1.3 da rilascio/congela_v13.sh (Spezza, Scia, Esumare, Sigilla, Tattiche modali).
PRESETS["V13"] = dict(PRESETS["V11"], reazione_paga="cicatrice", rim_ruota=False,
                      ia_valore_reliquia=0.4, no_giocate_a_vuoto=True, scia_profondita=2, ia_scia=True,
                      scintilla_extra_rounds=(7, 9, 11, 13, 15, 17))   # Q-034 giro 12: G2 +1 gemma anche nei round dispari dal 7
# CICATRICI 1.4 (Q-035, rifondazione per le combo, in prova): V13 + Fianco, Ingresso pronto, Attizzare (= bruciare, non G1 nel
# round 1). La Cicatrice che para resta (A/B Q-035: senza, le Reazioni scendevano da 1.6 a 0.7 a partita e la distanza da
# 7 a 18). Risonanza, Cenere e Stirpe stanno nelle carte (set tcg/set/v1.4).
PRESETS["V14"] = dict(PRESETS["V13"], fianco=True, entra_pronta=True, bruciare=True, attizzare_no_g1_r1=True,
                      passaggio_unico=True, raddrizza_una_volta=True, congedo=True, attizza_senza_giocata=True,   # Q-035 giro 5 (in prova)
                      fresca=True, raddrizza_solo_tuo_turno=True,   # Q-035 giro 6: contro lo stallo con il gioco forte
                         # Q-035 giro 4: si pesca 1 (Vittorio: la pesca sta nelle carte); Congedo a campo pieno
                      mazzo_vuoto_per_turno=True,   # Q-035 giro 3
                      scintilla_extra_rounds=(),   # Q-035 giro 9: con forte3 G1 39% → 50,7% senza la gemma dei dispari dal 7
                      eco_costo=1, eco_profondita=0, eco_solo_parola=True,   # Q-035 giro 20: Eco come parola chiave
                      eco_tipi=("tactic", "relic", "unit"),
                      richiamo="razza")   # Q-035 giro 27: Richiamo, un'Unità della razza di una tua Unità in campo costa 1 in meno (una volta per turno)
# CICATRICI 1.5 sperimentale (Q-035 giro 36, variante separata: la 1.4 resta com'è): più carte in gioco ogni turno.
# Il Richiamo fa anche pescare 1 carta (giro 38: se poi hai al massimo 4 carte in mano); il set tcg/set/v1.5
# (rilascio/congela_v15.sh) abbassa a 2 gemme il +1 di Arden. La correzione di Maera del giro 37 è tolta nel giro 38.
PRESETS["V15"] = dict(PRESETS["V14"], richiamo_pesca=1, richiamo_pesca_mano=4,   # giro 38: pesca solo con al massimo 4 carte in mano
                      mazzo_vuoto_innocuo=True)   # giro 37: a mazzo vuoto non peschi e basta (con la pesca in più il 9% delle partite finiva a mazzo vuoto)


def rules_from(spec, base=B0):
    """A preset name, a JSON file {"base": preset, "set": {...}} or a dict."""
    import json
    import os
    if isinstance(spec, str) and spec in PRESETS:
        return base.with_(**PRESETS[spec])
    if isinstance(spec, str):
        if not os.path.exists(spec):
            raise ValueError(f"variante sconosciuta: {spec}")
        with open(spec, encoding="utf-8") as f:
            spec = json.load(f)
    r = rules_from(spec["base"], base) if spec.get("base") else base
    unknown = set(spec.get("set", {})) - set(Rules2.__dataclass_fields__)
    if unknown:
        raise ValueError(f"parametri sconosciuti: {sorted(unknown)}")
    return r.with_(**spec.get("set", {}))
