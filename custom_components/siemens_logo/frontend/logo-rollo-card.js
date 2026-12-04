/*
 * LOGO! Rollo-Karte für Home Assistant (mit grafischem Editor)
 *
 * Zeigt alle Rollos der Siemens-LOGO!-Integration (auch mehrerer LOGOs) gemeinsam an:
 * Name, Position in %, Fahrtrichtung, Zählerwert und zwei große Taster (Auf / Zu) nebeneinander.
 * Der Taster der aktuellen Fahrtrichtung wird zu „Stopp“.
 *
 * Einstellen: Dashboard bearbeiten → Karte hinzufügen → „LOGO! Rollos“ → Editor.
 * Oder per YAML (alle Angaben optional):
 *   type: custom:logo-rollo-card
 *   title: Rollos
 *   entities:                       # leer = automatisch alle LOGO!-Rollos
 *     - entity: cover.logo_wohnen_rollo
 *       name: Wohnzimmer            # eigener Anzeigename
 *       hidden: false               # true = ausblenden
 *   columns: 0                      # 0 = automatisch, sonst 1-4
 *   button_height: 52               # Höhe der Taster in px
 *   text_scale: 100                 # Schriftgröße in %
 *   button_layout: auto             # auto = schmal: Taster übereinander | side = nebeneinander | stacked = übereinander
 *   label_up: Auf
 *   label_down: Zu
 *   label_stop: Stopp
 *   show_icons: true                # ▲ ▼ ■ vor der Beschriftung
 *   show_counter: true              # Zählerwert mit Pfeil (false = nur Prozentwert)
 *   show_state: true                # Statustext (fährt auf / zu / offen ...)
 *   percent_shows: open             # Prozentzahl: open = Öffnung, closed = Verdeckung (zu)
 *   show_bar: true                  # Balken
 *   bar_fills: open                 # open = Balken zeigt „wie weit offen“, closed = „wie weit zu“
 *   bar_color: "#4caf50"            # Farben (alle optional, sonst Farben des HA-Designs)
 *   bar_background: "#cccccc"
 *   button_color: "#e0e0e0"
 *   button_active_color: "#ff9800"
 *   button_text_color: "#000000"
 *   room_background: "#fafafa"
 */
const LOGO_ROLLO_CARD_VERSION = "1.5.0";

const DEFAULTS = {
  title: "Rollos",
  columns: 0,
  button_height: 52,
  text_scale: 100,
  button_layout: "auto",
  label_up: "Auf",
  label_down: "Zu",
  label_stop: "Stopp",
  show_icons: true,
  show_counter: true,
  show_state: true,
  show_bar: true,
  bar_fills: "open",
  percent_shows: "open",
};

const COLOR_KEYS = [
  ["bar_color", "Balken (Füllung)"],
  ["bar_background", "Balken (Hintergrund)"],
  ["button_color", "Taster"],
  ["button_active_color", "Taster aktiv (fährt)"],
  ["button_text_color", "Taster-Schrift"],
  ["room_background", "Hintergrund je Rollo"],
];

// Lesbare Schriftfarbe (schwarz/weiß) passend zu einer Hintergrundfarbe
function contrastColor(hex) {
  const m = /^#?([0-9a-f]{6})$/i.exec(hex || "");
  if (!m) return null;
  const n = parseInt(m[1], 16);
  const lum = (0.299 * ((n >> 16) & 255) + 0.587 * ((n >> 8) & 255) + 0.114 * (n & 255)) / 255;
  return lum > 0.6 ? "#000000" : "#ffffff";
}

const entId = (e) => (typeof e === "string" ? e : e.entity);

// Anzeigename: eigener Name > Friendly Name ohne Gerätenamen ("LOGO! Wohnen Rollo" -> "Wohnen Rollo")
function logoName(hass, id, custom) {
  if (custom) return custom;
  const state = hass.states[id];
  let name = (state && state.attributes.friendly_name) || id;
  const reg = hass.entities && hass.entities[id];
  const dev = reg && reg.device_id && hass.devices && hass.devices[reg.device_id];
  const devName = dev && (dev.name_by_user || dev.name);
  if (devName && name.startsWith(devName + " ")) name = name.slice(devName.length + 1);
  return name;
}

