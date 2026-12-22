"use strict";
// La prima partita guidata: una partita vera contro il computer (mazzi e prime carte in app/dati/guida.json),
// con una lezione alla volta. Le lezioni arrivano da regole.json: qui ci sono solo le condizioni e i punti
// dello schermo che possono nominare.

const INDICA = {
  "leader-io": "#leader-io .l-quadro", "leader-avv": "#leader-avv .l-quadro", "vite-io": "#leader-io .vite", "vite-avv": "#leader-avv .vite",
  "gemme-io": "#leader-io .l-gemme", mano: "#mano", "campo-io": "#campo-io", "campo-avv": "#campo-avv", fine: "#fine-turno", foglio: "#foglio", rotta: "#rotta", centro: "#centro",
};
const STATO = {
  unita_ruotata: () => P.io.unita.some((u) => !u.pronta),
  ferito: () => P.io.cicatrici.length > 0,
  due_cicatrici: () => P.io.cicatrici.length > 1,
  paga_cicatrice: () => P.azioni.some((a) => a.cicatrice),
  marea: () => P.regole.marea > 0 && P.round >= P.regole.marea,
  ferita_avversaria: () => P.avversario.vite < P.avversario.leader.vite_iniziali,
  respinto: () => Guida.esito === "respinto",
  scelta_gemme: () => P.azioni.filter((a) => a.gruppo === "gemme").length > 1,
  scelta_parata: () => P.azioni.filter((a) => a.gruppo === "parata").length > 1,
  reazione: () => P.azioni.some((a) => a.gruppo === "parata" && a.carta),
  risvegliato: () => P.io.leader.risvegliato,
  corde_io: () => P.io.alle_corde,
  corde_avv: () => P.avversario.alle_corde,
  crepuscolo_vicino: () => P.regole.crepuscolo - P.round <= 3,
};
const FAI = { gioca: "Prima gioca una carta.", attacca: "Prima attacca: scegli un attaccante e poi il Leader avversario.", turno: "Ora passa il turno.", opposizione: "Scegli se opporre un'Unità.", parata: "Scegli come parare.", gemme: "Scegli quante gemme mettere." };

