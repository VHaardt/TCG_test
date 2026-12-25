"use strict";
// Tutto ciò che sta intorno alla partita: menu iniziale, scelta e costruzione dei mazzi, collezione, stanze,
// Arena, impostazioni e crediti. La schermata è nell'indirizzo (#mazzi, #collezione…), quindi «indietro» funziona.

const vai = (dove) => { if (location.hash.slice(1) === dove) disegnaSchermata(); else location.hash = dove; };
const testata = (titolo, sotto = "", dove = "") => `<header class="s-testa"><a class="tondo" href="#${dove}" aria-label="Indietro">←</a><div><h1>${esc(titolo)}</h1>${sotto ? `<p>${sotto}</p>` : ""}</div></header>`;

function disegnaSchermata() {
  if (sess && stato) return;
  const [dove, ...x] = location.hash.slice(1).split("/"), f = SCHERMATE[dove] || SCHERMATE[""];
  document.body.dataset.scena = dove || "casa";
  $("#schermo").innerHTML = "";
  f($("#schermo"), ...x);
  scrollTo(0, 0);
}

// ------------------------------------------------------------------ mazzi del giocatore
function mazziMiei() { try { return JSON.parse(localStorage.getItem("cic_mazzi")) || []; } catch { return []; } }
function salvaMazzi(l) { localStorage.setItem("cic_mazzi", JSON.stringify(l)); }
(function portaVecchioMazzo() {           // il mazzo unico della versione precedente diventa il primo dei mazzi salvati
  try {
    const m = JSON.parse(localStorage.getItem("cic_mazzo"));
    if (m && m.leader && m.carte && Object.keys(m.carte).length && !localStorage.getItem("cic_mazzi")) salvaMazzi([{ id: "m0", nome: "Il mio mazzo", leader: m.leader, carte: m.carte }]);
    localStorage.removeItem("cic_mazzo");
  } catch { /* niente da portare */ }
})();
const titoloMazzo = (m) => m.titolo || m.nome.replace(/^(rif|mix)_/, "").replace(/_/g, " ");
function mandaMazzo(m) {
  ricordaMazzo(m);
  return m.id ? agisci("/api/mazzo", { leader: m.leader, carte: m.carte }) : agisci("/api/mazzo/pronto", { nome: m.nome });
}
function ricordaMazzo(m) { localStorage.setItem("cic_ultimo", JSON.stringify(m.id ? { id: m.id } : { nome: m.nome })); }
function ultimoMazzo() {
  const u = leggiLocale("cic_ultimo");
  return (u.id && mazziMiei().find((m) => m.id === u.id && !problemi(m).length)) || CAT.mazzi.find((m) => m.nome === u.nome) || null;
}

function legale(leader, id) {
  const c = CARTA[id];
  if (!LEAD[leader] || !c || !c.colori.length) return true;
  const lc = LEAD[leader].colori;
  return CAT.costruzione.multicolore_tutti ? c.colori.every((x) => lc.includes(x)) : c.colori.some((x) => lc.includes(x));
}
const copieGruppo = (carte, id) => Object.entries(carte).reduce((a, [k, n]) => a + (CARTA[k] && CARTA[k].gruppo === CARTA[id].gruppo ? n : 0), 0);
function problemi(m) {
  const out = [], n = contaCarte(m.carte), tot = CAT.costruzione.carte;
  if (!m.leader || !LEAD[m.leader]) out.push("Scegli un Leader");
  if (n !== tot) out.push(n < tot ? (tot - n === 1 ? "Manca 1 carta" : `Mancano ${tot - n} carte`) : n - tot === 1 ? "1 carta di troppo" : `${n - tot} carte di troppo`);
  const visti = new Set();
  for (const id of Object.keys(m.carte)) {
    if (!CARTA[id]) { out.push(`${id} non esiste più nel set`); continue; }
    if (!legale(m.leader, id)) out.push(`${nomeC(id)}: colore fuori dal Leader`);
    if (visti.has(CARTA[id].gruppo)) continue;
    visti.add(CARTA[id].gruppo);
    if (copieGruppo(m.carte, id) > CARTA[id].max) out.push(`${nomeC(id)}: al massimo ${CARTA[id].max} ${CARTA[id].max === 1 ? "copia" : "copie"}`);
  }
  return out;
}

function mazzoHTML(m, attr) {
  const L = LEAD[m.leader], pr = m.id ? problemi(m) : [];
  return `<article class="mazzo ${L ? classeCol(L.colori) : "t-N u-N"} ${pr.length ? "incompleto" : ""}" ${attr} role="button" tabindex="0">${L ? ritratto(m.leader) : '<div class="ritratto vuoto"></div>'}
    <div class="mz-testo"><h3>${esc(titoloMazzo(m))}</h3><p>${L ? `${esc(breveL(m.leader))}, ${colNomi(L.colori).toLowerCase()}` : "Senza Leader"}${m.difficolta && m.difficolta !== "sfida" ? `<span class="targa">${esc(m.difficolta)}</span>` : ""}</p>${pr.length ? `<p class="rosso">${esc(pr[0])}</p>` : ""}</div></article>`;
}

