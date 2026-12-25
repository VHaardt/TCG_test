# La versione inglese

L'app parla italiano e inglese (scelta in Impostazioni, nel menu, o con `?lingua=en`; di base segue la lingua
del browser). Server, motore e dati restano in italiano: è il client a tradurre quello che mostra. Così chi cambia
regole o carte lavora solo in italiano, e i test dicono che cosa va riportato in inglese.

## Dove sta l'inglese

| Che cosa | File | Come si aggiorna |
|---|---|---|
| Nomi e testi di carte e Leader | `app/static/lingua/en_carte.json` | `python3 tools/lingua/carte.py --bozza`, poi si rilegge |
| Regolamento, idee, aiuti e lezioni della partita guidata | `docs/manuale/en/` (manuale.md, app.json, figure_testi.json) | a mano, poi `python3 tools/manuale/build.py` |
| Ogni altra scritta (menu, pulsanti, cronaca, messaggi del server) | `app/static/lingua/en.json` | a mano; `tools/lingua/controlla.py` dice che cosa manca |
| Termini di gioco | `docs/lingua/glossario_en.md` | una parola nuova si aggiunge lì prima di usarla |

## Quando cambia una carta o un Leader

Ogni voce di `en_carte.json` tiene il testo italiano da cui è tradotta (`it`, `base_it`, `risvegliato_it`). Se nel
set il testo cambia, l'app mostra quella carta in italiano e `tests/test_lingua.py` fallisce. Allora:

1. `python3 tools/lingua/carte.py --bozza` scrive una bozza per le carte nuove o cambiate (`"bozza": true`; un nome
   nuovo resta italiano con `"nome_da_tradurre": true`).
2. Rileggi la bozza seguendo il glossario, dai un nome inglese alle carte nuove, togli i due segni.
3. `python3 tools/lingua/carte.py` deve dire "tutte aggiornate". Il testo inglese deve avere le stesse
   intestazioni `**…:**` e le stesse voci `•` dell'italiano (il test lo controlla).

## Quando cambia il regolamento o i testi dell'app

`docs/manuale/en/manuale.md` dice in `tradotto_da` le impronte di `docs/manuale/manuale.md` e `docs/manuale/app.json`
da cui viene. Se l'italiano cambia, `tools/manuale/build.py` avvisa e il test fallisce. Allora:

1. `git diff` sui due file italiani mostra che cosa è cambiato; riporta la stessa modifica in `docs/manuale/en/`
   (stessi id dei capitoli, delle idee e delle lezioni).
2. Una figura con scritte nuove: aggiungi le traduzioni in `docs/manuale/en/figure_testi.json` (il build le elenca).
3. Metti in `tradotto_da` le impronte nuove (le stampa l'avviso del build) e rilancia `python3 tools/manuale/build.py`,
   poi `app/aggiorna_dati.sh` (copia anche `regolamento_en.html`).

## Quando il server o il client hanno una frase nuova

Una frase senza voce resta in italiano. `python3 tools/lingua/controlla.py --partite 24` gioca partite contro il
computer e stampa le frasi del server rimaste italiane; le scritte fisse del client si vedono aprendo l'app con
`?lingua=en`. Si aggiunge la voce in `en.json`: chiave = la frase italiana com'è, `{1}` = un pezzo che si traduce
da solo (un nome, un'altra frase), `{#1}` = un numero; nella traduzione `{=1}` lascia il pezzo com'è e `{s:1}`
scrive "s" se il pezzo 1 non è 1. Le frasi composte (" · ", "; ", ": ", ", ") si traducono anche a pezzi.
