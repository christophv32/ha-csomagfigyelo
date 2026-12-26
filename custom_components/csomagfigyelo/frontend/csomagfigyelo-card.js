/* Magyar csomagfigyelő – Lovelace card. Bundled with the integration, no resource setup needed. */
const PLATFORM = "csomagfigyelo";
const COURIER = {
  gls: ["GLS", "#ffd100", "#061ab1"], expressone: ["EX1", "#e6332a", "#fff"], foxpost: ["FOX", "#e2001a", "#fff"],
  mpl: ["MPL", "#00856f", "#fff"], dpd: ["DPD", "#dc0032", "#fff"], packeta: ["PKT", "#ba1b02", "#fff"],
  alza: ["ALZ", "#5a9e1f", "#fff"], gw: ["GW", "#f39200", "#1d1d1b"], ups: ["UPS", "#5b3a1e", "#ffb500"],
  temu: ["TEM", "#fb7701", "#fff"], eurodis: ["EUR", "#0a4f9e", "#fff"], sameday: ["SMD", "#d0112b", "#fff"],
  dhl: ["DHL", "#ffcc00", "#d40511"], fedex: ["FDX", "#4d148c", "#ff6200"], bhs: ["BHS", "#1f3a6e", "#fff"], cssprint: ["CSS", "#b3261e", "#fff"], hdt: ["HDT", "#37474f", "#fff"], kumi: ["KUM", "#2e7d5b", "#fff"], kifli: ["KIF", "#6da305", "#fff"], vinted: ["VIN", "#007782", "#fff"], allegro: ["ALG", "#ff5a00", "#fff"],
};
const STEP = { bejelentve: 1, uton: 2, ma_erkezik: 3, atveheto: 4, kezbesitve: 4,
  feladando: 0, feladva: 1, uton_ki: 2, atvetelre_var: 3, atvette: 4 };
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const mins = (t) => { const [h, m] = t.split(":").map(Number); return h * 60 + m; };
// Dashboards are often opened on http, where browsers have no clipboard API.
async function copy(text, root) {
  try { await navigator.clipboard.writeText(text); return true; } catch { /* the old way below */ }
  const area = document.createElement("textarea");
  area.value = text; area.readOnly = true; area.style.cssText = "position:fixed;top:0;opacity:0;font-size:16px";
  root.append(area); area.select(); area.setSelectionRange(0, text.length);
  try { return document.execCommand("copy"); } catch { return false; } finally { area.remove(); }
}
const DAYS = ["vasárnap", "hétfő", "kedd", "szerda", "csütörtök", "péntek", "szombat"];

class CsomagfigyeloCard extends HTMLElement {
  static getStubConfig() { return {}; }

  // "in": what I am waiting for (with my own parcels below), "out": only what I have sent
  static get kind() { return "in"; }

  static getConfigForm() {
    const main = this.kind === "in";
    // the names of the watched mailboxes are only known to Home Assistant
    const states = document.querySelector("home-assistant")?.hass?.states || {};
    const boxes = Object.values(states).find((s) => s.attributes.postafiokok && s.attributes.csomagok)?.attributes.postafiokok || [];
    const labels = { sent: "Az általam feladott csomagok is", title: "Cím", timeline: "Idővonal a mai csomagokról", hide_empty: "Elrejtés, ha nincs csomag", mailboxes: "Csak ezek a postafiókok (üresen mind)",
      max: "Legfeljebb ennyi csomag", design: "Megjelenés" };
    return {
      schema: [
        { name: "title", selector: { text: {} } },
        { name: "design", selector: { select: { mode: "dropdown", options: [
          { value: "szines", label: "Színes" }, { value: "tema", label: "A felület témája szerint" }] } } },
        ...(boxes.length > 1 ? [{ name: "mailboxes", selector: { select: { multiple: true, mode: "list", options: boxes } } }] : []),
        ...(main ? [{ name: "sent", default: true, selector: { boolean: {} } }] : []),
        { type: "grid", name: "", schema: [
          ...(main ? [{ name: "timeline", default: true, selector: { boolean: {} } }] : []),
          { name: "hide_empty", selector: { boolean: {} } }] },
        { name: "max", selector: { number: { min: 1, max: 20, mode: "box" } } },
      ],
      computeLabel: (s) => labels[s.name],
    };
  }