// Alle Rollos der LOGO!-Integration (egal von welchem LOGO!-Gerät), nach Namen sortiert
function autoRollos(hass) {
  const ids = Object.keys(hass.states).filter((id) => {
    if (!id.startsWith("cover.")) return false;
    const reg = hass.entities && hass.entities[id];
    return reg && reg.platform === "siemens_logo";
  });
  return ids.sort((a, b) => logoName(hass, a).localeCompare(logoName(hass, b), "de"));
}

/* ======================================================================== */
/*  Karte                                                                    */
/* ======================================================================== */
class LogoRolloCard extends HTMLElement {
  setConfig(config) {
    if (config.entities && !Array.isArray(config.entities)) {
      throw new Error("'entities' muss eine Liste sein");
    }
    this._config = { ...DEFAULTS, ...config };
    this._built = false;
    this._key = null;
    this._rows = new Map();
    if (this._hass) this._update();
  }

  set hass(hass) {
    this._hass = hass;
    this._update();
  }

  getCardSize() {
    return 1 + (this._ids ? this._ids.length * 2 : 3);
  }

  static getStubConfig() {
    return { type: "custom:logo-rollo-card", title: "Rollos" };
  }

  static async getConfigElement() {
    return document.createElement("logo-rollo-card-editor");
  }

  // ---- Entitäten ---------------------------------------------------------
  _entities() {
    const cfg = this._config;
    if (cfg.entities && cfg.entities.length) {
      return cfg.entities
        .filter((e) => !(typeof e === "object" && e.hidden))
        .map((e) => ({ id: entId(e), name: typeof e === "object" ? e.name : undefined }));
    }
    return autoRollos(this._hass).map((id) => ({ id }));
  }

