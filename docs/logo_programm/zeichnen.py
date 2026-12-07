"""Zeichnet die Plaene des LOGO!-Beispielprogramms aus der Netzliste (modell.py).

Aufruf:  python docs/logo_programm/zeichnen.py [ausgabeordner]
Erzeugt SVG und (mit Playwright/Chromium) PNG.
"""
from __future__ import annotations

import html
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from modell import AUSGAENGE, BLOECKE, ZEITEN  # noqa: E402

# ---------------------------------------------------------------- Darstellung
NR = {n: i + 1 for i, n in enumerate(
    ["TASTE", "IMPULS", "FAHRT", "NICHT", "RICHTUNG", "AUF", "ZU", "STOPP",
     "TAKT_AUF", "ZU_ZAEHLEN", "TAKT_ZU", "TAKT", "KALIB", "ZAEHLER", "MUX"])}
ANZEIGE = {
    "TASTE": "TASTE", "IMPULS": "IMPULS", "FAHRT": "FAHRT", "NICHT": "NICHT",
    "RICHTUNG": "RICHTUNG", "AUF": "AUF", "ZU": "ZU", "STOPP": "AUTO-STOPP",
    "TAKT_AUF": "TAKT AUF", "ZU_ZAEHLEN": "ZU ZÄHLEN", "TAKT_ZU": "TAKT ZU",
    "TAKT": "TAKT", "KALIB": "KALIBRIEREN", "ZAEHLER": "ZÄHLER", "MUX": "AUSGABE",
}
TYP = {
    "oder": "ODER  (≥1)", "und": "UND  (&)", "nicht": "NICHT", "strom": "Stromstoßrelais",
    "ein": "Einschaltverzögerung", "takt": "Asynchroner Impulsgeber",
    "zaehler": "Vor-/Rückwärtszähler", "mux": "Analog-Multiplexer",
}
# Anzeige-Anschluesse: Name, Index im Netz (None = unbelegt, bleibt leer)
PORTS = {
    "oder": [("", 0), ("", 1)], "und": [("", 0), ("", 1)], "nicht": [("", 0)],
    "strom": [("Trg", 0), ("S", None), ("R", None)],
    "ein": [("Trg", 0), ("R", None)],
    "takt": [("En", 0), ("Inv", None)],
    "zaehler": [("R", 2), ("Cnt", 0), ("Dir", 1)],
    "mux": [("En", 0), ("S1", 1), ("S2", 2)],
}
TEIL_A = {"TASTE", "IMPULS", "FAHRT", "NICHT", "RICHTUNG", "AUF", "ZU", "STOPP"}
FARBE = {"A": ("#DCEBFF", "#2F6DB5"), "B": ("#DDF3DD", "#3A8A3A"),
         "IO": ("#F1F1F1", "#666666"), "Q": ("#FFE9B8", "#B5741A")}
RUECK = "#D2691E"   # Rueckkopplung
LINIE = "#333333"
H0, DP, PAD = 46, 26, 12   # Kopfhoehe, Anschlussabstand, unten


def param_text(n):
    b, z = BLOECKE[n], ZEITEN
    t = b["typ"]
    if t == "strom":
        return ["Remanenz: aus"]
    if t == "ein":
        return [f"T = {z[b['t']]:g} s".replace(".", ",")]
    if t == "takt":
        return [f"TH = TL = {z[b['t']] / 2:.2f} s".replace(".", ",")]
    if t == "zaehler":
        return [f"Start = {z['start']}", f"Ein = Aus = {z['voll']}"]
    if t == "mux":
        return ["V1 = Zählerstand von Block 14"]
    return []


