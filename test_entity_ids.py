"""Prüft, dass die Entitäts-IDs aus dashboard_beispiel.yaml wirklich entstehen."""

from pathlib import Path

import yaml
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.siemens_logo.const import DOMAIN

from .conftest import PORT


def _conf(i, kind, name, address, **extra):
    return {"id": f"id{i}", "kind": kind, "name": name, "address": address, **extra}


async def test_dashboard_entities_exist(hass, logo_memory):
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="LOGO!",
        unique_id=f"127.0.0.1:{PORT}",
        data={
            "host": "127.0.0.1", "port": PORT, "model": "0BA8",
            "local_tsap": "03.00", "remote_tsap": "02.00",
        },
        options={
            "scan_interval": 2,
            "entities": [
                *[_conf(i, "binary_sensor", f"Q{i}", f"V1064.{i - 1}") for i in range(1, 5)],
                _conf(10, "switch", "Schalter", "V10.1"),
                _conf(11, "button", "Taster", "V10.2", pulse_ms=50),
                _conf(12, "sensor", "Analogeingang", "VW1032", factor=1.0, signed=True, unit=""),
                _conf(13, "number", "Sollwert", "VW3", factor=1.0, signed=True, unit="",
                      min=0, max=1000, step=1),
                _conf(14, "cover", "Rollo", "VW1118", up_address="V10.1", down_address="V10.2",
                      pos_closed=0, pos_open=15, pulse_ms=500, signed=True),
            ],
        },
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    text = (Path(__file__).parent.parent / "dashboard_beispiel.yaml").read_text()
    used = {line.split(":", 1)[1].strip() for line in text.splitlines()
            if line.strip().startswith(("entity:", "entity_id:", "- entity:"))
            or line.strip().startswith("- entity:")}
    used = {u for u in used if "." in u}
    assert used, "keine Entitäten im Dashboard gefunden"
    missing = [u for u in used if hass.states.get(u) is None]
    assert not missing, missing