// scelta del mazzo, uguale contro il computer e in una stanza: elenco a sinistra, mazzo scelto a destra
function sceltaMazzo(cont, tasto, quando) {
  const miei = mazziMiei(), iniziali = CAT.mazzi.filter((m) => m.gruppo !== "sfida"), sfida = CAT.mazzi.filter((m) => m.gruppo === "sfida");
  const tutti = [...iniziali, ...miei, ...sfida];
  const u = ultimoMazzo();
  let k = Math.max(0, tutti.findIndex((m) => u && (u.id ? m.id === u.id : m.nome === u.nome)));
  const gruppo = (t, l) => (l.length ? `<h2>${t}</h2><div class="mazzi">${l.map((m) => mazzoHTML(m, `data-m="${tutti.indexOf(m)}"`)).join("")}</div>` : "");
  cont.innerHTML = `<div class="scelta-mazzo"><div class="sm-elenco">${gruppo("Mazzi iniziali", iniziali)}${gruppo("I miei mazzi", miei)}${gruppo("Mazzi sfida", sfida)}</div><aside class="sm-dettaglio" id="sm-d"></aside></div>`;
  const mostra = () => {
    const m = tutti[k], pr = m.id ? problemi(m) : [];
    $$("[data-m]", cont).forEach((x) => { x.classList.toggle("scelto", +x.dataset.m === k); x.setAttribute("aria-pressed", +x.dataset.m === k); });
    $("#sm-d", cont).innerHTML = `${m.leader ? leaderHTML(m.leader) : ""}<div class="sm-testo"><h2>${esc(titoloMazzo(m))}</h2>${m.descrizione ? `<p>${esc(m.descrizione)}</p>` : ""}${m.consiglio ? `<p class="consiglio">${esc(m.consiglio)}</p>` : ""}
      ${pr.length ? `<ul class="problemi">${pr.slice(0, 4).map((x) => `<li>${esc(x)}</li>`).join("")}</ul>` : ""}</div>
      <button class="btn pieno grande" id="sm-ok" ${pr.length ? "disabled" : ""}>${tasto}</button>${curva(m.carte)}<details><summary>Le ${contaCarte(m.carte)} carte</summary>${listaMazzo(m.carte)}</details>`;
    $("#sm-ok", cont).onclick = async (e) => { const t = e.target; t.disabled = true; await quando(m); t.disabled = false; };
  };
  const scegli = (e) => {
    const x = e.target.closest("[data-m]");
    if (!x || (e.type === "keydown" && e.key !== "Enter" && e.key !== " ")) return;
    e.preventDefault(); k = +x.dataset.m; suono("clic"); mostra();
    if (!tutti[k].id || !problemi(tutti[k]).length) ricordaMazzo(tutti[k]);      // se la schermata si ridisegna la scelta resta
    if (innerWidth < 860) $("#sm-d", cont).scrollIntoView({ behavior: calmo() ? "auto" : "smooth" });
  };
  $(".sm-elenco", cont).onclick = scegli; $(".sm-elenco", cont).onkeydown = scegli;
  mostra();
}

// ------------------------------------------------------------------ schermate
// i Leader del computer da battere: un segno per livello, crepe d'oro sul ritratto di chi è caduto
const sfidanti = () => CAT.mazzi.filter((m) => m.gruppo !== "sfida");
const arenaTesto = (r) => `Contro il computer: ${plurale(r.vinte, "vittoria", "vittorie")} su ${plurale(r.giocate, "partita", "partite")}${r.record > 1 ? `, serie migliore ${r.record}` : ""}.`;
const battuti = (s = leggiLocale("cic_scala")) => ({ fatti: sfidanti().reduce((n, m) => n + !!s[m.leader]?.normale + !!s[m.leader]?.difficile, 0), tutti: sfidanti().length * 2 });
function scalaHTML() {
  const s = leggiLocale("cic_scala"), n = battuti(s);
  return `<section class="scala" aria-label="Avversario"><h2>Contro chi <small>${n.fatti ? `Leader battuti: ${n.fatti} su ${n.tutti}` : "batti tutti e sei i Leader, ai due livelli"}</small></h2><div><button data-sfida=""><span class="a-caso">?</span><b>A caso</b><small>Ogni volta diverso</small></button>${sfidanti().map((m) => {
    const x = s[m.leader] || {};
    return `<button data-sfida="${esc(m.nome)}" title="Sfida ${esc(breveL(m.leader))}">${ritratto(m.leader, x.difficile ? 5 : x.normale ? 2 : 0)}<b>${esc(breveL(m.leader))}</b><small class="${x.normale ? "si" : ""}">Normale${x.normale ? " ✓" : ""}</small><small class="${x.difficile ? "si" : ""}">Difficile${x.difficile ? " ✓" : ""}</small></button>`;
  }).join("")}</div></section>`;
}
// chi apre il collegamento di un amico: chi lo sfida, a che cosa, e una sola cosa da fare
async function invitoRicevuto(el, codice) {
  const altra = '<a class="btn" href="#amico/crea">Crea una stanza tua</a>';
  el.innerHTML = testata("Sfida un amico", "Cerco la stanza…");
  let x = null, errore = null;
  try { x = await call(`/api/invito?codice=${encodeURIComponent(codice)}`); } catch (e) { errore = e; }
  if (!location.hash.startsWith("#amico") || sess) return;
  if (!x || x.piena) {
    el.innerHTML = testata(x ? "La stanza è piena" : errore.stato ? "Questo invito non è attivo" : "Non riesco a collegarmi", x ? `${esc(x.nome)} sta già giocando con qualcun altro.` : errore.stato ? "Chi ti ha invitato può avere chiuso la stanza: chiedi di riaprire il gioco, poi riprova." : "Controlla la connessione, poi riprova.")
      + `<div class="due-riquadri"><section class="riquadro"><button class="btn pieno" id="i-riprova">Riprova</button>${altra}</section></div>`;
    $("#i-riprova").onclick = () => invitoRicevuto(el, codice);
    return;
  }
  el.innerHTML = testata(`${x.nome} ti sfida`, "Cicatrici è un duello di carte: ogni ferita che ricevi diventa un'arma.") + `<div class="due-riquadri"><section class="riquadro"><p>${x.modalita === "draft" ? "Giocate in Arena: ognuno costruisce il suo mazzo al momento, una carta su tre." : "Ognuno sceglie un mazzo già pronto, oppure uno dei suoi."}</p>${campoNome()}<button class="btn pieno grande" id="entra">Gioca</button></section></div>`;
  const entra = async () => {
    const n = nomeScelto($("#entra"));
    if (!n) return;
    try { entraIn(await call("/api/entra", { nome: n, codice })); } catch (e) { avviso(e.message, "errore"); if (e.stato) invitoRicevuto(el, codice); }
  };
  $("#entra").onclick = entra;
  $(".c-nome-g", el).onkeydown = (e) => { if (e.key === "Enter") entra(); };
}

