"use strict";
// Il tavolo di gioco. Lo stato vero sta sul server: ogni risposta porta i "fotogrammi" (la partita passo per
// passo) che qui si riproducono uno alla volta; finita la coda si disegna lo stato attuale e si riaprono le
// scelte, cioè le azioni legali elencate dal server.

let P = null;                 // la vista disegnata ora
let vistoN = null;            // ultimo fotogramma ricevuto
let codaF = [], suonando = false, inviando = false;
let mira = null;              // scelta del bersaglio in corso: {titolo, opts, da, obbligo}
let trascina = null;
let partitaId = "";           // stanza e numero di partita a cui si riferisce tutto ciò
let invii = 0;                // azioni mandate finora: una risposta chiesta prima dell'ultima è vecchia
let turnoVisto = "", turnoDa = 0;
let autoMossa = "";           // stanza e versione per cui è già partito il passaggio automatico
let fineVista = "";          // la schermata finale si apre da sola una volta per partita

const entita = (lato, ref) => $(`[data-ent="${lato}:${ref}"]`);
const pulito = (t) => String(t).replace(/#\d+/g, "").replace(/\s+([,.)])/g, "$1");
const attivo = () => !Guida.ferma && !suonando && !inviando && !codaF.length && P === stato?.partita;

// ------------------------------------------------------------------ dal server al tavolo
function chiusuraTavolo() {
  document.body.append($("#frecce"));                          // sta dentro il tavolo, sotto testi e fogli
  Guida.togli();
  $("dialog.scelta-obbligata")?.close();
  P = null; vistoN = null; codaF = []; mira = null; trascina = null; partitaId = "";
  $("#gioco").innerHTML = ""; $("#effetti").innerHTML = ""; $("#frecce").innerHTML = "";
}

function riceviPartita() {
  const p = stato.partita, id = `${stato.codice}/${stato.n_partita}`;
  if (id !== partitaId) { chiusuraTavolo(); partitaId = id; }
  if (p.mulligan) { vistoN = p.n; return disegnaMulligan(p); }
  const inizio = vistoN != null && !P;                        // appena finito il mulligan: si vede l'inizio
  for (const f of stato.fotogrammi || []) if (vistoN != null && f.n > vistoN) { codaF.push(f); vistoN = f.n; }
  if (vistoN == null) vistoN = p.n;
  if (!$("#tavolo")) montaTavolo();
  if (inizio && codaF.length) { disegna(codaF[0], false); P = codaF[0]; fascia(`<b>${esc(p.nomi.io)}</b><span>contro ${esc(p.nomi.avversario)}</span>`, "oro", 900); }
  if (codaF.length > 60) codaF = codaF.slice(-4);             // dopo una lunga assenza si riprende da vicino
  riproduci();
}

async function riproduci() {
  if (suonando) return;
  suonando = true;
  const mia = partitaId;
  try {
    while (codaF.length && partitaId === mia) {
      $("#salta")?.classList.toggle("nascosto", codaF.length < 2);
      const f = codaF.shift();
      await passaggio(P, f);
      if (partitaId !== mia) return;
      P = f;
    }
  } catch (e) { console.error(e); codaF = []; }
  finally { suonando = false; saltando = false; }
  if (partitaId !== mia) return;
  $("#salta")?.classList.add("nascosto");
  const p = stato?.partita;
  if (!p || p.mulligan) return;
  const firma = (x) => [x.n, x.versione, x.puoi_annullare, !!x.fine].join();
  if (p.fine) notaAmico();
  if (P && P.piena && firma(P) === firma(p)) { p.piena = true; P = p; return; }
  const prima = P;
  P = p; p.piena = true;
  disegna(p, true, prima);
  notaAmico();
  if (p.fine && fineVista !== mia) { fineVista = mia; Guida.togli(); $("dialog.scelta-obbligata")?.close(); mostraFine(p); } else Guida.guarda();
}

let mosseAvv = 0, carteLette = new Set();
// una carta mai vista in questa partita resta il tempo di leggerla, le altre passano in fretta
function perLeggere(id, conBersaglio) {
  const k = `${partitaId}/${id}`, nuova = !carteLette.has(k);
  carteLette.add(k);
  // chi ha fretta ha «Salta»; il tempo della prima lettura non si accorcia nei turni lunghi
  if (nuova) return Math.min(2100, 700 + 12 * CARTA[id].testo.replace(RX_SPIEGA, "$1").length) / fretta;
  return conBersaglio ? 600 : 380;
}
async function passaggio(prima, f) {
  const ev = f.eventi || [];
  if (!prima) return disegna(f, false);
  const nomeA = f.nomi.avversario;
  // prima si paga, poi si combatte: la Cicatrice che paga si vede prima dell'impatto
  const pagata = ev.find((x) => x.t === "paga_cicatrice"), scontro = ev.find((x) => x.t === "scontro");
  const fila = pagata && scontro ? [pagata, ...ev.filter((x) => x !== pagata)] : ev;
  const fatale = !!f.fine && !!scontro && +scontro.fa >= +scontro.db && !ev.some((x) => x.t === "vita" || x.t === "sconfitta" || x.t === "ignorata");
  // un turno lungo del computer accelera: dopo la terza mossa le successive si guardano più in fretta
  const eco = ev.find((x) => x.t === "eco"), fa = eco || ecoDetta, conEco = (e) => !!fa && fa.carta === e.carta && fa.chi === e.chi;
  ecoDetta = ev.some((x) => x.t === "gioca") ? null : fa;
  for (const e of ev) if (e.t === "turno") mosseAvv = 0; else if (e.chi === "avv" && ["attacco", "gioca", "abilita"].includes(e.t)) mosseAvv++;
  fretta = mosseAvv > 3 && !fatale ? 0.55 : 1;
  for (const e of fila) {
    const io = e.chi === "io", tipo = e.carta && CARTA[e.carta]?.tipo;
    if (e.t === "scontro") await animScontro(prima, e, ev.find((x) => x.t === "ignorata"), ev.filter((x) => x.t === "sconfitta"));
    else if (e.t === "gioca" && (!io || tipo === "Tattica")) await mostraCarta(e.carta, `${io ? "Giochi" : `${nomeA} gioca`}${conEco(e) ? " con Eco, dagli Scarti" : ""}`, e.chi, io ? 420 : perLeggere(e.carta, !!f.su), !io && f.su ? entita(f.su.lato, f.su.uid) : null);
    else if (e.t === "gioca") suono("carta");
    else if (e.t === "eco") suono("cura");
    else if (e.t === "rimargina") { suono("cura"); await mostraCarta(e.carta, io ? "Rimargini: la Cicatrice torna in mano" : `${nomeA} Rimargina`, e.chi, 700); }
    else if (e.t === "paga_cicatrice") { suono("sconfitta"); await mostraCarta(e.carta, io ? "Questa Cicatrice paga 1 gemma" : `${nomeA} paga con una Cicatrice`, e.chi, scontro ? 380 : 650); }
    else if (e.t === "congeda") { suono("sconfitta"); await mostraCarta(e.carta, `${io ? "Congedi" : `${nomeA} congeda`}: lascia il posto`, e.chi, io ? 450 : 800); }
    else if (e.t === "attizza") { suono("cura"); await mostraCarta(e.carta, `${io ? "Attizzi" : `${nomeA} Attizza`}${e.sola ? "" : ": paga 1 gemma"}`, e.chi, io ? 450 : 800); }
    else if (e.t === "scarta") await mostraCarta(e.carta, io ? "Scarti: hai più di 8 carte" : `${nomeA} scarta: ha più di 8 carte`, e.chi, io ? 350 : 700);
    else if (e.t === "rimbalzo") await mostraCarta(e.carta, io ? "Torna nella tua mano" : `Torna in mano a ${nomeA}`, e.chi, 650);
    else if (e.t === "sacrifica" && !io) await mostraCarta(e.carta, `${nomeA} sacrifica`, "avv", 650);
    else if (e.t === "riprende") await mostraCarta(e.carta, io ? "Riprendi dagli Scarti" : `${nomeA} riprende dagli Scarti`, e.chi, 650);
    else if (e.t === "spezza" && !e.difesa) { suono("crepa"); await mostraCarta(e.carta, io ? "Spezzi" : `${nomeA} spezza`, e.chi, io ? 500 : 900, !io && f.su ? entita(f.su.lato, f.su.uid) : null); }
    else if (e.t === "rianima") await mostraCarta(e.carta, `Torna in gioco dagli Scarti${io ? "" : ` di ${nomeA}`}`, e.chi, 750);
    else if (e.t === "sigilla") await mostraCarta(e.carta, `Dagli Scarti ${io ? "" : `di ${nomeA} `}in fondo al mazzo`, e.chi, 750);
    else if (e.t === "reliquia_sconfitta") { suono("morte"); await mostraCarta(e.carta, io ? "La tua Reliquia va negli Scarti" : `La Reliquia di ${nomeA} va negli Scarti`, e.chi, 750); }
  }
  // fotografia di ciò che sta per sparire o spostarsi
  const unita = {};
  $$(".campo .unita").forEach((u) => (unita[u.dataset.k] = { r: R(u), copia: u.cloneNode(true) }));
  const giocate = ev.filter((e) => e.t === "gioca" && e.chi === "io").map((e) => { const m = conEco(e) ? $("#leader-io [data-scarti]") : $(`#mano [data-mano="${e.carta}"]`); return m && { id: e.carta, r: R(m) }; }).filter(Boolean);
  const vie = { io: prima.io.vite - f.io.vite, avv: prima.avversario.vite - f.avversario.vite };
  disegna(f, false, prima);
  P = f;                                                       // la freccia e i colpi seguenti leggono il tavolo di adesso
  if (fatale) await animCaduta(scontro.chi_cade || (prima.attivo_sei_tu ? "avv" : "io"));
  for (const [k, v] of Object.entries(unita)) if (!$$(".campo .unita").some((u) => u.dataset.k === k) && !ev.some((e) => e.t === "rimbalzo")) animMorte(v.copia, v.r);
  $$(".unita.nata").forEach((u) => {
    u.classList.remove("nata");
    const da = giocate.find((g) => g.id === u.dataset.card), r = R(u), lato = u.dataset.k.startsWith("io") ? 1 : -1;
    const dx = da ? centro(da.r)[0] - centro(r)[0] : 0, dy = da ? centro(da.r)[1] - centro(r)[1] : lato * 90;
    muovi(u, [{ translate: `${dx}px ${dy}px`, scale: da ? 1.15 : 0.7, opacity: da ? 1 : 0 }, { translate: "0 0", scale: 1.06, opacity: 1, offset: 0.75 }, { translate: "0 0", scale: 1, opacity: 1 }], 420);
  });
  await animCombo(prima, f, ev);
  await animLegami(prima, f);
  const pescate = f.io.mano.length + giocate.length - prima.io.mano.length;
  if (pescate > 0) suono("pesca");
  if (vie.io > 0 || vie.avv > 0) fretta = 1;
  for (const lato of ["io", "avv"]) if (vie[lato] > 0) await animVita(lato, vie[lato]);
  for (const lato of ["io", "avversario"]) if (f[lato].alle_corde && !prima[lato].alle_corde && !f.fine) { suono("battito"); await fascia(`<b>Alle Corde</b><span>${`${f[lato].vite ? `Dal round ${f.regole.corde_a_1} basta avere 1 Vita: il prossimo colpo a segno` : `${lato === "io" ? "Sei" : `${esc(nomeA)} è`} a 0 Vite: dal prossimo turno un colpo a segno`} ${lato === "io" ? "ti sconfigge" : "vince"}`}</span>`, "rossa", 1100); }
  for (const e of ev) {
    if (e.t === "risveglio") await animRisveglio(e.chi, (e.chi === "io" ? f.io : f.avversario).leader);
    if (e.t === "abilita") { const L = $(`#leader-${e.chi} .ritratto`); suono("gemma"); muovi(L, [{ filter: "brightness(1.8)" }, { filter: "none" }], 500); await attesa(350); }
    if (e.t === "attacco") { suono("attacco"); await attesa(e.chi === "io" ? 200 : 450); }
    if (e.t === "oppone") { suono("opposizione"); await attesa(e.chi === "io" ? 200 : 650); }
    if (e.t === "turno") {
      const io = e.chi === "io";
      suono(io ? "turno" : "turnoAvv");
      if (!f.fine) await fascia(`<b>${io ? "Il tuo turno" : `Turno di ${esc(nomeA)}`}</b><span>Round ${e.round}</span>`, io ? "oro" : "", io ? 650 : 420);
    }
  }
  const g = f.combattimento?.gemme_attacco;
  if (g && prima.combattimento && prima.combattimento.gemme_attacco == null) { for (let k = 0; k < Math.min(g, 5); k++) setTimeout(() => suono("gemma", k), k * 70); await attesa(f.combattimento.attacca_tu ? 250 : 450); }
  if (!ev.length) await attesa(120);
}

// ------------------------------------------------------------------ disegno
function montaTavolo() {
  $("#gioco").innerHTML = `<div id="tavolo">
    <aside class="leader" id="leader-avv" data-senza="1"></aside>
    <div class="mano-avv" id="mano-avv" aria-hidden="true"></div>
    <section class="campo avv" id="campo-avv" aria-label="Campo dell'avversario"></section>
    <div class="centro" id="centro"></div>
    <section class="campo io" id="campo-io" aria-label="Il tuo campo"></section>
    <aside class="leader" id="leader-io"></aside>
    <div class="mano" id="mano" aria-label="La tua mano"></div>
    <aside class="barra">
      <div class="barra-tasti"><button class="tondo" id="t-regole" title="Regole (R)" aria-label="Regole">${ico("regole")}</button>
        <button class="tondo" id="t-suoni" aria-label="Suoni"></button><button class="tondo" id="t-menu" title="Menu" aria-label="Menu">${ico("menu")}</button></div>
      <div id="rotta"></div>
      <div id="racconto" class="racconto" aria-label="Cosa è successo"></div>
      <div class="tasti-turno"><button id="attizza" class="btn nascosto" aria-pressed="false" title="Una volta per turno paghi 1 gemma mettendo negli Scarti un'altra carta dalla mano">Attizza</button><button id="eco" class="btn nascosto" title="Una volta per turno giochi dagli Scarti una carta con Eco, pagando 1 gemma in più">Eco dagli Scarti</button><button id="indietro" class="btn nascosto" title="Annulla la tua ultima scelta">Torna indietro</button>
        <button id="salta" class="btn nascosto">Salta</button>
        <button id="fine-turno">Fine turno</button></div>
    </aside>
    <div id="foglio" class="nascosto"></div></div>`;
  const t = $("#tavolo");
  t.append($("#frecce"));
  t.addEventListener("click", clicTavolo);
  t.addEventListener("transitionend", (e) => { if (e.target === t && P?.combattimento && !suonando) freccia(); });
  t.addEventListener("keydown", (e) => { if ((e.key === "Enter" || e.key === " ") && e.target.matches("[tabindex]")) { e.preventDefault(); e.target.click(); } });
  t.addEventListener("pointerdown", giu);
  t.addEventListener("contextmenu", (e) => { const el = e.target.closest("[data-card],[data-leader]"); if (el) { e.preventDefault(); if (!tattile()) apriScheda(el); } });
  $("#t-regole").onclick = () => apriRegole();
  $("#t-menu").onclick = menuPartita;
  const muto = () => ($("#t-suoni").innerHTML = fig(PREF.suoni ? "sound-on" : "sound-off", "ico"), $("#t-suoni").title = PREF.suoni ? "Togli i suoni" : "Rimetti i suoni");
  $("#t-suoni").onclick = () => { preferisci("suoni", !PREF.suoni); muto(); };
  t.addEventListener("suoni", muto);
  muto();
  $("#fine-turno").onclick = fineTurno;
  $("#attizza").onclick = () => { suono("clic"); segnaAttizzo(!attizzo); };
  $("#eco").onclick = () => { suono("clic"); mostraScarti("io"); };
  $("#indietro").onclick = () => agisci("/api/annulla");
  $("#salta").onclick = () => { saltando = true; };
}

function fineTurno() {
  // un doppio clic non deve chiudere anche il turno dopo
  if (!attivo() || performance.now() - turnoDa < 500) return;
  const a = P.azioni.find((x) => x.gruppo === "turno");
  if (!a) return;
  manda(a);
  if (inviando) $("#fine-turno").innerHTML = "Turno avversario";
}

// aggiorna i figli di un contenitore riusando gli elementi con la stessa chiave, così le transizioni CSS
// funzionano e chi cambia posto scivola invece di saltare
function riconcilia(cont, voci) {
  const vecchi = new Map([...cont.children].filter((x) => x.dataset.k).map((x) => [x.dataset.k, x]));
  const dove = new Map([...vecchi].map(([k, x]) => [k, x.offsetLeft]));
  [...cont.children].forEach((x) => { if (!x.dataset.k) x.remove(); });
  voci.forEach((v, i) => {
    let el = vecchi.get(v.k);
    const nuovo = !el;
    if (nuovo) { el = document.createElement("div"); el.dataset.k = v.k; }
    vecchi.delete(v.k);
    if (el._h !== v.html) { el.innerHTML = v.html; el._h = v.html; }
    el.className = v.cl + (nuovo ? " nata" : "");
    el.style.cssText = v.stile || "";
    for (const k of Object.keys(el.dataset)) if (k !== "k" && !(k in v.dati)) delete el.dataset[k];
    Object.assign(el.dataset, v.dati);
    if (cont.children[i] !== el) cont.insertBefore(el, cont.children[i] || null);
  });
  vecchi.forEach((x) => x.remove());
  for (const v of voci) {
    const el = [...cont.children].find((x) => x.dataset.k === v.k), da = dove.get(v.k);
    if (da != null && Math.abs(da - el.offsetLeft) > 2) muovi(el, [{ translate: `${da - el.offsetLeft}px 0` }, { translate: "0 0" }], 260);
  }
}

const SEGNI = { scudo: "Scudo", assalto: "Assalto", impeto: "Impeto", furia: "Furia", caccia: "Caccia", bracconiere: "Bracconiere", rinnovo: "Rinnovo" };
function voceUnita(u, lato) {
  const c = CARTA[u.id], mod = u.mod || [], cond = mod.filter((m) => m.scontro).reduce((a, m) => a + m.v, 0);
  const d = u.forza > u.forza_stampata ? "su" : u.forza < u.forza_stampata ? "giu" : "";
  return { k: `${lato}:${u.uid}`, cl: `unita ${classeCol(c.colori)} ${u.pronta ? "" : "ruotata"} ${u.nuova || u.fresca ? "nuova" : ""} ${sciaInGioco(c, lato)}`,
    dati: { ent: `${lato}:${u.uid}`, card: u.id, ...(mod.length ? { mod: JSON.stringify(mod) } : {}) },
    html: `<div class="u-corpo"><div class="c-arte">${arte(figuraDi(c), c.razza)}</div>
      <div class="u-segni">${c.parole.filter((k) => SEGNI[k]).map((k) => (k === "furia" && u.furia ? `<span class="${u.furia[0] < u.furia[1] ? "spenta" : ""}" title="Furia: ${u.furia[0] < u.furia[1] ? "spenta" : "accesa"}, hai ${u.furia[0]} Cicatrici su ${u.furia[1]}">${ico(k)}<small>${Math.min(u.furia[0], u.furia[1])}/${u.furia[1]}</small></span>` : `<span title="${SEGNI[k]}">${ico(k)}</span>`)).join("")}${segniCombo(c, u.risonata, u.stirpe)}</div>
      <div class="u-nome">${esc(c.nome)}</div><div class="c-forza ${d}"><b>${u.forza}</b>${cond ? `<small>${cond > 0 ? "+" : ""}${cond}</small>` : ""}</div>
      <div class="u-giro" title="Ruotata: ha già agito">${ico("rinnovo")}</div></div>` };
}
// carte in gioco con una Scia che conta negli scontri: accesa o spenta, secondo le prime carte degli Scarti di chi le gioca
function sciaInGioco(c, lato) {
  if (!c.scia?.length || /Scia [^*]*\*\*\s*quando entra/.test(c.testo)) return "";
  return sciaAccesa(c.id, lato) ? "scia-si" : "scia-spenta";
}
// se la Stirpe di una carta sul tavolo o in mano è accesa, da chi, o che cosa manca
function stirpeHTML(el) {
  const c = CARTA[el.dataset.card || el.dataset.mano], ent = el.dataset.ent, mano = el.dataset.mano || el.closest?.("#mano");
  if (!c?.razza || !c.stirpe || !P || P.fine || !el.closest("#tavolo") || !(ent || mano)) return "";
  const entra = /^quando entra/i.test(senzaPostille(c.stirpe)) || /^Quando entra/.test(c.testo);
  if (ent && entra) return "";                                 // è già entrata: non conta più
  const g = ent?.startsWith("avv") ? P.avversario : P.io, insieme = /in questo turno è già entrato/.test(c.stirpe);
  const amici = [...new Set(g.unita.filter((u) => CARTA[u.id].razza === c.razza && `${ent?.split(":")[0]}:${u.uid}` !== ent && (!insieme || u.nuova)).map((u) => nomeC(u.id)))];
  return `<p class="scia-perche ${amici.length ? "si" : ""}"><b>Stirpe ${amici.length ? "accesa" : "spenta"}.</b> ${amici.length ? `La accende ${esc(amici[0])}.` : insieme ? `Prima deve entrare, in questo turno, un'altra Unità di razza ${esc(c.razza)}.` : `Serve un'altra Unità in campo di razza ${esc(c.razza)}.`}</p>`;
}
// Richiamo: una volta per turno la seconda Unità della stessa razza costa 1 gemma in meno e, con poche carte in mano, fa pescare
function pescaRichiamo(costo) {
  const max = P.regole.richiamo_mano, resto = P.io.mano.length - 1;      // tolta l'Unità che stai giocando
  if (max == null) return "";
  if (!P.io.mazzo) return " Non peschi: il mazzo è vuoto.";
  if (resto <= max) return "";                                          // lo dice già la prima riga
  if (resto === max + 1 && P.regole.attizzi && costo > 0) return " Peschi 1 carta solo se la paghi Attizzando.";
  return ` Non peschi: in mano te ne restano più di ${max}.`;
}
function richiamoHTML(el) {
  const id = el.dataset.mano;
  if (!id || !(id in P_costi) || !P || P.fine || !el.closest("#tavolo")) return "";
  const amica = P.io.unita.find((u) => CARTA[u.id].razza === CARTA[id].razza);
  const pesca = P.regole.richiamo_mano != null && P.io.mazzo && P.io.mano.length - 1 <= P.regole.richiamo_mano;
  return `<p class="scia-perche si"><b>Richiamo: adesso costa ${plurale(P_costi[id], "gemma", "gemme")}, 1 in meno${pesca ? ", e peschi 1 carta" : ""}.</b>${amica ? ` La chiama ${esc(nomeC(amica.id))}.` : ""}${pescaRichiamo(P_costi[id])}</p>`;
}
// un'Unità che, giocata adesso, sprecherebbe il suo effetto d'entrata
function avuotoHTML(el) {
  const xs = el.dataset.mano && attivo() ? P.azioni.filter((a) => a.gruppo === "gioca" && !a.eco && a.carta === el.dataset.mano) : [];
  return xs.length && xs.every((a) => a.vuota) ? '<p class="scia-perche"><b>Se la giochi adesso, il suo effetto d\'entrata non fa niente:</b> manca un bersaglio o una condizione del testo.</p>' : "";
}
function sciaAccesa(id, lato) {
  const prime = P_scarti[lato].slice(0, P_regole.scia || 1).map((x) => CARTA[x]?.tipo);
  return CARTA[id].scia.some((t) => prime.includes(t));
}
// perché la Scia di una carta è accesa o spenta, detto con le carte che la decidono
function sciaHTML(el) {
  const c = CARTA[el.dataset.card], lato = (el.dataset.ent || el.closest?.(".campo")?.id || "io").includes("avv") ? "avv" : "io";
  if (!c?.scia?.length || !P || P.fine || !el.closest("#tavolo")) return "";
  const prime = P_scarti[lato].slice(0, P_regole.scia || 1), si = sciaAccesa(c.id, lato), chi = lato === "io" ? "tuoi" : "suoi";
  return `<p class="scia-perche ${si ? "si" : ""}"><b>Scia ${c.scia.join(" o ")} ${si ? "accesa" : "spenta"}.</b> ${prime.length ? `In cima ai ${chi} Scarti: ${prime.map((x) => `${esc(nomeC(x))} (${esc(CARTA[x]?.tipo || "?")})`).join(", ")}.` : `I ${chi} Scarti sono vuoti.`}</p>`;
}
// pagare con una Cicatrice la mette in cima agli Scarti: può spegnere o accendere la Scia della Reazione che si gioca
function sciaPagando(id, cic) {
  if (!cic || !CARTA[id]?.scia?.length) return "";
  const prima = sciaAccesa(id, "io"), dopo = [cic, ...P_scarti.io].slice(0, P_regole.scia || 1).some((x) => CARTA[id].scia.includes(CARTA[x]?.tipo));
  return prima === dopo ? "" : `${esc(nomeC(cic))} va in cima agli Scarti: la Scia ${CARTA[id].scia.join(" o ")} ${dopo ? "si accende" : "si spegne"}.`;
}
// Fianco e Risonanza si leggono sul campo: la Risonanza è spenta se in questo turno è già scattata
const segniCombo = (c, risonata, stirpe) => (stirpe == null ? "" : `<span class="${stirpe ? "accesa" : "spenta"}" title="Stirpe ${stirpe ? "accesa" : "spenta: serve un'altra tua Unità della stessa razza"}">${ico("stirpe")}</span>`) + (c.fianco ? `<span title="Fianco: ${esc(nudo(c.fianco))}">${ico("fianco")}</span>` : "") + c.risonanza.map((t) => `<span class="risonanza ${risonata ? "spenta" : ""}" title="Risonanza ${t}: ${risonata ? "già scattata in questo turno" : "scatta quando giochi una carta di questo tipo"}">${ico("risonanza")}${ico(TIPO[t])}</span>`).join("");
const nudo = (t) => String(t).replace(/\*/g, "");
function voceReliquia(id, k, lato, risonata) {
  const c = CARTA[id];
  return { k: `${lato}:rel:${id}:${k}`, cl: `unita reliquia ${classeCol(c.colori)} ${sciaInGioco(c, lato)}`, dati: { card: id, ...(lato === "io" ? { rel: id } : {}) },
    html: `<div class="u-corpo"><div class="c-arte">${arte(figuraDi(c), c.razza)}</div><div class="u-segni">${segniCombo(c, risonata)}</div><div class="u-nome">${esc(c.nome)}</div></div>` };
}

const gemme = (n, max, cl) => `<span class="gemme ${cl} ${Math.max(n, max) > 4 ? "tante" : ""}">${Array.from({ length: Math.max(n, max) }, (_, i) => `<i class="${i < n ? "" : "vuota"}"></i>`).join("")}</span>`;

function pannelloLeader(g, nome, lato, prima) {
  const L = g.leader, tot = Math.max(L.vite_iniziali || CAT.valori_leader.vite, g.vite), perse = tot - g.vite;
  const primaVite = prima ? prima.vite : g.vite;
  const el = $(`#leader-${lato}`);
  el.className = `leader ${classeCol(L.colori)} ${L.pronto ? "" : "ruotato"} ${L.risvegliato ? "risvegliato" : ""} ${g.alle_corde ? "corde" : ""}`;
  Object.assign(el.dataset, { ent: `${lato}:L`, leader: L.id, risv: L.risvegliato ? "1" : "0" });
  const html = `<div class="l-quadro">${ritratto(L.id, perse, Math.max(0, primaVite - g.vite))}
      <div class="l-nome">${esc(breveL(L.id))}</div>
      <div class="l-forza" title="Forza del Leader">${ico("forza")}<b>${L.forza}</b></div><div class="l-tempra" title="Tempra: la difesa del Leader">${ico("tempra")}<b>${L.tempra}</b></div>
      ${L.pronto ? "" : `<div class="u-giro" title="Ruotato: ha già agito">${ico("rinnovo")}</div>`}</div>
    <div class="l-dati"><div class="l-riga1"><span class="l-giocatore">${esc(nome)}</span>${L.risvegliato ? '<span class="targa oro">Risvegliato</span>' : ""}${g.alle_corde ? '<span class="targa rossa">Alle Corde</span>' : ""}</div>
      <div class="vite" title="${g.vite} Vite, ${g.cicatrici.length} Cicatrici"><b class="v-num">${ico("vita")}${g.vite}</b>${'<i class="vita"></i>'.repeat(g.vite)}${g.cicatrici.map((s) => {
        const c = CARTA[s.id];
        return `<span class="cicatrice ${s.fresca ? "fresca" : ""} ${classeCol(c?.colori)}" data-card="${s.id}" ${lato === "io" ? `data-scar="${s.id}"` : ""} title="Cicatrice${s.fresca ? " fresca" : ""}: ${esc(nomeC(s.id))}">${c ? fig(figuraDi(c)) : ""}</span>`; }).join("")}</div>
      <div class="l-gemme"><span title="Brace: gemme da spendere in questo turno">${gemme(g.brace, 1, "brace")}<small>Brace <b>${g.brace}</b></small></span>
        <span title="Guardia: gemme per difenderti">${gemme(g.guardia, g.guardia_max, "guardia")}<small>Guardia <b>${g.guardia}</b></small></span></div>
      <div class="l-pile"><span title="Carte nel mazzo">${ico("mazzo")}${g.mazzo}</span><span title="Carte in mano">${ico("mano")}${g.mano_n}</span><button data-scarti="${lato}" data-eco-voce="${trTesto("Eco")}" title="Guarda gli Scarti">${ico("scarti")}${g.scarti.length}${cimaScarti(g)}</button></div>
      ${P?.fine ? "" : spiegaVite(g)}</div>`;
  if (el._h !== html) { el.innerHTML = html; el._h = html; }
}

// le prime carte degli Scarti accendono le Scie: si vede il loro tipo
const primeScarti = (g) => g.scarti.slice(-(P_regole.scia || 1)).reverse().map((id) => CARTA[id]).filter(Boolean);
const cimaScarti = (g) => (usaScia() ? primeScarti(g).map((c) => `<span class="cima" title="Accende le Scie: ${esc(c.nome)} (${esc(c.tipo)})">${ico(TIPO[c.tipo])}</span>`).join("") : "");
let _scia = null;
const usaScia = () => (_scia ??= CAT.carte.some((c) => c.scia?.length));

// Perché un colpo a segno può non togliere Vite: lo si dice accanto al Leader
function spiegaVite(g) {
  const Rg = P_regole, fresche = g.cicatrici.filter((c) => c.fresca).length;
  let t = "", rosso = false;
  if (g.alle_corde && fresche) t = "Una Cicatrice fresca lo salva fino a fine turno";
  else if (g.alle_corde) { t = "Il prossimo colpo a segno chiude la partita"; rosso = true; }
  else if (fresche >= Rg.saldo) t = `In questo turno non perde altre Vite`;
  return t ? `<p class="l-stato ${rosso ? "rosso" : ""}">${t}</p>` : "";
}
let P_eco = [], P_regole = { saldo: 2 }, P_forze = {}, P_costi = {}, P_scarti = { io: [], avv: [] };      // Scarti dalla cima in giù

function disponiMano(mano, prime) {
  const visti = {}, n = mano.length;
  riconcilia($("#mano"), mano.map((id, k) => {
    visti[id] = (visti[id] || 0) + 1;
    const off = k - (n - 1) / 2;
    return { k: `${id}/${visti[id]}`, cl: `in-mano ${CARTA[id]?.scia?.length ? (CARTA[id].scia.some((t) => prime.includes(t)) ? "scia-si" : "scia-no") : ""} ${P_eco.includes(id) ? "fa-eco" : ""}`, dati: { mano: id, card: id, spiega: "1" }, html: cartaHTML(id).replace(` data-card="${id}"`, "").replace(/<div class="c-forza" title="Forza"><b>\d+/, (x) => (P_forze[id] ? `<div class="c-forza su" title="La Forza con cui entrerebbe adesso"><b>${P_forze[id]}` : x)).replace(/<div class="c-costo" title="Costo"><b>\d+/, (x) => (id in P_costi ? `<div class="c-costo meno" title="Con Richiamo costa 1 gemma in meno"><b>${P_costi[id]}` : x)) + '<i class="zona"></i>',
      stile: `--o:${off};--n:${Math.max(n, 1)};z-index:${k + 1}` };
  }));
  $$("#mano .nata").forEach((el, k) => { el.classList.remove("nata"); muovi(el, [{ translate: "40vw -10vh", rotate: "25deg", opacity: 0 }, { translate: "0 0", rotate: "0deg", opacity: 1 }], 420, { delay: k * 60 * ritmo(), fill: "backwards" }); });
}

function disegna(p, scelte, prima = P) {
  P_eco = p.risuonano || [];
  P_regole = p.regole; P_forze = p.io.forza_mano || {}; P_costi = p.io.costo_mano || {}; P_scarti = { io: [...p.io.scarti].reverse(), avv: [...p.avversario.scarti].reverse() };
  mira = null; chiudiMenu(); nascondiAnteprima();
  const stesso = prima && prima.io ? prima : null;
  pannelloLeader(p.avversario, p.nomi.avversario, "avv", stesso && stesso.avversario);
  pannelloLeader(p.io, p.nomi.io, "io", stesso && stesso.io);
  $("#mano-avv").innerHTML = retroHTML().repeat(p.avversario.mano_n);
  for (const [lato, g] of [["avv", p.avversario], ["io", p.io]]) {
    const el = $(`#campo-${lato}`), voci = [...g.unita.map((u) => voceUnita(u, lato)), ...g.reliquie.map((id, k) => voceReliquia(id, g.reliquie.slice(0, k).filter((x) => x === id).length, lato, g.reliquie_risonate?.includes(id)))];
    el.style.setProperty("--posti", Math.max(4, g.unita.length + g.reliquie.length * 0.75));
    riconcilia(el, voci);
    el.classList.toggle("vuoto", !voci.length);
  }
  disponiMano(p.io.mano, primeScarti(p.io).map((c) => c.tipo));
  $("#centro").innerHTML = centroHTML(p);
  $("#rotta").innerHTML = rottaHTML(p);
  if (p.log) disegnaRacconto(p.log);
  const mio = scelte && p.tocca_a_te && !p.fine, main = mio && p.fase === "main" && !p.bersaglio;
  const b = $("#fine-turno"), turno = `${partitaId}/${p.round}/${!!p.attivo_sei_tu}`;
  if (turno !== turnoVisto) { turnoVisto = turno; turnoDa = performance.now(); }
  b.className = main ? "pronto" : ""; b.disabled = !main && !p.fine;
  b.innerHTML = p.fine ? "Esito" : main ? "Fine turno" : mio ? "Scegli" : p.attivo_sei_tu ? "Attendi" : "Turno avversario";
  if (p.fine) b.onclick = () => mostraFine(p); else b.onclick = fineTurno;
  const cb = p.combattimento;
  $("#indietro").classList.toggle("nascosto", !(scelte && p.puoi_annullare && !cb && p.fase !== "brucia"));
  $("#tavolo").classList.toggle("mio-turno", !!p.attivo_sei_tu);
  segnaAttizzo(false);
  $("#attizza").classList.toggle("nascosto", tattile() || !(main && p.azioni.some((a) => a.attizza)));
  // una carta degli Scarti si può giocare con Eco: lo dice il mazzetto, e sul computer anche un tasto
  const conEco = main && ecoAdesso(p).length > 0;
  $("#eco").classList.toggle("nascosto", tattile() || !conEco);
  $("#leader-io [data-scarti]")?.classList.toggle("con-eco", !!conEco);
  // evidenze
  if (cb) { entita(cb.attacca_tu ? "io" : "avv", cb.att_ref)?.classList.add("attacca"); entita(cb.attacca_tu ? "avv" : "io", cb.bersaglio_ref ?? "L")?.classList.add("bersaglio"); }
  if (mio) {
    const int = intenzioni(p.azioni);
    $$("[data-ent],[data-mano],[data-scar],[data-rel]").forEach((el) => { const x = int[chiaveEl(el)]; if (x) el.classList.add(Object.values(x).every((s) => s.gruppo === "spezza" || s.opts[0].sola) ? "spezzabile" : "giocabile"); });
  }
  daTastiera();
  disegnaFoglio(p, mio);
  if (p.bersaglio && mio) {
    if (["recupero", "cicatrice", "scarto"].includes(p.bersaglio.tipo)) sceltaRecupero(p.bersaglio);
    else iniziaMira({ titolo: `Effetto di ${nomeC(p.bersaglio.fonte) || "una carta"}`, obbligo: true, opts: p.bersaglio.cands.map((c) => ({ bersaglio: c, trigger: true })) });
  }
  freccia();
}

const PASSI = ["Attacco", "Opposizione", "Gemme", "Parata", "Scontro"];
const CON_FIANCO = ["Attacco", "Fianco", ...PASSI.slice(1)];
// in due, mentre si aspetta: che cosa sta decidendo l'altro
const ATTENDE = { fianco_att: "decide se chiamare un Fianco", fianco_def: "decide se chiamare un Fianco", oppose: "decide se opporsi", oppose_after: "decide se opporsi", impeto: "decide quante gemme mettere", pugno_att: "decide quante gemme mettere", risposta: "sceglie la difesa", pugno_def: "sceglie la difesa" };
const PASSO = { oppose: 1, oppose_after: 1, impeto: 2, pugno_att: 2, risposta: 3, pugno_def: 3 };
function centroHTML(p) {
  const cb = p.combattimento;
  if (!cb) return `<div class="stato-turno"><b>${p.fine ? (p.fine.hai_vinto ? "Hai vinto" : "Partita finita") : p.attivo_sei_tu ? "Il tuo turno" : `Turno di ${esc(p.nomi.avversario)}`}</b>
    <span>${p.fine ? esc(p.fine.motivo) : `<i class="c-round">Round ${p.round}. </i>` + (p.tocca_a_te ? (p.bersaglio ? "Scegli il bersaglio" : !p.azioni.length || p.azioni.some((a) => a.gruppo !== "turno") ? (p.round === 1 ? "Gioca carte o passa: nel round 1 nessuno attacca" : "Gioca carte, attacca o passa") : p.round === 1 ? "Nel round 1 nessuno attacca: passa il turno" : "Nessuna mossa: passa il turno") : "Sta scegliendo")}</span></div>`;
  const una = (t) => t.replace(/\b1 gemme/, "1 gemma").replace(/^(?=\d)/, "da ").replace("Forza stampata", "Forza").replace(/ del Leader$/, "");
  const c = cb.conto, parti = (xs) => xs.map((x) => `${x.v == null ? "" : `${x.v < 0 ? "−" : "+"}${Math.abs(x.v)} `}${esc(una(x.t))}`).join(", ").replace(/^\+/, "");
  const passi = p.regole.fianco ? CON_FIANCO : PASSI, passo = /^fianco/.test(p.fase) ? 1 : PASSO[p.fase] ? PASSO[p.fase] + (p.regole.fianco ? 1 : 0) : 0, me = p.io.leader.id, lui = p.avversario.leader.id;
  const chi = (ref, testo, mio) => (ref === "L" || ref == null ? breveL(mio ? me : lui) + (me === lui ? (mio ? " (tu)" : " (avversario)") : "") : pulito(testo));
  return `<div class="duello"><div class="d-lato att"><span>${esc(chi(cb.att_ref, cb.attaccante, cb.attacca_tu))}</span>${c ? `<b>${c.fa}</b><small>${parti(c.att)}</small>` : ""}</div>
    <ol class="passi">${passi.map((x, i) => `<li class="${i < passo ? "fatto" : i === passo ? "ora" : ""}">${x}</li>`).join("")}</ol>${!p.tocca_a_te && !p.fine && ATTENDE[p.fase] && !stato.giocatori.some((g) => g.ia) ? `<p class="attende">${esc(p.nomi.avversario)} ${ATTENDE[p.fase]}</p>` : ""}
    <div class="d-lato dif"><span>${esc(chi(cb.bersaglio_ref, cb.bersaglio, !cb.attacca_tu))}</span>${c ? `<b>${c.db}</b><small>${parti(c.dif)}</small>` : ""}</div></div>`;
}

// la rotta dei round: a che punto è la partita e quando arriva il Crepuscolo
function rottaHTML(p) {
  const cr = p.regole.crepuscolo, fine = Math.max(cr + 1, p.round), ma = p.regole.marea;
  let s = "";
  for (let r = 1; r <= Math.min(fine, p.regole.round_max || fine); r++) s += `<i class="${r < p.round ? "fatto" : r === p.round ? "ora" : ""} ${r >= cr ? "tramonto" : ma && r >= ma ? "marea" : ""}"></i>`;
  const m = cr - p.round;
  return `<p><b>Round ${p.round}</b> <span>${p.round >= cr ? "è Crepuscolo" : m <= 3 ? `Crepuscolo fra ${m}` : ma && p.round >= ma ? `Marea: gemme d'attacco +${p.regole.forza_gemma}` : ma && ma - p.round <= 2 ? `Marea fra ${ma - p.round}` : ""}</span></p><div class="rotta">${s}</div>`;
}

const CAPITOLO = { paga_cicatrice: "vite-e-cicatrici", rimargina: "vite-e-cicatrici", vita: "vite-e-cicatrici", ignorata: "vite-e-cicatrici", risveglio: "il-leader", scontro: "lattacco", oppone: "lattacco", attacco: "lattacco" };
function raccontoHTML(log) {
  return log.map((l) => `<div class="v-${l.t} ${l.chi || ""}">${esc(l.testo)}${CAPITOLO[l.t] ? ` <button class="perche" data-capitolo="${CAPITOLO[l.t]}" title="Leggi la regola" aria-label="Leggi la regola">?</button>` : ""}</div>`).join("");
}
function disegnaRacconto(log) {
  const el = $("#racconto");
  el.innerHTML = raccontoHTML(log);
  el.scrollTop = el.scrollHeight;
}

// ------------------------------------------------------------------ il foglio delle decisioni
// i numeri e l'esito a parole: li calcola il server con le regole del motore, dal punto di vista di chi sceglie
const verdetto = (a) => (a.fa == null ? "" : `<small class="${(a.esito ? a.esito.colpo : a.fa >= a.db) ? "colpo" : "parato"}">${a.fa} contro ${a.db}</small><em>${a.esito ? esc(a.esito.t) : ""}</em>`);
const plurale = (n, uno, tanti) => `${n} ${n === 1 ? uno : tanti}`;
function aiuto(k) {
  const a = REGOLE && REGOLE.aiuti[k];
  return a && PREF.aiuti && P?.azioni?.length !== 1 && !Guida.attiva && !(piccolo() && P?.round > 3) ? `<p class="aiuto">${conGlossario(a.testo)} <button class="link" data-capitolo="${a.capitolo}">Regola</button></p>` : "";
}
let detto = "";                                             // la partita in cui si è già spiegato perché non ci si può difendere
// l'attacco al Leader è già fermo e chi attacca non può farlo crescere: la risposta che non spende niente va avanti da sola
function sicura(p) {
  const cb = p.combattimento;
  if (!cb || cb.attacca_tu || p.guida) return null;
  if (p.fase === "fianco_def" && p.azioni.every((a) => a.sorgente == null || a.vuota)) return p.azioni.find((a) => a.sorgente == null);
  if (cb.bersaglio_ref != null) return null;
  const niente = p.azioni.find((a) => (p.fase === "fianco_def" ? a.sorgente == null : a.gruppo === "parata" && !a.n && !a.carta));
  if (!niente || niente.fa == null || niente.fa >= niente.db) return null;
  if (p.fase === "fianco_def") return p.avversario.brace ? null : niente;
  return ["pugno_def", "risposta"].includes(p.fase) && cb.gemme_attacco != null && p.azioni.every((a) => a.gruppo === "parata" && !a.carta) ? niente : null;
}
function daSolo(attesa, scelta = null) {
  const qui = `${partitaId}/${P.versione}`;                 // P è un oggetto nuovo a ogni risposta del server
  if (autoMossa === qui) return;
  autoMossa = qui;
  setTimeout(function via() {
    if (`${partitaId}/${P?.versione}` !== qui || !$("#tavolo")) return;
    if (!attivo() || $("dialog")) return setTimeout(via, 300);
    manda(scelta ? P.azioni.find((a) => a.i === scelta.i) || P.azioni[0] : P.azioni[0]);
  }, attesa);
}
function disegnaFoglio(p, mio) {
  const f = $("#foglio");
  f.className = "nascosto";
  f.innerHTML = "";
  spazioFoglio();
  if (!mio) return;
  const attacco = p.fase === "pugno_att" || p.fase === "impeto";     // senza gemme c'è una sola scelta: il pannello serve solo ad avvisare che fallisce
  // il turno lo chiude sempre chi gioca, anche quando gli resta solo «Fine turno»
  const inutile = p.fase !== "main" && p.azioni.length === 1 && !p.guida?.lezioni.length && (!attacco || p.azioni[0].esito?.colpo);
  // niente da decidere e niente da imparare: si va avanti senza aprire il pannello
  const ovvia = sicura(p);
  if (ovvia) return daSolo(700, ovvia);
  if (inutile && !(!attacco && PREF.aiuti && detto !== partitaId && p.io.mano.some((id) => CARTA[id].tipo === "Reazione"))) return daSolo(p.guida ? 900 : 300);
  const az = p.azioni, b = (a, dentro, cl = "", con = "", via = false) => `<button class="scelta ${a.bloccata ? "bloccata" : cl} ${via ? "nascosto" : ""}" data-con="${con}" data-i="${a.i}" ${a.carta ? `data-card="${a.carta}"` : ""}>${dentro}</button>`;
  let h = "";
  if (p.fase === "pugno_att" || p.fase === "impeto") {
    // con tante scelte si segna la prima che va a segno, così non si leggono tutte
    const basta = !p.guida && PREF.aiuti && az.length > 3 ? az.find((a) => a.esito?.colpo) : null;
    const zero = az.find((a) => !a.n), oltre = (a) => (zero && a.fa != null ? a.fa - zero.fa - a.n * p.regole.forza_gemma : 0);
    h = `<h3>Quante gemme metti nell'attacco?</h3><div class="scelte">${az.map((a) => b(a, `<b>${a.n}</b>${gemme(a.n, 0, "brace")}${verdetto(a)}${oltre(a) ? `<i>abilità ${oltre(a) > 0 ? "+" : "−"}${Math.abs(oltre(a))}</i>` : ""}`, a === basta ? "buona" : "")).join("")}</div>
      <p class="nota">Hai ${plurale(p.io.brace, "gemma", "gemme")}: quelle che tieni servono per altre carte o diventano Guardia. ${p.avversario.guardia ? `Chi difende ha ${p.avversario.guardia} di Guardia: può aggiungere fino a +${p.avversario.guardia * p.regole.parata}` : "Chi difende non ha Guardia"}${p.avversario.guardia ? (p.avversario.mano_n ? ", o giocare una Reazione." : ".") : az.some((a) => / salvo Reazioni/.test(a.esito?.t)) ? (p.avversario.cicatrici.length ? ", ma una sua Cicatrice dritta può pagare una Reazione." : ", ma potrebbe avere una Reazione gratuita.") : "."}</p>`;
  } else if (p.fase === "pugno_def" || p.fase === "risposta") {
    const gruppi = new Map();
    for (const a of az.filter((x) => x.gruppo === "parata")) { const k = a.carta ? `${a.carta}|${a.da}` : ""; if (!gruppi.has(k)) gruppi.set(k, []); gruppi.get(k).push(a); }
    // un modo di difendersi per linguetta: Guardia, ogni Reazione, ogni Reliquia da spezzare
    const difese = [...gruppi], regge = (a) => a.fa != null && !(a.esito ? a.esito.colpo : a.fa >= a.db);
    const scelta = p.guida ? 0 : Math.max(0, difese.findIndex(([, xs]) => xs.some(regge)));      // si apre sulla prima difesa che regge
    const paganti = (xs) => [...new Set(xs.map((a) => a.paga_cicatrice || ""))].sort();
    // se per reggere serve la Cicatrice che paga, si apre già su quella
    const paga = (xs) => (!p.guida && paganti(xs).find((c) => xs.some((a) => (a.paga_cicatrice || "") === c && regge(a)))) || paganti(xs)[0];
    const dettaglio = (a) => `${a.da === "relic" ? `La spezzi${a.costo ? "" : ", gratis"}: ${testoCarta(a.effetto)}` : testoCarta(CARTA[a.carta].testo.replace(/^Reazione\.\s*/, "").replace(/\s*\*\*Cenere:\*\*.*$/s, ""))}`;
    const inerme = az.length === 1 && !az[0].n && !az[0].carta;
    const reaz = p.io.mano.filter((id) => CARTA[id].tipo === "Reazione").length;
    h = `<h3>${!inerme ? "Come ti difendi?" : reaz ? `Hai ${plurale(reaz, "Reazione", "Reazioni")}, ma ora non puoi giocarl${reaz === 1 ? "a" : "e"}` : "Non hai Guardia né Reazioni da usare"}</h3>
      ${inerme ? (reaz && PREF.aiuti ? '<p class="nota">Le gemme che avanzi a fine turno diventano Guardia: la prossima volta tienine qualcuna.</p>' : "") : `<p class="f-riepilogo">${ico("vita")}${plurale(p.io.vite, "Vita", "Vite")} ${gemme(1, 0, "guardia")}${p.io.guardia} di Guardia</p>`}${gruppi.size > 1 ? `<div class="difese" role="tablist">${difese.map(([k, xs], n) => `<button role="tab" data-dif="${n}" aria-selected="${n === scelta}">${ico(k ? TIPO[CARTA[xs[0].carta].tipo] : "tempra")}<span>${k ? esc(nomeC(xs[0].carta)) : "Solo Guardia"}<small>${{ scar: "dalle Cicatrici", relic: "da spezzare", hand: "Reazione" }[xs[0].da] || ""}</small></span>${xs.some(regge) ? '<b title="Può fermare l\'attacco">✓</b>' : ""}</button>`).join("")}</div>` : ""}
      ${difese.map(([k, xs], n) => `<div class="difesa ${n === scelta ? "" : "nascosto"}" data-pan="${n}">${k ? `<p class="d-testo" data-card="${xs[0].carta}">${dettaglio(xs[0])}</p>${xs[0].da !== "relic" && p.accendono?.[xs[0].carta] ? `<p class="d-accende">${ico("risonanza")}Fa risuonare ${p.accendono[xs[0].carta].map((x) => esc(nomeC(x))).join(" e ")}</p>` : ""}` : ""}${paganti(xs).length > 1 || xs[0].paga_cicatrice ? `<div class="paganti"><span>Una Cicatrice paga 1 gemma?</span>${paganti(xs).map((c) => `<button data-paga="${c}" ${c ? `data-card="${c}"` : ""} aria-pressed="${c === paga(xs)}">${c ? esc(nomeC(c)) : "No"}</button>`).join("")}</div><p class="nota nota-scia">${sciaPagando(k && xs[0].carta, paga(xs))}</p>` : ""}<div class="scelte">${xs.map((a) => b(a, `${a.n || !k ? `<b>${a.n}</b>` : `<b class="parola">${a.da === "relic" ? "Spezza" : "Gioca"}</b>`}${a.n ? gemme(a.n, 0, "guardia") : `<span>${inerme ? "Avanti" : k ? "senza gemme" : "niente"}</span>`}${verdetto(a)}`, regge(a) ? "buona" : "", a.paga_cicatrice || "", (a.paga_cicatrice || "") !== paga(xs))).join("")}</div></div>`).join("")}
      ${az.some((a) => a.gruppo === "opposizione") ? '<p class="nota">Oppure tocca una tua Unità per opporla.</p>' : ""}${gruppi.size > 2 ? "" : aiuto("parata")}`;
  } else if (p.fase === "oppose" || p.fase === "oppose_after") {
    const xs = az.filter((a) => a.gruppo === "opposizione"), reazioni = p.io.mano.filter((id) => CARTA[id].tipo === "Reazione").length;
    h = `<h3>Vuoi opporre un'Unità?</h3><p class="f-riepilogo">${ico("vita")}${plurale(p.io.vite, "Vita", "Vite")} ${gemme(1, 0, "guardia")}${p.io.guardia} di Guardia${reazioni ? ` · ${plurale(reazioni, "Reazione", "Reazioni")} in mano` : ""}</p><div class="scelte larghe">${xs.map((a) => (a.sorgente == null ? b(a, `<b>No</b><span>${p.combattimento?.bersaglio_ref != null ? "il colpo va al bersaglio" : p.io.vite || p.io.cicatrici.some((c) => c.fresca) ? "il colpo va al tuo Leader" : "se il colpo passa, perdi la partita"}</span>${verdetto(a)}`) : b(a, `<span>${esc(pulito(a.testo.replace(/^Opponi /, "")))}</span>${verdetto(a)}`))).join("")}</div>${p.fase === "oppose" && p.avversario.brace ? `<p class="nota">Dopo la tua scelta l'attacco può ancora crescere: ${esc(p.nomi.avversario)} ha ${plurale(p.avversario.brace, "gemma", "gemme")}.</p>` : ""}${aiuto("opposizione")}`;
  }
  else if (p.fase === "fianco_att" || p.fase === "fianco_def") {
    const conto = (a) => (a.fa == null ? "" : `<small>${a.fa} contro ${a.db}, prima delle gemme</small>`);
    h = `<h3>${p.fase === "fianco_att" ? "Chiami un Fianco?" : "Rispondi con un Fianco?"}</h3><p class="nota">Un'altra tua Unità Pronta si ruota e aiuta ${p.fase === "fianco_att" ? "chi attacca" : "chi difende: poi però non può opporsi"}.</p>
      <div class="scelte larghe elenco">${az.map((a) => (a.sorgente == null ? b(a, `<b>No</b>${conto(a)}`) : b({ ...a, carta: null }, `<span><b>${esc(nomeC(a.carta))}</b> ${testoCarta(p.fase === "fianco_def" ? a.effetto.replace(/;\s*nel tuo turno,[^;]*$/, ".") : a.effetto)}${a.vuota ? "<i class=\"a-vuoto\">Adesso non farebbe niente</i>" : ""}</span>${conto(a)}`, a.vuota ? "vuota" : ""))).join("")}</div>`;
  } else if (p.fase === "brucia") {
    h = `<h3>Quale carta Attizzi${p.in_gioco ? ` per giocare ${esc(nomeC(p.in_gioco))}` : ""}?</h3><p class="nota">Va negli Scarti e paga 1 gemma. Quelle con Cenere fanno anche qualcosa.</p>
      <div class="scelte larghe elenco">${[...az].sort((x, y) => (!!y.effetto && !y.vuota) - (!!x.effetto && !x.vuota)).map((a) => b({ ...a, carta: null }, `<span><b>${esc(nomeC(a.carta))}</b> ${a.effetto ? `<em class="cenere ${a.vuota ? "spenta" : ""}">Cenere: ${testoCarta(a.effetto)}${a.vuota ? " Adesso non farebbe niente." : ""}</em>` : ""}</span>`, a.effetto && !a.vuota ? "" : "semplice")).join("")}</div>`;
  }
  if (!h) return;
  f.innerHTML = h + (p.puoi_annullare ? '<button class="link" id="ripensaci">Torna indietro</button>' : "");
  f.className = "foglio";
  spazioFoglio();
  fuocoSu($$(".scelta:not(.bloccata)", f).find((x) => x.offsetWidth));
  // una sola possibilità non è una scelta: si mostra un momento e si va avanti da soli
  // la prima volta che una Reazione in mano resta bloccata lo si legge con calma: si prosegue con «Avanti»
  if (inutile) { if (attacco) daSolo(2200); else detto = partitaId; }
  $$("[data-dif]", f).forEach((x) => (x.onclick = (e) => {
    e.stopPropagation();
    $$("[data-dif]", f).forEach((y) => y.setAttribute("aria-selected", y === x));
    $$("[data-pan]", f).forEach((y) => y.classList.toggle("nascosto", y.dataset.pan !== x.dataset.dif));
    suono("clic"); spazioFoglio(); Guida.disponi();
  }));
  $$("[data-paga]", f).forEach((x) => (x.onclick = (e) => {
    e.stopPropagation();
    const pan = x.closest("[data-pan]");
    $$("[data-paga]", pan).forEach((y) => y.setAttribute("aria-pressed", y === x));
    $$(".scelta", pan).forEach((y) => y.classList.toggle("nascosto", y.dataset.con !== x.dataset.paga));
    $(".nota-scia", pan).textContent = sciaPagando($("[data-card]", pan)?.dataset.card, x.dataset.paga);
    suono("clic"); spazioFoglio(); Guida.disponi();
  }));
  if ($("#ripensaci")) $("#ripensaci").onclick = () => agisci("/api/annulla");
  $$("[data-i]", f).forEach((x) => (x.onclick = (e) => { e.stopPropagation(); const a = az.find((y) => y.i === +x.dataset.i); if (a) manda(a); }));
}

// il foglio sale dal basso: il tavolo si stringe, così le carte di cui parla restano visibili
function spazioFoglio() {
  const t = $("#tavolo"), f = $("#foglio"), c = $("#campo-io");
  t.style.setProperty("--foglio", "0px"); t.classList.remove("alzato");
  const rac = $("#racconto"); setTimeout(() => (rac.scrollTop = rac.scrollHeight), 240);      // il foglio stringe anche il registro
  t.classList.toggle("di-lato", coricato() && !f.classList.contains("nascosto"));
  if (f.classList.contains("nascosto")) return;
  if (coricato()) { setTimeout(() => P && P.combattimento && freccia(), 230); return; }          // il foglio sta di fianco al tavolo, non sotto
  // le tue Unità devono restare visibili; se l'altezza basta si alza anche la mano, per scegliere guardando le carte
  const unita = f.offsetHeight + 6 - (innerHeight - R(c).bottom), mano = !piccolo() ? Math.min(f.offsetHeight + 12, innerHeight - 600) : 0;
  t.style.setProperty("--foglio", Math.max(0, unita, mano) + "px");
  t.classList.toggle("alzato", !piccolo());
  setTimeout(() => P && P.combattimento && freccia(), 230);      // il tavolo ha finito di stringersi
}

// ------------------------------------------------------------------ intenzioni: dalle azioni legali ai gesti
const chiaveEl = (el) => el.dataset.mano ? `mano:${el.dataset.mano}` : el.dataset.scar ? `scar:${el.dataset.scar}` : el.dataset.rel ? `rel:${el.dataset.rel}` : el.dataset.ent;
function chiaveAzione(a) {
  if (a.gruppo === "gioca") return `${a.eco ? "eco" : "mano"}:${a.carta}`;
  if (a.gruppo === "attizza") return `mano:${a.carta}`;
  if (a.gruppo === "spezza") return `rel:${a.carta}`;
  if (a.gruppo === "rimargina") return `scar:${a.carta}`;
  return a.sorgente != null ? `io:${a.sorgente}` : null;
}
// una voce di una carta con scelta, corta quanto basta per un tasto: le condizioni si leggono sulla carta
const breve = (t) => t.replace(/\s*\*\([^)]*\)\*/g, "").replace(/\.$/, "").replace(/^Se il tuo mazzo non è vuoto, (.)/, (_, x) => x.toUpperCase());
function intenzioni(azioni) {
  const out = {};
  for (const a of azioni) {
    const k = chiaveAzione(a);
    if (!k || a.bloccata) continue;
    const base = pulito(a.testo.split("→")[0].split(" · paghi")[0]).trim();
    const sub = (a.gruppo === "abilita" ? `abilita:${base}` : a.gruppo) + (a.modo ? `|${a.modo}` : "") + (a.pagamento ? `|${a.pagamento}` : "");
    const m = a.gruppo === "gioca" ? a.costo : null;
    const paga = (a.pagamento || "").replace(/(, )?Attizzi una carta al posto di 1 gemma/, "");      // lo dice già «Gioca Attizzando»
    const titolo = ({ gioca: `Gioca${a.eco ? " con Eco" : ""}${a.attizza ? " Attizzando" : ""}${m != null ? ` (${m} ${m === 1 ? "gemma" : "gemme"})` : ""}${a.modo ? `: ${breve(a.modo)}` : ""}${a.congedo != null ? " al posto di una tua Unità" : ""}`, spezza: `Spezza e perdi la Reliquia: ${a.effetto}${a.vuota ? " Ora però non c'è niente da riprendere." : ""}`, attacca: "Attacca", attizza: a.sola ? `Attizza senza giocarla${a.effetto ? `: ${a.effetto}` : ": va negli Scarti e basta."}${a.vuota ? " Adesso non farebbe niente." : ""}` : `Attizza ${nomeC(a.carta)}`, rimargina: `Rimargina${/(\d+) Brace/.test(a.testo) ? ` (${plurale(+a.testo.match(/(\d+) Brace/)[1], "gemma", "gemme")})` : ""}: torna in mano`, opposizione: "Opponi" }[a.gruppo] || base.replace(/^⟳ .*?\((\d+) Brace\):?\s*/, (_, n) => `Usa l'abilità${+n ? ` (${n} Brace)` : ""}: `).replace(/: $/, ""))
      + (paga ? `, ${pulito(paga)}` : "");
    out[k] ||= {};
    (out[k][sub] ||= { titolo, gruppo: a.gruppo, opts: [], da: k, paga: a.paga }).opts.push(a);
  }
  return out;
}
let ecoDetta = null;                                         // «fa Eco» arriva un fotogramma prima di «gioca»
let attizzo = false;                                         // sul computer: la prossima carta la paghi anche Attizzandone un'altra
function segnaAttizzo(si) { attizzo = si; const b = $("#attizza"); b.setAttribute("aria-pressed", si); b.textContent = si ? "Scegli la carta da giocare" : "Attizza"; }
function gesti(el) {
  const subs = attivo() ? Object.values(intenzioni(P.azioni)[chiaveEl(el)] || {}) : [];
  if (tattile() || !subs.some((s) => s.opts[0].attizza)) return subs;
  const x = subs.filter((s) => s.gruppo !== "gioca" || !!s.opts[0].attizza === attizzo);
  return x.some((s) => s.gruppo === "gioca") ? x : subs;
}

