/*
 * LOGO! Rollo-Karte für Home Assistant (mit grafischem Editor)
 *
 * Zeigt alle Rollos der Siemens-LOGO!-Integration (auch mehrerer LOGOs) gemeinsam an:
 * Name, Position in %, Fahrtrichtung, Zählerwert, zwei große Taster (Auf / Zu) und
 * optional eine Reihe Zusatztasten für feste Positionen (z. B. 25 / 50 / 75 / 100 %).
 * Der Taster der aktuellen Fahrtrichtung wird zu „Stopp“.
 *
 * Einstellen: Dashboard bearbeiten → Karte bearbeiten (grafischer Editor), oder per YAML.
 * Alle Angaben sind optional:
 *   type: custom:logo-rollo-card
 *   title: Rollos
 *   columns: 0                  # 0 = automatisch, sonst 1-4
 *   entities: [ {entity: cover.x, name: "Eigener Name", hidden: false} ]
 *   # Taster
 *   label_up: Auf / label_down: Zu / label_stop: Stopp
 *   show_icons: true
 *   button_height: 52           # px
 *   button_layout: auto         # auto | side (nebeneinander) | stacked (übereinander)
 *   # Feste Positionen
 *   show_presets: false
 *   preset_values: [25, 50, 75, 100]
 *   preset_height: 40           # px
 *   preset_unit: true           # "%"-Zeichen auf den Tasten (false = nur Zahlen)
 *   # Anzeige
 *   show_bar: true
 *   bar_fills: open             # open | closed
 *   percent_position: auto      # auto | right | below | hidden
 *   percent_shows: open         # open | closed
 *   show_state: true
 *   show_counter: true
 *   # Schriftgrößen in % (100 = Standard)
 *   text_scale: 100             # alle Schriften gemeinsam
 *   name_size: 100              # Name des Rollos
 *   percent_size: 100           # Prozentzahl
 *   state_size: 100             # Statustext (fährt auf, offen ...)
 *   counter_size: 100           # Zählerwert mit Pfeil
 *   button_size: 100            # Beschriftung der Taster Auf / Zu
 *   preset_size: 100            # Beschriftung der Prozent-Tasten
 *   title_size: 100             # Titel der Karte
 *   bar_height: 12              # Dicke des Balkens in px
 *   # Farben (sonst die des HA-Designs)
 *   bar_color / bar_background / button_color / button_active_color / button_text_color / room_background
 */
const LOGO_ROLLO_CARD_VERSION = "1.7.2";

// Text nur ändern, wenn er sich wirklich geändert hat (jede DOM-Änderung kostet Layout-Arbeit)
const setText = (node, text) => { if (node.textContent !== text) node.textContent = text; };
const setClass = (node, name, on) => { if (node.classList.contains(name) !== on) node.classList.toggle(name, on); };
const setDisabled = (node, on) => { if (node.disabled !== on) node.disabled = on; };
const setWidth = (node, w) => { if (node.style.width !== w) node.style.width = w; };

const DEFAULTS = {
  title: "Rollos",
  columns: 0,
  label_up: "Auf",
  label_down: "Zu",
  label_stop: "Stopp",
  show_icons: true,
  button_height: 52,
  button_layout: "auto",
  show_presets: false,
  preset_values: [25, 50, 75, 100],
  preset_height: 40,
  preset_unit: true,
  show_bar: true,
  bar_fills: "open",
  percent_position: "auto",
  percent_shows: "open",
  show_state: true,
  show_counter: true,
  text_scale: 100,
  name_size: 100,
  percent_size: 100,
  state_size: 100,
  counter_size: 100,
  button_size: 100,
  preset_size: 100,
  title_size: 100,
  bar_height: 12,
};

const COLOR_KEYS = [
  ["bar_color", "Balken (Füllung)"],
  ["bar_background", "Balken (Hintergrund)"],
  ["button_color", "Taster"],
  ["button_active_color", "Taster aktiv (fährt)"],
  ["button_text_color", "Taster-Schrift"],
  ["room_background", "Hintergrund je Rollo"],
];

const TOLERANCE = 2; // Prozent: so nah gilt eine feste Position als „erreicht“

const entId = (e) => (typeof e === "string" ? e : e.entity);

