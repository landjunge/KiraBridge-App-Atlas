# Apple Fotos: Import, Export, Bearbeitung (24.12.2026)

Ein Durchgang mit den sieben synthetischen Testbildern (ThreadDesk „App-Landkarten“ #67/#68), mit Erlaubnis des Nutzers in seiner vorhandenen Mediathek (auf der externen SSD). `scripts/photos_image_check.py`, 25 von 25 Prüfungen bestanden, je ein Lauf. Das ist ein Funktionsnachweis, noch keine Karte: Dafür fehlen 5 Läufe mit Gegenprobe nach dem Adapter-Release.

| Funktion | Ergebnis |
|---|---|
| Import in ein eigenes Album | 7/7; Dateiname und Pixelmaße wie in `manifest.json` |
| Export „Originale“ | 7/7 byte-gleich |
| Export gerendert | Fotos liefert JPEG, auch für PNG; Transparenz geht dabei verloren, Pixel nicht verglichen |
| Drehen 90°, horizontal spiegeln, verkleinern, mittig zuschneiden | 4/4: exportiert, mit der geprüften `sips`-Karte bearbeitet, Pixel verglichen, reimportiert, byte-gleich zurück |
| Belichtung, Farbe, Schärfe in Fotos | nicht möglich: das Skriptwörterbuch hat keinen Bearbeitungsbefehl |

Mediathek: 11 neue Originale (7 Testbilder, 4 bearbeitete Fassungen), keine ältere Originaldatei seit Testbeginn geändert (nach Änderungszeit). Ein Vorher-Abbild dieser Mediathek gab es nicht; Löschungen kann der Vergleich nicht ausschließen, das Skript löscht aber keine Medien.

Zurückgeblieben: die 11 Bilder im Album „AppAtlas-Testbilder 2026-12-24 …“ und ein leeres Album ohne Titel aus einem abgebrochenen ersten Versuch.
