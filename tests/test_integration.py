"""Ende-zu-Ende-Test gegen eine simulierte LOGO! (snap7-Server)."""

from pytest_homeassistant_custom_component.common import MockConfigEntry
from homeassistant.helpers import entity_registry as er
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.data_entry_flow import FlowResultType

from custom_components.siemens_logo.const import DOMAIN

from .conftest import PORT

USER_INPUT = {
    "name": "LOGO!",
    "host": "127.0.0.1",
    "port": PORT,
    "model": "0BA8",
    "local_tsap": "03.00",
    "remote_tsap": "02.00",
}


async def _menu(hass, flow_id, step):
    return await hass.config_entries.options.async_configure(flow_id, {"next_step_id": step})


async def test_full_flow(hass, logo_memory):
    # --- Einrichtung ---------------------------------------------------
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER_INPUT)
    assert result["type"] is FlowResultType.CREATE_ENTRY, result
    entry = result["result"]
    await hass.async_block_till_done()

    # --- Werte anlegen (Optionen) ----------------------------------------
    # Zustand der simulierten LOGO!: Q1 und Q3 an, AI1 = 215, AM1 = -5
    logo_memory[1064] = 0b00000101
    logo_memory[1032:1034] = (215).to_bytes(2, "big")
    logo_memory[1118:1120] = (-5 & 0xFFFF).to_bytes(2, "big")

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.MENU
    flow_id = result["flow_id"]

    # Schnellanlage Q1..Q4
    result = await _menu(hass, flow_id, "add_range")
    result = await hass.config_entries.options.async_configure(
        flow_id, {"group": "Q", "first": 1, "last": 4}
    )
    assert result["type"] is FlowResultType.MENU

    # Schalter V10.1 mit Rückmeldung Q1
    result = await _menu(hass, flow_id, "add_entity")
    result = await hass.config_entries.options.async_configure(flow_id, {"kind": "switch"})
    assert result["step_id"] == "add_switch"
    result = await hass.config_entries.options.async_configure(
        flow_id, {"name": "Schalter", "address": "V10.1", "state_address": "Q1"}
    )
    assert result["type"] is FlowResultType.MENU

    # Taster V10.2
    result = await _menu(hass, flow_id, "add_entity")
    result = await hass.config_entries.options.async_configure(flow_id, {"kind": "button"})
    result = await hass.config_entries.options.async_configure(
        flow_id, {"name": "Taster", "address": "10.2", "pulse_ms": 50}
    )

    # Sensor AI1 (Faktor 0,1) und AM1 (vorzeichenbehaftet)
    result = await _menu(hass, flow_id, "add_entity")
    result = await hass.config_entries.options.async_configure(flow_id, {"kind": "sensor"})
    result = await hass.config_entries.options.async_configure(
        flow_id, {"name": "Temperatur", "address": "AI1", "unit": "°C", "factor": 0.1, "signed": True}
    )
    result = await _menu(hass, flow_id, "add_entity")
    result = await hass.config_entries.options.async_configure(flow_id, {"kind": "sensor"})
    result = await hass.config_entries.options.async_configure(
        flow_id, {"name": "Merker analog", "address": "AM1", "factor": 1.0, "signed": True}
    )

    # Zahleneingabe VW20
    result = await _menu(hass, flow_id, "add_entity")
    result = await hass.config_entries.options.async_configure(flow_id, {"kind": "number"})
    result = await hass.config_entries.options.async_configure(
        flow_id,
        {
            "name": "Sollwert", "address": "VW20", "unit": "°C", "factor": 0.1,
            "signed": True, "min": 0, "max": 50, "step": 0.5,
        },
    )
    assert result["type"] is FlowResultType.MENU

    # Fehlerfälle
    result = await _menu(hass, flow_id, "add_entity")
    result = await hass.config_entries.options.async_configure(flow_id, {"kind": "binary_sensor"})
    result = await hass.config_entries.options.async_configure(
        flow_id, {"name": "Fehler", "address": "AI1"}
    )
    assert result["errors"] == {"address": "bit_required"}
    result = await hass.config_entries.options.async_configure(
        flow_id, {"name": "Fehler", "address": "quatsch"}
    )
    assert result["errors"] == {"address": "invalid_address"}
    result = await hass.config_entries.options.async_configure(
        flow_id, {"name": "Okay", "address": "M1"}
    )
    assert result["type"] is FlowResultType.MENU

    # Speichern
    result = await _menu(hass, flow_id, "finish")
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert len(entry.options["entities"]) == 4 + 1 + 1 + 2 + 1 + 1

    # --- Zustände ------------------------------------------------------
    states = {s.name: s for s in hass.states.async_all() if s.entity_id.split(".")[0] != "persistent_notification"}
    assert states["LOGO! Q1"].state == "on"
    assert states["LOGO! Q2"].state == "off"
    assert states["LOGO! Q3"].state == "on"
    assert states["LOGO! Temperatur"].state == "21.5"
    assert states["LOGO! Merker analog"].state == "-5"
    assert states["LOGO! Schalter"].state == "on"  # Rückmeldung = Q1

    # --- Schreiben -----------------------------------------------------
    writes = []
    connection = entry.runtime_data.connection
    original = connection.write_value

    def spy(address, raw):
        writes.append((address.key, raw))
        return original(address, raw)

    connection.write_value = spy

    ids = {s.name: s.entity_id for s in hass.states.async_all()}

    await hass.services.async_call("switch", "turn_on", {"entity_id": ids["LOGO! Schalter"]}, blocking=True)
    assert logo_memory[10] & 0b10
    await hass.services.async_call("switch", "turn_off", {"entity_id": ids["LOGO! Schalter"]}, blocking=True)
    assert not logo_memory[10] & 0b10

    await hass.services.async_call("button", "press", {"entity_id": ids["LOGO! Taster"]}, blocking=True)
    assert ("V10.2", 1) in writes and writes[-1] == ("V10.2", 0)
    assert not logo_memory[10] & 0b100

    await hass.services.async_call(
        "number", "set_value", {"entity_id": ids["LOGO! Sollwert"], "value": 21.5}, blocking=True
    )
    assert int.from_bytes(logo_memory[20:22], "big") == 215
    await hass.services.async_call(
        "number", "set_value", {"entity_id": ids["LOGO! Sollwert"], "value": 0.5}, blocking=True
    )
    assert int.from_bytes(logo_memory[20:22], "big") == 5

    # Änderung in der LOGO! wird beim nächsten Abfragen sichtbar
    logo_memory[1064] = 0b00000010
    await entry.runtime_data.coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(ids["LOGO! Q1"]).state == "off"
    assert hass.states.get(ids["LOGO! Q2"]).state == "on"

    # --- Entfernen & Entladen ------------------------------------------------
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await _menu(hass, result["flow_id"], "remove_entity")
    victim = next(e["id"] for e in entry.options["entities"] if e["name"] == "Okay")
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"remove": [victim]})
    result = await _menu(hass, result["flow_id"], "finish")
    await hass.async_block_till_done()
    assert all(e["name"] != "Okay" for e in entry.options["entities"])

    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_cannot_connect(hass):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**USER_INPUT, "port": 1103}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}


