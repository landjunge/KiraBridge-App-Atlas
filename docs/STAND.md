# Stand 24.12.2026

## Gemeinsame Adapterbibliothek

Apple Events und SDEF kommen aus KiraBridge App Adapters v0.1.0 (`712f44c`, gepinnt in `pyproject.toml`); der eigene Treiber und Parser in Atlas sind entfernt. Die Pakete in `dist/macos/` wurden am 24.12. damit von Null gebaut: Finder 33 und Notizen 20 Aktionen, je 10 von 10 Läufen.

Noch offen: Die Bibliothek ist privat, deshalb installiert die CI sie nicht (Übersetzungstest wird dort übersprungen; die Pakete selbst werden geprüft). `cli`-Routen laufen weiter über Atlas, die übrigen Adapter der Bibliothek nutzt der Roboter noch nicht.

## Welle 1 (parallel, 24.12.)

`dist/macos/` enthält 25 Pakete mit 502 Aktionen: Finder 33, Notizen 20 (je 10 von 10 Läufen), System Events 177 und 22 Systemwerkzeug-Karten mit 272 Aktionen (je 5 von 5). Alle unsigniert.

Nicht freigegeben und offen: 17 System-Events-Funktionen (`set visible`/`stationery`, XML-Werte, Löschen von Property-Listen-Einträgen u. a.), 9 `sips`-Profil- und PackBits-Funktionen, `tiffutil -info`, FLAC aus `afconvert`, `say --bit-rate`, `textutil -textsizemultiplier`, `iconv -c`, `base64 -d -o`. Safari ist nicht enthalten: Das eigene Fenster war nicht eindeutig ansprechbar.

Der Adapter-Fingerabdruck deckt die Übersetzung in `appatlas/jxa.py` nicht ab; eine Änderung dort macht System-Events-Belege nicht veraltet.

## Selbstständiger Ablauf (macOS)

`appatlas auto --out build/cards` baut für jede unterstützte App ohne aktuelle Karte:

1. Dokumentation auswerten: Skriptwörterbuch, App Intents, Apples Benutzerhandbuch in der zur Version passenden Ausgabe (Themenliste).
2. Kandidaten aus dem Wörterbuch ableiten: Eigenschaften lesen und setzen, dazu Befehle mit Testszenario.
3. Jeden Kandidaten an selbst angelegten Testobjekten über JXA erproben: 5 Läufe, Gegenprobe mit fehlendem Ziel, unverändertes Kontrollobjekt.
4. Nur Bestandenes in die Karte übernehmen, mit Belegen paketieren, in die lokale Bibliothek einspielen.
5. Testobjekte entfernen; `report.json` nennt jeden ausgelassenen oder gescheiterten Kandidaten mit Grund.

Nach einem App-Update erkennt `auto` den neuen Build und prüft neu. Veröffentlichen bleibt ein eigener Schritt (`publish`, mit Prüferschlüssel).

## Nativ belegt

macOS 15.7.4 (24G517), x86_64, Deutsch, Finder und Notizen je 10 Läufe, `textutil` 30:

| App | Aktionen | Prüfung |
|---|---|---|
| Finder 15.5 (1732.6.4.1) | 33 | unabhängig am Dateisystem |
| Notizen 4.12.7 (2998.63.0.1) | 20 | Lesen gegen selbst gesetzte Werte; Schreiben durch erneutes Lesen in Notizen |
| `textutil` (Beispielkarte) | 1 | Dateiinhalt |

Die Schreibprüfung bei Notizen (`oracle: app_readback`) ist schwächer als die am Dateisystem: Sie fragt dieselbe App in einem neuen Prozess.

Notizen-Testobjekte liegen im Standardkonto (hier iCloud) und nach dem Lauf 30 Tage in „Zuletzt gelöscht“.

## Abdeckung

Das Inventar ist weit größer als die Karte: Finder 1195 Einträge, davon 33 Aktionen geprüft; Notizen 121. Offen sind vor allem Klassen ohne Testobjekt (Fenster, Programm, Datenträger, Einstellungen, Anhänge), Eigenschaften ohne unabhängige Vergleichsquelle, Datums-, Positions- und Rechtetypen, Befehle, die Fenster oder Papierkorb des Nutzers treffen, und die Handbuchthemen (Finder 90, Notizen 35), die noch keiner Aktion zugeordnet werden.

## Gesamtabnahme: noch nicht erreicht

Keine Karte ist `approved`. Dafür fehlen:

1. Importer und Ausführung in KiraBridge (Vertrag: IMPORT-INTERFACE.md).
2. Belege `mode: "kirabridge"` aus der installierten KiraBridge.
3. Signatur durch einen unabhängigen Prüferschlüssel.

## Weitere offene Punkte

- Neustart der Apps, Dauerbetrieb, Mehr-App-Vergleich.
- Kalender (App lief nicht, kein Testobjekt-Anbieter), TextEdit (Automation nicht freigegeben, kein Skriptwörterbuch gefunden), Logic Pro (kein Skriptwörterbuch; braucht MIDI und Oberflächenwege).
- Runner für `shortcut`, `menu`, `hotkey`, `accessibility`, `midi`, `visual`; „Vormachen und lernen“.
- Windows und Linux: gemeinsamer Kern in CI getestet, keine nativen Bedienwege.
