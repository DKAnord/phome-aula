// PHome Aula – sidepanelet. Læser kun sensor.phome_aula; følger Home Assistants tema.
const E = "sensor.phome_aula";
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const iso = (d) => d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
const plusDage = (d, n) => { const x = new Date(d); x.setDate(x.getDate() + n); return x; };
const DAGE = ["søn", "man", "tirs", "ons", "tors", "fre", "lør"];
const KL = (v) => (v ? String(v).slice(0, 5).replace(":", ".") : "");
const kortDato = (s) => { const x = new Date(s + "T00:00:00"); return isNaN(x) ? s : DAGE[x.getDay()] + " " + x.getDate() + "/" + (x.getMonth() + 1); };
const min = (v) => { if (!v) return null; const p = String(v).split(":"); return +p[0] * 60 + +p[1]; };

// Ting at pakke: AI'ens "medbring" + faste ord i aftalens navn
const ORD = [[/svøm/i, "svømmetøj og håndklæde"], [/gymnast|idræt|sport/i, "idrætstøj"], [/tur|udflugt|skov/i, "tøj efter vejret"], [/madpakke/i, "madpakke"]];
function pak(aftaler, dato) {
  const r = [];
  for (const e of aftaler.filter((x) => x.dato === dato)) {
    if (e.medbring) r.push(e.medbring);
    for (const [re, ting] of ORD) {
      const f = ting.split(" ")[0].toLowerCase();
      if (re.test(e.navn) && !r.some((x) => x.toLowerCase().includes(f))) r.push(ting);
    }
  }
  return r;
}

function uge(aftaler, nu) {
  return Array.from({ length: 7 }, (_, i) => {
    const d = plusDage(nu, i);
    return { i, dag: d.getDate(), navn: i === 0 ? "I dag" : i === 1 ? "I morgen" : DAGE[d.getDay()], aftaler: aftaler.filter((e) => e.dato === iso(d)) };
  });
}

// Barnets dag: tekst + tidslinje 06–17
function lige_nu(b, nu) {
  const nm = nu.getHours() * 60 + nu.getMinutes();
  const ind = min(b.ind), ud = min(b.ud);
  const gaaet = b.status === "Gået", til = !gaaet && ind !== null;
  let tekst, under, slags;
  if (["unavailable", "unknown"].includes(b.status)) [tekst, under, slags] = ["Ukendt lige nu", "Aula svarer ikke", "mut"];
  else if (gaaet) [tekst, under, slags] = ["Gået kl. " + KL(b.ud), "Der " + KL(b.ind) + " – " + KL(b.ud), "mut"];
  else if (til) [tekst, under, slags] = ["Er der nu", "Mødt kl. " + KL(b.ind), "ok"];
  else [tekst, under, slags] = [b.status || "Ukendt", b.institution, "warn"];
  const pc = (m) => Math.max(0, Math.min(100, ((m - 360) / (1020 - 360)) * 100));
  const fra = ind !== null ? pc(ind) : 0, til_ = ind !== null ? pc(gaaet && ud !== null ? ud : nm) : 0;
  return { tekst, under, slags, fra, bredde: Math.max(0, til_ - fra), nu: pc(nm) };
}

// Planlagt komme/gå for et barn en dag: "08.00–16.25", "Ferie" eller ""
function planlagt(tider, fornavn, dato) {
  const d = ((tider || {})[fornavn] || []).find((x) => x.dato === dato);
  if (!d) return "";
  if (d.ferie) return "Ferie";
  return d.ind || d.ud ? KL(d.ind) + "–" + KL(d.ud) : "";
}

// Lukkedag på en dato (navn) – ellers ""
function lukketPaa(lukket, dato) {
  const l = (lukket || []).find((x) => x.fra <= dato && dato <= x.til);
  return l ? l.titel : "";
}

