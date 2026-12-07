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

Du hast nur **einen Taster** pro Raum und willst trotzdem Auf, Stopp und Zu? Dann baust du dieses Programm in LOGO!Soft Comfort nach.
Es sind **15 Bausteine**, aufgeteilt in **7 kleine Bauschritte**. Jeder Bauschritt hat ein Bild, eine Liste und einen Test.

> **Was dir das Programm bringt**
> * Ein Taster macht: **Auf → Stopp → Zu → Stopp → Auf …**
> * Home Assistant „drückt“ denselben Taster über einen Netzwerkeingang.
> * Bis zu **3 Fenster** im Raum fahren gemeinsam.
> * Nach einer eingestellten Zeit stoppt die LOGO! von selbst (Auto-Stopp).
> * Ein Zähler merkt sich die **Position** (für die Prozentanzeige in Home Assistant) und setzt sich ganz oben selbst auf null (Kalibrierung).

> **Ehrlicher Hinweis:** Dieses Programm wurde nach dem Prinzip einer laufenden Anlage neu entworfen und in einer **Simulation** geprüft
> (Test `tests/test_logo_programm.py`). Auf einer echten LOGO! mit Motoren wurde **diese Version noch nicht** getestet.
> Teste deshalb zuerst in der Simulation von LOGO!Soft und danach **ohne angeschlossene Motoren** (siehe „Test“).

**Das Gesamtbild** (alle 15 Bausteine; zum Vergrößern anklicken):

![Gesamtplan](docs/img/programm/gesamt.png)

### 1. So funktioniert es (in 4 Sätzen)

1. Jeder Tastendruck schaltet **„Motor an“ ↔ „Motor aus“** um (Block 3 FAHRT).
2. Nach jedem Stopp wechselt die **Richtung** (Block 5 RICHTUNG). So folgt auf Auf immer Zu und auf Zu immer Auf.
3. **AUF** ist „Motor an und Richtung = Auf“, **ZU** ist „Motor an und Richtung = Zu“. Beide gleichzeitig ist unmöglich.
4. Läuft der Motor länger als eingestellt, kommt von selbst ein „Tastendruck“ (Auto-Stopp). Das schützt, wenn der Motor am Anschlag selbst abgeschaltet hat.

![Zeitdiagramm](docs/img/programm/zeit.png)

So liest du das Bild: **1** Zu starten, **2** Stopp, **3** Auf, **4** Stopp, **5** Zu und nicht mehr drücken: Nach 21 s stoppt der Auto-Stopp von selbst.
**6** Auf bis ganz oben: Der Zähler wird bei 100 neu gesetzt. Grüne Linie = der Zähler (`AM1`).

### 2. Das brauchst du

* LOGO! 8 (0BA8) mit Relaisausgängen und **LOGO!Soft Comfort** (ab Version 8.1, sonst gibt es keine Netzwerkeingänge)
* je Fenster ein Rollomotor mit **3 Adern: L auf, L zu, N** und **Endschaltern im Motor** (der Motor schaltet oben und unten selbst ab)
* **1 Taster** am LOGO!-Eingang (im Beispiel `I1`)
* eine **Stoppuhr** (Handy reicht)

> **Sicherheit:** Arbeiten an 230 V nur durch eine Elektrofachkraft. „L auf“ und „L zu“ dürfen **nie gleichzeitig** Spannung bekommen.
> Das Programm verhindert das (AUF und ZU schließen sich aus). Prüfe es trotzdem beim Test.

**Anschluss** (je ein Auf- und ein Zu-Ausgang pro Fenster):

| Fenster | L auf an | L zu an |
|---|---|---|
| 1 | `Q1` | `Q2` |
| 2 | `Q3` | `Q4` |
| 3 | `Q5` | `Q6` |

`N` kommt direkt vom Neutralleiter, **nicht** über die LOGO!. Hast du nur 1 oder 2 Fenster, lässt du die übrigen Ausgänge weg.
`Q5` und `Q6` gibt es nur mit einem **Erweiterungsmodul** (die LOGO! hat 4 Ausgänge).

### 3. Zeiten messen (5 Minuten, einmal pro Raum)

Miss mit der Stoppuhr, wie lange das Rollo für die **ganze** Strecke braucht. Dann rechnest du die Werte aus der Tabelle aus.

| Messung | Beispiel |
|---|---|
| **Tu** = ganz unten → ganz oben (Auf) | 18 s |
| **Td** = ganz oben → ganz unten (Zu) | 16 s |

