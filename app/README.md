# CICATRICI online

Il gioco nel browser, su computer e telefono, contro il computer o con un amico. Nessun account.

- **Contro il computer** e **Sfida un amico**: ognuno usa un mazzo iniziale o uno dei mazzi salvati. L'IA è quella semplice del simulatore e usa i 6 mazzi iniziali.
- **Arena**: si sceglie il Leader fra 3 a caso, poi 40 volte una carta fra 3, dei colori del Leader o Neutrali e mai oltre il limite di copie (pesi delle rarità in `DRAFT_RARITA`).
- **I miei mazzi**: quanti se ne vogliono, salvati nel browser (`localStorage`), con codice da copiare e incollare. **Collezione**: tutte le carte, con filtri.
- Un amico entra col collegamento d'invito o col codice della stanza. L'app si può installare sul telefono (`cicatrici.webmanifest`).

## Com'è fatto il client (`app/static`, JavaScript senza build)

| File | Cosa contiene |
|---|---|
| `js/base.js` | chiamate al server, preferenze, disegno di carte e Leader, fondali per razza |
| `js/effetti.js` | suoni sintetizzati e animazioni; `ritmo()` tiene conto di velocità scelta, «Salta» e movimento ridotto |
| `js/guida.js` | partita guidata: mostra le lezioni e illumina la mossa del copione |
| `js/regole.js` | pannello delle regole con ricerca, le 8 idee, definizioni dei termini |
| `js/tavolo.js` | la partita: fotogrammi, disegno del tavolo, scelte, trascinamento, fine partita |
| `js/schermate.js` | menu, mazzi, editor, collezione, stanze, Arena, impostazioni, crediti |
| `js/lingua.js` | italiano o inglese: in inglese traduce quello che il client mostra (vedi «Lingue») |
| `js/avvio.js` | avvio e interrogazione periodica del server |
| `stile.css` | colori, carte, tavolo; il telefono sta in fondo |