  // ---- Aufbau --------------------------------------------------------------
  _build() {
    const c = this._config;
    const root = this.shadowRoot || this.attachShadow({ mode: "open" });
    const cols = Number(c.columns) || 0;
    root.innerHTML = `
      <style>
        ha-card { padding: 12px 12px 4px; color: var(--primary-text-color, #212121); }
        .title { font-size: 1.2em; font-weight: 500; padding: 2px 4px 10px; }
        .grid { display: grid; gap: 12px; padding-bottom: 8px; font-size: calc(var(--scale, 100) * 1%);
                grid-template-columns: ${cols ? `repeat(${cols}, minmax(0, 1fr))` : "repeat(auto-fill, minmax(260px, 1fr))"}; }
        .room { color: var(--primary-text-color, #212121); font-size: 16px; border: 1px solid var(--divider-color, #ddd); border-radius: 14px; padding: 10px 12px 12px; background: var(--lr-room-bg, var(--card-background-color, #fff)); min-width: 0; }
        .head { display: flex; align-items: baseline; justify-content: space-between; gap: 8px; }
        .name { font-size: 1.05em; font-weight: 500; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .pct { font-size: 1.3em; font-weight: 600; font-variant-numeric: tabular-nums; }
        .sub { display: flex; justify-content: space-between; color: var(--secondary-text-color, #666); font-size: 0.85em; min-height: 1.3em; margin-top: 2px; }
        .bar { position: relative; height: 12px; border-radius: 6px; background: var(--lr-bar-bg, var(--divider-color, #e0e0e0)); margin: 8px 0 10px; overflow: hidden; }
        .fill { position: absolute; inset: 0 auto 0 0; width: 0; background: var(--lr-bar, var(--primary-color, #03a9f4)); border-radius: 6px; transition: width .4s ease; }
        .bar.moving .fill { background-image: repeating-linear-gradient(45deg, rgba(255,255,255,.25) 0 8px, transparent 8px 16px); background-color: var(--lr-bar, var(--primary-color, #03a9f4)); }
        .nobar .bar { display: none; }
        .nobar .btnwrap { margin-top: 10px; }
        .btnwrap { container-type: inline-size; }
        .btns { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
        .room.stack .btns { grid-template-columns: 1fr; }
        @container (max-width: 240px) { .room.auto .btns { grid-template-columns: 1fr; } }
        @container (max-width: 330px) { .room.side .ic { display: none; } }
        @container (min-width: 241px) and (max-width: 330px) { .room.auto .ic { display: none; } }
        button { font: inherit; font-size: 1.05em; font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; padding: 0 6px; min-height: ${Number(c.button_height) || 52}px; border: 0; border-radius: 12px; cursor: pointer;
                 background: var(--lr-btn, var(--secondary-background-color, #eee)); color: var(--lr-btn-text, var(--primary-text-color, #222)); -webkit-tap-highlight-color: transparent; }
        button:active { filter: brightness(.9); }
        button.active { background: var(--lr-btn-active, var(--primary-color, #03a9f4)); color: var(--lr-btn-active-text, var(--text-primary-color, #fff)); }
        .nosub .sub { display: none; }
        button:disabled { opacity: .4; cursor: default; }
        .unavail { opacity: .55; }
        .empty { padding: 12px 4px 16px; color: var(--secondary-text-color, #666); }
      </style>
      <ha-card>
        ${c.title ? `<div class="title"></div>` : ""}
        <div class="grid"></div>
      </ha-card>`;
    const titleEl = root.querySelector(".title");
    if (titleEl) titleEl.textContent = c.title;
    this._grid = root.querySelector(".grid");
    this._grid.style.setProperty("--scale", String(Number(c.text_scale) || 100));
    const set = (v, val) => { if (val) this._grid.style.setProperty(v, val); };
    set("--lr-bar", c.bar_color);
    set("--lr-bar-bg", c.bar_background);
    set("--lr-btn", c.button_color);
    set("--lr-btn-active", c.button_active_color);
    set("--lr-room-bg", c.room_background);
    // Schrift: eigene Farbe, sonst automatisch lesbar zur gewählten Tasterfarbe
    set("--lr-btn-text", c.button_text_color || contrastColor(c.button_color));
    set("--lr-btn-active-text", contrastColor(c.button_active_color));
    this._built = true;
  }

  _makeRow(id) {
    const el = document.createElement("div");
    const layout = { side: "side", stacked: "stack" }[this._config.button_layout] || "auto";
    el.className = `room ${layout}` + (this._config.show_bar ? "" : " nobar") +
      (this._config.show_state || this._config.show_counter ? "" : " nosub");
    el.innerHTML = `
      <div class="head"><span class="name"></span><span class="pct"></span></div>
      <div class="sub"><span class="state"></span><span class="counter"></span></div>
      <div class="bar"><div class="fill"></div></div>
      <div class="btnwrap"><div class="btns">
        <button class="up"><span class="ic"></span><span class="lbl"></span></button>
        <button class="down"><span class="ic"></span><span class="lbl"></span></button>
      </div></div>`;
    const row = {
      el,
      name: el.querySelector(".name"),
      pct: el.querySelector(".pct"),
      state: el.querySelector(".state"),
      counter: el.querySelector(".counter"),
      bar: el.querySelector(".bar"),
      fill: el.querySelector(".fill"),
      up: el.querySelector("button.up"),
      down: el.querySelector("button.down"),
    };
    row.up.addEventListener("click", () => this._press(id, 1));
    row.down.addEventListener("click", () => this._press(id, -1));
    return row;
  }

  // ---- Bedienung -----------------------------------------------------------
  _press(id, direction) {
    const state = this._hass.states[id];
    if (!state) return;
    const moving = state.state === "opening" ? 1 : state.state === "closing" ? -1 : 0;
    // Taster der laufenden Richtung = Stopp
    const service = moving === direction ? "stop_cover" : direction > 0 ? "open_cover" : "close_cover";
    this._hass.callService("cover", service, { entity_id: id });
  }

