# Stand 23.12.2026

## Umgesetzt

- Deklaratives Paketformat, strenge Prüfung, lokale Bibliothek mit Sperre und Rückweg
- Signierte Kataloge je Plattform (Verzeichnis oder HTTPS)
- Prüfmotor: eigene Testordner, unabhängige Dateiprüfung, Negativ- und Kontrollprobe, Stopp bei unklarem Ausgang, p50/p95, CPU und RAM
- Funktionsinventar aus Skriptwörterbuch und App Intents (macOS), `.desktop`-Dateien (Linux) und von Hand erfassten Handbucheinträgen

## Nativ belegt

Nur `cards/macos/textutil` auf macOS 15.7.4 (24G517), x86_64, Deutsch: 30/30 Läufe, Negativprobe bestanden. `textutil` meldet bei fehlender Quelle trotzdem Erfolg (`ack_reliable: false`). `textutil` ist ein Systemwerkzeug, keine App mit Fenstern. Zweite Stufe (KiraBridge) offen, daher keine Karte freigegeben.

Inventar, nur statisch gelesen, ohne Handbuch und ohne Prüfung: Finder 15.5 41 Einträge, Notizen 4.12.7 52, Kalender 15.0 8. TextEdit 1.20 und Logic Pro 12.2 haben dort keine maschinenlesbare Quelle. Bei Logic fehlt damit der gesamte Funktionsumfang.

## Offen

0. `verify` übernimmt App-Version und Build aus den Argumenten und liest sie noch nicht selbst aus der App.
1. Runner für `apple_event`, `shortcut`, `menu`, `hotkey`, `accessibility`, `midi`, `visual`. Das Format kennt sie, ausgeführt wird nur `cli`.
2. Fensterbindung und Prüfer für GUI-Apps (falsches Fenster, Neustart, Layoutwechsel). Braucht das isolierte Testprofil aus den L06-Befunden.
3. Automatisches Entdecken und Erproben von Bedienwegen; heute werden Karten und Prüfpläne von Hand geschrieben. „Vormachen und lernen“ fehlt.
4. Windows: keine Entdeckung, keine Werkzeuge. Linux: keine Werkzeuge, kein D-Bus/AT-SPI. Der gemeinsame Kern besteht die Tests in CI auf macOS, Ubuntu und Windows (der native `textutil`-Test nur auf macOS); native Bedienwege sind dort nicht belegt.
5. Importer und Menü „Werkzeuge → App-Karten“ in KiraBridge.
6. Dauerbetrieb und Mehr-App-Vergleich.
