# Siemens LOGO! für Home Assistant

Verbindet eine **Siemens LOGO! (0BA7 / 0BA8, z. B. 8.FS4)** über das Netzwerk mit Home Assistant –
so wie im Tutorial-Video „Siemens LOGO – Visualisierung mit HMI Droid“, nur eben in Home Assistant statt in HMI Droid.

**Was daraus übernommen wurde (aus dem Video abgelesen):**

| Im Video (HMI Droid) | Hier in Home Assistant |
|---|---|
| Protokoll „Siemens S7 (ISO on TCP)“, Port **102** | gleich (S7-Protokoll, Port 102) |
| Datenbaustein **1** (= VM-Speicher der LOGO!) | gleich (DB1) |
| Taster „Schalter an / aus“ (setzt/löscht ein Bit, z. B. 10.1) | **Schalter** |
| Taster (kurz gedrückt, Bit 10.2) | **Taster** |
| LED-Anzeigen Q1…Q4 | **Anzeigen (Binärsensoren)** |
| Zahlenanzeige (AI1, AM1) | **Sensor** |
| Eingabefeld / Slider für Analogwert | **Zahleneingabe** |

Die Optik (Dashboard) ist frei gestaltet, ein Beispiel liegt in `dashboard_beispiel.yaml`.

---

## Schritt 1 – LOGO! vorbereiten (einmalig)

Das passiert in **LOGO!Soft Comfort** auf dem PC, nicht in Home Assistant.

1. **Ethernet-Verbindung als Server anlegen**
   *Tools → Ethernet Connections* → Rechtsklick auf „Ethernet Connections“ → *Add connections* →
   Doppelklick auf die neue Verbindung → **Server Connection** wählen →
   Haken bei **Accept all connections** setzen → Dialoge bestätigen →
   Konfiguration auf die LOGO! **übertragen**. *(Quelle: Snap7-Doku, siehe unten)*
2. **IP-Adresse der LOGO!** merken (im Video: `192.168.1.94`). Sie sollte fest vergeben sein.
3. **Werte, die Home Assistant schreiben soll, brauchen „Netzwerkeingänge“.**
   Im Video wurden dafür Netzwerkeingänge (NI) im Schaltplan benutzt und ihnen **VM-Adressen** zugewiesen:

   | Funktion im Video | Netzwerkeingang | VM-Adresse |
   |---|---|---|
   | Schalter an/aus | NI1 | `V10.1` |
   | Taster | NI2 | `V10.2` |
   | Analogwert „+“ / „−“ | NI3 / NI4 | `V10.3` / `V10.4` |

   Der analoge Netzwerkeingang (NAI1, „Analogwert einstellen“) hat ebenfalls eine VM-Adresse – **lies sie an deinem
   Block in LOGO!Soft ab** (im Video steht sie neben dem Block, vermutlich `VW3`; bitte gegen dein Programm prüfen).
   **Diese Adressen trägst du später in Home Assistant ein.**
4. Gelesen werden können Eingänge, Ausgänge, Merker und Analogwerte direkt über ihren Namen (`Q1`, `I2`, `M3`, `AI1`, `AM1`).
5. LOGO! in den Betriebszustand **RUN** bringen.

---

## Schritt 2 – Dateien auf GitHub bereitstellen (für HACS)

HACS installiert nur aus einem **GitHub-Repository**. Das machst du am besten am PC (im Browser per Drag & Drop):

