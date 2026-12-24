# Terminal-Prüfung am 24.12.2026: was beim Aufräumen schiefging

Die fünf Belege stammen aus dem dritten Lauf. Die Fehler betreffen die beiden Versuche davor.

| Schritt | Was geschah | Fehler |
| --- | --- | --- |
| Lauf 1 | Ein Testfenster geöffnet (`atlas-Test-7e3845`, ttys007), dann Abbruch beim Fenster-Auflisten (falsche Parameter) | Abbruch im Aufbau: kein Aufräumen |
| danach | `pkill -t ttys007 -x sleep`, eigener Testordner gelöscht | `pkill` hat nichts beendet; nicht geprüft |
| Lauf 2 | 4 von 5 bestanden (Titel-Erwartung falsch) | Aufräumen nutzte wieder `pkill -t`; Skripte liefen weiter, Fenster blieben offen |
| Nachräumen 1 | SIGTERM an `/bin/sleep 240` auf der tty der Fenster mit Titel `atlas-(Test|Kontrolle)-<6 hex>.command`; `close` für `7e3845`, `6f3ffe`, `Kontrolle-5204b9` meldete Erfolg | Meldung „alle drei geschlossen“ war falsch: zwei Einträge blieben |
| Befund | `sleep 240` liefen noch: PID 43304 (ttys007), PID 43664 (ttys012) | Als „nicht meine“ bezeichnet, ohne Beleg; Elternprozess `-zsh` passt auch zu Testfenstern |
| Nachräumen 2 | Die Einträge `6f3ffe` und `7e3845` meldeten beide ttys007; erneut SIGTERM an `/bin/sleep 240` dort (PID 43304) | Geschlossene Fenster melden eine alte tty, die neu vergeben sein kann: es ist **nicht belegt**, dass PID 43304 aus einem eigenen Fenster stammte |
| Abschluss | Nach Ablauf der vier Minuten lief kein `sleep 240` mehr; `close` meldete Erfolg | `atlas-Test-6f3ffe` und `atlas-Test-7e3845` sind weiter als sichtbare, leere Fenstereinträge gemeldet |

Betroffen sein konnten nur Prozesse mit dem genauen Befehl `/bin/sleep 240`. PID 43664 wurde im
zweiten Durchgang nicht angefasst. Auf Anweisung wird nichts weiter beendet oder geschlossen.

## Regel seitdem

- Das Testskript schreibt seine Prozess-ID; beendet wird nur diese (`appatlas/apps/terminal.py`,
  so im dritten Lauf, der nichts zurückließ).
- Nie über tty, Titel oder Befehlsnamen beenden. `close` mit Rückgabe „ok“ gilt erst nach
  erneutem Lesen als erledigt.

## Nachgebessert (nur simuliert geprüft, `tests/test_terminal.py`)

- Jedes Fenster wird vor dem Öffnen vorgemerkt; scheitert der Aufbau, wird das Geöffnete abgebaut.
- Jedes Testskript wartet mit einer eigenen, einmaligen Dauer. Beendet wird eine Prozess-ID nur,
  wenn Befehl, Startzeit und tty noch passen.
- Das eigene Fenster wird am Tab-Titel erkannt, nicht an der tty. Geschlossen wird nur mit genau
  einem Tab und ohne laufenden Prozess; danach wird nachgelesen, und ein Rest wird gemeldet.

Die fünf Belege sind deshalb „übernommen“ (`carried`, mit Begründung im Paket): Die Datei hat sich
nach dem Lauf geändert, ein neuer nativer Lauf fand nicht statt. Die Aussage oben, der dritte Lauf
habe nichts zurückgelassen, gilt für die damalige Fassung.
