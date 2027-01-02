# KiraBridge-MCP-Kartenbenchmark – 2. Januar 2027

Dieser Bericht hält ausgewählte Live-MCP-Aufrufe fest, die Kira über die installierte KiraBridge-Kartenanbindung ausgeführt hat. Es ist eine Zwischenmessung mit einem lokalen RC118-Testkandidaten, keine Abnahme aller Karten und kein Benchmark einer öffentlichen Veröffentlichung.

## Umgebung und Umfang

- Datum: 2. Januar 2027.
- Rechnerklasse: Intel-Mac; macOS 15.7.4.
- KiraBridge: RC118-Testkandidat, Quellreferenz `c2109b96f47d`; dieser Kandidat war weder veröffentlichte Version noch Installer.
- Finder: 15.5 (1732.6.4.1); Finder-Karte Version 2.
- Kira rief die Funktionen über ihren ChatGPT-/MCP-Weg auf. Kein lokaler Runner- oder Mock-Wert wird als Live-MCP-Ergebnis gezählt.
- Für die Funktionsaufrufe dienten synthetische, isolierte Fixtures. Lokale Pfade und Rohquittungen sind bewusst ausgelassen.

Die Zeiten sind einzelne Beobachtungen bei wechselnder Systemlast. Die MCP-Rundlaufzeit umfasst den vollständigen Werkzeugaufruf. Serverzeitraum und Adapterdauer sind getrennte Messwerte, soweit sie erfasst wurden. Verschiedene Aktionen und Batches sind keine vergleichbaren Arbeitslasten. Ein Geschwindigkeitsvorteil gegenüber Computer Use oder einem anderen Weg wird nicht behauptet.

## Katalogsuche

Ein Live-Katalogabruf umfasste 185 Seiten mit sechs parallelen Leseaufrufen. Alle 164 Karten und 1.172 Aktions-IDs/Paketfingerabdrücke dieses Snapshots stimmten mit dem erwarteten Paketsatz überein. Die MCP-Rundlaufzeit pro Seite lag bei 1.937 ms Median und 3.128 ms p95. Das misst Katalogsuche, nicht Ausführung oder die Rangfolge einer Freitextsuche.

Ein späterer Katalogdelta zeigte eine weitere Karte, Kira Audio MIDI Studio, mit vier Aktionen (insgesamt 165 Karten / 1.176 Aktionen). Die Karte wurde gefunden und ausgewählt; ihre Aktionen wurden nicht ausgeführt. Für dieses Delta liegt keine Ausführungszeit vor; es ist nicht Teil der obigen Latenzmessung.

## Ausgeführte lesende Kartenaufrufe

Diese Aufrufe lieferten `completed`, `success=true` und `route_proven=true`. Die Ergebnisse kamen als MCP-Antwort zurück (`reply_only`); das bedeutet keine separate UI- oder Außenwelt-Gegenprobe. Bei den beiden achtteiligen Finder-Batches erschienen erwartete Fixture-Werte in den Antworten. Der vollständige unabhängige Stat-Abgleich stand jedoch noch aus.

| Fall | Aufrufe | MCP-Rundlauf | Serverzeitraum | Adapterdauer |
| --- | ---: | ---: | ---: | --- |
| `KB-BATCH-FINDER-FILE-08` | 8 | 2.499 ms | 500 ms | 36–105 ms |
| `KB-BATCH-FINDER-FOLDER-08` | 8 | 1.816 ms | 429 ms | 34–90 ms |
| Zusätzliche Finder-Abfragen / Existenzproben | 6 | 2.108 ms | 570 ms | 21–137 ms |
| System-Events-Disk-Item-Abfragen | 8 | 4.716 ms | 2.683 ms | erste drei: 1.384 / 1.404 / 1.384 ms; weitere fünf: 56–228 ms |
| Zusätzliche System-Events-Abfragen | 6 | 2.306 ms | nicht separat erfasst | 80–733 ms |

Die Finder-Fälle fragten Datei- und Ordnername, Klasse, URL, Erweiterung, Sperrstatus, Datums- und Größenwerte sowie Etikettenmetadaten ab. Zusätzliche Aufrufe fragten Kommentare, ein Etikett und eine URL ab und prüften positive/negative Dateiexistenz. System Events deckte Disk-Item-Namen, Erweiterung, POSIX-Pfad, Größe, Sichtbarkeit, Paketordner-/Busy-Status, Datum, physische Größe, Pfad, URL und Dateitypkennung ab.

