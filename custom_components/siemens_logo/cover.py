"""Rollo: Auf, Stopp, Ab und Position (aus einem Zähler der LOGO!).

Die LOGO! bekommt Tastendrücke über Netzwerkeingänge (kurzer Impuls auf ein Bit).
Zwei Betriebsarten: getrennte Auf-/Ab-Taster, oder ein einziger Taster mit der Folge
Ab → Stopp → Auf → Stopp → … (Einzeltaster-Modus, ohne Ab-Adresse).
Die Position liest Home Assistant aus einem Zähler (z. B. Laufzeit 0–15 Sekunden).
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from homeassistant.components.cover import (
    ATTR_POSITION,
    CoverDeviceClass,
    CoverEntity,
    CoverEntityFeature,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import LogoConfigEntry
from .address import VmAddress, decode, parse_address
from .connection import LogoConnectionError
from .const import (
    CONF_DOWN,
    CONF_DOWN_OUT,
    CONF_ENTITIES,
    CONF_ID,
    CONF_KIND,
    CONF_POS_CLOSED,
    CONF_POS_OPEN,
    CONF_PULSE_MS,
    CONF_STOP,
    CONF_UP,
    CONF_UP_OUT,
    DEFAULT_POS_CLOSED,
    DEFAULT_POS_OPEN,
    DEFAULT_PULSE_MS,
    DOMAIN,
    KIND_COVER,
)
from .entity import LogoEntity

_LOGGER = logging.getLogger(__name__)

STOP_SETTLE = 0.7  # Sekunden Pause zwischen "Stopp" und der Gegenrichtung
WATCH_INTERVAL = 0.25  # Sekunden zwischen zwei Zähler-Abfragen bei einer Positionsfahrt
MAX_MOVE_SECONDS = 120  # Sicherheitsgrenze für eine Positionsfahrt
TOLERANCE = 2  # Prozent Genauigkeit
DEBOUNCE = 0.25  # Sekunden: kurz warten, ob sofort ein neuerer Befehl kommt (der ersetzt dann den alten)
DETECT_TIMEOUT = 3.0  # Sekunden, in denen nach einem Tastendruck die Fahrtrichtung gesucht wird


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LogoConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Rollos anlegen."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities(
        LogoCover(coordinator, entry, conf)
        for conf in entry.options.get(CONF_ENTITIES, [])
        if conf[CONF_KIND] == KIND_COVER
    )


class LogoCover(LogoEntity, CoverEntity):
    """Ein Rollo, das über Netzwerkeingänge gesteuert wird."""

    _attr_device_class = CoverDeviceClass.SHUTTER
    _attr_supported_features = (
        CoverEntityFeature.OPEN
        | CoverEntityFeature.CLOSE
        | CoverEntityFeature.STOP
        | CoverEntityFeature.SET_POSITION
    )

    def __init__(self, coordinator, entry, conf: dict[str, Any]) -> None:
        # conf["address"] ist hier die Adresse des Zählers
        super().__init__(coordinator, entry, conf)
        model = self._model

        def optional(field: str) -> VmAddress | None:
            text = conf.get(field)
            return parse_address(text, model) if text else None

        self._up: VmAddress = parse_address(conf[CONF_UP], model)
        self._down: VmAddress | None = optional(CONF_DOWN)
        # Einzeltaster-Modus: ein Taster wechselt reihum Ab, Stopp, Auf, Stopp
        self._single = self._down is None
        self._stop_address = optional(CONF_STOP)
        self._up_out = optional(CONF_UP_OUT)
        self._down_out = optional(CONF_DOWN_OUT)
        self._closed_value = float(conf.get(CONF_POS_CLOSED, DEFAULT_POS_CLOSED))
        self._open_value = float(conf.get(CONF_POS_OPEN, DEFAULT_POS_OPEN))
        self._pulse = float(conf.get(CONF_PULSE_MS, DEFAULT_PULSE_MS)) / 1000

        self._direction = 0  # +1 = fährt auf, -1 = fährt zu, 0 = steht
        self._last_dir = 0  # zuletzt beobachtete Fahrtrichtung (für den Einzeltaster-Modus)
        self._last_pct: float | None = None
        self._task: asyncio.Task | None = None
        self._task_direction = 0
        # Befehle laufen nacheinander (ein Taster darf nie von zwei Befehlen gleichzeitig gedrückt werden).
        # Der neueste Befehl ersetzt alle älteren, die noch nicht begonnen haben.
        self._lock = asyncio.Lock()
        self._gen = 0

    # ------------------------------------------------------------------
    # Zustand
    # ------------------------------------------------------------------
    def _pct_from_raw(self, raw: int) -> float:
        """Zählerwert in Prozent (0 = zu, 100 = auf)."""
        value = decode(raw, self._address, True)
        span = self._open_value - self._closed_value
        pct = (value - self._closed_value) / span * 100
        return max(0.0, min(100.0, pct))

    def _pct(self) -> float | None:
        raw = self._raw()
        return None if raw is None else self._pct_from_raw(raw)

    @property
    def current_cover_position(self) -> int | None:
        pct = self._pct()
        return None if pct is None else round(pct)

    @property
    def is_closed(self) -> bool | None:
        position = self.current_cover_position
        return None if position is None else position <= 0

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Zählerwert und seine Richtung: steigt/fällt zeigt, in welche Richtung das Rollo fährt."""
        raw = self._raw()
        counter = None if raw is None else decode(raw, self._address, True)
        rising_is_open = self._open_value > self._closed_value
        if self._direction == 0:
            trend = "steht"
        elif (self._direction > 0) == rising_is_open:
            trend = "steigt"
        else:
            trend = "fällt"
        return {
            "zaehlerwert": counter,
            "zaehler_trend": trend,
            "fahrtrichtung": {1: "auf", -1: "zu", 0: "steht"}[self._direction],
        }

    @property
    def is_opening(self) -> bool:
        return self._direction > 0

    @property
    def is_closing(self) -> bool:
        return self._direction < 0

    def _moving_dir(self) -> int:
        """Aktuelle Fahrtrichtung (+1 auf, -1 zu, 0 Stillstand)."""
        return self._task_direction if self._task is not None else self._direction

    def _handle_coordinator_update(self) -> None:
        pct = self._pct()
        if self._task is not None:
            direction = self._task_direction
        elif self._up_out is not None or self._down_out is not None:
            # Rückmeldung über die Ausgänge der LOGO! (zuverlässigster Weg)
            up = bool(self._raw(self._up_out)) if self._up_out else False
            down = bool(self._raw(self._down_out)) if self._down_out else False
            direction = 1 if up and not down else -1 if down and not up else 0
        elif pct is not None and self._last_pct is not None and abs(pct - self._last_pct) > 0.01:
            # Ohne Ausgänge: Richtung aus der Änderung des Zählers ableiten
            direction = 1 if pct > self._last_pct else -1
        else:
            direction = 0
        self._last_pct = pct
        self._direction = direction
        if direction:
            self._last_dir = direction
        self._sync_fast()
        super()._handle_coordinator_update()

    def _sync_fast(self) -> None:
        """Fährt dieses Rollo, wird schneller abgefragt."""
        self.coordinator.set_moving(self._attr_unique_id, self._direction != 0 or self._task is not None)

    # ------------------------------------------------------------------
    # Tastendrücke
    # ------------------------------------------------------------------
    async def _pulse_bit(self, address: VmAddress) -> None:
        """Bit kurz auf 1 und danach wieder auf 0 setzen (wie ein Tastendruck)."""
        await self.coordinator.async_write_raw(address, 1)
        try:
            await asyncio.sleep(self._pulse)
        finally:
            await self.coordinator.async_write_raw(address, 0)

    async def _press_stop(self, moving: int) -> None:
        if self._stop_address is not None:
            await self._pulse_bit(self._stop_address)
        elif self._single:
            if moving:
                await self._pulse_bit(self._up)  # derselbe Taster stoppt
            else:
                _LOGGER.debug("Rollo '%s': steht schon, kein Stopp nötig", self.name)
        elif moving > 0:
            await self._pulse_bit(self._up)  # nochmal drücken = stoppen
        elif moving < 0:
            await self._pulse_bit(self._down)
        else:
            _LOGGER.warning(
                "Rollo '%s': Stopp nicht möglich – keine Stopp-Adresse und Fahrtrichtung unbekannt",
                self.name,
            )

    async def _go_single(self, direction: int, moving: int) -> None:
        """Einzeltaster: Folge Ab, Stopp, Auf, Stopp – die nächste Richtung ist immer die Gegenrichtung."""
        if moving == -direction:
            await self._press_stop(moving)  # Stopp; der nächste Druck fährt dann in die Gegenrichtung
            self._last_dir = moving
            await asyncio.sleep(STOP_SETTLE)
            await self._pulse_bit(self._up)
            self._direction = direction
            self._last_dir = direction
            self._sync_fast()
            self.async_write_ha_state()
            return

        pct = self._pct()
        if pct is not None and ((direction > 0 and pct >= 100) or (direction < 0 and pct <= 0)):
            return  # schon am Anschlag

        known = self._last_dir != 0
        guess = -self._last_dir if known else direction
        before = self._pct()
        await self._pulse_bit(self._up)
        if known and guess == direction:
            actual = direction  # Reihenfolge bekannt, kein Nachprüfen nötig
        elif known:
            # Gleiche Richtung wie zuletzt gewünscht: der erste Druck startet die Gegenrichtung,
            # dann Stopp und noch ein Druck (insgesamt drei Tastendrücke). Möglichst kurz anfahren.
            has_outputs = self._up_out is not None or self._down_out is not None
            if has_outputs:
                actual = await self._detect_direction(before, timeout=1.5) or guess
            else:
                await asyncio.sleep(0.4)
                actual = guess
        else:
            actual = await self._detect_direction(before) or guess
        if actual != direction:
            # falsche Richtung gestartet: Stopp, danach fährt der nächste Druck in die Gegenrichtung
            await self._pulse_bit(self._up)
            self._last_dir = actual
            await asyncio.sleep(STOP_SETTLE)
            await self._pulse_bit(self._up)
        self._direction = direction
        self._last_dir = direction
        self._sync_fast()
        self.async_write_ha_state()

    async def _detect_direction(self, before: float | None, timeout: float = DETECT_TIMEOUT) -> int:
        """Nach einem Tastendruck herausfinden, in welche Richtung das Rollo fährt."""
        loop = asyncio.get_running_loop()
        end = loop.time() + timeout
        while loop.time() < end:
            await asyncio.sleep(WATCH_INTERVAL)
            data = await self._read_fresh()
            if data is None:
                continue
            if self._up_out is not None or self._down_out is not None:
                up = bool(data.get(self._up_out.key)) if self._up_out else False
                down = bool(data.get(self._down_out.key)) if self._down_out else False
                if up != down:
                    return 1 if up else -1
            raw = data.get(self._address.key)
            if raw is not None and before is not None:
                now = self._pct_from_raw(raw)
                if abs(now - before) > 0.1:
                    return 1 if now > before else -1
        return 0

    async def _go(self, direction: int, moving: int) -> None:
        if moving == direction:
            return  # fährt bereits in diese Richtung
        if self._single:
            await self._go_single(direction, moving)
            return
        if moving == -direction:
            await self._press_stop(moving)
            await asyncio.sleep(STOP_SETTLE)
        await self._pulse_bit(self._up if direction > 0 else self._down)
        self._direction = direction
        self._sync_fast()
        self.async_write_ha_state()

    def _cancel_task(self) -> None:
        """Laufende Positionsfahrt abbrechen. Das Rollo fährt dabei weiter: Richtung merken."""
        if self._task is not None:
            self._direction = self._task_direction
            self._task.cancel()
            self._task = None
        self._task_direction = 0

    async def _run_command(self, action) -> None:
        """Befehl ausführen: neuere Befehle ersetzen ältere, nie zwei Tastendrücke gleichzeitig."""
        self._gen += 1
        mine = self._gen
        previous = self._task
        self._cancel_task()  # Positionsfahrt sofort beenden, damit sie nicht noch "Stopp" drückt
        await asyncio.sleep(DEBOUNCE)
        if mine != self._gen:
            return  # ein neuerer Befehl ist da und übernimmt
        async with self._lock:
            if mine != self._gen:
                return
            if previous is not None:
                await asyncio.gather(previous, return_exceptions=True)
            await action()

    # ------------------------------------------------------------------
    # Befehle von Home Assistant
    # ------------------------------------------------------------------
    async def async_open_cover(self, **kwargs: Any) -> None:
        async def action() -> None:
            await self._go(1, self._moving_dir())

        await self._run_command(action)

    async def async_close_cover(self, **kwargs: Any) -> None:
        async def action() -> None:
            await self._go(-1, self._moving_dir())

        await self._run_command(action)

    async def async_stop_cover(self, **kwargs: Any) -> None:
        async def action() -> None:
            await self._press_stop(self._moving_dir())
            self._direction = 0
            self._sync_fast()
            self.async_write_ha_state()

        await self._run_command(action)

    async def async_set_cover_position(self, **kwargs: Any) -> None:
        target = kwargs[ATTR_POSITION]

        async def action() -> None:
            current = self.current_cover_position
            if current is None:
                raise HomeAssistantError("Zähler der LOGO! nicht lesbar")
            moving = self._moving_dir()
            if abs(target - current) <= TOLERANCE:
                if moving:
                    await self._press_stop(moving)
                    self._direction = 0
                    self._sync_fast()
                    self.async_write_ha_state()
                return

            direction = 1 if target > current else -1
            await self._go(direction, moving)
            if target >= 100 or target <= 0:
                return  # bis zum Anschlag stoppt die LOGO! selbst

            self._task_direction = direction
            self._task = self.coordinator.config_entry.async_create_background_task(
                self.hass,
                self._watch(target, direction),
                f"{DOMAIN}_cover_{self._conf[CONF_ID]}",
            )

        await self._run_command(action)

    async def _read_fresh(self) -> dict[str, int | None] | None:
        """Aktuelle Werte direkt lesen, schneller als der normale Abfragetakt (gemeinsam für alle Rollos)."""
        return await self.coordinator.async_read_fresh()

    async def _read_counter(self) -> int | None:
        data = await self._read_fresh()
        return None if data is None else data.get(self._address.key)

    async def _watch(self, target: int, direction: int) -> None:
        """Zähler beobachten und beim Zielwert stoppen."""
        loop = asyncio.get_running_loop()
        deadline = loop.time() + MAX_MOVE_SECONDS
        try:
            while loop.time() < deadline:
                await asyncio.sleep(WATCH_INTERVAL)
                raw = await self._read_counter()
                if raw is None:
                    continue
                pct = self._pct_from_raw(raw)
                if (direction > 0 and pct >= target - TOLERANCE) or (
                    direction < 0 and pct <= target + TOLERANCE
                ):
                    break
            async with self._lock:
                if self._task is not asyncio.current_task():
                    return  # inzwischen durch einen neueren Befehl ersetzt
                await self._press_stop(direction)
                self._last_dir = direction
        except asyncio.CancelledError:
            raise
        except Exception as err:  # noqa: BLE001
            _LOGGER.error("Rollo '%s': Positionsfahrt abgebrochen: %s", self.name, err)
        finally:
            if self._task is asyncio.current_task():
                self._task = None
                self._task_direction = 0
                self._direction = 0
                self._sync_fast()
                self.async_write_ha_state()

    async def async_will_remove_from_hass(self) -> None:
        self._gen += 1  # wartende Befehle verwerfen
        self._cancel_task()
        self.coordinator.set_moving(self._attr_unique_id, False)
        await super().async_will_remove_from_hass()
