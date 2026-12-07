"""Schnell hintereinander gedrückte Tasten: der letzte Befehl gewinnt, die alten verfallen."""

import asyncio

import pytest

from .test_cover_single import TOP, FakeSingle, _call, _setup


async def _burst(hass, calls, gap=0.05):
    """Befehle in kurzem Abstand abschicken, ohne auf die vorherigen zu warten."""
    tasks = []
    for service, data in calls:
        tasks.append(asyncio.create_task(_call(hass, service, **data)))
        await asyncio.sleep(gap)
    await asyncio.gather(*tasks)


async def _settle(sim, seconds=6.0):
    end = asyncio.get_running_loop().time() + seconds
    while asyncio.get_running_loop().time() < end:
        await asyncio.sleep(0.25)
        if sim.state == 0 and asyncio.get_running_loop().time() > end - seconds + 2.5:
            return


@pytest.mark.parametrize("outputs", [True, False])
async def test_last_position_command_wins(hass, logo_memory, outputs):
    """Auf, Zu, 50 %, 25 % direkt nacheinander: am Ende steht das Rollo bei 25 %."""
    sim = FakeSingle(logo_memory, pos=TOP * 0.8, next_dir=-1)
    entry = await _setup(hass, logo_memory, sim, outputs)
    try:
        await _burst(hass, [
            ("open_cover", {}), ("close_cover", {}),
            ("set_cover_position", {"position": 50}), ("set_cover_position", {"position": 25}),
        ])
        await _settle(sim, 12)
        assert sim.state == 0
        assert abs(sim.pos / TOP * 100 - 25) <= 12
        stop_pos = sim.pos
        await asyncio.sleep(1.0)
        assert sim.pos == stop_pos  # nichts läuft nach
    finally:
        await hass.config_entries.async_unload(entry.entry_id)
        sim.halt()


async def test_stop_after_burst_stops(hass, logo_memory):
    """Position starten und gleich Stopp: Rollo steht und startet nicht mehr von selbst."""
    sim = FakeSingle(logo_memory, pos=0, next_dir=1)
    entry = await _setup(hass, logo_memory, sim, True)
    try:
        await _burst(hass, [("set_cover_position", {"position": 80}), ("stop_cover", {})], gap=0.6)
        await asyncio.sleep(1.5)
        assert sim.state == 0
        pos = sim.pos
        await asyncio.sleep(1.0)
        assert sim.pos == pos
    finally:
        await hass.config_entries.async_unload(entry.entry_id)
        sim.halt()


async def test_position_while_moving_replaces_target(hass, logo_memory):
    """Neue Zielposition während der Fahrt ersetzt die alte (kein Doppel-Stopp)."""
    sim = FakeSingle(logo_memory, pos=0, next_dir=1, speed=40)
    entry = await _setup(hass, logo_memory, sim, True)
    try:
        await _call(hass, "set_cover_position", position=90)
        await asyncio.sleep(1.0)
        assert sim.state == 1
        await _call(hass, "set_cover_position", position=40)  # liegt noch voraus: weiterfahren, bei 40 stoppen
        await _settle(sim, 12)
        assert sim.state == 0
        assert abs(sim.pos / TOP * 100 - 40) <= 12
    finally:
        await hass.config_entries.async_unload(entry.entry_id)
        sim.halt()
