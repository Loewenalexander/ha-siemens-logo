"""VM-Adressen der Siemens LOGO! lesen und umrechnen.

Die LOGO! stellt ihren Variablenspeicher (VM) per S7-Protokoll als
Datenbaustein 1 (DB1) bereit. Schreibweisen, die hier verstanden werden:

* LOGO!-Namen:        Q1, I3, M5, AI1, AM2, NI1, NQ2, NAI1, NAQ1
* VM-Adressen:        V10.1 (Bit), V10 / VB10 (Byte), VW20 (Wort), VD4 (Doppelwort)
* Siemens-DB-Format:  DBX10.1, DBB10, DBW20, DBD4 (optional "DB1." davor)
* Kurzform Bit:       10.1

Quelle der Adresstabelle (LOGO! 0BA7 / 0BA8):
https://www.frickelzeugs.de/logo-programmierung/vm-adressen-der-logo/
"""

from __future__ import annotations

from dataclasses import dataclass
import re

from .const import MODEL_0BA7, MODEL_0BA8

BIT = "bit"
BYTE = "byte"
WORD = "word"
DWORD = "dword"

_SIZES = {BIT: 1, BYTE: 1, WORD: 2, DWORD: 4}

# Name -> (Startbyte, Datentyp, Anzahl)
VM_TABLE: dict[str, dict[str, tuple[int, str, int]]] = {
    MODEL_0BA8: {
        "I": (1024, BIT, 24),
        "Q": (1064, BIT, 20),
        "M": (1104, BIT, 64),
        "AI": (1032, WORD, 8),
        "AQ": (1072, WORD, 8),
        "AM": (1118, WORD, 64),
        "NI": (1246, BIT, 64),
        "NQ": (1390, BIT, 64),
        "NAI": (1262, WORD, 32),
        "NAQ": (1406, WORD, 16),
    },
    MODEL_0BA7: {
        "I": (923, BIT, 24),
        "Q": (942, BIT, 16),
        "M": (948, BIT, 27),
        "AI": (926, WORD, 8),
        "AQ": (944, WORD, 2),
        "AM": (952, WORD, 16),
    },
}


class AddressError(ValueError):
    """Ungültige Adresse. ``code`` ist ein Übersetzungsschlüssel."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class VmAddress:
    """Eine Adresse im VM-Speicher (DB1) der LOGO!."""

    kind: str
    byte: int
    bit: int = 0

    @property
    def size(self) -> int:
        """Anzahl Bytes, die gelesen werden müssen."""
        return _SIZES[self.kind]

    @property
    def key(self) -> str:
        """Eindeutige, wieder lesbare Schreibweise (V10.1, V10, VW20, VD4)."""
        if self.kind == BIT:
            return f"V{self.byte}.{self.bit}"
        prefix = {BYTE: "V", WORD: "VW", DWORD: "VD"}[self.kind]
        return f"{prefix}{self.byte}"


_NAME_RE = re.compile(r"(NAI|NAQ|NI|NQ|AI|AQ|AM|I|Q|M)(\d+)")
_DB_RE = re.compile(r"(?:DB1\.)?DB([XBWD])(\d+)(?:\.([0-7]))?")
_V_RE = re.compile(r"V([BWD])?(\d+)(?:\.([0-7]))?")
_SHORT_BIT_RE = re.compile(r"(\d+)\.([0-7])")

_MAX_BYTE = 65535


def parse_address(text: str, model: str) -> VmAddress:
    """Text in eine :class:`VmAddress` umwandeln.

    Löst ``AddressError`` mit einem Übersetzungsschlüssel aus.
    """
    token = (text or "").strip().upper().replace(" ", "")
    if not token:
        raise AddressError("invalid_address")

    if match := _NAME_RE.fullmatch(token):
        return _from_name(match.group(1), int(match.group(2)), model)

    if match := _DB_RE.fullmatch(token):
        letter, byte, bit = match.group(1), int(match.group(2)), match.group(3)
        kind = {"X": BIT, "B": BYTE, "W": WORD, "D": DWORD}[letter]
        return _build(kind, byte, bit)

    if match := _V_RE.fullmatch(token):
        letter, byte, bit = match.group(1), int(match.group(2)), match.group(3)
        if letter is None:
            kind = BIT if bit is not None else BYTE
        else:
            kind = {"B": BYTE, "W": WORD, "D": DWORD}[letter]
        return _build(kind, byte, bit)

    if match := _SHORT_BIT_RE.fullmatch(token):
        return _build(BIT, int(match.group(1)), match.group(2))

    raise AddressError("invalid_address")


def _build(kind: str, byte: int, bit: str | None) -> VmAddress:
    if kind == BIT:
        if bit is None:
            raise AddressError("invalid_address")
    elif bit is not None:
        raise AddressError("invalid_address")
    if byte + _SIZES[kind] - 1 > _MAX_BYTE:
        raise AddressError("invalid_address")
    return VmAddress(kind, byte, int(bit) if bit is not None else 0)


def _from_name(prefix: str, number: int, model: str) -> VmAddress:
    table = VM_TABLE.get(model, {})
    entry = table.get(prefix)
    if entry is None:
        # z. B. NI bei der LOGO! 0BA7 gibt es nicht
        raise AddressError("unknown_name")
    start, kind, count = entry
    if not 1 <= number <= count:
        raise AddressError("unknown_name")
    index = number - 1
    if kind == BIT:
        return VmAddress(BIT, start + index // 8, index % 8)
    return VmAddress(WORD, start + 2 * index)


def name_for_range(model: str, prefix: str, number: int) -> VmAddress:
    """Adresse zu einem Namen wie ``Q3`` (für die Schnellanlage)."""
    return _from_name(prefix, number, model)


def decode(raw: int, address: VmAddress, signed: bool) -> int:
    """Rohwert (vorzeichenlos) in den gewünschten Wert umrechnen."""
    if address.kind == BIT or not signed:
        return raw
    bits = address.size * 8
    return raw - (1 << bits) if raw >= 1 << (bits - 1) else raw


def encode(value: int, address: VmAddress, signed: bool) -> int:
    """Wert in einen vorzeichenlosen Rohwert umrechnen (mit Bereichsprüfung)."""
    bits = address.size * 8
    if signed:
        low, high = -(1 << (bits - 1)), (1 << (bits - 1)) - 1
    else:
        low, high = 0, (1 << bits) - 1
    if not low <= value <= high:
        raise ValueError(f"Wert {value} außerhalb {low}..{high}")
    return value & ((1 << bits) - 1)