1. Bei [github.com](https://github.com) anmelden (kostenloses Konto).
2. *New repository* → Name z. B. `ha-siemens-logo` → **Public** → *Create repository*.
3. *Add file → Upload files* → den **Inhalt dieses Ordners** hineinziehen
   (Ordner `custom_components`, Datei `hacs.json`, `README.md` …) → *Commit changes*.
4. *Optional:* in `custom_components/siemens_logo/manifest.json` die beiden Adressen `DEIN-GITHUB-NAME` durch deinen
   GitHub-Namen ersetzen (nur für die Links in Home Assistant).

> Wenn du HACS nicht nutzen willst: Den Ordner `custom_components/siemens_logo` direkt nach
> `/config/custom_components/` kopieren und Home Assistant neu starten. Der Rest der Anleitung bleibt gleich.

## Schritt 3 – Über HACS installieren

HACS muss in Home Assistant bereits installiert sein (Anleitung: [hacs.xyz](https://hacs.xyz)).

1. Home Assistant öffnen (Browser oder Android-App) → **HACS**.
2. Oben rechts **⋮ → Benutzerdefinierte Repositories**.
3. Repository-URL einfügen (`https://github.com/DEIN-GITHUB-NAME/ha-siemens-logo`), Typ **Integration** → *Hinzufügen*.
4. „Siemens LOGO!“ in HACS öffnen → **Herunterladen**.
5. **Home Assistant neu starten** (*Einstellungen → System → Neu starten*).
   Beim ersten Start wird die Bibliothek `python-snap7` automatisch nachinstalliert – das kann eine Minute dauern.

## Schritt 4 – Verbindung einrichten

*Einstellungen → Geräte & Dienste → Integration hinzufügen → „Siemens LOGO!“*

| Feld | Bedeutung | Wert |
|---|---|---|
| Name des Geräts | Anzeigename, wird Teil der Entitätsnamen | z. B. `LOGO!` |
| IP-Adresse | Adresse der LOGO! | z. B. `192.168.1.94` |
| Port | S7-Protokoll | `102` |
| LOGO!-Modell | bestimmt, was `Q1`, `AI1` … bedeuten | `0BA8` = LOGO! 8 |
| Lokaler TSAP | „Absender-Kennung“ von Home Assistant | `03.00` |
| Remote-TSAP | „Empfänger-Kennung“ der LOGO! | `02.00` |

Die **TSAPs** sind eine Art Anschlussnummer des S7-Protokolls und gelten „über Kreuz“ (lokal = Home Assistant,
remote = LOGO!). Die Voreinstellung `03.00` / `02.00` stammt aus der Snap7-Dokumentation. Beim Speichern wird die
Verbindung sofort getestet; schlägt sie fehl, bekommst du eine Fehlermeldung (siehe *Fehlersuche*).

Später änderbar: Geräte & Dienste → Siemens LOGO! → ⋮ → **Neu konfigurieren**.

## Schritt 5 – Werte anlegen

*Geräte & Dienste → Siemens LOGO! → **Konfigurieren***. Es erscheint ein Menü:

| Menüpunkt | Wofür |
|---|---|
| Einzelnen Wert hinzufügen | Anzeige, Schalter, Taster, Zahlenwert oder Zahleneingabe (je mit eigener Erklärung im Dialog) |
| Mehrere Ein-/Ausgänge auf einmal | z. B. Q1–Q4 in einem Rutsch |
| Werte entfernen | Fehlkonfiguriertes wieder löschen |
| Abfrage-Intervall ändern | Standard 2 Sekunden |
| **Speichern und beenden** | **Erst jetzt werden die Änderungen übernommen** |

**Empfohlene Reihenfolge – das Video-Beispiel nachbauen:**

1. *Mehrere Ein-/Ausgänge*: Bereich **Q**, von **1** bis **4** → Anzeigen Q1…Q4.
2. *Einzelner Wert → Schalter*: Name `Schalter`, Schreib-Adresse `V10.1`, Rückmeldung `Q1` (zeigt den echten Ausgang).
3. *Einzelner Wert → Taster*: Name `Taster`, Adresse `V10.2`.
4. *Einzelner Wert → Zahlenwert anzeigen*: Name `Analogeingang`, Adresse `AI1`, Einheit nach Bedarf.
5. *Einzelner Wert → Zahleneingabe*: Name `Sollwert`, Adresse = VM-Adresse deines NAI1 (z. B. `VW3`), Grenzen eintragen.
6. **Speichern und beenden.**

**Schreibweisen für Adressen** (alle gleichwertig): `Q1` · `V1064.0` · `DBX1064.0` · `1064.0`;
Wörter: `AI1` · `VW1032` · `DBW1032`. Zahlen sind **vorzeichenbehaftet** (−32768…32767); wer „Unsigned“ wie im Video möchte,
schaltet „Mit Vorzeichen“ im Dialog aus. Der **Faktor** rechnet um: liefert die LOGO! `215` für 21,5 °C → Faktor `0,1`.

Fest eingebaute Adressen (Quelle siehe unten):

| LOGO! 8 (0BA8) | Adresse | | LOGO! 7 (0BA7) | Adresse |
|---|---|---|---|---|
| I1–I24 | V1024.0 | | I1–I24 | V923.0 |
| Q1–Q20 | V1064.0 | | Q1–Q16 | V942.0 |
| M1–M64 | V1104.0 | | M1–M27 | V948.0 |
| AI1–AI8 | VW1032 | | AI1–AI8 | VW926 |
| AQ1–AQ8 | VW1072 | | AQ1–AQ2 | VW944 |
| AM1–AM64 | VW1118 | | AM1–AM16 | VW952 |

## Schritt 6 – Dashboard

`dashboard_beispiel.yaml` enthält eine fertige Ansicht (Kacheln für Schalter/Taster, Q1–Q4, Temperaturanzeige, Sollwert).
Einbinden: Dashboard → ⋮ → **Bearbeiten** → ⋮ → **Raw-Konfigurationseditor** → Inhalt als neue Ansicht einfügen.
Die Entitätsnamen (z. B. `switch.logo_schalter`) setzen sich aus Gerätename und Wertname zusammen –
bei anderen Namen die IDs entsprechend anpassen (*Einstellungen → Geräte & Dienste → Entitäten*).

---

## Fehlersuche

**„Keine Verbindung zur LOGO!“ beim Einrichten**

1. Ping auf die IP-Adresse möglich? Gleiches Netzwerk/VLAN wie Home Assistant?
2. Wurde die **Server-Verbindung** (Schritt 1) wirklich **auf die LOGO! übertragen**?
3. Greift gerade ein anderes Programm auf die LOGO! zu (HMI Droid, LOGO!Soft online)? Zum Test dort trennen.
4. **TSAP-Werte probieren.** Sie müssen zur Konfiguration in der LOGO! passen. Bekannte Varianten aus den Quellen:
   - Lokal `03.00` / Remote `02.00` (Snap7-Dokumentation, Voreinstellung)
   - Lokal `01.00` / Remote `01.00` (ibaPDA-Dokumentation für LOGO! 0BA8)

   Ändern über **Neu konfigurieren**. Welche Werte deine LOGO! erwartet, steht im Dialog der Server-Verbindung in LOGO!Soft.

**Wert zeigt „nicht verfügbar“:** Die Adresse existiert in der LOGO! nicht oder liegt außerhalb des lesbaren Bereichs.
Die anderen Werte laufen trotzdem weiter.

**Schalter/Taster ohne Wirkung:** Prüfen, ob die Adresse in LOGO!Soft wirklich einem **Netzwerkeingang** zugewiesen ist
und das Programm auf der LOGO! läuft. Beim Taster notfalls die Impulsdauer erhöhen.

Protokoll: *Einstellungen → System → Protokolle*. Für mehr Details in `configuration.yaml`:

```yaml
logger:
  logs:
    custom_components.siemens_logo: debug
```

---

## Technik & Tests

* Bibliothek: [python-snap7](https://pypi.org/project/python-snap7/) ≥ 3.7.0 (reines Python, keine Zusatzinstallation).
  Ältere Versionen setzen den Remote-TSAP beim Verbinden nicht zuverlässig, deshalb die Mindestversion.
* Es wird **eine** dauerhafte Verbindung gehalten; alle Werte werden pro Abfrage in möglichst wenigen Blöcken gelesen.
* Geprüft wurde mit einer **simulierten LOGO!** (snap7-Server): Einrichtung, Wertverwaltung, Lesen, Schalten, Taster,
  Zahleneingabe, Entladen (`pytest` im Ordner `tests`). **Gegen echte Hardware wurde nicht getestet** – die TSAP-Werte
  hängen von der Konfiguration deiner LOGO! ab.

## Quellen

* Einrichtung der LOGO! für Snap7, TSAP-Voreinstellung, V-Bereich = DB1: <https://snap7.sourceforge.net/logo.html>
* VM-Adressen der LOGO! 0BA7/0BA8: <https://www.frickelzeugs.de/logo-programmierung/vm-adressen-der-logo/>
  (im Tutorial-Video ebenfalls gezeigt)
* TSAP für LOGO! 0BA8 (`01.00`): ibaPDA-Dokumentation, S7-Xplorer-Modul LOGO
* python-snap7: <https://python-snap7.readthedocs.io/>
