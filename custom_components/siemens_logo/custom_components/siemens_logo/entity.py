"""Gemeinsame Basisklasse aller LOGO!-Entitäten."""

from __future__ import annotations

from typing import Any

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .address import VmAddress, decode, parse_address
from .const import (
    CONF_ADDRESS,
    CONF_FACTOR,
    CONF_ID,
    CONF_MODEL,
    CONF_NAME,
    CONF_SIGNED,
    DOMAIN,
)
from .coordinator import LogoCoordinator


class LogoEntity(CoordinatorEntity[LogoCoordinator]):
    """Basis: Name, eindeutige ID, Gerät und Zugriff auf Rohwerte."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: LogoCoordinator, entry, conf: dict[str, Any]) -> None:
        super().__init__(coordinator)
        self._conf = conf
        model = entry.data[CONF_MODEL]
        self._address: VmAddress = parse_address(conf[CONF_ADDRESS], model)
        self._model = model
        self._attr_name = conf[CONF_NAME]
        self._attr_unique_id = f"{entry.entry_id}_{conf[CONF_ID]}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Siemens",
            model=f"LOGO! {model}",
        )

    def _raw(self, address: VmAddress | None = None) -> int | None:
        """Rohwert einer Adresse aus dem letzten Lesevorgang."""
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.get((address or self._address).key)

    @property
    def available(self) -> bool:
        """Nur verfügbar, wenn die Adresse gelesen werden konnte."""
        return super().available and self._raw() is not None

    @property
    def _factor(self) -> float:
        return float(self._conf.get(CONF_FACTOR, 1.0))

    @property
    def _signed(self) -> bool:
        return bool(self._conf.get(CONF_SIGNED, True))

    def _scaled_value(self) -> float | int | None:
        """Rohwert mit Vorzeichen und Faktor."""
        raw = self._raw()
        if raw is None:
            return None
        value = decode(raw, self._address, self._signed)
        factor = self._factor
        if factor == 1.0:
            return value
        return round(value * factor, 6)
