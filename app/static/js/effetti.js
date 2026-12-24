"use strict";
// Suoni sintetizzati (nessun file audio) e animazioni del tavolo. Tutto passa da ritmo(): velocità scelta
// nelle impostazioni, movimento ridotto del sistema e tasto «Salta».

const calmo = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
let saltando = false;
let fretta = 1;                                             // meno di 1: turno lungo del computer
const ritmo = () => fretta * (saltando || document.hidden ? 0 : { lenta: 1.5, normale: 1, veloce: 0.5, istantanea: 0 }[PREF.velocita] ?? 1);
const attesa = (ms) => (ritmo() ? sleep(ms * ritmo()) : Promise.resolve());

// ------------------------------------------------------------------ suoni
const suono = (() => {
  let ctx = null, uscita = null, rumore = null;
  function apri() {
    if (ctx) return ctx;
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return null;
    ctx = new AC();
    uscita = ctx.createDynamicsCompressor();
    const g = ctx.createGain(); g.gain.value = 0.55;
    uscita.connect(g).connect(ctx.destination);
    rumore = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate);
    const d = rumore.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    return ctx;
  }
  const inviluppo = (t, a, v, dur) => {
    const g = ctx.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(v * PREF.volume, t + a);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    g.connect(uscita);
    return g;
  };
  function nota(f, dur, { v = 0.3, tipo = "sine", dopo = 0, a = 0.006, verso = null } = {}) {
    const t = ctx.currentTime + dopo, o = ctx.createOscillator();
    o.type = tipo; o.frequency.setValueAtTime(f, t);
    if (verso) o.frequency.exponentialRampToValueAtTime(verso, t + dur);
    o.connect(inviluppo(t, a, v, dur)); o.start(t); o.stop(t + dur + 0.05);
  }
  function soffio(dur, { v = 0.3, da = 800, a = 800, q = 1, dopo = 0, att = 0.01, tipo = "bandpass" } = {}) {
    const t = ctx.currentTime + dopo, s = ctx.createBufferSource(), f = ctx.createBiquadFilter();
    s.buffer = rumore; s.loop = true; f.type = tipo; f.Q.value = q;
    f.frequency.setValueAtTime(da, t); f.frequency.exponentialRampToValueAtTime(a, t + dur);
    s.connect(f).connect(inviluppo(t, att, v, dur)); s.start(t, Math.random() * 0.5); s.stop(t + dur + 0.05);
  }
  const VOCI = {
    clic: () => nota(520, 0.05, { v: 0.12, tipo: "triangle" }),
    carta: () => { soffio(0.16, { da: 2600, a: 900, v: 0.35 }); nota(140, 0.09, { v: 0.3, dopo: 0.1 }); },
    pesca: () => soffio(0.12, { da: 1500, a: 3800, v: 0.2 }),
    gemma: (k = 0) => { nota(880 * 2 ** (k / 6), 0.35, { v: 0.16 }); nota(1760 * 2 ** (k / 6), 0.2, { v: 0.07 }); },
    attacco: () => soffio(0.28, { da: 400, a: 2400, v: 0.45, q: 2, att: 0.12 }),
    opposizione: () => { nota(190, 0.22, { v: 0.35, tipo: "triangle" }); soffio(0.1, { da: 900, a: 500, v: 0.25 }); },
    colpo: () => { nota(120, 0.35, { v: 0.8, verso: 42 }); soffio(0.18, { da: 1800, a: 200, v: 0.7, tipo: "lowpass" }); },
    parata: () => { for (const f of [1244, 1868, 2741]) nota(f, 0.45, { v: 0.13, tipo: "triangle" }); soffio(0.05, { da: 5000, a: 3000, v: 0.4 }); },
    crepa: () => { for (let k = 0; k < 6; k++) soffio(0.03, { da: 5200 - k * 500, a: 1600, v: 0.5, dopo: k * 0.028 + Math.random() * 0.02, q: 3 }); nota(92, 0.5, { v: 0.4, verso: 50 }); nota(1318, 0.9, { v: 0.05, dopo: 0.2 }); },
    morte: () => { soffio(0.4, { da: 900, a: 120, v: 0.4 }); nota(160, 0.4, { v: 0.25, verso: 60, tipo: "triangle" }); },
    cura: () => [523, 659, 784].forEach((f, k) => nota(f, 0.4, { v: 0.12, dopo: k * 0.07 })),
    turno: () => { nota(196, 1.1, { v: 0.35 }); nota(392, 0.8, { v: 0.16 }); nota(587, 0.6, { v: 0.08 }); },
    turnoAvv: () => nota(147, 0.8, { v: 0.25 }),
    risveglio: () => { [220, 277, 330, 440, 554].forEach((f, k) => nota(f, 1.1, { v: 0.16, tipo: "sawtooth", dopo: k * 0.09, a: 0.05 })); soffio(0.9, { da: 300, a: 4000, v: 0.25, att: 0.5 }); },
    vittoria: () => [392, 494, 587, 784, 988].forEach((f, k) => { nota(f, 1.4, { v: 0.2, dopo: k * 0.13 }); nota(f / 2, 1.2, { v: 0.12, tipo: "triangle", dopo: k * 0.13 }); }),
    battito: () => { for (const t of [0, 0.22, 0.95, 1.17]) nota(62, 0.22, { v: 0.7, dopo: t, verso: 44 }); },
    sconfitta: () => [294, 277, 220, 147].forEach((f, k) => nota(f, 1.3, { v: 0.22, tipo: "triangle", dopo: k * 0.24 })),
  };
  // i browser fanno partire l'audio solo dopo un gesto dell'utente
  for (const gesto of ["pointerdown", "keydown"]) addEventListener(gesto, () => { if (PREF.suoni && apri() && ctx.state === "suspended") ctx.resume(); }, { passive: true });
  return (nome, ...x) => {
    if (!PREF.suoni || !ctx || ctx.state !== "running" || saltando || document.hidden) return;
    try { VOCI[nome](...x); } catch { /* un suono mancato non ferma la partita */ }
  };
})();

