"use strict";
// Lingua del client. Il server e i dati parlano italiano; in inglese il client traduce quello che mostra:
// - carte e Leader da `lingua/en_carte.json` (per ID; vale solo se il testo italiano è ancora quello tradotto),
// - regole, idee e lezioni da `regole_en.json` (generato da tools/manuale/build.py come regole.json),
// - ogni altra scritta da `lingua/en.json`: frasi esatte e modelli ("Mancano {#1} carte") le cui parti
//   si traducono a loro volta; una frase composta senza modello si traduce a pezzi (" · ", ". ", ": "...).
// Un testo senza traduzione resta in italiano: `tools/lingua/controlla.py` dice quali mancano.

const LINGUE = { it: "Italiano", en: "English" };
const LINGUA = (() => {
  const u = new URLSearchParams(location.search).get("lingua");
  if (u && LINGUE[u]) { try { const p = JSON.parse(localStorage.getItem("cic_pref")) || {}; p.lingua = u; localStorage.setItem("cic_pref", JSON.stringify(p)); } catch { /* niente memoria */ } return u; }
  try { const p = JSON.parse(localStorage.getItem("cic_pref")) || {}; if (LINGUE[p.lingua]) return p.lingua; } catch { /* niente memoria */ }
  return /^it\b/i.test(navigator.language || "it") ? "it" : "en";
})();
document.documentElement.lang = LINGUA;
const INGLESE = LINGUA === "en";

const TR = { esatte: new Map(), modelli: [], nomi: new Map(), pezzi: new Map(), memo: new Map(), fatte: new Set(), rxNomi: null };

function cambiaLingua(l) {
  if (!LINGUE[l] || l === LINGUA) return;
  preferisci("lingua", l);
  const u = new URL(location.href); u.searchParams.delete("lingua");
  history.replaceState(null, "", u.href);
  location.reload();
}