const SCHERMATE = {
  "": (el) => {
    const m = ultimoMazzo() || CAT.mazzi[0], id = m.leader;
    el.innerHTML = `<div class="casa"><div class="casa-testo"><h1 class="logo">Cicatrici</h1><p class="motto">Un duello di carte in cui ogni ferita diventa un'arma.</p>
        <nav class="casa-menu">${PREF.guida_fatta ? '<a href="#gioca" class="primo">Gioca contro il computer</a>' : '<button data-v="guida" class="primo">Impara giocando</button><a href="#gioca">Gioca contro il computer</a>'}<a href="#amico">Sfida un amico</a><a href="#arena">Arena</a><a href="#mazzi">I miei mazzi</a><a href="#collezione">Collezione</a></nav>
        <nav class="casa-sotto">${PREF.guida_fatta ? '<button data-v="guida">Partita guidata</button>' : ""}<button data-v="idee">Le 8 idee di base</button><button data-v="regole">Regole</button><a href="#impostazioni">Impostazioni</a><button data-lingua="${INGLESE ? "it" : "en"}" translate="no">${INGLESE ? "Italiano" : "English"}</button><a href="#crediti">Crediti</a></nav></div>
      <div class="casa-leader" data-senza-zoom>${ritratto(id, 5, 5)}<p><b>${esc(breveL(id))}</b>${esc(nomeL(id).split(",").slice(1).join(","))}</p></div></div>`;
    el.onclick = (e) => { const lg = e.target.closest("[data-lingua]")?.dataset.lingua; if (lg) return cambiaLingua(lg); const v = e.target.closest("[data-v]")?.dataset.v; if (v === "guida") nuovaStanza("guidata", true); if (v === "idee") apriIdee(); if (v === "regole") apriRegole(); };
  },
  gioca: (el) => {
    const speciali = CAT.mazzi.filter((m) => m.gruppo === "sfida"), livelli = [["normale", "Normale", "Per imparare e provare mazzi"], ["difficile", "Difficile", "Ragiona più a lungo"]];
    el.innerHTML = testata("Contro il computer", "Scegli chi sfidare e con che mazzo.") + `<div class="livello" role="group" aria-label="Livello">${livelli.map(([k, n, x]) => `<button data-livello="${k}"><b>${n}</b><small>${x}</small></button>`).join("")}</div>${scalaHTML()}
      <details class="speciali" ${speciali.some((m) => m.nome === PREF.mazzo_ia) ? "open" : ""}><summary>Altri avversari</summary><div>${speciali.map((m) => `<button class="btn" data-sfida="${esc(m.nome)}">${esc(breveL(m.leader))}: ${esc(titoloMazzo(m))}</button>`).join("")}</div></details><div id="sm"></div>`;
    const segna = () => {
      $$("[data-sfida]", el).forEach((b) => b.setAttribute("aria-pressed", b.dataset.sfida === (PREF.mazzo_ia || "")));
      $$("[data-livello]", el).forEach((b) => b.setAttribute("aria-pressed", b.dataset.livello === (PREF.livello || "normale")));
    };
    $$("[data-sfida]", el).forEach((b) => (b.onclick = () => { suono("clic"); preferisci("mazzo_ia", b.dataset.sfida); segna(); }));
    $$("[data-livello]", el).forEach((b) => (b.onclick = () => { suono("clic"); preferisci("livello", b.dataset.livello); segna(); }));
    segna();
    sceltaMazzo($("#sm"), "Inizia la partita", (m) => nuovaStanza("costruito", true, m));
  },
  amico: (el, modo) => {
    const invitato = new URLSearchParams(location.search).get("stanza");
    if (invitato && modo !== "crea") return invitoRicevuto(el, invitato.toUpperCase());
    el.innerHTML = testata("Sfida un amico", "Crea una stanza e manda il collegamento, oppure entra con un codice.") + `<div class="due-riquadri ${invitato ? "invitato" : ""}">
      <section class="riquadro"><h2>Crea una stanza</h2>${campoNome()}<fieldset class="opzioni"><legend>Come giocate</legend>
        <label><input type="radio" name="modo" value="costruito" ${modo !== "arena" ? "checked" : ""}><span><b>Con i mazzi</b>Ognuno sceglie un mazzo iniziale o uno dei suoi</span></label>
        <label><input type="radio" name="modo" value="draft" ${modo === "arena" ? "checked" : ""}><span><b>Arena</b>Ognuno costruisce il mazzo al momento, una carta su tre</span></label></fieldset>
        <button class="btn pieno grande" id="crea">Crea la stanza</button></section>
      <section class="riquadro"><h2>Entra in una stanza</h2>${campoNome()}<label class="campo-t">Codice di 5 lettere<input id="codice" maxlength="5" autocapitalize="characters" autocomplete="off" spellcheck="false" placeholder="ABCDE" value="${esc(new URLSearchParams(location.search).get("stanza") || "")}"></label>
        <button class="btn pieno grande" id="entra">Entra</button></section></div>`;
    $("#crea").onclick = () => { if (nomeScelto($("#crea"))) nuovaStanza($('input[name="modo"]:checked').value, false); };
    const entra = async () => {
      const n = nomeScelto($("#entra")), c = $("#codice").value.trim().toUpperCase();
      if (!n) return;
      if (c.length < 5) return avviso("Il codice ha 5 lettere.");
      try { entraIn(await call("/api/entra", { nome: n, codice: c })); } catch (e) { avviso(e.message, "errore"); }
    };
    $("#entra").onclick = entra;
    $("#codice").onkeydown = (e) => { if (e.key === "Enter") entra(); };
  },
  arena: (el) => {
    el.innerHTML = testata("Arena", "Scegli un Leader su tre, poi una carta su tre finché il mazzo è completo." + (leggiLocale("cic_arena").giocate ? ` ${arenaTesto(leggiLocale("cic_arena"))}` : "")) + `<div class="due-riquadri arene"><section class="riquadro scuro"><div class="a-ritratti" aria-hidden="true">${CAT.leader.slice(0, 3).map((l, k) => ritratto(l.id, k * 2)).join("")}</div><h2>Contro il computer</h2><p>Anche lui costruisce il suo mazzo al momento.</p><button class="btn pieno grande" id="a-ia">Comincia</button></section>
      <section class="riquadro scuro"><div class="a-ritratti" aria-hidden="true">${CAT.leader.slice(3, 6).map((l, k) => ritratto(l.id, k * 2)).join("")}</div><h2>Contro un amico</h2><p>Ognuno sceglie le sue carte per conto proprio.</p><a class="btn grande" href="#amico/arena">Crea la stanza</a></section></div>`;
    $("#a-ia").onclick = () => nuovaStanza("draft", true);
  },
  mazzi: (el) => {
    const miei = mazziMiei();
    el.innerHTML = testata("I miei mazzi", "I mazzi restano salvati in questo browser.") + `<div class="mazzi larghi">${miei.map((m, i) => mazzoHTML(m, `data-i="${i}"`)).join("")}
        <button class="mazzo nuovo" id="m-nuovo"><b>+</b><span>Nuovo mazzo</span></button></div>
      <h2 class="sezione">Parti da un mazzo iniziale</h2><div class="mazzi larghi">${CAT.mazzi.map((m, i) => mazzoHTML(m, `data-copia="${i}"`)).join("")}</div>`;
    const nuovo = (m) => { const l = mazziMiei(), x = { id: "m" + Date.now().toString(36), ...m }; l.push(x); salvaMazzi(l); vai(`editor/${x.id}`); };
    $("#m-nuovo").onclick = () => nuovo({ nome: `Mazzo ${miei.length + 1}`, leader: null, carte: {} });
    const apri = (e) => {
      if (e.type === "keydown" && e.key !== "Enter") return;
      const a = e.target.closest("[data-i]"), b = e.target.closest("[data-copia]");
      if (a) vai(`editor/${miei[+a.dataset.i].id}`);
      if (b) { const m = CAT.mazzi[+b.dataset.copia]; nuovo({ nome: `${titoloMazzo(m)} (mio)`, leader: m.leader, carte: { ...m.carte } }); }
    };
    $$(".mazzi", el).forEach((x) => { x.onclick = apri; x.onkeydown = apri; });
  },
  editor: (el, id) => editor(el, id),
  collezione: (el) => {
    el.innerHTML = testata("Collezione", `${CAT.carte.length} carte e ${CAT.leader.length} Leader.`) + `<div class="leader-fila">${CAT.leader.map((l) => leaderHTML(l.id, { attr: 'role="button" tabindex="0"' })).join("")}</div><div id="filtri"></div><div class="griglia-carte" id="pool"></div>`;
    const f = filtri($("#filtri"), () => mostra());
    const mostra = () => { const l = f.applica(CAT.carte); $("#pool").innerHTML = l.map((c) => cartaHTML(c.id, { attr: 'data-spiega="1" role="button" tabindex="0"' })).join("") || '<p class="nota">Nessuna carta con questi filtri.</p>'; };
    mostra();
    el.onclick = (e) => { const c = e.target.closest("[data-card],[data-leader]"); if (c) apriScheda(c, []); };
    el.onkeydown = (e) => { const c = e.key === "Enter" && e.target.closest("[data-card],[data-leader]"); if (c) apriScheda(c, []); };
  },
  impostazioni: (el) => { el.innerHTML = testata("Impostazioni") + `<div class="riquadro stretto">${impostazioniHTML()}</div>`; collegaImpostazioni(el); },
  crediti: (el) => {
    el.innerHTML = testata("Crediti") + `<div class="riquadro stretto testo-lungo"><h2>Il gioco</h2><p>Cicatrici, ${esc(CAT.etichetta || CAT.versione)}. Regole ${esc(CAT.regole)}, set ${esc(CAT.set.version || CAT.versione)}.</p>
      <h2>Illustrazioni</h2><p>Le figure di carte, Leader e simboli vengono da <a href="https://game-icons.net" target="_blank" rel="noopener">game-icons.net</a>, disegnate da Lorc, Delapouite e altri autori, con licenza <a href="https://creativecommons.org/licenses/by/3.0/" target="_blank" rel="noopener">CC BY 3.0</a>. Qui sono ricolorate e composte con fondali originali.</p>
      <h2>Caratteri</h2><p>Grenze Gotisch (Omnibus-Type) e Alegreya Sans (Huerta Tipográfica), con licenza SIL Open Font.</p>
      <h2>Da stampare</h2><p><a href="cicatrici_print_and_play.pdf" target="_blank">Carte e mazzi da ritagliare (PDF)</a><br><a href="${INGLESE ? "regolamento_en.html" : "regolamento.html"}" target="_blank">Regolamento completo su una pagina</a></p></div>`;
  },
};

