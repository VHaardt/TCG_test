"use strict";
// Basi condivise dai file del client: chiamate al server, preferenze, dati del set, disegno di carte e Leader.
// Il client non conosce le regole: mostra lo stato che arriva dal server e i testi generati dai dati.

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (t) => String(t ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const mdish = (t) => esc(trTesto(t)).replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>").replace(/\*([^*]+)\*/g, "<em>$1</em>");
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const tattile = () => matchMedia("(hover: none)").matches;
const nodo = (html) => { const t = document.createElement("template"); t.innerHTML = html.trim(); return t.content.firstElementChild; };

let CAT = null, CARTA = {}, LEAD = {}, ARTE = null, REGOLE = null;
let sess = null, stato = null;

async function call(path, body) {
  const opt = body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {};
  let r;
  if (AbortSignal.timeout) opt.signal = AbortSignal.timeout(20000);
  try { r = await fetch(path, opt); } catch { throw new Error("Il server non risponde. Riprovo da solo fra poco."); }
  const j = await r.json().catch(() => null);
  // mentre si riavvia, l'hosting può rispondere con una sua pagina d'errore: vale come «non risponde»
  if (!j || r.status >= 502) throw new Error("Il server non risponde. Riprovo da solo fra poco.");
  if (!r.ok) throw Object.assign(new Error(j.errore || r.statusText), { stato: r.status });
  return j;
}

// ------------------------------------------------------------------ preferenze
const PREF = Object.assign({ nome: "", velocita: "normale", suoni: true, volume: 0.6, aiuti: true }, leggiLocale("cic_pref"));
if (!PREF.nome) PREF.nome = localStorage.getItem("cic_nome") || "";
function leggiLocale(k) { try { return JSON.parse(localStorage.getItem(k)) || {}; } catch { return {}; } }
function preferisci(k, v) { PREF[k] = v; localStorage.setItem("cic_pref", JSON.stringify(PREF)); }

// ------------------------------------------------------------------ avvisi e dialoghi
function avviso(msg, tipo = "") {
  if (!msg) return;
  if ($$("#avvisi .avviso:not(.via)").some((x) => x.textContent === msg)) return;      // lo stesso avviso non si impila
  const el = nodo(`<div class="avviso ${tipo}" role="status">${esc(msg)}</div>`);
  $("#avvisi").append(el);
  setTimeout(() => el.classList.add("via"), 4200);
  setTimeout(() => el.remove(), 4600);
}

// finestra sopra la schermata corrente; ritorna l'elemento, si chiude con Esc, col fondo o con [data-chiudi]
function finestra(html, { classe = "", quandoChiude = null } = {}) {
  const d = nodo(`<dialog class="finestra ${classe}"><div class="f-corpo">${html}</div></dialog>`);
  document.body.append(d);
  d.addEventListener("click", (e) => { if (e.target === d || e.target.closest("[data-chiudi]")) d.close(); });
  d.addEventListener("close", () => { const a = $("#anteprima", d); if (a) { a.classList.remove("su"); document.body.append(a); } d.remove(); if (quandoChiude) quandoChiude(d.returnValue); });
  d.showModal();
  nascondiAnteprima();
  return d;
}

function conferma(domanda, si, no = "Annulla") {
  return new Promise((ok) => {
    const d = finestra(`<p class="domanda">${esc(domanda)}</p><div class="bottoni"><button class="btn" value="no">${esc(no)}</button><button class="btn pieno" value="si">${esc(si)}</button></div>`,
      { classe: "piccola", quandoChiude: (v) => ok(v === "si") });
    $$("button", d).forEach((b) => (b.onclick = () => d.close(b.value)));
  });
}

// ------------------------------------------------------------------ figure
const fig = (nome, cl = "") => `<svg class="fig ${cl}" viewBox="0 0 512 512" aria-hidden="true"><use href="#f-${nome}"/></svg>`;
const ico = (chiave, cl = "") => fig(ARTE.interfaccia[chiave] || "scroll-unfurled", `ico ${cl}`);

function montaFigure() {
  const s = nodo(`<div id="figure" aria-hidden="true"><svg width="0" height="0">${Object.entries(ARTE.figure).map(([k, b]) =>
    `<symbol id="f-${k}" viewBox="0 0 512 512">${b}</symbol>`).join("")}${Object.keys(SCENE).map((r) =>
    `<symbol id="s-${r}" viewBox="0 0 120 90" preserveAspectRatio="xMidYMax slice">${SCENE[r]()}</symbol>`).join("")}</svg></div>`);
  document.body.prepend(s);
}

const TIPO = { "Unità": "unit", "Tattica": "tactic", "Reazione": "reaction", "Reliquia": "relic" };
const figuraDi = (c) => ARTE.carte[c.id] || ARTE.carte[c.nome] || ARTE.riserva[c.razza] || ARTE.riserva[TIPO[c.tipo]] || ARTE.riserva.tactic;

// Fondali: pochi tagli di sgorbia per razza, in inchiostro (--i) e mezzatinta (--m). Il caso è fisso: stesso seme, stesso disegno.
function caso(seme) { let x = seme; return () => ((x = (x * 16807) % 2147483647) / 2147483647); }
const raggi = (seme, cx = 60, cy = 40) => {
  const r = caso(seme); let d = "";
  for (let a = 0; a < 360; a += 7) {
    const t = ((a + r() * 4) * Math.PI) / 180, i = 26 + r() * 16, f = i + 14 + r() * 40, w = 0.012 + r() * 0.014;
    const p = (g, k) => `${(cx + Math.cos(t + g) * k).toFixed(1)},${(cy + Math.sin(t + g) * k).toFixed(1)}`;
    d += `M${p(0, i)}L${p(w, f)}L${p(-w, f)}Z`;
  }
  return `<path d="${d}" fill="var(--p)" opacity=".34"/>`;
};
const onde = (y, a, p, col, op = 1) => {
  let d = `M-10,95V${y}`;
  for (let x = -10; x < 130; x += p) d += `q${p / 4},${-a} ${p / 2},0t${p / 2},0`;
  return `<path d="${d}V95Z" fill="var(--${col})" opacity="${op}"/>`;
};
const SCENE = {
  Nani: () => raggi(7) + `<path d="M-5,90V62L14,40 26,56 40,34 58,64 76,44 92,60 108,36 125,58V90Z" fill="var(--m)"/><path d="M-5,90V76L10,66 30,78 52,70 80,80 104,68 125,76V90Z" fill="var(--i)"/><path d="M40,34l4,12-7,4ZM108,36l5,10-9,5ZM14,40l3,9-7,3Z" fill="var(--p)" opacity=".5"/>`,
  Demoni: () => raggi(13, 60, 60) + `<path d="M-5,90V60C2,66 6,52 4,40 14,50 16,58 14,66 22,58 24,44 20,32 34,46 36,62 34,72 42,70 46,64 46,56 54,64 56,72 56,78 64,74 70,64 68,52 80,62 82,70 80,76 90,68 94,52 90,34 104,48 106,62 104,70 112,64 116,54 116,44 122,54 125,60 125,66V90Z" fill="var(--m)"/><path d="M-5,90V76C4,78 8,72 8,64 16,74 18,80 18,84 30,82 34,76 34,68 44,78 48,84 48,86 60,84 66,78 68,70 76,78 78,82 78,86 90,82 96,74 96,64 108,72 112,80 112,84 120,82 124,78 125,72V90Z" fill="var(--i)"/>`,
  Tritoni: () => raggi(23, 60, 30) + onde(58, 7, 30, "m") + onde(68, 5, 22, "p", 0.4) + onde(71, 5, 22, "i"),
  Sirene: () => raggi(29, 88, 22) + `<circle cx="88" cy="22" r="13" fill="var(--p)" opacity=".7"/><path d="M-5,90V48L6,42 16,52 22,64 34,72 38,90Z" fill="var(--i)"/>` + onde(68, 4, 26, "m") + onde(78, 4, 20, "i"),
  Pirati: () => raggi(31, 60, 26) + `<path d="M12,72V18M12,24H30L27,34 31,46H12M104,72V12M104,18C94,22 90,34 90,46H104M104,14L118,46H104" fill="var(--m)" stroke="var(--i)" stroke-width="1.6"/>` + onde(68, 5, 24, "m") + onde(77, 4, 18, "i"),
  Treant: () => raggi(41) + `<path d="M8,95C14,70 10,50 4,30L10,28C14,38 16,44 18,30L22,30C20,48 20,60 24,95ZM98,95C102,64 100,50 94,34L99,32C103,42 104,46 106,20L111,20C109,46 112,70 118,95Z" fill="var(--i)"/><path d="M34,95C36,72 34,60 32,48L36,48C39,60 42,76 42,95ZM80,95C80,74 82,64 86,52L89,54C86,68 86,80 88,95Z" fill="var(--m)"/><path d="M-5,95V82C20,76 40,84 60,80 80,76 100,84 125,78V95Z" fill="var(--i)"/>`,
  "Non-morti": () => raggi(43, 26, 22) + `<circle cx="26" cy="22" r="12" fill="var(--p)" opacity=".6"/><path d="M8,84V64C8,54 24,54 24,64V84ZM92,84V58C92,46 112,46 112,58V84Z" fill="var(--m)"/><path d="M36,84V66H32V62H36V56H40V62H44V66H40V84ZM80,84V70H77V67H80V62H83V67H86V70H83V84Z" fill="var(--i)"/><path d="M-5,95V80C16,74 34,82 60,79 84,76 100,82 125,76V95Z" fill="var(--i)"/>`,
  Elfi: () => raggi(53, 60, 34) + `<path d="M6,95V60H-2L8,44H2L12,26 22,44H16L26,60H16V95ZM104,95V56H94L106,40H100L110,20 120,40H114L126,56H112V95Z" fill="var(--i)"/><path d="M32,95V68H26L34,54H30L36,42 42,54H38L46,68H39V95ZM82,95V66H75L84,52H80L86,38 92,52H88L97,66H89V95Z" fill="var(--m)"/><path d="M-5,95V84C30,78 90,78 125,84V95Z" fill="var(--i)"/>`,
  Goblin: () => raggi(61, 60, 30) + `<path d="M10,95V60C2,60 0,52 6,48 12,42 24,46 24,54 24,60 18,60 16,60V95ZM100,95V54C92,54 88,46 96,40 104,34 118,40 116,48 116,54 108,54 107,54V95Z" fill="var(--m)"/><path d="M30,95C30,76 27,66 24,58 31,66 34,78 34,95ZM38,95C38,82 41,72 45,66 43,76 42,84 42,95ZM84,95C84,78 82,70 78,62 86,70 88,82 88,95ZM92,95C92,84 95,76 98,72 97,80 96,88 96,95Z" fill="var(--i)"/><path d="M-5,95V80C10,84 20,78 34,82 54,86 74,78 92,82 106,85 116,79 125,82V95Z" fill="var(--i)"/>`,
  Umani: () => raggi(71, 60, 34) + `<path d="M4,95V40L6,34 8,40V95ZM20,95V48L22,42 24,48V95ZM98,95V44L100,38 102,44V95ZM112,95V34L114,28 116,34V95Z" fill="var(--i)"/><path d="M8,40L24,45 8,52ZM98,46L84,51 98,56Z" fill="var(--m)"/><path d="M-5,95V72H8V66H18V72H30V66H40V72H52V66H62V72H74V66H84V72H96V66H106V72H125V95Z" fill="var(--m)"/><path d="M-5,95V82C30,76 90,78 125,82V95Z" fill="var(--i)"/>`,
};
const scenaDi = (razza) => (SCENE[razza] ? razza : "Umani");
const arte = (figura, razza) => `<svg class="scena"><use href="#s-${scenaDi(razza)}"/></svg>${fig(figura, "ombra")}${fig(figura, "soggetto")}`;

// ------------------------------------------------------------------ testi delle carte
// "Parola *(spiegazione)*": la parola si sottolinea, la spiegazione va sotto la carta ingrandita.
const RX_SPIEGA = /([^.;,*]*?)(\s*)\*\(([^*]+)\)\*/g;
function taglioFrase(f) {
  const due = f.match(/^.* e (?=Stanca$)|^.* and you (?=Exhaust$)/);                    // "ha +1 in questo scontro e Stanca": la parola spiegata è solo l'ultima
  if (due) return due[0].length;
  const k = f.lastIndexOf(":") + 1; return k && !/^\s*[+\-]?\d/.test(f.slice(k)) ? k : 0;
}
function testoCarta(t, aCapo = true) {
  const tutto = String(trTesto(t) ?? "").replace(/(•[^•]*?)\s+(?=\*\*[^*]+:\*\*)/g, aCapo ? "$1\u0003" : "$1 ");      // dopo le voci, la riga seguente (Fianco, Cenere) va a capo
  return mdish(tutto.replace(RX_SPIEGA, (_, frase) => {
    const k = taglioFrase(frase), f = frase.slice(k), lead = f.match(/^\s*/)[0];
    return `${frase.slice(0, k)}${lead}\u0001${f.trim()}\u0002`;
  })).replace(/\u0001([^\u0002]*)\u0002/g, '<span class="kw">$1</span>').replace(/\s*•\s*/g, "<br>• ").replace(/\u0003/g, "<br>");
}
// sulla carta la formula della scelta si accorcia: quella intera è nella spiegazione
const testoStampato = (c) => String(trTesto(c.testo) ?? "").replace(/(?:quando la giochi, (?=scegli uno:)|when you play it, (?=choose one:))/, "");
function spiegazioni(t) {
  const out = [];
  for (const m of String(t ?? "").matchAll(RX_SPIEGA)) {
    const f = m[1].slice(taglioFrase(m[1])).trim().replace(/^•\s*/, "");
    if (!out.some((x) => x[1] === m[3])) out.push([f, m[3]]);
  }
  for (const [parola, x] of Object.entries(REGOLE?.chiavi || {})) if (new RegExp(`(^|[^\\p{L}])${parola}(?=[\\s.:])`, "u").test(String(t ?? "")) && !(/^(Spezza|Break)$/.test(parola) && !new RegExp(`${parola}:`).test(t))) out.push([parola, x]);
  return out;
}
const spiegaHTML = (t) => { const sp = spiegazioni(t); return sp.length ? `<dl class="spiega">${sp.map(([k, v]) => `<div><dt>${esc(k)}</dt><dd>${esc(v[0].toUpperCase() + v.slice(1))}</dd></div>`).join("")}</dl>` : ""; };

// ------------------------------------------------------------------ carte e Leader
const RARITA = { C: "Comune", NC: "Non comune", R: "Rara", E: "Epica", L: "Leggendaria" };
const TACCHE = { C: 1, NC: 2, R: 2, E: 3, L: 4 };
const nomeC = (id) => (CARTA[id] ? CARTA[id].nome : LEAD[id] ? LEAD[id].nome.split(",")[0] : id);
const nomeL = (id) => (LEAD[id] ? LEAD[id].nome : id);
const breveL = (id) => nomeL(id).split(",")[0];
const colNomi = (cs) => (cs.length ? cs.map((x) => CAT.colori[x]).join(" e ") : "Neutrale");
const classeCol = (cs) => `t-${(cs && cs[0]) || "N"} u-${(cs && (cs[1] || cs[0])) || "N"}`;

function cartaHTML(id, { cl = "", attr = "" } = {}) {
  const c = CARTA[id];
  if (!c) return `<div class="carta t-N u-N ${cl}" ${attr}><div class="c-nome">${esc(id)}</div></div>`;
  const testo = testoStampato(c), voci = testo.split("•").length - 1, lungo = testo.replace(RX_SPIEGA, "$1").length + 12 * voci;
  return `<div class="carta tp-${TIPO[c.tipo]} ${classeCol(c.colori)} ${cl}" data-card="${id}" ${attr}>
    <div class="c-arte">${arte(figuraDi(c), c.razza)}</div>
    <div class="c-costo" title="Costo"><b>${c.costo}</b></div><div class="c-segno" title="${esc(c.tipo)}">${ico(TIPO[c.tipo])}</div>
    <div class="c-nome ${c.nome.length > 21 ? "stretto" : ""}">${esc(c.nome)}</div>
    <div class="c-testo ${c.tipo === "Unità" && lungo > (voci ? 160 : 235) ? `colmo ${lungo > 285 ? "fitto fittissimo" : "fitto"}` : lungo > (c.tipo === "Unità" ? 999 : 240) ? "fitto zeppo" : lungo > (c.tipo === "Reliquia" ? 165 : 185) ? "fitto fittissimo" : lungo > (c.tipo === "Reliquia" ? 100 : 118) ? "fitto" : lungo > 90 ? "medio" : ""}">${testoCarta(testo, c.tipo === "Unità") || "<em>Nessun effetto.</em>"}</div>
    <div class="c-piede"><span class="c-tacche r-${c.rarita || "C"}" title="${RARITA[c.rarita] || ""}">${"<i></i>".repeat(TACCHE[c.rarita] || 1)}</span>
      <span class="c-tipo">${esc(c.tipo)}${c.razza ? `, ${esc(c.razza)}` : ""}</span></div>
    ${c.forza != null ? `<div class="c-forza" title="Forza"><b>${c.forza}</b></div>` : ""}</div>`;
}
const retroHTML = (cl = "") => `<div class="carta retro ${cl}"><svg viewBox="0 0 100 140"><path d="${CREPE[1]}M50,70L70,40 64,20M50,70L30,96 36,124"/></svg></div>`;

// Le crepe d'oro sul ritratto del Leader: una per ogni Vita perduta
const CREPE = [
  "M72,0L66,14 74,26 63,41 69,52M66,14L52,20 46,16M63,41L50,44",
  "M0,62L14,58 22,66 37,60 44,70 41,82M22,66L19,80 26,92",
  "M100,74L86,78 80,70 66,76 60,90 64,104M86,78L88,94",
  "M26,0L30,12 22,24 31,36 27,48M22,24L8,30 0,27M31,36L44,33",
  "M44,120L47,106 38,97 41,82M47,106L62,104 72,112 70,120M38,97L24,102 10,96 0,101",
  "M100,30L88,34 82,46 69,52M88,34L84,22 90,10M82,46L92,56 100,52",
  "M41,82L52,74 60,90M52,74L50,60 63,41",
];
function crepeHTML(n, nuove = 0) {
  return `<svg class="crepe" viewBox="0 0 100 120" preserveAspectRatio="none">${CREPE.slice(0, n).map((d, k) =>
    `<path class="${k >= n - nuove ? "nuova" : ""}" pathLength="1" d="${d}"/>`).join("")}</svg>`;
}
const ritratto = (id, crepe = 0, nuove = 0) => `<div class="ritratto ${classeCol(LEAD[id].colori)}">${arte(ARTE.leader[id] || ARTE.riserva.unit, LEAD[id].razza)}${crepeHTML(crepe, nuove)}</div>`;

function leaderHTML(id, { cl = "", attr = "", crepe = 0 } = {}) {      // la "carta" del Leader fuori dalla partita
  const l = LEAD[id], v = CAT.valori_leader;
  return `<div class="carta-leader ${classeCol(l.colori)} ${cl}" data-leader="${id}" ${attr}>${ritratto(id, crepe)}
    <div class="cl-nome"><b>${esc(breveL(id))}</b><span>${esc(l.nome.split(",").slice(1).join(",").trim())}</span></div>
    <div class="cl-valori"><span title="Vite iniziali">${ico("vita")}${l.vite || v.vite}</span><span title="Forza">${ico("forza")}${v.forza}</span><span title="Tempra: la sua difesa">${ico("tempra")}${l.tempra || v.tempra}</span></div></div>`;
}
function leaderTesti(id, risv = null) {
  const l = LEAD[id], v = CAT.valori_leader;
  return `<div class="lati"><section class="${risv === true ? "spento" : ""}"><h4>Base</h4><p>${l.base.map(testoCarta).join(" ") || "Nessun effetto."}</p></section>
    <section class="${risv === false ? "spento" : ""}"><h4>Risvegliato <small>da ${v.risveglio_a_vite} Vite in giù</small></h4><p>${l.risvegliato.map(testoCarta).join(" ") || "Nessun effetto."}</p></section></div>`;
}
const spiegaLeader = (id) => spiegaHTML([...LEAD[id].base, ...LEAD[id].risvegliato].join(" "));

const contaCarte = (carte) => Object.values(carte).reduce((a, b) => a + b, 0);
function listaMazzo(carte, bottoni = false) {
  const ids = Object.keys(carte).filter((id) => carte[id] > 0 && CARTA[id]).sort((a, b) => CARTA[a].costo - CARTA[b].costo || CARTA[a].nome.localeCompare(CARTA[b].nome));
  if (!ids.length && !contaCarte(carte)) return '<p class="nota">Ancora nessuna carta.</p>';
  const ignote = Object.keys(carte).filter((id) => carte[id] > 0 && !CARTA[id]);
  return `<ul class="lista-mazzo">${ignote.map((id) => `<li><span class="lm-costo">?</span><span class="lm-nome">Carta che non c'è più</span><span class="lm-n">${carte[id]}</span>${bottoni ? `<button class="tondo" data-meno="${esc(id)}" aria-label="Togli la carta che non c'è più">−</button>` : ""}</li>`).join("")}${ids.map((id) => `<li class="${classeCol(CARTA[id].colori)}" data-card="${id}"><span class="lm-costo">${CARTA[id].costo}</span><span class="lm-nome">${esc(CARTA[id].nome)}</span>
    <span class="lm-n">${carte[id]}</span>${bottoni ? `<button class="tondo" data-meno="${id}" aria-label="Togli una copia di ${esc(CARTA[id].nome)}">−</button>` : ""}</li>`).join("")}</ul>`;
}
function curva(carte) {
  const n = Array(8).fill(0);
  for (const [id, k] of Object.entries(carte)) if (CARTA[id]) n[Math.min(7, CARTA[id].costo)] += k;
  const m = Math.max(1, ...n);
  return `<div class="curva" role="img" aria-label="Carte per costo: ${n.map((x, i) => `${i}${i === 7 ? "+" : ""}: ${x}`).join(", ")}">${n.map((x, i) =>
    `<div><b>${x || ""}</b><i style="height:${(34 * x) / m}px"></i><span>${i}${i === 7 ? "+" : ""}</span></div>`).join("")}</div>`;
}

// ------------------------------------------------------------------ carta ingrandita al passaggio del mouse
function anteprima(e) {
  if (tattile()) return;
  const el = e.target.closest && e.target.closest("[data-card],[data-leader]");
  // mentre si sceglie un bersaglio o si combatte coprirebbe il duello: lì si guarda col tasto destro
  const scontro = el && el.closest("#tavolo") && (mira || P?.combattimento || suonando) && !el.dataset.mano;
  if (!el || scontro || el.closest("#anteprima") || el.closest("[data-senza-zoom]")) return nascondiAnteprima();
  const box = $("#anteprima");
  if (box._per === el) return;
  accendiLegami(el);
  // le carte già grandi (mano, mulligan, Arena) mostrano solo le spiegazioni delle parole chiave
  const solo = el.dataset.spiega && CARTA[el.dataset.card] ? richiamoHTML(el) + stirpeHTML(el) + avuotoHTML(el) + legamiOraHTML(el) + spiegaHTML(CARTA[el.dataset.card].testo) : null;
  if (solo === "") { box.classList.remove("su"); box._per = el; return; }
  box._per = el;
  box.innerHTML = solo || schedaCorpo(el);
  const host = el.closest("dialog");                       // sopra una finestra modale l'anteprima deve starci dentro
  if (box.parentElement !== (host || document.body)) (host || document.body).append(box);
  const r = (el.dataset.mano ? $(".carta", el) : el).getBoundingClientRect(), w = box.offsetWidth, h = box.offsetHeight;
  const largo = el.dataset.mano ? r.width * 0.4 : 0;                 // in mano la carta si ingrandisce al passaggio
  let x = r.right + 14 + largo; if (x + w > innerWidth - 8) x = r.left - w - 14 - largo;
  box.style.left = Math.max(8, x) + "px";
  box.style.top = Math.max(8, Math.min(innerHeight - h - 8, r.top + r.height / 2 - h / 2)) + "px";
  box.classList.add("su");
}
function nascondiAnteprima() { spegniLegami(); const b = $("#anteprima"); if (b) { b.classList.remove("su"); b._per = null; } }

// un testo di carta senza le spiegazioni fra parentesi in corsivo
const senzaPostille = (t) => (t || "").replace(/\s*\*\([^)]*\)\*/g, "");
function schedaCorpo(el) {
  if (el.dataset.leader) {
    const id = el.dataset.leader, risv = el.dataset.risv == null ? null : el.dataset.risv === "1";
    return `<div class="scheda-leader">${leaderHTML(id)}<h3>${esc(nomeL(id))}</h3>${leaderTesti(id, risv)}</div>${legamiOraHTML(el)}${spiegaLeader(id)}`;
  }
  const c = CARTA[el.dataset.card];
  return cartaHTML(el.dataset.card, { cl: "grande" }) + modHTML(el) + (c && el.closest ? richiamoHTML(el) + stirpeHTML(el) + avuotoHTML(el) + sciaHTML(el) + legamiOraHTML(el) : "") + (c ? spiegaHTML(c.testo) : "");
}
// telefono in piedi o coricato; coricato, le decisioni stanno di fianco al tavolo (stessa misura in stile.css)
const piccolo = () => innerWidth <= 860 || innerHeight <= 520, coricato = () => innerHeight <= 520 && innerWidth > innerHeight;
// modificatori dal vivo di un'Unità in campo
function modHTML(el) {
  if (!el.dataset.mod) return "";
  const c = CARTA[el.dataset.card];
  return `<div class="modificatori"><b>Forza stampata ${c.forza}</b>${JSON.parse(el.dataset.mod).map((m) => `<span class="${m.v > 0 ? "su" : "giu"}">${m.v > 0 ? "+" : "−"}${Math.abs(m.v)} ${
    m.fonte === "altro" ? "altri effetti" : m.fonte === el.dataset.card ? "propria abilità" : `da ${esc(nomeC(m.fonte))}`}${m.scontro ? " (solo negli scontri)" : ""}</span>`).join("")}</div>`;
}
