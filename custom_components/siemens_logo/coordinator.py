"""Daten-Koordinator: liest alle konfigurierten Adressen in einem Rutsch."""

from __future__ import annotations

import asyncio
from datetime import timedelta
import logging
import time

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .address import VmAddress
from .connection import LogoConnection, LogoConnectionError
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

FAST_INTERVAL = 1.0  # Sekunden: schneller Abfragetakt, solange ein Rollo fährt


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
        self._base_interval = timedelta(seconds=interval)
        self._moving: set[str] = set()
        self._fresh_lock = asyncio.Lock()
        self._fresh_at = 0.0

    async def _async_update_data(self) -> dict[str, int | None]:
        try:
            data = await self.hass.async_add_executor_job(
                self.connection.read_many, self._addresses
            )
        except LogoConnectionError as err:
            raise UpdateFailed(str(err)) from err
        self._fresh_at = time.monotonic()
        return data

    async def async_read_fresh(self, max_age: float = 0.2) -> dict[str, int | None] | None:
        """Alle Adressen sofort lesen (für Positionsfahrten).

        Mehrere gleichzeitig fahrende Rollos teilen sich eine Abfrage. Der normale Abfragetakt
        wird dabei nicht verschoben (``async_set_updated_data`` würde ihn zurücksetzen und die
        Anzeige der anderen Rollos einfrieren).
        """
        async with self._fresh_lock:
            if self.data is not None and time.monotonic() - self._fresh_at < max_age:
                return self.data
            try:
                data = await self.hass.async_add_executor_job(
                    self.connection.read_many, self._addresses
                )
            except LogoConnectionError as err:
                _LOGGER.debug("Sofort-Lesen fehlgeschlagen: %s", err)
                return None
            self._fresh_at = time.monotonic()
            self.data = data
            self.async_update_listeners()
            return data

    def set_moving(self, key: str, moving: bool) -> None:
        """Solange irgendein Rollo fährt, wird schneller abgefragt (Anzeige in Echtzeit)."""
        was_fast = bool(self._moving)
        if moving:
            self._moving.add(key)
        else:
            self._moving.discard(key)
        is_fast = bool(self._moving)
        if is_fast == was_fast:
            return
        base = self._base_interval
        self.update_interval = min(base, timedelta(seconds=FAST_INTERVAL)) if is_fast else base
        # Den schon laufenden Zeitgeber neu setzen, damit der neue Takt gleich gilt
        # (sonst würde noch bis zum Ablauf des alten Intervalls gewartet).
        reschedule = getattr(self, "_schedule_refresh", None)
        if reschedule is not None:
            reschedule()

    async def async_write_raw(self, address: VmAddress, raw: int) -> None:
        """Rohwert in die LOGO! schreiben und den Zustand sofort übernehmen."""
        try:
            await self.hass.async_add_executor_job(
                self.connection.write_value, address, raw
            )
        except LogoConnectionError as err:
            raise HomeAssistantError(str(err)) from err
        if self.data is not None:
            self.data = {**self.data, address.key: raw}
            self.async_update_listeners()
        await self.async_request_refresh()
