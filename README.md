# Siemens LOGO! für Home Assistant

Verbindet eine **Siemens LOGO! (0BA7 / 0BA8, z. B. 8.FS4)** über das Netzwerk mit Home Assistant –
und macht sie in Home Assistant bedienbar: Ausgänge anzeigen, Schalter und Taster betätigen, Zahlenwerte lesen und schreiben, Rollos steuern.

**Was du damit machen kannst:**

| Was in der LOGO! | Entität in Home Assistant |
|---|---|
| Bit ein-/ausschalten (z. B. V10.1) | **Schalter** |
| Bit kurz auf 1 setzen (z. B. V10.2) | **Taster** |
| Ausgänge Q1…Q4, Eingänge, Merker lesen | **Anzeigen (Binärsensoren)** |
| Analogwerte lesen (AI1, AM1) | **Sensor** |
| Analogwert schreiben (Sollwert) | **Zahleneingabe** |
| Rollo mit Zähler (Position) | **Rollo** (Auf, Stopp, Ab, Position in %), auch mit nur einem Taster |

Die Optik (Dashboard) ist frei gestaltet, ein Beispiel liegt in `dashboard_beispiel.yaml`.

---

## Schritt 1 – LOGO! vorbereiten (einmalig)

Das passiert in **LOGO!Soft Comfort** auf dem PC, nicht in Home Assistant.

1. **Ethernet-Verbindung als Server anlegen**
   *Tools → Ethernet Connections* → Rechtsklick auf „Ethernet Connections“ → *Add connections* →
   Doppelklick auf die neue Verbindung → **Server Connection** wählen →
   Haken bei **Accept all connections** setzen → Dialoge bestätigen →
   Konfiguration auf die LOGO! **übertragen**. *(Quelle: Snap7-Doku, siehe unten)*
2. **IP-Adresse der LOGO!** merken (z. B. `192.168.1.94`). Sie sollte fest vergeben sein.
3. **Werte, die Home Assistant schreiben soll, brauchen „Netzwerkeingänge“.**
   Dafür legst du im Schaltplan Netzwerkeingänge (NI) an und weist ihnen **VM-Adressen** zu. Beispiel:

   | Funktion | Netzwerkeingang | VM-Adresse |
   |---|---|---|
   | Schalter an/aus | NI1 | `V10.1` |
   | Taster | NI2 | `V10.2` |
   | Analogwert „+“ / „−“ | NI3 / NI4 | `V10.3` / `V10.4` |

   Der analoge Netzwerkeingang (NAI1, „Analogwert einstellen“) hat ebenfalls eine VM-Adresse – **lies sie an deinem
   Block in LOGO!Soft ab** (z. B. `VW3`; bitte gegen dein Programm prüfen).
   **Diese Adressen trägst du später in Home Assistant ein.**
4. Gelesen werden können Eingänge, Ausgänge, Merker und Analogwerte direkt über ihren Namen (`Q1`, `I2`, `M3`, `AI1`, `AM1`).
5. LOGO! in den Betriebszustand **RUN** bringen.

---

## Schritt 2 – Installieren (Marketplace)

Seit Home Assistant 2026.11 ist HACS als **Marketplace** fest eingebaut (*Einstellungen → Marketplace*).
Ältere Home-Assistant-Versionen nutzen weiterhin HACS mit *⋮ → Benutzerdefinierte Repositories* (Typ **Integration**).

1. Home Assistant öffnen (Browser oder App) → **Einstellungen → Marketplace**.
2. Beim ersten Mal den Risikohinweis bestätigen.
3. **Add from link** wählen und diese Adresse einfügen: `https://github.com/Loewenalexander/ha-siemens-logo`
4. „Siemens LOGO!“ installieren. Falls Home Assistant einen Neustart verlangt: *Einstellungen → System → Neu starten*.
   Beim ersten Start wird die Bibliothek `python-snap7` automatisch nachinstalliert – das kann eine Minute dauern.

Du brauchst dafür **kein GitHub-Konto** und musst keine Dateien hochladen.

