# Print-and-play di CICATRICI

`build/cicatrici_print_and_play.pdf`: A4, carte 63 × 88 mm (9 per foglio), con i 6 mazzi iniziali, i Leader a due lati, la scheda del turno, il tracciato del round e la preparazione. Ogni pagina porta l'etichetta della versione (oggi «anteprima playtest 1.1»).

Si genera, non si modifica a mano:

```bash
pip install -r requirements-docs.txt
python3 tools/stampa/genera_pnp.py --pdf --copia /mnt/project-files/tcg/giocabile
```

- Carte, nomi, mazzi, titoli e descrizioni dei mazzi: gli stessi dati dell'app (`app/dati/versione.json` e `app/dati/mazzi_presentazione.json`).
- Numeri delle regole (Brace, soglie del tracciato, Guardia, Saldo…): dal preset del simulatore, tramite `parametri()` di `tools/manuale/build.py`, come il regolamento illustrato.
- A ogni nuova versione: aggiorna `app/dati/versione.json` e `app/aggiorna_dati.sh`, poi rilancia lo script.