  setConfig(config) { this._config = { title: this.constructor.kind === "in" ? "Csomagjaim" : "Feladott csomagjaim", sent: true, timeline: true, max: 10, design: "szines", ...config }; this._key = ""; if (this._hass) this.hass = this._hass; }
  getCardSize() { return 5; }
  connectedCallback() { this._timer = setInterval(() => { this._key = ""; if (this._hass) this.hass = this._hass; }, 60000); }
  disconnectedCallback() { clearInterval(this._timer); }

  // the dashboard editor: an empty card has to stay visible there
  set preview(value) { this._preview = value; this._key = ""; if (this._hass) this.hass = this._hass; }

  set hass(hass) {
    this._hass = hass;
    const find = (k) => hass.states[Object.values(hass.entities || {})
      .find((e) => e.platform === PLATFORM && e.translation_key === k)?.entity_id];
    const own = this._config.entity && hass.states[this._config.entity];
    const out = this.constructor.kind === "out";
    const state = own || find(out ? "sent" : "parcels"), sent = !out && this._config.sent ? find("sent") : undefined;
    const key = JSON.stringify([state?.entity_id, state?.last_updated, sent?.last_updated, this._config]);
    if (key === this._key) return;
    this._key = key;
    if (out) this._renderSent(state); else this._render(state, sent);
  }

  // the parcels of the chosen mailboxes; one with an unknown mailbox could be somebody's surprise
  _mine(state) {
    const items = state?.attributes.csomagok || [], only = [this._config.mailboxes || []].flat();
    return only.length ? items.filter((i) => (i.postafiokok || []).some((b) => only.includes(b))) : items;
  }

  _renderSent(state) {
    const items = this._mine(state);
    const count = (...s) => items.filter((i) => s.includes(i.allapot)).length;
    const post = count("feladando"), way = count("feladva", "uton"), wait = count("atvetelre_var");
    const head = !state ? "Nincs beállítva a Csomagfigyelő"
      : post ? (post > 1 ? `${post} csomagot kell feladnod` : "Egy csomagot kell feladnod")
      : way ? `${way} csomag úton a címzetthez`
      : wait ? (wait > 1 ? `${wait} csomag vár a címzettre` : "Egy csomag vár a címzettre")
      : items.length ? "Mindet átvették" : "Nincs úton feladott csomagod";
    const also = post && way ? `és ${way} már úton van` : "";
    this._draw(items, "ki", head, also, `<div class="road calm"><i class="van">${VAN}</i></div>`, this._list(items, (i) => this._rowSent(i)));
  }

  _list(items, row) {
    const n = this._config.max;
    return items.slice(0, n).map(row).join("") + (items.length > n ? `<div class="more">és még ${items.length - n}</div>` : "");
  }

  _render(state, sentState) {
    const items = this._mine(state), sent = this._mine(sentState);
    const today = items.filter((i) => i.allapot === "ma_erkezik");
    const pickup = items.filter((i) => i.allapot === "atveheto");
    const active = items.filter((i) => i.allapot !== "kezbesitve").length;
    const head = !state ? "Nincs beállítva a Csomagfigyelő"
      : today.length ? (today.length > 1 ? `Ma ${today.length} csomag érkezik` : "Ma csomag érkezik")
      : pickup.length ? (pickup.length > 1 ? `${pickup.length} csomag vár rád` : "Egy csomag vár rád")
      : active ? `${active} csomag úton` : "Most nem vársz csomagot";
    this._draw([...items, ...sent], "", head, today.map((i) => i.felado || i.futar).join(" · "),
      this._config.timeline && today.length ? this._timeline(today) : `<div class="road calm"><i class="van">${VAN}</i></div>`,
      this._list(items, (i) => this._row(i))
        + (sent.length ? `<div class="sec"><ha-icon icon="mdi:package-up"></ha-icon>Feladott csomagjaim</div>${this._list(sent, (i) => this._rowSent(i))}` : ""));
  }

