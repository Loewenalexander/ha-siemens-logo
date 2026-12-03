/*
 * LOGO! Rollo-Karte für Home Assistant
 * Zeigt alle Rollos der Siemens-LOGO!-Integration (auch von mehreren LOGOs) gemeinsam an:
 * Name, Position in %, Fahrtrichtung, Zählerwert und zwei große Taster (Auf / Zu) nebeneinander.
 * Der Taster der aktuellen Fahrtrichtung wird zu „Stopp“.
 *
 * Minimal:
 *   type: custom:logo-rollo-card
 * Mit Optionen:
 *   type: custom:logo-rollo-card
 *   title: Rollos
 *   entities: [cover.wohnen_rollo, cover.kueche_rollo]   # leer = automatisch alle LOGO!-Rollos
 *   show_counter: true                                   # Zählerwert + Pfeil anzeigen
 *   columns: 1                                           # Spalten (Standard: automatisch)
 */
const LOGO_ROLLO_CARD_VERSION = "1.3.0";

class LogoRolloCard extends HTMLElement {
  setConfig(config) {
    if (config.entities && !Array.isArray(config.entities)) {
      throw new Error("'entities' muss eine Liste sein");
    }
    this._config = {
      title: "Rollos",
      show_counter: true,
      ...config,
    };
    this._built = false;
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

  // ---- Entitäten bestimmen -------------------------------------------------
  _entityIds() {
    const hass = this._hass;
    if (this._config.entities && this._config.entities.length) {
      return this._config.entities.map((e) => (typeof e === "string" ? e : e.entity));
    }
    const ids = Object.keys(hass.states).filter((id) => {
      if (!id.startsWith("cover.")) return false;
      const reg = hass.entities && hass.entities[id];
      return reg && reg.platform === "siemens_logo";
    });
    return ids.sort((a, b) => this._name(a).localeCompare(this._name(b), "de"));
  }

  _name(id) {
    const hass = this._hass;
    const conf = (this._config.entities || []).find((e) => typeof e === "object" && e.entity === id);
    if (conf && conf.name) return conf.name;
    const state = hass.states[id];
    let name = (state && state.attributes.friendly_name) || id;
    // Gerätename (z. B. "LOGO!" oder "LOGO2") vorne entfernen, damit nur der Raum übrig bleibt
    const reg = hass.entities && hass.entities[id];
    const dev = reg && reg.device_id && hass.devices && hass.devices[reg.device_id];
    const devName = dev && (dev.name_by_user || dev.name);
    if (devName && name.startsWith(devName + " ")) name = name.slice(devName.length + 1);
    return name;
  }

  // ---- Aufbau --------------------------------------------------------------
  _build() {
    const root = this.attachShadow ? this.shadowRoot || this.attachShadow({ mode: "open" }) : this;
    root.innerHTML = `
      <style>
        ha-card { padding: 12px 12px 4px; }
        .title { font-size: 1.2em; font-weight: 500; padding: 2px 4px 10px; }
        .grid { display: grid; gap: 12px; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); padding-bottom: 8px; }
        .grid.cols { grid-template-columns: repeat(var(--cols), 1fr); }
        .room { border: 1px solid var(--divider-color, #ddd); border-radius: 14px; padding: 10px 12px 12px; background: var(--card-background-color, #fff); }
        .head { display: flex; align-items: baseline; justify-content: space-between; gap: 8px; }
        .name { font-size: 1.05em; font-weight: 500; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .pct { font-size: 1.3em; font-weight: 600; font-variant-numeric: tabular-nums; }
        .sub { display: flex; justify-content: space-between; color: var(--secondary-text-color, #666); font-size: 0.85em; min-height: 1.3em; margin-top: 2px; }
        .bar { position: relative; height: 12px; border-radius: 6px; background: var(--divider-color, #e0e0e0); margin: 8px 0 10px; overflow: hidden; }
        .fill { position: absolute; inset: 0 auto 0 0; width: 0; background: var(--primary-color, #03a9f4); border-radius: 6px; transition: width .4s ease; }
        .bar.moving .fill { background-image: repeating-linear-gradient(45deg, rgba(255,255,255,.25) 0 8px, transparent 8px 16px); background-color: var(--primary-color, #03a9f4); }
        .btns { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
        button { font: inherit; font-size: 1.05em; font-weight: 500; min-height: 52px; border: 0; border-radius: 12px; cursor: pointer;
                 background: var(--secondary-background-color, #eee); color: var(--primary-text-color, #222); -webkit-tap-highlight-color: transparent; }
        button:active { filter: brightness(.9); }
        button.active { background: var(--primary-color, #03a9f4); color: var(--text-primary-color, #fff); }
        button:disabled { opacity: .4; cursor: default; }
        .unavail { opacity: .55; }
        .empty { padding: 12px 4px 16px; color: var(--secondary-text-color, #666); }
      </style>
      <ha-card>
        ${this._config.title ? `<div class="title"></div>` : ""}
        <div class="grid"></div>
      </ha-card>`;
    this._root = root;
    const titleEl = root.querySelector(".title");
    if (titleEl) titleEl.textContent = this._config.title;
    this._grid = root.querySelector(".grid");
    if (this._config.columns) {
      this._grid.classList.add("cols");
      this._grid.style.setProperty("--cols", String(this._config.columns));
    }
    this._built = true;
  }

  _makeRow(id) {
    const el = document.createElement("div");
    el.className = "room";
    el.innerHTML = `
      <div class="head"><span class="name"></span><span class="pct"></span></div>
      <div class="sub"><span class="state"></span><span class="counter"></span></div>
      <div class="bar"><div class="fill"></div></div>
      <div class="btns">
        <button class="up"><span class="ic">▲</span> <span class="lbl">Auf</span></button>
        <button class="down"><span class="ic">▼</span> <span class="lbl">Zu</span></button>
      </div>`;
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
    let service;
    if (moving === direction) service = "stop_cover"; // Taster der laufenden Richtung = Stopp
    else service = direction > 0 ? "open_cover" : "close_cover";
    this._hass.callService("cover", service, { entity_id: id });
  }

  // ---- Anzeige aktualisieren -------------------------------------------------
  _update() {
    if (!this._hass || !this._config) return;
    if (!this._built) this._build();
    const ids = this._entityIds();
    const key = ids.join("|");
    if (key !== this._key) {
      this._key = key;
      this._ids = ids;
      this._grid.innerHTML = "";
      this._rows.clear();
      if (!ids.length) {
        const e = document.createElement("div");
        e.className = "empty";
        e.textContent = "Keine Rollos der LOGO!-Integration gefunden. Lege zuerst ein Rollo an (Einstellungen → Geräte & Dienste → Siemens LOGO!).";
        this._grid.appendChild(e);
      }
      for (const id of ids) {
        const row = this._makeRow(id);
        this._rows.set(id, row);
        this._grid.appendChild(row.el);
      }
    }
    for (const [id, row] of this._rows) this._updateRow(id, row);
  }

  _updateRow(id, row) {
    const state = this._hass.states[id];
    row.name.textContent = this._name(id);
    if (!state || state.state === "unavailable" || state.state === "unknown") {
      row.el.classList.add("unavail");
      row.pct.textContent = "–";
      row.state.textContent = "nicht verfügbar";
      row.counter.textContent = "";
      row.fill.style.width = "0";
      row.bar.classList.remove("moving");
      row.up.disabled = row.down.disabled = true;
      return;
    }
    row.el.classList.remove("unavail");
    row.up.disabled = row.down.disabled = false;

    const a = state.attributes;
    const pos = typeof a.current_position === "number" ? a.current_position : null;
    const opening = state.state === "opening";
    const closing = state.state === "closing";

    row.pct.textContent = pos === null ? "–" : `${Math.round(pos)} %`;
    row.fill.style.width = pos === null ? "0" : `${Math.max(0, Math.min(100, pos))}%`;
    row.bar.classList.toggle("moving", opening || closing);

    let text;
    if (opening) text = "▲ fährt auf";
    else if (closing) text = "▼ fährt zu";
    else if (pos === null) text = state.state;
    else if (pos <= 0) text = "zu";
    else if (pos >= 100) text = "offen";
    else text = "teilweise offen";
    row.state.textContent = text;

    // Zählerwert mit Trend (steigt / fällt)
    let counter = "";
    if (this._config.show_counter && a.zaehlerwert !== undefined && a.zaehlerwert !== null) {
      const arrow = a.zaehler_trend === "steigt" ? " ↑" : a.zaehler_trend === "fällt" ? " ↓" : "";
      counter = `Zähler ${a.zaehlerwert}${arrow}`;
    }
    row.counter.textContent = counter;

    row.up.classList.toggle("active", opening);
    row.down.classList.toggle("active", closing);
    row.up.querySelector(".ic").textContent = opening ? "■" : "▲";
    row.up.querySelector(".lbl").textContent = opening ? "Stopp" : "Auf";
    row.down.querySelector(".ic").textContent = closing ? "■" : "▼";
    row.down.querySelector(".lbl").textContent = closing ? "Stopp" : "Zu";
  }
}

if (!customElements.get("logo-rollo-card")) {
  customElements.define("logo-rollo-card", LogoRolloCard);
}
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