function clicTavolo(e) {
  if (trascina?.mosso) return;
  const sc = e.target.closest("[data-scarti]");
  if (sc) return mostraScarti(sc.dataset.scarti);
  if (e.target.closest("button,#foglio")) return;
  let el = e.target.closest("[data-scar],[data-mano],[data-ent],[data-card]");
  // nella partita guidata tutto il pannello vale come il Leader illuminato, Cicatrici comprese
  const pan = Guida.attiva && el?.closest(".leader.giocabile,.leader.bersagliabile");
  if (pan && !el.classList.contains("giocabile")) el = pan;
  if (!el) return mira ? annullaMira() : chiudiMenu();
  if (mira) {
    const ent = el.closest("[data-ent]"), k = ent && ent.dataset.ent;
    const o = mira.opts.find((x) => x.bersaglio && `${x.bersaglio.lato}:${x.bersaglio.uid}` === k);
    if (o) return o.trigger ? agisci("/api/bersaglio", { versione: P.versione, uid: o.bersaglio.uid }) : manda(o);
    return annullaMira();
  }
  const subs = gesti(el);
  if (tattile()) return apriScheda(el, subs);
  if (!subs.length) { const m = attivo() && percheNo(el); return m ? avviso(m) : undefined; }
  if (subs.length === 1 && subs[0].gruppo !== "spezza" && !subs[0].opts[0].sola && !(Guida.attiva && subs[0].opts[0].cicatrice)) return eseguiSub(subs[0]);
  apriMenu(el, subs);
}

