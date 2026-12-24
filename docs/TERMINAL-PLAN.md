# Terminal-App: Plan für die nächste Karte

Stand 24.12.2026. Die erste, nur lesende Karte mit fünf Funktionen ist einmal geprüft (zwei eigene Fenster;
Pannen beim Aufräumen: `TERMINAL-CLEANUP.md`). Grundlage: Skriptwörterbuch von
Terminal und der Vertrag in App Adapters (PR #11, `docs/terminal_routes.json`).

## Aufteilung

- **Karte (Apple-Events, nur lesend):** Fenster (`id`, `name`), Tab (`tty`, `busy`, `processes`,
  `custom title`), `contents` und `history` nur eines benannten Ziels.
- **KiraBridge, keine Kartenroute:** `session.catalog`, `session.read`, `session.input.text`,
  `session.input.enter`. Die vorhandene Sitzungsbindung wird wiederverwendet; Atlas baut keine
  zweite Steuerung.
- **Ausgeschlossen:** `do script` (führt beliebigen Code aus), `close`, `quit`, `delete`, `print`.

## Erster Zuschnitt (mit App Adapters abgestimmt)

Nur `get.window.name`, `get.tab.tty`, `get.tab.busy`, `get.tab.processes`, `get.tab.custom_title`;
`contents` und `history` vorerst nicht. Kein Auflisten: das Ziel wird immer übergeben. Tabs haben
keine Kennung; sie sind nur als Objektverweis `[{"class":"window","id":N},{"class":"tab",
"index":0}]` ansprechbar, eine bloße Zeichenkette ginge ins Leere.

## Zielbindung (von KiraBridge)

`SessionReference {pane_id, expected_pid}`, `pane_id = "terminal:<window_id>:<ttysNNN>"`; aus
`session.catalog` außerdem `tty`, `tab_index`, `tab_count`, `visual_window_id` (Tab-Gruppe, nicht
`window_id`), `identity_ambiguous`, `busy`, `processes`. Ein Ziel nur über `pane_id` und
`expected_pid`, nie über den Titel; bei `identity_ambiguous` keines. Die Karte braucht daraus
`window_id` und `tty`; der Tab ist über seine `tty` zu prüfen, nicht über eine feste Position.

## Sicherer Testplan

1. Ein eigenes, neues Fenster mit fester Testausgabe öffnet ein Mensch oder die vorhandene
   KiraBridge-Bindung; Atlas tippt nichts.
2. Nur dieses Fenster wird über `id` und `tty` gelesen. Keine Aufzählung fremder Inhalte.
3. Belege speichern keinen Bildschirmtext, nur den Vergleich mit der erwarteten Ausgabe.
4. Negativfall: fehlende Fensterkennung wird abgewiesen.
5. Laufende Agentensitzungen bleiben unberührt.

## Grenzen

`contents` ist reiner Text: Vorschlag und eigener Entwurf sind lesend nicht unterscheidbar.
Die Zustandserkennung je CLI liegt in KiraBridge. CLIs: höchstens `--version` und `--help`.