// ------------------------------------------------------------------ mattoni
const R = (el) => el.getBoundingClientRect();
const centro = (r) => [r.left + r.width / 2, r.top + r.height / 2];
function muovi(el, quadri, ms, opt = {}) {
  if (!el || !ritmo()) return Promise.resolve();
  if (calmo()) quadri = [{ opacity: 0.4 }, { opacity: 1 }], ms = 150;
  return el.animate(quadri, { duration: ms * ritmo(), easing: "cubic-bezier(.2,.7,.2,1)", ...opt }).finished.catch(() => {});
}
function effimero(html, cl, pos) {
  const el = nodo(`<div class="${cl}">${html}</div>`);
  if (pos) { el.style.left = pos[0] + "px"; el.style.top = pos[1] + "px"; }
  $("#effetti").append(el);
  return el;
}
async function appare(el, tiene, { da = "scale(.7)", ms = 220 } = {}) {
  await muovi(el, [{ opacity: 0, transform: `translate(-50%,-50%) ${da}` }, { opacity: 1, transform: "translate(-50%,-50%) scale(1)" }], ms, { easing: "cubic-bezier(.34,1.56,.64,1)" });
  await attesa(tiene);
  muovi(el, [{ opacity: 1 }, { opacity: 0 }], 200).then(() => el.remove());
}
function scossa(el, px = 6, ms = 320) {
  if (!el || calmo()) return;
  const q = [0, -1, 0.8, -0.6, 0.4, -0.2, 0].map((k, i) => ({ translate: `${k * px}px ${(i % 2 ? 1 : -1) * k * px * 0.4}px` }));
  muovi(el, q, ms, { easing: "linear" });
}
function schegge(x, y, n, colore) {
  if (!ritmo() || calmo()) return;
  for (let k = 0; k < n; k++) {
    const s = effimero("", "scheggia", [x, y]), a = Math.random() * 6.28, d = 40 + Math.random() * 90;
    s.style.background = colore;
    muovi(s, [{ transform: `rotate(${a}rad) scale(1)`, opacity: 1 }, { transform: `translate(${Math.cos(a) * d}px,${Math.sin(a) * d + 30}px) rotate(${a * 4}rad) scale(.2)`, opacity: 0 }],
      420 + Math.random() * 320).then(() => s.remove());
  }
}