function eseguiSub(sub) {
  chiudiMenu();
  if (["opposizione", "fianco", "attizza"].includes(sub.gruppo) || (sub.opts.length === 1 && !sub.opts[0].bersaglio)) return manda(sub.opts[0]);
  if ((tattile() || sub.gruppo === "attacca") && sub.opts.length === 1 && sub.opts[0].congedo == null) return manda(sub.opts[0]);
  iniziaMira(sub);
}

// le cose che si possono toccare si raggiungono anche con Tab, e Invio le sceglie
// chi gioca da tastiera trova il fuoco già sulla prossima scelta; col mouse o col dito il fuoco resta dov'è
let coiTasti = false;
addEventListener("keydown", (e) => { if (["Tab", "Enter", " "].includes(e.key)) coiTasti = true; }, true);
addEventListener("pointerdown", () => (coiTasti = false), true);
const fuocoSu = (el) => { if (coiTasti && el && !$("dialog")) el.focus({ preventScroll: true }); };
function daTastiera() {
  $$("#tavolo [tabindex]").forEach((x) => { x.removeAttribute("tabindex"); x.removeAttribute("role"); x.removeAttribute("aria-label"); });
  $$("#tavolo :is(.giocabile, .spezzabile, .bersagliabile)").forEach((x) => {
    x.tabIndex = 0; x.setAttribute("role", "button");
    x.setAttribute("aria-label", `${nomeC(x.dataset.mano || x.dataset.scar || x.dataset.rel || x.dataset.card || x.dataset.leader)}${x.classList.contains("bersagliabile") ? ", bersaglio" : ""}`);
  });
}