| Einstellung | Rechnung | Beispiel |
|---|---|---|
| Auto-Stopp-Zeit | längere Fahrzeit + 3 s | 18 + 3 = **21 s** |
| Kalibrier-Zeit | Tu + 1 s (muss **kleiner** als Auto-Stopp sein) | 18 + 1 = **19 s** |
| Takt Auf (`TH` und `TL`, beide gleich) | Tu ÷ 40 | 18 ÷ 40 = **0,45 s** |
| Takt Zu (`TH` und `TL`, beide gleich) | Td ÷ 40 | 16 ÷ 40 = **0,40 s** |

* **Auto-Stopp zu kurz?** Dann schaltet die LOGO! das Rollo ab, **bevor** es am Anschlag ist. Lieber etwas länger einstellen.
* Warum „÷ 40“? Der Zähler soll bei einer ganzen Fahrt genau **20 Schritte** zählen. Ein Schritt besteht aus `TH` + `TL`, also: Fahrzeit ÷ 20 ÷ 2.
* Ist deine Fahrzeit **kürzer als 12 s**, wird der Takt zu schnell (der Zähler schafft nur etwa 4 Zählungen pro Sekunde). Rechne dann mit **÷ 20** und
  trage beim Zähler `Ein = Aus = 110` ein (10 statt 20 Schritte). In Home Assistant ist „ganz zu“ dann ebenfalls `110`.

### 4. Alle Bausteine auf einen Blick

LOGO!Soft vergibt eigene Nummern (`B001` …). Die Nummern **1 bis 15** hier sind nur zum Wiederfinden in den Bildern und im Text.
Die Bausteine findest du in LOGO!Soft in den Listen **Grundfunktionen** (UND, ODER, NICHT) und **Sonderfunktionen** (alle anderen).

| Nr. | Name | Baustein | Einstellung |
|---|---|---|---|
| 1 | TASTE | ODER | – |
| 2 | IMPULS | ODER | – |
| 3 | FAHRT | Stromstoßrelais | Remanenz **aus** |
| 4 | NICHT | NICHT | – |
| 5 | RICHTUNG | Stromstoßrelais | Remanenz **aus** |
| 6 | AUF | UND | 2. Eingang **negiert** |
| 7 | ZU | UND | – |
| 8 | AUTO-STOPP | Einschaltverzögerung | T = Auto-Stopp-Zeit (21 s) |
| 9 | TAKT AUF | Asynchroner Impulsgeber | TH = TL = Tu ÷ 40 (0,45 s) |
| 10 | ZU ZÄHLEN | UND | 2. Eingang **negiert** |
| 11 | TAKT ZU | Asynchroner Impulsgeber | TH = TL = Td ÷ 40 (0,40 s) |
| 12 | TAKT | ODER | – |
| 13 | KALIBRIEREN | Einschaltverzögerung | T = Tu + 1 s (19 s) |
| 14 | ZÄHLER | Vor-/Rückwärtszähler | Start **100**, Ein = Aus = **120**, Remanenz **aus** |
| 15 | AUSGABE | Analog-Multiplexer | En = `hi`, S1 = S2 = `lo`, V1 = Zählerstand von Block 14 |

Dazu kommen die Ein- und Ausgänge: `I1` (Taster), `NI1` (Netzwerkeingang), `Q1` bis `Q6` und der Analogmerker `AM1`.

**So gehst du vor:** Baue die Bauschritte **nacheinander** und teste nach jedem. Die **Bauschritte 1 bis 4** (Teil A) bringen schon die Rollos zum Fahren.
Die **Bauschritte 5 bis 7** (Teil B) melden die **Position** an Home Assistant. Ohne sie weiß Home Assistant nicht, wo das Rollo steht. **Baue alle 7 Bauschritte.**

### Teil A – Rollo fahren

#### Bauschritt 1: Taster

![Bauschritt 1](docs/img/programm/schritt1.png)

1. Lege den Eingang **`I1`** an (dein Taster).
2. Lege einen **Netzwerkeingang `NI1`** an und weise ihm eine **VM-Adresse** zu, im Beispiel **`V10.0`** (siehe Schritt 1, Punkt 3, weiter oben). Diese Adresse trägst du später in Home Assistant als Taster ein.
3. Lege einen **ODER**-Baustein an (Block **1 TASTE**).
4. Verbinde `I1` mit Eingang 1 und `NI1` mit Eingang 2.

**Test:** Klicke in der Simulation `I1` an: Der Ausgang von Block 1 wird 1. Dasselbe passiert bei `NI1`.

#### Bauschritt 2: „Fährt es?“ und „Richtung“