const campoNome = () => `<label class="campo-t">Il tuo nome<input class="c-nome-g" maxlength="24" autocomplete="nickname" value="${esc(PREF.nome)}"></label>`;
function nomeScelto(vicino) {
  const c = $(".c-nome-g", vicino.closest(".riquadro")), n = c.value.trim();
  if (!n) { avviso("Scrivi il tuo nome: lo vedrà il tuo avversario."); c.focus(); return null; }
  preferisci("nome", n);
  return n;
}

// ------------------------------------------------------------------ filtri delle carte
const PAROLE = ["risonanza", "cenere", "fianco", "stirpe", "spezza", "scudo", "assalto", "impeto", "furia", "caccia", "bracconiere", "rinnovo"];
function filtri(cont, cambiato, leader = null) {
  const s = { testo: "", colore: "", tipo: "", costo: "" };
  const cols = leader ? [...LEAD[leader].colori, "N"] : [...Object.keys(CAT.colori), "N"], tipi = [...new Set(CAT.carte.map((c) => c.tipo))];
  const fila = (k, voci) => `<div class="fila" role="group">${voci.map(([v, t, cl]) => `<button data-f="${k}" data-v="${v}" class="${cl || ""}" aria-pressed="false">${t}</button>`).join("")}</div>`;
  cont.className = "filtri";
  cont.innerHTML = `<input type="search" placeholder="Cerca un nome, un effetto, una razza" aria-label="Cerca carte" list="parole-l"><datalist id="parole-l">${PAROLE.map((p) => `<option value="${p}">`).join("")}</datalist>
    ${fila("colore", cols.map((c) => [c, c === "N" ? "Neutrale" : CAT.colori[c], `t-${c} pastiglia`]))}${fila("tipo", tipi.map((t) => [t, ico(TIPO[t]) + t]))}${fila("costo", [0, 1, 2, 3, 4, 5].map((n) => [n, n]).concat([[6, "6+"]]))}`;
  $("input", cont).oninput = (e) => { s.testo = e.target.value.trim().toLowerCase(); cambiato(); };
  cont.onclick = (e) => {
    const b = e.target.closest("[data-f]");
    if (!b) return;
    const { f, v } = b.dataset;
    s[f] = s[f] === v ? "" : v;
    $$(`[data-f="${f}"]`, cont).forEach((x) => x.setAttribute("aria-pressed", x.dataset.v === s[f]));
    cambiato();
  };
  return { applica: (l) => l.filter((c) => (!s.tipo || c.tipo === s.tipo) && (!s.colore || (s.colore === "N" ? !c.colori.length : c.colori.includes(s.colore)))
    && (s.costo === "" || (s.costo === "6" ? c.costo >= 6 : c.costo === +s.costo))
    && (!s.testo || [c.nome, c.testo, c.razza || "", c.parole.join(" "), c.id].join(" ").toLowerCase().includes(s.testo))).sort((a, b) => a.costo - b.costo || a.nome.localeCompare(b.nome)) };
}

