# Apple-Apps ohne Bildschirmfokus (24.12.2026)

Geprüft auf macOS 15.7.4 (24G517), x86_64, Deutsch. Zehn Apps ohne eigene Karte haben jetzt 26
Funktionen über Apples Kommandozeilenwerkzeuge. Jede lief einmal mit unabhängiger Gegenprobe und
einmal als abzulehnender Fall (`tested_once`, unsigniert). Kein Fenster, keine Eingaben.

Wichtig: Die Karten bedienen nicht die Oberfläche der App, sondern liefern dieselbe Auskunft
oder Dateioperation über das zugehörige Werkzeug.

| App | Funktionen | Werkzeug |
|---|---|---|
| Systeminformationen | System, Hardware, Volumes, Bildschirme, Netzwerk, Installationsverlauf | `system_profiler` |
| Audio-MIDI-Setup | Audiogeräte | `system_profiler` |
| Diagnose für drahtlose Umgebungen | WLAN-Angaben | `system_profiler` |
| Installationsprogramm | Paketinhalt, installierte Pakete, Paketangaben | `pkgutil` |
| Archivierungsprogramm | XAR und Apple-Archiv auflisten, Apple-Archiv erzeugen, zlib und LZMA | `xar`, `aa`, `compression_tool` |
| Aktivitätsanzeige | Prozesse, Programm zur PID, Speicherstatistik | `ps`, `vm_stat` |
| Spotlight | Größe und Name einer Datei | `mdls` |
| Verzeichnisdienste | Benutzer und Gruppe zur Nummer | `dscacheutil` |
| Druckzentrum | Textdatei als Druck-PDF | `cupsfilter` |
| Simulator | Gerätetypen, Laufzeiten | `simctl` (braucht Xcode) |

## Verworfen

| Weg | Befund |
|---|---|
| ColorSync, `sips -g space` | liest aus Profilen keinen Farbraum (`<nil>`), auch nicht aus Apples Profilen |
| `lsbom` | meldet bei fehlender Datei Erfolg (Rückgabewert 0) |
| `system_profiler SPFontsDataType` (Schriftsammlung) | 22 s, über der Grenze von 15 s |
| `tmutil isexcluded` (Time Machine) | keine unabhängige Gegenprobe |

## Offen

- Vorschau (PDFKit), Lexikon (DictionaryServices), Schriftsammlung (CoreText): ohne Fokus
  möglich, brauchen aber einen eigenen Adapter.
- Apps, die nur über die Oberfläche gehen (Rechner, Uhr, Bücher, Karten, Sprachmemos u. a.):
  brauchen Fokus und damit den Bildschirm.
- Die installierte KiraBridge kennt diese Karten noch nicht. Dafür muss ihre Kartenquelle auf
  einen Stand mit `appatlas/tools/system` umgestellt werden.
