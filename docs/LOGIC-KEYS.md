# Logic-Befehle beim Namen ausführen

Der Adapter `macos.logic.keys` führt Logics eigene Befehle beim Namen aus. Logic speichert
jede Taste unter einer Befehlsnummer. `appatlas/logic_key_names.py` enthält Nummer, Bereich
und Namen aller 2.173 Befehle von Logic Pro 12.2 (6644), deutsch. Die Tasten liest der Adapter
bei jedem Aufruf aus Logics Einstellungen. Es öffnet sich kein Fenster.

| Aktion | Wirkung |
|---|---|
| `search_commands` | sucht nach einem Teil des Namens und nennt Bereich, Taste, Risiko und Hindernis (höchstens 100 Treffer, sonst `complete: false`) |
| `run_command` | führt genau einen Befehl aus, angegeben mit Projekt, Bereich und Name aus der Suche |
| `run_risky_command` | dasselbe für Befehle, die löschen, aufnehmen, ersetzen, widerrufen oder schließen; Wirkung `destructive` |

Ein riskanter Befehl wird von `run_command` abgelehnt. Die Einstufung beruht auf
deutschen Wörtern im Befehlsnamen und kann einen Befehl übersehen.

## Einmalig: jedem Befehl eine Taste geben

Ab Werk haben rund 1.400 Befehle keine Taste. Logic beenden, dann:

```sh
python -B scripts/logic_keys_assign.py <neuer-sicherungsordner>
```

Das Skript gibt ihnen Tastencodes, die es auf keiner Tastatur gibt. Nur Programme können sie
senden, versehentlich drücken lassen sie sich nicht. Vorhandene Tasten bleiben unverändert.
Vorher wird die ganze Einstellungsdatei gesichert.

## Hintergrund oder Vordergrund

Globale Befehle wirken auch, wenn ein anderes Programm vorne ist. Für alle anderen Bereiche
holt der Adapter Logic nach vorne und gibt dem passenden, offenen Bereich den Fokus.

## Wann nichts gesendet wird

* `no_key_assigned`: Der Befehl hat keine Taste, siehe oben.
* `key_also_used_by`: Im aktiven Bereich löst dieselbe Taste auch einen anderen Befehl aus.
* `area_not_active: run …`: Der Editor ist nicht offen. Der genannte globale Befehl zeigt ihn.
* `area_not_supported`: Sampler, Werkzeugmenü, Drum Machine Designer, Step-Input-Keyboard,
  Bedienoberflächen und Installationsfenster werden nicht bedient (139 Befehle).
* `text_field_active`: In Logic wird gerade ein Text bearbeitet.
* `another_window_is_open`: Ein Dialog ist offen. Bei einer normalen Taste sperrt jedes
  Zusatzfenster, weil etwa die Musiktastatur Buchstaben in Noten umsetzt.
* `commands_unknown_for_this_logic_version`: Nummern und Namen gelten nur für Build 6644.

## Bestätigung

Ein gesendeter Code beweist nichts. Der Adapter vergleicht das Projektfenster vorher und
nachher: Fenster, Fokus, letzten Widerrufen-Schritt und die sichtbaren Werte. `changed` nennt
die Unterschiede. Ohne sichtbare Änderung lautet die Antwort `sent_not_confirmed`, etwa bei
einem neuen Rasterwert. Dann den Zustand prüfen und den Befehl nicht einfach wiederholen. Eine
Änderung belegt nicht, dass sie genau die gewünschte war.

## Stand

Geprüft am 31.12.2026 mit Logic Pro 12.2 (6644), deutsch, Intel, auf einer Testkopie: Suche
gegen das Logic-Menü, „Cycle-Modus ein/aus“ hin und zurück, „Spur löschen“ an einer eigens
angelegten Spur, dazu einzelne Befehle aus Transport, Spuren, Mixer und den Editoren. Das
belegt den Weg, nicht jeden Befehl. Eine Suche dauert etwa 0,05 Sekunden, ein bestätigter
Befehl 0,4 bis 1,6 Sekunden. Neue Prüfung: `scripts/logic_keys_check.py`.