// ------------------------------------------------------------------ costruzione del mazzo
function editor(el, id) {
  const tutti = mazziMiei(), m = tutti.find((x) => x.id === id);
  if (!m) return vai("mazzi");
  const salva = () => salvaMazzi(tutti);
  if (!LEAD[m.leader]) {                                      // non ancora scelto, o non c'è più in questo set
    el.innerHTML = testata("Scegli il Leader", "Decide i colori delle carte che potrai usare.", "mazzi") + `<div class="leader-scelta">${CAT.leader.map((l) => `<section>${leaderHTML(l.id)}${leaderTesti(l.id)}<button class="btn pieno" data-l="${l.id}">Scegli ${esc(breveL(l.id))}</button></section>`).join("")}</div>`;
    el.onclick = (e) => { const b = e.target.closest("[data-l]"); if (b) { m.leader = b.dataset.l; salva(); disegnaSchermata(); } };
    return;
  }
  el.onclick = null;
  el.innerHTML = `<header class="s-testa"><a class="tondo" href="#mazzi" aria-label="Indietro">←</a><div><input id="e-nome" value="${esc(m.nome)}" maxlength="40" aria-label="Nome del mazzo"></div></header>
    <div class="editor"><div><div id="filtri"></div><div class="griglia-carte" id="pool"></div></div>
    <aside class="e-lato"><div id="e-stato"></div><div class="e-leader">${leaderHTML(m.leader)}<button class="btn" id="e-cambia">Cambia Leader</button></div><div id="e-lista"></div>
      <div class="bottoni"><button class="btn" id="e-copia">Copia il codice</button><button class="btn" id="e-incolla">Incolla un codice</button><button class="btn" id="e-elimina">Elimina il mazzo</button></div></aside></div><div id="e-barra"></div>`;
  const stato_ = () => {
    const n = contaCarte(m.carte), tot = CAT.costruzione.carte, pr = problemi(m);
    $("#e-stato").innerHTML = `<div class="e-conta"><b>${n}</b> di ${tot} carte</div><div class="avanzamento"><i style="width:${Math.min(100, (100 * n) / tot)}%"></i></div>${curva(m.carte)}
      ${pr.length ? `<ul class="problemi">${pr.slice(0, 5).map((x) => `<li>${esc(x)}</li>`).join("")}</ul>` : '<p class="ok">Mazzo pronto per giocare.</p><button class="btn pieno grande" id="e-gioca">Gioca con questo mazzo</button>'}`;
    const mute = n >= tot / 2 ? risonanzeSpente(m.carte) : [];
    const sole = n >= tot / 2 ? stirpiSole(m.carte) : [];
    if (mute.length || sole.length) $("#e-stato").append(nodo(`<ul class="consigli-mazzo">${sole.slice(0, 3).map(([x, k]) => `<li>${esc(nomeC(x))} ha la Stirpe: per accenderla nel mazzo ${k ? (k === 1 ? "c'è solo 1 altra carta" : `ci sono solo ${k} altre carte`) : "non ci sono altre carte"} di razza ${esc(CARTA[x].razza)}.</li>`).join("")}${mute.slice(0, 3).map(([x, k]) => `<li>${esc(nomeC(x))} risuona con ${CARTA[x].risonanza.map((t) => esc(t)).join(" o ")}: ${k ? `nel mazzo ${k === 1 ? "ce n'è 1" : `ce ne sono ${k}`}` : "nel mazzo non ce n'è"}.</li>`).join("")}</ul>`));
    const fuori = Object.keys(m.carte).filter((c) => !CARTA[c] || !legale(m.leader, c));
    if (fuori.length) { $("#e-stato").append(nodo(`<button class="btn">Togli le carte che ${breveL(m.leader)} non può usare</button>`)); $("#e-stato").lastElementChild.onclick = () => { fuori.forEach((c) => delete m.carte[c]); salva(); stato_(); }; }
    $("#e-barra").innerHTML = `<b>${n}</b> di ${tot}<span>${pr.length ? (n < tot ? (tot - n === 1 ? "ne manca 1" : `ne mancano ${tot - n}`) : "da sistemare") : "pronto"}</span><button class="btn">${$(".editor").classList.contains("mazzo-aperto") ? "Torna alle carte" : "Vedi il mazzo"}</button>`;
    $("#e-barra .btn").onclick = (e) => { e.currentTarget.textContent = $(".editor").classList.toggle("mazzo-aperto") ? "Torna alle carte" : "Vedi il mazzo"; };
    if ($("#e-gioca")) $("#e-gioca").onclick = () => { ricordaMazzo(m); nuovaStanza("costruito", true, m); };
    $("#e-lista").innerHTML = listaMazzo(m.carte, true);
  };
  const cambia = (cid, d) => {
    if (!CARTA[cid]) { delete m.carte[cid]; salva(); return stato_(); }
    if (d > 0 && copieGruppo(m.carte, cid) >= CARTA[cid].max) return avviso(`${nomeC(cid)}: al massimo ${CARTA[cid].max} ${CARTA[cid].max === 1 ? "copia" : "copie"}.`);
    const k = Math.max(0, (m.carte[cid] || 0) + d);
    if (k) m.carte[cid] = k; else delete m.carte[cid];
    suono(d > 0 ? "carta" : "clic"); salva(); stato_();
    const s = $(`#pool [data-slot="${cid}"]`); if (s) { s.classList.toggle("preso", k > 0); $("b.n", s).textContent = k; }
    $$("#pool [data-slot]").forEach((x) => $(".n-legami", x)?.replaceWith(nodo(nomiLegami(x.dataset.slot, m.carte, m.leader))));      // il mazzo è cambiato: anche le combo
  };
  const pool = () => {
    $("#pool").innerHTML = perLegami(f.applica(CAT.carte.filter((c) => legale(m.leader, c.id)))).map((c) => `<div class="slot ${m.carte[c.id] ? "preso" : ""}" data-slot="${c.id}">${cartaHTML(c.id, { attr: 'data-spiega="1"' })}
      ${nomiLegami(c.id, m.carte, m.leader)}<div class="contatore"><button class="tondo" data-d="-1" aria-label="Togli ${esc(c.nome)}">−</button><b class="n">${m.carte[c.id] || 0}</b><button class="tondo" data-d="1" aria-label="Aggiungi ${esc(c.nome)}">+</button></div></div>`).join("") || '<p class="nota">Nessuna carta con questi filtri.</p>';
  };
  let prima = false;                                           // prima le carte che si combinano di più con il mazzo di adesso
  const perLegami = (l) => { if (!prima) return l; const n = new Map(l.map((c) => [c.id, contaLegami(c.id, m.carte, m.leader)])); return [...l].sort((a, b) => n.get(b.id) - n.get(a.id)); };
  const f = filtri($("#filtri"), () => pool(), m.leader);
  const ord = nodo('<div class="fila"><button id="e-legami" aria-pressed="false">Prima chi si combina</button></div>');
  $("#filtri").append(ord);
  $("button", ord).onclick = (e) => { prima = !prima; e.currentTarget.setAttribute("aria-pressed", prima); pool(); };
  pool(); stato_();
  $("#pool").onclick = (e) => {
    const s = e.target.closest("[data-slot]"), b = e.target.closest("[data-d]");
    if (!s) return;
    if (b) return cambia(s.dataset.slot, +b.dataset.d);
    if (tattile()) return apriScheda($(".carta", s), []);
    cambia(s.dataset.slot, 1);
  };
  $("#e-lista").onclick = (e) => { const b = e.target.closest("[data-meno]"); if (b) cambia(b.dataset.meno, -1); };
  $("#e-nome").onchange = (e) => { m.nome = e.target.value.trim() || m.nome; salva(); };
  $("#e-cambia").onclick = async () => { if (contaCarte(m.carte) && !(await conferma("Cambiare Leader? Le carte restano nel mazzo, ma quelle di altri colori non saranno più valide.", "Cambia"))) return; m.leader = null; salva(); disegnaSchermata(); };
  $("#e-copia").onclick = async () => { const t = JSON.stringify({ leader: m.leader, carte: m.carte }); if (await copia(t)) avviso("Codice del mazzo copiato: incollalo a un amico."); };
  $("#e-incolla").onclick = () => {
    const d = finestra(`<h2>Incolla un codice</h2><p class="nota">Sostituisce Leader e carte di questo mazzo.</p><textarea rows="6" aria-label="Codice del mazzo"></textarea><div class="bottoni"><button class="btn" data-chiudi>Annulla</button><button class="btn pieno" id="i-ok">Usa questo codice</button></div>`, { classe: "piccola" });
    $("#i-ok", d).onclick = () => {
      try { const x = JSON.parse($("textarea", d).value); if (!LEAD[x.leader] || !x.carte) throw 0; m.leader = x.leader; m.carte = Object.fromEntries(Object.entries(x.carte).filter(([c, n]) => CARTA[c] && +n > 0).map(([c, n]) => [c, +n])); salva(); d.close(); disegnaSchermata(); }
      catch { avviso("Questo codice non è un mazzo di Cicatrici.", "errore"); }
    };
  };
  $("#e-elimina").onclick = async () => { if (await conferma(`Eliminare «${m.nome}»?`, "Elimina")) { salvaMazzi(tutti.filter((x) => x !== m)); vai("mazzi"); } };
}
async function copia(t) { try { await navigator.clipboard.writeText(t); return true; } catch { finestra(`<p class="nota">Copia questo testo:</p><textarea rows="5" readonly>${esc(t)}</textarea><div class="bottoni"><button class="btn" data-chiudi>Chiudi</button></div>`, { classe: "piccola" }); return false; } }