function iniziaMira(sub) {
  mira = sub;
  $$(".bersagliabile").forEach((x) => x.classList.remove("bersagliabile"));
  for (const o of sub.opts) if (o.bersaglio) entita(o.bersaglio.lato, o.bersaglio.uid)?.classList.add("bersagliabile");
  $("#tavolo").classList.add("in-mira");
  daTastiera();
  Guida.disponi();
  if (sub.muto) return;
  const f = $("#foglio");
  f.className = "foglio basso";
  const testo = sub.obbligo && P.bersaglio?.testo ? `<p class="nota">${testoCarta(P.bersaglio.testo)}</p>` : "";
  f.innerHTML = `<h3>${esc(sub.titolo.replace(/\.$/, "").replace(/\*\(.*?\)\*\s*/g, ""))}${sub.opts[0]?.congedo != null ? ": scegli chi va negli Scarti" : ": scegli il bersaglio"}</h3>${testo}${sub.obbligo ? "" : '<button class="btn" id="lascia">Annulla</button>'}`;
  spazioFoglio();
  if ($("#lascia")) $("#lascia").onclick = annullaMira;
  fuocoSu($("#tavolo .bersagliabile"));
}
function annullaMira() {
  if (!mira || mira.obbligo) return;
  mira = null;
  $$(".bersagliabile").forEach((x) => x.classList.remove("bersagliabile"));
  $("#tavolo")?.classList.remove("in-mira");
  Guida.disponi();
  if (P) disegnaFoglio(P, attivo() && P.tocca_a_te && !P.fine);
  freccia();
}

