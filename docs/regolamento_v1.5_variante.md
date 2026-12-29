# CICATRICI 1.5 sperimentale: variante della 1.4

*Bozza del 2026-12-29 (Q-035 giri 36–37). È una variante separata per le prove: la 1.4 (`docs/regolamento_v1.4.md`) resta il regolamento di riferimento e l'app continua a usarla. Per tornare indietro basta giocare la 1.4.*

Si gioca con il regolamento della 1.4, con **quattro differenze**.

## 1. Il Richiamo fa pescare (§12.5)

> **Richiamo**: **una volta per turno**, nella tua fase principale, un'Unità costa **1 gemma in meno** se controlli già un'Unità della **sua stessa razza**. **Quando la giochi così, pesca 1 carta** (se il tuo mazzo non è vuoto).

Tutto il resto del Richiamo resta com'è: conta l'Unità in campo nel momento in cui scegli di giocare la carta, non vale per le Reazioni e non porta il costo sotto 0. [`richiamo` "razza", `richiamo_pesca` 1; preset `V15`]

Nel glossario: **Richiamo**: una volta per turno un'Unità costa 1 gemma in meno e ti fa pescare 1 carta, se controlli già un'Unità della sua razza.

## 2. Arden torna a 2 gemme

> **Arden, Fabbro di Guerra** (Rosso/Verde). Base: ogni tuo personaggio che attacca ha +1 in questo scontro, se nell'impegno hai almeno **2** gemme (nella 1.4: 3). Risvegliato: invariato.

## 3. Mazzo vuoto (§9.6 e §9.7)

> Se devi pescare e il tuo mazzo è vuoto, **non peschi e basta**: non perdi Vite e non perdi la partita. [`mazzo_vuoto_innocuo`]

Sparisce quindi la seconda condizione di vittoria del §9.7 (vincere quando l'avversario pesca da un mazzo vuoto a 0 Vite): si vince col colpo finale o col Crepuscolo. Le carte che dicono "se il tuo mazzo non è vuoto" restano come sono.

## 4. Maera: il −2 con 1 gemma

> **Maera, Custode del Passo** (Blu/Nero). Base: quando difendi, se hai almeno **1** gemma di Parata, l'attaccante ha −2 in questo scontro (nella 1.4: 2 gemme). Risvegliato: invariato.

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

**Giro 37.** Con la carta in più il mazzo finiva prima: il 9% delle partite si chiudeva a mazzo vuoto (nella 1.4 lo 0,3%), una sconfitta che non si può contrastare. Con il mazzo vuoto innocuo queste partite spariscono, ma Maera scende al 30%, perché vinceva anche facendo finire il mazzo all'avversario: da qui la differenza 4. Con l'IA a profondità doppia (300 partite): Leader fra 43 (Arden, Sanguinella) e 59% (Maera, Thorn), 1,76 carte giocate e 2,10 usi diversi per turno, sinergie 2,10, G1 49%, Crepuscolo 21%, round medi 13,0. Dettagli: `ab_giro37_mazzo_vuoto.md`.

Set: `tcg/set/v1.5/`, generato da `rilascio/congela_v15.sh` (la 1.4 più le patch in `rilascio/v15/`).
