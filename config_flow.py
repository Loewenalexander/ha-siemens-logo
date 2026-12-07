"""Einrichtungsdialog und Optionen (Entitäten verwalten) der Siemens LOGO!."""

from __future__ import annotations

import copy
import logging
from typing import Any
import uuid

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import callback
from homeassistant.helpers import selector

from .address import (
    BIT,
    BYTE,
    DWORD,
    VM_TABLE,
    WORD,
    AddressError,
    VmAddress,
    name_for_range,
    parse_address,
)
from .connection import LogoConnection, LogoConnectionError, parse_tsap
from .const import (
    CONF_ADDRESS,
    CONF_ENTITIES,
    CONF_FACTOR,
    CONF_DOWN,
    CONF_DOWN_OUT,
    CONF_ID,
    CONF_KIND,
    CONF_LABEL,
    CONF_LOCAL_TSAP,
    CONF_MAX,
    CONF_MIN,
    CONF_MODEL,
    CONF_NAME,
    CONF_POS_CLOSED,
    CONF_POS_OPEN,
    CONF_PULSE_MS,
    CONF_REMOTE_TSAP,
    CONF_SCAN_INTERVAL,
    CONF_SIGNED,
    CONF_STATE_ADDRESS,
    CONF_STEP,
    CONF_STOP,
    CONF_UNIT,
    CONF_UP,
    CONF_UP_OUT,
    DEFAULT_LOCAL_TSAP,
    DEFAULT_MODEL,
    DEFAULT_NAME,
    DEFAULT_POS_CLOSED,
    DEFAULT_POS_OPEN,
    DEFAULT_PORT,
    DEFAULT_PULSE_MS,
    DEFAULT_REMOTE_TSAP,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    ENTITY_KINDS,
    KIND_BINARY_SENSOR,
    KIND_BUTTON,
    KIND_COVER,
    KIND_NUMBER,
    KIND_SENSOR,
    KIND_SWITCH,
    MODEL_0BA7,
    MODEL_0BA8,
)

_LOGGER = logging.getLogger(__name__)

_MODEL_OPTIONS = [
    selector.SelectOptionDict(value=MODEL_0BA8, label="LOGO! 8 (0BA8)"),
    selector.SelectOptionDict(value=MODEL_0BA7, label="LOGO! 7 (0BA7)"),
]

# Gruppen für die Schnellanlage und ob sie Bits (Binärsensor) oder Worte (Sensor) sind
_RANGE_GROUPS = ["Q", "I", "M", "AI", "AQ", "AM"]


class _FieldError(Exception):
    """Fehler in einem Formularfeld."""

    def __init__(self, field: str, code: str) -> None:
        super().__init__(code)
        self.field = field
        self.code = code


def _connection_schema(defaults: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_NAME, default=defaults.get(CONF_NAME, DEFAULT_NAME)): str,
            vol.Required(CONF_HOST, default=defaults.get(CONF_HOST, "")): str,
            vol.Required(CONF_PORT, default=defaults.get(CONF_PORT, DEFAULT_PORT)): vol.All(
                vol.Coerce(int), vol.Range(min=1, max=65535)
            ),
            vol.Required(CONF_MODEL, default=defaults.get(CONF_MODEL, DEFAULT_MODEL)): (
                selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=_MODEL_OPTIONS,
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                )
            ),
            vol.Required(
                CONF_LOCAL_TSAP, default=defaults.get(CONF_LOCAL_TSAP, DEFAULT_LOCAL_TSAP)
            ): str,
            vol.Required(
                CONF_REMOTE_TSAP, default=defaults.get(CONF_REMOTE_TSAP, DEFAULT_REMOTE_TSAP)
            ): str,
        }
    )


async def _validate_connection(hass, data: dict[str, Any]) -> dict[str, str]:
    """Verbindung prüfen. Gibt ein Fehler-Dict für das Formular zurück."""
    try:
        local = parse_tsap(data[CONF_LOCAL_TSAP])
        remote = parse_tsap(data[CONF_REMOTE_TSAP])
    except ValueError:
        return {"base": "invalid_tsap"}

    probe = VM_TABLE[data[CONF_MODEL]]["Q"][0]
    connection = LogoConnection(data[CONF_HOST].strip(), data[CONF_PORT], local, remote)
    try:
        await hass.async_add_executor_job(connection.test, probe)
    except LogoConnectionError as err:
        _LOGGER.debug("Verbindungstest fehlgeschlagen: %s", err)
        return {"base": "cannot_connect"}
    except Exception:  # noqa: BLE001
        _LOGGER.exception("Unerwarteter Fehler beim Verbindungstest")
        return {"base": "unknown"}
    return {}