function chiudiMenu() { $("#menu-azioni")?.remove(); $$(".pagherebbe").forEach((x) => x.classList.remove("pagherebbe")); }
function apriMenu(el, subs) {
  chiudiMenu(); nascondiAnteprima();
  const m = nodo('<div id="menu-azioni"></div>');
  for (const s of subs) m.append(tastoSub(s));
  document.body.append(m);
  const r = R(el);
  m.style.left = Math.max(8, Math.min(innerWidth - m.offsetWidth - 8, r.left + r.width / 2 - m.offsetWidth / 2)) + "px";
  m.style.top = Math.max(8, r.top - m.offsetHeight - 8) + "px";
  fuocoSu($("button", m));
}
function tastoSub(s, dopo) {
  const b = nodo(`<button class="btn ${s.gruppo === "attacca" || (s.gruppo === "gioca" && !s.opts[0].attizza) ? "pieno" : ""}"><span>${testoCarta(s.titolo)}</span></button>`);
  b.onclick = (e) => { e.stopPropagation(); if (dopo) dopo(); if (s.fai) s.fai(); else eseguiSub(s); };
  b.onmouseenter = () => (s.paga || []).forEach((u) => entita(u.lato, u.uid)?.classList.add("pagherebbe"));
  b.onmouseleave = () => $$(".pagherebbe").forEach((x) => x.classList.remove("pagherebbe"));
  return b;
}