  _draw(all, cls, head, sub, road, list) {
    const root = this.shadowRoot || this.attachShadow({ mode: "open" });
    const hide = Boolean(this._config.hide_empty && !all.length && !this._preview);
    if (hide !== this.hidden) {
      this.hidden = hide;
      this.style.display = hide ? "none" : "";
      this.dispatchEvent(new CustomEvent("card-visibility-changed", { bubbles: true, composed: true, detail: { value: !hide } }));
    }
    root.innerHTML = `<style>${CSS}</style><ha-card class="${esc(this._config.design)} ${cls}">
      <div class="hero"><div class="sky"></div>
        <div class="txt"><div class="t">${esc(this._config.title)}</div><div class="h">${head}</div>
          ${sub ? `<div class="s">${esc(sub)}</div>` : ""}</div>${road}</div>
      <div class="list">${list}</div></ha-card>`;
    root.querySelectorAll("[data-done]").forEach((b) => b.addEventListener("click", () => {
      b.disabled = true; this._hass.callService(PLATFORM, "atvettem", { id: b.dataset.done });
    }));
    root.querySelectorAll("[data-copy]").forEach((b) => b.addEventListener("click", async () => {
      if (!await copy(b.dataset.copy, root)) return;
      const icon = b.querySelector("ha-icon");
      icon.setAttribute("icon", "mdi:check"); b.classList.add("copied");
      setTimeout(() => { icon.setAttribute("icon", "mdi:content-copy"); b.classList.remove("copied"); }, 1500);
    }));
    root.querySelectorAll(".code").forEach((b) => b.addEventListener("click", () => b.classList.toggle("open")));
  }

  _timeline(today) {
    const now = new Date(); const n = now.getHours() * 60 + now.getMinutes();
    const win = today.filter((i) => i.ig);
    const from = Math.min(480, ...win.map((i) => mins(i.tol || i.ig) - 30)), to = Math.max(1200, ...win.map((i) => mins(i.ig) + 30));
    const x = (m) => Math.min(100, Math.max(0, (m - from) / (to - from) * 100));
    const lanes = win.map((i, k) => {
      const [, bg] = COURIER[i.futar_kod] || ["", "#888"]; const a = x(mins(i.tol || i.ig) - (i.tol ? 0 : 15)), b = x(mins(i.ig));
      return `<div class="win" style="left:${a}%;width:${Math.max(3, b - a)}%;bottom:${20 + k % 3 * 9}px;background:${bg}" title="${esc(i.futar)} ${esc(i.idoablak)}"></div>`;
    }).join("");
    const ticks = []; for (let h = Math.ceil(from / 60); h * 60 <= to; h++) if (h % 2 === 0) ticks.push(`<span style="left:${x(h * 60)}%">${h}</span>`);
    return `<div class="road"><div class="track">${lanes}<i class="van" style="left:${x(n)}%">${VAN}</i>${ticks.join("")}</div></div>`;
  }

  // not for the made-up id of a parcel whose number is not known
  _number(i) {
    if (i.id.startsWith(`${i.futar_kod}-`)) return "";
    return `<button class="num" data-copy="${esc(i.id)}" title="Csomagszám másolása"><span>${esc(i.id)}</span><ha-icon icon="mdi:content-copy"></ha-icon></button>`;
  }