In diesen Gruppen kamen 36 lesende Aufrufe erfolgreich zurück und waren routenbelegt: 22 Finder- und 14 System-Events-Aufrufe. „Erfolgreich zurückgekommen“ beschreibt MCP-Aufruf und Antwort, keine vollständige unabhängige Prüfung jedes Wertes.

## Teilprüfung von Ausgabedateien

Drei CLI-Kartenaufrufe nutzten die synthetische Eingabe aus drei Bytes `abc`: SHA-1, MD5 und `cksum`. Ein unabhängiges `file.read` gab die erwarteten Werte zurück:

| Aktion | MCP-Rundlauf | Adapterdauer | Rücklesewert |
| --- | ---: | ---: | --- |
| SHA-1 | 1.716 ms | 242 ms | `a9993e364706816aba3e25717850c26c9cd0d89d` |
| MD5 | 1.307 ms | 98 ms | `900150983cd24fb0d6963f7d28e17f72` |
| `cksum` | 1.468 ms | 104 ms | CRC `1219131554`, Länge `3` |

Diese Ergebnisse sind **teilweise**, keine vollständig bestätigten MCP-Erfolge: Jeder Aufruf lieferte `success=true`, aber `result_confirmed=false` und `result_state=partial`; die automatische Prüfung der Ausgabedatei schloss das Ergebnis nicht ab. Das unabhängige Rücklesen entsprach dem erwarteten Fixture. Der Fünferschritt-Batch für SHA-1 stoppte nach seinem ersten Aufruf; vier weitere Schritte blieben ungesendet. Es gab keine Wiederholung.

## Suchbeobachtungen, keine Ausführungsergebnisse

- „Datei Prüfsumme“ lieferte 11 Treffer; aus dieser Suchprobe wurde keine Aktion ausgeführt.
- „macOS Systemversion anzeigen“ fand System Information.
- „Bildgröße auslesen“ fand Image Events, aber die oberste Aktion war für den Farbraum statt für Abmessungen. Das ist eine Lücke zwischen Suche und Funktion, keine erfolgreiche Bildgrößenroute.
- „Git Version anzeigen“, „Python Version anzeigen“, „Festplattenspeicher frei“ und „Prozessor Arbeitsspeicher Systeminformationen“ lieferten in diesen Proben keine Treffer.
- Eine gefundene/ausgewählte Karte oder ein Suchtreffer beweist nicht, dass die Funktion ausführbar ist.

## Reproduktionsablauf

Die historischen lokalen Fixture-Pfade werden nicht veröffentlicht. Für einen neuen vergleichbaren Lauf frische, isolierte Datei- und Ordner-Fixtures in einem temporären Verzeichnis erzeugen und niemals persönliche Dateien einsetzen. Danach die exakte Karte über Kiras installierten MCP-Weg auswählen und Version/Fingerabdruck vor dem Senden bestätigen. Die oben beschriebenen stabilen FILE-08- und FOLDER-08-Aktionsreihen verwenden; MCP-Rundlauf, Serverzeitraum und Adapterdauer je Aktion erfassen. Rückgabewerte unabhängig mit den Fixture-Metadaten abgleichen, soweit der Aktionsvertrag dies erlaubt. Für jeden neuen Lauf eine neue eindeutige Auftragskennung nutzen. Bei unklarem oder unbestätigtem Ergebnis stoppen und nicht erneut senden. Die Bestätigung einer Ausgabedatei getrennt vom `success`-Feld der Aktion behandeln.

Die drei Bytes `abc` machen den Digest-Fall reproduzierbar; die Sollwerte stehen oben. Die veröffentlichten Zeiten stammen aus den dokumentierten Aufrufen und nicht aus einem neuen Lauf. Für diesen Auftrag wurde kein Test wiederholt.

## Grenzen

Die Stichprobe ist bewusst eng: Sie umfasst nicht alle Karten, Plattformen oder nativen Anbieterabläufe und keine persönlichen Konten oder Tresore. Suchproben belegen keine vollständige Auffindbarkeit. Die Messwerte belegen weder das Verhalten einer Produktivveröffentlichung noch allgemeine Zuverlässigkeit oder einen generellen Geschwindigkeitsvorteil. Rohlogs, Auftragskennungen, private Pfade, Kontodaten, Schlüssel, Quellcodeänderungen und Installer sind nicht enthalten.