class Blk:
    def __init__(self, name, x, y):
        self.name, self.x, self.y = name, x, y
        self.io = name in ("I1", "NI1") or name in AUSGAENGE
        if self.io:
            self.kind, self.w = "io", 150
            self.h = 50
            self.ports = []
            return
        b = BLOECKE[name]
        self.kind = b["typ"]
        self.ports = PORTS[self.kind]
        titel = f"{NR[name]} · {ANZEIGE[name]}"
        self.w = max(150, int(max(len(titel) * 9.2, len(TYP[self.kind]) * 7.6) + 36))
        self.h = H0 + DP * len(self.ports) + PAD - 6
        self.titel = titel

    def pin_in(self, i):          # i = Index im Netz
        for k, (_, idx) in enumerate(self.ports):
            if idx == i:
                return (self.x, self.y + H0 + 6 + DP * k + 8)
        raise KeyError((self.name, i))

    def pin_out(self):
        if self.io and self.name in AUSGAENGE:
            return None
        return (self.x + self.w, self.y + (22 if self.io else H0 + 14))

    def pin_io_in(self):
        return (self.x, self.y + self.h / 2)


def kante(a, b):
    """orthogonaler Polygonzug a -> b (erst waagerecht, dann senkrecht)."""
    return [a, (b[0], a[1]), b] if a[0] != b[0] and a[1] != b[1] else [a, b]


def zug(punkte):
    """orthogonaler Zug; Richtung wechselt an jeder Ecke (Start: waagerecht aus dem Ausgang)."""
    out = [punkte[0]]
    richt = "h"
    for p in punkte[1:]:
        q = out[-1]
        if q[0] != p[0] and q[1] != p[1]:
            out.append((q[0], p[1]) if richt == "h" else (p[0], q[1]))
            richt = "v" if richt == "h" else "h"
            q = out[-1]
        out.append(p)
        richt = "h" if q[1] == p[1] else "v"
    return out