> **Ohne Marketplace:** Auf der GitHub-Seite *Code → Download ZIP*, entpacken und den Ordner `custom_components/siemens_logo`
> nach `/config/custom_components/` kopieren. Danach Home Assistant neu starten.

## Schritt 3 – Verbindung einrichten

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

## Schritt 4 – Werte anlegen

*Geräte & Dienste → Siemens LOGO! → **Konfigurieren***. Es erscheint ein Menü:

| Menüpunkt | Wofür |
|---|---|
| Einzelnen Wert hinzufügen | Anzeige, Schalter, Taster, Zahlenwert oder Zahleneingabe (je mit eigener Erklärung im Dialog) |
| Mehrere Ein-/Ausgänge auf einmal | z. B. Q1–Q4 in einem Rutsch |
| Werte entfernen | Fehlkonfiguriertes wieder löschen |
| Abfrage-Intervall ändern | Standard 2 Sekunden |
| **Speichern und beenden** | **Erst jetzt werden die Änderungen übernommen** |

**Empfohlene Reihenfolge zum Ausprobieren:**

1. *Mehrere Ein-/Ausgänge*: Bereich **Q**, von **1** bis **4** → Anzeigen Q1…Q4.
2. *Einzelner Wert → Schalter*: Name `Schalter`, Schreib-Adresse `V10.1`, Rückmeldung `Q1` (zeigt den echten Ausgang).
3. *Einzelner Wert → Taster*: Name `Taster`, Adresse `V10.2`.
4. *Einzelner Wert → Zahlenwert anzeigen*: Name `Analogeingang`, Adresse `AI1`, Einheit nach Bedarf.
5. *Einzelner Wert → Zahleneingabe*: Name `Sollwert`, Adresse = VM-Adresse deines NAI1 (z. B. `VW3`), Grenzen eintragen.
6. **Speichern und beenden.**

**Schreibweisen für Adressen** (alle gleichwertig): `Q1` · `V1064.0` · `DBX1064.0` · `1064.0`;
Wörter: `AI1` · `VW1032` · `DBW1032`. Zahlen sind **vorzeichenbehaftet** (−32768…32767); wer „Unsigned“ (0–65535) möchte,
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

## LOGO!-Programm zum Nachbauen: Rollos mit nur einem Taster

Dieses Beispiel stammt aus einer laufenden Anlage (LOGO! 8, 0BA8): ein Raum mit 1 bis 3 Rollos, **ein** Taster, ein Motor je Fenster.
Mit diesem Programm funktioniert die Integration am besten. Du kannst es Block für Block nachbauen.

![Gesamtes Programm](docs/img/logo-gesamt.png)

### Was das Programm kann

* **Ein Taster für alles.** Jeder Tastendruck schaltet einen Schritt weiter: *Fahrt in eine Richtung → Stopp → Fahrt in die Gegenrichtung → Stopp → …*
* **Zwei Taster in einem:** der echte Taster am Eingang der LOGO! **und** ein Netzwerkeingang, den Home Assistant „drückt“.
* **Bis zu 3 Rollos im Raum** laufen gemeinsam (je Fenster ein Auf- und ein Zu-Ausgang, parallel geschaltet).
* **Zeitbegrenzung:** Nach der eingestellten Zeit (im Beispiel 20 s) stoppt die LOGO! das Rollo selbst.
* **Positionszähler:** Ein Zähler zählt mit, solange das Rollo fährt. Beim Hochfahren wird er automatisch auf 0 gesetzt (Kalibrierung).
  Home Assistant liest den Zähler (`AM1`) und rechnet ihn in Prozent um.

### Was du brauchst

* LOGO! 8 (Version FS4, 0BA8) mit Relaisausgängen und LOGO!Soft Comfort auf dem PC
* je Fenster ein Rollomotor mit **3 Adern: L auf, L zu, N** und **Endschaltern im Motor** (der Motor schaltet am oberen und unteren Anschlag selbst ab)
* ein Taster am Eingang der LOGO! (im Beispiel `I9`)

