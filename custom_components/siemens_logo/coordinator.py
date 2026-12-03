"""Daten-Koordinator: liest alle konfigurierten Adressen in einem Rutsch."""

from __future__ import annotations

from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .address import VmAddress
from .connection import LogoConnection, LogoConnectionError
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


class LogoCoordinator(DataUpdateCoordinator[dict[str, int | None]]):
    """Liest zyklisch den VM-Speicher der LOGO!."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        connection: LogoConnection,
        addresses: list[VmAddress],
        interval: int,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {entry.title}",
            update_interval=timedelta(seconds=interval),
        )
        self.connection = connection
        self._addresses = addresses

    async def _async_update_data(self) -> dict[str, int | None]:
        try:
            return await self.hass.async_add_executor_job(
                self.connection.read_many, self._addresses
            )
        except LogoConnectionError as err:
            raise UpdateFailed(str(err)) from err

    async def async_write_raw(self, address: VmAddress, raw: int) -> None:
        """Rohwert in die LOGO! schreiben und den Zustand sofort übernehmen."""
        try:
            await self.hass.async_add_executor_job(
                self.connection.write_value, address, raw
            )
        except LogoConnectionError as err:
            raise HomeAssistantError(str(err)) from err
        if self.data is not None:
            self.async_set_updated_data({**self.data, address.key: raw})
        await self.async_request_refresh()
