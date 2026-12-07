"""Binärsensoren: Eingänge, Ausgänge und Merker der LOGO! (nur lesen)."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import LogoConfigEntry
from .const import CONF_ENTITIES, CONF_KIND, KIND_BINARY_SENSOR
from .entity import LogoEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LogoConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Binärsensoren anlegen."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities(
        LogoBinarySensor(coordinator, entry, conf)
        for conf in entry.options.get(CONF_ENTITIES, [])
        if conf[CONF_KIND] == KIND_BINARY_SENSOR
    )


class LogoBinarySensor(LogoEntity, BinarySensorEntity):
    """Ein Bit der LOGO!."""

    @property
    def is_on(self) -> bool | None:
        raw = self._raw()
        return None if raw is None else bool(raw)
