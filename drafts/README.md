# Entwürfe für Apps, die den Bildschirm brauchen

**Nichts hier wurde an einer App ausgeführt.** Stand 24.12.2026: Rechner, Uhr, Bücher, Karten,
Sprachmemos. Status aller Funktionen: `unverified` (`live_status: not_run`), keine Belege, keine
Pakete in `dist/`, kein Runner in Atlas oder KiraBridge.

- `macos/<app>/card.json`: Kartenvorlage nach `kb-appcard/2`.
- `macos/<app>/cases.json`: je Funktion fünf verschiedene Fälle mit Ausgangslage, Werten,
  erwartetem Ergebnis, Gegenprobe, Aufräumen und Voraussetzungen; dazu offene Punkte.
- Neu erzeugen: `python3 scripts/next_apps/drafts.py`
- `appatlas/gui.py`: Entwurfs-Adapter für `hotkey`, `menu`, `url`, `shortcut`. Er führt nur mit
  `APPATLAS_GUI_LIVE=1` etwas aus, bricht ab, wenn Logic oder eine andere App vorn ist, und ist
  selbst nicht live geprüft. Er liest noch keine Ergebnisse zurück.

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
3. Rücklese-Adapter über Bedienungshilfen (Kennungen erst am laufenden Fenster ermittelbar).
4. Nur selbst angelegte Testdaten (EPUB, Aufnahmen, Ordner); eigene Daten nicht öffnen.
5. Sprachmemos-Aufnahme (Mikrofon) nur nach ausdrücklicher Freigabe.