async def test_invalid_tsap(hass):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**USER_INPUT, "local_tsap": "xyz"}
    )
    assert result["errors"] == {"base": "invalid_tsap"}


async def test_duplicate_aborts(hass, logo_memory):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    await hass.config_entries.flow.async_configure(result["flow_id"], USER_INPUT)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER_INPUT)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_edit_and_delete_single(hass, logo_memory):
    """Einen Wert ändern (ID bleibt) und einen einzeln löschen; die anderen bleiben."""
    entry = MockConfigEntry(domain=DOMAIN, data=dict(USER_INPUT),
        options={"scan_interval": 1, "entities": [
            {"id": "aaaa1111", "kind": "binary_sensor", "name": "Eins", "address": "V1064.0", "label": "Q1"},
            {"id": "bbbb2222", "kind": "binary_sensor", "name": "Zwei", "address": "V1064.1", "label": "Q2"},
            {"id": "cccc3333", "kind": "binary_sensor", "name": "Drei", "address": "V1064.2", "label": "Q3"},
        ]}, unique_id=f"127.0.0.1:{PORT}")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await _menu(hass, result["flow_id"], "edit_entity")
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"entity": "bbbb2222"})
    assert result["step_id"] == "edit_form"
    # Ändern: neuer Name, andere Adresse -> gleiche ID
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"name": "Zwei neu", "address": "Q4", "delete": False})
    assert result["type"] == "menu"
    # Falsche Adresse -> Fehler, Formular bleibt
    result = await _menu(hass, result["flow_id"], "edit_entity")
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"entity": "cccc3333"})
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"name": "Drei", "address": "ZZ9", "delete": False})
    assert result["errors"]
    # Einzeln löschen
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"name": "Drei", "address": "Q3", "delete": True})
    result = await _menu(hass, result["flow_id"], "finish")
    await hass.async_block_till_done()

    ents = {e["id"]: e for e in entry.options["entities"]}
    assert set(ents) == {"aaaa1111", "bbbb2222"}
    # Restbestand muss auch aus der Entitätenliste verschwunden sein
    registry = er.async_get(hass)
    uids = {r.unique_id for r in er.async_entries_for_config_entry(registry, entry.entry_id)}
    assert uids == {f"{entry.entry_id}_aaaa1111", f"{entry.entry_id}_bbbb2222"}
    assert ents["bbbb2222"]["name"] == "Zwei neu" and ents["bbbb2222"]["address"] == "V1064.3"
