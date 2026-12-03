"""Schalter: ein Bit der LOGO! ein-/ausschalten (z. B. Netzwerkeingang)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import LogoConfigEntry
from .address import parse_address
from .const import CONF_ENTITIES, CONF_KIND, CONF_STATE_ADDRESS, KIND_SWITCH
from .entity import LogoEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LogoConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Schalter anlegen."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities(
        LogoSwitch(coordinator, entry, conf)
        for conf in entry.options.get(CONF_ENTITIES, [])
        if conf[CONF_KIND] == KIND_SWITCH
    )


class LogoSwitch(LogoEntity, SwitchEntity):
    """Schreibt ein Bit; gelesen wird dasselbe oder ein separates Rückmelde-Bit."""

    def __init__(self, coordinator, entry, conf) -> None:
        super().__init__(coordinator, entry, conf)
        state_text = conf.get(CONF_STATE_ADDRESS)
        self._state_address = (
            parse_address(state_text, self._model) if state_text else self._address
        )

    @property
    def available(self) -> bool:
        return self.coordinator.last_update_success and self._raw(self._state_address) is not None

    @property
    def is_on(self) -> bool | None:
        raw = self._raw(self._state_address)
        return None if raw is None else bool(raw)

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_write_raw(self._address, 1)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_write_raw(self._address, 0)