class LogoConfigFlow(ConfigFlow, domain=DOMAIN):
    """Schritt 1: Verbindung zur LOGO! einrichten."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return LogoOptionsFlow()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            user_input[CONF_HOST] = user_input[CONF_HOST].strip()
            errors = await _validate_connection(self.hass, user_input)
            if not errors:
                await self.async_set_unique_id(f"{user_input[CONF_HOST]}:{user_input[CONF_PORT]}")
                self._abort_if_unique_id_configured()
                data = {k: v for k, v in user_input.items() if k != CONF_NAME}
                return self.async_create_entry(title=user_input[CONF_NAME], data=data)

        return self.async_show_form(
            step_id="user",
            data_schema=_connection_schema(user_input or {}),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Verbindungsdaten (IP, TSAP, …) nachträglich ändern."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            user_input[CONF_HOST] = user_input[CONF_HOST].strip()
            errors = await _validate_connection(self.hass, user_input)
            if not errors:
                data = {k: v for k, v in user_input.items() if k != CONF_NAME}
                return self.async_update_reload_and_abort(
                    entry,
                    title=user_input[CONF_NAME],
                    data={**entry.data, **data},
                )

        defaults = user_input or {**entry.data, CONF_NAME: entry.title}
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=_connection_schema(defaults),
            errors=errors,
        )


# ----------------------------------------------------------------------
# Optionen: Entitäten hinzufügen / entfernen
# ----------------------------------------------------------------------
def _text_selector() -> selector.TextSelector:
    return selector.TextSelector()


def _number_selector(minimum: float, maximum: float, step: float | str, unit: str | None = None):
    config = selector.NumberSelectorConfig(
        min=minimum,
        max=maximum,
        step=step,
        mode=selector.NumberSelectorMode.BOX,
    )
    if unit:
        config["unit_of_measurement"] = unit
    return selector.NumberSelector(config)


def _kind_schema(kind: str) -> vol.Schema:
    """Formularfelder je nach Art der Entität."""
    fields: dict[Any, Any] = {
        vol.Required(CONF_NAME): _text_selector(),
        vol.Required(CONF_ADDRESS): _text_selector(),
    }
    if kind == KIND_SWITCH:
        fields[vol.Optional(CONF_STATE_ADDRESS)] = _text_selector()
    elif kind == KIND_BUTTON:
        fields[vol.Optional(CONF_PULSE_MS, default=DEFAULT_PULSE_MS)] = _number_selector(
            50, 10000, 50, "ms"
        )
    elif kind == KIND_COVER:
        fields[vol.Required(CONF_UP)] = _text_selector()
        fields[vol.Optional(CONF_DOWN)] = _text_selector()
        fields[vol.Optional(CONF_STOP)] = _text_selector()
        fields[vol.Optional(CONF_POS_CLOSED, default=DEFAULT_POS_CLOSED)] = _number_selector(
            -1000000, 1000000, "any"
        )
        fields[vol.Optional(CONF_POS_OPEN, default=DEFAULT_POS_OPEN)] = _number_selector(
            -1000000, 1000000, "any"
        )
        fields[vol.Optional(CONF_PULSE_MS, default=DEFAULT_PULSE_MS)] = _number_selector(
            50, 10000, 50, "ms"
        )
        fields[vol.Optional(CONF_UP_OUT)] = _text_selector()
        fields[vol.Optional(CONF_DOWN_OUT)] = _text_selector()
    elif kind in (KIND_SENSOR, KIND_NUMBER):
        fields[vol.Optional(CONF_UNIT)] = _text_selector()
        fields[vol.Optional(CONF_FACTOR, default=1.0)] = _number_selector(-1000000, 1000000, "any")
        fields[vol.Optional(CONF_SIGNED, default=True)] = selector.BooleanSelector()
        if kind == KIND_NUMBER:
            fields[vol.Optional(CONF_MIN, default=0)] = _number_selector(-1000000, 1000000, "any")
            fields[vol.Optional(CONF_MAX, default=1000)] = _number_selector(
                -1000000, 1000000, "any"
            )
            fields[vol.Optional(CONF_STEP, default=1)] = _number_selector(0.000001, 1000000, "any")
    return vol.Schema(fields)


class LogoOptionsFlow(OptionsFlow):
    """Entitäten der LOGO! verwalten. Änderungen gelten erst nach „Speichern“."""

    def __init__(self) -> None:
        self._options: dict[str, Any] | None = None
        self._kind: str | None = None
        self._edit_id: str | None = None

    # -- Hilfen --------------------------------------------------------
    def _opts(self) -> dict[str, Any]:
        if self._options is None:
            self._options = copy.deepcopy(dict(self.config_entry.options))
            self._options.setdefault(CONF_ENTITIES, [])
            self._options.setdefault(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
        return self._options

    @property
    def _model(self) -> str:
        return self.config_entry.data[CONF_MODEL]

    def _parse(self, field: str, text: str, allowed: set[str]) -> VmAddress:
        try:
            address = parse_address(text, self._model)
        except AddressError as err:
            raise _FieldError(field, err.code) from err
        if address.kind not in allowed:
            raise _FieldError(field, "bit_required" if allowed == {BIT} else "analog_required")
        return address

    # -- Hauptmenü -----------------------------------------------------
    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        opts = self._opts()
        return self.async_show_menu(
            step_id="init",
            menu_options=["add_entity", "add_range", "edit_entity", "remove_entity", "settings", "finish"],
            description_placeholders={"count": str(len(opts[CONF_ENTITIES]))},
        )

    async def async_step_finish(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Alles speichern; die Integration lädt danach automatisch neu."""
        return self.async_create_entry(data=self._opts())

    # -- Einzelne Entität hinzufügen ----------------------------------
    async def async_step_add_entity(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            self._kind = user_input[CONF_KIND]
            return await getattr(self, f"async_step_add_{self._kind}")()
        return self.async_show_form(
            step_id="add_entity",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_KIND, default=KIND_BINARY_SENSOR): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=ENTITY_KINDS,
                            translation_key="entity_kind",
                            mode=selector.SelectSelectorMode.LIST,
                        )
                    )
                }
            ),
        )

    async def _kind_step(
        self, kind: str, user_input: dict[str, Any] | None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                conf = self._build_conf(kind, user_input)
            except _FieldError as err:
                errors[err.field] = err.code
            else:
                self._opts()[CONF_ENTITIES].append(conf)
                return await self.async_step_init()

        schema = self.add_suggested_values_to_schema(_kind_schema(kind), user_input)
        return self.async_show_form(step_id=f"add_{kind}", data_schema=schema, errors=errors)

    def _build_conf(self, kind: str, data: dict[str, Any]) -> dict[str, Any]:
        name = str(data[CONF_NAME]).strip()
        if not name:
            raise _FieldError(CONF_NAME, "name_required")

        text = str(data[CONF_ADDRESS]).strip()
        conf: dict[str, Any] = {CONF_ID: uuid.uuid4().hex[:8], CONF_KIND: kind, CONF_NAME: name}

        if kind in (KIND_BINARY_SENSOR, KIND_SWITCH, KIND_BUTTON):
            address = self._parse(CONF_ADDRESS, text, {BIT})
        elif kind == KIND_COVER:
            address = self._parse(CONF_ADDRESS, text, {BYTE, WORD})
        elif kind == KIND_SENSOR:
            address = self._parse(CONF_ADDRESS, text, {BYTE, WORD, DWORD})
        else:  # KIND_NUMBER
            address = self._parse(CONF_ADDRESS, text, {WORD})
        conf[CONF_ADDRESS] = address.key
        conf[CONF_LABEL] = text.upper()

        if kind == KIND_SWITCH and (state_text := str(data.get(CONF_STATE_ADDRESS) or "").strip()):
            conf[CONF_STATE_ADDRESS] = self._parse(CONF_STATE_ADDRESS, state_text, {BIT}).key

        if kind == KIND_BUTTON:
            conf[CONF_PULSE_MS] = int(data.get(CONF_PULSE_MS, DEFAULT_PULSE_MS))

        if kind == KIND_COVER:
            conf[CONF_UP] = self._parse(CONF_UP, str(data[CONF_UP]).strip(), {BIT}).key
            if down_text := str(data.get(CONF_DOWN) or "").strip():
                conf[CONF_DOWN] = self._parse(CONF_DOWN, down_text, {BIT}).key
            for field in (CONF_STOP, CONF_UP_OUT, CONF_DOWN_OUT):
                if value := str(data.get(field) or "").strip():
                    conf[field] = self._parse(field, value, {BIT}).key
            closed = float(data.get(CONF_POS_CLOSED, DEFAULT_POS_CLOSED))
            opened = float(data.get(CONF_POS_OPEN, DEFAULT_POS_OPEN))
            if closed == opened:
                raise _FieldError(CONF_POS_OPEN, "positions_equal")
            conf[CONF_POS_CLOSED] = closed
            conf[CONF_POS_OPEN] = opened
            conf[CONF_PULSE_MS] = int(data.get(CONF_PULSE_MS, DEFAULT_PULSE_MS))
            conf[CONF_SIGNED] = True

        if kind in (KIND_SENSOR, KIND_NUMBER):
            factor = float(data.get(CONF_FACTOR, 1.0))
            if factor == 0:
                raise _FieldError(CONF_FACTOR, "invalid_factor")
            conf[CONF_FACTOR] = factor
            conf[CONF_UNIT] = str(data.get(CONF_UNIT) or "").strip()
            conf[CONF_SIGNED] = bool(data.get(CONF_SIGNED, True))

        if kind == KIND_NUMBER:
            minimum = float(data.get(CONF_MIN, 0))
            maximum = float(data.get(CONF_MAX, 1000))
            step = float(data.get(CONF_STEP, 1))
            if minimum >= maximum:
                raise _FieldError(CONF_MAX, "invalid_range")
            if step <= 0:
                raise _FieldError(CONF_STEP, "invalid_range")
            conf.update({CONF_MIN: minimum, CONF_MAX: maximum, CONF_STEP: step})

        return conf

    async def async_step_add_binary_sensor(self, user_input=None) -> ConfigFlowResult:
        return await self._kind_step(KIND_BINARY_SENSOR, user_input)

    async def async_step_add_switch(self, user_input=None) -> ConfigFlowResult:
        return await self._kind_step(KIND_SWITCH, user_input)

    async def async_step_add_button(self, user_input=None) -> ConfigFlowResult:
        return await self._kind_step(KIND_BUTTON, user_input)

    async def async_step_add_sensor(self, user_input=None) -> ConfigFlowResult:
        return await self._kind_step(KIND_SENSOR, user_input)

    async def async_step_add_number(self, user_input=None) -> ConfigFlowResult:
        return await self._kind_step(KIND_NUMBER, user_input)

    async def async_step_add_cover(self, user_input=None) -> ConfigFlowResult:
        return await self._kind_step(KIND_COVER, user_input)

    # -- Schnellanlage: mehrere Ein-/Ausgänge auf einmal ---------------
    async def async_step_add_range(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            group = user_input["group"]
            first, last = int(user_input["first"]), int(user_input["last"])
            kind = KIND_BINARY_SENSOR if VM_TABLE[self._model][group][1] == BIT else KIND_SENSOR
            try:
                if first > last:
                    raise AddressError("range_invalid")
                new = []
                for number in range(first, last + 1):
                    address = name_for_range(self._model, group, number)
                    new.append((number, address))
            except AddressError:
                errors["last"] = "range_invalid"
            else:
                entities = self._opts()[CONF_ENTITIES]
                existing = {(e[CONF_KIND], e[CONF_ADDRESS]) for e in entities}
                for number, address in new:
                    if (kind, address.key) in existing:
                        continue
                    conf = {
                        CONF_ID: uuid.uuid4().hex[:8],
                        CONF_KIND: kind,
                        CONF_NAME: f"{group}{number}",
                        CONF_ADDRESS: address.key,
                        CONF_LABEL: f"{group}{number}",
                    }
                    if kind == KIND_SENSOR:
                        conf.update({CONF_FACTOR: 1.0, CONF_UNIT: "", CONF_SIGNED: True})
                    entities.append(conf)
                return await self.async_step_init()

        groups = [g for g in _RANGE_GROUPS if g in VM_TABLE[self._model]]
        schema = vol.Schema(
            {
                vol.Required("group", default="Q"): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=groups,
                        translation_key="range_group",
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                ),
                vol.Required("first", default=1): _number_selector(1, 64, 1),
                vol.Required("last", default=4): _number_selector(1, 64, 1),
            }
        )
        return self.async_show_form(
            step_id="add_range",
            data_schema=self.add_suggested_values_to_schema(schema, user_input),
            errors=errors,
        )

    # -- Bearbeiten / einzeln löschen ----------------------------------
    @staticmethod
    def _entity_label(e: dict[str, Any]) -> str:
        return f"{e[CONF_NAME]} ({e.get(CONF_LABEL) or e[CONF_ADDRESS]}, {e[CONF_KIND]})"

    async def async_step_edit_entity(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Schritt 1: den Wert auswählen, der geändert oder gelöscht werden soll."""
        entities = self._opts()[CONF_ENTITIES]
        if not entities:
            return self.async_abort(reason="no_entities")
        if user_input is not None:
            self._edit_id = user_input["entity"]
            return await self.async_step_edit_form()
        options = [
            selector.SelectOptionDict(value=e[CONF_ID], label=self._entity_label(e))
            for e in entities
        ]
        return self.async_show_form(
            step_id="edit_entity",
            data_schema=vol.Schema(
                {
                    vol.Required("entity"): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=options, mode=selector.SelectSelectorMode.LIST
                        )
                    )
                }
            ),
        )

    @staticmethod
    def _prefill(conf: dict[str, Any]) -> dict[str, Any]:
        """Gespeicherte Werte als Vorgabe für das Formular."""
        values = {k: v for k, v in conf.items() if k not in (CONF_ID, CONF_KIND, CONF_LABEL)}
        values[CONF_ADDRESS] = conf.get(CONF_LABEL) or conf[CONF_ADDRESS]
        return values

    async def async_step_edit_form(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Schritt 2: Felder ändern oder „Diesen Wert löschen“ ankreuzen."""
        entities = self._opts()[CONF_ENTITIES]
        index = next((i for i, e in enumerate(entities) if e[CONF_ID] == self._edit_id), None)
        if index is None:
            return await self.async_step_init()
        old = entities[index]
        kind = old[CONF_KIND]

        errors: dict[str, str] = {}
        if user_input is not None:
            if user_input.get("delete"):
                del entities[index]
                return await self.async_step_init()
            try:
                conf = self._build_conf(kind, user_input)
            except _FieldError as err:
                errors[err.field] = err.code
            else:
                conf[CONF_ID] = old[CONF_ID]  # gleiche ID = gleiche Entität bleibt erhalten
                entities[index] = conf
                return await self.async_step_init()

        schema = _kind_schema(kind).extend(
            {vol.Optional("delete", default=False): selector.BooleanSelector()}
        )
        schema = self.add_suggested_values_to_schema(
            schema, user_input if user_input is not None else self._prefill(old)
        )
        return self.async_show_form(
            step_id="edit_form",
            data_schema=schema,
            errors=errors,
            description_placeholders={"name": old[CONF_NAME]},
        )

    # -- Entfernen -----------------------------------------------------
    async def async_step_remove_entity(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        entities = self._opts()[CONF_ENTITIES]
        if not entities:
            return self.async_abort(reason="no_entities")

        if user_input is not None:
            remove = set(user_input.get("remove", []))
            self._opts()[CONF_ENTITIES] = [e for e in entities if e[CONF_ID] not in remove]
            return await self.async_step_init()

        options = [
            selector.SelectOptionDict(
                value=e[CONF_ID],
                label=f"{e[CONF_NAME]} ({e.get(CONF_LABEL) or e[CONF_ADDRESS]}, {e[CONF_KIND]})",
            )
            for e in entities
        ]
        return self.async_show_form(
            step_id="remove_entity",
            data_schema=vol.Schema(
                {
                    vol.Required("remove"): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=options,
                            multiple=True,
                            mode=selector.SelectSelectorMode.LIST,
                        )
                    )
                }
            ),
        )

    # -- Einstellungen -------------------------------------------------
    async def async_step_settings(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        opts = self._opts()
        if user_input is not None:
            opts[CONF_SCAN_INTERVAL] = int(user_input[CONF_SCAN_INTERVAL])
            return await self.async_step_init()
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_SCAN_INTERVAL, default=opts[CONF_SCAN_INTERVAL]
                ): _number_selector(1, 300, 1, "s")
            }
        )
        return self.async_show_form(step_id="settings", data_schema=schema)