  _row(i) {
    const [abbr, bg, fg] = COURIER[i.futar_kod] || [esc(i.futar.slice(0, 3).toUpperCase()), "#777", "#fff"];
    const step = STEP[i.allapot]; const done = i.allapot === "kezbesitve";
    let right = "", sub = [i.futar];
    if (i.allapot === "ma_erkezik") right = `<b>${esc(i.idoablak || "ma")}</b>${i.kesik ? '<em class="late">késik</em>' : this._left(i)}`;
    else if (i.allapot === "atveheto") right = `<b>Átvehető</b>${i.hatarido ? `<em>${this._until(i.hatarido)}</em>` : ""}`;
    else if (done) right = "<b>Megjött</b>";
    else right = `<b>${esc(i.allapot_szoveg)}</b>${i.nap ? `<em>várhatóan ${this._day(i.nap)}${i.idoablak ? ` ${esc(i.idoablak)}` : ""}</em>` : ""}`;
    if (i.hely) sub.push(i.hely);
    if (i.utanvet) sub.push(`utánvét ${i.utanvet.toLocaleString("hu-HU")} Ft`);
    return `<div class="row ${i.allapot}"><div class="logo" style="background:${bg};color:${fg}">${abbr}</div>
      <div class="mid"><div class="n">${esc(i.felado || i.futar)}</div><div class="d">${sub.map(esc).join(" · ")}</div>${this._number(i)}
      <div class="steps">${[1, 2, 3, 4].map((s) => `<i class="${s <= step ? "on" : ""}"></i>`).join("")}</div>
      ${i.kod ? `<button class="code"><ha-icon icon="mdi:lock-outline"></ha-icon><span class="hid">${i.allapot === "ma_erkezik" ? "Átvételi kód" : "Nyitókód"} mutatása</span><span class="val">${esc(i.kod)}</span></button>` : ""}</div>
      <div class="end"><div class="when">${right}</div><div class="act">
      ${i.kovetes ? `<a href="${esc(i.kovetes)}" target="_blank" rel="noreferrer" title="Nyomkövetés"><ha-icon icon="mdi:map-search-outline"></ha-icon></a>` : ""}
      ${done ? "" : `<button data-done="${esc(i.id)}" title="${step < 3 ? "Levétel a listáról" : "Átvettem"}"><ha-icon icon="mdi:${step < 3 ? "close" : "check"}"></ha-icon></button>`}</div></div></div>`;
  }

  _rowSent(i) {
    const [abbr, bg, fg] = COURIER[i.futar_kod] || [esc(i.futar.slice(0, 3).toUpperCase()), "#777", "#fff"];
    const step = STEP[i.allapot === "uton" ? "uton_ki" : i.allapot];
    const sub = [i.futar];
    if (i.targy && i.cimzett) sub.push(i.cimzett);
    if (i.hely) sub.push(i.hely);
    if (i.utanvet) sub.push(`utánvét ${i.utanvet.toLocaleString("hu-HU")} Ft`);
    const note = i.hatarido ? this._until(i.hatarido) : i.varhato ? `várhatóan ${i.varhato}` : "";
    return `<div class="row sent ${i.allapot}"><div class="logo" style="background:${bg};color:${fg}">${abbr}</div>
      <div class="mid"><div class="n">${esc(i.targy || i.cimzett || i.id)}</div><div class="d">${sub.map(esc).join(" · ")}</div>${this._number(i)}
      <div class="steps">${[1, 2, 3, 4].map((s) => `<i class="${s <= step ? "on" : ""}"></i>`).join("")}</div>
      ${i.kod ? `<button class="code"><ha-icon icon="mdi:lock-outline"></ha-icon><span class="hid">Feladókód mutatása</span><span class="val">${esc(i.kod)}</span></button>` : ""}</div>
      <div class="end"><div class="when"><b>${esc(i.allapot_szoveg)}</b>${note ? `<em>${esc(note)}</em>` : ""}</div><div class="act">
      ${i.kovetes ? `<a href="${esc(i.kovetes)}" target="_blank" rel="noreferrer" title="Nyomkövetés"><ha-icon icon="mdi:map-search-outline"></ha-icon></a>` : ""}
      <button data-done="feladott-${esc(i.id)}" title="Levétel a listáról"><ha-icon icon="mdi:close"></ha-icon></button></div></div></div>`;
  }