![Bauschritt 2](docs/img/programm/schritt2.png)

1. Lege **Block 2 IMPULS** an: ein **ODER**. Verbinde den Ausgang von Block 1 mit Eingang 1. Eingang 2 bleibt vorerst frei.
2. Lege **Block 3 FAHRT** an: ein **Stromstoßrelais**, Remanenz **aus**. Verbinde Block 2 mit **`Trg`**. `S` und `R` bleiben frei.
3. Lege **Block 4 NICHT** an. Verbinde Block 3 mit seinem Eingang.
4. Lege **Block 5 RICHTUNG** an: ein zweites **Stromstoßrelais**, Remanenz **aus**. Verbinde Block 4 mit **`Trg`**. `S` und `R` bleiben frei.

*Gedankenstütze:* Das Stromstoßrelais wechselt bei **jedem Impuls** seinen Zustand (Handbuch: bei jedem Wechsel von 0 nach 1 an `Trg`).
Block 3 sagt also „Motor läuft: ja/nein“. Block 4 dreht das Signal um. Wenn der Motor **ausgeht**, wird Block 4 **an**, und genau das schaltet Block 5 um.

**Test:** Klicke `I1`: Block 3 wird 1. Nochmal: Block 3 wird 0 **und** Block 5 wechselt seinen Zustand.

#### Bauschritt 3: Ausgänge

![Bauschritt 3](docs/img/programm/schritt3.png)

1. Lege **Block 6 AUF** an: ein **UND**. Eingang 1 = Block 3. Eingang 2 = Block 5, aber **negiert** (Kringel am Eingang; Rechtsklick auf den Anschluss → negieren. Alternativ schaltest du einen NICHT-Baustein davor).
2. Lege **Block 7 ZU** an: ein **UND**. Eingang 1 = Block 3. Eingang 2 = Block 5 (nicht negiert).
3. Lege die Ausgänge an: **`Q1`, `Q3`, `Q5`** an Block 6 (Auf). **`Q2`, `Q4`, `Q6`** an Block 7 (Zu). Nur so viele, wie du Fenster hast.

**Test:** Klicke `I1` mehrmals. Es muss kommen: Auf (`Q1`) → alles aus → Zu (`Q2`) → alles aus → Auf …
Gleich nach dem Einschalten kann die erste Fahrt auch Zu sein. Wichtig ist nur: Auf und Zu wechseln sich ab und sind **nie gleichzeitig** an.

#### Bauschritt 4: Auto-Stopp

![Bauschritt 4](docs/img/programm/schritt4.png)

1. Lege **Block 8 AUTO-STOPP** an: eine **Einschaltverzögerung**, `T` = deine **Auto-Stopp-Zeit** (Beispiel 21 s). `R` bleibt frei.
2. Verbinde Block 3 (FAHRT) mit **`Trg`**.
3. Verbinde den Ausgang von Block 8 mit **Eingang 2 von Block 2 IMPULS**. Das ist die einzige „Schleife“ im Programm (orange im Bild).

Jetzt ist Teil A fertig: Die Rollos fahren. Läuft der Motor länger als 21 s, kommt von selbst ein „Tastendruck“, und das Rollo stoppt.

**Test:** `I1` einmal klicken und **nichts mehr tun**: Nach 21 s gehen die Ausgänge aus. Beim nächsten Klick fährt das Rollo in die **Gegenrichtung**.

### Teil B – Position melden

#### Bauschritt 5: Takt zum Zählen

![Bauschritt 5](docs/img/programm/schritt5.png)

1. **Block 9 TAKT AUF:** ein **Asynchroner Impulsgeber**. `En` = Block 6 (AUF). `Inv` frei. `TH` = `TL` = Tu ÷ 40 (Beispiel 0,45 s).
2. **Block 10 ZU ZÄHLEN:** ein **UND**. Eingang 1 = Block 7 (ZU). Eingang 2 = Ausgang von Block 14, **negiert** (die Leitung ziehst du in Bauschritt 6).
3. **Block 11 TAKT ZU:** ein **Asynchroner Impulsgeber**. `En` = Block 10. `Inv` frei. `TH` = `TL` = Td ÷ 40 (Beispiel 0,40 s).
4. **Block 12 TAKT:** ein **ODER**. Eingang 1 = Block 9, Eingang 2 = Block 11.

*Gedankenstütze:* Solange das Rollo fährt, tickt ein Takt. Die Takte sind so eingestellt, dass eine **ganze Fahrt genau 20 Ticks** ergibt.
Block 10 stoppt den Takt beim Zufahren, wenn der Zähler „voll“ ist. So zählt der Zähler am unteren Anschlag nicht weiter, falls der Auto-Stopp noch läuft.

