"""Zahlenwerte: einen Analogwert in die LOGO! schreiben (z. B. Sollwert)."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import LogoConfigEntry
from .address import encode
from .const import (
    CONF_ENTITIES,
    CONF_KIND,
    CONF_MAX,
    CONF_MIN,
    CONF_STEP,
    CONF_UNIT,
    KIND_NUMBER,
)
from .entity import LogoEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LogoConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Zahlenfelder anlegen."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities(
        LogoNumber(coordinator, entry, conf)
        for conf in entry.options.get(CONF_ENTITIES, [])
        if conf[CONF_KIND] == KIND_NUMBER
    )


class LogoNumber(LogoEntity, NumberEntity):
    """Ein Wort (16 Bit) der LOGO!, les- und schreibbar."""

    _attr_mode = NumberMode.BOX

    def __init__(self, coordinator, entry, conf) -> None:
        super().__init__(coordinator, entry, conf)
        self._attr_native_unit_of_measurement = conf.get(CONF_UNIT) or None
        self._attr_native_min_value = float(conf.get(CONF_MIN, 0))
        self._attr_native_max_value = float(conf.get(CONF_MAX, 1000))
        self._attr_native_step = float(conf.get(CONF_STEP, 1))

    @property
    def native_value(self) -> float | int | None:
        return self._scaled_value()

    async def async_set_native_value(self, value: float) -> None:
        raw_value = round(value / self._factor)
        try:
            raw = encode(raw_value, self._address, self._signed)
        except ValueError as err:
            raise ServiceValidationError(str(err)) from err
        await self.coordinator.async_write_raw(self._address, raw)
