# Fachliche Qualität der Bedienkarten

Grundlage ist das veröffentlichte Atlas-Archiv bei `70bde50803a96afef28e1956254070a41e381f81`. Die Zahlen beziehen sich ausschließlich auf öffentliche Pakete und die mitgelieferten Beschreibungen. Individuelle Installation, private Ergänzungen und Freigaben sind davon unabhängig.

| Bestand | Karten oder Profile | Aktionen oder Funktionen |
| --- | ---: | ---: |
| macOS | 163 | 1.166 |
| Windows | 4 | 23 |
| Websites | 24 | 125 |

Die 1.189 Desktop-Aktionen teilen sich 1.094 verschiedene Bezeichner für Fähigkeiten. 412 lesen, 719 schreiben und 58 sind als destruktiv gekennzeichnet. Bei allen 511 Aktionen mit einem Ausgabepfad ist der Umgang mit einem vorhandenen Ziel beschrieben. Das ist eine gute Grundlage.

## Was zuerst besser werden sollte

1. **Die tatsächliche Änderung benennen.** `file.write_text` in Windows Notepad ersetzt den Inhalt einer vorhandenen Datei. `write` allein unterscheidet das nicht vom Anlegen einer Kopie. Auch beim Ändern eines Mailbetreffs ist der Entwurfszustand wichtig. Ich würde pro Aktion zusätzlich die Operation, betroffene Objekte, mögliche Folgewirkungen und die Grenze zur Veröffentlichung ausweisen. Bei `script.delete.list` in Erinnerungen muss vorab erkennbar sein, welche enthaltenen Objekte betroffen sein können. Ungeklärte Folgen bleiben offen. Kleinanzeigen trennt das Ausfüllen bereits vom Veröffentlichen.

2. **Ziele wiedererkennbar machen.** 571 Aktionen verwenden zusammen 582 Parameter vom Typ `app_object`. Die Begleitinformationen nennen 302-mal eine ID, 214-mal einen POSIX-Pfad, 50-mal einen Namen, elfmal eine Adapter-ID und fünfmal eine Referenz. Nur sieben Parameter nennen ausdrücklich eine liefernde Aktion in `from_action`. Ein vorhandener Resolver kann das heute schon teilweise ergänzen. In der Karte sollten Objektklasse, Konto oder Container, gültige Referenzart, Lebensdauer und Umgang mit mehreren Treffern stehen. Gleichnamige Listen in verschiedenen Konten sind ein notwendiger Prüffall.

3. **Ergebnisse als Daten beschreiben.** Bei 339 der 410 macOS-Ergebnisse mit `kind=value` ist der Werttyp der Begleitbeschreibung leer. Beispiel Finder `get.file.size` und `get.file.physical-size` müssen logische Länge und belegten Speicher klar trennen. Beide brauchen Typ, Einheit, Messbezug und einen definierten Umgang mit fehlenden Werten. Ähnlich wichtig sind Zeitzone, Kalendertag und Uhrzeit bei Erinnerungen. Eine fehlende Fälligkeit darf nicht als Mitternacht erscheinen.

4. **Prüfung und Wiederholung pro Aktion festlegen.** Nach dem Umbenennen muss die gleiche Objektidentität unter dem neuen Namen wiederzufinden sein. Vor einer Wiederholung von `append` in Notizen muss geprüft werden, ob der Abschnitt bereits vorhanden ist. Bei unbekanntem Ergebnis darf die Karte keinen zweiten Schreibversuch nahelegen. Eine Rücknahme sollte nur dann angeboten werden, wenn Vorzustand und unveränderter Zwischenstand nachprüfbar sind.

5. **Eingaben präzisieren.** Von 119 Ganzzahlparametern haben 103 Grenzen und 29 eine Einheit. Reine Zähler benötigen oft keine Einheit. Für Dauer, Offset, Größe oder Mischpegel ist sie wesentlich. Bei Textparametern sollten zulässige Formate und Grenzfälle direkt neben dem Feld stehen. Beispiele sind Dateiname ohne Pfadtrenner, Datum ohne Uhrzeit sowie der Unterschied zwischen Klartext und formatiertem Inhalt.

6. **Vergleichbarkeit und Nachweisgrenze erhalten.** Jede Desktop-Aktion enthält genau eine Route. Alternativen können in anderen Karten liegen. Zwei Aktionen mit gleichem Ziel sind erst austauschbar, wenn auch Nebeneffekte, Rückgabedaten und Verhalten bei Konflikten übereinstimmen. Von 1.189 Archivbelegen stammen 253 aus einem Lauf, 933 aus fünf und drei aus sechs Läufen. 311 macOS-Belege sind als übernommen markiert. Alle 1.189 nennen als Ausführungsmodus `native`. Das allein belegt keinen erfolgreichen ChatGPT-Auftrag auf dem aktuellen Gerät.

## Empfohlene Einführung

Für Finder-Umbenennung, Notizen-Anhängen, Erinnerungen-Löschung, Notepad-Überschreiben und Kleinanzeigen-Veröffentlichung zuerst je einen verbindlichen Vorher-/Nachher-Fall, einen Mehrdeutigkeitsfall und eine unterbrochene Ausführung beschreiben. Bei strengen Format-2-Lesern die bestehende Nutzlast unverändert lassen und neue beschreibende Felder separat versioniert an Paket und Aktion binden. Änderungen mit Einfluss auf Ausführung oder Erfolgskriterium brauchen einen eigenen, gezielten Nachweis. Die Bewertung hier ändert keine Karte und keinen Beleg.
