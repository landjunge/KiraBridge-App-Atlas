# Kartenstandard `kb-appcard/2`

## Verbindlich: Kiras Optimalweg (25.12.2026)

Quelle: ThreadDesk „KiraBridge App-Landkarten – Apple-Apps zuerst“, Eintrag 98. Jede Karte muss
aus Kiras Sicht diesen Weg ermöglichen (`appatlas path APP ABSICHT`, `appatlas/pathway.py`):

1. App eindeutig finden und bei Bedarf starten.
2. Funktion aus der Absicht direkt finden.
3. Zielobjekt selbst auflösen (Standard, Name, ID); Mehrdeutigkeit melden.
4. Schnellsten hier nachgewiesenen Steuerweg ausführen.
5. Strukturiertes, unabhängig geprüftes Ergebnis mit Dauer oder den konkreten Blocker liefern.

Ein fehlender Schritt ist ein Befund des Bots (`path_gaps` im Bericht) oder ein gezielter
Kartenpatch. Bestehende Karten und gültige Belege bleiben; geprüft wird nur, was neu oder geändert
ist, samt Abhängigkeiten. `tests/test_pathway.py` lässt keine Lücke zu, die nicht in
`evidence/path-gaps.json` steht. Stand aller Apps: [APP-WALK.md](APP-WALK.md).

Alles aus `kb-appcard/1` (`docs/IMPORT-INTERFACE.md`) gilt weiter. Neu, als Reaktion auf die Prüfbefunde #51 und #52 im Board „KiraBridge App-Landkarten“:

| Feld | Regel | Befund |
|---|---|---|
| Aktion `capability` | Pflicht. Gleiche Fähigkeit, gleicher Name, programmübergreifend (`file.copy`) | nur Einzelrouten, keine Alternativen |
| Aktion `effect` | Pflicht | – |
| Aktion `on_existing` | Pflicht bei Ausgaben: `fail` oder `replace`. Bei `fail` wird nicht gestartet, wenn das Ziel existiert | Kopieren konnte überschreiben |
| Aktion `intents` | optional, `de`/`en` | keine Nutzerbegriffe |
| Parameter `kind` | Pflicht bei Dateien: `file` oder `directory` | Ordner als Datei bezeichnet |
| Parameter `min`, `max`, `unit` | optional für Ganzzahlen, wird vor dem Start geprüft | keine Einheiten und Grenzen |
| Beleg `path` | Fingerabdruck des Ausführungscodes (`appatlas/execpath.py`: Runner, Schalter, Übersetzung, gemeinsame Adapter) | Übersetzung nicht gebunden |
| Stufe „einmal geprüft“ | ein vollständig bestandener Lauf wird als `tested_once` veröffentlicht (Entscheidung 24.12.2026); weitere Läufe nur für offene oder geänderte Funktionen | stets fünf Läufe |
| Beleg `variants` | mindestens 3 verschiedene Situationen; Dateinamen mit Leerzeichen, Umlauten, Sonderzeichen und 80 Zeichen Länge | fünfmal derselbe Fall |
| Beleg `metrics` | Zeit vom Aufruf bis zum Ergebnis; `cold_ms` (erster Lauf) getrennt von `p50_ms`/`p95_ms` | Uhr begann zu spät |

Die Rangfolge der Routen wertet nach bestandener Mindestzahl keine zusätzlichen Läufe mehr, sondern die Zeit.

`/1`-Karten bleiben lesbar. Ein strenger `/1`-Leser weist `/2` ab.

Der [Atlas-Roboter](ROBOT.md) erfasst Quellen und Lücken, vergleicht geprüfte Wege und grenzt Nachprüfungen ein.

## Umstellen und prüfen

```sh
python -m appatlas.migrate cards/macos/*        # card.json -> /2, Version + 1
python -m appatlas release cards/macos/* --version <macOS> --build <Build>
python -m appatlas build <App> --out <Ordner>   # Roboter erzeugt direkt /2
```

## Noch offen

Strukturierte Rückgabewerte statt Ergebnisdateien bei Leseaktionen, stabile Objektreferenzen (App Adapters 0.3.0, unveröffentlicht), Signatur und Belege `mode: "kirabridge"`.

