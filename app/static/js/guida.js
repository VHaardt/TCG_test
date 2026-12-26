"use strict";
// La partita guidata: una partita vera del motore, con mani e mosse scritte in app/dati/guida.json. Il server
// dice a che passo si è ("guida": lezioni da mostrare, mossa da fare) e blocca le altre mosse; i testi delle
// lezioni arrivano da regole.json. Qui c'è solo come si mostrano.

// i punti dello schermo che una lezione può indicare; senza "indica" si illumina la mossa da fare
const INDICA = {
  "leader-io": "#leader-io .l-quadro", "leader-avv": "#leader-avv .l-quadro", "vite-io": "#leader-io .vite", "vite-avv": "#leader-avv .vite",
  "gemme-io": "#leader-io .l-gemme", "gemme-avv": "#leader-avv .l-gemme", mano: "#mano", "campo-io": "#campo-io", "campo-avv": "#campo-avv", foglio: "#foglio", rotta: "#rotta", centro: "#centro",
};

const Guida = {
  ora: null, letti: "", aiutata: "",                                       // letti = passo e numero di lezioni già viste lì
  get attiva() { return !!P && !!P.guida && !!REGOLE; },
  get ferma() { return !!this.ora && !this.ora.fai; },          // durante una spiegazione le mosse aspettano «Avanti»
  chiave: () => `${stato.codice}/${stato.n_partita}/${P.guida.passo}`,
  get mossa() { return P?.guida && P.azioni.find((a) => a.i === P.guida.mossa); },

  // chiamata ogni volta che tocca a te e il tavolo è fermo
  guarda() {
    this.togli();
    if (!this.attiva || P.fine || !P.tocca_a_te || $("dialog")) return;
    const ids = P.guida.lezioni, viste = this.letti.startsWith(this.chiave() + "#") ? +this.letti.split("#")[1] : 0;
    const k = Math.min(viste, Math.max(0, ids.length - 1));
    const letto = P.guida.libero && viste >= ids.length;          // turno libero: la lezione si chiude con «Avanti» e il tavolo resta scoperto
    const l = (!letto && REGOLE.lezioni.find((x) => x.id === ids[k])) || { testo: REGOLE.promemoria[P.guida.libero ? (P.combattimento ? "libero_scontro" : "libero") : this.mossa.gruppo] || "", breve: true };
    const aiuto = l.prova && this.aiutata === this.chiave() ? { prova: false, titolo: "Quasi!", testo: l.aiuto, azione: "Tocca la risposta illuminata." } : null;
    this.mostra({ ...l, ...aiuto, fai: P.guida.libero ? letto : k >= ids.length - 1, k, n: P.guida.prima + k + 1 });
  },
  mostra(l) {
    this.ora = l;
    document.body.classList.toggle("in-prova", !!(l.prova && l.fai));
    const el = nodo(`<section id="lezione" class="${l.fai ? "fai" : ""} ${l.breve ? "breve" : ""}" role="dialog" aria-label="${esc(l.titolo || "Cosa fare")}">
      ${l.breve ? "" : `<p class="passo">${l.n} di ${P.guida.totale}</p><h3>${esc(l.titolo)}</h3>`}<p>${mdish(l.testo)}</p>${l.fai && l.azione ? `<p class="ordine">${mdish(l.azione)}</p>` : ""}
      <div class="bottoni">${l.fai ? "" : '<button class="btn pieno" id="l-avanti">Avanti</button>'}${l.capitolo ? `<button class="link" data-capitolo="${l.capitolo}">Regola</button>` : ""}${l.breve ? "" : '<button class="link" id="l-esci">Gioca senza guida</button>'}</div></section>`);
    document.body.append(nodo('<div id="faro"></div>'), el);
    if (!l.fai) { $("#l-avanti").onclick = () => { suono("clic"); this.letti = `${this.chiave()}#${l.k + 1}`; this.guarda(); }; if (!tattile()) $("#l-avanti").focus({ preventScroll: true }); }
    if ($("#l-esci")) $("#l-esci").onclick = (e) => {               // un tocco per sbaglio non chiude la guida: ne servono due
      if (!e.target.dataset.certo) { e.target.dataset.certo = "1"; e.target.textContent = "Sicuro? Tocca ancora per lasciarla"; return this.disponi(); }
      this.togli(); agisci("/api/guida/lascia");
    };
    this.disponi();
    setTimeout(() => this.disponi(), 380);                      // il foglio delle scelte sale dal basso: si rimisura da fermo
    muovi(el, [{ opacity: 0, translate: "0 12px" }, { opacity: 1, translate: "0 0" }], 220);
  },
  // la cosa da illuminare: quella della lezione, oppure la mossa (e il suo bersaglio, quando si mira)
  punto() {
    const l = this.ora, a = this.mossa;
    if (!l.fai) return $(INDICA[l.indica] || "#tavolo");
    if (P.guida.libero) return $(P.combattimento ? "#foglio" : "#mano");      // ultimo turno: sceglie chi impara
    if (l.prova) return $("#foglio");                             // qui la risposta la trova chi impara
    const quadro = (x) => $(".l-quadro", x || document.body) || x;      // del Leader si illumina il ritratto, non tutto il pannello
    if (mira && a.bersaglio) return a.bersaglio.uid === "L" ? quadro(entita(a.bersaglio.lato, "L")) : entita(a.bersaglio.lato, a.bersaglio.uid);
    if (a.gruppo === "turno") return $("#fine-turno");
    if (a.gruppo === "gioca" && a.eco) return $("#leader-io [data-scarti]");
    if (a.gruppo === "gioca") return $(`[data-mano="${a.carta}"]`);
    if (a.gruppo === "rimargina") return $(`#leader-io [data-scar="${a.carta}"]`);
    if (a.gruppo === "parata") {                                // prima la linguetta, poi chi paga, poi la conferma
      const b = $(`#foglio [data-i="${a.i}"]`), pan = b?.closest("[data-pan]");
      if (pan?.classList.contains("nascosto")) return $(`#foglio [data-dif="${pan.dataset.pan}"]`);
      return b?.classList.contains("nascosto") ? $(`[data-paga="${b.dataset.con}"]`, pan) : b;
    }
    if (["gemme", "opposizione", "fianco", "attizza"].includes(a.gruppo)) return $(`#foglio [data-i="${a.i}"]`);
    return a.sorgente === "L" ? quadro(entita("io", "L")) : entita("io", a.sorgente);
  },
  // il riquadro va dove copre meno la cosa di cui parla (e il foglio delle scelte)
  disponi() {
    const l = this.ora, el = $("#lezione"), faro = $("#faro");
    if (!l || !el || !P) return;
    let m = this.punto();
    if (!m || !m.offsetWidth || m.classList.contains("nascosto")) m = $("#tavolo");
    $$(".indicata").forEach((x) => x !== m && x.classList.remove("indicata"));
    if (m.dataset.mano) m.classList.add("indicata");             // la carta da giocare sta davanti alle vicine
    const r = R(m), w = el.offsetWidth, h = el.offsetHeight, g = 14, f = $("#foglio"), fr = f && !f.classList.contains("nascosto") ? R(f) : null;
    const dentro = r.width < innerWidth * 0.95 || r.height < innerHeight * 0.9;
    faro.className = l.fai ? "solo-bordo" : "";
    faro.style.display = dentro ? "" : "none";
    Object.assign(faro.style, { left: r.left - 6 + "px", top: r.top - 6 + "px", width: r.width + 12 + "px", height: Math.min(r.height + 12, innerHeight - r.top + 6) + "px" });
    const x = (v) => Math.max(8, Math.min(innerWidth - w - 8, v)), y = (v) => Math.max(8, Math.min(innerHeight - h - 8, v));
    const o = fr && l.fai ? fr : r, cx = o.left + o.width / 2 - w / 2, cy = o.top + o.height / 2 - h / 2;
    const posti = [[o.right + g, cy], [o.left - w - g, cy], [cx, o.top - h - g], [cx, o.bottom + g], [innerWidth / 2 - w / 2, 8], [innerWidth / 2 - w / 2, innerHeight - h - 8]].map(([a, b]) => [x(a), y(b)]);
    // se vicino alla mossa si copre qualcosa, si cerca posto anche nel resto dello schermo
    for (const a of [8, innerWidth / 2 - w / 2, innerWidth - w - 8]) for (let b = 8; b < innerHeight - h; b += 40) posti.push([x(a), y(b)]);
    const scoperti = (l.scoperti || []).map((k) => $(INDICA[k])).filter((e) => e?.offsetWidth).map(R);
    const sopra = (q, [a, b]) => (q ? Math.max(0, Math.min(q.right, a + w) - Math.max(q.left, a)) * Math.max(0, Math.min(q.bottom, b + h) - Math.max(q.top, b)) : 0);
    // quando si attacca il bersaglio è lontano dall'attaccante: neanche quello va coperto
    const b2 = this.mossa?.bersaglio, br = l.fai && b2 ? entita(b2.lato, b2.uid) : null, bersaglio = br ? R(br) : null;
    const c = $("#centro"), numeri = P.combattimento && c ? R(c) : null;     // i due numeri dello scontro restano in vista, se c'è posto
    if (P.guida.libero && l.fai && !P.combattimento && c) { const q = R(c); return void Object.assign(el.style, { left: x(q.left + q.width / 2 - w / 2) + "px", top: y(q.top + q.height / 2 - h / 2) + "px" }); }
    const [a, b] = posti.map((p, i) => [p, 4 * sopra(r, p) + 2 * sopra(fr, p) + sopra(bersaglio, p) + sopra(numeri, p) + scoperti.reduce((n, q) => n + sopra(q, p), 0) + Math.min(i, 6) * 40]).sort((p, q) => p[1] - q[1])[0][0];
    Object.assign(el.style, { left: a + "px", top: b + "px" });
  },
  togli() { this.ora = null; document.body.classList.remove("in-prova"); $("#lezione")?.remove(); $("#faro")?.remove(); $$(".indicata").forEach((x) => x.classList.remove("indicata")); },
  // prima di mandare un'azione: true se il copione ne chiede un'altra
  blocca(a) {
    if (!a.bloccata) return false;
    if (this.ora?.prova) {                                        // risposta sbagliata: si dice perché e si illumina quella giusta
      this.aiutata = this.chiave();
      this.guarda();
      if ($("#lezione")) scossa($("#lezione"), 6);
      return true;
    }
    const l = P.guida.libero ? a.gruppo === "turno" ? "Non finire adesso: in questo turno puoi vincere. Attacca il Leader avversario." : "Così non ti resterebbe abbastanza per il colpo finale: prova un'altra mossa." : REGOLE.promemoria[this.mossa?.gruppo];
    avviso((l && l.replace(/\*\*/g, "")) || "Prima completa la lezione.");
    if ($("#lezione")) scossa($("#lezione"), 6);
    return true;
  },
};
addEventListener("resize", () => Guida.disponi());