#### Bauschritt 6: Zähler und Kalibrierung

![Bauschritt 6](docs/img/programm/schritt6.png)

1. **Block 13 KALIBRIEREN:** eine **Einschaltverzögerung**, `T` = Tu + 1 s (Beispiel 19 s). `Trg` = Block 6 (AUF). `R` frei.
2. **Block 14 ZÄHLER:** ein **Vor-/Rückwärtszähler**. Einstellungen: Startwert **100**, `Ein` = **120**, `Aus` = **120**, Remanenz **aus**.
   * `Cnt` = Block 12 (TAKT)
   * `Dir` = Block 6 (AUF)
   * `R` = Block 13 (KALIBRIEREN)
3. Verbinde den Ausgang **Q von Block 14** mit dem negierten Eingang 2 von Block 10 (aus Bauschritt 5). Das ist die zweite orange Leitung.

*Gedankenstütze:* `Dir = 0` zählt **vorwärts**, `Dir = 1` zählt **rückwärts** (Handbuch). Beim **Zufahren** steigt der Zähler von 100 auf 120, beim **Auffahren** sinkt er von 120 auf 100.
Fährt das Rollo **länger als Tu + 1 s** nach oben, ist es sicher ganz oben. Dann setzt Block 13 den Zähler wieder auf **100** (Kalibrierung).
Der Startwert 100 (statt 0) sorgt dafür, dass der Zähler nie unter 0 fällt.

#### Bauschritt 7: Zählerstand für Home Assistant

![Bauschritt 7](docs/img/programm/schritt7.png)

1. **Block 15 AUSGABE:** ein **Analog-Multiplexer**. `En` = Konstante **`hi`**, `S1` = **`lo`**, `S2` = **`lo`**.
2. Beim Parameter **`V1`** gibst du keine Zahl ein, sondern wählst den **Aktualwert von Block 14 (ZÄHLER)** (Handbuch: Die Werte V1 bis V4 können auch Aktualwerte anderer Funktionen sein).
3. Lege den **Analogmerker `AM1`** an und verbinde den Ausgang von Block 15 damit.

`AM1` hat die VM-Adresse `VW1118`. Diese Adresse liest Home Assistant.

**Test:** In der Simulation steigt `AM1` beim Zufahren von 100 auf 120 und sinkt beim Auffahren auf 100.

### Zum Schluss: Vergleiche mit dem Gesamtplan

Wenn alles gebaut ist, sollte dein Plan so aussehen wie das **Gesamtbild** am Anfang dieses Kapitels. Hier ist es in zwei größeren Hälften.
Gleiche Namen mit Pfeil im Bild sind in LOGO!Soft normale Leitungen (oder Konnektoren).

![Teil A – Rollo fahren](docs/img/programm/teil_a.png)

![Teil B – Position melden](docs/img/programm/teil_b.png)

### Test mit der echten LOGO!

1. **Erst ohne Motoren:** Klemme „L auf“ und „L zu“ ab. Programm in die LOGO! übertragen, **RUN**.
2. Taster drücken: Ein Ausgang schaltet ein (Relais klickt). Nochmal: aus. Nochmal: der **andere** Ausgang.
3. Prüfe mit dem Messgerät, dass **nie** „L auf“ und „L zu“ gleichzeitig Spannung haben (nur Elektrofachkraft).
4. Klemme die Motoren wieder an. Taster drücken: Das Rollo muss in die erwartete Richtung fahren. Wenn nicht, vertausche „L auf“ und „L zu“ am Motor.
5. Fahre ganz nach oben und warte, bis die LOGO! von selbst stoppt. `AM1` muss **100** zeigen.
6. Fahre ganz nach unten. `AM1` muss **etwa 120** zeigen. Ist es deutlich anders: Takt-Zeiten (Bauschritt 5) prüfen.

### In Home Assistant eintragen

