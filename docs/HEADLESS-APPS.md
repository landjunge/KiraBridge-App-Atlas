# Apple-Apps ohne Bildschirmfokus (24.12.2026)

Geprüft auf macOS 15.7.4 (24G517), x86_64, Deutsch. 15 Apps mit 41 Funktionen. Jede Funktion
bestand fünf verschiedene Fälle mit unabhängiger Gegenprobe und einen abzulehnenden Fall
(Status `reported`, unsigniert). Kein Fenster, keine Eingaben, keine neue Berechtigung.

Die Karten bedienen nicht die Oberfläche der App. Sie liefern dieselbe Auskunft oder
Dateioperation über Apples Kommandozeilenwerkzeug oder Framework.

| App | Funktionen | Weg | fünf Fälle unterscheiden sich in |
|---|---|---|---|
| Vorschau | Seiten zählen, Seitentext, zusammenfügen, Seiten herauslösen, drehen, als PNG | PDFKit | Dokumenten, Seiten, Winkeln, Breiten |
| Lexikon | Wort nachschlagen | Dictionary Services | Wörtern |
| Schriftsammlung | Familien, Schnitte, Familie und Datei zu einem Schriftnamen | AppKit | Schriften (Familienliste: nur Ablageort) |
| ColorSync-Dienstprogramm | Name, Farbraum, Kanäle eines Profils | AppKit | Profilen |
| Zertifikatsassistent | Inhaber einer Zertifikatsdatei | Security | Zertifikaten |
| Installationsprogramm | Paketinhalt, installierte Pakete, Paketangaben | `pkgutil` | Paketen (Paketliste: nur Ablageort) |
| Archivierungsprogramm | XAR und Apple-Archiv auflisten, Apple-Archiv erzeugen, zlib, LZMA | `xar`, `aa`, `compression_tool` | Ordnern und Inhalten |
| Aktivitätsanzeige | Prozesse, Programm zur PID, Speicherstatistik | `ps`, `vm_stat` | PIDs (sonst: Ablageort) |
| Spotlight | Größe und Name einer Datei | `mdls` | Dateien |
| Verzeichnisdienste | Benutzer und Gruppe zur Nummer | `dscacheutil` | Nummern |
| Druckzentrum | Textdatei als Druck-PDF | `cupsfilter` | Texten |
| Systeminformationen | sechs Übersichten | `system_profiler` | nur Ablageort |
| Audio-MIDI-Setup | Audiogeräte | `system_profiler` | nur Ablageort |
| WLAN-Diagnose | WLAN-Angaben | `system_profiler` | nur Ablageort |
| Simulator | Gerätetypen, Laufzeiten | `simctl` (braucht Xcode) | nur Ablageort |

"Nur Ablageort": Die Funktion hat keine Eingabe. Geändert werden Zielordner, Dateiname (mit
Leerzeichen, Umlauten, Sonderzeichen, Länge) und Nachbardateien, nicht die Frage selbst.

## Grenzen

- Verzeichnisdienste: Eine unbekannte Nummer liefert eine leere Antwort mit Erfolg. Aufrufer
  müssen die Antwort prüfen. Der Ablehnungsfall ist deshalb "Ziel existiert schon".
- Lexikon: antwortet aus den aktivierten Wörterbüchern; geprüft gegen den Duden-Datensatz.
- Schriftsammlung: `availableFontFamilies` führt manche Familien nicht (Courier, Times),
  obwohl ihre Schnitte abfragbar sind.
- Vorschau: Seitentexte geprüft an einfachen lateinischen Testdokumenten.

## Verworfen

| Weg | Befund |
|---|---|
| `sips -g space` für Farbprofile | liefert `<nil>`; ersetzt durch den AppKit-Helfer |
| `NSColorSpace` ohne Kopfprüfung | liefert für beliebige Bytes ein Ersatzprofil; der Helfer prüft jetzt `acsp` |
| `lsbom` | meldet bei fehlender Datei Erfolg |
| `system_profiler SPFontsDataType` | 22 s, über der Grenze von 15 s |
| `tmutil isexcluded` | keine unabhängige Gegenprobe |

## Offen

- Apps, die nur über die Oberfläche gehen (Rechner, Uhr, Bücher, Karten, Sprachmemos u. a.),
  brauchen den Bildschirm.
- Die installierte KiraBridge kennt diese Karten noch nicht. Ihre Kartenquelle muss auf einen
  Stand mit `appatlas/tools/system` und `appatlas/tools/native` umgestellt werden.

## Neu erzeugen

    python3 scripts/headless_apps/cards.py .
    python3 scripts/headless_apps/release.py
    python3 -m appatlas.search
