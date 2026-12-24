"""Ripresa delle partite dopo un riavvio del server.

Le stanze vivono in memoria: quando il server riparte (deploy, piano gratuito che si addormenta) sparirebbero.
Perciò il server consegna a ogni client una busta chiusa con ciò che serve a rifare la stanza: mazzi, seme e
mosse già giocate. Il client la conserva e, se la stanza non esiste più, la restituisce: il server rigioca le
mosse e la partita continua da lì.

La busta è cifrata e firmata (HMAC-SHA256, solo libreria standard), perché contiene il seme e quindi le carte
coperte. La chiave è CICATRICI_CHIAVE o, se manca, CICATRICI_DIARIO_CHIAVE. Senza nessuna delle due:
- contro il computer si usa una chiave fissa scritta qui: la partita riprende, ma chi legge questo codice potrebbe
  aprire la propria busta e vedere le carte coperte;
- fra due persone si usa una chiave a caso, diversa a ogni avvio: nessuno può sbirciare la mano dell'altro, ma
  dopo un riavvio la partita non riprende."""
import base64
import hashlib
import hmac
import json
import os
import secrets
import zlib

FISSA = "cicatrici: partite contro il computer"     # non è un segreto (vedi sopra)
A_CASO = secrets.token_hex(32)                      # vive quanto il processo
MASSIMO = 200_000          # byte di una busta e dei dati che contiene


def _chiave():
    return os.environ.get("CICATRICI_CHIAVE") or os.environ.get("CICATRICI_DIARIO_CHIAVE")


def _chiavi(segreto):
    base = hashlib.sha256(("busta:" + segreto).encode()).digest()
    return hmac.digest(base, b"cifra", "sha256"), hmac.digest(base, b"firma", "sha256")


def _flusso(k, nonce, n):
    out = b"".join(hmac.digest(k, nonce + i.to_bytes(4, "big"), "sha256") for i in range(n // 32 + 1))
    return out[:n]


def _xor(a, b):
    return (int.from_bytes(a, "big") ^ int.from_bytes(b, "big")).to_bytes(len(a), "big") if a else b""


def impronta(d):
    return hashlib.sha256(json.dumps(d, sort_keys=True).encode()).hexdigest()[:12]


def _col_computer(d):
    return any(p["ia"] for p in d["posti"])


def chiudi(d):
    """La busta per il client."""
    ks = _chiavi(_chiave() or (FISSA if _col_computer(d) else A_CASO))
    testo = zlib.compress(json.dumps(d, separators=(",", ":"), ensure_ascii=False).encode(), 6)
    nonce = secrets.token_bytes(16)
    corpo = b"\1" + nonce + _xor(testo, _flusso(ks[0], nonce, len(testo)))
    return base64.urlsafe_b64encode(corpo + hmac.digest(ks[1], corpo, "sha256")).decode()


def apri(busta):
    """I dati della stanza; ValueError se la busta è rovinata, falsa o fatta con un'altra chiave."""
    errore = ValueError("il salvataggio non è valido")
    if not isinstance(busta, str) or len(busta) > MASSIMO:
        raise errore
    try:
        dati = base64.urlsafe_b64decode(busta.encode())
    except Exception:
        raise errore from None
    corpo, firma = dati[:-32], dati[-32:]
    if len(corpo) < 18 or corpo[:1] != b"\1":
        raise errore
    for segreto in (_chiave(), A_CASO, FISSA):
        ks = segreto and _chiavi(segreto)
        if ks and hmac.compare_digest(firma, hmac.digest(ks[1], corpo, "sha256")):
            break
    else:
        raise errore
    nonce, cifrato = corpo[1:17], corpo[17:]
    d = zlib.decompressobj()
    testo = d.decompress(_xor(cifrato, _flusso(ks[0], nonce, len(cifrato))), MASSIMO)
    if d.unconsumed_tail:
        raise errore
    out = json.loads(testo)
    if segreto == FISSA and not _col_computer(out):
        raise errore                                    # fra due persone la chiave scritta qui non vale mai
    return out
