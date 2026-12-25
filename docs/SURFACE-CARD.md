# Bedienkarte `kb-surface/1`

Beschreibt, was in **einem Zustand einer Fläche** bedienbar ist: heute eine Webseite, später ein Programmfenster. Sie ist das `layout`, auf das eine Ebene (`layers`) einer `kb-appcard` verweisen kann. Prüfung: `appatlas/surface.py`.

| Feld | Bedeutung |
|---|---|
| `flaeche` | `art` (`website`, `fenster`), `id` (Host oder App-ID), `name` |
| `zustand` | Seite oder Menüzustand ohne Nummern; je Zustand eine Karte, Varianten mit eigener `id` |
| `darstellung` | Breite, Höhe, Skalierung, Zoom und Bildschirm bei der Aufnahme |
| `elemente[].id` | stabile Kennung (`feld.titel`, `zeile.knopf.verlaengern`) |
| `elemente[].relativ` | x, y, Breite, Höhe im Verhältnis zur sichtbaren Fläche |
| `elemente[].funktion` | Bedeutung; `benannt`, wenn ein Mensch sie vergeben hat |
| `elemente[].wirkung` | `bedienen` oder `freigabe` (nur nach Freigabe durch den Menschen) |

Regeln:

1. **Nie blind klicken.** Lagen dienen dem Wiedererkennen und Anzeigen. Das Ziel wird jedes Mal auf der lebenden Fläche gesucht und darauf geprüft, dass nichts darüber liegt.
2. Andere Breite, Skalierung, Zoom oder anderer Bildschirm heißt neu abgleichen, nicht umrechnen.
3. Keine Inhalte: keine Feldwerte, keine Anzeigentitel, keine Namen, Adressen oder Nummern.
4. Weicht der Zustand ab, entsteht eine neue Version. Vergebene Funktionen bleiben erhalten.

Erzeugt und genutzt werden die Karten von KiraBridge (`schablone.erfassen`, `schablone.karte`). Karten für Programmfenster gibt es noch nicht.