// ------------------------------------------------------------------ impostazioni
function impostazioniHTML() {
  const v = ["lenta", "normale", "veloce", "istantanea"];
  return `${campoNome()}<fieldset class="opzioni in-fila"><legend>Lingua · Language</legend>${Object.entries(LINGUE).map(([k, n]) => `<label translate="no"><input type="radio" name="lingua" value="${k}" ${LINGUA === k ? "checked" : ""}><span>${n}</span></label>`).join("")}</fieldset>
    <fieldset class="opzioni in-fila"><legend>Velocità delle animazioni</legend>${v.map((x) => `<label><input type="radio" name="velocita" value="${x}" ${PREF.velocita === x ? "checked" : ""}><span>${x}</span></label>`).join("")}</fieldset>
    <label class="interruttore"><input type="checkbox" id="i-suoni" ${PREF.suoni ? "checked" : ""}><span>Suoni</span></label><label class="campo-t">Volume<input type="range" id="i-volume" min="0.1" max="1" step="0.05" value="${PREF.volume}"></label>
    <label class="interruttore"><input type="checkbox" id="i-aiuti" ${PREF.aiuti ? "checked" : ""}><span>Suggerimenti durante la partita</span></label>`;
}
function collegaImpostazioni(el) {
  $(".c-nome-g", el).onchange = (e) => preferisci("nome", e.target.value.trim());
  $$('[name="lingua"]', el).forEach((x) => (x.onchange = () => cambiaLingua(x.value)));
  $$('[name="velocita"]', el).forEach((x) => (x.onchange = () => preferisci("velocita", x.value)));
  $("#i-suoni", el).onchange = (e) => { preferisci("suoni", e.target.checked); $("#tavolo")?.dispatchEvent(new Event("suoni")); suono("gemma"); };
  $("#i-volume", el).onchange = (e) => { preferisci("volume", +e.target.value); suono("gemma", 2); };
  $("#i-aiuti", el).onchange = (e) => preferisci("aiuti", e.target.checked);
}
function apriImpostazioni() {
  const d = finestra(`<header class="f-testa"><h2>Impostazioni</h2><button class="tondo" data-chiudi aria-label="Chiudi">✕</button></header>${impostazioniHTML()}`, { classe: "piccola" });
  collegaImpostazioni(d);
}

