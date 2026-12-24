"use strict";
// Combo e sinergie: quali carte si aiutano e perché. Il server ricava dai dati che cosa cerca e che cosa offre ogni
// carta (app/legami.py); qui le due liste si incrociano e si fanno vedere sul tavolo, nelle schede e nel mazzo.

const trova = (w, c) => (!w.tipo || c.tipo === w.tipo) && (!w.parola || (c.parole || []).includes(w.parola)) && (!w.razza || c.razza === w.razza) && (w.costo == null || c.costo <= w.costo) && (!w.offre || c.legami.offre.includes(w.offre)) && !(w.dove === "scarti" && c.legami.offre.includes("riprende"));     // chi riprende dagli Scarti non si riprende (§3.3)
const _legami = new Map();
// i legami fra a e b (carte o Leader) visti da a: [{ t: titolo, dove, da }]; "da" è chi dei due ha l'effetto
function legami(a, b) {
  const k = `${a}|${b}`;
  if (_legami.has(k)) return _legami.get(k);
  const A = CARTA[a] || LEAD[a], B = CARTA[b] || LEAD[b], out = [];
  if (A?.legami && B?.legami) {
    if (CARTA[b]) for (const w of A.legami.cerca) if (trova(w, B)) out.push({ t: w.p, dove: w.dove, da: a, risv: w.risv });
    if (CARTA[a] && a !== b) for (const w of B.legami.cerca) if (trova(w, A)) out.push({ t: w.r, dove: w.dove, da: b, risv: w.risv });
  }
  _legami.set(k, out);
  return out;
}

// raccoglie [carta, titolo] per titolo, i gruppi piccoli prima (dicono di più), e li scrive
function legamiHTML(titolo, coppie, max = 4) {
  const g = new Map();
  for (const [x, t] of coppie) g.set(t, [...(g.get(t) || []).filter((y) => y !== x), x]);
  if (!g.size) return "";
  return `<div class="legami"><b>${esc(titolo)}</b>${[...g].sort((a, b) => a[1].length - b[1].length).map(([t, xs]) =>
    `<p><span>${esc(t)}:</span> ${xs.slice(0, max).map((x) => esc(nomeC(x))).join(", ")}${xs.length > max ? ` e altre ${xs.length - max}` : ""}</p>`).join("")}</div>`;
}
const coppieLegami = (id, ids) => [...new Set(ids)].flatMap((x) => legami(id, x).map((l) => [x, l.t]));

// ------------------------------------------------------------------ sul tavolo
// le carte che contano adesso: la tua mano e il tuo campo; dagli Scarti solo ciò che da lì questa carta usa
function legateOra(id) {
  if (!P?.io || P.fine) return [];
  const g = P.io, qui = [...(g.mano || []), ...g.unita.map((u) => u.id), ...g.reliquie, g.leader.id].filter((x) => x !== id), out = [];
  const campo = new Set([...g.unita.map((u) => u.id), ...g.reliquie]), mano = new Set(g.mano || []);
  // una Risonanza scatta solo dal campo, quando giochi dalla mano; le Reazioni si giocano nel turno avversario
  const adesso = (x, l) => (!l.risv || g.leader.risvegliato) && (l.dove !== "campo" || !P.risuonano || P.risuonano.includes(l.da === id ? x : id)) && (l.dove !== "campo" || (campo.has(l.da) && mano.has(l.da === id ? x : id) && (CARTA[l.da === id ? x : id].tipo !== "Reazione" || !P.attivo_sei_tu)));
  for (const x of new Set(qui)) for (const l of legami(id, x)) if (l.dove !== "scarti" && adesso(x, l)) out.push([x, l.t]);
  for (const x of new Set(g.scarti)) for (const l of legami(id, x)) if (["scarti", "crescita"].includes(l.dove) && l.da === id) out.push([x, l.t, true]);
  return out;
}
const mio = (el) => el && P && !P.fine && el.closest("#tavolo") && !el.closest("#campo-avv, #leader-avv");
const legamiOraHTML = (el) => (mio(el) ? legamiHTML("Adesso si combina con", legateOra(el.dataset.card || el.dataset.leader)) : "");
function spegniLegami() { $$("#tavolo .legata").forEach((x) => x.classList.remove("legata")); }
function accendiLegami(el) {
  spegniLegami();
  if (!mio(el) || mira || P.combattimento || suonando) return;
  const l = legateOra(el.dataset.card || el.dataset.leader), ids = new Set(l.filter((x) => !x[2]).map((x) => x[0]));
  $$("#mano [data-card], #campo-io [data-card], #leader-io [data-leader]").forEach((x) => { if (x !== el && ids.has(x.dataset.card || x.dataset.leader)) x.classList.add("legata"); });
  if (l.some((x) => x[2])) $("#leader-io [data-scarti]")?.classList.add("legata");
}

