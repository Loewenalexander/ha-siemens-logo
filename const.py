"""Konstanten der Siemens-LOGO!-Integration."""

from __future__ import annotations

DOMAIN = "siemens_logo"

# Verbindungsdaten (config_entry.data)
CONF_MODEL = "model"
CONF_LOCAL_TSAP = "local_tsap"
CONF_REMOTE_TSAP = "remote_tsap"

# Optionen (config_entry.options)
CONF_ENTITIES = "entities"
CONF_SCAN_INTERVAL = "scan_interval"

DEFAULT_NAME = "LOGO!"
DEFAULT_PORT = 102
# Quelle: https://snap7.sourceforge.net/logo.html
# Client (= Home Assistant): Local TSAP 0x0300, Remote TSAP (= LOGO) 0x0200
DEFAULT_LOCAL_TSAP = "03.00"
DEFAULT_REMOTE_TSAP = "02.00"
DEFAULT_SCAN_INTERVAL = 2  # Sekunden
DEFAULT_PULSE_MS = 500

MODEL_0BA8 = "0BA8"
MODEL_0BA7 = "0BA7"
DEFAULT_MODEL = MODEL_0BA8

# Entitätsarten
KIND_BINARY_SENSOR = "binary_sensor"
KIND_SWITCH = "switch"
KIND_BUTTON = "button"
KIND_SENSOR = "sensor"
KIND_NUMBER = "number"
KIND_COVER = "cover"
ENTITY_KINDS = [
    KIND_BINARY_SENSOR,
    KIND_SWITCH,
    KIND_BUTTON,
    KIND_SENSOR,
    KIND_NUMBER,
    KIND_COVER,
]

# Schlüssel in der Entitäts-Konfiguration
CONF_ID = "id"
CONF_KIND = "kind"
CONF_NAME = "name"
CONF_ADDRESS = "address"
CONF_STATE_ADDRESS = "state_address"
CONF_UNIT = "unit"
CONF_FACTOR = "factor"
CONF_SIGNED = "signed"
CONF_MIN = "min"
CONF_MAX = "max"
CONF_STEP = "step"
CONF_PULSE_MS = "pulse_ms"
CONF_LABEL = "label"

# Rollo (cover)
CONF_UP = "up_address"
CONF_DOWN = "down_address"
CONF_STOP = "stop_address"
CONF_UP_OUT = "up_output"
CONF_DOWN_OUT = "down_output"
CONF_POS_CLOSED = "pos_closed"
CONF_POS_OPEN = "pos_open"
DEFAULT_POS_CLOSED = 0
DEFAULT_POS_OPEN = 15