  // ---- Anzeige aktualisieren -----------------------------------------------
  _update() {
    if (!this._hass || !this._config) return;
    if (!this._built) this._build();
    const list = this._entities();
    const key = JSON.stringify(list);
    if (key !== this._key) {
      this._key = key;
      this._ids = list.map((e) => e.id);
      this._names = new Map(list.map((e) => [e.id, e.name]));
      this._grid.innerHTML = "";
      this._rows.clear();
      if (!list.length) {
        const e = document.createElement("div");
        e.className = "empty";
        e.textContent = "Keine Rollos der LOGO!-Integration gefunden. Lege zuerst ein Rollo an (Einstellungen → Geräte & Dienste → Siemens LOGO! → Zahnrad → Einzelnen Wert hinzufügen → Rollo).";
        this._grid.appendChild(e);
      }
      for (const { id } of list) {
        const row = this._makeRow(id);
        this._rows.set(id, row);
        this._grid.appendChild(row.el);
      }
    }
    for (const [id, row] of this._rows) this._updateRow(id, row);
  }

  _setBtn(btn, icon, label) {
    btn.querySelector(".ic").textContent = this._config.show_icons && icon ? icon + " " : "";
    btn.querySelector(".lbl").textContent = label;
  }

  _updateRow(id, row) {
    const c = this._config;
    const state = this._hass.states[id];
    row.name.textContent = logoName(this._hass, id, this._names.get(id));
    if (!state || state.state === "unavailable" || state.state === "unknown") {
      row.el.classList.add("unavail");
      row.pct.textContent = "–";
      row.state.textContent = "nicht verfügbar";
      row.counter.textContent = "";
      row.fill.style.width = "0";
      row.bar.classList.remove("moving");
      row.up.disabled = row.down.disabled = true;
      this._setBtn(row.up, "▲", c.label_up);
      this._setBtn(row.down, "▼", c.label_down);
      return;
    }
    row.el.classList.remove("unavail");
    row.up.disabled = row.down.disabled = false;

    const a = state.attributes;
    const pos = typeof a.current_position === "number" ? a.current_position : null;
    const opening = state.state === "opening";
    const closing = state.state === "closing";

    const clamped = pos === null ? 0 : Math.max(0, Math.min(100, pos));
    const shown = c.percent_shows === "closed" ? 100 - clamped : clamped;
    row.pct.textContent = pos === null ? "–" : `${Math.round(shown)} %`;
    const fill = c.bar_fills === "closed" ? 100 - clamped : clamped;
    row.fill.style.width = pos === null ? "0" : `${fill}%`;
    row.bar.classList.toggle("moving", opening || closing);

    let text;
    if (opening) text = "▲ fährt auf";
    else if (closing) text = "▼ fährt zu";
    else if (pos === null) text = state.state;
    else if (pos <= 0) text = "zu";
    else if (pos >= 100) text = "offen";
    else text = "teilweise offen";
    row.state.textContent = c.show_state ? text : "";

    let counter = "";
    if (c.show_counter && a.zaehlerwert !== undefined && a.zaehlerwert !== null) {
      const arrow = a.zaehler_trend === "steigt" ? " ↑" : a.zaehler_trend === "fällt" ? " ↓" : "";
      counter = `Zähler ${a.zaehlerwert}${arrow}`;
    }
    row.counter.textContent = counter;

    row.up.classList.toggle("active", opening);
    row.down.classList.toggle("active", closing);
    this._setBtn(row.up, opening ? "■" : "▲", opening ? c.label_stop : c.label_up);
    this._setBtn(row.down, closing ? "■" : "▼", closing ? c.label_stop : c.label_down);
  }
}

