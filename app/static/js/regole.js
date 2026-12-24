"use strict";
// Regole consultabili: tutto viene da regole.json, generato dal manuale e dal preset (tools/manuale/build.py).

function apriRegole(capitolo = null, cerca = "") {
  if (!REGOLE) return avviso("Le regole non si sono caricate: ricarica la pagina.");
  const d = finestra(`<header class="f-testa"><h2>Regole</h2><input type="search" id="r-cerca" placeholder="Cerca: Guardia, Alle Corde, Reazione…" aria-label="Cerca nelle regole"><button class="tondo" data-chiudi aria-label="Chiudi">✕</button></header>
    <div class="r-corpo"><nav id="r-indice" aria-label="Capitoli"></nav><div id="r-testo" tabindex="-1"></div></div>`, { classe: "regole" });
  const indice = $("#r-indice", d), host = $("#r-testo", d);
  const ombra = host.attachShadow({ mode: "open" });
  const css = REGOLE.css.replace(/@import[^;]+;/g, "").replace(/:root\[data-theme="dark"\]/g, ":host").replace(/:root:not\(\[data-theme="light"\]\)/g, ":host").replace(/:root\b/g, ":host");
  const mostra = (html, titolo) => {
    ombra.innerHTML = `<style>${css}
      :host{--f-titolo:"Grenze Gotisch",serif;--f-testo:"Alegreya Sans",sans-serif;--carta:transparent;--superficie:#232a45;--inchiostro:#ece6d6;--tenue:#a9aec6;--linea:#3a4263;--brace:#f0a24a;--brace-chiaro:#3b2c1c;--guardia:#7fb8ea;--guardia-chiaro:#1d3150;--cicatrice:#ef6a73;--cicatrice-chiaro:#43202c;--testata:#0f1322;--testata-testo:#ece6d6;font:400 1.08rem/1.55 var(--f-testo);color:var(--inchiostro)}
      .testo{max-width:70ch;margin:0;padding:.2rem 0 3rem} .testo h2{font:700 2.1rem/1 var(--f-titolo);margin:.2rem 0 1rem;letter-spacing:0} .testo :is(h2,h3,h4,.box-tit){text-transform:none!important;letter-spacing:0!important} .testo h2{border:0!important;padding-top:0!important} .testo h4{font:700 1.35rem/1.1 var(--f-titolo)} .testo h3{font:700 1.6rem/1.1 var(--f-titolo)} .testo h2::before{content:none!important} mark{background:#e2ab45;color:#141829;border-radius:2px;padding:0 .1em}
      .r-voce{display:block;width:100%;text-align:left;background:none;border:0;border-bottom:1px solid var(--linea);padding:.7rem 0;color:inherit;font:inherit;cursor:pointer} .r-voce b{color:#f7d98c;display:block}</style>
      <div class="testo corpo-r"><h2>${esc(titolo)}</h2>${html}</div>`;
    host.scrollTop = 0;
    ombra.querySelectorAll('a[href^="#"]').forEach((a) => a.addEventListener("click", (e) => {
      const id = a.getAttribute("href").slice(1), qui = ombra.getElementById(id);
      e.preventDefault();
      if (qui) return qui.scrollIntoView();
      const s = REGOLE.sezioni.find((x) => x.id === id || x.html.includes(`id="${id}"`));
      if (s) { vai(s.id); const el = ombra.getElementById(id); if (el) el.scrollIntoView(); }
    }));
  };
  const vai = (id) => {
    const s = REGOLE.sezioni.find((x) => x.id === id) || REGOLE.sezioni[0];
    $$("button", indice).forEach((b) => b.classList.toggle("scelto", b.dataset.c === s.id));
    const b = $(".scelto", indice); if (b) b.scrollIntoView({ block: "nearest", inline: "center" });
    mostra(s.html, s.titolo);
  };
  indice.innerHTML = REGOLE.sezioni.map((s) => `<button data-c="${s.id}">${esc(s.titolo)}</button>`).join("");
  indice.onclick = (e) => { const b = e.target.closest("[data-c]"); if (b) { $("#r-cerca", d).value = ""; vai(b.dataset.c); } };
  const trova = (q) => {
    q = q.trim().toLowerCase();
    if (q.length < 2) return vai(capitolo);
    const out = [], dove = (t) => { const m = rx.exec(t.toLowerCase()); return m ? m.index : -1; };
    const rx = new RegExp(`(?<![\\p{L}\\d])${q.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}`, "u");      // a inizio parola: «scia» non è «lascia»
    for (const [t, h] of Object.entries(REGOLE.glossario)) if (dove(t) >= 0) out.push(["glossario", t, h.replace(/<[^>]+>/g, "")]);
    const tmp = document.createElement("div"), voci = [], altri = [];
    for (const s of REGOLE.sezioni) {
      if (s.id === "glossario") continue;
      tmp.innerHTML = s.html;
      for (const dt of tmp.querySelectorAll("dt")) {               // le parole chiave: la definizione viene prima di tutto il resto
        const t = dt.textContent.replace(/\s+/g, " ").trim(), x = (dt.nextElementSibling?.textContent || "").replace(/\s+/g, " ").trim();
        if (dove(t) >= 0) voci.unshift([s.id, t, x]); else if (dove(x) >= 0) voci.push([s.id, t, x]);
      }
      for (const el of tmp.querySelectorAll("p,li,tr")) {
        const t = el.textContent.replace(/\s+/g, " ").trim();
        if (dove(t) >= 0) altri.push([s.id, s.titolo, t]);
      }
    }
    out.push(...voci, ...altri);
    const segna = (t) => { const i = dove(t), da = Math.max(0, i - 90); return i < 0 ? esc(t.slice(0, 200)) : `${da ? "…" : ""}${esc(t.slice(da, i))}<mark>${esc(t.slice(i, i + q.length))}</mark>${esc(t.slice(i + q.length, i + 150))}`; };
    mostra(out.slice(0, 40).map(([id, t, x]) => `<button class="r-voce" data-c="${id}"><b>${esc(t)}</b>${segna(x)}</button>`).join("") || "<p>Niente con questa parola. Prova con un termine del gioco, come Parata o Cicatrice.</p>", `Risultati per «${q}»`);
    ombra.querySelectorAll("[data-c]").forEach((b) => (b.onclick = () => vai(b.dataset.c)));
  };
  $("#r-cerca", d).oninput = (e) => trova(e.target.value);
  if (cerca) { $("#r-cerca", d).value = cerca; trova(cerca); } else vai(capitolo);
  if (!tattile()) $("#r-cerca", d).focus(); else host.focus();
}

