# Simulatore di CICATRICI

Ambiente di simulazione per il regolamento in `docs/regolamento_v0.1.md`. Serve allo swarm di agenti per giocare migliaia di partite, misurare le metriche dei pilastri (`docs/pilastri_design.md`) e decidere i disaccordi con i dati.

Il gioco è **in fase di creazione**: regole e carte cambieranno spesso. Per questo il motore contiene solo lo scheletro e tutto il resto è modificabile senza toccarlo.

| Cosa vuoi cambiare | Dove | Serve toccare il motore? |
|---|---|---|
| Un numero (Vita, Saldo, Guardia, turno del Crepuscolo…) | `sim/config.py`, classe `Rules` | No |
| Accendere o spegnere una regola | `Rules.modules` in `sim/config.py` | No |
| Aggiungere una regola nuova | una classe in `sim/rules.py` + il suo nome in `Rules.modules` | No |
| Aggiungere o modificare una carta o un Leader | `sim/data/cards_v0.json` | No |
| Un mazzo | `sim/decks/*.json` | No |
| Una variante da confrontare | `VARIANTS` in `sim/config.py` | No |

## Uso rapido

```bash
python -m sim.run torneo --games 200                 # tutti i mazzi contro tutti, IA semplice
python -m sim.run torneo --games 50 --agents forte:200
python -m sim.run varianti --games 200 --variants default V1b_per_attack V2_g2_six
python -m sim.run ia --games 6 --strong forte:150    # controllo: l'IA forte batte la semplice?
python -m sim.run trappola --games 100              # controllo: il mazzo con la carta rotta vince?
python -m sim.run partita arden_rosso_verde maera_blu_nero --seed 3   # replay leggibile
python -m sim.esperimento --base default --variante V1b=V1b_per_attack --partite 200 --out <cartella>
python tests/test_engine.py
```

### Giocare una partita a mano (playtester)

Un lato lo gioca un agente o una persona, una decisione per comando; l'altro lo gioca l'IA.
Si vede solo l'informazione visibile a quel giocatore e le azioni legali numerate.

```bash
python -m sim.gioca nuova --mazzo maera_blu_nero --contro arden_rosso_verde --ia semplice --seed 3 --file p.json
python -m sim.gioca mossa --file p.json 2      # sceglie l'azione numero 2
python -m sim.gioca stato --file p.json --log  # stato e registro completo
```

Ogni comando scrive un report in markdown e i dati grezzi in json dentro `reports/`. Il report riporta la versione delle regole, i moduli attivi e i parametri diversi dal default, così ogni numero è tracciabile.

## Architettura

- `engine.py` — lo scheletro: zone, turno, Fornace/Brace/Guardia, giocare carte, infondere, combattimento in 9 passi con le due decisioni del difensore (intercetto e reazione), Vita/Cicatrici e colpo finale. È una macchina a punti di decisione: `decider()`, `legal_actions()`, `step(azione)`.
- `rules.py` — i moduli di regola: `primo_turno`, `scintilla`, `saldo`, `clessidra`, `crepuscolo_terminale`, `risveglio`, `rimarginare`, `ultimo_respiro`, più quelli delle varianti (`reazione_per_attacco`, `riscossa`, `crepuscolo_bozza`, `risveglio_a_tempo`). Ogni modulo usa solo gli "agganci" elencati in cima al file.
- `effects.py` — interprete del linguaggio delle carte (sotto).
- `cards.py` — carica carte e Leader dai json e controlla la legalità dei mazzi.
- `agents.py` — IA `random`, `semplice` (priorità scritte a mano, veloce) e `forte` (Monte Carlo tree search con campionamento delle informazioni nascoste).
- `run.py` — partite in parallelo, metriche con intervallo di confidenza al 95%, statistiche per carta, report.

## Linguaggio delle carte

Una carta è un oggetto json:

```json
{"id": "sentinella", "name": "Sentinella del Guado", "type": "unit", "cost": 2, "colors": ["B"], "power": 3,
 "keywords": ["scudo"],
 "abilities": [{"trigger": "on_intercept", "do": [{"op": "gain_guard", "n": 1}]}],
 "text": "Scudo. Quando intercetta, ottieni 1 Guardia."}
```

