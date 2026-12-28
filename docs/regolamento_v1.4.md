# CICATRICI — Regolamento 1.4 (bozza)

| Campo | Valore |
|---|---|
| Versione | **v1.4, bozza (aggiornata al 2026-12-28, Q-035 fino al giro 32)**: regole della 1.3 più la rifondazione per le combo di Q-035 (riquadro "Cosa cambia dalla 1.3"); carte del set `tcg/set/v1.4/` (da `rilascio/congela_v14.sh`, patch in `rilascio/q035/`). Prima: v1.3 (2026-12-22, Q-034, bozza), v1.2 (2026-12-22, Q-033), v1.1 (2026-12-22, solo carte), v1.0 (2026-11-18, le regole di v0.2.12, congelate). Storia: v0.2.12 (nucleo di v0.2.6 con Tempra 3 dal round 10 da Q-028/Q-031; costruzione del mazzo da Q-026; leggi di design, P6, P7 e P9b confermate da Q-029; Vita iniziale per Leader da Q-031) |
| Data | 2026-12-23, aggiornata il 2026-12-28 (1.3: 2026-12-22; 1.0: 2026-11-18) |
| Stato | **1.4 in prova: non è congelata.** Le regole possono ancora cambiare con le prossime iterazioni di Q-035 e con i playtest. Nel simulatore è il preset `V14`; il set è `tcg/set/v1.4/` (regole `regole_v1.4.json` = `V14`). La 1.0 resta congelata in `regolamento_v1.0.md`; la 1.2 e la 1.3 restano in `regolamento_v1.2.md` e `regolamento_v1.3.md`. Nucleo ratificato dallo swarm (Q-013, 8/8 APPROVO); pilastri 2, 3, 4 e 6 già riscritti per v0.2 (Q-013 e Q-017, `pilastri_design_v0.2.md`); P6, P7 e P9b confermate da Q-029 (§17) |
| Fonte normativa | `swarm/questioni/Q-013_rework_nucleo_v0.2/esito.md`, sezione A "Specifica consolidata"; per la 1.3 `swarm/questioni/Q-034_tavolo_combo/esito_voto.md` ed `esito_voto_2.md`; per la 1.4 `swarm/questioni/Q-035_rifondazione_combo/esito_voto.md` e `guida_carte.md`, con il motore `sim/v02/engine.py` (preset `V14`) come riferimento. Dati: `swarm/esperimenti/E-014/sintesi_r3.md`; per la 1.4 `Q-035_rifondazione_combo/ab_q35_pacchetto.md`, `ab_giro2_pesca2.md`, `ab_liste_pesca2.md` |
| Sostituisce | `regolamento_v0.1.md`. Le parti di v0.1 non toccate da Q-013 restano valide e sono riportate qui |

> Convenzioni. "Deve", "non può", "è illegale" sono vincolanti anche per il simulatore. I punti marcati **[Px confermata da Q-029]** erano default scelti da un voto senza maggioranza, poi confermati con l'IA forte; storia, bracci misurati ed esiti nel §17. I nomi fra parentesi quadre, come [`tempra`], sono i parametri del simulatore (`sim/v02/config.py`; la 1.0 è il preset `V10`, uguale a `V0212`; la 1.1 è `V11`; la 1.3 è `V13`; la 1.4 è `V14`).

> **Cosa cambia dalla 1.3 (CICATRICI 1.4, Q-035)**. Obiettivo: le carte si combinano fra loro, ogni turno offre più giocate sensate e la stessa mano può fare cose diverse.
> 1. **La pesca sta nelle carte** (§6.2): a inizio turno peschi ancora **1 carta**, ma molte carte fanno pescare quando le combini (Risonanza, Cenere, Stirpe, Cicatrici, il modo "pesca 1" delle Tattiche). **Congedo** (§7.1): a campo pieno, giocando un'Unità ne metti una tua negli Scarti. [`pesca_turno` 1, `congedo`]
> 2. **Ingresso pronto** (§6.3, §7.1, §8): le Unità entrano **Pronte**, ma non attaccano nel turno in cui entrano; **Assalto** vuol dire "può attaccare nel turno in cui entra". [`entra_pronta` sì]
> 3. **Fianco** (§8 C1b, §12.2): dopo la dichiarazione d'attacco, prima l'attaccante e poi il difensore possono ruotare un'Unità Pronta con una riga "**Fianco:**"; chi combatte per quel lato prende quella riga per lo scontro. [`fianco` sì]
> 4. **Risonanza [tipo]** (§12.2): la carta in campo scatta la prima volta in ogni turno in cui giochi un'**altra** carta di quel tipo. Prende il posto della Scia.
> 5. **Attizzare** e **Cenere** (§6.3, §12.2): una volta per turno, quando giochi una carta, puoi pagarne 1 gemma mettendo negli Scarti un'altra carta dalla mano; una carta con "**Cenere:**" ha quell'effetto quando la Attizzi. G1 non Attizza nel round 1. Una carta Attizzata non torna nello stesso turno (**passaggio unico**). [`bruciare` sì, `attizzare_no_g1_r1` sì, `passaggio_unico` sì]
> 6. **Stirpe** (§12.2): l'effetto vale se controlli un'altra Unità della stessa **razza**; la razza è stampata sulle Unità (§7.1).
> 7. **Raddrizzare una volta** (§7.2): un'Unità si raddrizza per effetto di carta al massimo una volta per turno. [`raddrizza_una_volta` sì]
> 8. **Esce la Scia** (con le prime 2 carte degli Scarti tenute sfalsate). **Resta la Cicatrice che para** (§9.9) [A/B di Q-035: senza, le Reazioni scendevano da 1,6 a 0,7 a partita].
> 9. **Vita 5 per tutti i Leader** (§2.2) e la gemma in più di G2 solo nei round 1 e 3 (§5.2) [Q-035 giro 9].
> 10. **Ingresso a scelta** (§12.5): alcune Unità stampano due modi; quando le giochi ne scegli uno [Q-035 giro 16].
> 11. **Eco** (§12.5): una carta con Eco si gioca anche dai tuoi Scarti pagando 1 gemma in più, una volta per turno [`eco_costo` 1, Q-035 giro 20].
> 12. **Richiamo** (§12.5): una volta per turno un'Unità costa 1 gemma in meno se controlli già un'Unità della sua razza [`richiamo` "razza", Q-035 giro 27].
>
> Nessun segnalino nuovo: Ingresso pronto, Risonanza, Attizzare e Raddrizzare una volta valgono "per questo turno" e si ricordano a voce come il Rimarginare.

> **Cosa cambiava dalla 1.1 nella 1.3 (Q-034)** (storia; la Scia è uscita nella 1.4)
> 1. **Rimarginare rapido** (§10.2, già nella 1.2): costa 1 Brace e **non ruota il Leader**; una volta per turno. Il Leader può Rimarginare e attaccare nello stesso turno. [`rim_ruota` no]
> 2. **Cicatrice che para** (§9.9): una volta per scontro, quando giochi una Reazione, puoi mettere negli Scarti una tua Cicatrice **dritta** per pagare 1 gemma del suo costo. [`reazione_paga` cicatrice]
> 3. **Spezza** e **Spezza in difesa** (§12.2): alcune Reliquie si mettono negli Scarti per un effetto, nella tua fase principale oppure in C4 al posto della Reazione, senza pagare gemme. [`spezza_c4_costo` 0]
> 4. ~~**Scia [tipo]**: l'effetto valeva se una delle prime 2 carte dei tuoi Scarti era del tipo indicato~~ [`scia_profondita` 2]: tolta nella 1.4 (Q-035), sostituita dalla Risonanza.
> 5. **Regole degli Scarti** (§3.3): quando una carta arriva negli Scarti, chi sceglie l'ordine, e che cosa un recupero non può prendere. [`g2_recupero` sì]
> 6. **Verbi delle Reazioni** (§12.4): ogni Reazione apre con un verbo in grassetto preso da un glossario chiuso.
> 7. **Esumare**, **Sigilla**, **Stritola una Reliquia** e Tattiche **"Scegli uno"** (§12.5).
>
> Le altre tre regole della 1.2 (Q-033) **non** fanno parte né della 1.3 né della 1.4: la storia è nel §17.0b.