// Lesbare Schriftfarbe (schwarz/weiß) passend zu einer Hintergrundfarbe
function contrastColor(hex) {
  const m = /^#?([0-9a-f]{6})$/i.exec(hex || "");
  if (!m) return null;
  const n = parseInt(m[1], 16);
  const lum = (0.299 * ((n >> 16) & 255) + 0.587 * ((n >> 8) & 255) + 0.114 * (n & 255)) / 255;
  return lum > 0.6 ? "#000000" : "#ffffff";
}

// Werte für feste Positionen: Liste oder Text "25, 50, 75" -> Zahlen 0..100
function parsePresets(v) {
  const raw = Array.isArray(v) ? v : String(v ?? "").split(/[\s,;]+/);
  const out = [];
  for (const x of raw) {
    const n = Number(x);
    if (x !== "" && x !== null && Number.isFinite(n) && n >= 0 && n <= 100 && !out.includes(n)) out.push(n);
  }
  return out;
}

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
    // alte Einstellung info_size gilt weiter für Status und Zähler
    if (config.info_size !== undefined) {
      if (config.state_size === undefined) this._config.state_size = config.info_size;
      if (config.counter_size === undefined) this._config.counter_size = config.info_size;
    }
    this._built = false;
    this._key = null;
    this._rows = new Map();
    if (this._hass) this._update();
  }

  set hass(hass) {
    const old = this._hass;
    this._hass = hass;
    // HA liefert bei jeder Änderung IRGENDEINER Entität ein neues „hass“ (mehrmals pro Sekunde).
    // Die Karte zeichnet nur, wenn sich eines ihrer Rollos oder die Namen geändert haben.
    if (old && this._built && !this._hasChanged(old, hass)) return;
    this._update();
  }

  _hasChanged(old, hass) {
    if (!this._ids) return true;
    if (old.entities !== hass.entities || old.devices !== hass.devices) return true;
    const auto = !(this._config.entities && this._config.entities.length);
    if (auto && Object.keys(old.states).length !== Object.keys(hass.states).length) return true;
    for (const id of this._ids) if (old.states[id] !== hass.states[id]) return true;
    return false;
  }

  // Höhe in Einheiten zu 50 px (so rechnet HA). Nur eine Schätzung, damit die Spalten gut verteilt werden.
  getCardSize() {
    const c = this._config || DEFAULTS;
    const n = this._ids ? this._ids.length : 3;
    const btn = Number(c.button_height) || 52;
    let room = 98 + btn;
    if (c.button_layout === "stacked") room += btn + 10;
    if (c.show_presets) room += 10 + (Number(c.preset_height) || 40);
    if (c.show_bar === false) room -= (Number(c.bar_height) || 12) + 18;
    if (c.percent_position === "below") room += 20;
    const cols = Number(c.columns) || Math.max(1, Math.floor(((this.offsetWidth || 360) - 24 + 12) / 272));
    const rows = Math.ceil(Math.max(n, 1) / cols);
    return Math.ceil((44 + rows * (room + 12) + 16) / 50);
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
        :host { display: block; }
        ha-card { padding: 12px 12px 4px; color: var(--primary-text-color, #212121); }
        .title { font-size: 1.2em; /* Größe über title_size */ font-weight: 500; padding: 2px 4px 10px; }
        .grid { display: grid; gap: 12px; padding-bottom: 8px;
                grid-template-columns: ${cols ? `repeat(${cols}, minmax(0, 1fr))` : "repeat(auto-fill, minmax(260px, 1fr))"}; }

        /* Ein Rollo. Alle Schriftgrößen hängen an --s (Gesamtskala) und je einem eigenen Faktor. */
        .room { container-type: inline-size; color: var(--primary-text-color, #212121); font-size: calc(16px * var(--s, 1));
                border: 1px solid var(--divider-color, #ddd); border-radius: 14px; padding: 10px 12px 12px;
                background: var(--lr-room-bg, var(--card-background-color, #fff)); min-width: 0; }
        .head { display: flex; align-items: baseline; justify-content: space-between; gap: 8px; }
        .name { font-size: calc(1.05em * var(--f-name, 1)); font-weight: 500; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; min-width: 0; }
        .pct { font-size: calc(1.3em * var(--f-pct, 1)); font-weight: 600; font-variant-numeric: tabular-nums; white-space: nowrap; }
        .sub { display: flex; justify-content: space-between; gap: 8px; color: var(--secondary-text-color, #666);
               font-size: .85em; min-height: 1.3em; margin-top: 2px; align-items: baseline; }
        .sub span { min-width: 0; }
        .state { font-size: calc(1em * var(--f-state, 1)); }
        .counter { white-space: nowrap; font-size: calc(1em * var(--f-counter, 1)); }

        /* Prozentzahl: rechts neben dem Namen (Standard) oder in eigener Zeile unter dem Namen */
        .pp-below .head { flex-direction: column; align-items: flex-start; gap: 0; }
        .pp-below .name { white-space: normal; }
        @container (max-width: 240px) {
          .pp-auto .head { flex-direction: column; align-items: flex-start; gap: 0; }
          .pp-auto .name { white-space: normal; }
        }
        .pp-hidden .pct { display: none; }

        .bar { position: relative; height: var(--lr-bar-h, 12px); border-radius: calc(var(--lr-bar-h, 12px) / 2); background: var(--lr-bar-bg, var(--divider-color, #e0e0e0)); margin: 8px 0 10px; overflow: hidden; }
        .fill { position: absolute; inset: 0 auto 0 0; width: 0; background: var(--lr-bar, var(--primary-color, #03a9f4)); border-radius: calc(var(--lr-bar-h, 12px) / 2); transition: width .4s ease; }
        .bar.moving .fill { background-image: repeating-linear-gradient(45deg, rgba(255,255,255,.25) 0 8px, transparent 8px 16px); background-color: var(--lr-bar, var(--primary-color, #03a9f4)); }
        .nobar .bar { display: none; }
        .nobar .btnwrap { margin-top: 10px; }
        .nosub .sub { display: none; }

        .btnwrap { container-type: inline-size; }
        .btns { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
        .room.stack .btns { grid-template-columns: 1fr; }
        @container (max-width: 240px) { .room.auto .btns { grid-template-columns: 1fr; } }
        @container (max-width: 330px) { .room.side .ic { display: none; } }
        @container (min-width: 241px) and (max-width: 330px) { .room.auto .ic { display: none; } }

        button { font: inherit; font-size: calc(1.05em * var(--f-btn, 1)); font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; padding: 0 6px;
                 min-height: ${Number(c.button_height) || 52}px; border: 0; border-radius: 12px; cursor: pointer;
                 background: var(--lr-btn, var(--secondary-background-color, #eee)); color: var(--lr-btn-text, var(--primary-text-color, #222)); -webkit-tap-highlight-color: transparent; }
        button:active { filter: brightness(.9); }
        button.active { background: var(--lr-btn-active, var(--primary-color, #03a9f4)); color: var(--lr-btn-active-text, var(--text-primary-color, #fff)); }
        button:disabled { opacity: .4; cursor: default; }

        .presets { display: grid; grid-template-columns: repeat(${Math.max(1, Math.min(4, parsePresets(c.preset_values).length))}, minmax(0, 1fr)); gap: 6px; margin-top: 10px; }
        .presets button { min-height: ${Number(c.preset_height) || 40}px; font-size: calc(.95em * var(--f-preset, 1)); border-radius: 10px; padding: 0 2px; }
        @container (max-width: 240px) { .presets button { font-size: calc(.85em * var(--f-btn, 1)); } }
        @container (max-width: 200px) { .presets .u { display: none; } }
        @container (max-width: 150px) { .presets { gap: 4px; } .presets button { font-size: calc(.8em * var(--f-preset, 1)); } }
        @container (max-width: 125px) { .presets { gap: 3px; } .presets button { font-size: calc(.72em * var(--f-preset, 1)); padding: 0; } }
        .presets button { text-overflow: clip; }
        .presets.nounit .u { display: none; }

        .unavail { opacity: .55; }
        .empty { padding: 12px 4px 16px; color: var(--secondary-text-color, #666); }
      </style>
      <ha-card>
        ${c.title ? `<div class="title"></div>` : ""}
        <div class="grid"></div>
      </ha-card>`;
    const titleEl = root.querySelector(".title");
    if (titleEl) {
      titleEl.textContent = c.title;
      titleEl.style.fontSize = `${(1.2 * (Number(c.title_size) || 100)) / 100}em`;
    }
    this._grid = root.querySelector(".grid");
    const g = this._grid.style;
    const pc = (v) => String((Number(v) || 100) / 100);
    g.setProperty("--s", pc(c.text_scale));
    g.setProperty("--f-name", pc(c.name_size));
    g.setProperty("--f-pct", pc(c.percent_size));
    g.setProperty("--f-state", pc(c.state_size));
    g.setProperty("--f-counter", pc(c.counter_size));
    g.setProperty("--f-preset", pc(c.preset_size));
    g.setProperty("--lr-bar-h", `${Math.max(2, Number(c.bar_height) || 12)}px`);
    g.setProperty("--f-btn", pc(c.button_size));
    const set = (v, val) => { if (val) g.setProperty(v, val); };
    set("--lr-bar", c.bar_color);
    set("--lr-bar-bg", c.bar_background);
    set("--lr-btn", c.button_color);
    set("--lr-btn-active", c.button_active_color);
    set("--lr-room-bg", c.room_background);
    // Schrift: eigene Farbe, sonst automatisch lesbar zur gewählten Tasterfarbe
    set("--lr-btn-text", c.button_text_color || contrastColor(c.button_color));
    set("--lr-btn-active-text", contrastColor(c.button_active_color));
    this._presets = c.show_presets ? parsePresets(c.preset_values) : [];
    this._built = true;
  }

  _makeRow(id) {
    const c = this._config;
    const el = document.createElement("div");
    const layout = { side: "side", stacked: "stack" }[c.button_layout] || "auto";
    const pp = { right: "right", below: "below", hidden: "hidden" }[c.percent_position] || "auto";
    el.className = `room ${layout} pp-${pp}` + (c.show_bar ? "" : " nobar") + (c.show_state || c.show_counter ? "" : " nosub");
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
      presets: [],
    };
    row.up.addEventListener("click", () => this._press(id, 1));
    row.down.addEventListener("click", () => this._press(id, -1));

    if (this._presets.length) {
      const box = document.createElement("div");
      box.className = "presets" + (c.preset_unit === false ? " nounit" : "");
      for (const v of this._presets) {
        const b = document.createElement("button");
        b.title = `${v} %`;
        const num = document.createElement("span");
        num.textContent = String(v);
        const unit = document.createElement("span");
        unit.className = "u";
        unit.textContent = " %";
        b.append(num, unit);
        // Angezeigter Wert -> Position des Rollos (0 = zu, 100 = auf)
        const target = c.percent_shows === "closed" ? 100 - v : v;
        b.addEventListener("click", () =>
          this._hass.callService("cover", "set_cover_position", { entity_id: id, position: target })
        );
        row.presets.push({ btn: b, target });
        box.appendChild(b);
      }
      el.appendChild(box);
    }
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
    setText(btn.querySelector(".ic"), this._config.show_icons && icon ? icon + " " : "");
    setText(btn.querySelector(".lbl"), label);
  }

  _updateRow(id, row) {
    const c = this._config;
    const state = this._hass.states[id];
    setText(row.name, logoName(this._hass, id, this._names.get(id)));
    const unavailable = !state || state.state === "unavailable" || state.state === "unknown";
    setClass(row.el, "unavail", unavailable);
    for (const p of row.presets) setDisabled(p.btn, unavailable);
    if (unavailable) {
      setText(row.pct, "–");
      setText(row.state, "nicht verfügbar");
      setText(row.counter, "");
      setWidth(row.fill, "0px");
      setClass(row.bar, "moving", false);
      setDisabled(row.up, true);
      setDisabled(row.down, true);
      this._setBtn(row.up, "▲", c.label_up);
      this._setBtn(row.down, "▼", c.label_down);
      return;
    }
    setDisabled(row.up, false);
    setDisabled(row.down, false);

    const a = state.attributes;
    const pos = typeof a.current_position === "number" ? a.current_position : null;
    const opening = state.state === "opening";
    const closing = state.state === "closing";

    const clamped = pos === null ? 0 : Math.max(0, Math.min(100, pos));
    const shown = c.percent_shows === "closed" ? 100 - clamped : clamped;
    setText(row.pct, pos === null ? "–" : `${Math.round(shown)} %`);
    const fill = c.bar_fills === "closed" ? 100 - clamped : clamped;
    setWidth(row.fill, pos === null ? "0px" : `${fill}%`);
    setClass(row.bar, "moving", opening || closing);

    let text;
    if (opening) text = "▲ fährt auf";
    else if (closing) text = "▼ fährt zu";
    else if (pos === null) text = state.state;
    else if (pos <= 0) text = "zu";
    else if (pos >= 100) text = "offen";
    else text = "teilweise offen";
    setText(row.state, c.show_state ? text : "");

    let counter = "";
    if (c.show_counter && a.zaehlerwert !== undefined && a.zaehlerwert !== null) {
      const arrow = a.zaehler_trend === "steigt" ? " ↑" : a.zaehler_trend === "fällt" ? " ↓" : "";
      counter = `Zähler ${a.zaehlerwert}${arrow}`;
    }
    setText(row.counter, counter);

    setClass(row.up, "active", opening);
    setClass(row.down, "active", closing);
    this._setBtn(row.up, opening ? "■" : "▲", opening ? c.label_stop : c.label_up);
    this._setBtn(row.down, closing ? "■" : "▼", closing ? c.label_stop : c.label_down);

    for (const p of row.presets) {
      setClass(p.btn, "active", !opening && !closing && pos !== null && Math.abs(pos - p.target) <= TOLERANCE);
    }
  }
}

/* ======================================================================== */
/*  Editor (grafische Einstellungen im Dashboard)                           */
/* ======================================================================== */
class LogoRolloCardEditor extends HTMLElement {
  setConfig(config) {
    this._config = { ...config };
    if (config.info_size !== undefined) { // alte Einstellung übernehmen
      if (config.state_size === undefined) this._config.state_size = config.info_size;
      if (config.counter_size === undefined) this._config.counter_size = config.info_size;
      delete this._config.info_size;
    }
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
    const saved = (this._config.entities || []).map((e) => (typeof e === "string" ? { entity: e } : { ...e }));
    const have = new Set(saved.map((e) => e.entity));
    for (const id of autoRollos(this._hass)) if (!have.has(id)) saved.push({ entity: id });
    return saved;
  }

  _saveRollos(list) {
    this._set("entities", list.map((e) => {
      const o = { entity: e.entity };
      if (e.name) o.name = e.name;
      if (e.hidden) o.hidden = true;
      return o;
    }));
  }

  _render() {
    const c = { ...DEFAULTS, ...this._config };
    // kleine Bausteine für die Formularfelder
    const sel = (k, label, opts) => `<label>${label}<select data-k="${k}">${opts.map(([v, t]) => `<option value="${v}">${t}</option>`).join("")}</select></label>`;
    const rng = (k, label, min, max, step, unit) => `<label>${label} <span class="val" id="v_${k}"></span><input type="range" min="${min}" max="${max}" step="${step}" data-k="${k}" data-unit="${unit}"></label>`;
    const chk = (k, label) => `<label class="chk"><input type="checkbox" data-k="${k}"> ${label}</label>`;
    const txt = (k, label) => `<label>${label}<input type="text" data-k="${k}"></label>`;
    const sec = (n, title, body, open = true) => `<details class="sec s${n}" ${open ? "open" : ""}><summary>${title}</summary><div class="body">${body}</div></details>`;

    this.innerHTML = `
      <style>
        .ed { display: flex; flex-direction: column; gap: 12px; padding: 4px 0 8px; color: var(--primary-text-color); }
        .sec { border: 1px solid var(--divider-color, #ddd); border-left-width: 6px; border-radius: 10px; background: var(--card-background-color, #fff); }
        .sec > summary { cursor: pointer; font-weight: 600; font-size: 1.02em; padding: 12px; list-style: none; display: flex; align-items: center; justify-content: space-between; }
        .sec > summary::-webkit-details-marker { display: none; }
        .sec > summary::after { content: "▾"; color: var(--secondary-text-color); transition: transform .2s; }
        .sec:not([open]) > summary::after { transform: rotate(-90deg); }
        .sec .body { display: flex; flex-direction: column; gap: 12px; padding: 0 12px 14px; }
        .s1 { border-left-color: #009ac7; } .s2 { border-left-color: #7cb342; } .s3 { border-left-color: #fb8c00; }
        .s4 { border-left-color: #8e24aa; } .s5 { border-left-color: #e53935; } .s6 { border-left-color: #00897b; } .s7 { border-left-color: #546e7a; }
        .ed label { display: flex; flex-direction: column; gap: 4px; font-size: .9em; color: var(--secondary-text-color); }
        .ed input[type=text], .ed select { font: inherit; padding: 10px; border-radius: 8px; border: 1px solid var(--divider-color, #ccc); background: var(--card-background-color, #fff); color: var(--primary-text-color); min-width: 0; width: 100%; box-sizing: border-box; }
        .ed input[type=range] { width: 100%; }
        .row3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }
        .chk { flex-direction: row !important; align-items: center; gap: 10px !important; font-size: 1em !important; color: var(--primary-text-color) !important; }
        .sub-h { font-size: .8em; font-weight: 600; text-transform: uppercase; letter-spacing: .04em; color: var(--secondary-text-color); margin-top: 4px; }
        .rollo { display: grid; grid-template-columns: auto 1fr auto; gap: 8px; align-items: center; padding: 8px; border: 1px solid var(--divider-color, #ddd); border-radius: 10px; }
        .rollo.off { opacity: .55; }
        .mv { display: flex; flex-direction: column; gap: 4px; }
        .mv button, .vis { font: inherit; border: 0; border-radius: 8px; background: var(--secondary-background-color, #eee); color: var(--primary-text-color); min-width: 40px; min-height: 36px; cursor: pointer; }
        .mv button:disabled, .vis:disabled { opacity: .35; }
        .eid { font-size: .75em; color: var(--secondary-text-color); margin-top: 2px; word-break: break-all; }
        .hint { font-size: .85em; color: var(--secondary-text-color); }
        .val { float: right; color: var(--primary-text-color); font-weight: 600; }
        .crow { display: grid; grid-template-columns: 1fr 48px 74px auto; gap: 8px; align-items: center; font-size: .95em; }
        .crow input[type=color] { width: 48px; height: 36px; padding: 0; border: 1px solid var(--divider-color, #ccc); border-radius: 8px; background: none; }
        .cstate { font-size: .75em; color: var(--secondary-text-color); }
      </style>
      <div class="ed">
        ${sec(1, "Allgemein", `
          ${txt("title", "Titel der Karte")}
          ${sel("columns", "Rollos nebeneinander (Spalten)", [[0, "automatisch"], [1, "1 Spalte"], [2, "2 Spalten"], [3, "3 Spalten"], [4, "4 Spalten"]])}`)}

        ${sec(2, "Taster Auf / Zu", `
          <div class="row3">${txt("label_up", "Beschriftung Auf")}${txt("label_down", "Beschriftung Zu")}${txt("label_stop", "Beschriftung Stopp")}</div>
          ${chk("show_icons", "Symbole ▲ ▼ ■ vor der Beschriftung")}
          ${rng("button_height", "Höhe der Taster", 24, 200, 2, "px")}
          ${sel("button_layout", "Anordnung der Taster", [["auto", "automatisch (bei schmalem Rollo übereinander)"], ["side", "immer nebeneinander"], ["stacked", "immer übereinander"]])}`)}

        ${sec(3, "Feste Positionen (zweite Tastenreihe)", `
          ${chk("show_presets", "Zusätzliche Tasten für feste Positionen anzeigen")}
          ${chk("preset_unit", "%-Zeichen auf den Tasten anzeigen")}
          ${txt("preset_values", "Werte in % (mit Komma trennen, bis zu 4 pro Reihe)")}
          <div class="hint">Standard: 25, 50, 75, 100. Die Werte folgen der Einstellung „Prozentzahl bedeutet“ unter Anzeige. Beispiel: 50 = halb offen bzw. halb zu.</div>
          ${rng("preset_height", "Höhe dieser Tasten", 20, 150, 2, "px")}
          <div class="hint">Die Schriftgröße dieser Tasten stellst du unter „Schriftgrößen“ ein.</div>`, false)}

        ${sec(4, "Anzeige (Prozent, Balken, Status)", `
          <div class="sub-h">Prozentzahl</div>
          ${sel("percent_position", "Position der Prozentzahl", [["auto", "automatisch (bei schmalem Rollo unter dem Namen)"], ["right", "immer rechts neben dem Namen"], ["below", "immer unter dem Namen"], ["hidden", "ausblenden"]])}
          ${sel("percent_shows", "Die Prozentzahl bedeutet", [["open", "wie weit offen (offen = 100 %)"], ["closed", "wie weit zu (zu = 100 %)"]])}
          <div class="sub-h">Balken</div>
          ${chk("show_bar", "Balken anzeigen")}
          ${rng("bar_height", "Dicke des Balkens", 2, 40, 1, "px")}
          ${sel("bar_fills", "Der Balken zeigt", [["open", "wie weit offen (offen = voll)"], ["closed", "wie weit zu (zu = voll)"]])}
          <div class="sub-h">Zeile unter dem Namen</div>
          ${chk("show_state", "Statustext (fährt auf, offen ...)")}
          ${chk("show_counter", "Zählerwert mit Pfeil (aus = nur Prozentwert)")}`)}

        ${sec(5, "Schriftgrößen", `
          <div class="hint">100 % ist die Standardgröße. „Alle Schriften“ wirkt auf alles zusammen, die anderen Regler nur auf ihren Teil.</div>
          ${rng("text_scale", "Alle Schriften gemeinsam", 40, 250, 5, "%")}
          ${rng("title_size", "Titel der Karte", 30, 300, 5, "%")}
          ${rng("name_size", "Name des Rollos", 30, 300, 5, "%")}
          ${rng("percent_size", "Prozentzahl", 30, 300, 5, "%")}
          ${rng("state_size", "Statustext (fährt auf, offen ...)", 30, 300, 5, "%")}
          ${rng("counter_size", "Zählerwert", 30, 300, 5, "%")}
          ${rng("button_size", "Beschriftung Auf / Zu / Stopp", 30, 300, 5, "%")}
          ${rng("preset_size", "Beschriftung der Prozent-Tasten", 30, 300, 5, "%")}`, false)}

        ${sec(6, "Farben", `
          <div class="hint">Ohne eigene Farbe übernimmt die Karte die Farben deines Home-Assistant-Designs.</div>
          <div id="colors"></div>`, false)}

        ${sec(7, "Rollos: Reihenfolge, Namen, ausblenden", `
          <div class="hint">Mit ▲ ▼ verschiebst du ein Rollo. Der Name darf leer bleiben (dann wird er automatisch gebildet).</div>
          <div id="list"></div>`)}
      </div>`;

    // Werte setzen (per Eigenschaft, nicht per HTML, damit Sonderzeichen sicher sind)
    const q = (k) => this.querySelector(`[data-k="${k}"]`);
    const showVal = (el) => { const v = this.querySelector(`#v_${el.dataset.k}`); if (v) v.textContent = `${el.value} ${el.dataset.unit}`; };
    this.querySelectorAll("[data-k]").forEach((el) => {
      const k = el.dataset.k;
      const v = c[k];
      if (el.type === "checkbox") el.checked = !!v;
      else if (k === "preset_values") el.value = parsePresets(v).join(", ");
      else el.value = String(v ?? "");
      if (el.type === "range") showVal(el);
      const handler = () => {
        let val;
        if (el.type === "checkbox") val = el.checked;
        else if (el.type === "range" || k === "columns") val = Number(el.value);
        else if (k === "preset_values") { const l = parsePresets(el.value); val = l.length ? l : undefined; }
        else val = el.value;
        if (el.type === "range") showVal(el);
        this._set(k, val);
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
      input.addEventListener("input", () => { const l = this._rollos(); l[i].name = input.value.trim(); this._saveRollos(l); });
      const eid = document.createElement("div");
      eid.className = "eid"; eid.textContent = item.entity;
      mid.append(input, eid);

      const vis = document.createElement("button");
      vis.className = "vis";
      vis.textContent = item.hidden ? "aus" : "an";
      vis.title = "Rollo in der Karte anzeigen / ausblenden";
      vis.addEventListener("click", () => { const l = this._rollos(); l[i].hidden = !l[i].hidden; this._saveRollos(l); this._renderList(); });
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
    description: "Alle Rollos der Siemens-LOGO!-Integration mit Position, Richtung, Tastern und festen Positionen.",
    preview: true,
  });
}
console.info(`%c LOGO-ROLLO-CARD %c ${LOGO_ROLLO_CARD_VERSION} `, "color:white;background:#00695c", "color:#00695c");