// la carta da vicino, con quello che ci puoi fare: è il modo principale di giocare col dito
function apriScheda(el, subs = attivo() ? Object.values(intenzioni(P.azioni)[chiaveEl(el)] || {}) : []) {
  const d = finestra(`<div class="scheda">${schedaCorpo(el)}</div><div class="bottoni scheda-azioni"></div>`, { classe: "scheda-f" });
  const z = $(".scheda-azioni", d);
  subs.forEach((s) => z.append(tastoSub(s, () => d.close())));
  const no = !subs.length && P && el.closest("#tavolo") && percheNo(el);
  const id = el.dataset.mano;
  if (id && CARTA[id]?.cenere && attivo() && P.azioni.some((a) => a.attizza && a.carta !== id) && !subs.some((s) => s.opts[0].sola)) z.before(nodo("<p class=\"nota\">Per usare la sua Cenere gioca un'altra carta e scegli di Attizzare questa.</p>"));
  if (no) z.before(nodo(`<p class="nota perche-no">${esc(no)}</p>`));
  z.append(nodo('<button class="btn" data-chiudi>Chiudi</button>'));
}
// perché adesso con questa carta non si può fare niente
function percheNo(el) {
  if (document.body.classList.contains("staccato")) return "Sei senza connessione: appena torna si continua.";
  const id = el.dataset.mano, c = CARTA[id];
  if (c && P.guida && !P.guida.libero) return "La userai più avanti: adesso segui il bordo illuminato.";
  if (c) {
    if (c.tipo === "Reazione") return `Si gioca mentre vieni attaccato e si paga con la Guardia (${c.costo}).`;
    if (!P.attivo_sei_tu || P.combattimento) return "Si gioca nel tuo turno, fuori dagli attacchi.";
    const costo = P_costi[id] ?? c.costo;
    if (costo > P.io.brace) return `Costa ${plurale(costo, "gemma", "gemme")} e ne hai ${P.io.brace}.`;
    if (c.tipo === "Reliquia" && P.io.reliquie.length >= P.regole.reliquie) return `Hai già ${P.io.reliquie.length} Reliquie, il massimo.`;
    if (/^Raddrizza (?:una|un'altra) tua Unità/.test(c.testo) && P.io.unita.every((x) => x.pronta)) return "Adesso manca il bersaglio. Serve una tua Unità Ruotata.";
    const serve = c.tipo === "Tattica" && c.testo.replace(/\s*\*\([^)]*\)\*/g, "").match(/(?:^|\. )(?:Stanca |Sconfiggi )?(un'Unità avversaria(?: Pronta| Ruotata)?(?: con costo ≤\d+)?)/i);
    return !P.tocca_a_te ? "" : serve ? `Adesso manca il bersaglio. Serve ${serve[1][0].toLowerCase()}${serve[1].slice(1)}.` : "Adesso non puoi giocarla: manca un bersaglio valido o qualcosa che il suo testo richiede.";
  }
  const rel = CARTA[el.dataset.rel];
  if (rel?.spezza_difesa && !P.combattimento) return `Si spezza mentre vieni attaccato, quando scegli come difenderti.${rel.spezza ? " Nel tuo turno serve un bersaglio valido." : ""}`;
  if (rel) return rel.spezza ? "Si spezza nel tuo turno, fuori dagli attacchi, se c'è un bersaglio valido." : "Il suo effetto vale finché resta in gioco.";
  if (el.dataset.ent === "io:L" && P.attivo_sei_tu && !P.combattimento) return !P.io.leader.pronto ? "È ruotato: ha già agito in questo turno. Si raddrizza all'inizio del prossimo." : P.round === 1 ? "Nel round 1 nessuno attacca." : "";
  const u = el.dataset.ent?.startsWith("io:") && P.io.unita.find((x) => `io:${x.uid}` === el.dataset.ent);
  if (u?.pronta && P.round === 1 && P.attivo_sei_tu) return "Nel round 1 nessuno attacca.";
  if (u?.nuova && u.pronta && P.attivo_sei_tu && !P.combattimento) return `È appena entrata: attacca dal tuo prossimo turno.${CARTA[u.id].fianco ? " Può già fare Fianco a chi attacca." : ""}`;
  if (u?.fresca && u.pronta && P.combattimento && !P.attivo_sei_tu) return "È Fresca: è entrata nel tuo ultimo turno, quindi non può ancora opporsi. Dal tuo prossimo turno sì.";
  if (u && !u.pronta) return "È ruotata. Si raddrizza all'inizio del tuo prossimo turno.";
  return "";
}

function manda(a) {
  if (!attivo()) return;
  // la scheda di una carta può essere rimasta aperta mentre il tavolo cambiava: l'indice di prima vorrebbe dire un'altra mossa
  const ora = P.azioni.find((x) => x.i === a.i && x.testo === a.testo);
  if (!ora) return avviso("Il tavolo è cambiato: scegli di nuovo.");
  if (Guida.blocca(ora)) return;
  mira = null; chiudiMenu(); nascondiAnteprima();
  if (a.gruppo === "gemme" || a.gruppo === "parata") for (let k = 0; k < Math.min(a.n, 5); k++) setTimeout(() => suono("gemma", k), k * 60);
  else suono("clic");
  agisci("/api/azione", { versione: P.versione, indice: a.i });
}

async function agisci(path, extra) {
  if (inviando) return false;
  Guida.togli();
  inviando = true; invii++;
  $("#tavolo")?.classList.add("in-attesa");
  $("#foglio") && ($("#foglio").className = "nascosto");
  $$(".giocabile,.bersagliabile").forEach((x) => x.classList.remove("giocabile", "bersagliabile"));
  $("#tavolo")?.classList.remove("in-mira");
  $("#frecce").innerHTML = "";
  let st = null;
  const lento = setTimeout(() => avviso("Un momento: aspetto la risposta del server."), 2500);
  try { st = await call(path, { ...sess, visto: vistoN ?? "", salvato: impronta(), ...(extra || {}) }); }
  catch (e) { if (!/inesistente/.test(e.message)) avviso(e.message, "errore"); autoMossa = ""; if (P) P = { ...P, piena: false }; }
  clearTimeout(lento);
  inviando = false;
  $("#tavolo")?.classList.remove("in-attesa");
  if (st) aggiornaStato(st); else poll();
  return !!st;
}

// ------------------------------------------------------------------ trascinare: carta sul tavolo, freccia sul bersaglio
function giu(e) {
  if (!e.isPrimary || e.button || !attivo() || mira?.obbligo) return;
  const el = e.target.closest("[data-mano],[data-ent]");
  if (!el || e.target.closest("button,[data-scar]") || !el.classList.contains("giocabile")) return;
  const subs = gesti(el);
  if (!subs.length) return;
  trascina = { el, subs, dito: e.pointerId, x: e.clientX, y: e.clientY, mosso: false, mano: !!el.dataset.mano };
  addEventListener("pointermove", mossa); addEventListener("pointerup", lascia); addEventListener("pointercancel", lascia);
}
function mossa(e) {
  const t = trascina;
  if (!t || e.pointerId !== t.dito) return;                    // un secondo dito non sposta e non lascia la carta
  if (!t.mosso) {
    if (Math.hypot(e.clientX - t.x, e.clientY - t.y) < 10) return;
    t.mosso = true; chiudiMenu(); nascondiAnteprima(); if (mira) annullaMira();
    iniziaMira({ muto: true, opts: t.subs.flatMap((s) => s.opts) });
    if (t.mano) { t.ombra = $(".carta", t.el).cloneNode(true); t.ombra.classList.add("trascinata"); t.ombra.style.width = R(t.el).width + "px"; $("#effetti").append(t.ombra); t.el.classList.add("sollevata"); }
  }
  if (t.ombra) { t.ombra.style.left = e.clientX + "px"; t.ombra.style.top = e.clientY + "px"; }
  const conBersaglio = t.subs.some((s) => s.opts.some((o) => o.bersaglio));
  if (!t.mano || conBersaglio) lineaFreccia(centro(R(t.el)), [e.clientX, e.clientY], "mira");
}
function lascia(e) {
  if (trascina && e.pointerId !== trascina.dito) return;
  removeEventListener("pointermove", mossa); removeEventListener("pointerup", lascia); removeEventListener("pointercancel", lascia);
  const t = trascina;
  if (!t || !t.mosso) { trascina = null; return; }
  setTimeout(() => (trascina = null), 0);
  t.ombra?.remove(); t.el.classList.remove("sollevata");
  annullaMira();
  if (e.type === "pointercancel") return;
  const sotto = document.elementsFromPoint(e.clientX, e.clientY).map((x) => x.closest("[data-ent]")).find(Boolean);
  const k = sotto && sotto.dataset.ent;
  const scelte = t.subs.map((s) => ({ s, o: s.opts.find((o) => o.bersaglio && `${o.bersaglio.lato}:${o.bersaglio.uid}` === k) })).filter((x) => x.o);
  if (scelte.length === 1) return manda(scelte[0].o);
  if (scelte.length > 1) return apriMenu(sotto, scelte.map((x) => ({ ...x.s, opts: [x.o] })));
  if (t.mano && e.clientY < R($("#mano")).top) {
    const liberi = t.subs;
    if (liberi.length === 1) return eseguiSub(liberi[0]);
    apriMenu(t.el, liberi);
  }
}

// ------------------------------------------------------------------ frecce
function lineaFreccia([x1, y1], [x2, y2], cl = "") {
  // la curva gira dal lato dei Leader, a sinistra: i numeri dello scontro stanno in mezzo
  const lato = Math.abs(x1 - x2) > 60, mx = lato ? Math.min(x1, x2) * 0.75 + Math.max(x1, x2) * 0.25 : Math.max(12, (x1 + x2) / 2 - Math.abs(y2 - y1) * 0.1), my = lato ? (x1 > x2 ? y1 : y2) * 0.7 + (x1 > x2 ? y2 : y1) * 0.3 : (y1 + y2) / 2;
  const a = Math.atan2(y2 - my, x2 - mx), p = (g, k) => `${x2 - Math.cos(a + g) * k},${y2 - Math.sin(a + g) * k}`;
  $("#frecce").innerHTML = `<path class="asta ${cl}" d="M${x1},${y1}Q${mx},${my} ${x2 - Math.cos(a) * 16},${y2 - Math.sin(a) * 16}"/><path class="punta ${cl}" d="M${x2},${y2}L${p(0.42, 26)}L${p(0, 17)}L${p(-0.42, 26)}Z"/>`;
}
// il punto del bordo di una carta verso cui guarda l'altra: la freccia non passa sopra figure e nomi
function bordo(r, [x, y], [vx, vy]) {
  const dx = vx - x, dy = vy - y, k = Math.min(r.width / 2 / Math.max(1, Math.abs(dx)), r.height / 2 / Math.max(1, Math.abs(dy)), 0.45) * 0.92;
  return [x + dx * k, y + dy * k];
}
function freccia() {
  $("#frecce").innerHTML = "";
  requestAnimationFrame(() => {
    const c = P?.combattimento;
    if (!c || P.fine || !$("#tavolo")) return;
    const a = entita(c.attacca_tu ? "io" : "avv", c.att_ref), d = entita(c.attacca_tu ? "avv" : "io", c.bersaglio_ref ?? "L");
    if (!a || !d) return;
    const ra = R($(".ritratto", a) || a), rd = R($(".ritratto", d) || d), ca = centro(ra), cd = centro(rd);
    lineaFreccia(bordo(ra, ca, cd), bordo(rd, cd, ca));
  });
}
addEventListener("resize", () => { if (P && $("#tavolo") && $("#foglio")) { spazioFoglio(); freccia(); } });      // anche quando si gira il telefono
addEventListener("pointermove", (e) => {
  if (!mira || mira.obbligo || mira.muto || !mira.da || e.pointerType === "touch") return;
  const el = $$("[data-ent],[data-mano],[data-scar],[data-rel]").find((x) => chiaveEl(x) === mira.da);
  if (el) lineaFreccia(centro(R(el)), [e.clientX, e.clientY], "mira");
}, { passive: true });

// ------------------------------------------------------------------ finestre della partita
// una carta che sul telefono si legge: la figura piccola e accanto nome, tipo e testo
function voceHTML(id, attr = "", cl = "") {
  const c = CARTA[id];
  return `<div class="m-voce ${cl}" ${attr}>${cartaHTML(id, { attr: 'data-spiega="1"' })}<div class="m-testo"><b>${esc(c.nome)}</b><small>${esc(c.tipo)}, costo ${c.costo}${c.razza ? `, ${esc(c.razza)}` : ""}${c.forza != null ? `, Forza ${c.forza}` : ""}</small><p>${testoCarta(c.testo.replace(/\s*\*\([^)]*\)\*/g, "")) || "Nessun effetto."}</p></div></div>`;
}
// le carte degli Scarti che adesso si possono giocare con Eco: [[id, modi di giocarla]]
const ecoAdesso = (p) => Object.entries(intenzioni(p.azioni)).filter(([k]) => k.startsWith("eco:")).map(([k, x]) => [k.slice(4), Object.values(x)]);
function mostraScarti(lato) {
  const g = lato === "io" ? P.io : P.avversario, ora = lato === "io" && attivo() && !mira ? ecoAdesso(P) : [];
  const fatta = lato === "io" && P.attivo_sei_tu && !P.regole.eco && g.scarti.some((id) => CARTA[id]?.parole.includes("eco"));
  const d = finestra(`<header class="f-testa"><h2>${lato === "io" ? "I tuoi Scarti" : `Scarti di ${esc(P.nomi.avversario)}`}</h2><button class="tondo" data-chiudi aria-label="Chiudi">✕</button></header>
    ${ora.length ? `<section class="con-eco"><h3>Puoi giocare con Eco</h3><p class="nota">Una sola Eco per turno, con 1 gemma in più.</p><div class="griglia-carte a-righe">${ora.map(([id]) => `<div class="voce-eco">${voceHTML(id)}<div class="bottoni" data-eco="${esc(id)}"></div></div>`).join("")}</div><h3>Tutti gli Scarti</h3></section>` : fatta ? '<p class="nota">In questo turno hai già giocato una carta con Eco.</p>' : ""}
    <div class="griglia-carte a-righe">${[...g.scarti].reverse().map((id) => voceHTML(id)).join("") || '<p class="nota">Ancora vuoti.</p>'}</div>`, { classe: "larga" });
  ora.forEach(([id, subs], k) => subs.forEach((s) => $$("[data-eco]", d)[k].append(tastoSub(s, () => d.close()))));
}
function sceltaRecupero(b) {
  const d = finestra(`<header class="f-testa"><h2>${{ cicatrice: "Quale Cicatrice paga?", scarto: "Hai troppe carte: scartane una" }[b.tipo] || "Riprendi una carta dagli Scarti"}</h2></header><p class="nota">${{ cicatrice: "Va negli Scarti e vale 1 gemma.", scarto: `Ne puoi tenere ${P.regole.mano}. Va nei tuoi Scarti.` }[b.tipo] || ""}</p><p class="nota ${b.tipo === "recupero" ? "" : "nascosto"}">Effetto di ${esc(nomeC(b.fonte) || "una carta")}. ${testoCarta(b.testo || "")}</p>
    <div class="griglia-carte a-righe">${b.carte.map((id) => voceHTML(id, `data-riprendi="${esc(id)}" role="button" tabindex="0"`, "sceglibile")).join("")}</div>`, { classe: "larga scelta-obbligata" });
  let scelta = false;
  d.addEventListener("cancel", (e) => e.preventDefault());
  d.addEventListener("click", (e) => { const c = e.target.closest("[data-riprendi]"); if (c && !scelta) { scelta = true; d.close(); agisci("/api/bersaglio", { versione: P.versione, uid: c.dataset.riprendi }); } });
  d.addEventListener("close", () => { if (!scelta && P?.bersaglio && attivo()) setTimeout(() => sceltaRecupero(b), 0); });
}
function menuPartita() {
  const d = finestra(`<header class="f-testa"><h2>Menu</h2><button class="tondo" data-chiudi aria-label="Chiudi">✕</button></header>
    <p class="nota">Stanza ${stato.codice}, round ${P?.round || 1}</p>
    <div class="menu-lista"><button data-v="regole">${ico("regole")}Regole</button><button data-v="idee">${ico("vittoria")}Le 8 idee di base</button><button data-v="racconto">${ico("cronaca")}Cosa è successo</button>
      <button data-v="impostazioni">${ico("impostazioni")}Impostazioni</button><button data-v="resa">${ico("resa")}Mi arrendo</button><button data-v="esci">${ico("uscita")}Esci dalla partita</button></div>`, { classe: "piccola" });
  d.addEventListener("click", async (e) => {
    const v = e.target.closest("[data-v]")?.dataset.v;
    if (!v) return;
    d.close();
    if (v === "regole") apriRegole();
    if (v === "idee") apriIdee();
    if (v === "racconto") finestra(`<header class="f-testa"><h2>Cosa è successo</h2><button class="tondo" data-chiudi aria-label="Chiudi">✕</button></header><div class="racconto alto">${raccontoHTML(stato.partita.log || [])}</div>`, { classe: "larga" });
    if (v === "impostazioni") apriImpostazioni();
    if (v === "resa" && !P?.fine && await conferma("Vuoi arrenderti? La partita finisce subito.", "Mi arrendo", "Continuo")) agisci("/api/resa");
    if (v === "esci" && (P?.fine || await conferma("Uscire dalla partita? Da qui non potrai rientrare.", "Esci", "Resto"))) esci();
  });
}

// ------------------------------------------------------------------ mano iniziale
let viaMull = new Set(), chiaveMull = "";
function disegnaMulligan(p) {
  const m = p.mulligan, chiave = `${partitaId}|${m.fatto}|${m.avversario_fatto}`;
  if (chiave === chiaveMull && $("#mulligan")) return;
  if (!$("#mulligan")) viaMull = new Set();
  chiaveMull = chiave;
  const testo = () => (viaMull.size ? `Cambia ${viaMull.size} ${viaMull.size === 1 ? "carta" : "carte"}` : "Tieni questa mano");
  $("#gioco").innerHTML = `<div id="mulligan"><div class="m-sfida">${leaderHTML(m.leader)}<span>contro</span>${leaderHTML(m.leader_avv)}</div>
    ${m.fatto ? `<h2>Mano pronta</h2><p>${m.avversario_fatto ? "Si comincia." : `Aspetto che ${esc(p.nomi.avversario)} scelga la sua mano.`}</p>` : `
    <h2>La tua mano iniziale</h2><p>${p.sei === "G1" ? "Cominci tu." : `Comincia ${esc(p.nomi.avversario)}: ${m.gemme_g2.length ? `per compensare, tu hai 1 gemma in più ${m.gemme_g2.length === 1 ? "nel round" : "nei round"} ${m.gemme_g2.join(", ").replace(/, (\d+)$/, " e $1")}` : "tu giochi per secondo"}.`} Tocca le carte che vuoi cambiare, fino a ${m.max}.${tattile() ? " Tieni premuta una carta per leggerla da vicino." : ""}</p>
    <div class="m-mano">${m.mano.map((id, k) => voceHTML(id, `data-k="${k}" role="button" tabindex="0"`, viaMull.has(k) ? "scartata" : "")).join("")}</div>
    <button class="btn pieno grande" id="m-ok">${testo()}</button>${aiuto("mulligan")}`}<button class="link" id="m-esci">Esci dalla partita</button></div>`;
  $("#m-esci").onclick = async () => { if (await conferma("Uscire dalla partita? Da qui non potrai rientrare.", "Esci", "Resto")) esci(); };
  if (m.fatto) return;
  const gira = (el) => {
    const k = +el.dataset.k;
    if (viaMull.has(k)) viaMull.delete(k); else if (viaMull.size < m.max) viaMull.add(k); else return avviso(`Puoi cambiare al massimo ${m.max} carte.`);
    suono("clic"); el.classList.toggle("scartata", viaMull.has(k)); $("#m-ok").textContent = testo();
  };
  $$("[data-k]", $("#mulligan")).forEach((el, k) => {
    muovi(el, [{ translate: "0 60px", opacity: 0 }, { translate: "0 0", opacity: 1 }], 380, { delay: 90 * k, fill: "backwards" });
    el.onclick = () => gira(el);
    el.onkeydown = (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); gira(el); } };
  });
  $("#m-ok").onclick = async () => { if (await agisci("/api/mulligan", { carte: [...viaMull].map((k) => m.mano[k]) })) viaMull = new Set(); };
}

// ------------------------------------------------------------------ fine partita
// che cosa mancava per fermare l'ultimo colpo
function lezioneFinale(p, vinta) {
  const c = p.fine.colpo;
  if (vinta) return "";
  if (p.fine.causa === "crepuscolo") return `<p class="consiglio">Dal round ${p.regole.crepuscolo}, quando il round comincia, chi è Alle Corde perde. Con partite lunghe conviene chiudere prima, o arrivarci con più Vite dell'altro.</p>`;
  if (!c) return "";
  if (p.fine.potevi) return `<p class="consiglio">Questo colpo si poteva fermare: ${esc(p.fine.potevi)}. In difesa, sotto ogni scelta leggi se il colpo è fermato.</p>`;
  const punti = c.fa - c.db + 1, ruotate = p.io.unita.filter((u) => !u.pronta).length;
  return `<p class="consiglio">Per fermarlo ${punti === 1 ? "mancava 1 punto" : `mancavano ${punti} punti`} di difesa. ${c.d_turno + Math.ceil(punti / (p.regole.parata || 2)) <= p.io.guardia_max ? `In quel turno avevi speso ${plurale(c.d_turno, "gemma", "gemme")} di Guardia, e potevi averne fino a ${p.io.guardia_max}: avanzane di più a fine turno.` : ruotate ? `Avevi già speso ${plurale(c.d_turno, "gemma", "gemme")} di Guardia, e ${ruotate === 1 ? "un'Unità era ruotata" : `${ruotate} Unità erano ruotate`}: un'Unità che non attacca resta dritta e può opporsi.` : "Contro colpi così serve un'Unità dritta da opporre, una Reliquia da spezzare o una Reazione pagata da una Cicatrice."}</p>`;
}
// la scala: quali Leader del computer sono stati battuti, e a che livello (resta su questo dispositivo)
function segnaVittoria(p, vinta) {
  const altro = stato.giocatori[1 - stato.io], id = p.avversario.leader.id, liv = stato.livello || "normale";
  if (altro?.ia && stato.modalita === "draft") {               // l'Arena: vittorie e serie, contate una volta per partita
    const r = { giocate: 0, vinte: 0, serie: 0, record: 0, ...leggiLocale("cic_arena") };
    if (r.ultima !== partitaId) {
      Object.assign(r, { ultima: partitaId, giocate: r.giocate + 1, vinte: r.vinte + !!vinta, serie: vinta ? r.serie + 1 : 0 });
      r.record = Math.max(r.record, r.serie);
      localStorage.setItem("cic_arena", JSON.stringify(r));
    }
    return `<p class="traguardo">${vinta && r.serie > 1 ? `${r.serie} vittorie di fila in Arena. ` : ""}${arenaTesto(r)}</p>`;
  }
  if (!vinta || !altro?.ia) return "";
  const s = leggiLocale("cic_scala"), nuovo = !s[id]?.[liv];
  (s[id] ||= {})[liv] = (s[id][liv] || 0) + 1;
  localStorage.setItem("cic_scala", JSON.stringify(s));
  const n = battuti(s);
  return nuovo ? `<p class="traguardo">${esc(breveL(id))}, livello ${esc(liv)}: battuto per la prima volta. ${n.fatti === n.tutti ? "Hai battuto tutti, a tutti e due i livelli!" : `Sei a ${n.fatti} su ${n.tutti}.`}</p>` : "";
}
// dopo una vittoria contro il computer: il prossimo Leader ancora da battere a questo livello
function prossimo(p) {
  if (!p.fine.hai_vinto || stato.modalita === "draft" || stato.modalita === "guidata" || !stato.giocatori[1 - stato.io]?.ia) return null;
  const s = leggiLocale("cic_scala"), liv = stato.livello || "normale";
  return sfidanti().find((m) => !s[m.leader]?.[liv] && m.leader !== p.avversario.leader.id) || null;
}
function mostraFine(p) {
  if ($("dialog.fine")) return;
  const v = p.fine.hai_vinto, n = p.fine.numeri, guidata = stato.modalita === "guidata";
  if (guidata) preferisci("guida_fatta", true);
  suono(v ? "vittoria" : "sconfitta");
  if (v) esplodeOro();
  const riga = (t, k) => (n ? `<tr><td>${n.io[k]}</td><th scope="row">${t}</th><td>${n.avv[k]}</td></tr>` : "");
  const poi = prossimo(p), crepe = (g) => Math.max(0, (g.leader.vite_iniziali || 5) - g.vite);
  const d = finestra(`<div class="f-esito ${v ? "vinta" : "persa"}"><div class="f-leader">${ritratto(p.io.leader.id, crepe(p.io))}</div>
      <h2>${v ? "Vittoria" : "Caduta con onore"}</h2><p>${v ? "Hai vinto" : `Vince ${esc(p.fine.vincitore || p.nomi.avversario)}`} al round ${p.round}: ${esc(p.fine.motivo)}${p.fine.colpo ? `, ${esc(p.fine.colpo.chi)} ${p.fine.colpo.fa} contro ${p.fine.colpo.db}` : ""}.</p>${lezioneFinale(p, v)}${guidata ? "" : segnaVittoria(p, v)}</div>
    ${n ? `${graficoVite(p, n)}<details class="f-dettagli" ${innerWidth > 860 && innerHeight > 860 ? "open" : ""}><summary>I numeri della partita</summary><table class="f-numeri"><thead><tr><td>${esc(p.nomi.io)}</td><th></th><td>${esc(p.nomi.avversario)}</td></tr></thead><tbody>${riga("carte giocate", "gioca")}${riga("attacchi", "attacco")}${riga("Unità sconfitte dell'altro", "sconfitte")}${riga("Reazioni", "reazioni")}${["risuona:Risonanze", "fianco:Fianchi", "attizza:carte Attizzate"].map((x) => x.split(":")).map(([k, t]) => (n.io[k] + n.avv[k] ? riga(t, k) : "")).join("")}${riga("Cicatrici rimarginate", "rimargina")}${n.io.paga_cicatrice + n.avv.paga_cicatrice ? riga("Cicatrici usate per pagare", "paga_cicatrice") : ""}${n.io.spezza + n.avv.spezza ? riga("Reliquie spezzate", "spezza") : ""}${riga("Vite perse", "vita")}</tbody></table></details>` : ""}
    ${guidata ? `<p class="consiglio">${v ? "Ora conosci le basi." : "Le basi le hai viste tutte: la prossima andrà meglio."} Il resto si impara giocando, e le regole sono sempre a portata di mano col libro in alto.</p>` : ""}
    ${p.fine.questionario && !guidata && !sessionStorage.getItem(`cic_q_${partitaId}`) ? questionarioHTML() : ""}
    <div class="bottoni">${guidata ? '<button class="btn pieno grande" data-f="vera">Gioca una partita vera</button><button class="btn" data-f="cambia">Ripeti la guida</button>' : `${poi ? `<button class="btn pieno grande largo" data-f="prossimo">Prossimo avversario: ${esc(breveL(poi.leader))}</button>` : ""}<button class="btn ${poi ? "" : "pieno"} grande" data-f="ancora">Rivincita</button><button class="btn" data-f="cambia">Cambia mazzo</button>`}<button class="btn" data-f="casa">Menu iniziale</button><button class="btn" data-chiudi>Guarda il tavolo</button></div>`, { classe: "fine" });
  $("[data-f]", d)?.focus({ preventScroll: true });
  collegaQuestionario(d);
  notaAmico();
  d.addEventListener("click", async (e) => {
    const tasto = e.target.closest("[data-f]"), f = tasto?.dataset.f;
    if (!f) return;
    const amico = stato.giocatori[1 - stato.io];
    if ((f === "ancora" || f === "cambia") && amico && !amico.ia && !amico.uscito && !amico.rivincita) {
      // in due serve il sì dell'altro: intanto si resta qui
      mazzoRivincita = f === "ancora" && stato.modalita !== "draft" ? ultimoMazzo() : null;
      $$("[data-f=ancora],[data-f=cambia]", d).forEach((x) => (x.disabled = true));
      if (!(await agisci("/api/rivincita"))) $$("[data-f=ancora],[data-f=cambia]", d).forEach((x) => (x.disabled = false));
      return;
    }
    d.close();
    if (f === "casa") return esci();
    if (f === "prossimo") { const m = ultimoMazzo(); preferisci("mazzo_ia", poi.nome); esci(); return m ? nuovaStanza("costruito", true, m) : vai("gioca"); }
    if (f === "vera") { esci(); return vai("gioca"); }
    const mazzo = f === "ancora" && stato.modalita !== "draft" ? ultimoMazzo() : null;
    await agisci("/api/rivincita", { altro: f === "cambia" });
    if (mazzo && stato && stato.fase === "preparazione") mandaMazzo(mazzo);
  });
}
// a partita finita: che cosa vuole fare l'amico
function notaAmico() {
  const d = $("dialog.fine .bottoni"), a = stato?.giocatori[1 - stato.io], io = stato?.giocatori[stato.io];
  if (!d || !a || a.ia) return;
  const t = a.uscito ? `${a.nome} ha lasciato la stanza: con «Cambia mazzo» puoi invitare qualcun altro.` : a.rivincita ? `${a.nome} vuole la rivincita.` : io.rivincita ? `Hai chiesto la rivincita: aspetto ${a.nome}.` : "";
  $("#nota-amico")?.remove();
  if (t) { $("dialog.fine .f-esito").after(nodo(`<p id="nota-amico" class="consiglio">${esc(t)}</p>`)); $("#nota-amico").scrollIntoView({ block: "nearest" }); }
}
function graficoVite(p, n) {
  if (p.round < 4) return "";                                 // troppo corta: sarebbe una riga piatta
  const w = 260, h = 64, rr = Math.max(p.round, 2);
  const linea = (perse, tot) => { let v = tot, d = `M0,${y(tot)}`; for (let r = 1; r <= rr; r++) { v -= perse.filter((x) => x === r).length; d += `L${((r / rr) * w).toFixed(1)},${y(v)}`; } return d; };
  const max = Math.max(p.io.leader.vite_iniziali, p.avversario.leader.vite_iniziali), y = (v) => (h - 6 - (v / max) * (h - 12)).toFixed(1);
  return `<figure class="grafico"><svg viewBox="-4 0 ${w + 8} ${h}" role="img" aria-label="Vite round per round"><path class="g-avv" d="${linea(n.avv.quando, p.avversario.leader.vite_iniziali)}"/><path class="g-io" d="${linea(n.io.quando, p.io.leader.vite_iniziali)}"/></svg>
    <figcaption>Vite round per round: <span class="g-io">${esc(p.nomi.io)}</span>, <span class="g-avv">${esc(p.nomi.avversario)}</span></figcaption></figure>`;
}
function questionarioHTML() {
  const r = (n, vs) => vs.map((v) => `<label><input type="radio" name="${n}" value="${v}"><span>${v}</span></label>`).join("");
  return `<details class="questionario"><summary>Dicci com'è andata</summary><fieldset><legend>Hai capito le regole?</legend>${r("capito", ["sì", "in parte", "no"])}</fieldset>
    <fieldset><legend>Quanto ti sei divertito? (5 = tanto)</legend>${r("divertito", [1, 2, 3, 4, 5])}</fieldset><fieldset><legend>Rigiocheresti?</legend>${r("rigiocheresti", ["sì", "forse", "no"])}</fieldset>
    <label class="q-testo">Qualcosa di confuso, inutile o bello?<textarea rows="2" maxlength="500"></textarea></label><button class="btn" id="q-invia">Invia le risposte</button></details>`;
}
function collegaQuestionario(d) {
  const q = $(".questionario", d);
  if (!q) return;
  const chiave = `cic_q_${partitaId}`;
  $("#q-invia", q).onclick = async () => {
    const val = (n) => $(`input[name="${n}"]:checked`, q)?.value ?? null;
    try {
      await call("/api/questionario", { ...sess, capito: val("capito"), divertito: val("divertito"), rigiocheresti: val("rigiocheresti"), commento: $("textarea", q).value });
      sessionStorage.setItem(chiave, "1"); q.replaceWith(nodo('<p class="nota">Risposte inviate, grazie.</p>'));
    } catch (e) { avviso(e.message, "errore"); }
  };
}

// ------------------------------------------------------------------ pressione lunga: guarda la carta da vicino
let premuta = null;
addEventListener("pointerdown", (e) => {
  const el = e.pointerType === "touch" && e.target.closest("[data-card],[data-leader]");
  if (!el || el.closest("dialog.scheda-f")) return;
  premuta = { x: e.clientX, y: e.clientY, t: setTimeout(() => { premuta = { fatta: true }; trascina = null; apriScheda(el); }, 480) };
});
addEventListener("pointermove", (e) => { if (premuta?.t && Math.hypot(e.clientX - premuta.x, e.clientY - premuta.y) > 9) { clearTimeout(premuta.t); premuta = null; } }, { passive: true });
for (const t of ["pointerup", "pointercancel"]) addEventListener(t, () => { if (premuta?.t) { clearTimeout(premuta.t); premuta = null; } else if (premuta) setTimeout(() => (premuta = null), 60); });
addEventListener("click", (e) => { if (premuta?.fatta) { e.stopPropagation(); e.preventDefault(); } }, true);
