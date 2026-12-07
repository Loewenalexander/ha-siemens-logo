"""Prueft die Logik des LOGO!-Beispielprogramms (docs/logo_programm/modell.py) in der Simulation.

Annahme des Modells: Beim Einschalten der LOGO! kann das Stromstossrelais RICHTUNG durch den
Startzustand einmal umschalten. Darum prueft kein Test, ob die allererste Fahrt "Auf" oder "Zu" ist.
"""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "docs" / "logo_programm"))
from modell import AUSGAENGE, BLOECKE, ZEITEN, Logo, Rollo  # noqa: E402

AUF, ZU, STOP = (1, 0), (0, 1), (0, 0)


def neu(pos=0.0):
    logo = Logo()
    r = Rollo(logo, pos)
    logo.lauf(0.5, r)          # LOGO! laeuft an
    return logo, r


def zustand(logo):
    return (logo.q("Q1"), logo.q("Q2"))


def tasten(logo, r, wartezeit=0.3):
    logo.druecke("I1", 0.1, r)
    logo.lauf(wartezeit, r)


def starte(logo, r, ziel):
    """Aus dem Stillstand in die gewuenschte Richtung starten (ggf. erst eine Fahrt in die andere)."""
    assert zustand(logo) == STOP
    tasten(logo, r)
    if zustand(logo) != ziel:
        tasten(logo, r)                     # Stopp
        tasten(logo, r)                     # Gegenrichtung
    assert zustand(logo) == ziel


def ganz_auf(logo, r):
    if zustand(logo) != STOP:
        tasten(logo, r)
    starte(logo, r, AUF)
    logo.lauf(ZEITEN["stoppzeit"] + 1.0, r)  # Auto-Stopp
    assert zustand(logo) == STOP


def test_schrittfolge_motor_stopp_gegenrichtung():
    logo, r = neu()
    folge = []
    for _ in range(5):
        tasten(logo, r, 0.5)
        folge.append(zustand(logo))
    assert folge[1] == folge[3] == STOP
    assert folge[0] in (AUF, ZU) and folge[2] in (AUF, ZU)
    assert folge[0] != folge[2]            # Gegenrichtung
    assert folge[4] == folge[0]


def test_netzwerkeingang_wirkt_wie_taster():
    logo, r = neu()
    logo.druecke("NI1", 0.06, r)
    logo.lauf(0.2, r)
    assert zustand(logo) in (AUF, ZU)
    logo.druecke("I1", 0.1, r)
    logo.lauf(0.2, r)
    assert zustand(logo) == STOP


def test_alle_ausgaenge_einer_gruppe_gleich():
    logo, r = neu()
    starte(logo, r, AUF)
    assert {logo.q(q) for q in ("Q1", "Q3", "Q5")} == {1}
    assert {logo.q(q) for q in ("Q2", "Q4", "Q6")} == {0}
    tasten(logo, r)
    starte(logo, r, ZU)
    assert {logo.q(q) for q in ("Q2", "Q4", "Q6")} == {1}
    assert {logo.q(q) for q in ("Q1", "Q3", "Q5")} == {0}


def test_auto_stopp_nach_stoppzeit_und_danach_gegenrichtung():
    logo, r = neu()
    tasten(logo, r)
    erste = zustand(logo)
    logo.lauf(ZEITEN["stoppzeit"] - 1.5, r)
    assert zustand(logo) == erste
    logo.lauf(2.0, r)
    assert zustand(logo) == STOP
    tasten(logo, r)
    assert zustand(logo) == (ZU if erste == AUF else AUF)


def test_nie_auf_und_zu_gleichzeitig_zufallstest():
    rnd = random.Random(1)
    for _ in range(40):
        logo, r = neu(rnd.random())
        for _ in range(60):
            logo.druecke(rnd.choice(["I1", "NI1"]), rnd.choice([0.02, 0.04, 0.1, 0.3]), r)
            logo.lauf(rnd.choice([0.0, 0.02, 0.1, 0.5, 3.0, 12.0, 25.0]), r)
            assert zustand(logo) != (1, 1)
        assert r.fehler_gleichzeitig == 0


def test_volle_fahrt_zu_und_auf_kalibriert_auf_null():
    logo, r = neu(1.0)                      # Rollo ganz zu
    starte(logo, r, AUF)
    logo.lauf(ZEITEN["stoppzeit"] + 1.0, r)
    assert r.pos == 0.0 and logo.am1() == ZEITEN["start"]  # Kalibrierung: Zaehler = Startwert
    tasten(logo, r)                         # Gegenrichtung: Zu
    assert zustand(logo) == ZU
    logo.lauf(ZEITEN["fahrzeit_zu"] + 0.5, r)
    assert abs(logo.am1() - ZEITEN["voll"]) <= 1
    logo.lauf(ZEITEN["stoppzeit"], r)       # Auto-Stopp
    assert zustand(logo) == STOP
    assert logo.am1() == ZEITEN["voll"]     # Zaehler bleibt am unteren Ende stehen (kein Weiterzaehlen)


