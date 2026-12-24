"""Server HTTP dell'app online di CICATRICI (solo libreria standard, più numpy per l'IA).

    python -m app.server            # http://localhost:8000
    PORT=9000 python -m app.server

Il client (app/static) interroga /api/stato una volta al secondo; nessun account, le stanze
vivono in memoria finché il server è acceso (scadono dopo 6 ore senza visite) e si riprendono dal
salvataggio che ogni client conserva (app/salvataggio.py)."""
import gzip
import hashlib
import json
import mimetypes
import os
import sys
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from . import core, diario

mimetypes.add_type("font/woff2", ".woff2")
mimetypes.add_type("application/manifest+json", ".webmanifest")
STATIC = os.path.join(core.HERE, "static")
REG = core.Registro()


def _nome(body):
    n = str(body.get("nome") or "").strip()[:24]
    if not n:
        raise ValueError("serve un nome")
    return n


def api(method, path, q, body):
    """(stato HTTP, risposta json) per una chiamata all'API; gli errori diventano codici HTTP."""
    try:
        return _api(method, path, q, body)
    except KeyError as e:
        return 404, {"errore": e.args[0] if e.args else "non trovato"}
    except PermissionError as e:
        return 403, {"errore": str(e)}
    except (ValueError, TypeError, OverflowError) as e:
        return 400, {"errore": str(e)}
    except Exception as e:                          # un errore del motore non deve fermare il server
        traceback.print_exc()
        return 500, {"errore": f"errore interno: {e}"}


def _api(method, path, q, body):
    if path == "/api/catalogo":
        return 200, core.dati().catalogo()
    if path == "/api/diario":
        chiave = os.environ.get("CICATRICI_DIARIO_CHIAVE")
        if not chiave or (q.get("chiave", [""])[0] != chiave):
            return 404, {"errore": "chiamata sconosciuta"}
        ev = diario.leggi()
        return 200, {"riepilogo": diario.riepilogo(ev), "eventi": ev}
    if path == "/api/stanza" and method == "POST":
        st = REG.crea(body.get("modalita", "costruito"), _nome(body), bool(body.get("contro_ia")), body.get("livello"), body.get("mazzo_ia"))
        return 200, {"codice": st.codice, "token": st.posti[0].token}
    if path == "/api/invito":                                # che cosa sa chi apre un collegamento prima di entrare
        st = REG.get(q.get("codice", [""])[0])
        with st.lock:
            return 200, {"nome": st.posti[0].nome if st.posti else "", "modalita": st.modalita,
                         "piena": len(st.posti) >= 2 and not any(p.uscito for p in st.posti)}
    if path == "/api/entra" and method == "POST":
        st = REG.get(body.get("codice"))
        with st.lock:
            p = st.entra(_nome(body))
            st.rev += 1
        return 200, {"codice": st.codice, "token": p.token}

    if path == "/api/riprendi" and method == "POST":
        st = REG.riprendi(body.get("busta"), body.get("token"))
        st.posto(body.get("token"))
        return 200, {"codice": st.codice}

    st = REG.get(body.get("codice") or q.get("codice", [""])[0])
    token = body.get("token") or q.get("token", [""])[0]
    with st.lock:
        i, _ = st.posto(token)
        if path == "/api/stato":
            pass
        elif method != "POST":
            return 405, {"errore": "usa POST"}
        elif path == "/api/mazzo":
            st.imposta_mazzo(i, body.get("leader"), body.get("carte"))
        elif path == "/api/mazzo/pronto":
            st.scegli_pronto(i, body.get("nome"))
        elif path == "/api/annulla":
            st.annulla(i)
        elif path == "/api/mazzo/annulla":
            st.annulla_pronto(i)
        elif path == "/api/draft/leader":
            st.draft_leader(i, body.get("leader"))
        elif path == "/api/draft/scelta":
            st.draft_scelta(i, body.get("carta"))
        elif path == "/api/azione":
            st.azione(i, int(body.get("versione", -1)), int(body.get("indice", -1)))
        elif path == "/api/mulligan":
            st.mulligan(i, body.get("carte"))
        elif path == "/api/bersaglio":
            st.bersaglio(i, int(body.get("versione", -1)), body.get("uid"))
        elif path == "/api/abbandono":
            st.abbandono(i)
            i, _ = st.posto(token)                          # il posto dell'altro può essersi liberato
        elif path == "/api/resa":
            st.resa(i)
        elif path == "/api/rivincita":
            st.rivincita(i, bool(body.get("altro")))
        elif path == "/api/guida/lascia":
            st.lascia_guida()
        elif path == "/api/esci":
            st.esce(i)
            st.rev += 1
            return 200, {}
        elif path == "/api/questionario":
            st.questionario(i, body)
        else:
            return 404, {"errore": "chiamata sconosciuta"}
        if path not in ("/api/stato", "/api/esci"):
            st.rev += 1                                     # quale salvataggio è più recente lo dice questo numero
        visto = body.get("visto", q.get("visto", [None])[0])
        salvato = body.get("salvato", q.get("salvato", [None])[0])
        return 200, st.vista(i, None if visto in (None, "") else int(visto), salvato, bool(q.get("nascosto")))