## Ergänzung kb-action-contract/1

Der [Bestandsabgleich](CONTRACT-COVERAGE.md) dokumentiert die Quellen und die offenen Nachweise. `python -m appatlas robot coverage` prüft das öffentliche Archiv und die Suchdateien ohne App-Start. Jeder Wert und jede Liste braucht einen fachlichen Werttyp. Eine Zustandsänderung kann ohne Rückgabewert auskommen. Für alternative Schritte gilt das Ergebnis des gewählten Schritts. Eine reine Leseanfrage deckt keine als Bedienung oder Schreiben beschriebenen Folgeschritte ab.

Eine Referenz ohne nachgewiesene längere Gültigkeit gilt für eine Auflösung. Der Aufrufer prüft bei Wiederverwendung Geltungsbereich und Identität erneut. Bei einer Dateiausgabe beschreibt der Vertrag auch die zum Prüfplan gehörenden Inhaltskontrollen und den Verbleib der Quelle. Eine geänderte Planbindung oder Schrittfolge lässt die entsprechende Lücke wieder erscheinen. Eine abgeleitete Regel verändert weder das Paket noch den Ausführungscode.

Zum Paket gehört eine separat ableitbare fachliche Beschreibung pro Aktion. Der [Vertragskern](../appatlas/contracts/) hält Auswirkungen, Objektbezug, Formate und Einheiten, Erfolgsbedingungen, Verhalten bei Mehrdeutigkeit oder unbekanntem Ergebnis sowie fehlendes Wissen fest. Die Zuordnung folgt dem [Verfahren zur Weiterentwicklung](EVOLUTION.md). Website-Funktionen verwenden denselben Kern mit einer eigenen Plattformkomponente. Bei veränderter Aktion, Maske oder Beschreibung ist die frühere Ergänzung für den neuen Stand ungültig.

Jeder Änderungslauf enthält eine Suchprüfung. Für neue Suchbegriffe braucht es einen belegten Gewinn an der betroffenen Zielaktion und einen Vergleich mit bisherigen Antworten einschließlich der Anfragen ohne zulässigen Treffer. Eine bessere Auffindbarkeit erhöht keinen Ausführungsreifegrad. Einen geänderten Bedienweg erst nach unabhängiger Kontrolle am passenden Ziel als geprüft ausweisen. Bei unbekanntem Schreibausgang den Vorzustand und den aktuellen Stand desselben Objekts vergleichen. Keine selbstständige Wiederholung.

### Umfang einer Bestätigung

* Finder prüft numerische Etiketten und boolesche Sperren typgenau. Die sichtbare Farbe eines Tags reicht für die Etikettennummer nicht aus. Bei einer Kopie zählen eigenständige Identität, unveränderte Quelle und identischer Inhalt einschließlich des letzten Zeilenumbruchs.
* Notizen prüft bei einer Verschiebung die unveränderte Notiz im richtigen Konto, das Ziel und das Verschwinden aus dem Ausgangsordner. Die alte Einzelabfrage des Containers kann nur den Zielordner bestätigen. Beim Ersetzen des gesamten Texts darf die Prüfung weder einen gekürzten Auszug noch eine Datumsumwandlung verwenden.
* Windows bindet Fenster und Prozessgeneration zusammen. Eine Dateioperation muss die vorgesehene Quelle und das Ziel auf dem richtigen Volume unterscheiden. Linux trennt die logischen Koordinaten der Sitzung von Pixeln. Für den lokalen Kopiervergleich stehen ausschließlich die zwei fest beschriebenen Wege zu einer neuen Datei zur Verfügung.
* Bei einer Websuche gehören Filter, Sortierung und die Abgrenzung exakter Ergebnisse von ähnlichen Angeboten zum Ergebnis. Ein lokaler Entwurf, ein vorbereitetes Formular und eine veröffentlichte Anzeige sind verschiedene Zustände. Ein Testtitel allein bezeichnet keine Übungsauktion.

Diese Regeln ergänzen die abgeleiteten Verträge. Welche Kontrollen der jeweilige Bedienweg tatsächlich liefert, ist am Ergebnis und den [offenen Nachprüfungen](EVOLUTION.md) abzulesen.