// ------------------------------------------------------------------ stanze
function entraIn(r) {
  sess = { codice: r.codice, token: r.token };
  salvata = {};
  localStorage.setItem("cic_sess", JSON.stringify(sess));
  ricordaStanza();
  history.replaceState(null, "", `?stanza=${r.codice}`);
  return poll();
}
async function nuovaStanza(modalita, ia, mazzo = null) {
  try {
    await entraIn(await call("/api/stanza", { nome: PREF.nome || "Giocatore", modalita, contro_ia: ia, ...(ia && modalita !== "guidata" ? { livello: PREF.livello || "normale", mazzo_ia: (modalita === "costruito" && CAT.mazzi.some((m) => m.nome === PREF.mazzo_ia) && PREF.mazzo_ia) || null } : {}) }));
    if (mazzo) await mandaMazzo(mazzo);
  } catch (e) { avviso(e.message, "errore"); disegnaSchermata(); }
}
function esci() {
  if (sess && stato) call("/api/esci", { ...sess }).catch(() => {});   // per il diario: partita abbandonata
  if (sess) dimenticaStanza(sess.codice);
  sess = null; stato = null; chiavePrep = "";
  staccato = false; document.body.classList.remove("staccato"); mazzoRivincita = null;
  $("#assente")?.remove();
  chiusuraTavolo();
  document.body.classList.remove("in-partita");
  history.replaceState(null, "", location.pathname);
  disegnaSchermata();
}