**Fotogrammi**: il server conserva la vista di ogni passo della partita (anche tutti quelli dell'IA). Il client manda in `visto` l'ultimo numero ricevuto, riceve in `fotogrammi` i successivi con i loro `eventi`, li mostra uno alla volta e solo alla fine riapre le scelte.

**Computer**: `avversario.py` usa gli agenti di `sim/v02` e toglie gli attacchi che non possono dare niente. Due livelli: normale (agente semplice) e difficile (agente forte, al massimo 2 secondi di calcolo per turno).

**Combo e sinergie**: `legami.py` ricava dai dati di ogni carta che cosa cerca e che cosa offre; `static/js/legami.js` incrocia le due liste (carte illuminate, fili sul tavolo, conteggi nel mazzo e nell'Arena). Una meccanica nuova si aggiunge con una riga in `_cerca` o `_offre`.

**Illustrazioni**: `app/dati/illustrazioni.json` dice quale figura di [game-icons.net](https://game-icons.net) (CC BY 3.0, citata nei Crediti) va a ogni carta, per ID (un cambio di nome non la tocca), e a ogni Leader. Dopo una modifica: `tools/arte/genera_arte.py`, che riscrive `static/arte.json`. Una carta nuova senza figura usa quella della sua razza o del suo tipo.

## Avvio in locale

```bash
pip install -r requirements-app.txt      # solo numpy, per l'IA
python -m app.server                     # http://localhost:8000
python tests/test_app.py                 # controlli
```

## Da dove prende regole e carte

L'app non contiene regole: usa il motore `sim/v02` come libreria. **Fonte unica**: `app/dati/versione.json` dice quale versione del gioco serve (oggi la 1.5 sperimentale, etichetta «anteprima playtest 1.5», preset `V15`) e da quale cartella viene (`tcg/set/v1.5`).

| Cosa | Da dove |
|---|---|
| Carte, Leader, mazzi del set, nomi | i file nominati in `versione.json` (`app/dati/*_v1.5.json`; quelli della 1.4 restano accanto per tornare indietro), copie byte per byte della cartella congelata. `tests/test_app.py` controlla le impronte (`app/dati/SHA256SUMS`) e, se la cartella condivisa è raggiungibile, che coincidano con quelle del freeze |
| Regole | il preset di `versione.json` (`V15`) |
| Titoli e descrizioni dei mazzi | `app/dati/mazzi_presentazione.json`: solo testo per i giocatori (titolo, difficoltà, due righe, consiglio; mazzi iniziali e mazzi sfida), le liste non cambiano |
| Costruzione | `sim/v02/decks.problems` con `decks.limits(regole)`: 40 carte, max 2 copie per nome, 1 per le Leggendarie, colori del Leader o Neutrali |

Per prove locali le variabili `CICATRICI_SET`, `CICATRICI_NOMI`, `CICATRICI_MAZZI` e `CICATRICI_REGOLE` sostituiscono i file della versione.

**Cambiare versione** (per esempio alla 1.1): aggiorna `versione.json`, aggiorna il preset in testa a `docs/manuale/manuale.md` e rilancia `tools/manuale/build.py`, poi lancia `app/aggiorna_dati.sh` (copia i file e le impronte dalla cartella congelata e il regolamento illustrato in `app/static/regolamento.html`), poi `python tests/test_app.py`, commit e nuovo deploy. I file di `app/dati` non si correggono mai a mano.

## Regole dentro l'app

- `static/regole.json` è generato da `tools/manuale/build.py`: capitoli e glossario dal manuale (`docs/manuale/manuale.md`), le 8 idee e i suggerimenti di partita da `docs/manuale/app.json`, tutti con i numeri del preset. **Se cambiano regole o preset basta rilanciarlo**; non si corregge a mano e un test controlla che il preset sia quello di `versione.json`.
- `static/regole_en.json` e `static/regolamento_en.html` sono la versione inglese, generata dallo stesso script da `docs/manuale/en/`.
- `static/regolamento.html` (manuale su una pagina) e `static/cicatrici_print_and_play.pdf` (`tools/stampa/genera_pnp.py`) si aprono dai Crediti.

## Lingue

L'app è in italiano e in inglese (Impostazioni, menu iniziale o `?lingua=en`; di base la lingua del browser). Server e dati parlano italiano; in inglese `js/lingua.js` sostituisce carte e Leader con `static/lingua/en_carte.json` (solo se il testo italiano è ancora quello tradotto), usa `static/regole_en.json` per regole e lezioni e traduce ogni altra scritta con `static/lingua/en.json`. Una carta o una regola cambiata senza inglese aggiornato fa fallire `tests/test_lingua.py`. Come si aggiorna: `docs/lingua/LEGGIMI.md`.

## Diario delle partite (playtest)

`app/diario.py` registra un evento JSON per riga: partita **iniziata**, **conclusa** (vincitore, motivo, round, durata, se contro l'IA), **abbandonata** (uscita o stanza scaduta) e il **questionario** di fine partita (hai capito / quanto ti sei divertito / rigiocheresti, più un commento). Il questionario compare a fine partita, una volta per giocatore, e si può saltare.

- File: `CICATRICI_DIARIO` (default `app/diario/partite.jsonl`, fuori da git). Ogni evento finisce anche nei log del servizio con il prefisso `DIARIO `: su Render il disco non sopravvive ai riavvii, i log sì.
- Lettura: `GET /api/diario?chiave=…` dà eventi e riepilogo solo se il server ha `CICATRICI_DIARIO_CHIAVE` e la chiave coincide; senza la variabile è spenta.

## Pubblicare

Serve un servizio che esegua un container. Il repo ha `Dockerfile` e `render.yaml`:
- **Render**: New → Blueprint → il repo `TCG_test`. Il piano gratuito si addormenta senza visite e le stanze aperte si perdono.
- **Qualsiasi host Docker**: `docker build -t cicatrici . && docker run -p 8000:8000 cicatrici`.

## Note e limiti

- Le stanze vivono in memoria: si perdono al riavvio, scadono dopo 6 ore senza visite.
- Mulligan (§4.4) e bersagli dei trigger li scelgono i giocatori; per l'IA restano le scelte del simulatore.
  Il motore non ha punti di decisione per questi due casi, quindi l'app li aggiunge da fuori: il mulligan
  rigioca setup() con lo stesso seme applicando le scelte, e un'azione che innesca un trigger con più
  bersagli si prova su un clone finché ogni scelta è nota, poi si esegue sulla partita vera.
- Un colpo a segno sul Leader non toglie Vite quando il Saldo è pieno (§9.3) o quando il Leader è a 0 Vite con
  una Cicatrice fresca (§9.2, §9.5). Il motore lo tace; l'app aggiunge al registro una riga che dice perché
  e accanto a ogni Leader scrive lo stato (Saldo, Alle Corde, protezione della Cicatrice fresca).
- **Torna indietro**: si annulla la propria ultima scelta (anche più volte di fila) finché l'avversario umano non
  ha scelto nulla e non si è scoperta nessuna carta nascosta (pescate, Vite girate, carte dalla mano avversaria).
  È un aiuto da playtest, non una regola del gioco.
- **Modificatori dal vivo**: ogni Unità mostra i bonus alla Forza e da dove vengono (passandoci sopra), più i
  bonus da scontro già attivi (Furia); durante uno scontro Attacco e Difesa sono scomposti in base, gemme,
  Parata, Reazione e abilità.
- **Nuove meccaniche di R-026 (Q-027)**: ogni modo di pagare un costo (perdi Vita, Stanca o sacrifica una tua
  Unità) è una voce a parte nel menu della carta; quando un effetto fa riprendere una carta dagli Scarti e più
  carte vanno bene, il giocatore la sceglie (stesso meccanismo dei bersagli dei trigger, con i filtri del
  motore); le Reazioni a costo 0 e il loro `play_if` sono mostrati come li conta il motore; Unità che tornano
  in mano, sacrifici e carte riprese hanno un'animazione. Le pile degli Scarti si aprono con un clic.
- **Parole chiave**: sulle carte resta solo la parola chiave in grassetto; la spiegazione in corsivo del set
  (`*(…)*`) si legge accanto alla carta passandoci sopra col cursore, o tenendola premuta sul telefono.
- Il client interroga il server ogni secondo, niente websocket.

## Partita guidata

È una partita vera del motore (modalità `guidata`) con mani, Vite e mosse di entrambi scritte in `dati/guida.json` (`copione`, con la sintassi nella nota del file): ogni situazione capita per forza e il server accetta solo la mossa prevista, finché il giocatore non sceglie «Gioca senza guida». L'ultima riga del copione è `libero`: nell'ultimo turno chi impara fa quello che vuole, fra le mosse che gli lasciano la vittoria. I testi stanno in `docs/manuale/app.json` (`lezioni`, `promemoria`): numeri e definizioni vengono dal preset e dal glossario, quindi basta rilanciare `tools/manuale/build.py`. Se una regola o una carta rende impossibile una mossa, `tests/test_app.py` si ferma e dice quale riga del copione riscrivere.

## Ripresa dopo un riavvio

Le stanze sono in memoria, ma ogni client conserva una busta cifrata con mazzi, seme e mosse (`salvataggio.py`): se il server riparte, la restituisce e la partita viene rigiocata fino a quel punto. La chiave è `CICATRICI_CHIAVE` o, se manca, `CICATRICI_DIARIO_CHIAVE`; senza nessuna delle due (il server lo ricorda all'avvio) contro il computer se ne usa una fissa scritta nel codice, così la partita riprende lo stesso, mentre fra due persone se ne usa una a caso per ogni avvio: nessuno può aprire la busta e leggere le carte dell'altro, ma dopo un riavvio quella partita non riprende. Su Render la chiave la crea `render.yaml`. In due, ognuno restituisce la sua busta una volta e vale quella più avanti. Se nel frattempo sono cambiate regole o carte e le mosse non tornano più, il giocatore viene avvisato.