> **Cosa cambiava da v0.1** (storia)
> 1. Componenti: solo carte, gemme di una sola specie e una carta-tracciato del round. Spariscono Fornace, contatori, Scintilla.
> 2. Pronto/Ruotato sostituisce Esposto: Ruotata vuol dire solo "ha agito" e non rende bersaglio. I tuoi personaggi si raddrizzano nel tuo Ripristino.
> 3. Si attacca sempre il Leader avversario; il difensore può opporre una sua Unità Pronta.
> 4. Combattimento in 6 passi: l'attaccante impegna gemme a vista, poi il difensore risponde con la Guardia (+2 per gemma) e al massimo una Reazione.
> 5. Tempra del Leader 4 su entrambi i lati; dal round 10 scende a 3 (Q-028, v0.2.12).
> 6. Saldo e colpo finale si leggono dalle Cicatrici fresche: niente istantanea, niente contatore del Saldo.
> 7. Ultimo respiro diventa +1 Guardia Alle Corde; spariscono finestra e limite di reazioni.
> 8. Infondere sparisce ("se hai impegnato almeno N gemme"); le abilità di Reazione dei Leader sono statiche.
> 9. Esponi diventa Stanca, Intercetto diventa opposizione; lo Scudo vince i pareggi [P7 confermata da Q-029].
> 10. G2 prende 1 gemma in più nei round 1 e 3 e in ogni round dispari dal 7 (7, 9, 11, …) [Q-034 giro 12: il vantaggio di G1 cresceva nelle partite lunghe; tarata sull'IA forte come in Q-022].
> 11. Crepuscolo di round (Q-019): un solo controllo nel Ripristino di G1, per entrambi i Leader.

---

## 1. Panoramica

CICATRICI è un gioco di carte collezionabili 1 contro 1. Ogni giocatore guida un **Leader**, sempre in gioco, e un mazzo di 40 carte.

- Per vincere devi portare il Leader avversario **Alle Corde** (0 Vite) e poi metterlo a segno con un attacco quando non ha **Cicatrici fresche**: è il **colpo finale** (§9). Le Cicatrici fresche di un turno si raddrizzano alla fine di quel turno, quindi l'avversario ha sempre un turno intero per reagire.
- Ogni Vita persa non sparisce: la carta Vita si gira a faccia in su e diventa una **Cicatrice**, che il giocatore ferito può riprendere in mano, giocare come Reazione o contare per la **Furia**. Dopo 3 Vite perse il Leader si **Risveglia**.
- La risorsa sono le **gemme**. Ogni turno prendi dalla scorta tante gemme di **Brace** quanto dice il tracciato del round. Le spendi per giocare carte, le **impegni** in un attacco, oppure, a fine turno, le metti sul Leader come **Guardia** per difenderti nel turno avversario.
- **Agire costa la difesa**: chi attacca, si oppone, fa **Fianco** o usa un'abilità ⟳ si **ruota** e resta Ruotato fino al Ripristino del suo controllore. Un personaggio Ruotato non può opporsi né attaccare. Dalla 1.4 le Unità entrano Pronte, ma attaccano solo dal turno dopo (salvo Assalto).
- I turni sono **chiusi**: c'è un solo giocatore attivo e non esiste una pila. Nel turno avversario il difensore decide in tre punti fissi di ogni attacco: **Fianco** (C1b, dalla 1.4), **opposizione** (C2) e **risposta** (C4).
- **Le carte si combinano** (1.4): la Risonanza premia l'ordine in cui giochi le carte, Attizzare trasforma una carta in mano in una gemma (e la Cenere in un effetto), il Fianco fa di un'Unità ferma un aiuto a chi combatte, la Stirpe premia le Unità della stessa razza.

Durata: dalla 1.3 la durata non è più un vincolo di design e le partite possono essere più lunghe di quelle della 1.0. La fine resta garantita dalle soglie del tracciato e dal Crepuscolo (§9.10). Resta l'obiettivo di nessuna vittoria prima del round 5.

---

## 2. Componenti e costruzione del mazzo

### 2.1 Componenti fisici
Per giocare servono solo:
- **1 Leader per giocatore** (fuori dal mazzo), carta a due facce: lato **Base** e lato **Risvegliato**;
- **1 mazzo di 40 carte per giocatore**;
- **gemme** tutte uguali, in una **scorta comune** al centro del tavolo: circa 12 per giocatore, quindi circa 24 in tutto;
- **1 carta-tracciato del round** con **1 segnalino**, comune ai due giocatori.

Non servono altri segnalini, contatori o dadi. Gli stati si mostrano ruotando le carte (§7.2).

**La carta-tracciato del round** ha le caselle da 1 a 15 e riporta stampati:
- per ogni round, la Brace del round: min(round, 8);
- "G2 +1 gemma" nelle caselle 1 e 3 **[P6 confermata da Q-029; ritarata da Q-022 sull'IA forte; dalla 1.4 non più nei dispari dal 7: Q-035 giro 9]**;
- "10: Saldo 3";
- "13: Alle Corde a 1 Vita";
- "15: Crepuscolo".

### 2.2 Il Leader
Ogni Leader stampa: nome, 1 o 2 colori, **Forza**, **Tempra**, **Vita iniziale**, un'abilità sul lato Base e una sul lato Risvegliato.

Valori standard per i Leader del set base [`leader_power`, `leader_power_awakened`, `tempra`, `tempra_tardo`, `life`, `guard_max`, `guard_max_awakened`]:

| | Forza | Tempra | Vita iniziale | Massimo di Guardia |
|---|---|---|---|---|
| Lato Base | 3 | **4**; **3 dal round 10** | 5 (scritta sul Leader) | 2 |
| Lato Risvegliato | 4 | **4**; **3 dal round 10** | — | 3 |

- **Forza**: il valore con cui il Leader attacca.
- **Tempra**: il valore che un attacco deve eguagliare o superare per andare a segno sul Leader. **Dal round 10** la Tempra di entrambi i Leader scende di 1, su tutti e due i lati: 3 invece di 4 (Q-028, ratificata nel ciclo 05, Q-031) [`tempra_tardo` 10]. Il round 10 è anche quello da cui il Saldo sale a 3 (§9.3): sulla carta-tracciato del round le due regole stanno sulla stessa casella.
- **Vita iniziale**: è scritta sul Leader. Dalla 1.4 è **5 per tutti i Leader** (Q-035 giro 9; prima Salgemma 4 e Sanguinella 6, Q-031) [`life` del Leader; senza valore vale la regola `life` 5].
- Il Risveglio dà +1 Forza e +1 al massimo di Guardia; la Tempra non cambia (4, poi 3 dal round 10).
- Un Leader può stampare una Tempra sua o una Tempra fissa, che non scende dal round 10 [`tempra` e `tempra_fissa` del Leader, R-032]. Nel set base nessun Leader le usa.

### 2.3 Regole di costruzione (Q-026, v0.2.7)
- Esattamente 40 carte [`deck_size` 40], al massimo **2 copie per nome** [`max_copies` 2, `copies_by_name`]. Il nome è quello stampato sulla carta: le carte che hanno lo stesso nome (le **gemelle**, con tipo, costo, Forza e testo identici) contano insieme. Una carta senza un nome proprio è identificata dal suo ID (es. ROS-007). Due carte con lo stesso testo ma costo diverso hanno nomi diversi.
- Una carta **Leggendaria** è al massimo in **1 copia** [`max_copies_rarity` L 1].
- Ogni carta deve avere **tutti i suoi colori** fra quelli del Leader oppure essere **Neutrale** [`multicolor_all`]. Per una carta di un solo colore non cambia nulla: basta quel colore. Una carta multicolore (es. Nero/Verde) richiede un Leader con entrambi i colori.
- **Rarità.** Ogni carta ha una rarità: **Comune**, **Rara**, **Epica** o **Leggendaria** [`rarity_scale`]. La rarità dice quanto la carta è complessa o unica, non quanto è forte. Leggendarie sono solo le Unità boss. Fuori dal limite di copie, la rarità non cambia le partite.
- Colori del set base: Rosso, Blu, Nero, Verde (§12). Leader bicolori consigliati.
- Il mazzo non contiene carte-risorsa: la risorsa sono le gemme.
- Un mazzo che viola queste regole è illegale e non può essere usato.

---

## 3. Zone di gioco

### 3.1 Zone delle carte

| Zona | Visibilità | Ordine | Note |
|---|---|---|---|
| Mazzo | Nascosto a entrambi | Ordinato, segreto | Si pesca dalla cima |
| Mano | Nascosta all'avversario | — | Massimo 8 carte a fine turno (§6.4) |
| Vita | Nascosta a **entrambi** | Pila, segreta | Coperta sotto il Leader; si prende sempre la carta in cima |
| Cicatrici | **Pubblica** | Insieme non ordinato | Carte Vita perse, a faccia in su; ognuna è dritta o fresca (ruotata) |
| Campo | Pubblica | — | Il Leader, **massimo 5 Unità**, **massimo 2 Reliquie** |
| Scarti | Pubblica | Ordinato per arrivo; la carta in **cima** è l'ultima arrivata | Unità sconfitte, Tattiche risolte, Reazioni usate, Reliquie spezzate o sconfitte, Cicatrici spese, carte scartate |

- Le sole informazioni nascoste sono: la **mano** (all'avversario), l'**ordine del mazzo** e la **Vita** (a entrambi). Tutto il resto, gemme comprese, è pubblico.
- Giocare una sesta Unità o una terza Reliquia è illegale. Non esiste sostituzione.

### 3.2 Zone delle gemme
Ogni gemma in gioco sta in una di queste zone:

| Zona | Dove | Quando |
|---|---|---|
| **Scorta** | Al centro, comune ai due giocatori | Sempre |
| **Brace** | Davanti al giocatore | Si prende nel tuo Ripristino, si usa nel tuo turno |
| **Guardia** | Sulla carta Leader | Si forma nella tua Fine, si usa nel turno avversario |
| **Impegno** | Al centro dello scontro, scoperte | Solo durante uno scontro (§8) |

- **Spendere** una gemma vuol dire rimetterla nella scorta.
- Nessuna gemma va mai su un'Unità.
- L'impegno è chiamato anche "pugno", ma le gemme impegnate sono sempre scoperte.

### 3.3 Regole degli Scarti (1.3, Q-034 F2; 1.4, Q-035)
Gli Scarti sono una pila in ordine di arrivo: la cima conta per **Sigilla** (§12.4). Dalla 1.4 la Scia non c'è più e gli Scarti non si tengono sfalsati, ma l'ordine resta scritto così:
- Una **Tattica** va negli Scarti dopo essersi risolta. Una **Reazione** e una **Reliquia spezzata** (con Spezza o Spezza in difesa) vanno negli Scarti **dopo il loro effetto**. Le parti di una Reazione o di una Reliquia spezzata che si risolvono "dopo lo scontro" (C6 e) si risolvono anche se la carta è già negli Scarti.
- Se **più carte vanno nei tuoi Scarti insieme**, scegli tu l'ordine in cui ci arrivano.
- Un effetto che **riprende carte dagli Scarti**, in mano o in gioco, **non può prendere una carta che a sua volta riprende carte dagli Scarti** (per esempio una Reazione con **Richiama**, una Reliquia il cui Spezza riprende una carta, una Tattica che Esuma). [`g2_recupero` sì]
- Quando un effetto riprende "una carta con costo ≤N" dai tuoi Scarti, scegli tu quale fra quelle che rispettano il filtro.
- **Attizzare** (1.4, §6.3): la carta Attizzata va negli Scarti **prima** della carta che stai giocando; la sua **Cenere** si risolve subito, poi si paga e si risolve la carta giocata (una Tattica finisce quindi sopra la carta Attizzata).
- **Passaggio unico** (1.4, Q-035 F3) [`passaggio_unico`]: una carta che hai Attizzato in questo turno **non si riprende né si Esuma** nello stesso turno; il divieto vale per ogni copia di quella carta (stesso ID) nei tuoi Scarti e finisce con il turno.

---

## 4. Preparazione

In quest'ordine:
1. Si sceglie **a caso** il primo giocatore (G1); l'altro è il secondo giocatore (G2).
2. Ogni giocatore mette il Leader sul Campo, lato **Base**, **Pronto** (dritto).
3. Ogni giocatore mescola il mazzo e pesca **5 carte** [`hand` 5].
4. **Mulligan**, una sola volta, prima G1 poi G2: scegli da 0 a 3 carte della mano, mettile in fondo al mazzo nell'ordine che preferisci e pesca altrettante carte dalla cima [`mulligan_max` 3]. Il mazzo non si rimescola.
5. Ogni giocatore mette le prime carte del mazzo coperte sotto il Leader, senza guardarle, tante quante la **Vita iniziale** scritta sul Leader (5 per tutti dalla 1.4, §2.2): è la sua **Vita** [`life`].
6. Il segnalino del round va sulla casella **0** (prima della casella 1). Tutte le gemme sono nella scorta.
7. Inizia il turno di G1.

---

## 5. Risorse: gemme, Brace, Guardia e tracciato del round

### 5.1 Il tracciato del round
- Un **round** è un turno di G1 seguito da un turno di G2.
- Il segnalino avanza di 1 all'inizio di ogni turno di G1 (Ripristino, passo a). Il primo turno di G1 e il primo turno di G2 sono quindi il round 1.
- Tutte le soglie del gioco (Brace, Saldo 3, Alle Corde a 1 Vita, Crepuscolo) si leggono sul round del tracciato, uguale per i due giocatori.

### 5.2 Brace
- Nel tuo Ripristino prendi dalla scorta **min(round, 8)** gemme: è la tua Brace [`brace_max` 8].
- Se sei G2, nei **round 1 e 3** ne prendi **1 in più** **[P6 confermata da Q-029; ritarata da Q-022 sull'IA forte; la gemma dei round dispari dal 7 della 1.3 è tolta nella 1.4, Q-035 giro 9; `scintilla_g2_gems` 1, `scintilla_extra_gems` 1, `scintilla_extra_round` 3, `scintilla_extra_rounds` vuoto]**.
- Nel tuo turno la Brace si usa in due modi:
  1. **spenderla** per pagare carte e abilità (le gemme tornano nella scorta);
  2. **impegnarla** in un tuo attacco (§8, C3): ogni gemma impegnata dà +1 alla Forza dell'attaccante, poi torna nella scorta.
- I costi in gemme di carte e abilità ⟳ si pagano **sempre con la Brace**: la Guardia si usa solo nell'impegno, nel turno avversario (§5.3) (R-007 T-5).
- Nella Fine la Brace non spesa diventa Guardia fino al massimo; il resto torna nella scorta (§5.3).

### 5.3 Guardia e massimo di Guardia
- **Formare la Guardia**: nella Fine del tuo turno sposti sulla carta Leader le gemme di Brace non spese, fino al **massimo di Guardia**; le altre tornano nella scorta.
- **Massimo di Guardia** = 2 sul lato Base, 3 sul lato Risvegliato, **più gli aumenti stampati sulle carte** (es. NEU-002; la carta dice il proprio tetto e se più copie si sommano), **+1 se il tuo Leader è Alle Corde** [`guard_max`, `guard_max_awakened`, `guard_alle_corde_bonus` 1].
- La Guardia si usa **solo nel turno avversario**, impegnandola in uno scontro (§8, C4): ogni gemma paga il costo di una Reazione (o di **Spezza in difesa**, §12.2) oppure dà **+2** al valore di difesa del bersaglio (**Parata**) [`parata_per_gemma` 2].
- All'inizio del tuo Ripristino rimetti nella scorta la Guardia rimasta.
- Il massimo vale sempre. Se scende (per esempio lascia il gioco la carta che lo aumentava), la Guardia in eccesso torna nella scorta al controllo di stato successivo. Se sale nel turno avversario (per esempio col Risveglio), si alza solo il tetto: non ricevi gemme.

---

## 6. Struttura del turno

Il **giocatore attivo** è quello di cui è il turno; l'altro è il **difensore**. "Turno" indica sempre il turno del giocatore attivo. Ogni turno ha quattro fasi, in quest'ordine.

### 6.1 Ripristino
In quest'ordine:
- **(a)** Se sei G1, avanzi il segnalino del round di 1.
- **(b) Crepuscolo** (dal round 15). Dal round 15, nel passo b del Ripristino di G1, il controllo vale per entrambi i Leader nello stesso momento. Se un solo Leader è Alle Corde, il suo giocatore perde la partita. Se lo sono entrambi, perde chi ha meno Vite; a Vite pari perde il giocatore attivo (G1) (§9.7). Se nessuno dei due è Alle Corde, ognuno perde 2 Vite (Cicatrici dritte, fuori dal Saldo, §9.3). Nel Ripristino di G2 il passo b non fa nulla. [`crepuscolo_round` 15, `crepuscolo_loss` 2, `crepuscolo_simultaneo` sì, `crepuscolo_spareggio` vite_attivo]
- **(c)** Rimetti nella scorta le tue gemme di Guardia.
- **(d)** **Raddrizzi i tuoi personaggi** (il Leader e le tue Unità).
- **(e)** Prendi dalla scorta la tua Brace: min(round, 8) gemme; se sei G2, nei round 1 e 3 ne prendi 1 in più **[P6 confermata da Q-029; ritarata da Q-022 sull'IA forte; Q-035 giro 9]**.
- **(f)** Controlli di stato (§7.4).

### 6.2 Pesca
Peschi **1 carta**. **G1 non pesca nel round 1.** Se devi pescare e il mazzo è vuoto, vedi §9.6.

[1.4, Q-035 giri 2 e 4. Con 1 carta a turno e le carte del pacchetto base si giocavano 1,25 carte per turno e il 14% dei turni passava senza carte. Il giro 2 ha provato la pesca di 2 carte (1,78 carte per turno), ma Vittorio ha preferito che la pesca venisse dalle carte. Nel giro 4, 38 carte pescano quando le combini e c'è il Congedo: 1,66 carte per turno, 7,8% di turni senza carte, Risonanze 3,6 a partita, tutti i Leader fra 45 e 55 con l'IA semplice (`ab_giro4_pesca.md`).]

### 6.3 Fase principale
Ripeti "scegli un'azione legale, risolvila per intero, controlli di stato" finché decidi di terminare la fase. Le azioni sono, in qualsiasi ordine e quante volte vuoi:

| Azione | Costo | Note |
|---|---|---|
| Giocare un'Unità | gemme di Brace | **Entra Pronta** (1.4), ma è **Fresca**: non attacca in questo turno e non si oppone fino al tuo prossimo turno (può fare Fianco) [`fresca`]; con Assalto può attaccare. Massimo 5 Unità: a campo pieno puoi **congedare** una tua Unità (va negli Scarti, non è sconfitta) per far posto, se paghi l'Unità nuova per intero, senza Attizzare né Cicatrice [`congedo`] |
| Giocare una Reliquia | gemme di Brace | Massimo 2 Reliquie |
| Giocare una Tattica | gemme di Brace | Si risolve e va negli Scarti. Con "Scegli uno" scegli il modo quando la giochi (§12.5) |
| **Attizzare** (giocando una delle tre carte sopra) | un'altra carta dalla mano negli Scarti, al posto di 1 gemma | Una volta per turno; carta giocata con costo ≥1; G1 non Attizza nel round 1. La Cenere della carta Attizzata si risolve subito (§12.2) |
| **Spezzare** una tua Reliquia | nessuno | Solo una Reliquia con **Spezza:**; va negli Scarti dopo l'effetto (§12.2) |
| Usare un'abilità ⟳ | ruotare la carta + quanto stampato | Legale solo se la carta è Pronta |
| **Rimarginare** | 1 Brace, una volta per turno (il Leader **non** si ruota) | Prendi in mano una tua Cicatrice **dritta** (§10.2) |
| Dichiarare un attacco | — | §8. **Nessuno attacca nel round 1** [`no_attack_round` 1]; un'Unità entrata in questo turno attacca solo con Assalto |
| Terminare la fase | — | — |

- Un'azione il cui costo non può essere pagato per intero è **illegale** (vale anche per i costi in Vita, §9.4).
- **Attizzare** (1.4, Q-035 N2) [`bruciare`, `attizzare_no_g1_r1`]: una volta per turno, quando giochi un'Unità, una Reliquia o una Tattica che costa almeno 1 gemma, puoi pagarne **1 gemma** mettendo negli Scarti **un'altra carta** dalla tua mano, di qualsiasi tipo (anche una Reazione, o un'altra copia della carta che giochi). Prima scegli la carta da giocare (con bersagli, modo e costi aggiuntivi), poi la carta da Attizzare: va negli Scarti, si risolve la sua **Cenere** se ne ha una (§12.2), poi paghi il resto del costo con la Brace e la carta giocata si risolve. Non si Attizza per Rimarginare, per un'abilità ⟳, per Spezza né per una Reazione. **G1 non Attizza nel round 1.** Una carta Attizzata non torna nello stesso turno (passaggio unico, §3.3).
- **Risonanza** (§12.2): dopo che una carta giocata si è risolta (un'Unità è entrata e i suoi "quando entra" si sono risolti, una Reliquia è in campo, una Tattica è negli Scarti), scattano le Risonanze di quel tipo delle tue **altre** carte in campo.
- Un attacco, una volta dichiarato, si risolve per intero (C1–C6). Dopo ogni attacco si torna alla fase principale: puoi giocare carte, usare abilità e attaccare di nuovo con un altro personaggio Pronto.
- Le carte Reazione non si giocano mai nel tuo turno.

**Raddrizzare solo nel tuo turno** [`raddrizza_solo_tuo_turno`, Q-035 giro 6]: come Stancare (Q-016), gli effetti che raddrizzano un'Unità valgono solo nel tuo turno; niente doppi blocchi.

[Q-035 giro 6. Con l'IA forte la 1.4 si bloccava a metà partita: 43% di partite al Crepuscolo contro il 14% della 1.3, opposizioni 7,6 → 12,2 a partita, metà erano blocchi di sacrificio di Unità appena entrate e l'83% dei raddrizza avveniva in difesa (`validazione6_ritmo.md`). Con Fresca e Raddrizzare solo nel tuo turno, più le liste, Arden a Vita 4 e 7 carte riscritte (`ab_giro6_fresca.md`): IA semplice con Leader 45,5–53,8, durata 9,0 round, Crepuscolo 0,3%.]

**Attizzare senza giocare** [`attizza_senza_giocata`, Q-035 giro 5, in prova]: una volta per turno, nella tua fase principale, invece di Attizzare giocando una carta puoi mettere negli Scarti **una Reazione** dalla mano senza giocare nulla; si risolve la sua Cenere, se ne ha. Non paga gemme. Conta come l'Attizzare del turno e rispetta il passaggio unico; G1 non lo fa nel round 1. [IA semplice: turni senza carte dal 7,3% al 4,9%, carte per turno da 1,64 a 1,73; le Reazioni giocate in difesa scendono da 1,84 a 1,64, da ricontrollare con l'IA forte (`ab_giro5.md`).]

### 6.4 Fine
In quest'ordine:
- **(a)** Si risolvono gli effetti "a fine turno" (nel nucleo non ce ne sono).
- **(b) Guardia**: sposti sul tuo Leader le gemme di Brace non spese, fino al massimo di Guardia (§5.3); le altre tornano nella scorta.
- **(c)** **Tutte le Cicatrici fresche di entrambi i giocatori si raddrizzano.**
- **(d)** Limite di mano: se hai più di 8 carte in mano, scarti a tua scelta fino ad averne 8 [`hand_limit` 8]. Poi controlli di stato e il turno passa all'avversario.

---

## 7. Tipi di carta, stati e controlli di stato

### 7.1 Tipi di carta
- **Leader**: sempre in gioco; non può essere sconfitto, rimosso né stancato. Attacca con la propria Forza. È sempre il bersaglio di un attacco, salvo opposizione. Non può opporsi.
- **Unità**: costo, Forza, **razza** (1.4: stampata sulla carta, conta per la Stirpe; le Unità Neutrali non ne hanno), eventuali parole chiave e testo. Entra **Pronta** (1.4, Ingresso pronto) [`entra_pronta`]: nel turno in cui entra può fare Fianco e usare ⟳, ma **non può attaccare** in quel turno, salvo **Assalto**. È anche **Fresca** [`fresca`, Q-035 giro 6]: **non si oppone fino al tuo prossimo turno**, ma nel turno avversario può fare Fianco. Può attaccare e opporsi solo se è Pronta. Le razze del set base: Rosso Nani e Demoni; Blu Tritoni, Sirene e Pirati; Nero Non-morti e Treant; Verde Elfi e Goblin.
- **Tattica**: effetto immediato, solo nella tua fase principale fuori da uno scontro; poi va negli Scarti. Una Tattica "Scegli uno" ha più modi e ne usi uno solo (§12.5).
- **Reazione**: si gioca solo nella risposta del difensore (§8, C4), dalla mano **o da una tua Cicatrice dritta**, pagando il costo con le gemme impegnate (1 gemma si può pagare con una Cicatrice, §9.9). Il testo apre con un **verbo** in grassetto (§12.4). Dopo il suo effetto va negli Scarti, anche se giocata dalle Cicatrici (§3.3). Una Reazione giocata (non Spezza in difesa) accende la Risonanza Reazione del difensore dopo lo scontro (§12.2). Nel tuo turno una Reazione in mano si può solo Attizzare (§6.3).
- **Reliquia**: permanente senza Forza; non è un personaggio e non può essere attaccata. Una Reliquia con **Spezza** o **Spezza in difesa** si può mettere negli Scarti per un effetto (§12.2). Alcune carte la sconfiggono (**Stritola una Reliquia**, §12.5): va negli Scarti del suo proprietario.
- **Personaggio**: un'Unità o un Leader.

### 7.2 Stati: Pronto e Ruotato
- Ogni carta in campo è **Pronta** (dritta) o **Ruotata**.
- Una carta si ruota quando **attacca**, quando **si oppone**, quando fa **Fianco** (§8 C1b), quando usa un'abilità **⟳**, oppure per un effetto **Stanca** (Rimarginare non ruota il Leader, §10.2). Un'Unità giocata entra **Pronta** (1.4); un'Unità **Esumata** torna in gioco Ruotata (§12.5).
- **Ruotata vuol dire solo "ha agito".** Essere Ruotata non rende bersaglio di un attacco e non protegge dalla Caccia (Q-018).
- Un personaggio Ruotato non può attaccare, opporsi né usare abilità ⟳.
- I tuoi personaggi si raddrizzano nel tuo Ripristino (§6.1 d), oppure prima se un effetto lo dice (per esempio Rinnovo).
- **Raddrizzare una volta** (1.4, Q-035 N6) [`raddrizza_una_volta`]: un'Unità si raddrizza **per effetto di carta** al massimo **una volta per turno** (Rinnovo, Rialza, Tattiche, Risonanze e ogni altro "raddrizza"). Un secondo effetto che la raddrizzerebbe nello stesso turno non ha effetto su di lei. Il raddrizzo del Ripristino non conta; conta invece un effetto che "raddrizza" un'Unità già Pronta. Il limite vale per turno, non per giocatore: un'Unità del difensore raddrizzata da una Reazione nel turno avversario ha usato il suo raddrizzo di quel turno.
- **Entrata in questo turno** (1.4): un'Unità giocata in questo turno non può attaccare fino al tuo prossimo turno, anche se un effetto la raddrizza; con Assalto può. Lo stato si ricorda solo fino alla Fine del turno.
- Ruotare una carta già Ruotata non ha effetto.
- Ogni **Cicatrice** è **dritta** o **fresca**. Una Cicatrice fresca si tiene ruotata; diventa dritta nella Fine del turno in cui è nata (§6.4 c).

### 7.3 Forza e valore di difesa
- La **Forza** corrente di un personaggio è la Forza stampata più i bonus attivi. Può scendere a 0 o sotto: non causa sconfitta da sola.
- Il **valore di difesa** del bersaglio è la Forza dell'Unità che si oppone oppure la Tempra del Leader, più i bonus dello scontro (Parata, Reazioni, effetti stampati).
- **Nessun modificatore sopravvive allo scontro.** I bonus del nucleo valgono "per questo scontro" oppure sono permanenti; non esistono bonus "fino a fine turno".

### 7.4 Controlli di stato
Si eseguono dopo ogni azione della fase principale, al passo C6 (d) di ogni scontro, dopo ogni trigger del passo C6 (e), alla fine del Ripristino e della Fine. In quest'ordine, ripetendo finché nulla cambia:
1. **Fine partita**: se un giocatore ha soddisfatto una condizione di sconfitta (§9.7), la partita finisce. Se succede a entrambi nello stesso momento, **perde il giocatore attivo**.
2. **Risveglio**: ogni Leader non ancora Risvegliato con **Vita ≤ 2** si gira sul lato Risvegliato (§9.8). Se succede a entrambi, prima quello del giocatore attivo.
3. **Massimo di Guardia**: la Guardia in eccesso torna nella scorta.

Lo stato **Alle Corde** (§9.1) si legge sempre dallo stato corrente: Vita e round. Non va registrato.

### 7.5 Trigger
Le abilità che iniziano con "quando…" o "a fine turno" sono trigger. Non c'è pila: si risolvono nel punto fisso indicato dalla sequenza (§8) o dalla fase (§6). Se più trigger scattano nello stesso punto, si risolvono prima quelli del giocatore attivo, nell'ordine che sceglie, poi quelli del difensore. Un trigger "puoi…" è facoltativo.

I trigger di C6 (e) ("quando sconfigge", "dopo lo scontro") guardano indietro: scattano anche se la loro fonte è stata sconfitta in quello stesso scontro (anche nella sconfitta reciproca, Q-015 S-9). Una carta che vuole scattare solo se la fonte resta in gioco lo dice.

*Esempio (R-007 T-6, con il testo di BLU-025 della 1.3).* Un'Unità con Rinnovo, costo 3, attacca; il difensore si oppone e gioca BLU-025 ("**Stritola.** L'attaccante ha −2 in questo scontro. Dopo lo scontro, se l'attaccante è un'Unità con costo ≤3, sconfiggila"). L'attaccante vince lo stesso e sconfigge l'Unità che si oppone. In C6 (e) si risolve prima il trigger del giocatore attivo (Rinnovo: l'attaccante si raddrizza), poi quello del difensore (BLU-025 lo sconfigge). L'Unità va negli Scarti: il Rinnovo si è risolto ma non le serve. Nessun ciclo.

---

## 8. Combattimento in 6 passi (C1–C6)

Un attacco è un'azione della fase principale. Lo **scontro** va da C1 a C6. Durante lo scontro nessuno agisce, tranne i due giocatori in C1b (Fianco, dalla 1.4), il difensore in C2 e C4, l'attaccante in C3 e i controllori dei trigger.

- **Attaccante legale**: un tuo personaggio **Pronto** (Leader o Unità); un'Unità entrata in questo turno solo se ha **Assalto** (1.4, §7.2). Nessuno attacca nel round 1.
- **Bersaglio**: **sempre il Leader avversario**, salvo opposizione (C2) o parola chiave di carta.

### C1. Dichiarazione
Scegli l'attaccante e **lo ruoti**. Si risolvono i trigger "quando attacca".

### C1b. Fianco (1.4, Q-035 N1; prima l'attaccante, poi il difensore, facoltativo) [`fianco`]
Dopo la dichiarazione e i trigger "quando attacca", **prima dell'opposizione**:
1. L'**attaccante** può ruotare **una** sua Unità **Pronta** con una riga "**Fianco:**", che non sia l'attaccante. Anche un'Unità entrata in questo turno può fare Fianco.
2. Poi il **difensore**, visto il Fianco dell'attaccante, può fare lo stesso con una sua Unità Pronta con "Fianco:", che non sia l'Unità cacciata (§12.2, Caccia).
- **Chi combatte prende la riga.** Per l'attaccante chi combatte è l'attaccante (Unità o Leader); per il difensore è il bersaglio, quale che sia dopo C2 (il Leader o l'Unità che si oppone). Il "+1 Forza" della riga va a chi combatte per quel lato **in questo scontro** (per il difensore si somma al valore di difesa, Db); gli altri effetti della riga si risolvono **subito**, quando l'Unità fa Fianco.
- Una riga Fianco dà **al massimo +1 Forza** e un effetto; **al massimo un Fianco per lato** in ogni scontro.
- L'Unità che fa Fianco si **ruota**: resta Ruotata fino al Ripristino del suo controllore e quindi **non può più opporsi** in questo scontro (né attaccare, se è dell'attaccante).
- Una riga Fianco **senza "+1 Forza"** il cui effetto chiede un bersaglio si dichiara solo se un bersaglio legale c'è. Una riga con "+1 Forza" si può sempre dichiarare, anche se il resto dell'effetto in quel momento non fa nulla (per esempio le righe "nel tuo turno" dichiarate in difesa). Il bersaglio lo sceglie chi fa Fianco fra quelli legali.
- Gli effetti del Fianco seguono le regole di sempre: **Stanca** del difensore non ha effetto (Q-016, §12.2); una pesca del difensore stampa "se il tuo mazzo non è vuoto" (§14, legge 13); una parte "se attacchi" vale solo per il Fianco dell'attaccante.
- Se il Fianco **toglie di mezzo l'attaccante** (sconfitto o rimandato in mano), l'attacco **svanisce**: non si va oltre, nessuna gemma è impegnata e si torna alla fase principale. Se toglie di mezzo **l'Unità cacciata** con Caccia, l'attacco va sul **Leader** avversario (il difensore può ancora opporsi in C2).
- L'attaccante può usare il suo Fianco anche per Stancare un'Unità avversaria Pronta: così quell'Unità non può opporsi in C2.

*Esempio.* G1 attacca il Leader con un'Unità F3 e fa Fianco con l'Attizzatore Nano (ROS-005, "**Fianco:** +1 Forza"), che si ruota: l'attaccante ha +1 in questo scontro. G2 risponde con la Vedetta di Coffa (BLU-016, "**Fianco:** +1 Forza; se il tuo mazzo non è vuoto, pesca 1"): G2 pesca subito 1 carta, la Vedetta si ruota e non può più opporsi, e il bersaglio (il Leader, o l'Unità che G2 opporrà in C2) ha +1 in questo scontro. G2 potrebbe dichiarare anche l'Olmo Avvinghiatore (NER-018, "**Fianco:** nel tuo turno, Stanca …"), se c'è un'Unità avversaria Pronta con costo ≤3, ma nel turno avversario Stanca non ha effetto: ruoterebbe l'Olmo per niente. Le righe "nel tuo turno" e "se attacchi" sono per l'attacco.

[Q-035: Fianco 7/7 fra le tre regole di nucleo preferite. Senza Fianco (A/B del pacchetto base, IA semplice) la durata media sale di 1,1 round [IC 0,9–1,3] e le partite al round 13+ dal 12,4% al 27,7% (`ab_q35_pacchetto.md`, braccio v14nf). L'esito del voto metteva i Fianchi in C3 e C4; il motore li dichiara subito dopo C1, prima dell'opposizione, e questo regolamento segue il motore.]

### C2. Opposizione (difensore, facoltativa)
Il difensore può ruotare **una** sua **Unità Pronta**: quell'Unità diventa il bersaglio. Un'Unità con Scudo si ruota come le altre. Se nessuno si oppone, il bersaglio resta il Leader. Si risolvono i trigger "quando si oppone".

### C3. Impegno dell'attaccante, a vista
L'attaccante sposta nell'impegno da 0 a tutte le sue gemme di Brace, **scoperte** [`pugno` sequenziale].

### C4. Risposta del difensore
Dopo aver visto l'impegno dell'attaccante, il difensore sposta nell'impegno da 0 a tutte le sue gemme di Guardia, e può giocare **al massimo una** carta Reazione presa dalla mano o da una sua Cicatrice **dritta**. Al posto della Reazione può **spezzare in difesa** una sua Reliquia con **Spezza in difesa** (§12.2): conta come la Reazione dello scontro, quindi in quello scontro non gioca altre Reazioni.
- **(a)** Le gemme del difensore pagano prima il costo della Reazione. Una Reazione si gioca solo se le gemme impegnate ne pagano il costo, e solo se vale la sua condizione di gioco, quando ne stampa una. Una Reazione a costo 0 si gioca anche senza gemme impegnate (§14, legge 15). Con la **Cicatrice che para** (§9.9) una tua Cicatrice dritta può pagare 1 gemma del costo. **Spezza in difesa** non costa gemme [`spezza_c4_costo` 0].
- **(b)** Ogni gemma restante del difensore dà **+2** al valore di difesa del bersaglio (**Parata**). L'**impegno** del difensore sono tutte le gemme che sposta in C4, compresa quella che paga la Reazione; la **Parata** sono quelle che restano dopo il costo. Le condizioni sulle gemme del difensore (Impeto da bersaglio, statiche dei Leader e delle carte) contano **solo la Parata** (Q-015 S-2). Per l'attaccante contano tutte le gemme impegnate.
- **(c)** Ogni gemma dell'attaccante dà **+1** alla sua Forza [`forza_per_gemma` 1].
- **(d)** Si risolve la Reazione, o l'effetto di Spezza in difesa. Una Reliquia spezzata in difesa **smette subito di dare i suoi effetti**, già in questo scontro. Si leggono le condizioni sulle gemme (**Impeto**, §12.2; per il difensore solo la Parata) e le abilità di Reazione dei Leader, che sono **statiche** (testi sempre attivi, che non ruotano il Leader e non si pagano).

*Nota di redazione.* La specifica (regola 16a) dice: "Le gemme del difensore pagano prima il costo della Reazione. Se non bastano, la Reazione torna dov'era senza effetto e tutte le gemme restano Parata". Con l'impegno a vista il difensore conosce tutto quando sceglie, quindi la forma scritta sopra dà gli stessi esiti e applica il pilastro 9 ("ogni costo non pagabile rende l'azione illegale"). È la riformulazione proposta dall'editor e sostenuta dall'architetto in ratifica; la scelta della forma è stata affidata a questo regolamento.

### C5. Confronto
Furia, Bracconiere, Scudo e le altre condizioni stampate si leggono qui.
- **Fa** = Forza stampata dell'attaccante + gemme impegnate dall'attaccante + bonus (compreso il +1 del Fianco, C1b).
- **Db** = Forza dell'Unità che si oppone, oppure Tempra del Leader, + 2 × gemme restanti del difensore + Reazione + bonus (compreso il +1 del Fianco del difensore).

| Attaccante | Bersaglio | Esito |
|---|---|---|
| Unità | Unità | Perde la più bassa: è sconfitta l'Unità con il valore più basso. A pari sono sconfitte entrambe. **Se il bersaglio ha Scudo, a pari è sconfitto solo l'attaccante** |
| Leader | Unità | L'Unità è sconfitta se Db ≤ Fa (**con Scudo: se Db < Fa**); altrimenti non succede nulla. Il Leader non è mai sconfitto |
| Unità o Leader | Leader | L'attacco **va a segno** se Fa ≥ Db; altrimenti non succede nulla. L'attaccante non è mai sconfitto |

Scudo nella tabella: **[P7 confermata da Q-029; `scudo` vince_pareggi]**.

### C6. Esiti
In quest'ordine:
- **(a)** Le Unità sconfitte vanno negli Scarti.
- **(b)** Se l'attacco è andato a segno sul Leader:
  - se il Leader è **Alle Corde e non ha Cicatrici fresche**, l'attaccante **vince la partita** (colpo finale);
  - altrimenti, se le sue Cicatrici fresche sono **meno del Saldo** (2; 3 dal round 10) e il Leader ha almeno 1 Vita, la carta in cima alla sua Vita va tra le Cicatrici, **fresca**;
  - altrimenti la perdita si ignora.
- **(c)** Le gemme impegnate da entrambi tornano nella scorta. La Reazione, o la Reliquia spezzata in difesa, va negli Scarti dopo il suo effetto (§3.3).
- **(d)** Controlli di stato. Il Risveglio scatta con Vita ≤ 2 (§9.8).
- **(e)** Si risolvono i trigger "quando sconfigge" e "dopo lo scontro". Poi, se il difensore ha **giocato** una Reazione (non Spezza in difesa), scattano le sue **Risonanze Reazione** (§12.2). **Nessun modificatore sopravvive allo scontro.** Il giocatore attivo torna alla fase principale.

**Riepilogo delle decisioni per scontro.** Attaccante: chi attacca (C1), se e con quale Unità fare Fianco (C1b) e quante gemme impegnare (C3). Difensore: se e con quale Unità fare Fianco, dopo aver visto quello dell'attaccante (C1b); se e con quale Unità opporsi (C2); quante gemme di Guardia impegnare e se giocare una Reazione, e quale, se pagarne 1 gemma con una Cicatrice e con quale, oppure se spezzare in difesa una Reliquia (C4).

---

## 9. Vita, Cicatrici fresche, Saldo, colpo finale e Crepuscolo

### 9.1 Alle Corde
Un Leader è **Alle Corde** se:
- ha **0 Vite**; oppure
- dal **round 13** in poi, ha **1 Vita** [`corde_one_life_round` 13].

Alle Corde non si registra: si legge in ogni momento dalla Vita e dal round del tracciato.

### 9.2 Perdere Vita
- **Ogni perdita di Vita** (attacchi, costi, mazzo vuoto) sposta la carta in cima alla Vita tra le Cicatrici, **fresca**, ed è soggetta al Saldo.
- Unica eccezione: il **Crepuscolo** (§6.1 b), le cui Cicatrici entrano **dritte** e non contano per il Saldo.
- Un Leader con 0 Vite non perde altre Vite: la perdita si ignora.
- Vite perse = Vita iniziale − Vita attuale.

### 9.3 Saldo
- Il **Saldo** è il massimo di Cicatrici fresche che un Leader può avere: **2**, e **3 dal round 10** [`saldo` 2, `saldo_late` 3, `saldo_late_round` 10].
- Se un Leader ha già tante Cicatrici fresche quante il Saldo, ogni altra perdita di Vita si ignora.
- Non serve un contatore: il Saldo si legge contando le Cicatrici fresche (ruotate). Poiché le fresche si raddrizzano nella Fine di ogni turno (§6.4 c), il Saldo vale di fatto per un turno.

### 9.4 Costi in Vita
Se un effetto chiede di perdere Vita **come costo** e quella perdita non può avvenire per intero (Saldo raggiunto, Vita a 0, o il testo vieta di scendere sotto una soglia), il costo non è pagabile e l'azione è **illegale**.

### 9.5 Colpo finale
Vinci se un tuo attacco va a segno sul Leader avversario mentre quel Leader è **Alle Corde e non ha Cicatrici fresche** (C6 b).

*Esempio.* Nel round 7 il Leader di G2 ha 1 Vita. G1 lo colpisce: la Vita va tra le Cicatrici, fresca, e il Leader è a 0 Vite, Alle Corde. Un secondo colpo nello stesso turno non vince, perché c'è una Cicatrice fresca, e la perdita si ignora (0 Vite). Nella Fine del turno di G1 la Cicatrice si raddrizza. G2 gioca il suo turno; nella sua Fine può mettere sul Leader 1 gemma di Guardia in più, perché è Alle Corde. Nel round 8 il primo attacco di G1 che va a segno è il colpo finale.

### 9.6 Mazzo vuoto
Se devi pescare e il mazzo è vuoto, invece di pescare perdi 1 Vita, soggetta al Saldo. Se in quel momento il tuo Leader ha già **0 Vite**, **perdi la partita**. Se un effetto ti fa pescare più carte, conta **una sola volta per pesca**: se il mazzo finisce a metà, peschi quello che c'è e perdi 1 Vita una volta sola [`mazzo_vuoto_per_turno`, Q-035 giro 3].

### 9.7 Condizioni di vittoria
Si vince **solo** così:
1. col **colpo finale** (§9.5);
2. quando l'avversario deve pescare da un mazzo vuoto con 0 Vite (§9.6);
3. col **Crepuscolo**: dal round 15, nel Ripristino di G1, se un Leader è Alle Corde il suo giocatore perde (§6.1 b, con lo spareggio scritto lì).

Se due condizioni si verificano nello stesso momento, **perde il giocatore attivo**. Non esistono patte, vittorie ai punti o vittorie alternative.

### 9.8 Risveglio
- Quando il tuo Leader ha **Vita ≤ 2** (con Vita iniziale 5 vuol dire almeno 3 Vite perse), al controllo di stato successivo si gira sul lato **Risvegliato**: Forza 4, Tempra 4 (3 dal round 10), massimo di Guardia 3, abilità del lato Risvegliato [`awaken_at_life` 2].
- Succede una volta per partita ed è permanente, anche a metà del turno avversario. Il numero di Cicatrici è irrilevante.
- Lo stato (Pronto o Ruotato) si conserva.
- Le Vite perse col Crepuscolo possono causare il Risveglio.

### 9.9 Cicatrici
- Le Cicatrici sono pubbliche.
- Una Cicatrice **fresca** non si gioca come Reazione e non si Rimargina. Diventa dritta nella Fine del turno.
- Una carta Reazione tra le tue Cicatrici **dritte** si può giocare in C4 come se fosse in mano; poi va negli Scarti.
- **Rimarginare** (§10.2) riporta in mano una Cicatrice dritta.
- **Cicatrice che para (1.3, Q-034).** Quando giochi una Reazione in C4, puoi mettere negli Scarti una tua Cicatrice **dritta** per pagare **1 gemma** del suo costo; le altre gemme del costo si pagano con la Guardia impegnata. Si fa **al massimo una volta per scontro**. È una scelta: puoi sempre pagare tutto il costo in gemme. Scegli tu quale Cicatrice dritta spendere, anche una che non è una Reazione. [`reazione_paga` cicatrice] **Resta nella 1.4** [Q-035: il voto la tagliava (tagli T1–T5), ma nell'A/B del pacchetto base, senza Cicatrice che para le Reazioni scendevano da 1,6 a 0,7 a partita e la distanza dei Leader dalla fascia 45–55 saliva da 7,0 a 17,7 (`ab_q35_pacchetto.md`, bracci v14c e v14). Non si combina con Attizzare, che vale solo nel tuo turno.]
  - Una Reazione giocata da una Cicatrice non può essere pagata da sé stessa: serve un'altra Cicatrice dritta.
  - Vale solo per le Reazioni che costano almeno 1 gemma. Non vale per Spezza in difesa (che non è giocare una Reazione), né per Unità, Reliquie e Tattiche.
  - La Cicatrice spesa va negli Scarti quando paghi; la Reazione ci va dopo il suo effetto, quindi finisce sopra (§3.3). La Cicatrice spesa non si può più Rimarginare né giocare come Reazione, e smette di contare per la Furia.
- **Furia** conta **tutte** le Cicatrici, dritte e fresche (§12.2).

### 9.10 Fine garantita
Dal round 13 un Leader con 1 Vita è Alle Corde. Dal round 15, nel Ripristino di G1, il Crepuscolo toglie 2 Vite a ciascun Leader o fa perdere chi è Alle Corde (§6.1 b). Quindi ogni giocatore, G1 o G2, perde al più tardi nel Ripristino di G1:
- del round **15** se in quel momento ha ≤ 1 Vita;
- del round **16** se ne ha 2 o 3;
- del round **17** se ne ha 4 o 5.

Il simulatore interrompe e registra come "non conclusa" una partita che superi il round 18 [`max_rounds` 18 nel preset `V10`; 17 fino a v0.2.12]: sarebbe un errore di implementazione, non una patta. Misurato (E-019, set v0.2, IA semplice): 4.6% di partite oltre il round 15; 84.4% chiuse dal colpo finale e 15.6% dal Crepuscolo.

---

## 10. Il Leader in azione

### 10.1 Attacco del Leader
Il Leader attacca come un personaggio (§8) con la sua Forza: 3, Risvegliato 4. Attaccare lo ruota, quindi attacca al massimo una volta per turno, salvo effetti che lo raddrizzano.
- Contro un Leader che non si difende (Tempra 4, nessuna gemma impegnata, nessuna opposizione) il Leader Base deve impegnare **almeno 1 gemma** per andare a segno. Il Leader Risvegliato va a segno **senza impegnare gemme**.
- Dal round 10, con Tempra 3, anche il Leader Base va a segno senza impegnare gemme contro un Leader che non si difende (§2.2).
- Se il difensore gli oppone un'Unità, il Leader la sconfigge se Db ≤ Fa (con Scudo: se Db < Fa) e non è mai sconfitto.

Il pilastro 2 di v0.1 ("il Leader non colpisce gratis") non vale sul lato Risvegliato: l'eccezione è stata ratificata 8/8 (Q-017, 2026-10-08) e il pilastro 2 riformulato. Vedi `pilastri_design_v0.2.md`, pilastro 2.

### 10.2 Rimarginare (abilità di ogni Leader)
> **1 Brace, una volta per turno**: prendi in mano una tua Cicatrice **dritta**.

- **Rimarginare rapido** (dalla 1.2, confermato da Q-034): Rimarginare **non ruota il Leader** e non chiede che sia Pronto; si usa al massimo una volta per turno. Il Leader può Rimarginare e attaccare nello stesso turno, in qualsiasi ordine (nella 1.0 e nella 1.1 era una ⟳: o attaccava o Rimarginava). [`rim_ruota` no]
- La Cicatrice Rimarginata va **in mano**, non torna nella Vita.
- Sorella Vey Risvegliata lo rende gratuito (resta una volta per turno).
- È legale anche con 8 o più carte in mano: l'eccesso si scarta nella Fine.
- Rimarginare abbassa il conteggio della Furia.

### 10.3 Abilità di Reazione dei Leader
Le abilità che in v0.1 erano Reazioni del Leader sono **statiche**: si leggono in C4 (d) quando il loro controllore è il difensore. Non ruotano il Leader, non costano gemme e valgono anche se il Leader è Ruotato.

### 10.4 Abilità "quando il tuo Leader attacca"
Un'abilità del Leader che inizia con **"Quando il tuo Leader attacca"** è un trigger (§7.5) e si risolve in **C1**: dopo che il Leader è stato dichiarato attaccante e ruotato, **prima del Fianco** (C1b, dalla 1.4) **e dell'opposizione** (C2). Non ha costo, non ruota altro e scatta una volta per ogni attacco del Leader. Se l'abilità chiede un bersaglio e non ce n'è uno legale, non ha effetto.
- Esempio: Thorn (LDR-04), Base: "Quando il tuo Leader attacca, Stanca un'Unità avversaria Pronta con costo ≤3". Il Leader attacca, la Stanca si risolve in C1 e l'Unità Stancata, ora Ruotata, non può opporsi in C2.
- Pilastro 9: il trigger si risolve in un punto fisso della sequenza, non crea informazione nascosta e nel simulatore è la stessa primitiva dei trigger "quando attacca" delle Unità (`on_attack`).

---

## 11. Compensazione del primo giocatore

- **Nessuno attacca nel round 1** (né con Unità, né con il Leader, né con Assalto).
- **G1 non pesca nel round 1**  e **non Attizza nel round 1** (§6.3) [`attizzare_no_g1_r1`].
- Mano iniziale: 5 carte per entrambi [`g2_hand_extra` 0].
- **G2 prende 1 gemma di Brace in più nei round 1 e 3** **[P6 confermata da Q-029; ritarata da Q-022 sull'IA forte; Q-035 giro 9]**. La regola è stampata sul tracciato: non serve un segnalino Scintilla.
- A Vite pari allo spareggio del Crepuscolo perde il giocatore attivo (G1): anche questo fa parte del vantaggio di posto, e la compensazione di G2 (P6) lo tiene già nel conto.
- Obiettivo di taratura: G1 vince il 48–52% delle partite (pilastri).
- Misurato (2.000 partite, mazzi convertiti, mirror, E-014, prima di Q-019): senza compensazione G1 vince il 55.7%; con la vecchia compensazione (+1 gemma nei soli round 1 e 3) vince il 50.8% [48.7–53.0].
- Misurato (E-019, set v0.2, IA semplice, 10.080 partite): con il Crepuscolo di round e +1 gemma nei round 1, 3 e 5 G1 vince il **48.9%** [47.0–50.7] nei mirror. La gemma del round 5 vale circa 5.5 punti di G1.
- Misurato (Q-022, E-022, IA forte, 600 mirror appaiati): con +1 gemma nei round 1 e 3 G1 vince il **49.0%** nei mirror (con 1, 3 e 5: 43.2%). La compensazione si tara sull'IA forte (scelta di Vittorio); con l'IA semplice G1 vince il 56.1% nei mirror, costo accettato. La variante che decide è nel §17.1.
- **1.3 (Q-034 F11): compensazione invariata.** Con le carte della 1.3 e l'IA semplice G1 vince il 56.8% (una gemma in più a G2 nel round 5 lo porterebbe al 51.5%; una carta in più nella mano di G2 o 1 Guardia alla fine del round 1 non cambiano nulla), ma con l'IA forte G1 vince già il 46% (300 partite). La compensazione si tara sull'IA forte (scelta di Vittorio, Q-022), quindi resta quella della 1.1; la gemma del round 5 è la leva pronta se i playtest mostrano un vantaggio di G1.
- **1.3, Q-034 giro 12: gemma anche nei round dispari dal 7.** Con le carte del giro 11 G1 vinceva il 57,5% con l'IA semplice e il 53,7% con quella forte, e il vantaggio cresceva con la durata: 18–40% nelle partite chiuse ai round 6–7, 62–65% dal round 10, perché nella corsa finale G1 colpisce per primo in ogni round. Gemma in ogni round dispari: G1 48,2% (semplice) e 43,7% (forte), troppo; nei round dispari dal 7: 53,4% e 48,3%. Si tara sull'IA forte (Q-022), quindi la regola è quella dal 7. Dati: `Q-034_tavolo_combo/ab_g12_forte.md`.
- **1.4, Q-035 giro 9: niente più gemma nei round dispari dal 7.** Con le carte e le Vite del giro 9 G1 vinceva il 39,0% con l'IA forte (`forte3:10`, 300 partite); senza quella gemma vince il 50,7%, con durata e Crepuscolo quasi uguali (`Q-035_rifondazione_combo/ab_giro9_g2_forte3.md`).
- **1.4 (Q-035): compensazione invariata, da ritarare sull'IA forte (T6).** Con la pesca 2 e il set della 1.4 G1 vince il 48,4% (set del giro 2) e il 47,8% (liste finali) con l'IA semplice (`ab_giro2_pesca2.md`, `ab_liste_pesca2.md`). Il voto di Q-035 (T6) chiede di ritarare la compensazione sull'IA forte dopo la rifondazione, con G1 fra 45 e 55: misura ancora da fare.

---

## 12. Colori e parole chiave

### 12.1 Colori

| Colore | Filosofia | Parole chiave principali | Combo previste |
|---|---|---|---|
| **Rosso** | Pressione, tutta la Brace in Forza | Assalto, Impeto, Rinnovo | + Verde (gemme impegnate + Bracconiere), + Nero (Furia = Forza senza gemme) |
| **Blu** | Difesa, Guardia, contrattacco | Scudo, Reazioni | + Nero (Reazioni dalle Cicatrici). + Verde: da rivedere al thread carte (in v0.1 si basava su Esposto) |
| **Nero** | Ferite come potere | Furia, Cicatrici, costi in Vita | + Rosso (picchi di Forza), + Blu (sopravvivere Alle Corde) |
| **Verde** | Caccia alle Unità | Bracconiere, Stanca, ⟳ | + Blu, + Rosso |
| **Neutrale** | Collante tra archetipi | qualsiasi | tutti |

Dalla 1.4 (Q-035) ogni colore ha Unità con Fianco, motori di Risonanza, carte con Cenere e Stirpe sulle sue razze (§7.1); le combo fra carte sono scritte nel campo `intent` del set (`tcg/set/v1.4/`).

### 12.2 Parole chiave (ognuna compare in almeno due colori)
- **Assalto**: questa Unità **può attaccare nel turno in cui entra** (mai nel round 1). Dalla 1.4 tutte le Unità entrano Pronte (§7.1); Assalto toglie solo il divieto di attaccare nel turno d'ingresso [`entra_pronta`; Q-035 N5].
- **Scudo**: quando questa Unità è il bersaglio (si oppone o è cacciata), vince i pareggi nel Confronto: contro un'Unità a pari è sconfitto solo l'attaccante; contro un Leader è sconfitta solo se Db < Fa. Si ruota come le altre Unità **[P7 confermata da Q-029]**.
- **Impeto N: +X** *(se nell'impegno hai almeno N gemme, +X in questo scontro; quando è il bersaglio contano solo le gemme di Parata)*: si legge in C4 (d), è pubblica. Il difensore conta solo la Parata (C4 b). Sostituisce Infuso N (Q-014, forma Q-015 M2).
- **Caccia** *(quando attacca, puoi scegliere come bersaglio un'Unità avversaria, anche Ruotata, invece del Leader; l'avversario può ancora opporsi con un'altra Unità, che diventa il bersaglio)*: il bersaglio cacciato può essere Pronto o Ruotato e si difende con la sua Forza, la Parata, la Reazione e lo Scudo; non "si oppone", quindi i suoi "quando si oppone" non scattano (Q-014).
- **Furia N: +X**: +X al Confronto se hai almeno N Cicatrici, contando **tutte** le Cicatrici (dritte e fresche). Si legge solo in C5: non è mai un'aura.
- **Bracconiere X** *(quando attacca e il suo bersaglio è un'Unità, +X in questo scontro)*: vale se il bersaglio è un'Unità che si oppone o un'Unità cacciata; mai quando è l'Unità con Bracconiere a opporsi (Q-014).
- **Rinnovo** *(quando attacca e sconfigge un'Unità, si raddrizza)*: mai in opposizione (Q-014).
- **Stanca**: ruota un'Unità avversaria Pronta. Si usa solo nel tuo turno e mai sul Leader. Un effetto Stanca che si risolverebbe nel turno avversario non ha effetto (Q-016).
- **Spezza: effetto** *(1.3, Q-034 K1)*: solo sulle Reliquie. Nella tua fase principale, fuori da uno scontro, metti la Reliquia negli Scarti e risolvi l'effetto; la Reliquia va negli Scarti dopo l'effetto (§3.3) e da quel momento non dà più i suoi effetti. Non costa gemme.
- **Spezza in difesa: effetto** *(1.3, Q-034 K1 e F1)*: solo sulle Reliquie. In C4, quando difendi, **al posto di una Reazione**, senza pagare gemme [`spezza_c4_costo` 0], la Reliquia lascia il gioco e **da subito smette di dare i suoi effetti**, anche in questo scontro; poi si risolve l'effetto e la Reliquia va negli Scarti. Conta come la Reazione dello scontro (al massimo una per scontro, §8 C4), ma **spezzare non è "giocare una Reazione"**: non si paga con la Cicatrice che para, non attiva gli effetti "quando giochi una Reazione" e non accende la Risonanza Reazione.
- **Fianco: effetto** *(1.4, Q-035 N1)* [`fianco`]: solo sulle Unità. Quando un personaggio del tuo lato combatte, puoi ruotare questa Unità, se è Pronta e non è chi attacca né l'Unità cacciata, e chi combatte prende la riga per lo scontro: al massimo **+1 Forza** e un effetto, che si risolve subito. Si dichiara in C1b (§8), prima l'attaccante, poi il difensore; al massimo un Fianco per lato. L'Unità ruotata per Fianco non può più opporsi.
- **Risonanza [tipo]: effetto** *(1.4, Q-035 N3)*: su Unità e Reliquie in campo. La **prima volta in ogni turno** in cui giochi **un'altra** carta del tipo indicato (Unità, Tattica, Reliquia o Reazione), questa carta ha il suo effetto. Prende il posto della Scia.
  - **Quando**: dopo che la carta giocata si è risolta (§6.3). Per la **Reazione**, giocata dal difensore nel turno avversario (dalla mano o da una Cicatrice), dopo lo scontro, in C6 (e) (§8). Una Reliquia spezzata in difesa non è una Reazione giocata e non accende nulla.
  - **"Un'altra"**: la carta appena giocata non accende la propria Risonanza; un'Unità o una Reliquia accende quelle delle **altre** tue carte già in campo. Rimettere in gioco (Esumare), Attizzare, Spezza e le carte che entrano senza essere giocate non accendono Risonanze.
  - **Una volta per turno per carta**: ogni tua carta con Risonanza scatta al massimo una volta in ogni turno (il tuo o quello avversario). **Se non ha un bersaglio legale o la sua condizione non vale, non scatta e non si consuma**: può scattare più avanti nello stesso turno. Due tue copie della stessa Reliquia scattano una volta sola in tutto ("Più copie non si sommano"); le Risonanze dell'avversario contano a parte.
  - Se più carte risuonano insieme, scattano prima le tue Unità, nell'ordine in cui sono entrate, poi le tue Reliquie.
  - Una Risonanza non rigioca carte e non genera gemme (§14, regole di set).
- **Attizzare** *(1.4, Q-035 N2)* [`bruciare`, `attizzare_no_g1_r1`]: una volta per turno, quando giochi un'Unità, una Reliquia o una Tattica con costo ≥1, puoi pagarne 1 gemma mettendo negli Scarti un'altra carta dalla tua mano (§6.3). G1 non Attizza nel round 1. Una carta Attizzata non si riprende né si Esuma nello stesso turno (passaggio unico, §3.3) [`passaggio_unico`].
- **Cenere: effetto** *(1.4, Q-035 F6)*: quando **Attizzi** questa carta, ha quell'effetto, subito, prima che la carta che stai giocando si risolva. Se l'effetto chiede un bersaglio e non ce n'è uno, la Cenere non fa nulla (la carta resta Attizzata). Una Cenere non dà mai gemme e pesca al massimo 1 carta. Se giochi la carta normalmente, la Cenere non conta: "la gioco o la Attizzo?" è la scelta.
- **Stirpe: effetto** *(1.4, Q-035 F1)*: l'effetto di questa Unità vale se **controlli un'altra Unità della stessa razza** (§7.1). Non conta quante: ne basta una. Si legge nel momento in cui l'effetto si applica; un'Unità senza razza (Neutrale) non accende Stirpe.
- **⟳** (simbolo di costo): ruota la carta; legale solo se è Pronta. I costi in gemme si pagano con la Brace (§5.2).

### 12.3 Conversione da v0.1

| v0.1 | v0.2 |
|---|---|
| Infuso N: [effetto] | **Impeto N: +X** (§12.2) |
| Esponi | **Stanca**: ruota un'Unità avversaria Pronta; solo nel tuo turno, mai il Leader |
| Bracconiere +X | Bracconiere X: +X quando attacca e il suo bersaglio è un'Unità |
| Furia N | +X al Confronto se hai almeno N Cicatrici, contando tutte le Cicatrici; mai come aura |
| Scudo (può intercettare) | vince i pareggi quando è il bersaglio (C5) **[P7 confermata da Q-029]** |
| Rinnovo | quando attacca e sconfigge un'Unità, si raddrizza |
| "fino a fine turno" | "per questo scontro", oppure effetto permanente |
| Rimozione economica (legge 7) | solo su Unità Ruotate; legge 8: gli effetti che stancano hanno per bersaglio solo Unità |
| Abilità di Reazione dei Leader | testi statici letti in C4 (es. Maera Risvegliata: le tue gemme di Parata valgono +3) |
| Intercetto, "quando intercetta" | "quando si oppone" |
| Esposto, "Unità Esposta" | Ruotata; ma una carta Ruotata non è mai bersaglio, salvo Caccia |
| Fornace, "Brace pari alla Fornace" | Brace = min(round, 8) dal tracciato |
| Guardia "accantonata" | gemme di Brace spostate sul Leader nella Fine |
| Scintilla | +1 gemma a G2 nei round 1 e 3, stampata sul tracciato **[P6 confermata da Q-029; Q-035 giro 9]** |

### 12.4 Verbi delle Reazioni (1.3, Q-034 C1 e F3)
Ogni Reazione apre con un **verbo in grassetto** seguito da un punto: "**Verbo.** effetto". Il numero della Reazione (+N al bersaglio o −N all'attaccante) vale al più 2 per ogni gemma del costo, quanto la Parata di quelle gemme; il verbo dice la cosa in più che la Parata non fa. Il glossario è **chiuso**: ogni verbo ha un solo significato e una Reazione usa solo questi.

| Verbo | Significato | Esempio del set |
|---|---|---|
| **Rimanda** | Una carta in gioco **torna in mano** al suo proprietario (di solito l'attaccante, dopo lo scontro) | BLU-009 |
| **Richiama** | **Riprendi** in mano una carta **dai tuoi Scarti** (§3.3: mai una carta che a sua volta riprende carte) | BLU-023 |
| **Attingi** | **Pesca**; nel turno avversario sempre "se il tuo mazzo non è vuoto" (§14, legge 13) | BLU-002 |
| **Rialza** | **Raddrizza** una tua Unità (di solito quella che si è opposta, dopo lo scontro) | VER-007 |
| **Stritola** | **Sconfiggi** un'Unità (di solito l'attaccante, dopo lo scontro) o una Reliquia avversaria | BLU-025, VER-025 |
| **Para** | **Solo il numero**: la Reazione non fa altro | NEW-I04 |
| **Sigilla** | La carta **in cima agli Scarti avversari** va **in fondo al mazzo** del suo proprietario | NEU-019 |

- Le parti con un bersaglio sulle Unità (Rimanda, Rialza, Stritola su un'Unità) si risolvono **dopo lo scontro** (C6 e); pesca, recupero, Sigilla e Stritola su una Reliquia si risolvono in C4 (d), prima che la Reazione vada negli Scarti.
- Le Tattiche e le Reliquie usano il testo pieno (per esempio "Metti in fondo al mazzo avversario la carta in cima ai suoi Scarti"), non i verbi; i verbi in grassetto sono delle Reazioni.

### 12.5 Altri effetti della 1.3 (Q-034 F8, F9, F10), con le note della 1.4
- **Esumare** (rimettere in gioco dagli Scarti): l'Unità scelta lascia i tuoi Scarti e **torna in gioco Ruotata**, anche se ha Assalto; i suoi effetti **"quando entra" si attivano**. Rispetta il massimo di 5 Unità e la regola del §3.3: non si Esuma un'Unità che riprende carte dagli Scarti. Nel set la stampano la Tattica nera Q34-NER-12 ("Rimetti in gioco Ruotata, dai tuoi Scarti, un'Unità con costo ≤3 …") e la Cenere di Q35-NER-11 (Ossa Inquiete). Dalla 1.4: un'Unità Esumata **non è giocata**, quindi non accende Risonanze, e **conta come entrata in questo turno**: anche se un effetto la raddrizza, non attacca in questo turno. Una carta Attizzata in questo turno non si Esuma (passaggio unico, §3.3).
- **Stritola una Reliquia** (sconfiggi una Reliquia): la Reliquia avversaria indicata (nel set: "la più cara con costo ≤N") va negli Scarti del suo proprietario e smette di dare i suoi effetti. Non è "spezzare": i suoi effetti Spezza non si risolvono.
- **Sigilla**: la carta in cima agli Scarti avversari va in fondo al mazzo del suo proprietario. Il mazzo non si rimescola.
- **Tattiche "Scegli uno"**: la Tattica stampa due o più modi, separati da •. **Scegli un modo quando la giochi** (bersagli compresi) e risolvi solo quello. Le parti fuori dall'elenco (per esempio una frase prima di "Poi scegli uno", o una Cenere) si risolvono come scritto.
- **Ingresso a scelta** (1.4, Q-035 giro 16): un'Unità con "Ingresso a scelta" stampa due modi, separati da •, come una Tattica "Scegli uno". **Quando la giochi scegli un modo** (bersagli compresi) e lo risolvi appena entra, dopo i suoi effetti "quando entra". Non si sceglie un modo che non ha nulla su cui agire; se nessun modo può agire, l'Unità entra senza effetto. [`play.modes` sulle Unità]
- **Eco** (1.4, Q-035 giro 20): una carta con Eco si può giocare anche **dai tuoi Scarti**, nella tua fase principale, pagando il suo costo **più 1 gemma**. Attizzare e Cicatrice non pagano questa giocata. **Una sola Eco per turno**. Una Tattica giocata con Eco, dopo l'effetto, va **in fondo al tuo mazzo** invece che negli Scarti. Un'Unità o una Reliquia entra in gioco come sempre. [`eco_costo` 1, `eco_solo_parola`]
- **Richiamo** (1.4, Q-035 giro 27): **una volta per turno**, nella tua fase principale, un'Unità costa **1 gemma in meno** se controlli già un'Unità della **sua stessa razza**. Conta l'Unità in campo nel momento in cui scegli di giocare la carta. Non vale per le Reazioni e non porta il costo sotto 0. [`richiamo` "razza"]
- **"Per ogni"** *(1.3, Q-034 giro 8)*: "ha +1 Forza per ogni Unità nei tuoi Scarti (al massimo +3)" conta le carte di quel tipo nei tuoi Scarti in ogni momento; il tetto è sempre stampato. Una carta che lascia i tuoi Scarti (Esumare, Riprendi, Sigilla avversario) abbassa il conto.
- **Niente giocate a vuoto** [`no_giocate_a_vuoto`]: non puoi giocare una Tattica senza bersaglio, o sceglierne un modo, se nessuno dei suoi effetti ha qualcosa su cui agire: nessuna carta da riprendere o da Esumare nei tuoi Scarti (o hai già 5 Unità), nessuna Reliquia avversaria che rispetta il filtro, Scarti avversari vuoti, mazzo vuoto per una pesca. Un effetto con una condizione spenta (per esempio una Stirpe) non conta. Una Tattica con un bersaglio si gioca come sempre.

---

## 13. Carte d'esempio convertite

Sono le carte di v0.1 convertite con la tabella del §12.3, così come le usa il simulatore (`sim/v02/cards_v02.json`) per le misure del nucleo. **Non sono il set**: le carte e i Leader del primo set (LDR-01…06, con i testi approvati, es. Thorn = LDR-04 "Quando il tuo Leader attacca, Stanca … costo ≤3", da Q-020) sono in `tcg/set/finale/set_v02.json`. Le conversioni dei Leader sono provvisorie e i valori vanno al thread carte. Formato: **Nome** — costo · tipo · Forza · testo. Il costo è in gemme.

**Leader** (tutti F3 / Tempra 4, 3 dal round 10 / Vita 5; Risvegliati F4 / Tempra 4, 3 dal round 10). Nel set la Vita iniziale è scritta sul Leader: 5, salvo LDR-05 4 e LDR-06 6 (§2.2).
- **Arden, Fabbro di Guerra** (Rosso/Verde). Base: ogni tuo personaggio che attacca ha +1 in questo scontro, se nell'impegno hai almeno **3** gemme (1.4, Q-035 giro 6: prima 2). Risvegliato: le tue Unità con Assalto hanno +1 Forza.
- **Maera, Custode del Passo** (Blu/Nero). Base, statica: quando difendi, se nell'impegno hai almeno **2** gemme di Parata, l'attaccante ha −2 in questo scontro (1.4, Q-035 giro 9: prima bastava 1 gemma). Risvegliato, statica: le tue gemme di Parata valgono +3 invece di +2.
- **Sorella Vey, la Segnata** (Nero/Rosso). Base: la tua Furia conta 2 Cicatrici in più. Risvegliato: Rimarginare non costa gemme (resta una volta per turno).
- **Thorn, Voce del Branco** (Verde/Blu). Base: ⟳, 2 gemme: Stanca un'Unità avversaria Pronta con costo ≤ 2. Risvegliato: le tue Unità con Bracconiere hanno +1 Forza.

**Rosso**
- **Scudiera di Brace** — 1 · Unità · F2 · Assalto. Se hai impegnato almeno 1 gemma: +1 Forza in questo scontro.
- **Carica della Fornace** — 2 · Tattica · Raddrizza una tua Unità Ruotata.
- **Vesh, Lama Rovente** — 4 · Unità · F4 · Assalto. Se hai impegnato almeno 2 gemme: +2 Forza in questo scontro.

**Blu**
- **Sentinella del Guado** — 2 · Unità · F3 · Scudo. Quando si oppone, +2 al valore di difesa in questo scontro.
- **Muro di Scudi** — 1 · Reazione · +4 al valore di difesa del bersaglio in questo scontro [`muro_bonus` 4].
- **Il Bastione Vivente** — 5 · Unità · F6 · Scudo. Quando sconfigge un attaccante, peschi 1 carta.

**Nero**
- **Penitente delle Mille Ferite** — 2 · Unità · F1 · Furia 2: +3.
- **Patto di Sangue** — 1 · Tattica · Costo aggiuntivo: il tuo Leader perde 1 Vita; non puoi giocarla se il tuo Leader ha 1 Vita o meno. Peschi 1 carta.
- **Grido dalla Cicatrice** — 1 · Reazione · L'attaccante ha −3 Forza in questo scontro; −5 invece se la giochi dalle Cicatrici [`grido_hand` 3, `grido_scars` 5].

**Verde**
- **Lince del Sottobosco** — 2 · Unità · F2 · Bracconiere +2.
- **Esca** — 1 · Tattica · Stanca un'Unità avversaria Pronta con costo ≤ 3.
- **Matriarca del Branco** — 5 · Unità · F5 · Quando una tua Unità sconfigge un'Unità, peschi 1 carta.

**Neutrali**
- **Recluta del Crocevia** — 1 · Unità · F1 · Scudo. Se hai almeno 2 Cicatrici, ha +1 Forza.
- **Lanterna del Pellegrino** — 2 · Reliquia · Il tuo massimo di Guardia aumenta di 1.
- **Colpo Mirato** — 3 · Tattica · Sconfiggi un'Unità avversaria Ruotata con Forza ≤ 4.

Il costo di una Reazione si paga con le gemme di Guardia impegnate in C4. Le carte "[test]" del file del simulatore sono riempitive senza testo e non fanno parte del set.

---

## 14. Leggi di design (vincolanti per chi scrive carte)

1. Nessuna carta annulla un'altra carta o vieta di giocare. Le Reazioni **modificano** uno scontro, non annullano carte; l'attaccante non risponde mai alla risposta del difensore.
2. Niente scarto forzato dalla mano avversaria.
3. Nessun effetto modifica il tracciato del round o la Brace che l'avversario ne riceve (in v0.1: "nessuna distruzione o riduzione della Fornace avversaria").
4. Nessun effetto impedisce a un personaggio di raddrizzarsi per più di 1 turno (niente lock oltre un round).
5. Nessuna moneta o dado che decide l'esito dopo una scelta: la casualità sta solo nella pescata.
6. Una carta comune ha al massimo una parola chiave e una frase di testo.
7. **La rimozione economica (costo ≤ 3) colpisce solo Unità Ruotate.**
8. **Gli effetti che stancano hanno per bersaglio solo Unità**, mai il Leader.
9. Ogni parola chiave compare in almeno due colori; le Neutrali fanno da collante.
10. **Risposte agli Scudo**: ogni colore ha almeno una risposta comune agli Scudo e ai muri (stancare, ignorare lo Scudo o colpire chi si oppone); almeno 3 colori su 4, più le Neutrali, hanno effetti Stanca economici.
11. Ogni testo deve poter essere scritto nel simulatore senza casi speciali: un costo non pagabile rende l'azione illegale; i trigger hanno un punto fisso nella sequenza.

12. **Vita solo nel tuo turno** (Q-029, P8 8/8): una carta fa perdere Vita al suo controllore solo con un costo pagato nella sua fase principale, anche dentro un costo a scelta. Nessuna Reazione ha un costo in Vita, nessun trigger che può scattare nel turno avversario fa perdere Vita e non esistono effetti "l'avversario perde Vite".
13. **Pesca fuori dal tuo turno** (Q-029): ogni pesca che può avvenire nel turno avversario stampa "se il tuo mazzo non è vuoto" (pescare da un mazzo vuoto fa perdere Vita, §9).
14. Le abilità ⟳ si attivano solo nella tua fase principale (§6.3).
15. **Reazioni a costo 0** (Q-029, 8/8): una Reazione a costo stampato 0 stampa una condizione di gioco ("Giocala solo se…") e non ha effetti dopo lo scontro.

Il simulatore controlla le leggi 12, 13 e 15 in `valida` e rifiuta le carte che non le rispettano; la 14 è nella struttura del turno.

**Regole di set proposte (al thread carte, non ancora leggi).** Nessun effetto rimette gemme in Guardia durante uno scontro. Dalla 1.3 (Q-034 C1) una Reazione a costo N vale in numeri al più 2N, quanto la Parata di quelle gemme, e in più fa la cosa detta dal suo verbo (§12.4); prima la proposta era "più di 2N di difesa equivalente". Dalla 1.4 (Q-035 N6, freni della scettica, controllati dalla guida carte e dal validatore): nessun effetto genera Brace o porta un costo sotto 1; una riga Fianco dà al più +1 Forza (`valida` lo controlla); nessuna Unità si raddrizza per effetto di carta più di una volta per turno (regola di gioco, §7.2); una Risonanza non rigioca carte (niente catene infinite); una Cenere non dà gemme e pesca al più 1 carta; "una volta per turno per carta" è stampato nelle parole chiave.

---

## 15. Glossario

| Termine | Definizione |
|---|---|
| **Alle Corde** | Leader con 0 Vite; dal round 13 anche con 1 Vita. Si legge sempre dallo stato corrente (§9.1). |
| **Andare a segno** | Un attacco al Leader con Fa ≥ Db in C5. |
| **Assalto** | L'Unità può attaccare nel turno in cui entra (mai nel round 1). Dalla 1.4 tutte le Unità entrano Pronte; un'Unità Esumata torna Ruotata. |
| **Attingi** | Verbo di Reazione: pesca (§12.4). |
| **Attaccante legale** | Un tuo personaggio Pronto; un'Unità entrata in questo turno solo con Assalto (§8). |
| **Attizzare** | Una volta per turno, giocando un'Unità, una Reliquia o una Tattica con costo ≥1, metti negli Scarti un'altra carta dalla mano al posto di 1 gemma; G1 non Attizza nel round 1 (§6.3). |
| **Bersaglio** | Sempre il Leader avversario, salvo opposizione o parola chiave. |
| **Brace** | Gemme che prendi nel tuo Ripristino: min(round, 8); si spendono o si impegnano nel tuo turno. |
| **Bonus al bersaglio** | "Il bersaglio ha +N": si somma al suo valore di difesa (Forza dell'Unità o Tempra del Leader). |
| **Bracconiere X** | +X in questo scontro quando attacca e il suo bersaglio è un'Unità. |
| **Caccia** | Attaccando, sceglie come bersaglio un'Unità avversaria, anche Ruotata, invece del Leader (§12.2). |
| **Costo aggiuntivo** | Costo stampato oltre alle gemme, pagato quando giochi la carta: "il tuo Leader perde N Vite" (rispetta il Saldo) o "Stanca una tua Unità Pronta". Se la carta dice "oppure", scegli tu quale pagare. |
| **Cenere** | Effetto di una carta quando la Attizzi; si risolve subito, prima della carta giocata (§12.2). |
| **Cicatrice** | Carta Vita persa, a faccia in su, pubblica. È **dritta** oppure **fresca**. |
| **Cicatrice che para** | Una volta per scontro, quando giochi una Reazione, una tua Cicatrice dritta va negli Scarti e paga 1 gemma del suo costo; è una scelta e scegli tu quale (§9.9). |
| **Cicatrice fresca** | Cicatrice nata in questo turno, tenuta ruotata. Non si gioca come Reazione, non si Rimargina, conta per il Saldo e impedisce il colpo finale. Si raddrizza nella Fine. |
| **Colpo finale** | Attacco a segno su un Leader Alle Corde senza Cicatrici fresche: vittoria. |
| **Confronto** | Passo C5: si confrontano Fa e Db. |
| **Controlli di stato** | Verifiche automatiche del §7.4. |
| **Crepuscolo** | Dal round 15, nel Ripristino di G1, per entrambi i Leader: chi è Alle Corde perde (se lo sono entrambi, perde chi ha meno Vite, a parità il giocatore attivo); altrimenti ognuno perde 2 Vite dritte, fuori Saldo. |
| **Cima degli Scarti** | L'ultima carta arrivata nei tuoi Scarti; la legge Sigilla (§3.3). |
| **Db** | Valore di difesa del bersaglio nel Confronto. |
| **Difendi** | Sei il difensore di uno scontro, qualunque sia il bersaglio. |
| **Difensore** | Il giocatore non attivo. |
| **Fa** | Forza dell'attaccante nel Confronto. |
| **Fianco** | Riga di un'Unità: in C1b la ruoti, se è Pronta e non combatte, e chi combatte per il tuo lato prende la riga (al più +1 Forza e un effetto); prima l'attaccante, poi il difensore; l'Unità non può più opporsi (§8). |
| **Esumare** | Rimettere in gioco dai tuoi Scarti un'Unità: torna Ruotata e i suoi effetti "quando entra" si attivano (§12.5). |
| **Forza** | Valore di attacco di un personaggio e valore di difesa di un'Unità. |
| **Forza attuale** (fuori dallo scontro) | Forza stampata + bonus sempre attivi (aure e bonus "per ogni", §12.5); è quella che leggono i filtri "con Forza ≤N" (Q-015 S-4). |
| **Furia N** | +X al Confronto con almeno N Cicatrici, contandole tutte. |
| **Gemma** | L'unico segnalino del gioco. Sta nella scorta, in Brace, in Guardia o nell'impegno. |
| **Gemelle** | Carte con lo stesso nome stampato (stesso tipo, costo, Forza e testo): per il limite di copie sono una carta sola (§2.3). |
| **Giocatore attivo** | Il giocatore di cui è il turno. |
| **Guardia** | Gemme sul Leader, formate nella tua Fine; si impegnano solo nel turno avversario. |
| **Impegno** ("pugno") | Gemme messe scoperte in uno scontro: dall'attaccante in C3, dal difensore in C4 (anche quelle che pagano la Reazione). |
| **Impeto N: +X** | Se nell'impegno hai almeno N gemme, +X in questo scontro; quando è il bersaglio contano solo le gemme di Parata. |
| **Ingresso pronto** | Dalla 1.4 un'Unità giocata entra Pronta ma non attacca nel turno in cui entra, salvo Assalto (§7.1). |
| **Leggendaria** | La rarità delle Unità boss: al massimo 1 copia per mazzo (§2.3). |
| **Massimo di Guardia** | 2, 3 da Risvegliato, +1 se il tuo Leader è Alle Corde, più gli aumenti stampati sulle carte (NEU-002). |
| **Opposizione** | In C2 il difensore ruota una sua Unità Pronta, che diventa il bersaglio. |
| **Para** | Verbo di Reazione: solo il numero, nient'altro (§12.4). |
| **Parata** | Ogni gemma di Guardia impegnata che non paga una Reazione: +2 al valore di difesa. |
| **Passaggio unico** | Una carta Attizzata in questo turno non si riprende né si Esuma nello stesso turno (§3.3). |
| **Personaggio** | Unità o Leader. |
| **Pronto** | Carta dritta: può attaccare (un'Unità entrata in questo turno solo con Assalto), opporsi, fare Fianco e usare ⟳. |
| **Rarità** | Comune, Rara, Epica o Leggendaria: complessità e unicità della carta, non potenza (§2.3). |
| **Raddrizzare** | Riportare dritta una carta Ruotata o una Cicatrice fresca. Dalla 1.4 un'Unità si raddrizza per effetto di carta al più una volta per turno (§7.2). |
| **Razza** | Stampata sulle Unità colorate (Nani, Demoni, Tritoni, Sirene, Pirati, Non-morti, Treant, Elfi, Goblin); conta per la Stirpe (§7.1). |
| **Reazione** | Carta giocata dal difensore in C4, dalla mano o da una Cicatrice dritta, pagata con le gemme impegnate (1 gemma anche con una Cicatrice che para); al massimo una per scontro, o Spezza in difesa al suo posto. Apre con un verbo del §12.4. Accende la Risonanza Reazione dopo lo scontro. |
| **Rialza** | Verbo di Reazione: raddrizza una tua Unità (§12.4). |
| **Richiama** | Verbo di Reazione: riprendi in mano una carta dai tuoi Scarti (§12.4). |
| **Rimanda** | Verbo di Reazione: una carta in gioco torna in mano al suo proprietario (§12.4). |
| **Rimarginare** | 1 Brace, una volta per turno, senza ruotare il Leader (Rimarginare rapido): prendi in mano una Cicatrice dritta. |
| **Rinnovo** | Quando l'Unità attacca e sconfigge un'Unità, si raddrizza. |
| **Risonanza [tipo]** | La prima volta in ogni turno in cui giochi un'altra carta di quel tipo, questa carta in campo ha il suo effetto; senza bersaglio o con la condizione spenta non scatta e non si consuma (§12.2). |
| **Risveglio** | Il Leader si gira sul lato Risvegliato quando ha Vita ≤ 2; una volta per partita. |
| **Round** | Un turno di G1 più un turno di G2; avanza nel Ripristino di G1. |
| **Ruotato** | Carta che ha agito. Non può attaccare, opporsi né usare ⟳; non è mai bersaglio per questo. |
| **Saldo** | Massimo di Cicatrici fresche di un Leader: 2, 3 dal round 10. Le perdite oltre si ignorano. |
| **Scegli uno** | Tattica con più modi: scegli un modo quando la giochi; non si sceglie un modo che non ha nulla su cui agire (§12.5). |
| **Ingresso a scelta** | Unità con due modi: scegli un modo quando la giochi e lo risolvi quando entra (§12.5). |
| **Eco** | Parola chiave: la carta si gioca anche dagli Scarti pagando 1 gemma in più; una sola Eco per turno; una Tattica poi va in fondo al mazzo (§12.5). |
| **Richiamo** | Una volta per turno un'Unità costa 1 gemma in meno se controlli già un'Unità della sua razza (§12.5). |
| **Scontro** | Un attacco da C1 a C6. |
| **Sconfiggere** | Mandare un'Unità o una Reliquia negli Scarti del suo proprietario per esito di scontro o per effetto. |
| **Scorta** | Riserva comune delle gemme. Spendere = rimettere nella scorta. |
| **Scudo** | L'Unità che è il bersaglio (si oppone o è cacciata) vince i pareggi [P7 confermata da Q-029]. |
| **Sigilla** | La carta in cima agli Scarti avversari va in fondo al mazzo del suo proprietario (§12.4, §12.5). |
| **Spezza** | Nella tua fase principale metti una tua Reliquia con Spezza negli Scarti e ne risolvi l'effetto (§12.2). |
| **Spezza in difesa** | In C4, al posto di una Reazione e senza pagare gemme, la Reliquia smette subito di dare i suoi effetti, si risolve l'effetto e va negli Scarti. Non è giocare una Reazione (§12.2). |
| **Stanca** | Ruota un'Unità avversaria Pronta; solo nel tuo turno, mai il Leader. Come costo aggiuntivo, "Stanca una tua Unità Pronta" ruota invece una tua Unità. |
| **Stirpe** | L'effetto vale se controlli un'altra Unità della stessa razza (§12.2). |
| **Stritola** | Verbo di Reazione: sconfiggi un'Unità o una Reliquia avversaria (§12.4). |
| **Tempra** | Valore di difesa del Leader: 4, 3 dal round 10. |
| **Tracciato del round** | Carta con il segnalino del round e le soglie stampate. |
| **Trigger** | Abilità "quando…" o "a fine turno"; ordine del §7.5. Quelli "quando il tuo Leader attacca" si risolvono in C1, prima dell'opposizione (§10.4). |
| **Turno** | Sempre il turno del giocatore attivo. |
| **Valore di difesa** | Forza dell'Unità che si oppone o Tempra del Leader, più i bonus dello scontro. |
| **Vite perse** | Vita iniziale − Vita attuale; determina il Risveglio. |
| **⟳** | Simbolo di costo: ruota la carta, che deve essere Pronta. |

---

## 16. Parametri numerici v0.2

Nomi dei parametri da `sim/v02/config.py`; preset del simulatore: `V02` (nucleo ratificato), `V024` (con Q-019), `V026` (con Q-022), `V027` (V026 più la costruzione di Q-026; partite identiche a V026), **`V0212` (V027 più Tempra 3 dal round 10: è il default dalla v0.2.12)**, `V10` (1.0), `V11` (1.1), `V12` (1.2). `V13` (1.3) = `V11` più `reazione_paga` cicatrice, `rim_ruota` no, `no_giocate_a_vuoto` sì e `ia_valore_reliquia` 0.4 (solo IA); `spezza_c4_costo` resta 0, con il set `tcg/set/v1.3/`. Le regole della 1.2 tolte restano spente: `marea_round` 0, `ferita_brace` vuoto, `cicatrice_paga` no. **`V14` (1.4) = `V13` più `fianco` sì, `entra_pronta` sì, `bruciare` sì (Attizzare), `attizzare_no_g1_r1` sì, `passaggio_unico` sì, `raddrizza_una_volta` sì e `congedo` sì; `pesca_turno` resta 1**, con il set `tcg/set/v1.4/`; Risonanza, Cenere e Stirpe stanno nelle carte (trigger `on_own_play`, campo `cenere`, condizione `stirpe` con il campo `race`). In `V14` restano accesi i parametri della Scia (`scia_profondita` 2, `ia_scia`), ma nessuna carta del set 1.4 la usa.

| Regola | Valore | Parametro del simulatore | Note |
|---|---|---|---|
| Carte nel mazzo | 40, max 2 copie per nome, Leggendarie 1 | `deck_size` 40, `max_copies` 2, `copies_by_name`, `max_copies_rarity` L 1, `multicolor_all` | Q-026 (V027); V026 e precedenti: 3 copie per ID, un colore in comune |
| Mano iniziale | 5 / 5 | `hand` 5, `g2_hand_extra` 0 | G2 a 6 carte non sposta G1 (55.9%, misura della 1.0); nella 1.3 G2 +1 carta è un braccio dell'A/B del §11 |
| Mulligan | fino a 3 carte | `mulligan_max` 3 | |
| Vita iniziale | scritta sul Leader: 5, salvo LDR-05 4 e LDR-06 6 | `life` del Leader; regola `life` 5 se il Leader non la scrive | Q-031 (ciclo 05, 8/8); R-032 |
| Forza del Leader | 3 / Risvegliato 4 | `leader_power` 3, `leader_power_awakened` 4 | |
| Tempra del Leader | **4** (entrambi i lati); **3 dal round 10** | `tempra` 4, `tempra_tardo` 10 | Deciso 8/8; con 5: mediana 11, round 13+ 13.2%. Tempra 3 dal round 10: Q-028 (8/8) ratificata nel ciclo 05 (Q-031, 8/8); E-033 a 200 partite: round 13+ da 51 a 39%, Crepuscolo da 19 a 13% |
| Risveglio | Vita ≤ 2 | `awaken_at_life` 2 | |
| Brace | min(round, 8) | `brace_max` 8 | |
| Compensazione di G2 | +1 gemma nei round 1 e 3 | `scintilla_g2_gems` 1, `scintilla_extra_gems` 1, `scintilla_extra_round` 3, `scintilla_extra_rounds` vuoto (Q-035 giro 9), `scintilla_guardia_g2` 0 | **[P6 confermata da Q-029]**; Q-022 (scelta di Vittorio: taratura sull'IA forte); G1 49.0% nei mirror con l'IA forte (E-022) |
| Massimo di Guardia | 2 / Risvegliato 3; +1 Alle Corde; + carte (NEU-002) | `guard_max` 2, `guard_max_awakened` 3, `guard_alle_corde_bonus` 1 | |
| Gemma d'attacco | +1 Forza | `forza_per_gemma` 1, `marea_round` 0 | Q-034 V4: nessun aumento tardo |
| Vita persa come costo | nessuna gemma in cambio | `ferita_brace` vuoto | Q-034 V1 |
| Cicatrice che para | una volta per scontro, una Cicatrice dritta paga 1 gemma di una Reazione; facoltativa | `reazione_paga` cicatrice | Q-034 V2 (7/7); `cicatrice_paga` no |
| Spezza in difesa | gratis, al posto della Reazione | `spezza_c4_costo` 0 | Q-034 F1 (7/7) chiedeva 1 gemma con un A/B; l'A/B era favorevole solo perché a 1 gemma nessuno la usava (dà ±2 come la Parata e in più si perde la Reliquia: mai migliore su 445 casi controllati dai validatori dell'app), quindi resta gratis |
| Recupero dagli Scarti | non prende carte che riprendono carte dagli Scarti | `g2_recupero` sì | Q-034 F2; già nel motore dalla 1.0 |
| Valore delle Reliquie per l'IA | non è una regola | `ia_valore_reliquia` 0.4 | Solo simulatore (Q-034) |
| Gemma di Parata | +2 difesa | `parata_per_gemma` 2 | Maera Risvegliata +3 |
| Impegno | sequenziale, a vista | `pugno` sequenziale | Deciso 8/8 |
| Opposizione | prima dell'impegno | `opposizione` prima | Deciso 8/8 |
| Raddrizzo dei personaggi | nel Ripristino del controllore | `raddrizzo` ripristino | Deciso 8/8; con "Fine": 86.6% al round 13+ |
| Scudo | vince i pareggi | `scudo` vince_pareggi | **[P7 confermata da Q-029]** |
| Saldo | 2 fresche; 3 dal round 10 | `saldo` 2, `saldo_late` 3, `saldo_late_round` 10 | |
| Alle Corde a 1 Vita | dal round 13 | `corde_one_life_round` 13 | |
| Crepuscolo | dal round 15, −2 Vite dritte | `crepuscolo_round` 15, `crepuscolo_loss` 2 | |
| Crepuscolo di round | un solo controllo nel Ripristino di G1, per entrambi i Leader | `crepuscolo_simultaneo` sì | Q-019, ratificata 8/8 |
| Spareggio del Crepuscolo | meno Vite, poi giocatore attivo (G1) | `crepuscolo_spareggio` vite_attivo | Q-019, ratificata 8/8 |
| Nessun attacco | round 1 | `no_attack_round` 1 | |
| Pesca a inizio turno | 1 carta; G1 nessuna nel round 1 | `pesca_turno` 1 | Q-035: la pesca 2 del giro 2 è stata provata e tolta nel giro 4; la pesca viene dalle carte |
| Congedo | a campo pieno, giocando un'Unità (pagata per intero) ne metti una tua negli Scarti per far posto | `congedo` sì | Q-035 giro 4: turni senza carte 8,7% → 7,8% |
| Ingresso pronto | le Unità entrano Pronte, non attaccano nel turno d'ingresso salvo Assalto | `entra_pronta` sì | Q-035 N5; cancello della scettica: si spegne per primo se le vittorie entro il round 5 superano il 5% (misurato: 0,0% con la pesca 2) |
| Fianco | un Fianco per lato, prima l'attaccante, al più +1 Forza | `fianco` sì | Q-035 N1 (7/7) |
| Attizzare | una volta per turno, 1 gemma pagata da una carta della mano; G1 non nel round 1 | `bruciare` sì, `bruciare_min_mano` 0, `attizza_per_turno` 1, `attizzare_no_g1_r1` sì | Q-035 N2 (= leva Bruciare di Q-028) |
| Passaggio unico | una carta Attizzata non torna nello stesso turno | `passaggio_unico` sì | Q-035 F3 |
| Raddrizzare per effetto | al più una volta per turno per Unità | `raddrizza_una_volta` sì | Q-035 N6 |
| Unità / Reliquie | max 5 / max 2 | `max_units` 5, `max_relics` 2 | |
| Limite di mano | 8 a fine turno | `hand_limit` 8 | |
| Limite tecnico | round 18 | `max_rounds` 18 (1.0) | Oltre: "non conclusa" |
| Durata | nessun vincolo di design dalla 1.3 | — | Prima era un obiettivo dei pilastri; la fine resta garantita dal Crepuscolo (§9.10) |
| Muro di Scudi | 1 gemma, +4 | `muro_bonus` 4 | Provvisorio |
| Grido dalla Cicatrice | 1 gemma; −3 dalla mano, −5 dalle Cicatrici | `grido_hand` 3, `grido_scars` 5 | Provvisorio |
| Rimarginare | 1 Brace, una volta per turno, senza ruotare il Leader (Rimarginare rapido) | `rim_brace` 1, `rim_ruota` no, `rim_cura` no | Q-033, confermato da Q-034 V3 (7/7); nella 1.0 e nella 1.1 era ⟳ del Leader + 1 Brace, senza limite per turno |
| Costo delle Reazioni | quello stampato, anche 0 (§14, legge 15) | `react_min_cost` 0, `reazione_da_cicatrice_costo` 0 | Q-029; P9b confermata da Q-029 (il −1 da Cicatrice non passa, §17.3) |

### 16.1 Numeri misurati (E-014, base finale: Tempra 4, impegno sequenziale)
Storia: misure del nucleo v0.2 e della 1.0, non della 1.3. Mazzi convertiti da v0.1, mirror, IA semplice, 10.000 partite salvo dove indicato. Gli obiettivi di durata della colonna di destra non sono più vincoli dalla 1.3 (§1).

| Metrica | Misura | Obiettivo (pilastri) |
|---|---|---|
| Attacchi fermati | 42.0% | 30–45% |
| Durata | mediana 8 round, media 8.38 | mediana 8–10 |
| Partite al round 13+ | 1.5% | <10% |
| Oltre il round 15 | 0.2% (E-014); con set v0.2: 5.3% → **4.6%** con Q-019 (E-019, IA semplice) | <2% |
| Vittorie prima del round 5 | 0.0% | 0 |
| G1 vince, senza compensazione | 55.7% | 48–52% |
| G1 vince, con la vecchia compensazione nei soli round 1 e 3 (2.000 partite, E-014) | 50.8% [48.7–53.0] | 48–52% |
| G1 vince nei mirror, Crepuscolo di round e +1 gemma nei round 1, 3 e 5 (E-019, set v0.2, IA semplice, 10.080 partite) | **48.9%** [47.0–50.7] (A, V02: 51.5%) | 48–52% |
| G1 vince con +1 gemma nei round 1 e 3, IA forte (Q-022, E-022, 600 mirror appaiati) | 2′ **49.4%**, mirror **49.0%**, G1 al R15 47.8%, rimonte 29.0% (IA semplice: mirror 56.1%) | 48–52% |
| Durata e rimonte con Q-019 (E-019, set v0.2, IA semplice) | mediana 10 round (invariata da A); rimonte 19.6% [18.1–21.1] (A: 20.6%) | mediana 8–10; rimonte 20–35% |
| Rimonte (senza / con compensazione) | 14.3% / 12.8% | **20–35% (fuori fascia)** |
| Rimonte negli incroci fra mazzi diversi | 6.7% | 20–35% |
| Margine IA forte (300 partite) | +28.7 (78.7% di vittorie) | ≥65% di vittorie |
| Opposizioni | 15.4% degli attacchi | — |
| Unità ferme | 41.8% dei turni | ≤35–40% (condizione di revisione) |
| Reazioni per scontro | 0.03 | ≥0.10 (condizione di revisione) |
| Impegno vuoto / pieno | attaccante 70% / 17%; difensore 59% / 22% | nessuna degenerazione oltre il 90% |
| Modificatori per scontro | massimo 5; 0 o 1 nel 91% degli scontri | leggibilità |
| Attacchi a segno sul Leader | 44.5%; 29 attacchi per partita | — |
| Fine della partita | colpo finale 99.3%, Crepuscolo 0.7% (E-014); con set v0.2 e Q-019: colpo finale 84.4%, Crepuscolo **15.6%** (E-019, IA semplice) | — |
| Vittorie per mazzo negli incroci | Arden 53.3, Maera 63.7, Thorn 10.0, Vey 72.9 | 45–55% (squilibrio dei mazzi convertiti) |

---

## 17. Novità della 1.4 e della 1.3, storia delle varianti misurate e coda

### 17.0 Novità della 1.4 (Q-035, rifondazione per le combo, 2026-12-23) — in prova
La 1.4 parte dalle regole della 1.3 e aggiunge le decisioni di Q-035 (`swarm/questioni/Q-035_rifondazione_combo/`: `esito_voto.md`, 7 votanti, maggioranza 4/7; `guida_carte.md`; giro 2 sulla pesca e sulle liste). Le carte sono il set `tcg/set/v1.4/` (`rilascio/congela_v14.sh` con le patch di `rilascio/q035/`, comprese `fix1_liste`, `fix2_carte` e `fix3_liste`). Preset `V14`.

**Novità**
1. **La pesca sta nelle carte** (§6.2): si pesca 1 a turno; 38 carte pescano quando le combini; Congedo a campo pieno (giro 4). La pesca 2 del giro 2 è stata tolta. [`pesca_turno` 1, `congedo`]
2. **Ingresso pronto** (§7.1, §7.2, §8, §12.2 Assalto): le Unità entrano Pronte ma non attaccano nel turno d'ingresso; Assalto toglie il divieto (N5). [`entra_pronta`]
3. **Fianco** (§8 C1b, §12.2): un Fianco per lato, prima l'attaccante poi il difensore, al più +1 Forza e un effetto; l'Unità ruotata non può più opporsi; senza attaccante l'attacco svanisce, senza preda va sul Leader (N1, 7/7). [`fianco`]
4. **Risonanza [tipo]** (§12.2, §8 C6 e): una volta per turno per carta, quando giochi un'altra carta di quel tipo, anche una Reazione in difesa; senza bersaglio non scatta e non si consuma (N3). Sostituisce la Scia.
5. **Attizzare** e **Cenere** (§6.3, §12.2, §3.3): una volta per turno, 1 gemma pagata mettendo negli Scarti un'altra carta dalla mano; G1 non nel round 1; passaggio unico (N2, F6, F3). [`bruciare`, `attizzare_no_g1_r1`, `passaggio_unico`]
6. **Stirpe** e **razze** (§7.1, §12.2): vale se controlli un'altra Unità della stessa razza (F1).
7. **Raddrizzare una volta** (§7.2): per effetto di carta, al più una volta per turno per Unità (N6). [`raddrizza_una_volta`]

**Tolte**
- **Scia [tipo]** (tagli T1–T5) e le prime 2 carte degli Scarti tenute sfalsate: le carte con Scia sono state riscritte in Risonanza, Cenere, Stirpe o effetto pieno.

**Rimaste contro il voto**
- **Cicatrice che para** (§9.9): il voto la tagliava (tagli T1–T5), l'A/B l'ha tenuta. Senza: Reazioni da 1,58 a 0,71 a partita, distanza dei Leader dalla fascia 45–55 da 7,0 a 17,7 (`ab_q35_pacchetto.md`).

**Misure (IA semplice)**
- Pacchetto base, pesca 1 (`ab_q35_pacchetto.md`, 900 partite per braccio): senza Ingresso pronto le vittorie entro il round 5 salgono dall'1,1% al 5,6% e le opposizioni scendono da 3,9 a 1,5 a partita (il Fianco da 1,9 a 0,6); senza Attizzare la distanza dalla fascia sale da 17,7 a 28,0; senza Fianco la durata media sale di 1,1 round e il round 13+ dal 12,4% al 27,7%.
- Pesca 2 e set del giro 2 (`ab_giro2_pesca2.md`, 1200 partite): 1,76 carte giocate per turno, 4,3% dei turni senza carte, 4,1 Fianchi, 3,2 Risonanze e 3,3 Cenere a partita, 2,0 Reazioni a partita, durata media 11,5, round 13+ 31,8%, Crepuscolo 4,0%, 0,0% di vittorie entro il round 5, G1 48,4%.
- Liste finali (`ab_liste_pesca2.md`, fix3): tutti i Leader fra 45 e 55 (distanza 0,0), G1 47,8%, 1,78 carte per turno, 2,06 Risonanze e 3,01 Cenere a partita.

**Ancora aperto**
- Compensazione di G2 da ritarare sull'IA forte dopo la rifondazione (T6, G1 fra 45 e 55).
- Metriche nuove da misurare con l'IA forte: quota di parole chiave accese (25–80%), accensioni incrociate, linee sensate per turno, vantaggio dell'IA forte sulla semplice (≥60%).
- Rinviate: Innesto (N4, A/B dopo il pacchetto base), Tattiche Lesta (N8), Reliquie custodi (F4). Bivio, Offrire e Lascito, Riarde (F5, F2, F3) sono passati come forme di carta.
- Da decidere (il testo segue il motore, che forse va corretto): un Fianco con effetti solo d'attacco ("nel tuo turno", "se attacchi") si può dichiarare in difesa se ha un bersaglio, e ruota l'Unità per niente; il simulatore sceglie da solo i bersagli di Fianco, Cenere e Risonanza (come per tutti i trigger: Forza più alta, poi costo), mentre al tavolo li sceglie il giocatore; il passaggio unico blocca ogni copia con lo stesso ID; una riga Fianco che riprende dagli Scarti si dichiara anche con gli Scarti vuoti.

### 17.0b Novità della 1.3 (Q-034, tavolo combo, 2026-12-22) — storia; la Scia è uscita nella 1.4
La 1.3 parte dalle regole della 1.1 (uguali a quelle della 1.0) e aggiunge le decisioni del tavolo Q-034 (`swarm/questioni/Q-034_tavolo_combo/`: `esito_voto.md`, 7 votanti, maggioranza 4/7; `esito_voto_2.md`, correzioni dei validatori). Le carte sono quelle del set candidato `set_fix2/`.

**Novità**
1. **Rimarginare rapido** (§10.2): resta dalla 1.2. 1 Brace, una volta per turno, senza ruotare il Leader (V3, 7/7). [`rim_ruota` no]
2. **Cicatrice che para** (§9.9): una volta per scontro una Cicatrice dritta paga 1 gemma di una Reazione; facoltativa, scegli tu quale Cicatrice; una Reazione giocata da una Cicatrice non si paga con sé stessa (V2, 7/7). [`reazione_paga` cicatrice]
3. **Spezza** e **Spezza in difesa** (§12.2): Reliquie che vanno negli Scarti per un effetto; in difesa sono gratis, prendono il posto della Reazione e non contano come "giocare una Reazione" (K1, 6/7; F1 rivista dopo la validazione: gratis). [`spezza_c4_costo` 0]
4. **Scia [tipo]** (§12.2): l'effetto vale se una delle prime 2 carte dei tuoi Scarti è di quel tipo (giro 9: prima solo la cima); nessuna carta ha Scia del suo tipo (K2, 6/7).
5. **Regole degli Scarti** (§3.3): Reazioni e Reliquie spezzate negli Scarti dopo il loro effetto; ordine a tua scelta per le carte che arrivano insieme; un recupero non prende carte che recuperano (F2, 7/7). [`g2_recupero` sì]
6. **Verbi delle Reazioni** (§12.4): Rimanda, Richiama, Attingi, Rialza, Stritola, Para, Sigilla; numero al più 2N (C1, 7/7; F3, 7/7).
7. **Esumare**, **Stritola una Reliquia**, **Sigilla** e Tattiche **"Scegli uno"**, con il divieto di giocarle a vuoto (§12.5) (F8, 7/7; F9, 6/7; F10, 6/7). [op `reanimate`, `defeat_relic`, `seal`, `play.modes`]
8. **Durata** (§1): non è più un vincolo di design.

**Tolte rispetto alla 1.2 (Q-033)**
- **Il sangue paga** (`ferita_brace` costo: perdere Vita come costo dava 1 Brace): tolta (V1, 7/7). Il §9.4 torna al testo della 1.0.
- **Cicatrice che paga** (`cicatrice_paga`: una volta per turno una Cicatrice dritta pagava 1 gemma di un'Unità, una Reliquia o una Tattica): sostituita dalla Cicatrice che para, che vale solo per le Reazioni (V2, 7/7).
- **Marea** (`marea_round` 8: dal round 8 ogni gemma d'attacco dava +2): tolta (V4, 7/7, registrata).

**Ancora aperto prima del freeze**
- Compensazione del primo giocatore (§11): A/B del giro 3 fra G2 +1 carta e G2 +1 Guardia alla fine del round 1 (F11).
- Spezza in difesa: A/B fatto, resta gratis (a 1 gemma non conveniva mai). Da fare: A/B su Esumare (ingegnere: "valore gratis"; competitiva: 1 copia per mazzo).
- Condizioni del tavolo: Scia e Spezza davvero usate (soglia del 20%), con almeno 4 carte per colore che le accendono; Crepuscolo con l'IA forte non oltre il 15%; soglie d'allarme della scettica (un Leader fuori 42–58, G1 oltre 55%, Reazioni oltre 2.2 a partita, mediana oltre 12 round).
- Rinviate: Eco (K3, non passa), "la ferita sceglie" (Sfregio), Seppellire, Lascito; Velo solo al playtest umano.
- Preset `V13` e set `tcg/set/v1.3/` creati il 2026-12-22 (bozza: si rigenerano con `rilascio/congela_v13.sh`).

### Storia della 1.0 e coda per la 1.1

Nella 1.0 non c'è nessuna regola in prova. I §17.1–§17.4 sono la storia delle varianti chiuse; le code dei §17.5–§17.8 non bloccano la 1.0 e sono il punto di partenza della 1.1, insieme alla lista "dopo la 1.0" di `tcg/roadmap_v1.md` (prima voce: Maera, 57.8 [54.7–60.8] nella misura finale del ciclo 05, dentro la deroga 42–58 della 1.0 ma fuori dalla fascia 45–55).

Le regole qui sotto sono nel testo e sono tutte confermate (Q-029): nessuna resta in prova. Le varianti si sono misurate **una alla volta**, contro la base vigente, con seed appaiati; le nuove si misurano allo stesso modo.

### 17.1 P6 — Compensazione di G1: CONFERMATA (Q-029, 8/8) **[G2 +1 gemma nei round 1 e 3]**
- **Q-019 (2026-10-12):** il default passa da {1,3} a {1,3,5} insieme al Crepuscolo di round; P6 resta **[aperto]**. Tarato solo con l'IA semplice (E-019: G1 nei mirror 48.9 [47.0–50.7]); con la forte v2 va rimisurato (R-3, condizione di revisione 2 di Q-019).
- **Q-022 (2026-10-18):** rimisurata con l'IA forte (E-022, 600 mirror appaiati, seed 22), la gemma del round 5 lascia G1 sotto la fascia (mirror 43.2). Lo swarm (8/8) ha mandato la scelta dell'IA di riferimento a Vittorio, che ha scelto la forte (opzione B): il default torna a {1,3} **[aperto: P6; ritarata da Q-022 sull'IA forte]**. Con {1,3} e IA forte: 2′ 49.4, mirror 49.0, G1 al R15 47.8, rimonte 29.0. Con l'IA semplice: mirror 56.1, oltre la guardia di 55, costo accettato da Vittorio come scelta di scopo. Lo spareggio `vite_attivo` resta invariato (§11). P6 resta [aperto] per la condizione 2 di Q-022 (rimisura con l'IA forte dopo il ciclo carte 02). Preset del simulatore `V026`.
- **Voti:** {1,3}: 2; {1,2}: 2; {1,4}: 1; Scintilla 1: 1; 2 gemme di Guardia: 1; non assegnabile: 1. Default per spareggio sulla fascia dei pilastri 48–52.
- **Bracci:** `scintilla_extra_round` ∈ {2, 3, 4}, più la Guardia di Ar (`scintilla_guardia_g2` 2).
- **Misura:** 10.000 partite appaiate per braccio sulla base finale.
- **Metrica:** G1 in 48–52 (con IC); a pari, rimonte più alte; vincolo: vittorie prima del round 6 < 1%.
- **Esito (Q-029, regola a tre esiti votata 8/8; E-032, 2026-11-03):** G1 50.0 [48.2–51.8] su 3000 partite con l'IA forte (00_B0c05, tutti i 15 incroci, semi 3400), IC tutto dentro 48–52; vittorie prima del round 6 0.30%; rimonte G1 29.6, G2 25.2. **Il default è confermato**; i bracci `scintilla_extra_round` e `scintilla_guardia_g2` non servono. Dati: `dati/E-032/P6_posti.md`.
- **Da sapere:** tutte le compensazioni in gemme abbassano le rimonte (da 14.3 a 9.8–12.8); fa eccezione la Guardia (15.1).

### 17.2 P7 — Scudo: CONFERMATA (Q-029, 8/8) **[vince i pareggi]**
- **Voti:** vince i pareggi 5; si oppone senza ruotarsi 3.
- **Bracci:** `scudo` = `vince_pareggi` contro `oppone_senza_ruotarsi`, su mazzi del set con almeno 5 Scudo (con i mazzi convertiti l'A/B non distingue nulla).
- **Metrica:** partite al round 13+ nei matchup con ≥ 5 Scudo: ≤ 12% (Ar) / < 5% (Cr); opposizioni nella fascia 15–35%; mazzi Blu 45–55%. Compromesso di Cr: "senza ruotarsi" solo se resta su ≤ 1 Unità per colore.
- **Esito (Q-029, regola di cambio votata 8/8; E-032, 2026-11-12):** due bracci contro "vince i pareggi" con l'IA forte, 12 incroci con un mazzo da ≥ 5 Scudo a 200 partite (semi 3400), più la lista di rottura di LDR-05. `oppone_senza_ruotarsi` non passa: le distanze dalla fascia 45–55 di L2, L4 e L5 salgono da 10.6 a 15.3, Maera perde 3.6 punti, Δ01+Δ05 +1.9. Il terzo braccio di Q-025, `vince_pareggi_se_pronta` (lo Scudo vince i pareggi solo se l'Unità è Pronta), non passa: Δ05 −0.4 (serviva ≤ −3), distanze 15.8, Maera −5.1, Δ01+Δ05 +4.1. **Il default è confermato** e P7 esce dalle regole in prova; Q-025 si chiude senza cambio del nucleo. Dati: `dati/E-032/P7-*`; esito in `swarm/questioni/Q-029_regole_in_prova/esito_P7.md`.

### 17.3 P9b — Costo delle Reazioni in gemme di Guardia: CONFERMATA (Q-029, 8/8) **[regola C4 (a), le Reazioni si pagano con le gemme impegnate]**
- **Voti:** va bene 3; non va bene 4; astenuto 1. Nessuna alternativa di nucleo con più di un voto.
- **Prima la diagnostica:** Reazioni disponibili contro giocate; mazzo di prova con 9 Reazioni.
- **Poi, se il problema è il costo:** variante di Ne, `reazione_da_cicatrice_costo` −1 (minimo 0) per le Reazioni giocate da Cicatrici dritte.
- **Metrica:** ≥ 0.10 Reazioni per scontro sui mazzi del set; rimonte in salita.
- **Esito (Q-029, regola votata 8/8; E-032, 2026-11-15):** `reazione_da_cicatrice_costo` −1 sulle liste del braccio A di E-031 (9 incroci, 100 partite, semi 3400, confronto appaiato): le Reazioni per scontro difeso salgono (da +0.012 a +0.059 per Leader) e Maera resta a 54.2, ma le partite al round 13+ salgono di 6.9 punti (64.8% contro 57.9%, limite +2). **Il −1 non entra; C4 (a) è confermata.** Dati: `dati/E-032/P9b/`; esito in `swarm/questioni/Q-029_regole_in_prova/esito_P9b.md`.

### 17.4 P8 — Cicatrici fresche: CHIUSA (Q-029, 8/8)
- **Buco latente** (trovato da Bl e Cr): un Leader Alle Corde senza fresche che perdesse Vita nel turno avversario riceverebbe una fresca e diventerebbe immune al colpo finale per il resto del turno.
- **Esito:** il buco resta chiuso dalle leggi di design 12 e 13 del §14, rese permanenti e controllate da `valida`; la correzione di nucleo di Cr non serve.
- **Condizione di revisione:** più di 1 errore di stato a partita sulle fresche nel playtest fisico → segnalino del Saldo.

### 17.5 Coda dei test, nell'ordine chiesto dai votanti
1. Mazzi bicolori 20/20 contro 32/8 (Po), insieme ai mazzi convertiti riequilibrati (Thorn al 10% falsa la misura).
2. ~~Diagnostica "Reazioni disponibili contro giocate" (P9b).~~ Fatto in R-027 (tabella P9b del report) ed E-032: P9b confermata, vedi §17.3.
3. ~~G1 con 10.000 partite appaiate (P6), con il vincolo "vittorie prima del round 6 < 1%".~~ Fatto in E-032 (Q-029): P6 confermata, vedi §17.1.
4. Metrica nuova nel motore: **quota di scontri decisi prima dell'impegno** (l'attaccante non arriva alla soglia oppure la garantisce). Allarme sopra il 60%.
5. Rimonte ≥ 20% e archetipi 45–55% negli incroci, misurati insieme.
6. Varianti legate alla condizione "rimonte ≥ 20%": ~~`reazione_da_cicatrice_costo` −1~~ (misurata in P9b, non passa: §17.3) e Guardia Alle Corde +2 (Ne).

### 17.6 Condizioni di revisione (primo ciclo del set, mazzi veri, anche incroci)
1. **Rimonte ≥ 20%.** Leve se restano sotto, da misurare una alla volta (ordine non votato): il difensore impegna per primo, a vista (Po; si misura subito se le rimonte restano sotto il 20%); Guardia Alle Corde +2 (Ne); Tempra 4 sul Base e 5 sul Risvegliato (Cr, innesco: rimonte < 12% dopo la compensazione).
2. **Mediana ≥ 8** e 0 vittorie prima del round 5; guardare anche i round 5–6. Se la mediana scende sotto 8: T5 + Parata +1 + Guardia max 1 (An); T5 + Guardia max 1 (Po).
3. **Scontri decisi prima dell'impegno < 60%** (Bl).
4. **Unità ferme ≤ 35–40%** (Ve): prima Caccia e Assalto nel thread carte, poi si riapre il raddrizzo.
5. **Reazioni per scontro ≥ 0.10.**
6. **G1 in 48–52** con 10.000 partite.
7. **Scudo**: round 13+ nei matchup con ≥ 5 Scudo.
8. **Playtest fisico**: tempo per turno; errori di stato ≤ 1 a partita (altrimenti segnalino del Saldo).
9. **Archetipi 45–55%** negli incroci.

### 17.7 Altri punti in coda
- Impegno coperto: si riapre solo con un S2 su ≥ 300 (An) o ≥ 500 (Ro) partite per braccio che rovesci il segno.
- Posto di Guardia extra con la Vita vuota (Ne).
- Tempi delle fresche "solo nel turno avversario" (Ar, Cr).
- Incassa sì/no (Po, Bl).
- Bersaglio scelto dall'attaccante e "preda" (Ve; serve prima Caccia dal thread carte).
- ~~Nome e valori di "se hai impegnato almeno N gemme"~~: deciso in Q-014 e Q-015, **Impeto N: +X** (§12.2).

### 17.8 Moduli futuri
I moduli di v0.1 §17 (campo di battaglia, zone contese, round condiviso, Fulcro) restano fuori dal nucleo e non sono stati toccati da Q-013. Quelli che citano Esposto o l'Esposizione vanno riscritti prima di un test.

---

## 18. Cosa è sparito rispetto a v0.1

- **Fornace** come contatore, e il **numero di turno** di ogni giocatore: c'è un solo round sul tracciato.
- **Infondere** e i **contatori d'infusione**.
- **Esposto** e la regola "Unità Esposta = bersaglio legale".
- **Intercetto** e "quando intercetta".
- La **finestra di reazione** e il **limite di reazioni** per turno.
- **Ultimo respiro**, sostituito da **+1 Guardia Alle Corde**.
- L'**istantanea Alle Corde** e il **contatore del Saldo**: entrambi si leggono dalle Cicatrici fresche.
- Il **segnalino Scintilla**.
- "Ha già attaccato in questo turno" ed "entrata in questo turno": li sostituisce lo stato Ruotato. (Il "1 volta per turno" del Rimarginare, sparito in v0.2, è tornato con Rimarginare rapido, §10.2.)
- I bonus **"fino a fine turno"** nel nucleo.
- Mai entrati nel nucleo: **Incassa** e l'**impegno coperto** (pugno simultaneo).

---

## Registro modifiche

| Versione | Data | Modifiche |
|---|---|---|
| v0.1 | 2026-10-07 | Prima stesura consolidata e ratificata (vedi `regolamento_v0.1.md`). |
| v0.2 | 2026-10-08 | Nucleo v0.2 da Q-013 (8 APPROVO su 8), specifica della sezione A dell'esito. Tempra 4; gemme e tracciato del round; Pronto/Ruotato; combattimento C1–C6 con impegno sequenziale e opposizione prima dell'impegno; raddrizzo nel Ripristino; Cicatrici fresche e Saldo senza contatori; +1 Guardia Alle Corde; Reazioni dei Leader statiche. Default aperti: P6 (G2 +1 gemma nei round 1 e 3), P7 (Scudo vince i pareggi), P9b (costo delle Reazioni). Regola C4 (a) scritta nella forma "una Reazione si gioca solo se le gemme impegnate ne pagano il costo" (esiti invariati). |
| v0.2.1 | 2026-10-08 | Chiarimenti per il set (R-007), nessuna regola del nucleo nuova. Stanca solo nel tuo turno, anche nei trigger (Q-016; tolta la riga del §6.3). Impegno e Parata del difensore: le condizioni sulle gemme del difensore contano solo la Parata (C4 b, Q-015 S-2). Trigger di C6 (e) anche nella sconfitta reciproca, con esempio Rinnovo/BLU-025 (§7.5, Q-015 S-9). Limite di copie per ID (§2.3). Massimo di Guardia: "+1 per Lanterna" → aumenti stampati sulle carte (§5.3). Costi ⟳ con la Brace (§5.2). Testi di Impeto, Caccia, Bracconiere, Rinnovo da Q-014/Q-015 (§12). Glossario: Bonus al bersaglio, Caccia, Difendi, Forza attuale, Impeto. |
| v0.2.2 | 2026-10-08 | Refusi da R-009: Rimarginare "⟳, 1 Brace" (§6.3, §10.2, glossario, §16); richiamo di Impeto "contando solo le gemme di Parata"; Maera del §13 con "gemma di Parata"; nota al §13 che le carte d'esempio sono quelle del simulatore del nucleo, non il set. |
| v0.2.3 | 2026-10-08 | Testi di Q-018 (livello 1, R-011 §4): richiami di Impeto e Caccia (§12.2, glossario); al §7.2 "Essere Ruotata non rende bersaglio di un attacco e non protegge dalla Caccia". Nessuna regola nuova. |
| v0.2.4 | 2026-10-12 | Q-019 (livello 3, ratificata 8/8): Crepuscolo di round, un solo controllo nel Ripristino di G1 per entrambi i Leader, spareggio meno Vite poi giocatore attivo (G1); compensazione di G2 nei round 1, 3 e 5. Preset del simulatore V024. |
| v0.2.5 | 2026-10-13 | R-014 (esito di Q-020, 8/8): nuovo §10.4 sulle abilità "quando il tuo Leader attacca" (trigger in C1, prima dell'opposizione; controllo del pilastro 9); Base di Thorn (LDR-04) "Quando il tuo Leader attacca, Stanca un'Unità avversaria Pronta con costo ≤3" al posto di "⟳, 1 Brace: …" (nota del §13, glossario). Nessuna regola del nucleo cambia. |
| v0.2.6 | 2026-10-18 | Q-022 (livello 3, ratificata 8/8; P6 scelta da Vittorio: opzione B, taratura sull'IA forte): compensazione di G2 nei soli round 1 e 3 (§2, §6, §11, §16, §17.1); al §11 la dichiarazione che a Vite pari allo spareggio perde G1 come parte del vantaggio di posto; spareggio `vite_attivo` invariato. Preset del simulatore V026. |
| v0.2.6 (testo) | 2026-10-22 | Solo testo, nessuna regola cambiata: §10.1 chiude il rimando a Q-017; §12.3 Esposto "salvo Caccia"; Scudo "quando è il bersaglio" in §12.2, §12.3 e glossario, come già nel motore e nei testi del set. |
| v0.2.7 | 2026-10-26 | Q-026 (V1 e V2 8/8, vincoli di Vittorio): §2.3 con 2 copie per nome (le gemelle contano insieme), Leggendarie in 1 copia, carta multicolore con tutti i suoi colori nel Leader, rarità Comune/Rara/Epica/Leggendaria; costo aggiuntivo "Stanca una tua Unità Pronta", anche in alternativa a un costo in Vita (M1). Glossario: Costo aggiuntivo, Gemelle, Leggendaria, Rarità, Stanca. Il gioco non cambia: preset V027 = V026 più la costruzione. |
| v0.2.8 | 2026-11-03 | Q-029 (P8 e Reazioni a costo 0, 8/8): al §14 le leggi di design 12–15 (Vita solo nel tuo turno, pesca fuori dal tuo turno con "se il tuo mazzo non è vuoto", ⟳ solo nel tuo turno, Reazioni a costo 0 con condizione di gioco e senza effetti dopo lo scontro), controllate da `valida`; tolta la regola proposta "ogni Reazione costa almeno 1"; §8 C4 (a) con la condizione di gioco; §17.4 P8 chiusa; §16 con il costo delle Reazioni. Nessuna regola di partita cambiata. |
| v0.2.9 | 2026-11-03 | Q-029, P6 confermata (regola a tre esiti, 8/8; E-032: G1 50.0 [48.2–51.8] con l'IA forte): "G2 +1 gemma nei round 1 e 3" non è più aperta (§2, §6, §11, §16, §17.1, §17.5). Nessuna regola di partita cambiata. |
| v0.2.10 | 2026-11-12 | Q-029, P7 confermata (regola di cambio, 8/8; E-032: nessuno dei bracci `oppone_senza_ruotarsi` e `vince_pareggi_se_pronta` passa): "lo Scudo vince i pareggi" non è più aperta (§1, C5, §12.2, §12.3, §15, §16, §17.2); Q-025 chiusa senza cambio del nucleo. Fra le regole in prova resta solo P9b. Nessuna regola di partita cambiata. |
| v0.2.11 | 2026-11-15 | Q-029, P9b confermata (regola votata 8/8; E-032: con `reazione_da_cicatrice_costo` −1 il round 13+ sale di 6.9 punti, oltre il limite di +2): C4 (a) resta, il −1 da Cicatrice non entra (§16, §17.3, §17.5). Con questo nessuna regola è più in prova (convenzioni, §17). Pulizia della roadmap 1.0: l'intestazione non dice più "pilastri 2–3–4–6 in revisione", perché sono già riscritti; Q-001…Q-011 chiuse come superate dal nucleo v0.2. Nessuna regola di partita cambiata. |
| v0.2.12 | 2026-11-17 | Q-028 e Q-031 (ciclo 05, voto finale 8/8, voci F1 e F2): **Tempra 3 dal round 10** per entrambi i Leader, su tutti e due i lati (§1, §2.2, §9.8, §10.1, §13, glossario, §16) [`tempra_tardo` 10]; **la Vita iniziale è scritta sul Leader**: 5, salvo Salgemma (LDR-05) 4 e Sanguinella (LDR-06) 6 (§2.2, §4, §16), con i campi `life`, `tempra` e `tempra_fissa` del Leader (R-032). Preset del simulatore `V0212` (V027 più `tempra_tardo` 10), default del runner. E-038 (15 incroci, IA forte, 200 partite): tutti i Leader fra 42 e 58, round 13+ 43.8%, Crepuscolo 13.1%. |
| **1.0** | 2026-11-18 | Freeze della 1.0 (roadmap 1.0, regola di arresto approvata da Vittorio il 2026-11-16; ciclo 05 chiuso con tutti i Leader fra 42 e 58). Nessuna regola di partita cambia rispetto a v0.2.12: file rinominato in `regolamento_v1.0.md`, preset `V10` (= `V0212`), §17 come storia e coda per la 1.1, nel §9.8 il Risveglio scritto anche per le Vite iniziali 4 e 6 (il motore usa già Vita ≤ 2); nel §9.10 la fine garantita con 6 Vite (round 18) e il limite tecnico del simulatore portato a 18 round. |
| 1.1 | 2026-12-22 | Solo carte (Q-032 R1 + C1, `tcg/set/v1.1/`), regole della 1.0 invariate (preset V11). |
| **1.2** | 2026-12-22 | Q-033: quattro regole nuove (storia nel §17.0b; nella 1.3 resta solo Rimarginare rapido). Carte della 1.1; preset V12; `tcg/set/v1.2/`. IA forte: round 13+ 49.7 → 33.7%, Crepuscolo 22.7 → 11.3%. |
| **1.3 (bozza)** | 2026-12-22 | Q-034, non congelata: regole della 1.1 più Rimarginare rapido (§6.3, §10.2), Cicatrice che para (§8 C4, §9.9), Spezza e Spezza in difesa (§6.3, §7.1, §8 C4, §12.2), Scia (§12.2), regole degli Scarti (§3.3), verbi delle Reazioni (§12.4), Esumare, Sigilla, Stritola una Reliquia e Tattiche "Scegli uno" (§12.5); tolte le altre tre regole della 1.2 (§5.2, §8, §9.4, §9.9, §16); durata non più vincolo (§1); §11 compensazione invariata (tarata sull'IA forte); glossario, §16 e §17.0. Preset `V13`, set `tcg/set/v1.3/`. |
| **1.4 (bozza)** | 2026-12-23 | Q-035, in prova: regole della 1.3 più pesca dalle carte e Congedo (§6.2, §7.1, §9.6), Ingresso pronto (§6.3, §7.1, §7.2, §8, §12.2), Fianco (§8 C1b, §12.2), Risonanza (§12.2, §8 C6 e), Attizzare e Cenere con il passaggio unico (§3.3, §6.3, §12.2), Stirpe e razze (§7.1, §12.2), Raddrizzare una volta (§7.2); tolta la Scia (§3.3, §12.2, §12.5, glossario); resta la Cicatrice che para (§9.9); §5.2, §6.1 e §16 scrivono anche la gemma di G2 nei round dispari dal 7; riquadro, §1, §11, §14, glossario, §16 e §17.0. Preset `V14`, set `tcg/set/v1.4/`. |