Wie du das Rollo anlegst, steht im Kapitel [Rollo einrichten](#rollo-einrichten-mit-positionsanzeige--schritt-für-schritt-für-einsteiger).
Für dieses Programm trägst du ein. Du legst **ein** Rollo für den **ganzen Raum** an, denn alle Fenster fahren gemeinsam:

| Feld in Home Assistant | Wert |
|---|---|
| Taster | `V10.0` (der Netzwerkeingang `NI1`) |
| Ab-Taster | **leer lassen** (ein Taster für alles) |
| Adresse des Zählers | `AM1` oder `VW1118` |
| Zählerwert bei ganz zu | `120` |
| Zählerwert bei ganz auf | `100` |
| Ausgang „fährt auf“ | `Q1` |
| Ausgang „fährt zu“ | `Q2` |

### Wenn etwas nicht klappt

| Problem | Wahrscheinliche Ursache | Was tun |
|---|---|---|
| Rollo fährt, stoppt aber nie | Block 8 nicht mit Block 2 verbunden | Bauschritt 4 prüfen |
| Fährt immer in dieselbe Richtung | Block 4 nicht an Block 3 oder `Trg` von Block 5 falsch | Bauschritt 2 prüfen |
| Ausgang schaltet beim Tastendruck zweimal | Remanenz oder `Trg` falsch angeschlossen (z. B. `S` statt `Trg`) | Beide Stromstoßrelais prüfen |
| Rollo stoppt, **bevor** es am Anschlag ist | Auto-Stopp-Zeit zu kurz | Zeit verlängern (Bauschritt 4) |
| Zähler zeigt oben nicht 100 | Kalibrier-Zeit zu lang, oder das Rollo war nie lange genug auf Auf | Einmal ganz hochfahren und bis zum Auto-Stopp warten, ggf. Zeit prüfen |
| Zähler zählt zu schnell oder zu langsam | Takt-Zeiten stimmen nicht zur Fahrzeit | Bauschritt 5 und Zeiten (Abschnitt 3) prüfen |
| `AM1` bleibt 0 | `En` von Block 15 nicht auf `hi` | Bauschritt 7 prüfen |

**Grenzen (bitte kennen):**
* Nach dem **Einschalten** der LOGO! kann die erste Fahrt Auf oder Zu sein (das hängt vom Startzustand ab). Danach wechseln sich Auf und Zu strikt ab.
* Stoppst du ein Rollo **von Hand** oben, kurz **bevor** die Kalibrier-Zeit abgelaufen ist, kann der Zähler um ein paar Schritte falsch stehen.
  Beim nächsten ganzen Auffahren (Auto-Stopp abwarten) stimmt er wieder.
* Es gibt **keine Pause** zwischen Stopp und Gegenrichtung. Motoren, die eine Wendepause brauchen, brauchen hier einen zusätzlichen Baustein.
* Abweichung der Positionsanzeige bei Teilfahrten: im Test höchstens 2 Schritte (10 %).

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
* Das LOGO!-Beispielprogramm (Kapitel „LOGO!-Programm zum Nachbauen“) wurde in einer eigenen Simulation geprüft
  (`tests/test_logo_programm.py`). Die Pläne in `docs/img/programm` werden aus derselben Bausteinliste gezeichnet
  (`docs/logo_programm/zeichnen.py`). Echte LOGO!-Hardware: **nicht getestet**.

## Quellen

* Einrichtung der LOGO! für Snap7, TSAP-Voreinstellung, V-Bereich = DB1: <https://snap7.sourceforge.net/logo.html>
* VM-Adressen der LOGO! 0BA7/0BA8: <https://www.frickelzeugs.de/logo-programmierung/vm-adressen-der-logo/>
* TSAP für LOGO! 0BA8 (`01.00`): ibaPDA-Dokumentation, S7-Xplorer-Modul LOGO
* python-snap7: <https://python-snap7.readthedocs.io/>
* LOGO! Systemhandbuch (Stromstoßrelais, Vor-/Rückwärtszähler, Einschaltverzögerung, Asynchroner Impulsgeber, Analog-Multiplexer): Siemens, A5E33039696 (LOGO! 8): <https://cache.industry.siemens.com/dl/files/732/109974732/att_1298490/v1/logo_system_manual_de-DE_de-DE.pdf>

## Schnell hintereinander gedrückte Tasten

Drückst du Auf, Zu, eine Prozent-Taste oder Stopp schnell nacheinander, gilt **der zuletzt gedrückte Befehl**. Ältere Befehle, die noch nicht gestartet sind, verfallen, eine laufende Positionsfahrt wird beendet. Der Taster der LOGO! wird nie von zwei Befehlen gleichzeitig gedrückt. Zwischen zwei Befehlen liegt eine kurze Wartezeit von etwa einer Viertelsekunde.

## Anzeige in Echtzeit

Fährt mindestens ein Rollo, fragt die Integration die LOGO! automatisch jede Sekunde ab (sonst im eingestellten Takt, Standard 2 Sekunden). So laufen **alle** Rollos in der Anzeige live mit, auch wenn mehrere gleichzeitig fahren. Steht alles, geht es zurück zum normalen Takt.
