"""Einzeltaster-Rollo: ein Taster, Folge Ab -> Stopp -> Auf -> Stopp."""

import asyncio
import threading
import time

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.siemens_logo.const import DOMAIN

from .conftest import PORT

TOP = 150


class FakeSingle(threading.Thread):
    """Ein Taster (V10.1). Jeder Druck: laufend -> Stopp, stehend -> Start in `next_dir`."""

    def __init__(self, memory, pos=0.0, next_dir=1, speed=50.0, btn=(10, 1), cnt=1118, q=(1064, 0)):
        super().__init__(daemon=True)
        self.m, self.pos, self.next_dir, self.speed = memory, float(pos), next_dir, speed
        self.btn, self.cnt, self.q = btn, cnt, q
        self.state = 0
        self.presses = 0
        self.prev = 0
        self._halt = threading.Event()

    def run(self):
        last = time.monotonic()
        while not self._halt.is_set():
            now = time.monotonic()
            dt, last = now - last, now
            btn = (self.m[self.btn[0]] >> self.btn[1]) & 1
            if btn and not self.prev:
                self.presses += 1
                if self.state:
                    self.next_dir, self.state = -self.state, 0
                else:
                    self.state = self.next_dir
            self.prev = btn
            if self.state:
                self.pos = max(0.0, min(float(TOP), self.pos + self.state * self.speed * dt))
                if self.pos <= 0 or self.pos >= TOP:
                    self.next_dir, self.state = -self.state, 0
            self.m[self.cnt:self.cnt + 2] = int(self.pos).to_bytes(2, "big")
            qb, qbit = self.q
            v = self.m[qb] & ~(0b11 << qbit)
            v |= ((1 if self.state == 1 else 0) | (2 if self.state == -1 else 0)) << qbit
            self.m[qb] = v
            time.sleep(0.01)

    def halt(self):
        self._halt.set()


async def _setup(hass, logo_memory, sim, outputs):
    conf = {"id": "r1", "kind": "cover", "name": "Rollo", "address": "VW1118",
            "up_address": "V10.1", "pos_closed": 0, "pos_open": TOP,
            "pulse_ms": 100, "signed": True}
    if outputs:
        conf.update({"up_output": "V1064.0", "down_output": "V1064.1"})
    entry = MockConfigEntry(
        domain=DOMAIN, title="LOGO!", unique_id=f"127.0.0.1:{PORT}",
        data={"host": "127.0.0.1", "port": PORT, "model": "0BA8",
              "local_tsap": "03.00", "remote_tsap": "02.00"},
        options={"scan_interval": 60, "entities": [conf]},
    )
    sim.start()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _call(hass, service, **data):
    await hass.services.async_call(
        "cover", service, {"entity_id": "cover.logo_rollo", **data}, blocking=True
    )


async def _refresh(hass, entry):
    await asyncio.sleep(0.3)
    await entry.runtime_data.coordinator.async_refresh()
    await hass.async_block_till_done()


@pytest.mark.parametrize("outputs", [True, False])
async def test_single_button_sequence(hass, logo_memory, outputs):
    sim = FakeSingle(logo_memory, pos=0, next_dir=1)
    entry = await _setup(hass, logo_memory, sim, outputs)
    try:
        await _call(hass, "open_cover")
        await asyncio.sleep(1.0)
        assert sim.state == 1
        # Schließen während der Fahrt nach oben: Stopp + nächster Druck fährt runter
        await _call(hass, "close_cover")
        await asyncio.sleep(0.3)
        assert sim.state == -1
        # Stopp
        await _call(hass, "stop_cover")
        await asyncio.sleep(0.3)
        assert sim.state == 0
        pos = sim.pos
        assert 0 < pos < TOP
        # Auf nach Stopp: Reihenfolge war Ab -> Stopp, nächste Fahrt ist Auf (ein Druck)
        presses = sim.presses
        await _call(hass, "open_cover")
        await asyncio.sleep(0.3)
        assert sim.state == 1
        assert sim.presses == presses + 1
        await asyncio.sleep(3.0)
        await _refresh(hass, entry)
        await _refresh(hass, entry)  # ohne Ausgänge braucht "steht" zwei Abfragen
        assert hass.states.get("cover.logo_rollo").state == "open"
        # Schon ganz auf: kein Tastendruck
        presses = sim.presses
        await _call(hass, "open_cover")
        await asyncio.sleep(0.3)
        assert sim.presses == presses
    finally:
        await hass.config_entries.async_unload(entry.entry_id)
        sim.halt()


@pytest.mark.parametrize("outputs", [True, False])
async def test_single_button_wrong_guess(hass, logo_memory, outputs):
    """Rollo steht in der Mitte, der nächste Druck würde runter fahren – wir wollen aber auf."""
    sim = FakeSingle(logo_memory, pos=75, next_dir=-1)
    entry = await _setup(hass, logo_memory, sim, outputs)
    try:
        await _call(hass, "open_cover")
        await asyncio.sleep(1.5)
        assert sim.state == 1  # korrigiert: Stopp, dann Auf
    finally:
        await hass.config_entries.async_unload(entry.entry_id)
        sim.halt()


async def test_single_button_set_position(hass, logo_memory):
    sim = FakeSingle(logo_memory, pos=0, next_dir=1)
    entry = await _setup(hass, logo_memory, sim, True)
    try:
        await _call(hass, "set_cover_position", position=50)
        for _ in range(40):
            await asyncio.sleep(0.25)
            if sim.pos > 10 and sim.state == 0:
                break
        assert sim.state == 0
        assert 65 <= sim.pos <= 110
    finally:
        await hass.config_entries.async_unload(entry.entry_id)
        sim.halt()


@pytest.mark.parametrize("outputs", [True, False])
async def test_single_button_continue_same_direction(hass, logo_memory, outputs):
    """Zu fahren, Stopp, wieder Zu: Der Taster müsste dreimal gedrückt werden (Auf-Start, Stopp, Ab)."""
    sim = FakeSingle(logo_memory, pos=TOP, next_dir=-1)
    entry = await _setup(hass, logo_memory, sim, outputs)
    try:
        await _call(hass, "close_cover")
        await asyncio.sleep(0.8)
        assert sim.state == -1
        await _call(hass, "stop_cover")
        await asyncio.sleep(0.3)
        assert sim.state == 0 and sim.next_dir == 1  # nächster Druck würde auffahren
        stopped_at, presses = sim.pos, sim.presses
        await _call(hass, "close_cover")
        await asyncio.sleep(0.5)
        assert sim.state == -1
        assert sim.presses == presses + 3
        assert sim.pos > stopped_at - 100  # nur kurz in die falsche Richtung bewegt
    finally:
        await hass.config_entries.async_unload(entry.entry_id)
        sim.halt()
