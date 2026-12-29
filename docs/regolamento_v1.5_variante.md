# CICATRICI 1.5 sperimentale: variante della 1.4

*Bozza del 2026-12-29 (Q-035 giri 36–38). È una variante separata per le prove: il testo completo resta quello della 1.4 (`docs/regolamento_v1.4.md`), e dal 2026-12-29 l'app usa la 1.5 al posto della 1.4 (deciso da Vittorio).*

Si gioca con il regolamento della 1.4, con **tre differenze**.

## 1. Il Richiamo fa pescare (§12.5)

> **Richiamo**: **una volta per turno**, nella tua fase principale, un'Unità costa **1 gemma in meno** se controlli già un'Unità della **sua stessa razza**. **Quando la giochi così, pesca 1 carta**, se il tuo mazzo non è vuoto e se, giocata l'Unità, hai **al massimo 4 carte in mano**. Peschi subito, prima di pagare gli altri costi della carta e prima che l'Unità entri in campo. Le 4 carte si contano dopo che l'Unità e l'eventuale carta Attizzata hanno lasciato la mano.

Tutto il resto del Richiamo resta com'è: conta l'Unità in campo nel momento in cui scegli di giocare la carta, non vale per le Reazioni e non porta il costo sotto 0. [`richiamo` "razza", `richiamo_pesca` 1, `richiamo_pesca_mano` 4; preset `V15`]

Il Richiamo guarda solo il momento in cui scegli di giocare la carta: se dopo congedi o sacrifichi l'Unità della stessa razza, lo sconto e la pesca restano.

Nel glossario: **Richiamo**: una volta per turno un'Unità costa 1 gemma in meno e ti fa pescare 1 carta (se poi hai al massimo 4 carte in mano), se controlli già un'Unità della sua razza.

## 2. Arden torna a 2 gemme

> **Arden, Fabbro di Guerra** (Rosso/Verde). Base: ogni tuo personaggio che attacca ha +1 in questo scontro, se nell'impegno hai almeno **2** gemme (nella 1.4: 3). Risvegliato: invariato.

## 3. Mazzo vuoto (§9.6 e §9.7)

> Se devi pescare e il tuo mazzo è vuoto, **non peschi e basta**: non perdi Vite e non perdi la partita. [`mazzo_vuoto_innocuo`]

Sparisce quindi la seconda condizione di vittoria del §9.7 (vincere quando l'avversario pesca da un mazzo vuoto a 0 Vite): si vince col colpo finale o col Crepuscolo. Le carte che dicono "se il tuo mazzo non è vuoto" (65 su 190) restano come sono e restano vere: non vanno ristampate.

## Perché

In nove giri di prove sulle carte le misure del simulatore erano ferme: circa 1,5 carte giocate per turno e 1,85–1,89 usi diversi della mano. Il limite era quante carte entrano in mano, non il testo delle carte. Con il Richiamo che pesca, la carta in più arriva da una combinazione (due Unità della stessa razza), come chiesto: niente pesca extra fissa a inizio turno.

IA a profondità doppia (forte3:20), 300 partite per braccio:

| | 1.4 | 1.5 sperimentale |
|---|---|---|
| Carte giocate per turno | 1,53 | 1,74 |
| Usi diversi della mano per turno | 1,89 | 2,08 |
| Combinazioni per turno (sinergie) | 1,88 | 2,07 |
| Combinazioni scritte sulle carte (senza Richiamo) | 1,37 | 1,53 |
| Leader (vittorie %) | 47–56 | 42–54 |
| Chi gioca per primo vince | 51,0% | 49,3% |
| Round medi / Crepuscolo | 12,4 / 17,0% | 12,7 / 17,7% |

Senza la correzione di Arden, Arden scendeva al 39% (le liste lente sfruttano di più le carte in più). Dati e dettagli: `tcg/swarm/questioni/Q-035_rifondazione_combo/ab_giro36_flusso.md`.

**Giro 37.** Con la carta in più il mazzo finiva prima: il 9% delle partite si chiudeva a mazzo vuoto (nella 1.4 lo 0,3%), una sconfitta che non si può contrastare. Con il mazzo vuoto innocuo queste partite spariscono, ma più partite finivano al Crepuscolo (21%) e le mani restavano piene. Dettagli: `ab_giro37_mazzo_vuoto.md`.

**Giro 38.** Con il tetto di 4 carte in mano per la pesca del Richiamo, su un campione nuovo (IA a profondità doppia, 300 partite): Leader fra 41 (Thorn) e 55% (Maera), 1,74 carte giocate e 2,07 usi diversi per turno, sinergie 2,11 (scritte sulle carte 1,57), Crepuscolo 18%, turni con 6 o più carte in mano dal 49 al 42%, mazzo vuoto 0, round medi 12,8. La correzione di Maera del giro 37 non serve più (con lei Maera arrivava al 60%) ed è tolta. Dettagli: `ab_giro38_tetto.md`.

Set: `tcg/set/v1.5/`, generato da `rilascio/congela_v15.sh` (la 1.4 più le patch in `rilascio/v15/`).