- `type`: `unit`, `tactic`, `reaction`, `relic`.
- `keywords`: `assalto`, `scudo`, `bracconiere` (valore in `kw_params`), più parole descrittive libere (`furia`, `infuso`).
- `abilities`: lista di abilità.
  - Trigger: `{"trigger": EVENTO, "if": [CONDIZIONI], "once_per_turn": true, "do": [OPERAZIONI]}`.
    Eventi: `on_enter`, `on_attack`, `on_intercept`, `on_intercepted` (sull'Unità attaccante quando viene intercettata, dopo `on_intercept`), `on_infuse`, `on_defeats_attacker`, `on_own_unit_defeats_exposed`, `on_guard_discarded` (nel Ripristino, se la Guardia scartata è almeno 1; il numero è `"@n"`).
  - Statiche: `{"static": "power", "value": 3, "if": [{"furia": 2}]}` (sulla carta stessa) oppure con `"applies_to": SELETTORE` (aura su altre Unità); `{"static": "guard_max", "value": 1, "cap": 4}` (`cap` facoltativo: il massimo di Guardia non supera 4 per effetto di questa carta; vale da Leader, Reliquie e Unità).
- `play` (Tattiche): `{"target": SELETTORE, "costs": [{"lose_life": 1, "floor": 1}], "do": [...]}`.
- `react` (Reazioni): `{"costs": [...], "do": [...], "do_from_scars": [...]}`; il costo in Guardia è `cost`.
- Costi extra su qualsiasi carta: `"costs": [{"lose_life": N, "floor": F}]` al livello della carta (Unità, Reliquie, Tattiche, Reazioni) o dentro `play`/`react`. La carta è giocabile solo se restano almeno F Vite e il Saldo lo permette; le Vite pagate contano nel Saldo e diventano Cicatrici.
- Condizioni: `furia N`, `scars_ge N`, `infusion_count N`, `awakened true/false`, `is_second_player true/false` (il proprietario è G2), `life_behind_ge N` (Vite avversarie − Vite proprie ≥ N), `life_le N`.
- Selettori: `{"side": "own"|"opp", "kind": "unit", "cost_le": 3, "exposed": true, "power_le": 4, "inf_ge": 2, "keyword": "assalto"}`. `cost_le` e `power_le` accettano anche valori dinamici, per esempio `"power_le": "@scars"`.
- Operazioni: `draw`, `gain_guard`, `temp_power`, `perm_power`, `expose`, `defeat`, `give_renew`, `att_mod`, `def_mod`, `after_combat_ready_interceptor`, `steal_infusion`, `unblockable` (il bersaglio non può essere intercettato fino a fine turno; usata in `on_attack` vale già per quell'attacco). Bersagli: `self`, `infused`, `chosen`.
- Un numero può essere scritto `"@nome"` (o `"-@nome"`):
  - valori dinamici visti dal proprietario della carta: `@scars`, `@opp_scars`, `@life`, `@opp_life`, `@hand`, `@guard`;
  - `@n`: il numero portato dall'evento (per esempio la Guardia scartata);
  - qualsiasi altro nome legge il parametro da `Rules`, così un valore da tarare resta nella configurazione.

I Leader hanno `base` e `awakened`, liste di abilità con in più: `{"activated": true, "exhaust": true, "cost": 2, "target": ..., "do": [...]}`, `{"reaction": true, "guard_cost": 1, "do": [...]}` e `{"modifier": NOME, "value": ...}` (`parry_per_guard`, `rim_free_once`, `rim_keeps_furia`).

Se una carta nuova ha bisogno di un'operazione o di un evento che non esiste, si aggiunge a `effects.py` (una funzione, nessuna modifica al motore) e si documenta qui.

## Limiti noti (v0)

- Le carte `[test]` sono riempitivi senza testo, servono solo a fare mazzi da 40 finché il passo 3 non produce il set vero.
- L'IA semplice usa priorità fisse; l'IA forte campiona le informazioni nascoste ma gioca i rollout con l'IA semplice, quindi sottovaluta combo che la semplice non conosce.
- L'IA forte con 100 iterazioni batte la semplice solo nel 53% dei casi (obiettivo 65%) e costa circa 4 secondi a partita per core: per i tornei di massa si usa la semplice, la forte serve per i controlli a campione.
- Mulligan e scarti per limite di mano usano una regola fissa, non una decisione dell'IA.

## Nucleo v0.2 (`sim/v02/`)

Motore, IA e runner del nucleo v0.2 ratificato (Q-013, `docs/regolamento_v1.0.md`). Le regole sono un dataclass (`sim/v02/config.py`): ogni scelta aperta è un parametro, ogni variante un preset o un file JSON `{"base": preset, "set": {...}}`. Preset `V0212` (**default** dalla v0.2.12) = `V027` più Tempra 3 dal round 10 (`tempra_tardo` 10, Q-028 e Q-031); la Vita iniziale per Leader del ciclo 05 è un dato del set (`life` del Leader, R-032). Preset `V027` = nucleo v0.2.7: le partite di `V026` più la costruzione del mazzo di Q-026 (2 copie per nome, Leggendarie in 1 copia, multicolore con tutti i colori nel Leader, scala di rarità C/R/E/L; parametri `deck_size`, `max_copies`, `copies_by_name`, `max_copies_rarity`, `multicolor_all`, `rarity_scale`). Preset `V026` (default fino alla v0.2.11, 3 copie per ID come prima) = nucleo v0.2.6 (V024 con P6 ritarata da Q-022 sull'IA forte: G2 +1 gemma nei soli round 1 e 3); `V024` = nucleo v0.2.4 (V02 + Q-019: Crepuscolo di round nel Ripristino di G1 per entrambi, spareggio meno Vite poi G1, G2 +1 gemma nei round 1, 3 e 5), riferimento di E-024; `V02` = nucleo di Q-013, riferimento del ciclo carte 01 (E-020); `B0` = base dell'esperimento; `V1B_sequenziale`, `V2B_scoperto`, `V3B_opposizione_dopo`, `V4B_raddrizzo_fine`, `S_scudo_pareggi`.

```bash
python3 -m sim.v02.run torneo --partite 500            # metriche e fasce dei pilastri, mirror su tutti i mazzi
python3 -m sim.v02.run torneo --partite 0 --incroci 400 # incroci fra mazzi diversi
python3 -m sim.v02.run ab --base V02 --variante mia.json --partite 2500   # A/B appaiato
python3 -m sim.v02.run collaudo --variante V02          # sfruttabilità dell'IA del pugno
python3 -m sim.v02.run forte --forte forte:30 --partite 75               # IA forte contro semplice
python3 -m sim.v02.run partita arden_rosso_verde maera_blu_nero          # una partita con log
python3 -m sim.v02.run vita --partite 200               # M14: IA che paga sempre i costi in Vita
python3 tests/test_v02.py
```

IA: `semplice` (euristiche + equilibrio del pugno con regret matching, prezzo-ombra λ=0.03 per gemma), `vita` (semplice, ma paga sempre i costi in Vita), `det` (pugno deterministico), `br` (miglior risposta, per il collaudo), `forte:N` (MCTS con rollout semplici, ~1–2 s a partita con Tempra 4). Carte convertite da v0.1 in `sim/v02/cards_v02.json`. Esperimenti in `/mnt/project-files/tcg/swarm/esperimenti/E-014/`.

**Primitive R-005** (set v0.2, forme esatte in `/mnt/project-files/tcg/set/richieste/R-005_risposta.md`):
- parole chiave lette dal motore: `assalto`, `scudo` (vince i pareggi quando è il bersaglio, anche cacciato), `bracconiere` (+X quando attacca un'Unità), `caccia` (azione `("attack", uid, bersaglio)` su qualsiasi Unità avversaria; si oppone solo un'altra Unità). `impeto` è descrittiva (`infuso` è accettato come alias nei file vecchi);
- trigger `on_attack_defeats_unit` (Rinnovo) e op con `"target": "self" | "opposer" | "chosen"`;
- `costs` (Vita) dentro le abilità ⟳; valori dinamici `{"scars": "own"}` nei selettori; selettori con `"if"` e `"any"`;
- `"if"` su una singola op; condizioni `deck_nonempty`, `target_is_unit`, `opposing`, `attacker_has`; `pugno_ge` sul bersaglio legge solo la Parata (gemme dopo il costo della Reazione);
- Reazioni: `draw` (in C4) e op su Unità (`raddrizza` l'Unità che si opponeva, dopo lo scontro); `guard_max` con `"cap"` applicato per ultimo.

**R-025 (Q-026)**: costi aggiuntivi `{"stanca_own": N}` (Stanca N tue Unità Pronte) e `{"any": [costo, costo]}` (paghi uno dei due a scelta, es. `{"any": [{"lose_life": 1, "floor": 1}, {"stanca_own": 1}]}`). Ogni modo di pagare è un'azione legale a sé (quinto elemento per le ⟳, quarto per `play`), quindi nessuno viene provato prima degli altri; le carte con soli costi in Vita hanno le azioni di prima e ridanno le stesse partite. L'IA semplice, a parità, Stanca la sua Unità più debole prima di perdere Vita. Il limite di copie è una regola (`decks.limits(rules)`, `decks.problems(..., rules, info)`; `decks.load(ref, rules)`), il nome della carta (`name`) raggruppa le gemelle. Il report del torneo ha in più le tabelle di M5: Rimarginare e costi in Vita per mazzo e per round, costo scelto per carta (`<carta> vita` / `<carta> stanca`), vittorie per round finale.

**R-026 (Q-027)**: primitive per le carte dell'interattività.
- `{"op": "bounce"}` (con `target`/`sel` come `defeat`): l'Unità torna in mano al suo proprietario. Il filtro di NEW-I03 è il selettore della Tattica (`{"side": "opp", "ready": true, "cost_le": 4}`).
- Evento `on_rim` ("Quando il tuo Leader Rimargina"): scatta dopo che la Cicatrice è tornata in mano, quindi `{"scars": "own"}` conta le Cicatrici rimaste. NEW-I09: `target` `{"side": "opp", "ready": true, "power_le": {"scars": "own"}}` + `stanca`; NEW-I10: `raddrizza` con `target: "self"` e `sel: {"ready": false}`.
- Costo `{"sacrifice": N}`: N tue Unità Pronte senza Assalto vanno negli Scarti; ogni scelta è un'azione legale a sé (`("sacrifica", uid)` nel piano), e la Tattica non può sacrificare il suo bersaglio. `valida` applica G1: `sacrifice` solo nei costi di una Tattica, e una Tattica con sacrificio non può avere `draw` né `recover`.
- `{"op": "recover", "from": "discard", "sel": {"kind": "unit", "cost_le": 2, "without_trigger": "on_enter"}, "n": 1}`: riprendi in mano dai tuoi Scarti una carta che soddisfa il filtro; la sceglie il motore come i bersagli dei trigger (costo, poi Forza più alti). G2 è la regola `g2_recupero` (default vera): non si riprende una carta che a sua volta prende dagli Scarti.
- Reazioni: `react.play_if` (condizioni) le rende giocabili solo se valgono; la condizione `no_own_gems` vale se l'impegno del difensore in C4 è vuoto (tutte le gemme, compresa quella che pagherebbe la Reazione). Il costo minimo di una Reazione è la regola `react_min_cost`, ora 0 come in §8 C4 (a) (prima il motore usava 1 senza dirlo; nessuna Reazione del set costa 0, quindi le partite vecchie si ripetono identiche).
- Report: tabella "R-026 (Q-027)" per mazzo con Unità ferme (M6), Reazioni per scontro difeso, rimozioni per fonte (`sconfiggi` = effetti, `caccia`, `rimbalzo`, `sacrificio` delle tue Unità), Unità avversarie sconfitte in scontro (Caccia compresa), sacrifici e recuperi a partita.

**R-027 (Q-029)**: regola `reazione_da_cicatrice_costo` (gemme in più per una Reazione giocata da una Cicatrice dritta; P9b la prova a −1, mai sotto `react_min_cost`). Contatore `react_legal`: scontri difesi in cui il difensore aveva una Reazione giocabile (costo pagabile con la sua Guardia e `play_if` vero), nell'ultima colonna della tabella R-026 accanto alle Reazioni giocate; M1 resta com'era. Le partite con il default 0 sono identiche a prima. Diagnostica P9b (tabella "R-027 P9b"): per ogni scontro difeso e per fonte (mano / Cicatrice) conta se una Reazione era disponibile, giocabile con tutta la Guardia, legale con le gemme impegnate e giocata, separando gli scontri in cui il difensore ha impegnato gemme da quelli a zero. `valida` controlla le leggi 12, 13 e 15 del §14: niente costi in Vita sulle Reazioni (anche dentro `any`), `deck_nonempty` su ogni `draw` delle Reazioni e dei trigger che possono scattare nel turno avversario (`on_oppose`, `on_defeats_attacker`, `on_own_reaction`, `on_own_unit_defeats_unit`), e una Reazione a costo 0 con `play_if` e senza op con `target`.

**R-028 (Q-028), leve di ritmo in prova, tutte spente per default (replay identici)**: `bruciare` (una volta per turno, giocando una carta con costo ≥1 nella fase principale, scarti un'altra carta dalla mano che paga 1 gemma; la giocata con Bruciare è un'azione legale a sé con `"brucia"` in coda, poi la fase `brucia` offre una scelta per ogni carta della mano; l'IA forte cerca sulla giocata, la carta bruciata la sceglie la regola dell'IA semplice: niente Reazioni, fino al round 5 la più cara, poi la meno cara), `bruciare_min_mano` (V1b: solo con almeno N carte in mano), `tempra_tardo` (dal round N Tempra −1 per entrambi), `allo_scoperto` (Leader a 0 Vite: Tempra −1). Parola chiave `breccia`: se l'Unità batte chi si oppone, il Leader avversario perde 1 Vita nel rispetto del Saldo (senza colpo finale). Tabella "R-028 (Q-028): ritmo" nel report: partite chiuse dal Crepuscolo, serie più lunga senza Vite perse nei round 4–10, round dopo il primo 0 Vite, ribaltamenti da 0 Vite, vittorie entro il round 5, turni vuoti nei round 1–3, turni senza giocare carte, mano piena senza nulla di giocabile, carte bruciate, Unità che non attaccano divise in "si è opposta" e "mai coinvolta" (M6), R-017 entro il round 6, Vite tolte da Breccia. **R-027 P7 (c)**: `scudo` = `vince_pareggi_se_pronta`: lo Scudo vince i pareggi solo se è Pronto al momento dello scontro, cioè da bersaglio cacciato ancora Pronto; chi si oppone si è ruotato in C2 e non li vince. Tabella "R-027 P7: Scudo" nel report (solo lettura, replay identici): opposizioni per scontro difeso e quante con Scudo, opposizioni ripetute della stessa Unità nel turno (tutte e con Scudo), Unità con Scudo rimosse per fonte (scontro, caccia, attacco, effetti avversari sconfiggi/rimbalzo, sacrificio), colpi al Leader avversario. Tabella "R-028 V3: Brecce per carta" (solo se una carta ha Breccia): per carta, quante volte ha battuto chi si opponeva, quante Vite ha tolto (e quante nella sconfitta reciproca), quante Brecce ha bloccato il Saldo o il Leader già a 0 Vite.

**R-031 (ciclo 05, E-036)**, replay identici: condizioni di scontro `first_attack_kw` (l'attaccante è la prima Unità del suo controllore con quella parola chiave a dichiarare un attacco in questo turno; il registro si azzera nel Ripristino e passa ai cloni dell'IA, quindi le previsioni leggono lo stato del turno vero) e `target_has` (il bersaglio finale, preda di Caccia o chi si oppone, ha quella parola chiave; gemella di `attacker_has`). Tabella "R-031: attivazioni del Leader per lato" nel report: le attivazioni del Leader della colonna R-012 divise fra Base e Risvegliato, secondo il lato al momento dell'attivazione (record: `stats["leader_act_side"]`).

**R-032 (ciclo 05/06, leve dure)**, replay identici: campi opzionali `life` e `tempra` (interi ≥ 1) sul Leader nel file delle carte. `life` sono le Vite iniziali di quel Leader, `tempra` la sua Tempra; senza i campi valgono `life` e `tempra` della configurazione. La V2 A (`tempra_tardo`) toglie 1 dal suo round anche al valore del Leader, salvo che il Leader abbia `tempra_fissa: true` (la sua Tempra non scende con A). Se la configurazione ha `tempra_awakened`, il Leader Risvegliato usa quella.

**R-006**: il caricamento delle carte è **stretto** (`sim/v02/validate.py`): chiave, condizione, evento, op o campo di selettore sconosciuti danno `ValueError` con l'id della carta (liberi i campi che iniziano con `_` e quelli descrittivi: `text`, `name`, `rarity`, `slot`, `tags`, `intent`, ...). Primitive in più: `"target"` nei trigger (bersaglio scelto dal motore: Forza più alta, poi costo), `"stack": false`, trigger delle Reliquie in `fire_global`, eventi `on_own_reaction` e `on_own_unit_attack_defeats_unit`, valore `{"n": 2, "plus": 1, "if": [...]}`, op con `"target": "attacker"` e `"sel"`, condizioni `react_from_scars` e `hunted_ready`, `opposing` nelle statiche `combat`, selettore `"kind": "unit"`.

```bash
python3 -m sim.v02.run valida set.json --mazzi mazzi.json       # tutti gli errori di carte e mazzi
python3 -m sim.v02.run valida set.json --mazzi mazzi.json --variante V027   # con la costruzione di Q-026
python3 -m sim.v02.run torneo --carte set.json --mazzi mazzi.json --incroci 20
```
`--mazzi` accetta nomi di `sim/decks`, file `.json` con un mazzo (`cards` come `{id: copie}` o lista di id) o con più mazzi (`{"mazzi": [...]}`, anche `file.json#nome`); i mazzi si controllano sul database v0.2 caricato.

Il report di `torneo` ha una tabella **M1–M15** (Reazioni disponibili/giocate/decisive, scontri decisi prima dell'impegno, Caccia, Unità ferme, colore minore e presenza degli slot nei mazzi vincenti, attivazioni per carta...). M4 usa la monotonia di Fa nelle gemme: 2 calcoli puri per ogni risposta del difensore (+~18% di tempo sul torneo). M10/M15 leggono i file dei mazzi; M15 usa il campo facoltativo `"slot"` delle carte.

## Strumenti della 1.1 (Q-032)

Per le meccaniche e le carte poco usate. Tutti in sola lettura sul set congelato: il set candidato è il set della 1.0 più una o più patch.

```bash
python3 -m sim.v02.uso --carte SET.json --mazzi MAZZI.json --ia semplice --incroci 300 --out DIR   # censimento d'uso
python3 -m sim.v02.patch11 --patch sim/v02/v11/patch/R1_reazioni.json sim/v02/v11/patch/C1_carte_deboli.json --out DIR
python3 -m sim.v02.ab11 --bracci base=sim/v02/v11/bracci/base.json B=braccio.json --ia forte:10 --incroci 20 --out DIR
python3 -m sim.v02.vaglio11 --prove sim/v02/v11/prove_fuori_lista.json --ia vita --out DIR       # carte in nessuna lista
```

- `uso.py`: per carta % giocata (giocate / pescate, Reazioni comprese), vittorie quando giocata e quando pescata ma ferma; per mazzo l'uso delle meccaniche (Rimarginare, Reazioni e da Cicatrice, Guardia formata e impegnata, gemme in attacco, Caccia, opposizioni, costi in Vita, Brace persa, turni senza carte, Unità ferme, Reliquie, Crepuscolo).
- `ab11.py`: A/B appaiato in cui ogni braccio è un file `{"regole", "carte", "mazzi", "solo_rif"}`; riporta vittorie per Leader, distanza dalla fascia 45–55, ritmo e meccaniche.
- `patch11.py`: patch json con `carte`, `leader`, `nuove`, `via`, `mazzi`, `nomi`; scrive carte, mazzi, nomi e l'elenco delle patch.
- `vaglio11.py`: una carta X al posto di Y in una lista ospite, stessa lista contro le altre rif_ con gli stessi semi.
- Leve di nucleo come parametri, spente per default (replay di V10 identici): `rim_brace` (costo di Rimarginare), `rim_ruota` (falso: Rimarginare non ruota il Leader, una volta per turno), `parata_unita` (Parata per gemma quando il bersaglio è un'Unità). File di regole in `sim/v02/v11/regole/`.
- Contatori nuovi (solo lettura): `react_by` (Reazioni pagate per carta e origine), `brace_presa`, `brace_persa`.

## CICATRICI 1.2 (Q-033)

Preset `V12` = `V11` più quattro regole, tutte parametri di `Rules2` spenti negli altri preset: `ferita_brace="costo"` (Vita persa come costo dà 1 Brace), `cicatrice_paga` (una volta per turno una Cicatrice dritta paga 1 gemma: azione `play` con marcatore finale `"cicatrice"`), `rim_ruota=False` (Rimarginare non ruota il Leader, una volta per turno), `marea_round=8` (dal round 8 la gemma d'attacco vale quanto la Parata). Altre leve misurate e scartate: `ferita_brace="tutte"`, `rim_cura`, `slancio`. Bracci in `sim/v02/v11/bracci/q33_*.json`; set da `rilascio/congela_v12.sh`.