  _left(i) {
    if (!i.ig) return "";
    const d = new Date(); const n = d.getHours() * 60 + d.getMinutes(); const a = mins(i.tol || i.ig), b = mins(i.ig);
    if (n > b) return "<em>az idősáv lejárt</em>";
    if (n >= a) return '<em class="now">bármikor itt lehet</em>';
    const m = a - n; return `<em>${m >= 60 ? `${Math.floor(m / 60)} óra ` : ""}${m % 60 ? `${m % 60} perc ` : ""}múlva</em>`;
  }

  _days(iso) { const d = new Date(`${iso.slice(0, 10)}T00:00`), n = new Date(); n.setHours(0, 0, 0, 0); return [d, Math.round((d - n) / 864e5)]; }
  _day(iso) { const [d, k] = this._days(iso); return k === 0 ? "ma" : k === 1 ? "holnap" : k > 1 && k < 7 ? DAYS[d.getDay()] : `${d.getMonth() + 1}.${d.getDate()}.`; }
  _until(iso) { const t = iso.slice(11, 16); return `határidő: ${this._day(iso)}${t && t !== "23:59" ? ` ${t}` : ""}`; }
}

const VAN = `<svg viewBox="0 0 64 36"><path d="M2 6a4 4 0 0 1 4-4h32v26H2z" fill="#fff"/><path d="M40 9h11a5 5 0 0 1 4 2l6 8a5 5 0 0 1 1 3v6H40z" fill="#ffd9a8"/><path d="M44 13h7l5 7H44z" fill="#2b3a67"/><path d="M13 9l7-3 7 3v9l-7 3-7-3z" fill="#e39b4b"/><path d="M13 9l7 3 7-3M20 12v9" stroke="#a5662a" stroke-width="1.6" fill="none"/><circle cx="15" cy="29" r="6" fill="#222b45"/><circle cx="15" cy="29" r="2.4" fill="#cfd6e6"/><circle cx="49" cy="29" r="6" fill="#222b45"/><circle cx="49" cy="29" r="2.4" fill="#cfd6e6"/></svg>`;

