"""Sensoren: Analogwerte der LOGO! (nur lesen)."""

from __future__ import annotations

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import LogoConfigEntry
from .const import CONF_ENTITIES, CONF_KIND, CONF_UNIT, KIND_SENSOR
from .entity import LogoEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LogoConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Sensoren anlegen."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities(
        LogoSensor(coordinator, entry, conf)
        for conf in entry.options.get(CONF_ENTITIES, [])
        if conf[CONF_KIND] == KIND_SENSOR
    )


class LogoSensor(LogoEntity, SensorEntity):
    """Ein Zahlenwert der LOGO! (z. B. AI1 oder AM1)."""

    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator, entry, conf) -> None:
        super().__init__(coordinator, entry, conf)
        self._attr_native_unit_of_measurement = conf.get(CONF_UNIT) or None

    @property
    def native_value(self) -> float | int | None:
        return self._scaled_value()
