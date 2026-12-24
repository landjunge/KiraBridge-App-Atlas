# Entwürfe für Apps, die den Bildschirm brauchen

Rechner, Uhr, Bücher, Karten, Sprachmemos. Status aller Funktionen bleibt `unverified`: keine
Standard-Belege, keine Pakete in `dist/`, kein Runner in Atlas oder KiraBridge. **Uhr, Bücher,
Karten und Sprachmemos wurden nie ausgeführt.**

## Beobachtet beim Rechner (24.12.2026, macOS 15.7.4)

| Funktion | Ergebnis |
|---|---|
| Standard, Wissenschaftlich | 5 von 5 mit sauberer Ausgangslage |
| Programmieren | 5 von 5, Ausgangslagen im ersten Lauf unsauber |
| Ausrechnen | 4 von 5; `1234567+1` erscheint als `1234568` ohne Tausenderpunkt, Erwartung korrigiert, nicht wiederholt |
| Alles löschen | Option-Esc: 0 von 5, keine Wirkung. Mit Esc neu entworfen, **noch nicht geprüft** |

Der zweite Lauf brach ab, als Logic nach vorn kam (Schutz des Adapters). Wiederholen:
`APPATLAS_GUI_LIVE=1 python3 scripts/next_apps/live_calculator.py`

- `macos/<app>/card.json`: Kartenvorlage nach `kb-appcard/2`.
- `macos/<app>/cases.json`: je Funktion fünf verschiedene Fälle mit Ausgangslage, Werten,
  erwartetem Ergebnis, Gegenprobe, Aufräumen und Voraussetzungen; dazu offene Punkte.
- Neu erzeugen: `python3 scripts/next_apps/drafts.py`
- `appatlas/gui.py`: Entwurfs-Adapter für `hotkey`, `menu`, `url`, `shortcut`. Er führt nur mit
  `APPATLAS_GUI_LIVE=1` etwas aus und bricht ab, wenn Logic oder eine andere App vorn ist. Live
  beobachtet sind nur die Rechner-Kurzbefehle. Zurücklesen: `scripts/next_apps/ax.swift`.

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