class Bild:
    def __init__(self, titel, breite, hoehe, untertitel=None):
        self.titel, self.b, self.h, self.sub = titel, breite, hoehe, untertitel
        self.blk: dict[str, Blk] = {}
        self.teile: list[str] = []
        self.draht: list[tuple] = []
        self.flaggen: list[tuple] = []

    # -- Aufbau
    def block(self, name, x, y):
        self.blk[name] = Blk(name, x, y)
        return self.blk[name]

    def draht_von_bis(self, src, dst, idx, via=None, rueck=False, quelle_ext=False, ziel_ext=False):
        self.draht.append((src, dst, idx, via or [], rueck))

    def flagge(self, pos, text, richtung):
        self.flaggen.append((pos, text, richtung))

    # -- Zeichnen
    def _farben(self, n):
        if n in AUSGAENGE:
            return FARBE["Q"] if n.startswith("Q") else FARBE["B"]
        if n in ("I1", "NI1"):
            return FARBE["IO"]
        return FARBE["A"] if n in TEIL_A else FARBE["B"]

    def _block_svg(self, bl: Blk):
        fill, strich = self._farben(bl.name)
        s = []
        if bl.io:
            sub = {"I1": "Taster (Eingang)", "NI1": "von Home Assistant", "AM1": "Analogmerker VW1118"}.get(bl.name, "")
            if bl.name.startswith("Q"):
                nr = int(bl.name[1:])
                sub = f"Fenster {(nr + 1) // 2} – " + ("Auf" if nr % 2 else "Zu")
            s.append(f'<rect x="{bl.x}" y="{bl.y}" width="{bl.w}" height="{bl.h}" rx="6" fill="{fill}" stroke="{strich}" stroke-width="2"/>')
            s.append(f'<text x="{bl.x + 12}" y="{bl.y + 22}" font-size="15" font-weight="700">{html.escape(bl.name)}</text>')
            s.append(f'<text x="{bl.x + 12}" y="{bl.y + 40}" font-size="11.5" fill="#444">{html.escape(sub)}</text>')
            if bl.name == "NI1":
                s.append(f'<text x="{bl.x + 100}" y="{bl.y + 22}" font-size="11.5" fill="#444">V10.0</text>')
            return "\n".join(s)
        s.append(f'<rect x="{bl.x}" y="{bl.y}" width="{bl.w}" height="{bl.h}" rx="6" fill="{fill}" stroke="{strich}" stroke-width="2"/>')
        s.append(f'<text x="{bl.x + bl.w / 2}" y="{bl.y + 20}" font-size="15" font-weight="700" text-anchor="middle">{html.escape(bl.titel)}</text>')
        s.append(f'<text x="{bl.x + bl.w / 2}" y="{bl.y + 37}" font-size="11.5" fill="#444" text-anchor="middle">{html.escape(TYP[bl.kind])}</text>')
        for k, (nm, idx) in enumerate(bl.ports):
            py = bl.y + H0 + 6 + DP * k + 8
            s.append(f'<line x1="{bl.x - 8}" y1="{py}" x2="{bl.x}" y2="{py}" stroke="{LINIE}" stroke-width="2"/>')
            if nm:
                s.append(f'<text x="{bl.x + 7}" y="{py + 4.5}" font-size="12" fill="#222">{nm}</text>')
        ox, oy = bl.pin_out()
        s.append(f'<line x1="{ox}" y1="{oy}" x2="{ox + 8}" y2="{oy}" stroke="{LINIE}" stroke-width="2"/>')
        s.append(f'<text x="{ox - 7}" y="{oy + 4.5}" font-size="12" text-anchor="end" fill="#222">Q</text>')
        for i, txt in enumerate(param_text(bl.name)):
            s.append(f'<text x="{bl.x + bl.w / 2}" y="{bl.y + bl.h + 15 + 14 * i}" font-size="11.5" fill="#1B6B1B" text-anchor="middle">{html.escape(txt)}</text>')
        return "\n".join(s)

    def svg(self):
        o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.b}" height="{self.h}" viewBox="0 0 {self.b} {self.h}" '
             f'font-family="DejaVu Sans, Verdana, sans-serif">',
             f'<rect width="{self.b}" height="{self.h}" fill="#FFFFFF"/>',
             f'<text x="16" y="26" font-size="19" font-weight="700">{html.escape(self.titel)}</text>']
        if self.sub:
            o.append(f'<text x="16" y="46" font-size="12.5" fill="#444">{html.escape(self.sub)}</text>')
        # Drahte
        starts: dict[str, int] = {}
        for src, *_ in self.draht:
            starts[src] = starts.get(src, 0) + 1
        for src, dst, idx, via, rueck in self.draht:
            a = self.blk[src]
            pa = (a.pin_out()[0] + 8, a.pin_out()[1]) if not a.io else (a.x + a.w, a.y + 22)
            b = self.blk[dst]
            pb = (b.x - 8, b.pin_in(idx)[1]) if not b.io else (b.x, b.y + b.h / 2)
            vv, ly = [], pa[1]
            for v in via:
                vv.append((v[0], ly if v[1] is None else v[1]))
                ly = vv[-1][1]
            pts = zug([pa] + vv + [pb])
            col = RUECK if rueck else LINIE
            d = " ".join(f"{x:.0f},{y:.0f}" for x, y in pts)
            o.append(f'<polyline points="{d}" fill="none" stroke="{col}" stroke-width="2" stroke-linejoin="round"/>')
            if starts[src] > 1 and via:
                x, y = pts[1]
                o.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="3.6" fill="{col}"/>')
            # negierter Eingang: Kringel
            q = BLOECKE.get(dst, {}).get("ins", [])
            if idx < len(q) and isinstance(q[idx], tuple):
                o.append(f'<circle cx="{pb[0] + 4:.0f}" cy="{pb[1]:.0f}" r="4.5" fill="#fff" stroke="{col}" stroke-width="2"/>')
        # Konstanten
        for n, bl in self.blk.items():
            if bl.io:
                continue
            for k, (_, idx) in enumerate(bl.ports):
                if idx is not None and BLOECKE[n]["ins"][idx] in ("hi", "lo"):
                    px, py = bl.pin_in(idx)
                    o.append(f'<line x1="{px - 34}" y1="{py}" x2="{px - 8}" y2="{py}" stroke="{LINIE}" stroke-width="2"/>')
                    o.append(f'<text x="{px - 38}" y="{py + 4.5}" font-size="12" font-weight="700" text-anchor="end">{BLOECKE[n]["ins"][idx]}</text>')
        for pos, text, richtung in self.flaggen:
            x, y = pos
            w = 12 + 7.4 * len(text)
            if richtung == "ein":      # Flagge links vom Eingang
                o.append(f'<polygon points="{x - w:.0f},{y - 11} {x - 12:.0f},{y - 11} {x:.0f},{y} {x - 12:.0f},{y + 11} {x - w:.0f},{y + 11}" fill="#FFF7D6" stroke="#999" stroke-width="1.5"/>')
                o.append(f'<text x="{x - w + 6:.0f}" y="{y + 4.5}" font-size="12">{html.escape(text)}</text>')
            else:                      # Flagge rechts vom Ausgang
                o.append(f'<polygon points="{x:.0f},{y} {x + 12:.0f},{y - 11} {x + w:.0f},{y - 11} {x + w:.0f},{y + 11} {x + 12:.0f},{y + 11}" fill="#FFF7D6" stroke="#999" stroke-width="1.5"/>')
                o.append(f'<text x="{x + 17:.0f}" y="{y + 4.5}" font-size="12">{html.escape(text)}</text>')
        for bl in self.blk.values():
            o.append(self._block_svg(bl))
        o.extend(self.teile)
        o.append("</svg>")
        return "\n".join(o)