> **Sicherheit:** Arbeiten an 230 V nur durch eine Elektrofachkraft. Die Auf- und die Zu-Ader dürfen nie gleichzeitig Spannung bekommen.
> In diesem Programm schaltet jeweils nur eine Gruppe (Auf **oder** Zu). Prüfe das nach dem Aufbau mit dem Test am Ende.

### Anschluss

| Was | Wohin |
|---|---|
| Taster | Eingang der LOGO! (im Beispiel `I9`) |
| Ader „L auf“ der Rollomotoren | Ausgänge der Gruppe **Auf**: im Beispiel `Q5`, `Q8`, `Q9` (je Fenster einer) |
| Ader „L zu“ der Rollomotoren | Ausgänge der Gruppe **Zu**: im Beispiel `Q6`, `Q7`, `Q12` (je Fenster einer) |
| Ader „N“ | Neutralleiter, **nicht** über die LOGO! geschaltet |

Hast du nur 1 oder 2 Fenster, lässt du die übrigen Ausgänge einfach weg. Die Ausgänge einer Gruppe hängen am selben Block.

### Programm in 6 Schritten

**Schritt 1 – Taster zusammenführen** (`B111`, ODER)
Lege den Eingang `I9` (Taster) und einen **Netzwerkeingang** (im Beispiel `NI6` mit VM-Adresse `V10.0`) an.
Beide gehen auf ein **ODER** (`B111`). Ein Druck am Taster **oder** der Impuls aus Home Assistant löst dasselbe aus.
Die VM-Adresse des Netzwerkeingangs trägst du später in Home Assistant als Taster ein.

**Schritt 2 – Sammel-ODER** (`B082`, ODER)
`B082` bekommt den Ausgang von `B111` und zusätzlich den **Auto-Stopp** aus Schritt 5 (`B083`).
Sein Ausgang ist der „Tastendruck“ für die Schrittfolge. Der Auto-Stopp wirkt also wie ein weiterer Tastendruck.

**Schritt 3 – Schrittfolge: vier Auf-/Ab-Zähler und vier Merker**

![Schrittfolge](docs/img/logo-schrittfolge.png)

Es werden vier **Auf-/Ab-Zähler** gebraucht, jeder mit einem **Merker** am Ausgang. Alle haben Startwert 0 und **Remanenz aus**
(nach einem Stromausfall beginnt die Folge neu).

| Zähler | Zählt | Richtung (Dir) | Einschalten / Ausschalten | Merker |
|---|---|---|---|---|
| `B072` | jeden Impuls von `B082` | `B073` = UND aus Impuls von `B082` und `M22` | an bei 1, aus bei 3 | `M22` |
| `B071` | jeden Impuls von `B082` | `B074` = UND aus Impuls von `B082` und `M32` | an bei 3, aus bei 4 | `M32` |
| `B075` | jede Flanke von `M22` | `B076` = UND aus `M22` und `M23` | an bei 1, aus bei 3 | `M23` |
| `B077` | jede Flanke von `M32` | `B078` = UND aus `M32` und `M24` | an bei 1, aus bei 3 | `M24` |

So entsteht die Folge. Jeder Tastendruck schaltet einen Schritt weiter, nach vier Schritten beginnt sie von vorn:

| Schritt | Gruppe **Auf** (`B079` = `M22` UND `M23`) | Gruppe **Zu** (`B080` = `M32` UND `M24`) |
|---|---|---|
| 1 | **an** | aus |
| 2 | aus (Stopp) | aus |
| 3 | aus | **an** |
| 4 | aus (Stopp) | aus |

Bei welchem Schritt die Folge nach dem Einschalten der LOGO! steht, hängt vom Zustand der Zähler ab. Wichtig ist nur die Reihenfolge:
Fahrt in eine Richtung, Stopp, Fahrt in die Gegenrichtung, Stopp. Home Assistant erkennt die aktuelle Richtung selbst.

**Schritt 4 – Ausgänge**

