# Logic Pro · Stummschaltung unabhängig zurücklesen

**Entwurf für die native Abnahme.** Der [Kandidat](logic_mute.py) liegt außerhalb
des Python-Pakets. Es gibt keinen Eintrag in der Adaptertabelle und keinen CLI-Befehl.
Eine importierte Karte verwendet unverändert den ausgelieferten Treiber.
Dessen Mixer-Anzeige kann nach dem Umschalten weiterhin „aus“ melden.

## Warum der bisherige Beleg hier nicht gilt

Die Korrektur aus `a037536` änderte `logic_live.py` und `logic_write.py`.
Alle 48 Aktionen von `macos.com.apple.logic10.live` Version 8 hängen am selben
Treiber. Mit den geänderten Dateien passten sowohl der Adapter- als auch der
Ausführungspfad-Fingerabdruck für alle 48 Belege nicht mehr.

| Stand | Adapter, SHA-256 gekürzt | Ausführungspfad, SHA-256 gekürzt |
| --- | --- | --- |
| Ausgeliefert, passend zu Version 8 | `b647e6db1e2e` | `6cf30f3f70c8` |
| Ursprünglicher Recovery-Commit `a037536` | `771adc0c7c37` | `2b6af362afa9` |

Der separate Kandidat hat noch keinen registrierten Ausführungspfad und keine
eigenen nativen Belege. Der Stand von Version 8 bleibt an die ursprünglichen
Dateien gebunden. Die beiden bisherigen Paketprüfungen laufen unverändert weiter.

## Verhalten des Kandidaten

Die Positionsnummer und der Name müssen den sichtbaren Spurtitel und den
Kanalzug eindeutig verbinden. Bei einem fehlenden oder mehrdeutigen Spurtitel
bleibt der Mute-Wert unbekannt. Die Prüfung akzeptiert nur bekannte Schaltwerte.
Ein Dialog, ein anderes Projekt oder eine nicht bedienbare Taste sperrt die Änderung.

Die Vorschau liest den Zustand am Spurtitel. Liegt der Sollwert bereits vor,
entfällt der Tastendruck. Andernfalls wird genau einmal umgeschaltet und der
Zielbezug neu ermittelt. Ein unveränderter Wert ergibt `reached=False`.
Geht die Zuordnung nach dem Tastendruck verloren, meldet der Kandidat
`Uncertain`. Dann den Zustand separat prüfen und die Eingabe nicht wiederholen.

Die synthetischen Fälle laufen ohne Logic, Bedienungshilfen oder Nutzerprojekt.

```sh
python3.11 -m unittest discover -s tests -p 'test_logic_mute.py'
python3.11 -m unittest discover -s tests -p 'test_bundled_adapters.py'
```

## Offene native Abnahme

1. Einen isolierten Teststand und ein entbehrliches Logic-Projekt mit Ziel-
   und Kontrollspur verwenden. Projekt, Version, Build und Sprache festhalten.
   Vor jedem Eingriff sicherstellen, dass Wiedergabe und Aufnahme gestoppt sind.
2. Stumm und hörbar in beide Richtungen prüfen. Den bereits erreichten Zielzustand,
   doppelte Namen, geänderte Reihenfolge, fehlenden Spurtitel und Dialoge einbeziehen.
   Ausgangszustand, sichtbares Ergebnis und unveränderte Kontrollspur unabhängig
   prüfen. Den Testzustand wiederherstellen.
3. Für die spätere Einbindung den endgültigen Treiber einschließlich aller
   Hilfsdateien in beiden Fingerabdrücken erfassen. Die tatsächlich geänderten
   Ausführungspfade nativ nachprüfen und den Nachweisbedarf aller 48 Aktionen
   abgleichen. Eine neue Paketversion separat abnehmen. Version 8 und ihre
   Belege unverändert erhalten. Den Entwurf bis dahin offen lassen.