# ------------------------------------------------------------ Hilfsfunktionen
def flag_ein(b: Bild, name, idx, text, neg=False):
    bl = b.blk[name]
    x, y = bl.pin_in(idx)
    x -= 8
    if neg:
        b.flaggen.append(((x - 6, y), text, "ein"))
        b.teile.append(f'<circle cx="{x + 4}" cy="{y}" r="4.5" fill="#fff" stroke="{LINIE}" stroke-width="2"/>')
    else:
        b.flaggen.append(((x, y), text, "ein"))


def flag_aus(b: Bild, name, text, dx=0):
    bl = b.blk[name]
    x, y = bl.pin_out()
    b.flaggen.append(((x + 8 + dx, y), text, "aus"))


def punkt(b: Bild, x, y, farbe=LINIE):
    b.teile.append(f'<circle cx="{x}" cy="{y}" r="3.6" fill="{farbe}"/>')


def W(b: Bild, src, dst, idx=0, via=None, rueck=False):
    b.draht_von_bis(src, dst, idx, via, rueck)


def ausgaenge(b: Bild, quelle, namen, x, y0, abstand=58, trunk=None):
    """Q-Kaesten rechts von 'quelle', alle mit gemeinsamem Stamm."""
    q = b.blk[quelle]
    ox, oy = q.pin_out()
    tx = trunk or ox + 8 + 24
    for k, n in enumerate(namen):
        b.block(n, x, y0 + k * abstand)
        W(b, quelle, n, 0, via=[(tx, oy)])


# ------------------------------------------------------------------ Bilder
def bild_schritt1():
    b = Bild("Bauschritt 1 – Taster", 760, 290, "Der echte Taster und der Taster aus Home Assistant lösen dasselbe aus.")
    b.block("I1", 30, 80); b.block("NI1", 30, 170)
    b.block("TASTE", 280, 100)
    W(b, "I1", "TASTE", 0, via=[(235, None)])
    W(b, "NI1", "TASTE", 1, via=[(235, None)])
    flag_aus(b, "TASTE", "→ IMPULS (2)", dx=14)
    return b


def bild_schritt2():
    b = Bild("Bauschritt 2 – „Fährt es?“ und „Richtung“", 1260, 400,
             "FAHRT schaltet bei jedem Impuls um (ein ↔ aus). RICHTUNG wechselt jedes Mal, wenn FAHRT ausgeht.")
    b.block("IMPULS", 160, 90); b.block("FAHRT", 430, 90)
    b.block("NICHT", 680, 240); b.block("RICHTUNG", 890, 240)
    flag_ein(b, "IMPULS", 0, "TASTE (1)")
    flag_ein(b, "IMPULS", 1, "AUTO-STOPP (8)")
    W(b, "IMPULS", "FAHRT", 0)
    W(b, "FAHRT", "NICHT", 0, via=[(640, 150)])
    punkt(b, 640, 150)
    flag_aus(b, "FAHRT", "→ AUF (6), ZU (7), AUTO-STOPP (8)", dx=70)
    W(b, "NICHT", "RICHTUNG", 0)
    flag_aus(b, "RICHTUNG", "→ AUF (6), ZU (7)")
    return b