![Ausgänge](docs/img/logo-ausgaenge.png)

* `B079` (UND mit `M22` und `M23`) schaltet die Ausgänge der Gruppe **Auf**: `Q5`, `Q8`, `Q9`.
* `B080` (UND mit `M32` und `M24`) schaltet die Ausgänge der Gruppe **Zu**: `Q6`, `Q7`, `Q12`.

**Schritt 5 – Zeitbegrenzung** (`B084`, `B081`, `B083`)

![Zeitbegrenzung](docs/img/logo-zeit.png)

* `B081` (ODER) ist an, sobald **irgendein** Motorausgang an ist (Gruppe Auf oder Zu).
* `B084` ist ein Zeitglied. Der Taster (`B111`) startet es, im Beispiel mit **20 s**.
* `B083` (UND) verknüpft `B084` mit `B081`. Läuft nach Ablauf der Zeit noch ein Motor, gibt `B083` einen Impuls auf `B082` (Schritt 2).
  Das wirkt wie ein weiterer Tastendruck: Das Rollo **stoppt**.
* **Zeit messen:** Stoppe, wie lange dein Rollo für die längste Fahrt braucht, und trage die Zeit **etwas länger** ein.
  Ist die Zeit **zu kurz**, schaltet die LOGO! das Rollo ab, **bevor** es am Anschlag ist. Der Motor schaltet am Anschlag über seinen Endschalter selbst ab.

**Schritt 6 – Position zählen und Kalibrierung**

![Positionszähler](docs/img/logo-zaehler.png)

* Zwei **Taktgeber** (`B113` für Auf, `B115` für Zu) erzeugen Zählimpulse, **solange der jeweilige Ausgang an ist**
  (`B113` wird vom Ausgang `Q8` freigegeben, `B115` von `Q6`). Im Beispiel sind beide gleich eingestellt (Zeiten `00:01 s` und `00:50 s`, abgelesen vom Plan). Passe sie so an, dass der Zähler für deine Fahrzeit sinnvoll hochzählt.
* `B116` (ODER) führt beide Taktgeber zusammen auf den Eingang `Cnt` des **Auf-/Ab-Zählers** `B114`.
* Die Richtung (`Dir`) kommt vom Taktgeber der Gruppe Auf (`B113`). Beim Hochfahren zählt der Zähler also in die andere Richtung als beim Herunterfahren.
* **Kalibrierung:** `B117` ist eine Zeitfunktion (im Beispiel **20 s**), gestartet vom Ausgang `Q8` (Gruppe Auf).
  Läuft das Rollo so lange nach oben, setzt `B117` den Zähler `B114` über `R` auf **0**.
  So stimmt die Position immer wieder, auch wenn das Hochfahren etwas länger oder kürzer dauert als das Herunterfahren.
* Ein **Analog-Multiplexer** (`B112`) gibt den Zählerstand von `B114` an den **Analogmerker `AM1`** aus.
  `AM1` hat die VM-Adresse `VW1118`. Diese Adresse liest Home Assistant.

### Verbindung zu Home Assistant