/* ======================================================================== */
/*  Editor (grafische Einstellungen im Dashboard)                           */
/* ======================================================================== */
class LogoRolloCardEditor extends HTMLElement {
  setConfig(config) {
    this._config = { ...config };
    const sig = JSON.stringify(config);
    if (this._built && sig === this._lastSig) return; // eigene Änderung, nicht neu aufbauen
    this._lastSig = sig;
    this._built = false;
    if (this._hass) this._render();
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first && this._config) this._render();
  }

  _emit(config) {
    this._config = config;
    this._lastSig = JSON.stringify(config);
    this.dispatchEvent(new CustomEvent("config-changed", { detail: { config }, bubbles: true, composed: true }));
  }

  _set(key, value) {
    const config = { ...this._config };
    if (value === undefined || value === "") delete config[key];
    else config[key] = value;
    this._emit(config);
  }

  // Liste der Rollos: gespeicherte Reihenfolge + neu gefundene hinten dran
  _rollos() {
    const saved = (this._config.entities || []).map((e) =>
      typeof e === "string" ? { entity: e } : { ...e }
    );
    const have = new Set(saved.map((e) => e.entity));
    for (const id of autoRollos(this._hass)) if (!have.has(id)) saved.push({ entity: id });
    return saved;
  }

  _saveRollos(list) {
    const clean = list.map((e) => {
      const o = { entity: e.entity };
      if (e.name) o.name = e.name;
      if (e.hidden) o.hidden = true;
      return o;
    });
    this._set("entities", clean);
  }

  _render() {
    const c = { ...DEFAULTS, ...this._config };
    const root = this;
    root.innerHTML = `
      <style>
        .ed { display: flex; flex-direction: column; gap: 18px; padding: 4px 0 8px; color: var(--primary-text-color); }
        .ed h4 { margin: 0 0 6px; font-size: 1em; font-weight: 600; }
        .ed label { display: flex; flex-direction: column; gap: 4px; font-size: .9em; color: var(--secondary-text-color); }
        .ed input[type=text], .ed select { font: inherit; padding: 10px; border-radius: 8px; border: 1px solid var(--divider-color, #ccc); background: var(--card-background-color, #fff); color: var(--primary-text-color); min-width: 0; width: 100%; box-sizing: border-box; }
        .ed input[type=range] { width: 100%; }
        .row3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }
        .row2 { display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px; }
        .chk { flex-direction: row !important; align-items: center; gap: 10px !important; font-size: 1em !important; color: var(--primary-text-color) !important; }
        .rollo { display: grid; grid-template-columns: auto 1fr auto; gap: 8px; align-items: center; padding: 8px; border: 1px solid var(--divider-color, #ddd); border-radius: 10px; margin-bottom: 8px; }
        .rollo.off { opacity: .55; }
        .mv { display: flex; flex-direction: column; gap: 4px; }
        .mv button, .vis { font: inherit; border: 0; border-radius: 8px; background: var(--secondary-background-color, #eee); color: var(--primary-text-color); min-width: 40px; min-height: 36px; cursor: pointer; }
        .mv button:disabled { opacity: .35; }
        .eid { font-size: .75em; color: var(--secondary-text-color); margin-top: 2px; word-break: break-all; }
        .hint { font-size: .85em; color: var(--secondary-text-color); }
        .val { float: right; color: var(--primary-text-color); }
        .crow { display: grid; grid-template-columns: 1fr 48px 74px auto; gap: 8px; align-items: center; margin-bottom: 8px; font-size: .95em; }
        .crow input[type=color] { width: 48px; height: 36px; padding: 0; border: 1px solid var(--divider-color, #ccc); border-radius: 8px; background: none; }
        .cstate { font-size: .75em; color: var(--secondary-text-color); }
        .crow .vis:disabled { opacity: .35; }
      </style>
      <div class="ed">
        <div><h4>Titel</h4>
          <input type="text" data-k="title" value="">
        </div>

        <div><h4>Beschriftung der Taster</h4>
          <div class="row3">
            <label>Auf<input type="text" data-k="label_up"></label>
            <label>Zu<input type="text" data-k="label_down"></label>
            <label>Stopp<input type="text" data-k="label_stop"></label>
          </div>
          <label class="chk" style="margin-top:8px"><input type="checkbox" data-k="show_icons"> Symbole ▲ ▼ ■ anzeigen</label>
        </div>

        <div><h4>Größe und Anordnung</h4>
          <label>Höhe der Taster <span class="val" id="v_button_height"></span>
            <input type="range" min="36" max="110" step="2" data-k="button_height"></label>
          <label style="margin-top:8px">Schriftgröße <span class="val" id="v_text_scale"></span>
            <input type="range" min="70" max="160" step="5" data-k="text_scale"></label>
          <label style="margin-top:8px">Anordnung der Taster
            <select data-k="button_layout">
              <option value="auto">automatisch (bei schmalem Rollo übereinander)</option>
              <option value="side">immer nebeneinander</option>
              <option value="stacked">immer übereinander</option>
            </select></label>
          <label style="margin-top:8px">Spalten
            <select data-k="columns">
              <option value="0">automatisch</option><option value="1">1 Spalte</option>
              <option value="2">2 Spalten</option><option value="3">3 Spalten</option><option value="4">4 Spalten</option>
            </select></label>
        </div>

        <div><h4>Anzeige</h4>
          <label class="chk"><input type="checkbox" data-k="show_bar"> Balken anzeigen</label>
          <label style="margin:6px 0">Der Balken zeigt
            <select data-k="bar_fills">
              <option value="open">wie weit das Rollo offen ist (offen = voll)</option>
              <option value="closed">wie weit das Rollo zu ist (zu = voll)</option>
            </select></label>
          <label style="margin:6px 0">Die Prozentzahl zeigt
            <select data-k="percent_shows">
              <option value="open">wie weit offen (offen = 100 %)</option>
              <option value="closed">wie weit zu (zu = 100 %)</option>
            </select></label>
          <label class="chk"><input type="checkbox" data-k="show_state"> Statustext anzeigen (fährt auf, offen ...)</label>
          <label class="chk"><input type="checkbox" data-k="show_counter"> Zählerwert mit Pfeil anzeigen (aus = nur Prozentwert)</label>
        </div>

        <div><h4>Farben</h4>
          <div class="hint" style="margin-bottom:8px">Ohne eigene Farbe übernimmt die Karte die Farben deines Home-Assistant-Designs.</div>
          <div id="colors"></div>
        </div>

        <div><h4>Rollos: Reihenfolge, Namen, ausblenden</h4>
          <div class="hint" style="margin-bottom:8px">Mit ▲ ▼ verschiebst du ein Rollo. Der Name darf leer bleiben (dann wird er automatisch gebildet).</div>
          <div id="list"></div>
        </div>
      </div>`;

    // Werte setzen (per Eigenschaft, nicht per HTML, damit Sonderzeichen sicher sind)
    const q = (k) => root.querySelector(`[data-k="${k}"]`);
    const setVal = (k, v) => { const el = q(k); if (el.type === "checkbox") el.checked = !!v; else el.value = String(v); };
    for (const k of ["title", "label_up", "label_down", "label_stop", "button_height", "text_scale", "columns", "bar_fills", "percent_shows", "button_layout"]) setVal(k, c[k]);
    for (const k of ["show_icons", "show_bar", "show_counter", "show_state"]) setVal(k, c[k]);
    const showVal = (k, unit) => { root.querySelector(`#v_${k}`).textContent = `${q(k).value} ${unit}`; };
    showVal("button_height", "px"); showVal("text_scale", "%");

    root.querySelectorAll("[data-k]").forEach((el) => {
      const k = el.dataset.k;
      const handler = () => {
        let v;
        if (el.type === "checkbox") v = el.checked;
        else if (el.type === "range" || k === "columns") v = Number(el.value);
        else v = el.value;
        if (k === "button_height") showVal(k, "px");
        if (k === "text_scale") showVal(k, "%");
        this._set(k, v);
      };
      el.addEventListener(el.tagName === "SELECT" || el.type === "checkbox" ? "change" : "input", handler);
    });

    this._renderColors();
    this._renderList();
    this._built = true;
  }

  _renderColors() {
    const box = this.querySelector("#colors");
    box.innerHTML = "";
    for (const [key, label] of COLOR_KEYS) {
      const row = document.createElement("div");
      row.className = "crow";
      const name = document.createElement("span");
      name.textContent = label;
      const input = document.createElement("input");
      input.type = "color";
      const value = this._config[key];
      input.value = /^#[0-9a-f]{6}$/i.test(value || "") ? value : "#9e9e9e";
      const state = document.createElement("span");
      state.className = "cstate";
      const reset = document.createElement("button");
      reset.className = "vis";
      reset.textContent = "Standard";
      const refresh = () => {
        const on = !!this._config[key];
        state.textContent = on ? this._config[key] : "Design";
        reset.disabled = !on;
        input.style.opacity = on ? "1" : ".45";
      };
      input.addEventListener("input", () => { this._set(key, input.value); refresh(); });
      reset.addEventListener("click", () => { this._set(key, undefined); refresh(); });
      refresh();
      row.append(name, input, state, reset);
      box.appendChild(row);
    }
  }

  _renderList() {
    const box = this.querySelector("#list");
    box.innerHTML = "";
    const list = this._rollos();
    if (!list.length) {
      box.textContent = "Noch keine Rollos gefunden. Lege zuerst ein Rollo in der Integration an.";
      return;
    }
    list.forEach((item, i) => {
      const row = document.createElement("div");
      row.className = "rollo" + (item.hidden ? " off" : "");
      const mv = document.createElement("div");
      mv.className = "mv";
      const up = document.createElement("button"); up.textContent = "▲"; up.disabled = i === 0;
      const down = document.createElement("button"); down.textContent = "▼"; down.disabled = i === list.length - 1;
      up.addEventListener("click", () => this._move(i, -1));
      down.addEventListener("click", () => this._move(i, 1));
      mv.append(up, down);

      const mid = document.createElement("div");
      const input = document.createElement("input");
      input.type = "text";
      input.value = item.name || "";
      input.placeholder = logoName(this._hass, item.entity);
      input.addEventListener("input", () => {
        const l = this._rollos(); l[i].name = input.value.trim(); this._saveRollos(l);
      });
      const eid = document.createElement("div");
      eid.className = "eid"; eid.textContent = item.entity;
      mid.append(input, eid);

      const vis = document.createElement("button");
      vis.className = "vis";
      vis.textContent = item.hidden ? "aus" : "an";
      vis.title = "Rollo in der Karte anzeigen / ausblenden";
      vis.addEventListener("click", () => {
        const l = this._rollos(); l[i].hidden = !l[i].hidden; this._saveRollos(l); this._renderList();
      });
      row.append(mv, mid, vis);
      box.appendChild(row);
    });
  }

  _move(i, d) {
    const l = this._rollos();
    const j = i + d;
    if (j < 0 || j >= l.length) return;
    [l[i], l[j]] = [l[j], l[i]];
    this._saveRollos(l);
    this._renderList();
  }
}

if (!customElements.get("logo-rollo-card")) customElements.define("logo-rollo-card", LogoRolloCard);
if (!customElements.get("logo-rollo-card-editor")) customElements.define("logo-rollo-card-editor", LogoRolloCardEditor);
window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === "logo-rollo-card")) {
  window.customCards.push({
    type: "logo-rollo-card",
    name: "LOGO! Rollos",
    description: "Alle Rollos der Siemens-LOGO!-Integration mit Position, Richtung und zwei Tastern.",
    preview: false,
  });
}
console.info(`%c LOGO-ROLLO-CARD %c ${LOGO_ROLLO_CARD_VERSION} `, "color:white;background:#00695c", "color:#00695c");
