"""Verbindung zur Siemens LOGO! (S7 / ISO-on-TCP) über python-snap7.

Alle Methoden sind blockierend und müssen im Executor aufgerufen werden.
Die LOGO! erlaubt nur wenige gleichzeitige Verbindungen, deshalb gibt es genau
eine dauerhafte Verbindung, die per Lock geschützt ist.
"""

from __future__ import annotations

from collections.abc import Iterable
import logging
import struct
import threading

from .address import BIT, VmAddress

_LOGGER = logging.getLogger(__name__)

# Der V-Bereich der LOGO! wird von allen S7-Clients als DB1 gesehen.
VM_DB_NUMBER = 1
# Maximale Größe eines Lesevorgangs und maximale Lücke beim Zusammenfassen
_MAX_BLOCK = 100
_MAX_GAP = 16


class LogoConnectionError(Exception):
    """Fehler bei der Kommunikation mit der LOGO!."""


def parse_tsap(text: str) -> int:
    """TSAP-Text (``03.00``, ``0300`` oder ``0x0300``) in eine Zahl umwandeln."""
    value = (text or "").strip().lower()
    if value.startswith("0x"):
        value = value[2:]
    value = value.replace(".", "")
    if len(value) != 4:
        raise ValueError("TSAP muss aus 4 Hex-Ziffern bestehen")
    return int(value, 16)


def format_tsap(value: int) -> str:
    """TSAP-Zahl als ``03.00`` darstellen."""
    return f"{(value >> 8) & 0xFF:02X}.{value & 0xFF:02X}"


class LogoConnection:
    """Dauerhafte Verbindung zu einer LOGO!."""

    def __init__(self, host: str, port: int, local_tsap: int, remote_tsap: int) -> None:
        self._host = host
        self._port = port
        self._local_tsap = local_tsap
        self._remote_tsap = remote_tsap
        self._client = None
        self._lock = threading.RLock()

    # ------------------------------------------------------------------
    # Verbindung
    # ------------------------------------------------------------------
    def _ensure_connected(self):
        """Verbindung herstellen, falls nötig. Aufruf nur mit gehaltenem Lock."""
        if self._client is not None:
            try:
                if self._client.get_connected():
                    return self._client
            except Exception:  # noqa: BLE001
                pass
            self._close_locked()

        # Import erst hier, damit Home Assistant die Bibliothek zuerst installieren kann
        from snap7.logo import Logo  # noqa: PLC0415

        client = Logo()
        try:
            client.connect(self._host, self._local_tsap, self._remote_tsap, self._port)
        except Exception as err:  # noqa: BLE001
            try:
                client.disconnect()
            except Exception:  # noqa: BLE001
                pass
            raise LogoConnectionError(
                f"Verbindung zu {self._host}:{self._port} fehlgeschlagen: {err}"
            ) from err
        self._client = client
        return client

    def _close_locked(self) -> None:
        if self._client is not None:
            try:
                self._client.disconnect()
            except Exception:  # noqa: BLE001
                pass
            self._client = None

    def close(self) -> None:
        """Verbindung trennen."""
        with self._lock:
            self._close_locked()

    def test(self, probe_byte: int) -> None:
        """Verbindung aufbauen und ein Byte lesen (für den Einrichtungsdialog)."""
        with self._lock:
            try:
                self._read_block(self._ensure_connected(), probe_byte, 1)
            finally:
                self._close_locked()

    # ------------------------------------------------------------------
    # Lesen
    # ------------------------------------------------------------------
    @staticmethod
    def _read_block(client, start: int, size: int) -> bytes:
        from snap7.type import Area  # noqa: PLC0415

        return bytes(client.read_area(Area.DB, VM_DB_NUMBER, start, size))

    def read_many(self, addresses: Iterable[VmAddress]) -> dict[str, int | None]:
        """Alle Adressen lesen und ``{adresse.key: Rohwert}`` zurückgeben.

        Der Rohwert ist vorzeichenlos. Nicht lesbare Adressen liefern ``None``.
        Bei einem Verbindungsproblem wird ``LogoConnectionError`` ausgelöst.
        """
        addresses = list(addresses)
        if not addresses:
            return {}

        with self._lock:
            client = self._ensure_connected()
            memory: dict[int, int] = {}
            failed_ranges: list[tuple[int, int]] = []

            for start, end in _clusters(addresses):
                try:
                    data = self._read_block(client, start, end - start)
                except Exception as err:  # noqa: BLE001
                    _LOGGER.debug("Blocklesen %s..%s fehlgeschlagen: %s", start, end, err)
                    failed_ranges.append((start, end))
                    continue
                for offset, value in enumerate(data):
                    memory[start + offset] = value

            # Einzeln nachlesen, um fehlerhafte Adressen zu isolieren
            if failed_ranges:
                any_success = bool(memory)
                for address in addresses:
                    if not any(s <= address.byte < e for s, e in failed_ranges):
                        continue
                    try:
                        data = self._read_block(client, address.byte, address.size)
                    except Exception as err:  # noqa: BLE001
                        _LOGGER.debug("Adresse %s nicht lesbar: %s", address.key, err)
                        continue
                    any_success = True
                    for offset, value in enumerate(data):
                        memory[address.byte + offset] = value
                if not any_success:
                    self._close_locked()
                    raise LogoConnectionError("Die LOGO! antwortet nicht auf Leseanfragen")

        return {address.key: _extract(memory, address) for address in addresses}

    # ------------------------------------------------------------------
    # Schreiben
    # ------------------------------------------------------------------
    def write_value(self, address: VmAddress, raw: int) -> None:
        """Rohwert (vorzeichenlos) schreiben. Bits werden per Lesen-Ändern-Schreiben gesetzt."""
        from snap7.type import Area  # noqa: PLC0415

        with self._lock:
            client = self._ensure_connected()
            try:
                if address.kind == BIT:
                    current = self._read_block(client, address.byte, 1)[0]
                    if raw:
                        current |= 1 << address.bit
                    else:
                        current &= ~(1 << address.bit) & 0xFF
                    payload = bytearray([current])
                else:
                    fmt = {1: ">B", 2: ">H", 4: ">I"}[address.size]
                    payload = bytearray(struct.pack(fmt, raw))
                client.write_area(Area.DB, VM_DB_NUMBER, address.byte, payload)
            except Exception as err:  # noqa: BLE001
                self._close_locked()
                raise LogoConnectionError(
                    f"Schreiben auf {address.key} fehlgeschlagen: {err}"
                ) from err


def _clusters(addresses: list[VmAddress]) -> list[tuple[int, int]]:
    """Adressen zu zusammenhängenden Leseblöcken ``(start, ende)`` bündeln."""
    ranges = sorted({(a.byte, a.byte + a.size) for a in addresses})
    clusters: list[list[int]] = []
    for start, end in ranges:
        if (
            clusters
            and end - clusters[-1][0] <= _MAX_BLOCK
            and start - clusters[-1][1] <= _MAX_GAP
        ):
            clusters[-1][1] = max(clusters[-1][1], end)
        else:
            clusters.append([start, end])
    return [(start, end) for start, end in clusters]


def _extract(memory: dict[int, int], address: VmAddress) -> int | None:
    """Wert einer Adresse aus dem gelesenen Speicherabbild holen."""
    try:
        chunk = [memory[address.byte + i] for i in range(address.size)]
    except KeyError:
        return None
    if address.kind == BIT:
        return (chunk[0] >> address.bit) & 1
    return int.from_bytes(bytes(chunk), "big")
