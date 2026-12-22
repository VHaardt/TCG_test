"use strict";
// Avvio dell'app e filo con il server: lo stato arriva a intervalli regolari e dopo ogni azione.

function aggiornaStato(st) {
  if (!sess || st.codice !== sess.codice) return;
  if (st.salvataggio) { salvata = { ...st.salvataggio, codice: st.codice }; try { localStorage.setItem("cic_salvata", JSON.stringify(salvata)); } catch { /* memoria piena: si gioca lo stesso */ } }
  stato = st;
  const inPartita = st.fase === "partita";
  document.body.classList.toggle("in-partita", inPartita);
  if (inPartita) { chiavePrep = ""; $("#schermo").innerHTML = ""; document.body.dataset.scena = "partita"; riceviPartita(); if (!PREF.idee_viste && !PREF.guida_fatta && st.modalita !== "guidata" && REGOLE && !$("dialog")) apriIdee(); }
  else { if (partitaId) chiusuraTavolo(); disegnaPreparazione(); }
}

let inVolo = false, staccato = false;
// se il server si è riavviato la stanza non c'è più: gli si restituisce il salvataggio e la partita riprende
let salvata = leggiLocale("cic_salvata");
const impronta = () => (salvata.codice === sess?.codice && salvata.impronta) || "-";
async function riprendiStanza() {
  if (!salvata.busta || salvata.codice !== sess?.codice) throw new Error("La stanza non esiste più.");
  await call("/api/riprendi", { busta: salvata.busta, token: sess.token });
  avviso("Il server si era riavviato: la partita riprende da qui.");
}

async function poll() {
  if (!sess || inVolo || inviando) return;
  inVolo = true;
  const mia = sess;
  try {
    const st = await call(`/api/stato?codice=${sess.codice}&token=${sess.token}&visto=${vistoN ?? ""}&salvato=${impronta()}`);
    if (staccato) { staccato = false; document.body.classList.remove("staccato"); }
    if (sess === mia && !inviando) aggiornaStato(st);
  } catch (e) {
    if (sess !== mia) return;
    if (/inesistente|sconosciut|non trovat/i.test(e.message)) {
      try { await riprendiStanza(); setTimeout(poll, 0); }
      catch (x) { if (!/non risponde/.test(x.message)) { esci(); avviso(`Non riesco a riprendere la partita: ${x.message}`, "errore"); } }
    }
    else { staccato = true; document.body.classList.add("staccato"); }
  } finally { inVolo = false; }
}
function giro() {
  const ia = stato && stato.giocatori.some((g) => g.ia);
  setTimeout(async () => { if (sess && !document.hidden) await poll(); giro(); }, staccato ? 4000 : ia ? 5000 : 1000);
}

async function avvio() {
  const [cat, art, reg] = await Promise.all([call("/api/catalogo"), call("/arte.json"), call("/regole.json").catch(() => null)]);
  CAT = cat; ARTE = art; REGOLE = reg;
  CAT.carte.forEach((c) => (CARTA[c.id] = c));
  CAT.leader.forEach((l) => (LEAD[l.id] = l));
  montaFigure();
  document.addEventListener("mouseover", anteprima);
  document.addEventListener("keydown", (e) => {
    if (e.target.matches("input,textarea") || $("dialog")) return;
    if (e.key === "Escape") { chiudiMenu(); annullaMira(); }
    if (e.key === "r" || e.key === "R") apriRegole();
    if ((e.key === "e" || e.key === "E") && $("#tavolo")) fineTurno();
  });
  document.addEventListener("click", (e) => { if (!e.target.closest("#menu-azioni,#tavolo")) chiudiMenu(); });
  addEventListener("hashchange", () => { nascondiAnteprima(); disegnaSchermata(); });
  addEventListener("visibilitychange", () => { if (!document.hidden) poll(); });
  const invito = (new URLSearchParams(location.search).get("stanza") || "").toUpperCase();
  const ultima = leggiLocale("cic_sess");
  if (ultima.token && (!invito || invito === ultima.codice)) {
    sess = { codice: ultima.codice, token: ultima.token };
    await poll();
  }
  if (!sess && invito && !location.hash) location.hash = "amico";
  if (!sess) disegnaSchermata();
  $("#carico").remove();
  giro();
}
avvio().catch((e) => { console.error(e); $("#carico").innerHTML = "<p>Il gioco non si è caricato. Il server potrebbe essersi appena svegliato: riprova fra qualche secondo.</p><button class=\"btn pieno\" onclick=\"location.reload()\">Riprova</button>"; });