const CSS = `
ha-card{overflow:hidden;container-type:inline-size}
.hero{position:relative;padding:18px 18px 0;color:#fff;background:linear-gradient(135deg,#ff8a3d,#e2476b 55%,#7a3fc4)}
.ki .hero{background:linear-gradient(135deg,#1fb6a6,#1f7fc4 55%,#3b4fb8)}
.tema .hero{background:none;color:var(--primary-text-color)}
.sky{position:absolute;inset:0;background:radial-gradient(circle at 88% 12%,rgba(255,255,255,.35),transparent 38%);pointer-events:none}
.tema .sky{display:none}
.txt{position:relative}.t{font-size:13px;opacity:.85}.h{font-size:24px;font-weight:700;line-height:1.2;margin-top:2px}.s{font-size:13px;opacity:.9;margin-top:4px}
.road{position:relative;margin:14px -18px 0;height:74px;background:linear-gradient(transparent 0 56px,rgba(0,0,0,.28) 56px)}
.tema .road{background:linear-gradient(transparent 0 56px,var(--divider-color) 56px)}
.track{position:absolute;inset:0 24px}
.road span{position:absolute;bottom:2px;font-size:11px;transform:translateX(-50%);opacity:.9}
.win{position:absolute;height:7px;border-radius:4px;box-shadow:0 0 0 1.5px rgba(255,255,255,.85)}
.van{position:absolute;bottom:17px;width:46px;transform:translateX(-50%);z-index:1;filter:drop-shadow(0 2px 3px rgba(0,0,0,.35))}
.van svg{display:block}
.calm{height:52px;background:linear-gradient(transparent 0 42px,rgba(0,0,0,.28) 42px)}.tema .calm{background:linear-gradient(transparent 0 42px,var(--divider-color) 42px)}
.calm .van{bottom:9px;left:auto;right:18px;transform:none}
.list{padding:6px 0}.list:empty,.list:not(:has(.row)){display:none}
.row{display:flex;gap:12px;padding:11px 16px;align-items:flex-start}
.row+.row{border-top:1px solid var(--divider-color)}
.row.kezbesitve{opacity:.6}
.logo{flex:none;width:42px;height:42px;border-radius:12px;display:grid;place-items:center;font-weight:800;font-size:13px;letter-spacing:.3px}
.mid{flex:1;min-width:0}.n{font-weight:600;font-size:15px;color:var(--primary-text-color);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.d{font-size:12.5px;color:var(--secondary-text-color);line-height:1.35;overflow-wrap:anywhere}
.num{display:flex;gap:5px;align-items:center;max-width:100%;border:0;padding:4px 0 0;background:none;color:var(--secondary-text-color);font:inherit;font-size:12.5px;text-align:left;cursor:pointer;--mdc-icon-size:14px}
.num span{min-width:0;overflow-wrap:anywhere;user-select:text;-webkit-user-select:text}.num ha-icon{flex:none}.num.copied{color:#2fa66a}
.steps{display:flex;gap:4px;margin-top:8px;max-width:190px}.steps i{flex:1;height:4px;border-radius:2px;background:var(--divider-color)}
.steps .on{background:#e2476b}.atveheto .on{background:#2fa66a}.kezbesitve .on{background:var(--secondary-text-color)}
.sent .on{background:#1f8fc4}.atvette .on{background:#2fa66a}.atvette .when b{color:#2fa66a}.sent .code{border-color:#1f8fc4}
.sec{display:flex;align-items:center;gap:8px;padding:12px 16px 6px;font-size:13px;font-weight:600;color:var(--secondary-text-color);border-top:1px solid var(--divider-color);--mdc-icon-size:18px}.sec:first-child{border-top:0}
.end{flex:none;text-align:right;max-width:45%}.when b{display:block;font-size:15px;color:var(--primary-text-color)}
.atveheto .when b{color:#2fa66a}.when em{display:block;font-style:normal;font-size:12px;color:var(--secondary-text-color);margin-top:1px}
.when .late{color:var(--error-color,#db4437);font-weight:600}.when .now{color:#e2476b;font-weight:600}
.act{display:flex;gap:6px;justify-content:flex-end;margin-top:6px}
.act a,.act button{width:32px;height:32px;border-radius:50%;border:0;display:grid;place-items:center;cursor:pointer;color:var(--primary-text-color);background:var(--secondary-background-color);--mdc-icon-size:18px}
.act button:disabled{opacity:.4}
.code{display:inline-flex;gap:6px;align-items:center;margin-top:9px;border:1px dashed #2fa66a;border-radius:9px;padding:5px 10px;background:none;color:var(--primary-text-color);font:inherit;font-size:13px;cursor:pointer;--mdc-icon-size:16px}
.code .val{display:none;font-weight:700;letter-spacing:2px;font-size:16px}.code.open .val{display:inline}.code.open .hid{display:none}
.more{padding:8px 16px;font-size:12.5px;color:var(--secondary-text-color)}
@container (max-width:360px){.row{padding:11px 12px;gap:9px}.h{font-size:21px}.when b{font-size:14px}}
`;

// Home Assistant swaps the element registry while it starts, so register once more afterwards.
const CARDS = {
  "csomagfigyelo-card": [CsomagfigyeloCard, "Magyar csomagfigyelő", "Mikor jön a futár, és hol vár rád csomag."],
  "csomagfigyelo-feladott-card": [class extends CsomagfigyeloCard { static get kind() { return "out"; } },
    "Magyar csomagfigyelő – feladott csomagok", "Hol tart, amit te küldtél el másnak."],
};
const register = () => Object.entries(CARDS).forEach(([type, [base]]) => {
  if (!customElements.get(type)) customElements.define(type, class extends base {});
});
register();
customElements.whenDefined("home-assistant").then(register);
window.customCards = window.customCards || [];
Object.entries(CARDS).forEach(([type, [, name, description]]) => {
  if (!window.customCards.some((c) => c.type === type)) window.customCards.push({ type, name, description, preview: true });
});