def bild_schritt3():
    b = Bild("Bauschritt 3 – Ausgänge", 900, 520,
             "AUF und ZU sind nie gleichzeitig an: der eine braucht „Richtung = aus“, der andere „Richtung = an“.")
    b.block("AUF", 250, 100); b.block("ZU", 250, 310)
    flag_ein(b, "AUF", 0, "FAHRT (3)")
    flag_ein(b, "AUF", 1, "RICHTUNG (5)", neg=True)
    flag_ein(b, "ZU", 0, "FAHRT (3)")
    flag_ein(b, "ZU", 1, "RICHTUNG (5)")
    ausgaenge(b, "AUF", ["Q1", "Q3", "Q5"], 600, 70, trunk=555)
    ausgaenge(b, "ZU", ["Q2", "Q4", "Q6"], 600, 280, trunk=555)
    return b


def bild_schritt4():
    b = Bild("Bauschritt 4 – Auto-Stopp", 1060, 470,
             "Läuft der Motor länger als eingestellt, kommt von selbst ein „Tastendruck“ – das Rollo stoppt.")
    b.block("IMPULS", 160, 90); b.block("FAHRT", 430, 90); b.block("STOPP", 700, 250)
    flag_ein(b, "IMPULS", 0, "TASTE (1)")
    W(b, "IMPULS", "FAHRT", 0)
    W(b, "FAHRT", "STOPP", 0, via=[(660, 150)])
    punkt(b, 660, 150)
    flag_aus(b, "FAHRT", "→ NICHT (4), AUF (6), ZU (7)", dx=70)
    W(b, "STOPP", "IMPULS", 1, via=[(930, 310), (930, 420), (60, 420), (60, 176)], rueck=True)
    return b


def bild_schritt5():
    b = Bild("Bauschritt 5 – Takt zum Zählen", 1100, 470,
             "Solange ein Motor läuft, entstehen Zählimpulse. Beim Runterfahren stoppt der Takt, wenn der Zähler „voll“ ist.")
    b.block("TAKT_AUF", 370, 90); b.block("ZU_ZAEHLEN", 150, 290); b.block("TAKT_ZU", 400, 290)
    b.block("TAKT", 700, 196)
    flag_ein(b, "TAKT_AUF", 0, "AUF (6)")
    flag_ein(b, "ZU_ZAEHLEN", 0, "ZU (7)")
    flag_ein(b, "ZU_ZAEHLEN", 1, "ZÄHLER Q (14)", neg=True)
    W(b, "ZU_ZAEHLEN", "TAKT_ZU", 0)
    W(b, "TAKT_AUF", "TAKT", 0, via=[(650, 150)])
    W(b, "TAKT_ZU", "TAKT", 1, via=[(670, 350)])
    flag_aus(b, "TAKT", "→ ZÄHLER Cnt (14)", dx=14)
    return b


def bild_schritt6():
    b = Bild("Bauschritt 6 – Zähler und Kalibrierung", 1160, 340,
             "Der Zähler zählt beim Zufahren hoch und beim Auffahren runter. Ganz oben wird er auf den Startwert gesetzt.")
    b.block("KALIB", 140, 80); b.block("ZAEHLER", 530, 120)
    flag_ein(b, "KALIB", 0, "AUF (6)")
    W(b, "KALIB", "ZAEHLER", 2, via=[(460, 140)])
    flag_ein(b, "ZAEHLER", 0, "TAKT (12)")
    flag_ein(b, "ZAEHLER", 1, "AUF (6)")
    flag_aus(b, "ZAEHLER", "Q → ZU ZÄHLEN (10)", dx=14)
    return b


def bild_schritt7():
    b = Bild("Bauschritt 7 – Zählerstand an Home Assistant", 820, 300,
             "Der Multiplexer kopiert den Zählerstand in den Analogmerker AM1. Diese Adresse liest Home Assistant.")
    b.block("MUX", 250, 100); b.block("AM1", 560, 135)
    W(b, "MUX", "AM1", 0)
    return b


