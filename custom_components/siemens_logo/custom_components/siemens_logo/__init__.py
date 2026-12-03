"""Siemens LOGO! – Integration über das S7-Protokoll (Port 102)."""

from __future__ import annotations

from dataclasses import dataclass
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT, Platform
from homeassistant.core import HomeAssistant

from .address import AddressError, VmAddress, parse_address
from .connection import LogoConnection, parse_tsap
from .const import (
    CONF_ADDRESS,
    CONF_ENTITIES,
    CONF_LOCAL_TSAP,
    CONF_MODEL,
    CONF_REMOTE_TSAP,
    CONF_SCAN_INTERVAL,
    CONF_DOWN_OUT,
    CONF_STATE_ADDRESS,
    CONF_UP_OUT,
    DEFAULT_SCAN_INTERVAL,
)
from .coordinator import LogoCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.COVER,
    Platform.NUMBER,
    Platform.SENSOR,
    Platform.SWITCH,
]


@dataclass
class LogoRuntimeData:
    """Laufzeitdaten eines Config Entry."""

    coordinator: LogoCoordinator
    connection: LogoConnection


type LogoConfigEntry = ConfigEntry[LogoRuntimeData]


def _collect_addresses(entry: ConfigEntry) -> list[VmAddress]:
    """Alle Adressen aller konfigurierten Entitäten einsammeln."""
    model = entry.data[CONF_MODEL]
    found: dict[str, VmAddress] = {}
    for conf in entry.options.get(CONF_ENTITIES, []):
        for field in (CONF_ADDRESS, CONF_STATE_ADDRESS, CONF_UP_OUT, CONF_DOWN_OUT):
            text = conf.get(field)
            if not text:
                continue
            try:
                address = parse_address(text, model)
            except AddressError:
                _LOGGER.warning("Ungültige Adresse %s bei %s – übersprungen", text, conf)
                continue
            found[address.key] = address
    return list(found.values())


async def async_setup_entry(hass: HomeAssistant, entry: LogoConfigEntry) -> bool:
    """Integration einrichten."""
    connection = LogoConnection(
        entry.data[CONF_HOST],
        entry.data[CONF_PORT],
        parse_tsap(entry.data[CONF_LOCAL_TSAP]),
        parse_tsap(entry.data[CONF_REMOTE_TSAP]),
    )
    coordinator = LogoCoordinator(
        hass,
        entry,
        connection,
        _collect_addresses(entry),
        entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
    )
    # Löst bei Verbindungsproblemen automatisch "ConfigEntryNotReady" aus
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = LogoRuntimeData(coordinator, connection)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    return True


async def _async_options_updated(hass: HomeAssistant, entry: LogoConfigEntry) -> None:
    """Bei geänderten Optionen neu laden."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: LogoConfigEntry) -> bool:
    """Integration entladen und Verbindung trennen."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await hass.async_add_executor_job(entry.runtime_data.connection.close)
    return unloaded