let chiavePrep = "";
function disegnaPreparazione() {
  const io = stato.giocatori[stato.io], altro = stato.giocatori[1 - stato.io], d = stato.draft, ia = altro && altro.ia;
  const passi = altro && altro.scelte != null && !altro.pronto ? `scelta ${Math.min(altro.scelte + 1, d.totale)} di ${d.totale}` : "sta scegliendo";
  if ($("#altro-fa")) $("#altro-fa").textContent = altro?.pronto ? "mazzo pronto" : passi;      // senza ridisegnare: le proprie carte restano ferme
  const chiave = JSON.stringify([stato.codice, stato.n_partita, io.pronto, d && [d.leader, d.scelte], altro && [altro.nome, altro.pronto]]);
  if (chiave === chiavePrep) return;
  chiavePrep = chiave;
  document.body.dataset.scena = "stanza";
  const el = $("#schermo");
  el.onclick = null; el.onkeydown = null;
  scrollTo(0, 0);
  const link = `${location.origin}${location.pathname}?stanza=${stato.codice}`;
  const invito = `<section class="invito"><p>Manda questo collegamento al tuo amico, o digli il codice</p><b class="codice">${stato.codice}</b><div class="bottoni"><button class="btn pieno" id="copia-link">Copia il collegamento</button>${navigator.share ? '<button class="btn" id="condividi">Condividi</button>' : ""}</div></section>`;
  const sfida = `<header class="s-testa"><button class="tondo" id="lascia-stanza" aria-label="Esci dalla stanza">←</button><div><h1>${io.pronto ? "Tutto pronto" : stato.modalita === "draft" ? (d && d.leader ? `Scelta ${d.scelte + 1} di ${d.totale}` : "Scegli il Leader") : "Scegli il mazzo"}</h1>
    <p>${ia ? "Contro il computer" : altro ? `Contro ${esc(altro.nome)}: <span id="altro-fa">${altro.pronto ? "mazzo pronto" : passi}</span>` : `Stanza ${stato.codice}: il tuo amico non è ancora entrato`}</p></div></header>`;
  if (io.pronto) {
    el.innerHTML = `${sfida}<div class="attesa-amico">${altro ? '<div class="pulsa"></div><p>La partita comincia appena siete pronti in due.</p>' : invito}${d ? `<aside class="e-lato mio-draft"><h2>Il tuo mazzo</h2><div class="e-leader">${leaderHTML(d.leader)}</div>${curva(d.carte)}${listaMazzo(d.carte)}</aside>` : ""}${stato.modalita !== "draft" ? '<button class="btn" id="ripensa">Cambia mazzo</button>' : ""}</div>`;
    if ($("#ripensa")) $("#ripensa").onclick = () => agisci("/api/mazzo/annulla");
  } else if (stato.modalita === "draft") disegnaDraft(el, d, sfida, altro ? "" : invito);
  else { el.innerHTML = `${sfida}${altro ? "" : invito}<div id="sm"></div>`; sceltaMazzo($("#sm"), "Gioca con questo", mandaMazzo); }
  $("#lascia-stanza").onclick = esci;
  if ($("#copia-link")) $("#copia-link").onclick = async () => { if (await copia(link)) avviso("Collegamento copiato."); };
  if ($("#condividi")) $("#condividi").onclick = () => navigator.share({ title: "Cicatrici", text: "Ti sfido a Cicatrici", url: link }).catch(() => {});
}

function disegnaDraft(el, d, sfida, invito) {
  if (!d.leader) {
    el.innerHTML = `${sfida}${invito}<div class="leader-scelta">${d.leader_offerta.map((id) => `<section>${leaderHTML(id)}${leaderTesti(id)}<button class="btn pieno" data-l="${id}">Scegli ${esc(breveL(id))}</button></section>`).join("")}</div>`;
    $$("[data-l]", el).forEach((b) => (b.onclick = () => agisci("/api/draft/leader", { leader: b.dataset.l })));
    return;
  }
  el.innerHTML = `${sfida}${invito}<div class="avanzamento"><i style="width:${(100 * d.scelte) / d.totale}%"></i></div><div class="draft"><div class="d-offerta">${d.offerta.map((id) => `<div class="slot">${cartaHTML(id, { cl: "grande", attr: `data-c="${id}" data-spiega="1" role="button" tabindex="0"` })}<div class="d-testo"><b>${esc(nomeC(id))}</b><small>${esc(CARTA[id].tipo)}${CARTA[id].razza ? `, ${esc(CARTA[id].razza)}` : ""}</small><p>${testoCarta(CARTA[id].testo)}</p></div>${nomiLegami(id, d.carte, d.leader)}<span class="nota">${d.carte[id] ? `ne hai già ${d.carte[id]}` : ""}</span><button class="btn pieno d-prendi">Prendi</button></div>`).join("")}</div>
    <aside class="e-lato"><div class="e-leader">${leaderHTML(d.leader)}</div>${curva(d.carte)}${listaMazzo(d.carte)}</aside></div>`;
  $$("[data-c]", el).forEach((b, k) => {
    muovi(b, [{ translate: "0 -40px", opacity: 0 }, { translate: "0 0", opacity: 1 }], 300, { delay: 70 * k, fill: "backwards" });
    const prendi = async () => { if (inviando) return; suono("carta"); await muovi(b, [{ translate: "0 0", opacity: 1 }, { translate: "0 80px", scale: 0.7, opacity: 0 }], 200); agisci("/api/draft/scelta", { carta: b.dataset.c }); };
    b.onclick = () => (tattile() ? apriScheda(b, [{ titolo: "Prendi questa carta", gruppo: "gioca", fai: prendi }]) : prendi()); b.onkeydown = (e) => { if (e.key === "Enter") prendi(); };
    $(".d-prendi", b.closest(".slot")).onclick = prendi;
  });
}
