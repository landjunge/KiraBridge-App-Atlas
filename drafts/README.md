# Entwürfe für Apps, die den Bildschirm brauchen

Rechner, Uhr, Bücher, Karten, Sprachmemos. Status aller Funktionen bleibt `unverified`: keine
Standard-Belege, keine Pakete in `dist/`, kein Runner in Atlas oder KiraBridge. **Karten und
Sprachmemos wurden nie ausgeführt.**

## Beobachtet (25.12.2026, macOS 15.7.4)

| App | Funktion | Ergebnis |
|---|---|---|
| Rechner | Standard, Wissenschaftlich, Programmieren, Ausrechnen, Alles löschen (Esc) | je 5 von 5 |
| Uhr | Weltuhr, Wecker, Stoppuhr, Timer zeigen | je 5 von 5 |
| Bücher | Inhaltsverzeichnis zeigen | 5 von 5 |
| Bücher | Lesezeichen setzen | 1 von 1, vier Fälle nicht gelaufen |
| Bücher | Seite vor, Seite zurück, nächstes Kapitel | **unklar** (4/5, 4/5, 1/5) |
| Bücher | Schrift vergrößern | nicht gelaufen |

- Option-Esc hatte im Rechner keine Wirkung (`calculator/live-first-run.json`); Esc wirkt.
- `1234567+1` erscheint als `1234568` ohne Tausenderpunkt.
- Bücher: Nach Kapitelsprüngen liefern die Bedienungshilfen auch nicht sichtbare Seiten. Die
  Seitenfälle brauchen erst eine Sichtbarkeitsprüfung; die Abweichungen belegen keinen App-Fehler.
- Der Bücher-Lauf brach ab, als eine andere App nach vorn kam. Das Buch „Atlas Testbuch“ liegt
  noch in der Mediathek und ist zu entfernen.
- Die Uhr beherrscht den Ansichtswechsel über das Menü; Wecker wurden nicht verändert.

Wiederholen: `APPATLAS_GUI_LIVE=1 python3 scripts/next_apps/live_<calculator|clock|books>.py`
(Bücher vorher: `test_epub.py Datei.epub` erzeugen und in Bücher öffnen).

- `macos/<app>/card.json`: Kartenvorlage nach `kb-appcard/2`.
- `macos/<app>/cases.json`: je Funktion fünf verschiedene Fälle mit Ausgangslage, Werten,
  erwartetem Ergebnis, Gegenprobe, Aufräumen und Voraussetzungen; dazu offene Punkte.
- Neu erzeugen: `python3 scripts/next_apps/drafts.py`
- `appatlas/gui.py`: Entwurfs-Adapter für `hotkey`, `menu`, `url`, `shortcut`. Er führt nur mit
  `APPATLAS_GUI_LIVE=1` etwas aus und bricht ab, wenn Logic oder eine andere App vorn ist. Live
  beobachtet: Rechner, Uhr, Teile von Bücher. Zurücklesen: `scripts/next_apps/ax.swift`.

## Woher die Bedienwege stammen

| App | dokumentiert | nicht dokumentiert |
|---|---|---|
| Rechner | [Kurzbefehle](https://support.apple.com/guide/calculator/calce87b2f66/mac) | Ergebnis auslesen |
| Uhr | [Handbuch](https://support.apple.com/guide/clock-mac/toc) (Menü Darstellung, Tasten im Fenster) | Tastenkurzbefehle |
| Bücher | [Kurzbefehle](https://support.apple.com/guide/books/ibk0a716cf4-9a70-485b-9835-72e3c7ed6c29/mac), 27 App-Intents im Paket | – |
| Karten | [Kurzbefehle](https://support.apple.com/guide/maps/mps36380d1ed/mac), [Adressschema](https://developer.apple.com/documentation/mapkit/unified-map-urls) | – |
| Sprachmemos | [Kurzbefehle](https://support.apple.com/guide/voice-memos/vm5b49792b0d/mac), 14 App-Intents im Paket | – |

Keine der fünf Apps hat ein Skriptwörterbuch. App-Intents und deutsche Menütitel wurden aus den
Programmpaketen gelesen (macOS 15.7.4), ohne die Apps zu starten. Die Handbuchseiten nennen
keine feste macOS-Version; Kurzbefehle müssen live bestätigt werden.

## Vor dem Live-Lauf

1. Freier Bildschirm: nicht während einer Logic-Abnahme.
2. Bedienungshilfen-Freigabe für den ausführenden Prozess.
3. Rücklesen über Bedienungshilfen: beim Rechner gelöst, sonst Kennungen erst am Fenster ermittelbar.
4. Nur selbst angelegte Testdaten (EPUB, Aufnahmen, Ordner); eigene Daten nicht öffnen.
5. Sprachmemos-Aufnahme (Mikrofon) nur nach ausdrücklicher Freigabe.
