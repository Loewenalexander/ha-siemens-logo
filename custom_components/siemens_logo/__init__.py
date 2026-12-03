"""Siemens LOGO! – Integration über das S7-Protokoll (Port 102)."""

from __future__ import annotations

from dataclasses import dataclass
import logging
from pathlib import Path

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv, entity_registry as er
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from .address import AddressError, VmAddress, parse_address
from .connection import LogoConnection, parse_tsap
from .const import (
    CONF_ADDRESS,
    CONF_ENTITIES,
    CONF_ID,
    CONF_LOCAL_TSAP,
    CONF_MODEL,
    CONF_REMOTE_TSAP,
    CONF_SCAN_INTERVAL,
    CONF_DOWN_OUT,
    CONF_STATE_ADDRESS,
    CONF_UP_OUT,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
)
from .coordinator import LogoCoordinator

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

CARD_URL = f"/{DOMAIN}/logo-rollo-card.js"
CARD_FILE = Path(__file__).parent / "frontend" / "logo-rollo-card.js"


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Die Dashboard-Karte „logo-rollo-card“ automatisch im Frontend bereitstellen."""
    try:
        from homeassistant.components.frontend import add_extra_js_url
        from homeassistant.components.http import StaticPathConfig

        if getattr(hass, "http", None) is None:
            return True
        integration = await async_get_integration(hass, DOMAIN)
        await hass.http.async_register_static_paths(
            [StaticPathConfig(CARD_URL, str(CARD_FILE), cache_headers=False)]
        )
        add_extra_js_url(hass, f"{CARD_URL}?v={integration.version}")
    except Exception as err:  # noqa: BLE001 - Karte ist optional, Integration läuft auch ohne
        _LOGGER.warning("Dashboard-Karte konnte nicht bereitgestellt werden: %s", err)
    return True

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
    _remove_orphans(hass, entry)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    return True


def _remove_orphans(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Entitäten löschen, die in der Einrichtung nicht mehr vorkommen (graue Restbestände)."""
    wanted = {f"{entry.entry_id}_{c[CONF_ID]}" for c in entry.options.get(CONF_ENTITIES, [])}
    registry = er.async_get(hass)
    for reg_entry in er.async_entries_for_config_entry(registry, entry.entry_id):
        if reg_entry.unique_id not in wanted:
            _LOGGER.debug("Entferne nicht mehr benötigte Entität %s", reg_entry.entity_id)
            registry.async_remove(reg_entry.entity_id)


async def _async_options_updated(hass: HomeAssistant, entry: LogoConfigEntry) -> None:
    """Bei geänderten Optionen neu laden."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: LogoConfigEntry) -> bool:
    """Integration entladen und Verbindung trennen."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await hass.async_add_executor_job(entry.runtime_data.connection.close)
    return unloaded
