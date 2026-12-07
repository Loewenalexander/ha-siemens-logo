"""Mehrere Rollos fahren gleichzeitig: jedes muss in Echtzeit angezeigt werden."""

import asyncio

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.siemens_logo.const import DOMAIN

from .conftest import PORT
from .test_cover_single import TOP, FakeSingle


def _conf(rid, name, btn_bit, counter, q_bit):
    return {"id": rid, "kind": "cover", "name": name, "address": counter,
            "up_address": f"V10.{btn_bit}", "pos_closed": 0, "pos_open": TOP,
            "pulse_ms": 100, "signed": True,
            "up_output": f"V1064.{q_bit}", "down_output": f"V1064.{q_bit + 1}"}


async def test_all_moving_covers_update_live(hass, logo_memory):
    # Abfrage nur alle 60 s: ohne schnellen Takt bei Fahrt würde nichts aktualisiert
    a = FakeSingle(logo_memory, pos=0, next_dir=1, speed=30, btn=(10, 1), cnt=1118, q=(1064, 0))
    b = FakeSingle(logo_memory, pos=0, next_dir=1, speed=30, btn=(10, 3), cnt=1124, q=(1064, 2))
    c = FakeSingle(logo_memory, pos=0, next_dir=1, speed=30, btn=(10, 5), cnt=1130, q=(1064, 4))
    entry = MockConfigEntry(
        domain=DOMAIN, title="LOGO!", unique_id=f"127.0.0.1:{PORT}",
        data={"host": "127.0.0.1", "port": PORT, "model": "0BA8",
              "local_tsap": "03.00", "remote_tsap": "02.00"},
        options={"scan_interval": 60, "entities": [
            _conf("a", "Rollo A", 1, "VW1118", 0),
            _conf("b", "Rollo B", 3, "VW1124", 2),
            _conf("c", "Rollo C", 5, "VW1130", 4)]},
    )
    for s in (a, b, c):
        s.start()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    try:
        # A und B per Position (beobachtende Aufgaben), C ganz normal "Auf"
        await hass.services.async_call("cover", "set_cover_position", {"entity_id": "cover.logo_rollo_a", "position": 90}, blocking=True)
        await hass.services.async_call("cover", "set_cover_position", {"entity_id": "cover.logo_rollo_b", "position": 90}, blocking=True)
        await hass.services.async_call("cover", "open_cover", {"entity_id": "cover.logo_rollo_c"}, blocking=True)
        seen = {"a": [], "b": [], "c": []}
        for _ in range(8):
            await asyncio.sleep(0.5)
            for k in seen:
                st = hass.states.get(f"cover.logo_rollo_{k}")
                seen[k].append(st.attributes.get("current_position"))
        for k, values in seen.items():
            distinct = {v for v in values if v is not None}
            # laufend verändert, nicht erst am Ende
            assert len(distinct) >= 4, (k, values)
        # fährt noch: der Zustand ist "opening"
        assert hass.states.get("cover.logo_rollo_c").state in ("opening", "open")
    finally:
        await hass.config_entries.async_unload(entry.entry_id)
        for s in (a, b, c):
            s.halt()


async def test_plain_open_updates_live_without_watcher(hass, logo_memory):
    """Auch ein normales „Auf“ (ohne Positionsfahrt) wird live angezeigt, trotz langem Abfragetakt."""
    a = FakeSingle(logo_memory, pos=0, next_dir=1, speed=30, btn=(10, 1), cnt=1118, q=(1064, 0))
    entry = MockConfigEntry(
        domain=DOMAIN, title="LOGO!", unique_id=f"127.0.0.1:{PORT}",
        data={"host": "127.0.0.1", "port": PORT, "model": "0BA8",
              "local_tsap": "03.00", "remote_tsap": "02.00"},
        options={"scan_interval": 60, "entities": [_conf("a", "Rollo A", 1, "VW1118", 0)]},
    )
    a.start()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    try:
        await hass.services.async_call("cover", "open_cover", {"entity_id": "cover.logo_rollo_a"}, blocking=True)
        values = []
        for _ in range(6):
            await asyncio.sleep(0.5)
            values.append(hass.states.get("cover.logo_rollo_a").attributes.get("current_position"))
        assert len({v for v in values if v is not None}) >= 3, values
    finally:
        await hass.config_entries.async_unload(entry.entry_id)
        a.halt()
