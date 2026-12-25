"use strict";
// Avvio dell'app e filo con il server: lo stato arriva a intervalli regolari e dopo ogni azione.

let assenteVisto = "";
function aggiornaStato(st) {
  if (!sess || st.codice !== sess.codice) return;
  // l'altro ha ripreso per primo: prima di accettare il suo salvataggio si restituisce il nostro, che può essere più avanti
  if (st.serve_busta && salvata.busta && salvata.codice === st.codice && !resa) return restituisci();
  if (st.salvataggio) { salvata = { ...st.salvataggio, codice: st.codice }; ricordaStanza(); }
  annuncia(st);
  const lontano = !(st.partita && st.partita.fine) && st.giocatori.find((g, i) => i !== st.io && (g.assente || g.altrove));
  const avvisoL = lontano ? `<div id="assente" role="status">${lontano.altrove ? `${esc(lontano.nome)} ha un'altra app davanti.` : `Nessun segnale da ${esc(lontano.nome)}.`} Appena torna, la partita continua.${lontano.sparito && st.partita ? `<button class="btn" id="a-chiudi">${st.partita.mulligan ? "Annulla la partita" : "Chiudi la partita: vinci per abbandono"}</button>` : ""}</div>` : "";
  if (avvisoL !== assenteVisto || !!avvisoL !== !!$("#assente")) {          // si rifà solo se cambia: il tasto tiene fuoco e clic
    assenteVisto = avvisoL;
    $("#assente")?.remove();
    if (avvisoL) document.body.append(nodo(avvisoL));
    if ($("#a-chiudi")) $("#a-chiudi").onclick = () => agisci("/api/abbandono");
  }
  stato = st;
  const inPartita = st.fase === "partita";
  document.body.classList.toggle("in-partita", inPartita);
  if (inPartita) { chiavePrep = ""; $("#schermo").innerHTML = ""; document.body.dataset.scena = "partita"; riceviPartita(); }
  else {
    $("dialog.fine")?.close();
    if (partitaId) chiusuraTavolo();
    disegnaPreparazione();
    if (mazzoRivincita) { const m = mazzoRivincita; mazzoRivincita = null; if (!st.giocatori[st.io].pronto) mandaMazzo(m); }
  }
  // chi non ha mai giocato vede le idee di base: con un amico già nella stanza, così nessuno aspetta a mani in scelta
  if ((inPartita || st.giocatori.length > 1 && !st.giocatori.some((g) => g.ia)) && !PREF.idee_viste && !PREF.guida_fatta && st.modalita !== "guidata" && REGOLE && !$("dialog")) apriIdee();
}

// in due: chi entra, chi esce e di chi è la scelta si dicono anche nel titolo della scheda, e col suono se si guarda altrove
let toccava = false, compagno = null;
function annuncia(st) {
  const amico = st.giocatori.find((g, i) => i !== st.io), p = st.partita, stanza = st.codice;
  if (amico?.ia || st.modalita === "guidata") { document.title = "Cicatrici"; compagno = null; return; }
  const c = amico && !amico.uscito ? amico.nome : "", prima = compagno && compagno.stanza === stanza ? compagno : null;
  if (prima && c && !prima.nome) { avviso(`${c} è nella stanza.`); suono("risveglio"); }
  if (prima && !c && prima.nome && !(p && p.fine)) avviso(`${prima.nome} è uscito${p ? "" : " prima di cominciare: puoi invitare qualcun altro"}.`);
  compagno = { stanza, nome: c };
  const tocca = !!p && !p.fine && (p.mulligan ? !p.mulligan.fatto : p.tocca_a_te);
  if (tocca && !toccava && document.hidden) suono("risveglio");
  toccava = tocca;
  document.title = p?.fine ? "Partita finita · Cicatrici" : tocca ? "Tocca a te · Cicatrici" : !p && c && document.hidden ? `${c} è nella stanza · Cicatrici` : "Cicatrici";
}
// in secondo piano non si anima nulla: si dice al server che si è altrove e si guarda solo se c'è una novità da annunciare
async function sbircia() {
  if (!sess || inVolo || inviando || !stato || stato.giocatori.some((g) => g.ia)) return;
  const mia = sess;
  try {
    const st = await call(`/api/stato?codice=${sess.codice}&token=${sess.token}&nascosto=1`);
    if (sess === mia && document.hidden) annuncia(st);
  } catch { /* al ritorno ci pensa poll */ }
}