// un filo d'oro dalla carta che ha l'effetto a quella che lo riceve
function filo(da, a, scritta, ritardo = 0) {
  if (!da || !a || da === a || !ritmo()) return;
  const [x1, y1] = centro(R(da)), [x2, y2] = centro(R(a)), cx = (x1 + x2) / 2 + (y2 - y1) * 0.18, cy = (y1 + y2) / 2 - Math.abs(x2 - x1) * 0.18 - 20;
  const s = nodo(`<div class="filo" aria-hidden="true"><svg><path pathLength="1" d="M${x1},${y1}Q${cx},${cy} ${x2},${y2}"/></svg><b style="left:${Math.max(scritta.length > 8 ? 136 : 30, Math.min(innerWidth - (scritta.length > 8 ? 136 : 30), x2))}px;top:${y2}px">${esc(scritta)}</b></div>`);
  document.body.append(s);
  muovi($("path", s), [{ strokeDashoffset: 1 }, { strokeDashoffset: 0 }], 520, { delay: ritardo * ritmo(), fill: "both", easing: "ease-out" });
  muovi($("b", s), [{ opacity: 0, transform: "translate(-50%,-50%) scale(.5)" }, { opacity: 1, transform: "translate(-50%,-90%) scale(1)" }], 260, { delay: (ritardo + 400) * ritmo(), fill: "both" });
  setTimeout(() => muovi(s, [{ opacity: 1 }, { opacity: 0 }], 260).then(() => s.remove()), (ritardo + 1400) * ritmo());
}
// che cosa si è acceso fra un fotogramma e il successivo: una Forza che sale per merito di un'altra carta o degli Scarti
const maiuscola = (t) => t.charAt(0).toUpperCase() + t.slice(1);
function legamiAccesi(prima, f) {
  const out = [], per = (u) => (u?.mod || []).reduce((m, x) => m.set(x.fonte, (m.get(x.fonte) || 0) + x.v), new Map());
  for (const [lato, k] of [["io", "io"], ["avv", "avversario"]]) {
    const vecchie = new Map(prima[k].unita.map((u) => [u.uid, u]));
    for (const u of f[k].unita) {
      const allora = per(vecchie.get(u.uid));
      for (const [fonte, n] of per(u)) {
        const d = n - (allora.get(fonte) || 0), sua = fonte === u.id;
        if (d <= 0 || fonte === "altro") continue;
        if (sua && !CARTA[u.id].legami.cerca.some((w) => w.dove === "crescita")) continue;
        out.push({ lato, da: sua ? "scarti" : fonte, a: u.uid, n: d });
      }
    }
  }
  return out;
}
async function animLegami(prima, f) {
  if (!ritmo() || f.fine) return;
  const l = legamiAccesi(prima, f).slice(0, 6);
  if (!l.length) return;
  l.forEach((x, k) => {
    const capo = `#leader-${x.lato}`, a = entita(x.lato, x.a);
    const da = x.da === "scarti" ? $(`${capo} [data-scarti]`) : LEAD[x.da] ? $(`${capo} .ritratto`) : $$(`#campo-${x.lato} [data-card="${x.da}"]`).find((y) => y !== a);
    filo(da, a, `+${x.n}`, k * 90);
  });
  suono("gemma", 3);
  await attesa(500);
}