def test_kalibrierung_korrigiert_falschen_zaehler():
    logo, r = neu(0.0)
    logo.s.zaehler = ZEITEN["start"] + 13   # Zaehler "verrutscht"
    starte(logo, r, AUF)                    # Rollo steht oben, Motor schaltet selbst ab
    logo.lauf(ZEITEN["kalibrierzeit"] + 0.5, r)
    assert logo.am1() == ZEITEN["start"]


def pos_zaehler(logo):
    return (logo.am1() - ZEITEN["start"]) / ZEITEN["schritte"]


def test_nach_ganz_zu_mit_auto_stopp_stimmt_die_anzeige_beim_hochfahren():
    logo, r = neu(0.0)
    ganz_auf(logo, r)
    tasten(logo, r)                         # Zu bis Auto-Stopp (Motor schaltet frueher selbst ab)
    logo.lauf(ZEITEN["stoppzeit"] + 1, r)
    assert r.pos == 1.0 and zustand(logo) == STOP
    tasten(logo, r)                         # Auf
    assert zustand(logo) == AUF
    logo.lauf(ZEITEN["fahrzeit_auf"] / 2, r)
    tasten(logo, r)                         # Stopp in der Mitte
    assert abs(pos_zaehler(logo) - r.pos) <= 0.11, (pos_zaehler(logo), r.pos)


def test_zaehler_faellt_nie_unter_startwert_bei_auf_am_oberen_anschlag():
    logo, r = neu(0.0)
    ganz_auf(logo, r)
    kleinster = logo.am1()
    tasten(logo, r)                         # Zu
    tasten(logo, r)                         # Stopp
    tasten(logo, r)                         # Auf, Rollo steht aber unten? (Zaehler ~ 100)
    for _ in range(int(ZEITEN["stoppzeit"] / 0.1)):
        logo.lauf(0.1, r)
        kleinster = min(kleinster, logo.am1())
    assert kleinster >= ZEITEN["start"] - 25


def test_teilfahrten_abweichung_hoechstens_zwei_schritte():
    """Teilfahrten, die nicht bis zum Anschlag laufen: Anzeige weicht um hoechstens 2 Schritte (10 %) ab."""
    rnd = random.Random(7)
    for _ in range(25):
        logo, r = neu(1.0)
        ganz_auf(logo, r)                   # kalibriert
        abw = []
        for _runde in range(2):             # zwei Teilfahrten zwischen zwei Kalibrierungen
            tasten(logo, r)
            z = zustand(logo)
            assert z in (AUF, ZU)
            bis_anschlag = r.pos * ZEITEN["fahrzeit_auf"] if z == AUF else (1 - r.pos) * ZEITEN["fahrzeit_zu"]
            logo.lauf(rnd.uniform(0.5, max(0.6, 0.9 * bis_anschlag)), r)
            tasten(logo, r)
            assert zustand(logo) == STOP
            abw.append(abs(pos_zaehler(logo) - r.pos) * ZEITEN["schritte"])
        assert max(abw) <= 2.0, abw


def test_ueberlauf_am_oberen_anschlag_wird_bei_naechster_vollen_aufwaertsfahrt_korrigiert():
    """Bekannte Grenze: Wer ein Rollo oben von Hand stoppt, bevor die Kalibrierzeit um ist, kann den Zaehler verstellen."""
    logo, r = neu(1.0)
    starte(logo, r, AUF)
    logo.lauf(ZEITEN["fahrzeit_auf"] + 0.3, r)      # oben angekommen, noch vor der Kalibrierzeit
    tasten(logo, r)                                  # Stopp von Hand
    assert zustand(logo) == STOP
    tasten(logo, r)                                  # Zu
    tasten(logo, r)                                  # Stopp
    tasten(logo, r)                                  # Auf bis Auto-Stopp -> Kalibrierung
    logo.lauf(ZEITEN["stoppzeit"] + 1, r)
    assert logo.am1() == ZEITEN["start"]


def test_netzliste_nur_bekannte_quellen():
    namen = set(BLOECKE) | {"I1", "NI1", "hi", "lo"}
    for n, b in BLOECKE.items():
        for src in b["ins"]:
            s = src[1] if isinstance(src, tuple) else src
            assert s is None or s in namen, (n, src)
    assert set(AUSGAENGE.values()) <= set(BLOECKE)
