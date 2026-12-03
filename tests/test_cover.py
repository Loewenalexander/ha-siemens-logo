"""Rollo-Test: simulierte LOGO! mit Zähler, Auf/Ab/Stopp-Tastern und Ausgängen."""

import asyncio
import threading
import time

import pytest
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.siemens_logo.const import DOMAIN

from .conftest import PORT

COUNTER = "VW1118"  # AM1
TOP = 150  # Zählerwert bei ganz auf (Zehntelsekunden: 15 s)


class FakeRollo(threading.Thread):
    """Verhält sich wie das LOGO!-Programm: Taste auf/ab (nochmal drücken = Stopp), Stopp-Eingang."""

    def __init__(self, memory, speed=50.0):
        super().__init__(daemon=True)
        self.m = memory
        self.speed = speed
        self.state = 0
        self.pos = 0.0
        self.prev = (0, 0, 0)
        self._halt = threading.Event()

    def run(self):
        last = time.monotonic()
        while not self._halt.is_set():
            now = time.monotonic()
            dt, last = now - last, now
            b = self.m[10]
            up, down, stop = (b >> 1) & 1, (b >> 2) & 1, (b >> 3) & 1
            pu, pd, ps = self.prev
            if up and not pu:
                self.state = 0 if self.state == 1 else 1
            if down and not pd:
                self.state = 0 if self.state == -1 else -1
            if stop and not ps:
                self.state = 0
            self.prev = (up, down, stop)
            if self.state:
                self.pos = max(0.0, min(float(TOP), self.pos + self.state * self.speed * dt))
                if self.pos <= 0 or self.pos >= TOP:
                    self.state = 0
            self.m[1118:1120] = int(self.pos).to_bytes(2, "big")
            q = self.m[1064] & ~0b11
            q |= (1 if self.state == 1 else 0) | (2 if self.state == -1 else 0)
            self.m[1064] = q
            time.sleep(0.01)

    def halt(self):
        self._halt.set()


def _cover_conf(variant):
    conf = {
        "id": "rollo1", "kind": "cover", "name": "Rollo", "address": COUNTER,
        "up_address": "V10.1", "down_address": "V10.2",
        "pos_closed": 0, "pos_open": TOP, "pulse_ms": 100, "signed": True,
    }
    if variant == "komfort":
        conf.update({"stop_address": "V10.3", "up_output": "V1064.0", "down_output": "V1064.1"})
    return conf