// ------------------------------------------------------------------ caricamento
async function caricaLingua() {
  if (!INGLESE) return;
  const [ui, carte] = await Promise.all([call("/lingua/en.json"), call("/lingua/en_carte.json")]);
  const modelli = [];
  for (const [k, v] of Object.entries(ui.frasi)) {
    if (!/\{#?\d\}/.test(k)) { TR.esatte.set(k, v); continue; }
    // "{1}" = un pezzo qualsiasi, "{#1}" = un numero; il pezzo letterale più lungo si prova per primo
    const rx = k.split(/(\{#?\d\})/).map((x) => (/^\{#?\d\}$/.test(x) ? (x[1] === "#" ? "([\\d.,+−-]+)" : "(.+?)") : x.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"))).join("");
    const ordine = k.split(/(\{#?\d\})/).filter((x) => /^\{#?\d\}$/.test(x)).map((x) => +x.replace(/\D/g, ""));
    modelli.push([new RegExp(`^${rx}$`, "su"), v, ordine, k.replace(/\{#?\d\}/g, "").length]);
  }
  TR.modelli = modelli.sort((a, b) => b[3] - a[3]);
  TR.carte = carte;
}

// le carte del catalogo prendono nome e testo inglesi; i nomi italiani restano noti per le frasi del server
function traduciCatalogo(cat) {
  if (!INGLESE || !TR.carte) return;
  const C = TR.carte.carte || {}, L = TR.carte.leader || {};
  for (const c of cat.carte) {
    const t = C[c.id];
    if (!t) continue;
    TR.nomi.set(c.nome, t.nome);
    if (t.it === c.testo) { registraPezzi(c.testo, t.testo); c.testo = t.testo; }
    c.nome = t.nome;
  }
  for (const l of cat.leader) {
    const t = L[l.id];
    if (!t) continue;
    const breve = l.nome.split(",")[0];
    TR.nomi.set(l.nome, t.nome); TR.nomi.set(breve, t.nome.split(",")[0]);
    for (const lato of ["base", "risvegliato"]) {
      if (JSON.stringify(t[lato + "_it"]) === JSON.stringify(l[lato])) {
        l[lato].forEach((x, i) => registraPezzi(x, t[lato][i]));
        l[lato] = t[lato].slice();
      }
    }
    l.nome = t.nome;
  }
  const nomi = [...TR.nomi.keys()].filter((n) => n.length > 2).sort((a, b) => b.length - a.length);
  TR.rxNomi = nomi.length ? new RegExp(`(?<![\\p{L}])(${nomi.map((n) => n.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|")})(?![\\p{L}])`, "gu") : null;
  TR.memo.clear();
}

// I pezzi di un testo di carta che il server ripete nelle sue frasi (Fianco, Cenere, Risonanza, Spezza, voci "•"):
// il testo inglese ha le stesse intestazioni **…:** e le stesse voci, così ogni pezzo italiano trova il suo.
const INTESTA = /\*\*[^*]+:\*\*/g;
function sezioni(t) {
  const out = [], pezzi = String(t).split(INTESTA).map((x) => x.trim());
  for (const p of pezzi) {
    out.push(p);
    const voci = p.split("•").map((x) => x.trim());
    if (voci.length > 1) out.push(...voci);
  }
  return out;
}
const normale = (s) => String(s).replace(/\s*\*\([^)]*\)\*/g, "").replace(/\s*Più copie non si sommano\.|\s*Multiple copies don't stack\./g, "").replace(/\*/g, "")
  .replace(/[.\s]+$/, "").replace(/\s+/g, " ").trim().toLowerCase();
const senzaQuando = (s, en) => s.replace(en ? /^(when you play an? [^,]*|after a fight in which you play an? [^,]*), /i : /^(quando giochi|dopo uno scontro in cui giochi) un[^,]*, /i, "");
function registraPezzi(it, en) {
  const metti = (x, y) => {
    if (!x || !y) return;
    TR.pezzi.set(normale(x), y);
    const corto = senzaQuando(normale(x), false);
    if (corto !== normale(x)) TR.pezzi.set(corto, senzaQuando(y.replace(/\s*\*\([^)]*\)\*/g, ""), true));
  };
  metti(it, en);
  const a = sezioni(it), b = sezioni(en);
  if (a.length !== b.length) return;
  a.forEach((x, i) => {
    metti(x, b[i]);
    // e ogni frase, quando le frasi sono tante quante nell'inglese
    const fa = x.split(/(?<=\.)\s+(?=[A-Z])/), fb = (b[i] || "").split(/(?<=\.)\s+(?=[A-Z])/);
    if (fa.length > 1 && fa.length === fb.length) fa.forEach((f, j) => metti(f, fb[j]));
  });
}
// il pezzo inglese con la stessa forma di quello italiano: maiuscola, punto finale, spiegazioni e asterischi
function forma(en, it) {
  let s = en;
  if (!/\*\(/.test(it)) s = s.replace(/\s*\*\([^)]*\)\*/g, "");
  if (!/\*/.test(it)) s = s.replace(/\*/g, "");
  if (!/\.\s*$/.test(it)) s = s.replace(/\.\s*$/, "");
  const p = it.trim()[0];
  if (p && p !== p.toUpperCase()) s = s[0].toLowerCase() + s.slice(1);
  else if (p && p !== p.toLowerCase()) s = s[0].toUpperCase() + s.slice(1);
  return s;
}

// ------------------------------------------------------------------ traduzione di una scritta
function tr(s) {
  if (!INGLESE || s == null) return s;
  s = String(s);
  const t = s.trim();
  if (!t || !/\p{L}/u.test(t) || TR.fatte.has(t)) return s;     // già tradotta: non si ritraduce
  let out = TR.memo.get(t);
  if (out === undefined) {
    out = traduci(t, 0);
    if (TR.memo.size > 20000) { TR.memo.clear(); TR.fatte.clear(); }
    TR.memo.set(t, out);
    TR.fatte.add(out);
  }
  return out === t ? s : s.slice(0, s.indexOf(t[0])) + out + s.slice(s.lastIndexOf(t[t.length - 1]) + 1);
}
const trTesto = (t) => (INGLESE && t ? tr(t) : t);

const SEPARATORI = [" · ", " → ", ". ", "? ", "! ", "; ", ": ", ", "];
const SEPARA = /(^|\s)[·→](\s|$)|[?!;:,](\s|$)|\. /;
function traduci(t, prof) {
  if (prof > 8) return t;
  if (TR.esatte.has(t)) return TR.esatte.get(t);
  if (TR.esatte.has(t + ".")) return TR.esatte.get(t + ".").replace(/\.$/, "");          // pezzo di una frase spezzata al punto
  if (/[^.]\.$/.test(t) && TR.esatte.has(t.slice(0, -1))) return TR.esatte.get(t.slice(0, -1)) + ".";
  if (TR.nomi.has(t)) return TR.nomi.get(t);
  if (/[^:]:$/.test(t)) { const a = traduci(t.slice(0, -1), prof + 1); if (a !== t.slice(0, -1)) return a + ":"; }   // "Titolo:"
  const uid = t.match(/^(.+?)(#\d+)$/);
  if (uid && TR.nomi.has(uid[1])) return TR.nomi.get(uid[1]) + uid[2];
  const pz = TR.pezzi.get(normale(t));
  if (pz) return forma(pz, t);
  const punto = t.indexOf(" · ");
  if (punto > 0) return traduci(t.slice(0, punto), prof + 1) + " · " + traduci(t.slice(punto + 3), prof + 1);
  // "Gioca X → bersaglio: <testo di carta>": il testo dopo un ": " può essere un pezzo di carta intero
  for (let k = t.indexOf(": "); k > 0; k = t.indexOf(": ", k + 2)) {
    const coda = t.slice(k + 2), pc = TR.pezzi.get(normale(coda));
    if (pc) return traduci(t.slice(0, k), prof + 1) + ": " + forma(pc, coda);
  }
  // i nomi di carte e Leader diventano pezzi interi, così un modello non li spezza ("Il Palombaro di Bronzo di Maera");
  // un modello i cui pezzi contengono separatori (" · ", "; ", ", "...) viene dopo la traduzione a pezzi
  const nomi = [], t2 = TR.rxNomi ? t.replace(TR.rxNomi, (n) => `\u0001${nomi.push(n) - 1}\u0002`) : t;
  const rimetti = (x) => (x === undefined ? x : x.replace(/\u0001(\d+)\u0002/g, (_, i) => nomi[+i]));
  const sporchi = [];
  for (const [rx, via, ordine] of TR.modelli) {
    const m = t2.match(rx);
    if (!m) continue;
    const pezzi = [m[0], ...m.slice(1).map(rimetti)];
    if (m.slice(1).some((x) => SEPARA.test(x))) { sporchi.push([via, pezzi, ordine]); continue; }
    return riempi(via, pezzi, ordine, prof);
  }
  // "frase (spiegazione)": dentro e fuori dalla parentesi si traducono da soli
  const par = t.match(/^(.*\S) \(([^()]+)\)$/);
  if (par) {
    const a = traduci(par[1], prof + 1), b = traduci(par[2], prof + 1);
    if (a !== par[1] || b !== par[2]) return `${a} (${b})`;
  }
  // frasi composte dal server: si traducono a pezzi
  for (const sep of SEPARATORI) {
    const k = t.indexOf(sep);
    if (k > 0) {
      const a = traduci(t.slice(0, k), prof + 1), b = traduci(t.slice(k + sep.length), prof + 1);
      if (a !== t.slice(0, k) || b !== t.slice(k + sep.length)) return a + sep + b;
    }
  }
  if (sporchi.length) return riempi(...sporchi[0], prof);
  return TR.rxNomi ? t.replace(TR.rxNomi, (n) => TR.nomi.get(n) || n) : t;
}
// nella traduzione: "{1}" = il pezzo tradotto, "{=1}" = il pezzo com'è, "{s:1}" = "s" se il pezzo 1 non è 1
function riempi(via, m, ordine, prof) {
  const g = (n) => m[ordine.indexOf(+n) + 1] ?? "";
  return via.replace(/\{(\w+):(\d)\}/g, (_, suf, n) => (g(n).trim() === "1" ? "" : suf))
    .replace(/\{=(\d)\}/g, (_, n) => g(n))
    .replace(/\{#?(\d)\}/g, (_, n) => (/^[\d\s+\-−≤≥#./,]*$/.test(g(n)) ? g(n) : traduci(g(n), prof + 1)));
}

// ------------------------------------------------------------------ la pagina
const ATTR = ["title", "aria-label", "placeholder", "alt"];
function traduciAttr(el) {
  for (const a of ATTR) if (el.hasAttribute(a)) { const v = el.getAttribute(a), w = tr(v); if (w !== v) el.setAttribute(a, w); }
  if (el.tagName === "INPUT" && /^(button|submit)$/.test(el.type) && el.value) el.value = tr(el.value);
}
const SALTA = new Set(["SCRIPT", "STYLE", "TEXTAREA", "symbol"]);
function traduciNodo(n) {
  if (n.nodeType === 3) {
    const p = n.parentNode;
    if (!p || SALTA.has(p.nodeName) || p.closest?.("[translate=no]")) return;
    const v = n.nodeValue, w = tr(v);
    if (w !== v) n.nodeValue = w;
    return;
  }
  if (n.nodeType !== 1 || SALTA.has(n.nodeName) || n.closest("[translate=no]")) return;
  (function giu(el) {
    traduciAttr(el);
    for (const c of el.childNodes) {
      if (c.nodeType === 3) { const v = c.nodeValue, w = tr(v); if (w !== v) c.nodeValue = w; }
      else if (c.nodeType === 1 && !SALTA.has(c.nodeName) && c.getAttribute("translate") !== "no") giu(c);
    }
  })(n);
}
function osservaPagina() {
  if (!INGLESE) return;
  traduciNodo(document.body);
  document.title = tr(document.title);
  new MutationObserver((ms) => {
    for (const m of ms) {
      if (m.type === "childList") m.addedNodes.forEach(traduciNodo);
      else if (m.type === "characterData") traduciNodo(m.target);
      else if (m.type === "attributes") { const v = m.target.getAttribute(m.attributeName), w = tr(v); if (w !== v) m.target.setAttribute(m.attributeName, w); }
    }
  }).observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTR });
  new MutationObserver(() => { const w = tr(document.title); if (w !== document.title) document.title = w; })
    .observe(document.querySelector("title"), { childList: true, characterData: true, subtree: true });
}
