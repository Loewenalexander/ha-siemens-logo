"""Netzliste und Simulator des LOGO!-Beispielprogramms "Rollo mit einem Taster".

Die Netzliste (BLOECKE) ist die einzige Quelle: Aus ihr werden
  * die Zeichnungen (zeichnen.py) und
  * die Simulation (dieses Modul, getestet in tests/test_logo_programm.py)
erzeugt. So passen Plan, Anleitung und Test zusammen.

Der Simulator arbeitet zyklisch wie eine SPS: Jeder Block liest die Ausgaenge des
VORHERIGEN Zyklus (so wie bei Rueckkopplungen in der LOGO!). Das ist die
vorsichtigste Annahme; die Schaltung darf davon nicht abhaengen.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# Einstellbare Zeiten (Beispielwerte, siehe README "Zeiten messen")
ZEITEN = dict(
    fahrzeit_auf=18.0,   # gemessen: ganz zu -> ganz auf
    fahrzeit_zu=16.0,    # gemessen: ganz auf -> ganz zu
    schritte=20,         # Zaehler laeuft bei voller Fahrt um 20 Schritte (je 5 %)
    start=100,           # Startwert des Zaehlers = Stellung "ganz auf"; so faellt er nie unter 0
)
ZEITEN["voll"] = ZEITEN["start"] + ZEITEN["schritte"]   # Stellung "ganz zu"
ZEITEN["stoppzeit"] = max(ZEITEN["fahrzeit_auf"], ZEITEN["fahrzeit_zu"]) + 3.0
ZEITEN["kalibrierzeit"] = ZEITEN["fahrzeit_auf"] + 1.0
ZEITEN["takt_auf"] = ZEITEN["fahrzeit_auf"] / ZEITEN["schritte"]   # Periode in s
ZEITEN["takt_zu"] = ZEITEN["fahrzeit_zu"] / ZEITEN["schritte"]


def neg(x):
    """Eingang negiert."""
    return ("nicht", x)


# name -> Beschreibung. ins: Quellen je Eingang (None = unbelegt, "hi"/"lo" = Konstante)
BLOECKE = {
    "TASTE":     dict(typ="oder", ins=["I1", "NI1"]),
    "IMPULS":    dict(typ="oder", ins=["TASTE", "STOPP"]),
    "FAHRT":     dict(typ="strom", ins=["IMPULS"]),
    "NICHT":     dict(typ="nicht", ins=["FAHRT"]),
    "RICHTUNG":  dict(typ="strom", ins=["NICHT"]),
    "AUF":       dict(typ="und", ins=["FAHRT", neg("RICHTUNG")]),
    "ZU":        dict(typ="und", ins=["FAHRT", "RICHTUNG"]),
    "STOPP":     dict(typ="ein", ins=["FAHRT"], t="stoppzeit"),
    "TAKT_AUF":  dict(typ="takt", ins=["AUF"], t="takt_auf"),
    "ZU_ZAEHLEN": dict(typ="und", ins=["ZU", neg("ZAEHLER")]),
    "TAKT_ZU":   dict(typ="takt", ins=["ZU_ZAEHLEN"], t="takt_zu"),
    "TAKT":      dict(typ="oder", ins=["TAKT_AUF", "TAKT_ZU"]),
    "KALIB":     dict(typ="ein", ins=["AUF"], t="kalibrierzeit"),
    "ZAEHLER":   dict(typ="zaehler", ins=["TAKT", "AUF", "KALIB"]),   # Cnt, Dir, R
    "MUX":       dict(typ="mux", ins=["hi", "lo", "lo"], ref="ZAEHLER"),
}
AUSGAENGE = {  # Ausgang der LOGO! -> Block
    "Q1": "AUF", "Q3": "AUF", "Q5": "AUF",
    "Q2": "ZU", "Q4": "ZU", "Q6": "ZU",
    "AM1": "MUX",
}


@dataclass
class Zustand:
    ausg: dict = field(default_factory=dict)   # Block -> Ausgangswert (bool/int)
    zeit: float = 0.0
    prev_in: dict = field(default_factory=dict)  # fuer Flankenerkennung
    timer: dict = field(default_factory=dict)
    zaehler: int = 0
    relais: dict = field(default_factory=dict)


class Logo:
    def __init__(self, zeiten=None, dt=0.02, takt_min=None):
        self.z = dict(ZEITEN, **(zeiten or {}))
        self.dt = dt
        self.s = Zustand()
        for n, b in BLOECKE.items():
            self.s.ausg[n] = 0
            if b["typ"] == "strom":
                self.s.relais[n] = 0
        self.ext = {"I1": 0, "NI1": 0}
        self.s.zaehler = self.z["start"]
        self.zaehler_min = -10**9   # vorsichtig: kein Anschlag bei 0 angenommen

    # -- Hilfen ---------------------------------------------------------
    def _wert(self, src):
        if src is None:
            return 0
        if src == "hi":
            return 1
        if src == "lo":
            return 0
        if isinstance(src, tuple):
            return 0 if self._wert(src[1]) else 1
        if src in self.ext:
            return self.ext[src]
        return self.s.ausg[src]

    def _flanke(self, key, wert):
        alt = self.s.prev_in.get(key, 0)
        self.s.prev_in[key] = wert
        return alt == 0 and wert == 1

    def zyklus(self):
        s, neu = self.s, {}
        for n, b in BLOECKE.items():
            ins = [self._wert(x) for x in b["ins"]]
            t = b["typ"]
            if t == "oder":
                neu[n] = int(any(ins))
            elif t == "und":
                neu[n] = int(all(ins))
            elif t == "nicht":
                neu[n] = int(not ins[0])
            elif t == "strom":
                if self._flanke(n, ins[0]):
                    s.relais[n] ^= 1
                neu[n] = s.relais[n]
            elif t == "ein":
                if ins[0]:
                    s.timer[n] = s.timer.get(n, 0.0) + self.dt
                else:
                    s.timer[n] = 0.0
                neu[n] = int(s.timer[n] >= self.z[b["t"]])
            elif t == "takt":
                if ins[0]:
                    ph = (s.timer.get(n, 0.0)) % self.z[b["t"]]
                    neu[n] = int(ph < self.z[b["t"]] / 2)
                    s.timer[n] = s.timer.get(n, 0.0) + self.dt
                else:
                    s.timer[n] = 0.0
                    neu[n] = 0
            elif t == "zaehler":
                cnt, richtung, r = ins
                if r:
                    s.zaehler = self.z["start"]
                elif self._flanke(n, cnt):
                    s.zaehler += -1 if richtung else 1
                    s.zaehler = max(self.zaehler_min, s.zaehler)
                else:
                    pass
                if r:
                    s.prev_in[n] = cnt
                neu[n] = int(s.zaehler >= self.z["voll"])   # Q: Ein = Aus = voll
            elif t == "mux":
                neu[n] = s.zaehler if ins[0] else 0
        s.ausg = neu
        s.zeit += self.dt

    # -- Zugriff --------------------------------------------------------
    def q(self, name):
        return self.s.ausg[AUSGAENGE[name]]

    def am1(self):
        return self.s.ausg["MUX"]

    def lauf(self, sekunden, motor=None):
        n = round(sekunden / self.dt)
        for _ in range(n):
            if motor:
                motor(self)
            self.zyklus()
            if motor:
                motor.nach(self)

    def druecke(self, taste="I1", dauer=0.1, motor=None):
        self.ext[taste] = 1
        self.lauf(dauer, motor)
        self.ext[taste] = 0


class Rollo:
    """Einfaches Modell: Motor mit Endschaltern, Position 0 (offen) bis 1 (zu)."""

    def __init__(self, logo, pos=0.0):
        self.logo, self.pos = logo, pos
        self.fehler_gleichzeitig = 0

    def __call__(self, logo):
        pass

    def nach(self, logo):
        auf, zu = logo.q("Q1"), logo.q("Q2")
        if auf and zu:
            self.fehler_gleichzeitig += 1
        z = logo.z
        if auf and not zu:
            self.pos = max(0.0, self.pos - logo.dt / z["fahrzeit_auf"])
        elif zu and not auf:
            self.pos = min(1.0, self.pos + logo.dt / z["fahrzeit_zu"])