// «La prima partita in 8 idee»: una idea per volta
function apriIdee() {
  const idee = REGOLE ? REGOLE.idee : [];
  if (!idee.length) return;
  let k = 0;
  const d = finestra(`<div id="idea"></div>`, { classe: "idee", quandoChiude: () => preferisci("idee_viste", true) });
  const disegna = () => {
    const [t, i, x] = idee[k];
    $("#idea", d).innerHTML = `<div class="idea-fig">${ico(i)}</div><p class="passo">${k + 1} di ${idee.length}</p><h2>${esc(t)}</h2><p class="idea-testo">${mdish(x)}</p>
      <div class="bottoni">${k < idee.length - 1 ? '<button class="link" data-chiudi>Salta</button>' : ""}${k ? '<button class="btn" id="i-ind">Indietro</button>' : ""}<button class="btn pieno" id="i-av">${k === idee.length - 1 ? "Giochiamo" : "Avanti"}</button></div>`;
    if (k) $("#i-ind", d).onclick = () => (k--, disegna());
    $("#i-av", d).onclick = () => (k < idee.length - 1 ? (k++, disegna()) : d.close());
    $("#i-av", d).focus({ preventScroll: true });
  };
  disegna();
}

// termini del glossario dentro un testo dell'app: si toccano e aprono la definizione
function conGlossario(testo) {
  if (!REGOLE) return mdish(testo);
  const voci = Object.keys(REGOLE.glossario).sort((a, b) => b.length - a.length);
  const rx = new RegExp(`(?<![\\p{L}])(${voci.join("|")})(?![\\p{L}])`, "gu");
  const visti = new Set();
  return mdish(testo).replace(rx, (m) => (visti.has(m) ? m : (visti.add(m), `<button class="voce" data-voce="${m}">${m}</button>`)));
}
function apriVoce(el) {
  const v = el.dataset.voce, giu = $("#definizione");
  if (giu) giu.remove();
  const d = nodo(`<div id="definizione"><b>${esc(v)}</b><p>${REGOLE.glossario[v]}</p><button class="link" data-regola="${esc(v)}">Leggi nelle regole</button></div>`);
  document.body.append(d);
  const r = R(el);
  d.style.left = Math.max(8, Math.min(innerWidth - d.offsetWidth - 8, r.left)) + "px";
  d.style.top = (r.top - d.offsetHeight - 8 < 8 ? r.bottom + 8 : r.top - d.offsetHeight - 8) + "px";
}
addEventListener("click", (e) => {
  const v = e.target.closest("[data-voce]"), l = e.target.closest("[data-regola]"), c = e.target.closest("[data-capitolo]");
  if (v) return apriVoce(v);
  const giu = $("#definizione");
  if (giu && (l || !e.target.closest("#definizione"))) giu.remove();
  if (l) apriRegole(null, l.dataset.regola);
  if (c) apriRegole(c.dataset.capitolo);
});