// ------------------------------------------------------------------ scene del tavolo
const fascia = (html, cl = "", tiene = 700) => ($$(".esito-scontro").forEach((x) => x.remove()), appare(effimero(html, `fascia ${cl}`), tiene, { da: "scale(1.25)" }));

function mostraCarta(id, scritta, lato, tiene = 850, su = null) {
  const el = effimero(`<p>${esc(scritta)}</p>${cartaHTML(id, { cl: "grande" })}`, `carta-in-scena ${lato}`);
  suono("carta");
  // la freccia dice su chi agisce: la carta si mette di lato per non coprirlo
  if (su) {
    const [x, y] = centro(R(su)), destra = x < innerWidth / 2;
    el.style.left = (destra ? Math.min(innerWidth - 150, x + innerWidth * 0.3) : Math.max(150, x - innerWidth * 0.3)) + "px";
    if ((piccolo() && !coricato())) { el.classList.add("minuta"); el.style.left = "50%"; el.style.top = y > innerHeight / 2 ? "26%" : "66%"; }
    setTimeout(() => { if (el.isConnected) { su.classList.add("bersaglio"); lineaFreccia((piccolo() && !coricato()) ? centro(R(el)) : [R(el).left + (destra ? 10 : R(el).width - 10), R(el).top + R(el).height * 0.55], [x, y], "mira"); } }, 320 * ritmo());
    setTimeout(() => { su.classList.remove("bersaglio"); $("#frecce").innerHTML = ""; }, (320 + tiene) * ritmo());
  }
  return appare(el, tiene, { da: `translateY(${lato === "avv" ? -120 : 120}px) scale(.6)`, ms: 300 });
}