def _fuelle_a(b: Bild, dy=0):
    b.block("I1", 20, 70 + dy); b.block("NI1", 20, 154 + dy)
    b.block("TASTE", 250, 90 + dy); b.block("IMPULS", 480, 90 + dy); b.block("FAHRT", 680, 90 + dy)
    b.block("NICHT", 900, 90 + dy); b.block("RICHTUNG", 1100, 90 + dy)
    W(b, "I1", "TASTE", 0, via=[(210, None)]); W(b, "NI1", "TASTE", 1, via=[(210, None)])
    W(b, "TASTE", "IMPULS", 0)
    W(b, "IMPULS", "FAHRT", 0)
    W(b, "FAHRT", "NICHT", 0, via=[(865, 150 + dy)]); punkt(b, 865, 150 + dy)
    W(b, "NICHT", "RICHTUNG", 0)
    b.block("STOPP", 480, 340 + dy)
    W(b, "FAHRT", "STOPP", 0, via=[(865, 150 + dy), (865, 300 + dy), (445, 300 + dy), (445, 400 + dy)])
    W(b, "STOPP", "IMPULS", 1, via=[(700, 400 + dy), (700, 500 + dy), (425, 500 + dy), (425, 176 + dy)], rueck=True)
    flag_aus(b, "RICHTUNG", "→ AUF (6), ZU (7)")
    punkt(b, 865, 235 + dy)
    b.flaggen.append(((865, 235 + dy), "→ AUF (6), ZU (7)", "aus"))
    b.block("AUF", 860, 350 + dy); b.block("ZU", 860, 520 + dy)
    flag_ein(b, "AUF", 0, "FAHRT (3)"); flag_ein(b, "AUF", 1, "RICHTUNG (5)", neg=True)
    flag_ein(b, "ZU", 0, "FAHRT (3)"); flag_ein(b, "ZU", 1, "RICHTUNG (5)")
    ausgaenge(b, "AUF", ["Q1", "Q3", "Q5"], 1160, 320 + dy, abstand=56, trunk=1118)
    ausgaenge(b, "ZU", ["Q2", "Q4", "Q6"], 1160, 490 + dy, abstand=56, trunk=1118)


def _fuelle_b(b: Bild, dy=0):
    b.block("TAKT_AUF", 400, 100 + dy); b.block("ZU_ZAEHLEN", 150, 330 + dy); b.block("TAKT_ZU", 400, 330 + dy)
    b.block("TAKT", 700, 236 + dy)
    b.block("KALIB", 700, 70 + dy); b.block("ZAEHLER", 950, 210 + dy)
    b.block("MUX", 950, 450 + dy); b.block("AM1", 1200, 485 + dy)
    flag_ein(b, "TAKT_AUF", 0, "AUF (6)")
    flag_ein(b, "ZU_ZAEHLEN", 0, "ZU (7)")
    flag_ein(b, "ZU_ZAEHLEN", 1, "ZÄHLER Q (14)", neg=True)
    W(b, "ZU_ZAEHLEN", "TAKT_ZU", 0)
    W(b, "TAKT_AUF", "TAKT", 0, via=[(660, 160 + dy)])
    W(b, "TAKT_ZU", "TAKT", 1, via=[(680, 390 + dy)])
    W(b, "TAKT", "ZAEHLER", 0)
    flag_ein(b, "KALIB", 0, "AUF (6)")
    W(b, "KALIB", "ZAEHLER", 2, via=[(925, 130 + dy)])
    flag_ein(b, "ZAEHLER", 1, "AUF (6)")
    flag_aus(b, "ZAEHLER", "→ ZU ZÄHLEN (10)", dx=14)
    W(b, "MUX", "AM1", 0)
    b.teile.append(f'<line x1="1110" y1="{340 + dy}" x2="1110" y2="{450 + dy}" stroke="#1B6B1B" stroke-width="2" stroke-dasharray="6 4"/>')
    b.teile.append(f'<text x="1122" y="{400 + dy}" font-size="12" fill="#1B6B1B">Zählerstand → V1</text>')


def bild_teil_a():
    b = Bild("Teil A – Rollo fahren (Blöcke 1–8)", 1430, 690,
             "Gleiche Namen mit Pfeil gehören zusammen (wie die Konnektoren in LOGO!Soft). Orange = Rückkopplung.")
    _fuelle_a(b)
    return b


def bild_teil_b():
    b = Bild("Teil B – Position melden (Blöcke 9–15)", 1400, 660,
             "Gehört zum Programm: Ohne Teil B kennt Home Assistant die Position nicht. Orange = Rückkopplung.")
    _fuelle_b(b)
    return b