function opslagTid(t, nu) {
  const x = new Date(t), i0 = new Date(nu); i0.setHours(0, 0, 0, 0);
  const n = Math.round((new Date(x.getFullYear(), x.getMonth(), x.getDate()) - i0) / 864e5);
  const kl = String(x.getHours()).padStart(2, "0") + "." + String(x.getMinutes()).padStart(2, "0");
  return n === 0 ? "I dag " + kl : n === -1 ? "I går " + kl : DAGE[x.getDay()] + " " + x.getDate() + "/" + (x.getMonth() + 1);
}

const CSS = `
:host{display:block;min-height:100vh;background:var(--primary-background-color);color:var(--primary-text-color);font-family:var(--ha-font-family-body,Roboto,sans-serif)}
.side{max-width:880px;margin:0 auto;padding:16px 16px 40px}
header{display:flex;align-items:center;gap:8px;margin-bottom:12px}
header h1{font-size:24px;margin:0;font-weight:700}
.dato{color:var(--secondary-text-color);font-size:13px}
.kort{background:var(--card-background-color,var(--ha-card-background));border-radius:var(--ha-card-border-radius,16px);padding:14px 16px;margin:0 0 12px;
  box-shadow:var(--ha-card-box-shadow,none);border:1px solid var(--divider-color);animation:ind .4s ease backwards}
@keyframes ind{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
.lille{font-size:11px;letter-spacing:1.4px;text-transform:uppercase;color:var(--secondary-text-color);margin-bottom:6px}
.stor{font-size:24px;font-weight:800;line-height:1.15}
.ok{color:var(--success-color,#2e9d6a)}.warn{color:var(--warning-color,#e0a020)}.mut{color:var(--secondary-text-color)}
.linje{position:relative;height:8px;border-radius:5px;background:var(--divider-color);margin-top:10px}
.linje i{position:absolute;top:0;bottom:0;border-radius:5px;background:var(--primary-color)}
.linje b{position:absolute;top:-3px;width:2px;height:14px;background:var(--warning-color,#e0a020)}
.akse{display:flex;justify-content:space-between;font-size:10.5px;color:var(--secondary-text-color);margin-top:3px}
.skygge{background:var(--warning-color,#e0a020);color:#000;border-radius:12px;padding:8px 12px;margin-bottom:12px;font-size:13px}
.uge{display:grid;grid-template-columns:repeat(auto-fit,minmax(96px,1fr));gap:8px}
.dag{border-radius:12px;padding:8px;border:1px solid var(--divider-color)}
.dag.i0{border-color:var(--primary-color);box-shadow:0 0 0 1px var(--primary-color) inset}
.dag .n{font-size:22px;font-weight:800}
.dag .a{font-size:12px;margin-top:4px;line-height:1.25}.dag .a.m{color:var(--warning-color,#e0a020)}
.op{padding:10px 0;border-top:1px solid var(--divider-color)}.op:first-of-type{border-top:none}
.chip{font-size:10.5px;font-weight:700;padding:2px 8px;border-radius:9px;border:1px solid currentColor;white-space:nowrap}
.raek{display:flex;justify-content:space-between;gap:8px;align-items:center}
.husk{margin-top:10px;padding:8px 12px;border-radius:12px;border:1px solid var(--warning-color,#e0a020);font-size:13.5px}
button{background:var(--primary-color);color:var(--text-primary-color,#fff);border:none;border-radius:10px;padding:8px 14px;font:inherit;cursor:pointer}
button:disabled{opacity:.5}
a{color:var(--primary-color)}
p{margin:4px 0;line-height:1.45}
`;

class PHomeAulaPanel extends (typeof HTMLElement !== "undefined" ? HTMLElement : class {}) {
  set hass(h) {
    const s = h.states[E];
    const noegle = s ? s.last_updated : "x";
    this._hass = h;
    if (noegle === this._noegle) return;
    this._noegle = noegle;
    this.tegn();
  }
  set narrow(_) {}
  set panel(_) {}