// l'attaccante si lancia sul bersaglio; al contatto si vedono i due numeri e l'esito
async function animScontro(prima, e, ignorata, cadute = []) {
  const cb = prima && prima.combattimento, unita = cb && cb.bersaglio_ref != null && cb.bersaglio_ref !== "L";
  // contro un'Unità l'esito lo dicono le cadute (con Scudo il pareggio lo vince chi difende)
  const chiAtt = cb && cb.attacca_tu ? "io" : "avv", cadeDif = cadute.some((x) => x.chi !== chiAtt), cadeAtt = cadute.some((x) => x.chi === chiAtt);
  const colpo = unita ? cadeDif : +e.fa >= +e.db;
  const esito = !unita ? (colpo ? "A segno" : "Respinto") : cadeDif ? (cadeAtt ? "Cadono entrambe" : "Sconfitta") : cadeAtt ? "L'attaccante cade" : "Resiste";
  $("#frecce").innerHTML = "";
  if (!ritmo()) return;
  document.body.classList.add("colpisce");                     // la freccia ha finito il suo lavoro
  setTimeout(() => document.body.classList.remove("colpisce"), 1300 * ritmo());
  const io = cb && cb.attacca_tu, a = cb && entita(io ? "io" : "avv", cb.att_ref), d = cb && entita(io ? "avv" : "io", cb.bersaglio_ref ?? "L");
  if (e.carta) await mostraCarta(e.carta, CARTA[e.carta]?.tipo === "Reliquia" ? (io ? `${P?.nomi.avversario || "L'avversario"} spezza` : "Spezzi") : io ? `Reazione di ${P?.nomi.avversario || "chi difende"}` : "La tua Reazione", io ? "avv" : "io", 750);
  let punto = [innerWidth / 2, innerHeight / 2];
  if (a && d) {
    const [ax, ay] = centro(R(a)), [dx, dy] = punto = centro(R(d));
    a.classList.add("in-volo");
    const x = (dx - ax) * 0.72, y = (dy - ay) * 0.72;
    suono("attacco");
    await muovi(a, [{ translate: "0 0", scale: 1 }, { translate: `${-x * 0.1}px ${-y * 0.1}px`, scale: 1.08, offset: 0.35 }, { translate: `${x}px ${y}px`, scale: 1.1 }], 380, { easing: "ease-in", fill: "forwards" });
    await attesa(colpo ? 90 : 40);                             // un attimo fermi al contatto: il colpo pesa
    a.getAnimations().forEach((x) => x.cancel());
    muovi(a, [{ translate: `${x}px ${y}px`, scale: 1.1 }, { translate: "0 0", scale: 1 }], 380).then(() => a.classList.remove("in-volo"));
  }
  suono(colpo ? "colpo" : "parata");
  if (d && !unita && !piccolo()) punto = [R(d).right + 60, punto[1]];          // l'esito sta accanto al Leader, non sopra Vite e Cicatrici
  else if (d && piccolo()) punto = [innerWidth / 2, centro(R($("#centro")))[1]];          // sul telefono fra i due campi: non copre le Unità
  schegge(...(d ? centro(R($(".ritratto", d) || d)) : punto), colpo ? 14 : 7, colpo ? "var(--sangue)" : "var(--oro)");
  if (d) scossa(d, colpo ? 10 : 4);
  if (colpo) scossa($("#tavolo"), Math.min(8, 3 + (+e.fa - +e.db)), 380);
  const el = effimero(`<div class="numeri"><span class="att">${e.fa}</span><i>contro</i><span class="dif">${e.db}</span></div>
    <b class="${colpo ? "colpo" : "parato"}">${esito}</b>${e.carta ? `<small>con ${esc(nomeC(e.carta))}</small>` : ""}${ignorata ? `<p>Nessuna Vita persa: ${esc(ignorata.perche)}.</p>` : ""}`, "esito-scontro", [Math.max(170, Math.min(innerWidth - 170, punto[0])), Math.max(110, Math.min(innerHeight - 130, punto[1]))]);
  // l'esito resta in vista mentre il tavolo va avanti; ci si ferma solo quando c'è una regola da leggere
  const letto = appare(el, ignorata ? 1700 : 1000, { da: "scale(.4)" });
  await (ignorata ? letto : attesa(330));
}

async function animVita(lato, quante) {
  const L = $(`#leader-${lato}`), r = L && $(".ritratto", L);
  if (!r) return;
  suono("crepa");
  const [x, y] = centro(R(r));
  schegge(x, y, 10, "var(--oro)");
  scossa(L, 9);
  // la Vita persa vola fuori dal ritratto e si gira: diventa una Cicatrice
  $$(".cicatrice", L).slice(-quante).forEach((c, k) => {
    const [cx, cy] = centro(R(c)), dx = x - cx, dy = y - cy;
    c.style.zIndex = 12;
    muovi(c, [{ translate: `${dx}px ${dy}px`, transform: "perspective(500px) rotateY(180deg) scale(2.8)", filter: "brightness(.35) saturate(.4)" },
      { translate: `${dx * 0.55}px ${dy * 0.55 - 40}px`, transform: "perspective(500px) rotateY(90deg) scale(2.6)", filter: "brightness(.5)", offset: 0.5 },
      { translate: "0 0", transform: "perspective(500px) rotateY(0) scale(1)", filter: "none" }], 760, { delay: k * 140 * ritmo(), fill: "backwards", easing: "ease-in-out" }).then(() => (c.style.zIndex = ""));
  });
  L.classList.add("ferito");
  setTimeout(() => L.classList.remove("ferito"), 700);
  const n = effimero(`−${quante}`, "danno", [x, y]);
  muovi(n, [{ transform: "translate(-50%,-50%) scale(.3)", opacity: 0 }, { transform: "translate(-50%,-70%) scale(1.15)", opacity: 1, offset: 0.25 }, { transform: "translate(-50%,-150%) scale(1)", opacity: 0 }], 1200,
    { easing: "cubic-bezier(.34,1.56,.64,1)" }).then(() => n.remove());
  await attesa(480);
}