Wie du das Rollo einrichtest, steht im Kapitel [Rollo einrichten](#rollo-einrichten-mit-positionsanzeige--schritt-für-schritt-für-einsteiger).
Für dieses Beispielprogramm trägst du ein:

| Feld in Home Assistant | Wert im Beispiel |
|---|---|
| Taster | die VM-Adresse deines Netzwerkeingangs, im Beispiel `V10.0` |
| Ab-Taster | leer lassen (Einzeltaster-Modus) |
| Zähler | `AM1` bzw. `VW1118` |
| Ausgang Auf (Rückmeldung) | `Q8` (oder der Auf-Ausgang des jeweiligen Fensters) |
| Ausgang Ab (Rückmeldung) | `Q6` (oder der Zu-Ausgang des jeweiligen Fensters) |
| Zählerwert „ganz zu“ / „ganz auf“ | Werte, die du am Anschlag **abliest** (siehe „Werte des Zählers herausfinden“) |

### Funktionstest nach dem Aufbau

1. LOGO! in **RUN**. Taster drücken: Das Rollo fährt in eine Richtung. Nochmal drücken: Es stoppt.
2. Nochmal: Es fährt in die **Gegenrichtung**. Nochmal: Es stoppt.
3. Fahre das Rollo ganz nach oben. Der Zähler (`AM1`) muss danach **0** zeigen (Kalibrierung).
4. Fahre es ganz nach unten und lies den Zählerwert ab. Das ist dein Wert für „ganz zu“.
5. Prüfe, dass **nie** Auf- und Zu-Ausgang gleichzeitig an sind.

---

## Rollo einrichten (mit Positionsanzeige) – Schritt für Schritt für Einsteiger

**Was du am Ende hast:** ein Rollo in Home Assistant mit den Tasten **Auf**, **Stopp**, **Ab**, einem **Schieber für die Position**
und der Anzeige „fährt auf / fährt zu“.

**Drei Begriffe in einfachen Worten**

* **Adresse** = die „Hausnummer“ eines Werts im Speicher der LOGO!, z. B. `V10.1` oder `VW1118`.
* **Netzwerkeingang** = ein „virtueller Taster“ in der LOGO!. Home Assistant drückt ihn für dich (kurz auf 1, dann wieder 0).
* **Zähler** = eine Zahl in der LOGO!, die mitzählt, solange das Rollo fährt (bei dir: 0 bis 15 Sekunden). Daraus berechnet Home Assistant die Position in Prozent.

**Das muss in deinem LOGO!-Programm vorhanden sein** (dein Programm hat vermutlich alles davon schon):

| Was | Wofür | Beispiel-Adresse |
|---|---|---|
| Netzwerkeingang „Taster“ (bzw. „Auf“) | startet das Rollo (bei zwei Tastern: nach oben) | `V10.1` |
| Netzwerkeingang „Ab“ (nur bei zwei Tastern) | startet das Rollo nach unten | `V10.2` |
| Zähler-Wert | Position (Zahl) | `VW1118` (= AM1) |
| *optional* Netzwerkeingang „Stopp“ | hält das Rollo an | `V10.3` |
| *optional* Ausgänge Auf/Ab | Rückmeldung „fährt gerade“ | `Q1`, `Q2` |

> **Zwei Arten von Rollo-Programmen werden unterstützt:**
>
> * **Ein Taster pro Rollo** (Folge Ab → Stopp → Auf → Stopp → …): Nur das Feld **Taster** ausfüllen, **Ab-Taster leer lassen**.
>   Home Assistant merkt sich die letzte Fahrtrichtung und prüft sie am Zähler bzw. an den Ausgängen. Ist die Richtung falsch erraten
>   (z. B. nach einem Neustart), korrigiert es automatisch mit Stopp und erneutem Druck.
> * **Zwei Taster** (Auf und Ab, je 1. Druck = Start, 2. Druck = Stopp): beide Felder ausfüllen.

### A. Adresse des Zählers finden

* **Weg 1 (am einfachsten): HMI Droid.** Dein Projekt öffnen, das Element antippen, mit dem du den Zähler angezeigt hast, in den
  Bearbeitungsmodus gehen und **Adresse** sowie **Typ** (Word/Byte) notieren.
* **Weg 2: LOGO!Soft.** Geht der Zählerwert an einen **analogen Merker (AM)**, kommt die Adresse aus der Tabelle oben:
  `AM1` = `VW1118`, `AM2` = `VW1120`, `AM3` = `VW1122` … Du kannst in Home Assistant auch direkt `AM1` eintragen.

### B. Werte des Zählers herausfinden („ganz zu“ und „ganz auf“)

1. *Konfigurieren → Einzelnen Wert hinzufügen → **Zahlenwert anzeigen***, Name `Zähler Rollo`, Adresse aus Schritt A → *Speichern und beenden*.
2. Fahre das Rollo **ganz zu** und lies den Wert ab, dann **ganz auf**. Beispiel: zu = `0`, auf = `150` (Zehntelsekunden) oder `15` (Sekunden).
3. Den Zähler-Sensor kannst du danach wieder entfernen (*Werte entfernen*) oder behalten.

### C. Rollo in Home Assistant anlegen

*Einstellungen → Geräte & Dienste → Siemens LOGO! → Zahnrad ⚙ → Einzelnen Wert hinzufügen → **Rollo***

| Feld | Was eintragen | Beispiel |
|---|---|---|
| Name des Rollos | frei wählbar | `Wohnzimmer` |
| Adresse des Zählers | aus Schritt A | `VW1118` |
| Taster (bei zwei Tastern: Auf-Taster) | Netzwerkeingang des Tasters | `V10.1` |
| Ab-Taster | nur bei zwei Tastern, sonst **leer** | `V10.2` |
| Stopp-Taster (optional) | nur wenn vorhanden, sonst leer | `V10.3` |
| Zählerwert bei ganz zu | aus Schritt B | `0` |
| Zählerwert bei ganz auf | aus Schritt B | `15` |
| Dauer des Tastendrucks | 500 ms reicht meist | `500` |
| Ausgang „fährt auf“ (optional) | Q-Ausgang, der beim Hochfahren aktiv ist | `Q1` |
| Ausgang „fährt zu“ (optional) | Q-Ausgang, der beim Runterfahren aktiv ist | `Q2` |

Danach **Speichern und beenden**. Das Rollo erscheint unter dem Gerät „LOGO!“.
Zählt dein Zähler beim **Schließen hoch** statt runter, trägst du die Werte einfach umgekehrt ein (ganz zu = 15, ganz auf = 0).

### D. Testen (in dieser Reihenfolge)

1. Das Rollo zeigt eine Position (nicht „nicht verfügbar“). Wenn doch: Adresse des Zählers prüfen.
2. **Auf** drücken → das Rollo fährt hoch, die Anzeige wechselt auf „öffnet“.
3. **Stopp** drücken → das Rollo hält an.
4. **Ab** drücken → es fährt nach unten.
5. Den **Schieber** auf 50 % ziehen → das Rollo fährt zur Mitte und hält an.

**Gut zu wissen**

* Die Position kommt aus dem Zähler. Das Rollo muss einmal ganz hoch und ganz runter gefahren sein, damit der Zähler stimmt.
* Fahrten auf **0 % oder 100 %** laufen bis zum Anschlag, dort stoppt deine LOGO! selbst.
* Zwischenpositionen sind etwa auf ±10 % genau (der Zähler wird nur ein paarmal pro Sekunde gelesen). Bei 15 Sekunden Fahrzeit ist das ca. 1 Sekunde.
* Mit den **Ausgängen** (optional) zeigt Home Assistant sicher an, ob das Rollo fährt. Ohne sie wird das aus der Zähler-Änderung abgeleitet.

**Wenn etwas nicht klappt**

| Beobachtung | Wahrscheinliche Ursache |
|---|---|
| Rollo „nicht verfügbar“ | Zähler-Adresse falsch oder nicht lesbar |
| Position springt falsch (z. B. 0 % bei offenem Rollo) | Werte „ganz zu / ganz auf“ vertauscht oder falsch |
| Taste wirkt gar nicht | Netzwerkeingang in der LOGO! nicht auf der angegebenen Adresse |
| Rollo stoppt nicht bei „Stopp“ | Ohne Stopp-Taster wird die Richtungstaste nochmal gedrückt – das muss in deinem Programm „Stopp“ bedeuten |
| Es fährt erst in die falsche Richtung | Beim Einzeltaster normal, wenn die Richtung nicht bekannt ist. Home Assistant korrigiert selbst |

---

## Update

Gibt es eine neue Version, zeigt Home Assistant unter *Einstellungen → Updates* einen Hinweis (im Marketplace ggf. *⋮ → Neu laden*).
**Aktualisieren** wählen und danach Home Assistant **neu starten**. Deine eingerichteten Werte und Rollos bleiben erhalten.
Zeigt die Dashboard-Karte nach dem Update noch das alte Aussehen, leere den Cache des Browsers bzw. der App.

## Dashboard-Karte für Rollos (einstellbar)

Die Integration bringt eine eigene Karte mit. Sie zeigt **alle Rollos aller LOGO!-Geräte** gemeinsam an
(z. B. LOGO! und LOGO2 in einer Liste). Pro Rollo: Name, **Position in %**, Fahrtrichtung, **Zählerwert mit Pfeil**
(↑ steigt / ↓ fällt), ein Balken und zwei große Taster **Auf** und **Zu** nebeneinander.
Der Taster der laufenden Richtung wird zu **Stopp**.

**Einbauen:**
1. Home Assistant nach dem Update **neu starten**, danach die Seite bzw. App **neu laden** (Cache leeren, falls die Karte nicht gefunden wird).
2. Dashboard → Stift → **Karte hinzufügen** → **„LOGO! Rollos“** suchen. Falls sie nicht in der Liste steht: ganz unten **Manuell** und einfügen:

```yaml
type: custom:logo-rollo-card
```

**Einstellen (ohne YAML):** Beim Bearbeiten der Karte öffnet sich ein Editor mit farbig getrennten, zuklappbaren Gruppen:

| Gruppe | Was du einstellst |
|---|---|
| **Allgemein** | Titel, Anzahl der Spalten (zwei Rollos nebeneinander: 2 Spalten) |
| **Taster Auf / Zu** | Beschriftung (Auf / Zu / Stopp), Symbole, Höhe, Anordnung (nebeneinander oder übereinander; automatisch übereinander bei schmalen Rollos) |
| **Feste Positionen** | Zweite Tastenreihe, z. B. 25 / 50 / 75 / 100 %. Die Werte änderst du selbst (mit Komma trennen), auch die Höhe der Tasten |
| **Anzeige** | Position der Prozentzahl (rechts neben dem Namen, unter dem Namen, automatisch oder ausgeblendet), ob die Prozentzahl „offen“ oder „zu“ bedeutet, Balken, Statustext, Zählerwert (aus = nur Prozentwert) |
| **Schriftgrößen** | Alle Schriften gemeinsam, außerdem getrennt (30–300 %): Titel, Name, Prozentzahl, Statustext, Zählerwert, Auf/Zu/Stopp, Prozent-Tasten. Dazu Höhe der Taster (bis 200 px) und Dicke des Balkens |
| **Farben** | Balken, Balken-Hintergrund, Taster, aktiver Taster, Taster-Schrift, Hintergrund je Rollo. „Standard“ setzt eine Farbe zurück |
| **Rollos** | Reihenfolge mit ▲ ▼, eigener Name, einzelne Rollos ausblenden |

Alles als YAML (alle Angaben sind optional):

```yaml
type: custom:logo-rollo-card
title: Rollos
columns: 0                 # 0 = automatisch, sonst 1-4
# Taster
label_up: Auf
label_down: Zu
label_stop: Stopp
show_icons: true
button_height: 52          # Höhe in px
button_layout: auto        # auto | side (nebeneinander) | stacked (übereinander)
# Feste Positionen (zweite Tastenreihe)
show_presets: true
preset_values: [25, 50, 75, 100]
preset_height: 40
# Anzeige
percent_position: auto     # auto | right | below | hidden
percent_shows: open        # Prozentzahl: open = offen, closed = zu
show_bar: true
bar_fills: open            # open = Balken zeigt "offen", closed = Balken zeigt "zu"
show_state: true           # Statustext
show_counter: true         # Zählerwert (false = nur Prozentwert)
# Schriftgrößen in % (100 = Standard, jeweils 30–300)
text_scale: 100            # alle Schriften gemeinsam (40–250)
title_size: 100            # Titel der Karte
name_size: 100             # Name des Rollos
percent_size: 100          # Prozentzahl
state_size: 100            # Statustext (fährt auf, offen ...)
counter_size: 100          # Zählerwert
button_size: 100           # Beschriftung Auf / Zu / Stopp
preset_size: 100           # Beschriftung der Prozent-Tasten
bar_height: 12             # Dicke des Balkens in px (2–40)
# Farben, alle optional
bar_color: "#4caf50"
bar_background: "#cccccc"
button_color: "#e0e0e0"
button_active_color: "#ff9800"
button_text_color: "#000000"
room_background: "#fafafa"
entities:                  # leer = alle Rollos automatisch
  - entity: cover.logo_wohnen_rollo
    name: Wohnzimmer
  - entity: cover.logo2_buero_rollo
    hidden: true
```

**Feste Positionen:** Bis zu vier Tasten stehen in einer Reihe (bei mehr Werten folgt eine zweite Reihe). Bei sehr schmalen Rollos entfällt das „%“-Zeichen auf den Tasten, damit alles lesbar bleibt. Die Werte beziehen sich auf die Einstellung „Prozentzahl bedeutet“. Steht sie auf „offen“, fährt „50 %“ auf halb offen. Steht sie auf „zu“, bedeutet „75 %“ drei Viertel zu. Die Taste der aktuell erreichten Position leuchtet.

**Vorschau in der Kartenauswahl:** Die Karte zeigt dort eine Live-Vorschau mit deinen echten Rollos. Ein festes Bild kann Home Assistant für eigene Karten nicht anzeigen.

**Designs (Themes):** Ohne eigene Farben nutzt die Karte die Farben des gewählten Home-Assistant-Designs (hell, dunkel oder eigenes Design).

Die Richtung steht auch als Attribut am Rollo (`zaehler_trend`: steigt/fällt/steht, `fahrtrichtung`: auf/zu/steht,
`zaehlerwert`) und kann in Automationen genutzt werden.

**Zähler läuft andersherum als gedacht?** Dann stimmen die Werte „ganz zu“ und „ganz auf“ im Rollo nicht (vertauscht).
Korrigiere sie unter *Zahnrad ⚙ → Wert bearbeiten oder einzeln löschen*, dann stimmen auch Prozentzahl und Positionsfahrt.
Nur das Aussehen des Balkens änderst du im Karten-Editor unter „Der Balken zeigt“.

## Einzelnen Wert ändern oder löschen

*Einstellungen → Geräte & Dienste → Siemens LOGO! → Zahnrad ⚙ → **Wert bearbeiten oder einzeln löschen***

1. Den Wert in der Liste auswählen.
2. Felder ändern und **Absenden**. Oder das Häkchen **Diesen Wert löschen** setzen und **Absenden**.
3. Im Menü ganz unten **Speichern und beenden**. Erst dann wird es übernommen.

Beim Ändern bleibt die Entität erhalten (Verlauf und Dashboard-Karten bleiben gültig).

## Dashboard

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
* TSAP für LOGO! 0BA8 (`01.00`): ibaPDA-Dokumentation, S7-Xplorer-Modul LOGO
* python-snap7: <https://python-snap7.readthedocs.io/>

## Schnell hintereinander gedrückte Tasten

Drückst du Auf, Zu, eine Prozent-Taste oder Stopp schnell nacheinander, gilt **der zuletzt gedrückte Befehl**. Ältere Befehle, die noch nicht gestartet sind, verfallen, eine laufende Positionsfahrt wird beendet. Der Taster der LOGO! wird nie von zwei Befehlen gleichzeitig gedrückt. Zwischen zwei Befehlen liegt eine kurze Wartezeit von etwa einer Viertelsekunde.

## Anzeige in Echtzeit

Fährt mindestens ein Rollo, fragt die Integration die LOGO! automatisch jede Sekunde ab (sonst im eingestellten Takt, Standard 2 Sekunden). So laufen **alle** Rollos in der Anzeige live mit, auch wenn mehrere gleichzeitig fahren. Steht alles, geht es zurück zum normalen Takt.