def bild_gesamt():
    dy = 120
    b = Bild("Gesamtplan – alle 15 Bausteine auf einem Bild", 1430, 1330,
             "Oben Teil A (Rollo fahren), unten Teil B (Position melden). Gleiche Namen mit Pfeil gehören zusammen. Orange = Rückkopplung.")
    # Teil A: ohne Verschiebung (Titelzeile oben), Teil B: darunter
    _fuelle_a(b, 0)
    b.teile.append('<line x1="16" y1="680" x2="1414" y2="680" stroke="#BBB" stroke-width="2" stroke-dasharray="8 6"/>')
    b.teile.append('<text x="16" y="712" font-size="17" font-weight="700">Teil B – Position melden (gehört dazu)</text>')
    _fuelle_b(b, 660)
    return b


class ZeitBild:
    """Zeitdiagramm aus der Simulation: so reagieren die Bloecke auf Tastendruecke."""
    DRUECKE = [(1.0, "1"), (9.0, "2"), (13.0, "3"), (18.0, "4"), (24.0, "5"), (52.0, "6")]
    DAUER = 80.0

    def __init__(self):
        from modell import Logo, Rollo
        self.b, self.h = 1230, 560
        logo = Logo()
        r = Rollo(logo, 0.0)
        # Startzustand festlegen: Rollo oben, erste Fahrt = Zu (siehe README, Hinweis zum Einschalten)
        logo.s.ausg["NICHT"] = 1
        logo.s.prev_in["RICHTUNG"] = 1
        logo.s.relais["RICHTUNG"] = 1
        logo.s.ausg["RICHTUNG"] = 1
        self.t, self.sig = [], {k: [] for k in ("Taster", "FAHRT", "RICHTUNG", "AUF", "ZU", "STOPP", "Zähler")}
        druck = {round(t / logo.dt) for t, _ in self.DRUECKE}
        n = round(self.DAUER / logo.dt)
        halten = 0
        for i in range(n):
            if i in druck:
                halten = 5
            logo.ext["I1"] = 1 if halten > 0 else 0
            halten = max(0, halten - 1)
            logo.zyklus()
            r.nach(logo)
            a = logo.s.ausg
            self.t.append(i * logo.dt)
            for k, v in (("Taster", logo.ext["I1"]), ("FAHRT", a["FAHRT"]), ("RICHTUNG", a["RICHTUNG"]),
                         ("AUF", a["AUF"]), ("ZU", a["ZU"]), ("STOPP", a["STOPP"]), ("Zähler", logo.am1())):
                self.sig[k].append(v)

    def svg(self):
        x0, px = 150, 13.0
        zeilen = ["Taster", "FAHRT", "RICHTUNG", "AUF", "ZU", "STOPP"]
        titel = {"Taster": "Taster (I1 / NI1)", "FAHRT": "3 FAHRT", "RICHTUNG": "5 RICHTUNG",
                 "AUF": "6 AUF  (Q1, Q3, Q5)", "ZU": "7 ZU  (Q2, Q4, Q6)", "STOPP": "8 AUTO-STOPP"}
        farbe = {"AUF": "#2F6DB5", "ZU": "#B5741A", "STOPP": RUECK}
        o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.b}" height="{self.h}" viewBox="0 0 {self.b} {self.h}" font-family="DejaVu Sans, Verdana, sans-serif">',
             f'<rect width="{self.b}" height="{self.h}" fill="#fff"/>',
             '<text x="16" y="26" font-size="19" font-weight="700">So arbeitet das Programm – Zeitdiagramm (Simulation)</text>',
             '<text x="16" y="46" font-size="12.5" fill="#444">Beispiel mit 3 Fenstern. Die Zahlen oben sind die Tastendrücke 1 bis 6. Zeit in Sekunden.</text>']
        top = 80
        # Raster
        for sek in range(0, int(self.DAUER) + 1, 10):
            x = x0 + sek * px
            o.append(f'<line x1="{x}" y1="{top - 6}" x2="{x}" y2="{self.h - 30}" stroke="#E4E4E4" stroke-width="1"/>')
            o.append(f'<text x="{x}" y="{self.h - 12}" font-size="11.5" fill="#555" text-anchor="middle">{sek} s</text>')
        for t, nr in self.DRUECKE:
            x = x0 + t * px
            o.append(f'<line x1="{x}" y1="{top - 6}" x2="{x}" y2="{self.h - 30}" stroke="#999" stroke-width="1.2" stroke-dasharray="4 4"/>')
            o.append(f'<circle cx="{x}" cy="{top - 18}" r="10" fill="#333"/>')
            o.append(f'<text x="{x}" y="{top - 14}" font-size="12.5" font-weight="700" fill="#fff" text-anchor="middle">{nr}</text>')
        zh, ab = 30, 52
        for k, name in enumerate(zeilen):
            y = top + k * ab
            o.append(f'<text x="{x0 - 12}" y="{y + zh / 2 + 4}" font-size="13" text-anchor="end">{html.escape(titel[name])}</text>')
            o.append(f'<line x1="{x0}" y1="{y + zh}" x2="{x0 + self.DAUER * px}" y2="{y + zh}" stroke="#CCC" stroke-width="1"/>')
            pts, last = [], None
            for t, v in zip(self.t, self.sig[name]):
                x = x0 + t * px
                yy = y if v else y + zh
                if last is not None and yy != last:
                    pts.append((x, last))
                pts.append((x, yy))
                last = yy
            d = " ".join(f"{a:.1f},{c:.1f}" for a, c in pts)
            o.append(f'<polyline points="{d}" fill="none" stroke="{farbe.get(name, "#333")}" stroke-width="2.6" stroke-linejoin="round"/>')
        # Zaehler
        y = top + len(zeilen) * ab + 10
        o.append(f'<text x="{x0 - 12}" y="{y + 34}" font-size="13" text-anchor="end">AM1 (Zähler)</text>')
        lo, hi, hh = ZEITEN["start"], ZEITEN["voll"], 80
        for wert, txt in ((lo, f"{lo}  = ganz auf"), (hi, f"{hi} = ganz zu")):
            yy = y + hh - (wert - lo) / (hi - lo) * hh
            o.append(f'<line x1="{x0}" y1="{yy}" x2="{x0 + self.DAUER * px}" y2="{yy}" stroke="#CCC" stroke-dasharray="3 3"/>')
            o.append(f'<text x="{x0 - 12}" y="{yy + 4 + (14 if wert == lo else -14) * 0}" font-size="11.5" fill="#555" text-anchor="end">{txt}</text>')
        pts = []
        for t, v in zip(self.t, self.sig["Zähler"]):
            pts.append(f"{x0 + t * px:.1f},{y + hh - (v - lo) / (hi - lo) * hh:.1f}")
        o.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="#3A8A3A" stroke-width="2.6"/>')
        o.append("</svg>")
        return "\n".join(o)


