# Für Entwickler: Repository pflegen

Diese Seite ist für den, der die Integration weiterentwickelt. **Nutzer brauchen sie nicht.**

## Neue Version veröffentlichen

1. Änderungen machen und die Versionsnummer in `custom_components/siemens_logo/manifest.json` erhöhen
   (und `LOGO_ROLLO_CARD_VERSION` in `custom_components/siemens_logo/frontend/logo-rollo-card.js`).
2. Auf GitHub im Repository ganz oben bleiben → **Add file → Upload files** → den **Inhalt des entpackten Ordners**
   (nicht aus der geöffneten ZIP ziehen, sonst gehen die Unterordner verloren) hineinziehen → **Commit changes**.
3. Das **Release entsteht automatisch** durch `.github/workflows/release.yml`, wenn die Versionsnummer neu ist.
   Unter *Actions* siehst du den Ablauf, unter *Releases* das Ergebnis. Notfalls *Actions → Release automatisch erstellen → Run workflow*.
   Dafür muss unter *Settings → Actions → General → Workflow permissions* **Read and write permissions** stehen.
4. Der Marketplace erkennt die neue Version über das Release.

## Struktur des Repositories

```
.github/workflows/release.yml     automatisches Release
custom_components/siemens_logo/   die Integration (inkl. frontend/ mit der Karte)
docs/                             Bilder und diese Seite
tests/                            automatische Tests
hacs.json  README.md  pytest.ini  dashboard_beispiel.yaml
```

## Tests

```bash
pip install pytest pytest-asyncio pytest-homeassistant-custom-component python-snap7
pytest
```

## LOGO!-Beispielprogramm (Pläne und Simulation)

* `docs/logo_programm/modell.py` enthält die **Bausteinliste** (Netzliste) und einen Simulator.
* `docs/logo_programm/zeichnen.py` zeichnet daraus alle Pläne nach `docs/img/programm/` (braucht Playwright mit Chromium):
  `python docs/logo_programm/zeichnen.py`
* `tests/test_logo_programm.py` prüft die Logik (Schrittfolge, Auto-Stopp, Zähler, Kalibrierung, nie Auf und Zu gleichzeitig).
* Ändert sich ein Baustein oder eine Zeit, ändere sie in `modell.py` und zeichne die Bilder neu. Die Zahlen in der README (Zeiten, Startwert) müssen dazu passen.