@pytest.fixture(params=["komfort", "minimal"])
async def rollo(hass, logo_memory, request):
    sim = FakeRollo(logo_memory)
    sim.start()
    entry = MockConfigEntry(
        domain=DOMAIN, title="LOGO!", unique_id=f"127.0.0.1:{PORT}",
        data={"host": "127.0.0.1", "port": PORT, "model": "0BA8",
              "local_tsap": "03.00", "remote_tsap": "02.00"},
        options={"scan_interval": 60, "entities": [_cover_conf(request.param)]},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    yield sim, entry
    await hass.config_entries.async_unload(entry.entry_id)
    sim.halt()


async def _refresh(hass, entry, times=2):
    for _ in range(times):
        await asyncio.sleep(0.3)
        await entry.runtime_data.coordinator.async_refresh()
    await hass.async_block_till_done()


async def _call(hass, service, **data):
    await hass.services.async_call(
        "cover", service, {"entity_id": "cover.logo_rollo", **data}, blocking=True
    )


async def test_open_close_stop(hass, rollo):
    sim, entry = rollo
    state = hass.states.get("cover.logo_rollo")
    assert state.state == "closed"
    assert state.attributes["current_position"] == 0

    # Auf
    await _call(hass, "open_cover")
    await _refresh(hass, entry)
    assert sim.state == 1
    assert hass.states.get("cover.logo_rollo").state == "opening"
    attrs = hass.states.get("cover.logo_rollo").attributes
    assert attrs["fahrtrichtung"] == "auf" and attrs["zaehler_trend"] == "steigt"
    assert isinstance(attrs["zaehlerwert"], int)

    # warten bis ganz auf
    await asyncio.sleep(3.0)
    await _refresh(hass, entry)
    state = hass.states.get("cover.logo_rollo")
    assert state.state == "open"
    assert state.attributes["current_position"] == 100

    # Zu, nach 1 s Stopp
    await _call(hass, "close_cover")
    await asyncio.sleep(1.0)
    await _call(hass, "stop_cover")
    await _refresh(hass, entry)
    assert sim.state == 0
    assert 20 < sim.pos < 140
    state = hass.states.get("cover.logo_rollo")
    assert state.state == "open"  # nicht ganz zu
    assert 10 < state.attributes["current_position"] < 95


async def test_reverse_while_moving(hass, rollo):
    sim, entry = rollo
    sim.pos = 75.0
    await entry.runtime_data.coordinator.async_refresh()
    await _call(hass, "close_cover")
    await _refresh(hass, entry)
    assert sim.state == -1
    # Richtungswechsel: erst stoppen, dann in die andere Richtung
    await _call(hass, "open_cover")
    await asyncio.sleep(0.3)
    assert sim.state == 1


async def test_set_position(hass, rollo):
    sim, entry = rollo
    await _call(hass, "set_cover_position", position=50)
    for _ in range(40):
        await asyncio.sleep(0.25)
        if sim.pos > 10 and sim.state == 0:
            break
    await _refresh(hass, entry)
    assert sim.state == 0
    assert 65 <= sim.pos <= 110  # Ziel: 75 von 150
    state = hass.states.get("cover.logo_rollo")
    assert state.state == "open"
    assert 40 <= state.attributes["current_position"] <= 75

    # Position 100 / 0 fährt bis zum Anschlag (LOGO! stoppt selbst)
    await _call(hass, "set_cover_position", position=100)
    await asyncio.sleep(2.5)
    assert sim.pos >= TOP


async def test_options_flow_add_cover(hass, logo_memory):
    entry = MockConfigEntry(
        domain=DOMAIN, title="LOGO!", unique_id=f"127.0.0.1:{PORT}",
        data={"host": "127.0.0.1", "port": PORT, "model": "0BA8",
              "local_tsap": "03.00", "remote_tsap": "02.00"},
        options={"scan_interval": 60, "entities": []},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    fid = result["flow_id"]
    result = await hass.config_entries.options.async_configure(fid, {"next_step_id": "add_entity"})
    result = await hass.config_entries.options.async_configure(fid, {"kind": "cover"})
    assert result["step_id"] == "add_cover"

    base = {"name": "Rollo", "address": "VW1118", "up_address": "V10.1", "down_address": "V10.2",
            "pos_closed": 0, "pos_open": 15, "pulse_ms": 500}
    result = await hass.config_entries.options.async_configure(fid, {**base, "up_address": "AI1"})
    assert result["errors"] == {"up_address": "bit_required"}
    result = await hass.config_entries.options.async_configure(fid, {**base, "address": "Q1"})
    assert result["errors"] == {"address": "analog_required"}
    result = await hass.config_entries.options.async_configure(fid, {**base, "pos_open": 0})
    assert result["errors"] == {"pos_open": "positions_equal"}
    result = await hass.config_entries.options.async_configure(
        fid, {**base, "stop_address": "V10.3", "up_output": "Q1", "down_output": "Q2"}
    )
    assert result["type"] is FlowResultType.MENU
    result = await hass.config_entries.options.async_configure(fid, {"next_step_id": "finish"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    conf = entry.options["entities"][0]
    assert conf["kind"] == "cover" and conf["address"] == "VW1118"
    assert conf["up_output"] == "V1064.0" and conf["down_output"] == "V1064.1"
    assert hass.states.get("cover.logo_rollo") is not None
