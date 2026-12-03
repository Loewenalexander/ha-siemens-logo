"""Taster: setzt ein Bit kurz auf 1 und danach wieder auf 0 (wie ein Tastendruck)."""

from __future__ import annotations

import asyncio

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import LogoConfigEntry
from .const import CONF_ENTITIES, CONF_KIND, CONF_PULSE_MS, DEFAULT_PULSE_MS, KIND_BUTTON
from .entity import LogoEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LogoConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Taster anlegen."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities(
        LogoButton(coordinator, entry, conf)
        for conf in entry.options.get(CONF_ENTITIES, [])
        if conf[CONF_KIND] == KIND_BUTTON
    )


class LogoButton(LogoEntity, ButtonEntity):
    """Impuls auf ein Bit der LOGO!."""

    async def async_press(self) -> None:
        pulse = float(self._conf.get(CONF_PULSE_MS, DEFAULT_PULSE_MS)) / 1000
        await self.coordinator.async_write_raw(self._address, 1)
        try:
            await asyncio.sleep(pulse)
        finally:
            # Das Bit muss auch bei Abbruch wieder zurückgesetzt werden
            await self.coordinator.async_write_raw(self._address, 0)