const Guida = {
  ora: null, esito: null,
  get attiva() { return !!stato && stato.modalita === "guidata" && !!REGOLE && !sessionStorage.getItem(this.chiave("esci")); },
  get ferma() { return !!this.ora && !this.ora.fai; },          // durante una spiegazione le mosse aspettano «Avanti»
  chiave: (k) => `cic_guida_${stato.codice}_${stato.n_partita}_${k}`,
  viste() { return (sessionStorage.getItem(this.chiave("viste")) || "").split(",").filter(Boolean); },

  vale(l) {
    const q = l.quando, c = (g) => P.azioni.some((a) => a.gruppo === g);
    return (!q.fase || (q.fase.includes(P.fase) && !P.bersaglio)) && (!q.azione || c(q.azione)) && (!q.senza || !c(q.senza)) && (!q.stato || (STATO[q.stato] ? STATO[q.stato]() : false)) && (!l.fai || c(l.fai));
  },
  // chiamata ogni volta che tocca a te e il tavolo è fermo
  guarda() {
    this.togli();
    if (!this.attiva || !P || P.fine || P.mulligan || !P.tocca_a_te || $("dialog")) return;
    const viste = this.viste(), l = REGOLE.lezioni.find((x) => !viste.includes(x.id) && this.vale(x));
    if (l) this.mostra(l);
  },
  mostra(l) {
    this.ora = l;
    const n = this.viste().length + 1;
    const el = nodo(`<section id="lezione" class="${l.fai ? "fai" : ""}" role="dialog" aria-label="${esc(l.titolo)}"><p class="passo">Lezione ${n}</p><h3>${esc(l.titolo)}</h3><p>${mdish(l.testo)}</p>
      <div class="bottoni">${l.fai ? "" : '<button class="btn pieno" id="l-avanti">Avanti</button>'}${l.capitolo ? `<button class="link" data-capitolo="${l.capitolo}">Regola</button>` : ""}<button class="link" id="l-esci">Gioca senza guida</button></div></section>`);
    document.body.append(nodo('<div id="faro"></div>'), el);
    if (!l.fai) { $("#l-avanti").onclick = () => { suono("clic"); this.fatta(); this.guarda(); }; if (!tattile()) $("#l-avanti").focus({ preventScroll: true }); }
    $("#l-esci").onclick = () => { sessionStorage.setItem(this.chiave("esci"), "1"); this.togli(); if (P) disegnaFoglio(P, attivo() && P.tocca_a_te); };
    this.disponi();
    setTimeout(() => this.disponi(), 380);                      // il foglio delle scelte sale dal basso: si rimisura da fermo
    muovi(el, [{ opacity: 0, translate: "0 12px" }, { opacity: 1, translate: "0 0" }], 220);
  },
  // il riquadro va dove copre meno la cosa di cui parla (e il foglio delle scelte)
  disponi() {
    const l = this.ora, el = $("#lezione"), faro = $("#faro");
    if (!l || !el) return;
    let m = $(INDICA[l.indica] || "#tavolo");
    if (!m || !m.offsetWidth || m.classList.contains("nascosto")) m = $("#tavolo");
    const r = R(m), w = el.offsetWidth, h = el.offsetHeight, g = 14, f = $("#foglio"), fr = f && !f.classList.contains("nascosto") ? R(f) : null;
    const dentro = r.width < innerWidth * 0.95 || r.height < innerHeight * 0.9;
    faro.className = l.fai ? "solo-bordo" : "";
    faro.style.display = dentro ? "" : "none";
    Object.assign(faro.style, { left: r.left - 6 + "px", top: r.top - 6 + "px", width: r.width + 12 + "px", height: Math.min(r.height + 12, innerHeight - r.top + 6) + "px" });
    const x = (v) => Math.max(8, Math.min(innerWidth - w - 8, v)), y = (v) => Math.max(8, Math.min(innerHeight - h - 8, v));
    const cx = r.left + r.width / 2 - w / 2, cy = r.top + r.height / 2 - h / 2;
    const posti = [[r.right + g, cy], [r.left - w - g, cy], [cx, r.top - h - g], [cx, r.bottom + g], [innerWidth / 2 - w / 2, 8], [innerWidth / 2 - w / 2, innerHeight - h - 8]].map(([a, b]) => [x(a), y(b)]);
    const sopra = (q, [a, b]) => (q ? Math.max(0, Math.min(q.right, a + w) - Math.max(q.left, a)) * Math.max(0, Math.min(q.bottom, b + h) - Math.max(q.top, b)) : 0);
    const [a, b] = posti.map((p, i) => [p, sopra(r, p) + 2 * sopra(fr, p) + i]).sort((p, q) => p[1] - q[1])[0][0];
    Object.assign(el.style, { left: a + "px", top: b + "px" });
  },
  fatta() {
    if (this.ora) sessionStorage.setItem(this.chiave("viste"), [...this.viste(), this.ora.id].join(","));
    this.togli();
  },
  togli() { this.ora = null; $("#lezione")?.remove(); $("#faro")?.remove(); },
  // prima di mandare un'azione: true se la lezione in corso ne chiede un'altra
  blocca(a) {
    if (!this.ora) return false;
    if (this.ora.fai && a.gruppo !== this.ora.fai && this.vale(this.ora)) {
      if (a.gruppo !== "turno") return false;                   // altre mosse sono libere: la lezione resta lì
      avviso(FAI[this.ora.fai] || "Prima completa la lezione.");
      scossa($("#lezione"), 6);
      return true;
    }
    this.fatta();
    return false;
  },
};
addEventListener("resize", () => Guida.disponi());