  async resume() {
    const k = this.shadowRoot.querySelector("#resume");
    k.disabled = true; k.textContent = "Laver resumé …";
    try { await this._hass.callService("phome_aula", "dagens_resume", { proev: false }); }
    catch (e) { k.textContent = "Fejl: " + (e.message || e); return; }
    k.textContent = "Sendt";
  }

  tegn() {
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    const s = this._hass.states[E];
    if (!s) { this.shadowRoot.innerHTML = `<style>${CSS}</style><div class="side"><div class="kort">PHome Aula starter …</div></div>`; return; }
    const a = s.attributes, ind = a.indstillinger || {}, nu = new Date(), i_dag = iso(nu), i_morgen = iso(plusDage(nu, 1));
    const har = (f) => (ind.funktioner || []).includes(f);
    const aftaler = a.aftaler || [];
    const dato = nu.toLocaleDateString("da-DK", { weekday: "long", day: "numeric", month: "long" });
    let h = `<style>${CSS}</style><div class="side"><header><h1>Aula</h1><span class="dato">${esc(dato)}</span></header>`;
    if (ind.skygge) h += `<div class="skygge">Skyggetilstand: PHome Aula viser alt, men sender ingen beskeder og skriver intet i kalenderen. Slå den fra under Indstillinger → PHome Aula.</div>`;

    for (const b of har("fremmoede") ? a.boern || [] : []) {
      if (b.status === "n/a") continue;  // institutionen bruger ikke komme/gå (typisk skolebørn)
      const l = lige_nu(b, nu);
      h += `<div class="kort"><div class="lille">${esc(b.fornavn)} lige nu · ${esc(b.institution)}${b.gruppe ? " · " + esc(b.gruppe) : ""}</div>
        <div class="stor">${esc(l.tekst)}</div><div class="${l.slags}">${esc(l.under)}${planlagt(a.tider, b.fornavn, i_dag) && b.status !== "Gået"
          ? " · planlagt " + esc(planlagt(a.tider, b.fornavn, i_dag)) : ""}${lukketPaa(a.lukket, i_dag) ? " · lukket i dag" : ""}</div>
        <div class="linje"><i style="left:${l.fra}%;width:${l.bredde}%"></i><b style="left:${l.nu}%"></b></div>
        <div class="akse"><span>06</span><span>09</span><span>12</span><span>15</span><span>17</span></div></div>`;
    }

    if (har("resume") && (ind.resume || (a.resume && a.resume.tekst))) {
      const r = a.resume || {};
      const frisk = r.dato === i_dag;
      h += `<div class="kort"><div class="raek"><div class="lille">Dagens resumé</div><div class="lille">${r.tekst ? (frisk ? "I dag" : "Seneste " + esc(r.dato || "")) : "Venter"}</div></div>`;
      h += r.tekst
        ? `<p style="font-size:16px">${esc(r.tekst)}</p>${r.husk ? `<div class="husk"><b>Husk:</b> ${esc(r.husk)}</div>` : ""}<p class="mut" style="font-size:12px">${esc(r.tilstede || "")}${r.opslag ? ` · ${r.opslag} opslag` : ""}${+r.billeder ? ` · ${r.billeder} billeder` : ""}</p>`
        : `<p class="mut">Resuméet sendes fra ca. kl. ${esc(KL(ind.resume_tid))}, når dagens opslag er lagt op.</p>`;
      if (ind.ai) h += `<button id="resume">Lav resumé nu</button>`;
      h += `</div>`;
    } else if (!ind.ai) {
      h += `<div class="kort mut">Vælg en AI under Indstillinger → PHome Aula for at få beskeder læst, aftaler i kalenderen og et dagsresumé.</div>`;
    }

    const p0 = pak(aftaler, i_dag), p1 = pak(aftaler, i_morgen);
    h += `<div class="kort"><div class="lille">Pak tasken</div>${p0.length || p1.length
      ? (p0.length ? `<p><b class="warn">I dag:</b> ${esc(p0.join(", "))}</p>` : "") + (p1.length ? `<p><b class="warn">I morgen:</b> ${esc(p1.join(", "))}</p>` : "")
      : `<p>Intet at pakke i dag eller i morgen</p>`}</div>`;

    if (a.besked) h += `<div class="kort"><div class="lille warn">Ulæst besked i Aula</div><div style="font-size:16px;font-weight:700">${esc(a.besked.emne || "Besked")}</div>
      <div class="mut" style="font-size:12.5px">${esc(a.besked.afsender)}</div><p>${esc(a.besked.tekst)}</p></div>`;
    const sn = a.seneste || {};
    if (sn.resume && (nu - new Date(sn.tid)) < 3 * 864e5) h += `<div class="kort"><div class="lille">Seneste vigtige besked · ${esc(opslagTid(sn.tid, nu))}</div>
      <div style="font-weight:700">${esc(sn.emne || "")}</div><div class="mut" style="font-size:12.5px">${esc(sn.afsender)}</div><p>${esc(sn.resume)}</p></div>`;

    const flere = (a.boern || []).length > 1;
    h += `<div class="kort"><div class="lille">Ugen${ind.kalender ? "" : " · fra Aula"}</div><div class="uge">${uge(aftaler, nu).map((d) => {
      const dato = iso(plusDage(nu, d.i)), luk = lukketPaa(a.lukket, dato);
      const tid = (a.boern || []).map((b) => [b.fornavn, planlagt(a.tider, b.fornavn, dato)]).filter((x) => x[1]);
      return `<div class="dag ${d.i === 0 ? "i0" : ""}">
      <div class="lille" style="margin:0">${esc(d.navn)}</div><div class="n">${d.dag}</div>${luk ? `<div class="a warn">Lukket: ${esc(luk)}</div>` : ""}${tid.map((x) =>
        `<div class="a mut">${flere ? esc(x[0]) + " " : ""}${esc(x[1])}</div>`).join("")}${d.aftaler.length
        ? d.aftaler.slice(0, 3).map((e) => `<div class="a ${e.medbring ? "m" : ""}">${e.tid === "Hele dagen" ? "" : esc(e.tid) + " "}${esc(e.navn)}</div>`).join("")
        : luk || tid.length ? "" : `<div class="a mut">frit</div>`}</div>`; }).join("")}</div></div>`;

    const fe = a.ferie || [], lu = a.lukket || [];
    if (fe.length || lu.length) h += `<div class="kort"><div class="lille">Ferie og lukkedage</div>${fe.map((f) => `<div class="op">
      <div class="raek"><b>${esc(f.titel)}</b><span class="chip ${f.mangler ? "warn" : "ok"}">${f.mangler ? "Mangler svar" : "Besvaret"}</span></div>
      <div class="mut" style="font-size:12.5px">${flere ? esc(f.barn) + " · " : ""}${esc(kortDato(f.fra))}${f.til !== f.fra ? " – " + esc(kortDato(f.til)) : ""}${f.mangler && f.frist
        ? ` · svar senest ${esc(kortDato(f.frist))} i Aula (Komme/gå)` : ""}</div>${f.note ? `<details><summary class="mut" style="font-size:12px">Besked fra institutionen</summary><p style="font-size:13px">${esc(f.note)}</p></details>` : ""}</div>`).join("")}${lu.map((l) =>
      `<div class="op raek"><b>${esc(l.titel)}</b><span class="mut">${esc(kortDato(l.fra))}${l.til !== l.fra ? " – " + esc(kortDato(l.til)) : ""} · lukket</span></div>`).join("")}</div>`;

    for (const [navn, sk] of Object.entries(a.skole || {})) {
      h += `<div class="kort"><div class="lille">Skole · ${esc(navn)}</div>${sk.skolemad ? `<p><b>Skolemad i dag:</b> ${esc(sk.skolemad)}</p>` : ""}${(sk.opgaver || []).length
        ? `<p><b>Lektier og opgaver</b></p>` + sk.opgaver.map((o) => `<div class="op raek"><span>${esc(o.titel)}${o.fag ? ` <span class="mut">· ${esc(o.fag)}</span>` : ""}</span><span class="mut">${esc(o.dato ? kortDato(o.dato) : "")}</span></div>`).join("") : ""}${sk.huskeliste
        ? `<div class="husk"><b>Huskeliste:</b> ${esc(sk.huskeliste)}</div>` : ""}${sk.ugeplan
        ? `<details style="margin-top:8px"><summary><b>Ugeplan</b></summary><p style="font-size:13px;white-space:pre-line">${esc(sk.ugeplan)}</p></details>` : ""}${sk.ugeplan_naeste
        ? `<details><summary><b>Næste uges plan</b></summary><p style="font-size:13px;white-space:pre-line">${esc(sk.ugeplan_naeste)}</p></details>` : ""}</div>`;
    }
    if (a.uge && a.uge.tekst) h += `<div class="kort"><div class="lille">Ugens overblik · ${esc(kortDato(a.uge.dato))}</div><p>${esc(a.uge.tekst)}</p>${a.uge.husk ? `<div class="husk"><b>Husk:</b> ${esc(a.uge.husk)}</div>` : ""}</div>`;

    const op = !har("opslag") ? [] : (a.opslag || []).filter((e) => new Date(e.tid) >= plusDage(new Date(i_dag + "T00:00:00"), -1)).slice(0, 4);
    const CHIP = { gruppe: ["Gruppen", "ok"], institution: ["Hele institutionen", ""], andet: ["Kommunen/andet", "mut"] };
    if (har("opslag")) h += `<div class="kort"><div class="lille">Seneste opslag</div>${op.length ? op.map((e) => { const c = CHIP[e.slags] || CHIP.andet; return `<div class="op">
      <div class="raek"><b>${esc(e.titel)}</b><span class="chip ${c[1]}">${esc(e.slags === "gruppe" ? e.gruppe || c[0] : c[0])}</span></div>
      <div class="mut" style="font-size:11.5px">${esc(opslagTid(e.tid, nu))} · ${esc(e.afsender)}${e.billeder ? ` · ${e.billeder} billeder` : ""}</div><p style="font-size:13px">${esc(e.tekst)}</p></div>`; }).join("")
      : `<p class="mut">Ingen nye opslag i dag eller i går.</p>`}</div>`;

    if ((a.samtaler || []).length) h += `<div class="kort"><div class="lille">Samtaler og møder</div>${a.samtaler.map((e) => `<div class="op raek"><b>${esc(e.navn)}</b><span class="mut">${esc(kortDato(e.dato))} ${e.tid === "Hele dagen" ? "" : "kl. " + esc(e.tid)}</span></div>`).join("")}</div>`;

    h += `<p><a href="https://www.aula.dk" target="_blank" rel="noopener">Åbn Aula</a>${ind.kalender ? ` · <a href="/calendar">Kalender</a>` : ""}</p>`;
    if (ind.ai_fejl) h += `<p class="mut" style="font-size:12px">Sidste AI-fejl: ${esc(ind.ai_fejl)}</p>`;
    h += `</div>`;
    this.shadowRoot.innerHTML = h;
    const k = this.shadowRoot.querySelector("#resume");
    if (k) k.addEventListener("click", () => this.resume());
  }
}

if (typeof customElements !== "undefined" && !customElements.get("phome-aula-panel")) customElements.define("phome-aula-panel", PHomeAulaPanel);
globalThis.PHomeAula = { pak, uge, lige_nu, opslagTid, esc, planlagt, lukketPaa };
