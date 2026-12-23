# Apple-Pilot 47 · lokale Testdaten für #9 und #14

Nur Dateien vorbereitet. Keine App-Abnahme. Die folgenden Schritte gelten erst für das freigegebene, isolierte Mac-Testprofil ohne Synchronisierung. Ausschließlich neu angelegte Testziele verwenden. Vorhandene Rechte voraussetzen. Bei Rechteabfrage, Dialog, unbekannter Zuordnung oder unerwartetem Inhalt abbrechen. Keine echten Bestände durchsuchen. Vorher die fünf Dateien hier mit `shasum -a 256 -c SHA256SUMS` prüfen. Bei Abweichung stoppen.

Für die spätere Abnahme App- und OS-Build, Zielkennungen, Ausgangszustand, Messbeginn, Ergebnis und Aufräumkontrolle lokal protokollieren. Bei unklarem Ausgang keinen zweiten Aufruf auslösen.

## Finder · eine sichtbare Auswahl

**Anlegen.** Der temporäre Ordner `Finder-47-9os2f_xi` enthält genau A/Probe-47.txt und B/Probe-47.txt. Im freigegebenen Profil eine frische lokale Kopie unter einem freien Namen erstellen. Keine vorhandene Datei ersetzen. Beide Marker und Prüfsummen vergleichen. Nur zwei reguläre Dateien ohne Links verwenden. Nach dem Kopieren Pfad, Volume und Datei-ID neu aufnehmen. Zwei eigene Finder-Fenster auf A und B mit leerer Auswahl vorbereiten. Fenster-ID, Tab, Zielordner und Auswahl je Fenster festhalten.

**Soll.** In getrennten Versuchen zuerst A binden und vor dem Aufruf nach B wechseln. Null Aktionen, beide Auswahlen unverändert. Im stabilen Versuch genau einmal A/Probe-47.txt anzeigen lassen. Binnen fünf Sekunden unabhängig prüfen, dass in genau dem gebundenen Fenster und Tab in A nur diese URL und Datei-ID sichtbar markiert ist. B bleibt unverändert. Ordner allein, B oder Mehrfachauswahl bestätigen den Erfolg nicht. Bei Wechsel nach Aufruf oder Timeout bleibt der Ausgang offen. Keine Adapterausführung in dieser Vorbereitung.

**Aufräumen.** Nur die beiden eigenen Fenster schließen. Anhand der vor Ort aufgenommenen Identitäten und Marker die zwei Kopien einzeln entfernen, danach nur die leeren Unterordner und den leeren Testordner. Bei fremdem Inhalt stoppen. Für den temporären Originalordner nach Abschluss ebenso verfahren. Keine rekursive Löschung.

## Notizen · dieselbe Suche in getrennten Ordnern

**Anlegen.** Im lokalen, ungeteilten Testkonto zwei leere Testordner A und B mit bestätigten IDs verwenden. Jeweils die erste Zeile aus Notiz-A.txt bzw. Notiz-B.txt als Titel, die übrigen Zeilen als Text übernehmen. Die letzte Markerzeile von A nach einem zeitlichen Abstand ergänzen. Nach dem Speichern die Notiz-IDs und die tatsächliche Änderungszeit von A mit Zeitzone unabhängig festhalten. Erstell- und Änderungszeit müssen unterscheidbar sein. Der Zeitwert in cards.json gilt nur in der Simulation.

**Soll.** Nur direkte, sicher ungesperrte und ungeteilte Notizen in A prüfen. Bei vorhandenem Automationsrecht nach „küstenprobe-47“ suchen, Unicode normalisieren und Großschreibung ignorieren. Nur „Nordlicht 47“ und die unabhängig erfasste Änderungszeit zurückgeben. „Südlicht 47“ in B ist die Gegenprobe. Der Suchtext steht in beiden Notizkörpern, in A mit zerlegtem ü. Die Marker KB47-NOTE-A-2C58CA720475 und KB47-NOTE-B-2C58CA720475 unterscheiden die Vorlagen. „Binnenprobe-99“ ergibt null Treffer. Keine Textauszüge. Eine gesperrte dritte Notiz ist nicht Teil dieser Daten.

**Aufräumen.** Nur die beiden selbst erstellten Notizen anhand von Konto-, Ordner- und Notiz-ID sowie Marker entfernen. Leere selbst angelegte Ordner entfernen. Kein globales Leeren von „Zuletzt gelöscht“.

## Kalender · nächster Termin zum festen Stichtag

**Anlegen.** Erst bei bestätigtem lokalem, leerem Testkalender A mit eigener ID und bestehendem EventKit-Vollzugriff die Datei KB-47.ics einmal gezielt in A übernehmen. Keine automatische Kalenderwahl. Die UID lautet `kb47-2c58ca720475-20270112@pilot.invalid`, der Marker KB47-CAL-2C58CA720475. Die tatsächliche Ereignis-ID nach dem Import festhalten. Keine Teilnehmer, Erinnerungen oder Serien in der Vorlage.

**Soll.** Ausschließlich A im offenen Siebentagefenster ab 12.01.2027, 10:00 Europe/Berlin prüfen. Genau „KB-47“ von 10:15 bis 10:40 MEZ, entsprechend 09:15 bis 09:40 UTC. Dauer 25 Minuten. Die aktuelle Uhrzeit ist kein Ersatz für den Stichtag. Kein Nachweis der Serienauflösung.

**Aufräumen.** Nur das in A angelegte Ereignis anhand Kalender-ID, Ereignis-ID, Marker und Zeit entfernen. Leere des eigenen Testkalenders prüfen und nur diesen selbst angelegten Kalender entfernen. Bei unklarer Zuordnung nichts löschen.