// il colpo finale: tutto si ferma, il ritratto si illumina di crepe e cade in due
async function animCaduta(lato) {
  const q = $(`#leader-${lato} .l-quadro`);
  if (!q || !ritmo()) return;
  await attesa(160);
  suono("crepa");
  const r = R(q), [x, y] = centro(r);
  $(".ritratto", q)?.classList.add("in-pezzi");
  scossa($("#tavolo"), 12, 520);
  schegge(x, y, 26, "var(--oro)");
  await muovi(q, [{ filter: "brightness(1)" }, { filter: "brightness(2.4)" }], 420, { easing: "ease-in" });
  animMorte(q.cloneNode(true), r);
  schegge(x, y, 18, "var(--sangue)");
  $(`#leader-${lato}`).classList.add("caduto");
  await attesa(900);
}

// l'Unità sconfitta si spezza in due lungo una crepa
function animMorte(copia, r) {
  if (!ritmo()) return;
  suono("morte");
  const TAGLI = ["polygon(0 0,62% 0,48% 30%,60% 55%,42% 100%,0 100%)", "polygon(62% 0,100% 0,100% 100%,42% 100%,60% 55%,48% 30%)"];
  TAGLI.forEach((t, k) => {
    const m = copia.cloneNode(true);
    Object.assign(m.style, { position: "fixed", left: r.left + "px", top: r.top + "px", width: r.width + "px", height: r.height + "px", margin: 0, clipPath: t });
    m.removeAttribute("data-ent");
    $("#effetti").append(m);
    const s = k ? 1 : -1;
    muovi(m, [{ transform: "none", opacity: 1, filter: "brightness(1.6)" }, { transform: `translate(${s * 8}px,0) rotate(${s * 2}deg)`, opacity: 1, offset: 0.3 }, { transform: `translate(${s * 46}px,70px) rotate(${s * 24}deg)`, opacity: 0 }], 780, { easing: "ease-in" })
      .then(() => m.remove());
  });
}

async function animRisveglio(lato, leader) {
  // le frasi parlano a chi ha il Leader: per quello dell'altro «le tue Unità» sono «le sue»
  const di = (t) => (lato === "io" ? t : t.replace(/\b(t)(uoi|uo|ua|ue)\b/gi, (_, c, x) => (c === "T" ? "S" : "s") + x));
  const id = leader.id, nuovo = di(leaderFrase(LEAD[id].risvegliato)), base = di(leaderFrase(LEAD[id].base)), perde = base && base !== nuovo ? base : "";
  const L = $(`#leader-${lato}`), r = L && $(".ritratto", L);
  suono("risveglio");
  if (r) muovi(r, [{ transform: "perspective(600px) rotateY(0)" }, { transform: "perspective(600px) rotateY(90deg)", filter: "brightness(2)" }, { transform: "perspective(600px) rotateY(0)" }], 700);
  esplodeOro();
  await fascia(`${ritratto(id, 5, 5)}<b>${esc(breveL(id))}</b><span>si Risveglia: Forza ${leader.forza}</span>${nuovo ? `<p>${testoCarta(nuovo)}</p>` : ""}${perde ? `<p class="perde">Non vale più: ${testoCarta(perde)}</p>` : ""}`, "oro", nuovo ? (perde ? 3000 : 1500) : 900);
}

const leaderFrase = (xs) => { const t = xs.map((x) => String(x).replace(RX_SPIEGA, "$1")).join(" "); return t.length > 150 ? "" : t; };

function esplodeOro() {
  if (calmo()) return;
  for (let k = 0; k < 5; k++) setTimeout(() => schegge(innerWidth * (0.15 + Math.random() * 0.7), innerHeight * (0.2 + Math.random() * 0.4), 16, "var(--oro)"), k * 260);
}