// Fianco: un filo da chi presta la riga a chi combatte. Risonanza: la carta che scatta si illumina e lo dice
async function animCombo(prima, f, ev) {
  if (!ritmo() || f.fine) return;
  let n = 0;
  for (const e of ev) {
    if (e.t === "fianco") {
      const g = e.chi === "io" ? "io" : "avversario", cb = f.combattimento, attacca = cb && cb.attacca_tu === (e.chi === "io");
      const u = f[g].unita.find((x) => x.id === e.carta && !x.pronta && prima[g].unita.some((y) => y.uid === x.uid && y.pronta));
      if (u && cb) filo(entita(e.chi, u.uid), entita(e.chi, (attacca ? cb.att_ref : cb.bersaglio_ref) ?? "L"), `Fianco: ${nudo(CARTA[e.carta].fianco)}`, n++ * 90);
    } else if (e.t === "risuona" || e.t === "stirpe") {
      const chi = e.chi || (prima.attivo_sei_tu ? "io" : "avv"), el = $$(`#campo-${chi} [data-card="${e.carta}"]`).pop(), c = CARTA[e.carta];
      if (!el) continue;
      const testo = e.t === "stirpe" ? maiuscola(senzaPostille(c.stirpe).replace(/^quando [^,]*, (se .*?, )?/i, "")) : c.eco;      // la condizione si è già avverata: basta l'effetto
      // chi è appena entrato sta ancora volando dalla mano al campo: si aspetta che arrivi
      await Promise.race([Promise.all(el.getAnimations().map((x) => x.finished.catch(() => {}))), attesa(450)]);
      if (e.t === "stirpe") {                                  // il filo parte da chi della stessa razza la accende
        const amico = f[chi === "io" ? "io" : "avversario"].unita.find((u) => CARTA[u.id].razza === c.razza && entita(chi, u.uid) !== el);
        if (amico) filo(entita(chi, amico.uid), el, "Stirpe", n * 90);
      }
      const [x, y] = centro(R(el)), s = effimero(`<b>${ico(e.t === "stirpe" ? "stirpe" : "risonanza")} ${e.t === "stirpe" ? `Stirpe, ${esc(c.razza)}` : esc(c.nome)}</b>${testo ? `<span>${testoCarta(testo)}</span>` : ""}`, "eco", [Math.max(130, Math.min(innerWidth - 130, x)), y]);
      muovi(el, [{ filter: "none" }, { filter: "drop-shadow(0 0 16px var(--oro)) brightness(1.35)" }, { filter: "none" }], 700);
      muovi(s, [{ opacity: 0, transform: "translate(-50%,-20%) scale(.6)" }, { opacity: 1, transform: "translate(-50%,-90%) scale(1)", offset: 0.12 }, { opacity: 1, transform: "translate(-50%,-90%) scale(1)", offset: 0.88 }, { opacity: 0, transform: "translate(-50%,-130%)" }], 2000).then(() => s.remove());
      n++;
    }
  }
  if (n) { suono("gemma", 4); await attesa(1300); }
}

// ------------------------------------------------------------------ nel mazzo
// quante copie del mazzo (e il Leader) si combinano con una carta
function contaLegami(id, carte, leader) {
  let n = leader && legami(id, leader).length ? 1 : 0;
  for (const [x, k] of Object.entries(carte)) if (x !== id && k > 0 && legami(id, x).length) n += k;
  return n;
}
// con quali carte del mazzo si combina: i nomi, prima quelle in più copie
function nomiLegami(id, carte, leader, max = 3) {
  const xs = Object.entries(carte).filter(([x, k]) => x !== id && k > 0 && legami(id, x).length).sort((a, b) => b[1] - a[1]).map(([x]) => x);
  if (leader && legami(id, leader).length) xs.unshift(leader);
  return xs.length ? `<span class="n-legami">si combina con ${xs.slice(0, max).map((x) => esc(LEAD[x] ? breveL(x) : nomeC(x))).join(", ")}${xs.length > max ? ` e altre ${xs.length - max}` : ""}</span>` : '<span class="n-legami"></span>';
}
// le Stirpi che nel mazzo hanno pochi compagni di razza: [carta, quanti altri]
function stirpiSole(carte, minimo = 4) {
  return Object.keys(carte).filter((x) => carte[x] > 0 && CARTA[x]?.razza && CARTA[x].stirpe).map((x) => [x, Object.entries(carte).reduce((n, [y, k]) => n + (CARTA[y]?.razza === CARTA[x].razza ? k : 0), 0) - 1]).filter(([, n]) => n < minimo);
}
// le Risonanze che nel mazzo hanno poche carte per scattare: [carta che risuona, quante carte la accendono]
function risonanzeSpente(carte, minimo = 5) {
  return Object.keys(carte).filter((x) => carte[x] > 0 && CARTA[x]?.risonanza?.length).map((x) => [x, Object.entries(carte).reduce((n, [y, k]) => n + (CARTA[y] && CARTA[x].legami.cerca.some((w) => w.dove === "campo" && /risuon/.test(w.p) && trova(w, CARTA[y])) ? k : 0), 0)]).filter(([, n]) => n < minimo);
}
