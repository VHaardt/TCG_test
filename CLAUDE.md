# CICATRICI — note per le sessioni Claude

- Versione inglese dell'app: `docs/lingua/LEGGIMI.md` (carte in `app/static/lingua/en_carte.json`, manuale in `docs/manuale/en/`, `tests/test_lingua.py` segnala quello che resta indietro).
- Regolamento e pilastri: `docs/regolamento_v1.2.md` (1.2 in playtest; `docs/regolamento_v1.0.md` resta la 1.0 congelata) e `docs/pilastri_design_v0.2.md` (copie di `/mnt/project-files/tcg/`; v0.1 resta per storia). Esito del rework: `docs/discussione/Q-013_esito.md`.
- Variante 1.5 sperimentale (Q-035 giro 36, 2026-12-29): preset `V15` = V14 + il Richiamo fa pescare 1 carta + a mazzo vuoto non si perde Vita (giro 37) + la pesca del Richiamo solo con al massimo 4 carte in mano (giro 38); set `tcg/set/v1.5/` da `rilascio/congela_v15.sh` (la 1.4 + patch in `rilascio/v15/`), regolamento `docs/regolamento_v1.5_variante.md` (solo le differenze dalla 1.4). Dal 2026-12-29 è quella dell'app, al posto della 1.4 (deciso da Vittorio); la 1.4 resta nel repo.
- Simulatore v0.2: `sim/v02/` (preset `V13` = 1.3 in bozza del 2026-12-22, tavolo dei 7 di Q-034: regole della 1.1 + Cicatrice che para, Rimarginare rapido, Spezza in difesa gratis, niente giocate a vuoto, Scia sulle prime 2 carte degli Scarti; set `tcg/set/v1.3/` da `rilascio/congela_v13.sh` con le patch in `rilascio/q034/`, regolamento `docs/regolamento_v1.3.md`; preset `V12` = 1.2 del 2026-12-22, regole di Q-033 sulle carte della 1.1, set `tcg/set/v1.2/` da `rilascio/congela_v12.sh`; `V11` = 1.1 del 2026-12-22, regole della 1.0 con il set `tcg/set/v1.1/` di Q-032, costruito da `rilascio/congela_v11.sh`; `V10` = regole della 1.0, congelate il 2026-11-18; `V02` = nucleo ratificato del 2026-10-08); `sim/` principale = v0.1.
- Simulatore: `sim/` (istruzioni in `sim/README.md`). Regole e carte sono dati modificabili: niente regole scritte nel codice del motore.
- App online (computer e telefono): `app/` (istruzioni in `app/README.md`); usa `sim/v02` come libreria, senza regole proprie. Dal 2026-12-29 gira sulla 1.5 sperimentale (preset `V15`, `app/dati/versione.json`). Regole e illustrazioni del client sono generate (`tools/manuale/build.py`, `tools/arte/genera_arte.py`): non si correggono a mano.

## Standard di progetto: lo swarm di agenti

Ogni lavoro su regole, carte o bilanciamento di CICATRICI segue la strategia dello swarm (standard deciso da Vittorio).
- Punto di partenza: `/mnt/project-files/tcg/swarm/indice.md`, poi `strategia_swarm.md` e il protocollo adatto in `protocolli/`.
- Ogni decisione ha un livello (1 ritocco, 2 carta o meccanica, 3 nucleo) e segue il protocollo di quel livello, con gli agenti-ruolo (`ruoli/_comune.md` + `ruoli/<ruolo>.md`).
- Ogni modifica è una questione `Q-NNN` in `questioni/` e finisce in `changelog.md`.
- I disaccordi misurabili diventano esperimenti A/B del simulatore (`esperimenti/`), non scelte dall'alto.
- Le decisioni di design non si chiedono a Vittorio: a lui vanno solo i cambi di vincoli o di scopo e il report di una pagina a fine ciclo.