ALLE = {
    "schritt1": bild_schritt1, "schritt2": bild_schritt2, "schritt3": bild_schritt3,
    "schritt4": bild_schritt4, "schritt5": bild_schritt5, "schritt6": bild_schritt6,
    "schritt7": bild_schritt7, "teil_a": bild_teil_a, "teil_b": bild_teil_b, "zeit": ZeitBild, "gesamt": bild_gesamt,
}


def rendern(ordner: Path, nur=None, mit_svg=False):
    from playwright.sync_api import sync_playwright
    ordner.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        br = p.chromium.launch()
        for name, fn in ALLE.items():
            if nur and name not in nur:
                continue
            b = fn()
            svg = b.svg()
            if mit_svg:
                (ordner / f"{name}.svg").write_text(svg, encoding="utf-8")
            pg = br.new_page(viewport={"width": b.b, "height": b.h}, device_scale_factor=2)
            pg.set_content(f'<body style="margin:0">{svg}</body>')
            pg.screenshot(path=str(ordner / f"{name}.png"))
            pg.close()
        br.close()


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--svg"]
    ziel = Path(args[0]) if args else Path(__file__).parent.parent / "img" / "programm"
    rendern(ziel, set(args[1:]) or None, mit_svg="--svg" in sys.argv)
    print("fertig:", ziel)