class Handler(BaseHTTPRequestHandler):
    server_version = "Cicatrici/0.1"

    def log_message(self, fmt, *args):
        if os.environ.get("CICATRICI_LOG"):
            super().log_message(fmt, *args)

    def _send(self, code, payload, ctype="application/json; charset=utf-8", testate=None):
        data = payload if isinstance(payload, bytes) else json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        for k, v in (testate or {"Cache-Control": "no-store"}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def _handle(self, method):
        url = urlparse(self.path)
        if not url.path.startswith("/api/"):
            return self._static(url.path)
        body = {}
        if method == "POST":
            lungo = self.headers.get("Content-Length") or "0"
            n = int(lungo) if lungo.isdecimal() else -1
            if n < 0:
                self.close_connection = True
                return self._send(400, {"errore": "richiesta non valida"})
            if n > 100_000:
                return self._send(413, {"errore": "richiesta troppo grande"})
            try:
                body = json.loads(self.rfile.read(n) or b"{}")
            except (ValueError, RecursionError):
                body = None
            if not isinstance(body, dict):
                return self._send(400, {"errore": "json non valido"})
        self._send(*api(method, url.path, parse_qs(url.query), body))

    def _static(self, path):
        rel = "index.html" if path in ("", "/") else path.lstrip("/")
        full = os.path.normpath(os.path.join(STATIC, rel))
        if not full.startswith(STATIC + os.sep) or not os.path.isfile(full):
            return self._send(404, b"non trovato", "text/plain; charset=utf-8")
        with open(full, "rb") as f:
            data = f.read()
        ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
        testo = ctype.startswith("text/") or ctype.endswith(("javascript", "json", "svg+xml", "manifest+json"))
        etag = '"' + hashlib.sha1(data).hexdigest()[:20] + '"'
        # il browser tiene i file e chiede solo se sono cambiati: un aggiornamento si vede al primo ricarico
        testate = {"ETag": etag, "Cache-Control": "public, max-age=31536000, immutable" if ctype.startswith("font/") else "no-cache"}
        if self.headers.get("If-None-Match") == etag:
            return self._send(304, b"", ctype, testate)
        if testo:
            ctype += "; charset=utf-8"
            testate["Vary"] = "Accept-Encoding"
            if "gzip" in (self.headers.get("Accept-Encoding") or ""):
                data = gzip.compress(data, 6)
                testate["Content-Encoding"] = "gzip"
        self._send(200, data, ctype, testate)

    def do_GET(self):
        self._handle("GET")

    def do_POST(self):
        self._handle("POST")


def main():
    port = int(os.environ.get("PORT", "8000"))
    host = os.environ.get("HOST", "0.0.0.0")
    d = core.dati()
    srv = ThreadingHTTPServer((host, port), Handler)
    print(f"CICATRICI online su http://{host}:{port}  set: {d.set_path}  regole: {d.regole_spec}", file=sys.stderr)
    if not (os.environ.get("CICATRICI_CHIAVE") or os.environ.get("CICATRICI_DIARIO_CHIAVE")):
        print("Nota: senza CICATRICI_CHIAVE le partite fra due persone non riprendono dopo un riavvio del server.", file=sys.stderr)
    srv.serve_forever()


if __name__ == "__main__":
    main()
