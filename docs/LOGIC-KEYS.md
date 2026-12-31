# Logic-Befehle beim Namen ausführen

Der Adapter `macos.logic.keys` nutzt die Kurzbefehle, die in Logic Pro gerade
eingestellt sind. Er liest sie jedes Mal aus Logics Kurzbefehlfenster. Eine geänderte
Belegung wird deshalb ohne Anpassung berücksichtigt.

| Aktion | Wirkung |
|---|---|
| `search_commands` | sucht nach einem Teil des Namens und nennt Bereich, Taste, Risiko und Hindernis (höchstens 50 Treffer, sonst `complete: false`) |
| `run_command` | führt genau einen Befehl aus, angegeben mit Projekt, Bereich und Name aus der Suche |
| `run_risky_command` | dasselbe für Befehle, die löschen, aufnehmen, ersetzen, widerrufen oder schließen; Wirkung `destructive` |

Ein riskanter Befehl wird von `run_command` abgelehnt. Die Einstufung beruht auf
deutschen Wörtern im Befehlsnamen und kann einen Befehl übersehen.

## Wann nichts gesendet wird

* `no_key_assigned`: Der Befehl hat keine Taste. Der Adapter vergibt keine.
* `key_also_used_by`: Im aktiven Bereich löst dieselbe Taste auch einen anderen Befehl aus.
* `keypad_or_main_key_unclear`: Ziffern und Rechenzeichen ohne ⌘. Logic zeigt
  Ziffernblock und Haupttastatur gleich an.
* `area_not_active`, `active_area_unknown`: Bedient werden Spurenbereich und Mixer,
  jeweils nur, wenn sie den Fokus haben. Andere Editoren lehnt der Adapter ab.
* `another_window_is_open`: Auch Musiktastatur und Step-Input-Keyboard sperren, weil
  Buchstaben dort Noten auslösen.
* `key_command_window_already_open`: Das Fenster könnte gerade eine Taste lernen.

## Bestätigung

Eine gesendete Taste beweist nichts. Der Adapter vergleicht das Projektfenster vorher
und nachher: Fenster, Transport, Schalter, sichtbare Spuren und Regionen. `changed`
nennt die Unterschiede. Ohne sichtbare Änderung lautet die Antwort `sent_not_confirmed`.
Dann den Zustand prüfen und den Befehl nicht einfach wiederholen. Eine Änderung belegt
nicht, dass sie genau die gewünschte war.

## Stand

Geprüft am 31.12.2026 mit Logic Pro 12.2 (6644), deutsch, Intel, je ein Lauf auf einer
Testkopie: Suche gegen das Logic-Menü, „Cycle-Modus ein/aus“ hin und zurück, „Spur
löschen“ an einer eigens angelegten Spur. Das belegt den Weg, nicht jeden der rund
2.170 Befehle. Eine Suche dauert etwa 3 Sekunden, ein Befehl etwa 9. Neue Prüfung:
`scripts/logic_keys_check.py`.
