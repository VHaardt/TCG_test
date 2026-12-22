# CICATRICI online (POC)

App web minimale per giocare a CICATRICI fra amici e testare il gioco. Carte solo testo (nome, attributi, testo), nessun account, nessuna immagine.

- **Costruito**: ognuno sceglie un Leader e costruisce il suo mazzo (o parte da un mazzo di riferimento), poi si gioca.
- **Mazzi pronti**: ognuno sceglie uno dei mazzi di riferimento del set (già legali) e si gioca subito.
- **Draft (Arena)**: si sceglie il Leader fra 3 a caso, poi 40 volte una carta fra 3. Le carte offerte sono solo dei colori del Leader o Neutrali e mai oltre il limite di copie delle regole; le 3 carte di ogni scelta hanno la stessa rarità (pesi in `DRAFT_RARITA`, solo per le rarità che il set usa).
- **Avversario**: un amico, che entra col codice della stanza o col link d'invito, oppure l'IA semplice del simulatore.

## Avvio in locale

```bash
pip install -r requirements-app.txt      # solo numpy, per l'IA
python -m app.server                     # http://localhost:8000
python tests/test_app.py                 # controlli
```

## Da dove prende regole e carte

L'app non contiene regole: usa il motore `sim/v02` come libreria. **Fonte unica**: `app/dati/versione.json` dice quale versione del gioco serve (oggi la 1.0, etichetta «anteprima playtest 1.0», preset `V10`) e da quale cartella congelata viene (`tcg/set/v1.0`).

| Cosa | Da dove |
|---|---|
| Carte, Leader, mazzi del set, nomi | i file nominati in `versione.json` (`app/dati/*_v1.0.json`), copie byte per byte della cartella congelata. `tests/test_app.py` controlla le impronte (`app/dati/SHA256SUMS`) e, se la cartella condivisa è raggiungibile, che coincidano con quelle del freeze |
| Regole | il preset di `versione.json` (`V10`) |
| Titoli e descrizioni dei mazzi | `app/dati/mazzi_presentazione.json`: solo testo per i giocatori (titolo, difficoltà, due righe, consiglio; mazzi iniziali e mazzi sfida), le liste non cambiano |
| Costruzione | `sim/v02/decks.problems` con `decks.limits(regole)`: 40 carte, max 2 copie per nome, 1 per le Leggendarie, colori del Leader o Neutrali |

Per prove locali le variabili `CICATRICI_SET`, `CICATRICI_NOMI`, `CICATRICI_MAZZI` e `CICATRICI_REGOLE` sostituiscono i file della versione.

**Cambiare versione** (per esempio alla 1.1): aggiorna `versione.json`, lancia `app/aggiorna_dati.sh` (copia i file e le impronte dalla cartella congelata e il regolamento illustrato in `app/static/regolamento.html`), poi `python tests/test_app.py`, commit e nuovo deploy. I file di `app/dati` non si correggono mai a mano.

## Aiuto per i giocatori

- `app/static/guida.html`: come si gioca in cinque minuti; si stampa su un A4 fronte/retro. I numeri sono quelli della 1.0: aggiornarli se cambiano le regole.
- `app/static/regolamento.html`: il regolamento illustrato (copiato da `docs/manuale/build/`).
- `app/static/cicatrici_print_and_play.pdf`: il print-and-play (link «Stampa»), generato da `tools/stampa/genera_pnp.py` (vedi `docs/stampa/LEGGIMI.md`).
- In home, «Gioca subito contro l'IA» crea una stanza con mazzi pronti contro l'IA; «Mazzi pronti» è la modalità predefinita e l'IA usa solo i 6 mazzi iniziali.
- «Pagina 1»: le 7 idee della prima partita, mostrata la prima volta che si entra in una partita e riapribile dall'intestazione.
- «Aiuti»: una frase di aiuto quando il difensore sceglie se opporsi e quanta Guardia usare; si spegne dall'intestazione.

## Diario delle partite (playtest)

`app/diario.py` registra un evento JSON per riga: partita **iniziata**, **conclusa** (vincitore, motivo, round, durata, se contro l'IA), **abbandonata** (uscita o stanza scaduta) e il **questionario** di fine partita (hai capito / quanto ti sei divertito / rigiocheresti, più un commento). Il questionario compare a fine partita, una volta per giocatore, e si può saltare.

- File: `CICATRICI_DIARIO` (default `app/diario/partite.jsonl`, fuori da git). Ogni evento finisce anche nei log del servizio con il prefisso `DIARIO `: su Render il disco non sopravvive ai riavvii, i log sì.
- Lettura: `GET /api/diario?chiave=…` dà eventi e riepilogo solo se il server ha `CICATRICI_DIARIO_CHIAVE` e la chiave coincide; senza la variabile è spenta.

## Pubblicare

Serve un servizio che esegua un container. Il repo ha `Dockerfile` e `render.yaml`:
- **Render**: New → Blueprint → il repo `TCG_test`. Il piano gratuito si addormenta senza visite e le stanze aperte si perdono.
- **Qualsiasi host Docker**: `docker build -t cicatrici . && docker run -p 8000:8000 cicatrici`.

## Limiti voluti della POC

- Le stanze vivono in memoria: si perdono al riavvio, scadono dopo 6 ore senza visite.
- Mulligan (§4.4) e bersagli dei trigger li scelgono i giocatori; per l'IA restano le scelte del simulatore.
  Il motore non ha punti di decisione per questi due casi, quindi l'app li aggiunge da fuori: il mulligan
  rigioca setup() con lo stesso seme applicando le scelte, e un'azione che innesca un trigger con più
  bersagli si prova su un clone finché ogni scelta è nota, poi si esegue sulla partita vera.
- Un colpo a segno sul Leader non toglie Vite quando il Saldo è pieno (§9.3) o quando il Leader è a 0 Vite con
  una Cicatrice fresca (§9.2, §9.5). Il motore lo tace; l'app aggiunge al registro una riga che dice perché
  e sotto i cuori di ogni Leader scrive lo stato (Saldo, Alle Corde, protezione della Cicatrice fresca).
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
- **Parole chiave**: sulle carte resta solo la parola chiave sottolineata; la spiegazione in corsivo del set
  (`*(…)*`) si legge passandoci sopra col cursore, o sotto l'anteprima ingrandita.
- Il client interroga il server ogni secondo, niente websocket.