let mazzoRivincita = null;       // col sì di entrambi la rivincita riparte con questo mazzo
let inVolo = false, staccato = false;
// se il server si è riavviato la stanza non c'è più: gli si restituisce il salvataggio e la partita riprende
let salvata = {}, resa = false;
// le ultime stanze di questo browser, ognuna con il suo salvataggio: due schede non si disturbano
function ricordaStanza() {
  if (!sess) return;
  const altre = leggiLocale("cic_stanze"), qui = { ...sess, quando: Date.now(), salvata: salvata.codice === sess.codice ? salvata : null };
  delete altre[sess.codice];
  const tutte = Object.fromEntries([[sess.codice, qui], ...Object.entries(altre).sort((a, b) => b[1].quando - a[1].quando).slice(0, 3)]);
  try { localStorage.setItem("cic_stanze", JSON.stringify(tutte)); } catch { /* memoria piena: si gioca lo stesso */ }
}
function dimenticaStanza(codice) {
  const s = leggiLocale("cic_stanze");
  delete s[codice];
  localStorage.setItem("cic_stanze", JSON.stringify(s));
  if (leggiLocale("cic_sess").codice === codice) localStorage.removeItem("cic_sess");
}
async function restituisci() {
  resa = true;
  avviso("Il server si era riavviato: la partita riprende.");
  try { await call("/api/riprendi", { busta: salvata.busta, token: sess.token }); }
  catch (e) { if (e.stato) salvata = {}; }                    // rifiutato: vale la stanza com'è
  resa = false;
  setTimeout(poll, 50);
}
const impronta = () => (salvata.codice === sess?.codice && salvata.impronta) || "-";
async function riprendiStanza() {
  if (!salvata.busta || salvata.codice !== sess?.codice) throw new Error("La stanza non esiste più.");
  await call("/api/riprendi", { busta: salvata.busta, token: sess.token });
  avviso("Il server si era riavviato: la partita riprende da qui. Se stavi scegliendo un bersaglio, rigioca la carta.");
}

async function poll() {
  if (!sess || inVolo || inviando) return;
  inVolo = true;
  const mia = sess, prima = invii;
  try {
    const st = await call(`/api/stato?codice=${sess.codice}&token=${sess.token}&visto=${vistoN ?? ""}&salvato=${impronta()}`);
    if (staccato) { staccato = false; document.body.classList.remove("staccato"); }
    if (sess === mia && !inviando && prima === invii) aggiornaStato(st);
  } catch (e) {
    if (sess !== mia) return;
    if (e.stato === 404 || e.stato === 403) {
      try { await riprendiStanza(); setTimeout(poll, 0); }
      catch (x) { if (x.stato || !salvata.busta) { esci(); avviso(`Non riesco a riprendere la partita: ${x.message}`, "errore"); } }
    }
    else { staccato = true; document.body.classList.add("staccato"); }
  } finally { inVolo = false; }
}
function giro() {
  const ia = stato && stato.giocatori.some((g) => g.ia);
  setTimeout(async () => { if (sess) await (document.hidden ? sbircia() : poll()); giro(); }, document.hidden ? 3000 : staccato ? 4000 : ia ? 5000 : 1000);
}

async function avvio() {
  osservaPagina();
  const [cat, art, reg] = await Promise.all([call("/api/catalogo"), call("/arte.json"), call(INGLESE ? "/regole_en.json" : "/regole.json").catch(() => null), caricaLingua()]);
  traduciCatalogo(cat);
  CAT = cat; ARTE = art; REGOLE = reg;
  CAT.carte.forEach((c) => (CARTA[c.id] = c));
  CAT.leader.forEach((l) => (LEAD[l.id] = l));
  montaFigure();
  document.addEventListener("mouseover", anteprima);
  document.addEventListener("keydown", (e) => {
    if (e.target.matches("input,textarea") || $("dialog") || e.ctrlKey || e.altKey || e.metaKey || e.repeat) return;
    if (e.key === "Escape") { chiudiMenu(); annullaMira(); }
    if (e.key === "r" || e.key === "R") apriRegole();
    if ((e.key === "e" || e.key === "E") && $("#tavolo")) fineTurno();
  });
  document.addEventListener("click", (e) => { if (!e.target.closest("#menu-azioni,#tavolo")) chiudiMenu(); });
  addEventListener("hashchange", () => { nascondiAnteprima(); disegnaSchermata(); });
  addEventListener("visibilitychange", () => (document.hidden ? sbircia() : poll()));
  const invito = (new URLSearchParams(location.search).get("stanza") || "").toUpperCase();
  const recente = leggiLocale("cic_sess"), ultima = leggiLocale("cic_stanze")[invito || recente.codice] || (invito && invito !== recente.codice ? {} : recente);
  if (ultima.token) {
    salvata = ultima.salvata || {};
    sess = { codice: ultima.codice, token: ultima.token };
    await poll();
  }
  if (!sess && invito && !location.hash) location.hash = "amico";
  if (!sess) disegnaSchermata();
  $("#carico").remove();
  giro();
}
avvio().catch((e) => { console.error(e); $("#carico").innerHTML = "<p>Il gioco non si è caricato. Il server potrebbe essersi appena svegliato: riprova fra qualche secondo.</p><button class=\"btn pieno\" onclick=\"location.reload()\">Riprova</button>"; });
