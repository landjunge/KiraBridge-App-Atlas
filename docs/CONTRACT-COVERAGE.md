# Öffentlicher Kartenbestand am 30. Dezember 2026

Alle **167 veröffentlichten Desktop-Pakete** erfüllen `kb-appcard/2`. Alle **1.314 Aktionen und Webfunktionen** haben einen abgeleiteten Vertrag nach `kb-action-contract/1`. Das getrennte [Protokoll mit Aktionskennungen](../evidence/contract-coverage-20261230.json) zeigt drei verschiedene Sachverhalte. Es zählt vollständige Pflichtfelder im Paket, offene fachliche Fragen im Vertrag und die tatsächlich vorhandenen Belege. Ein erfolgreicher Programmlauf des Berichts bestätigt ausschließlich den Abgleich.

| Öffentliche Quelle | Pakete oder Profile | Aktionen | Ohne Vertragslücke vorher | Jetzt | Offene Verträge |
| --- | ---: | ---: | ---: | ---: | ---: |
| macOS | 163 | 1.166 | 218 | 1.152 | 14 |
| Windows | 4 | 23 | 21 | 21 | 2 |
| Web | 24 | 125 | 0 | 55 | 70 |
| Gesamt | 191 | 1.314 | 239 | **1.228** | **86** |

Für Linux enthält dieses Archiv keine Desktop-Pakete. Die Quellprüfung belegt keine native Abnahme auf Windows oder Linux. Installierte Kataloge und private Ergänzungen liegen außerhalb der Zählung.

## Was vollständig erfasst ist

* Alle 1.189 Desktop-Aktionen haben Fähigkeit und Wirkung. Alle 511 Aktionen mit explizitem Ausgabeparameter besitzen eine Konfliktregel. Alle 1.041 Dateiparameter geben die Art an. Die Suche hat auf beiden Desktop-Plattformen eine Begleitdatei je Paket. 19 bisher als Zustandsänderung angezeigte Leseaktionen in Logic, Notizen und Safari liefern jetzt die vorgesehene Liste oder ein Objekt.
* Für alle 436 Wert- und neun Listenrückgaben im Desktop-Bestand steht ein Typ fest. Bei 216 Zustandsänderungen ohne gesonderten fachlichen Rückgabewert bleibt `value_type` leer. Das Erfolgskriterium steht in der Nachkontrolle. Die [Plattformregeln](../appatlas/contracts/) geben 464 Referenzen vorsorglich nur für eine Auflösung frei. Eine längere Lebensdauer ist damit nicht belegt.
* Die 502 expliziten CLI-Ausgaben und zehn impliziten Dateiumwandlungen sind über die im Beleg gespeicherte Planprüfsumme an 482 verschiedene positive Prüfpläne gebunden. Der [Katalog](../appatlas/contracts/outputs.json) enthält 60 Arten von Kontrollen, darunter auch die Abwesenheit der Quelle. Er übernimmt die Namen der Prüffelder ohne Beispieldaten. Ein Plan spezifiziert die Kontrolle. Ein Lauf muss sie weiterhin für die konkreten Eingaben erfüllen.
* Für 125 Webfunktionen sind die Angaben von 142 verschiedenen Schritten an die jeweilige Reihenfolge gebunden. Die [Schrittbeschreibungen](../appatlas/contracts/web_steps.json) folgen [KiraBridges Kartenregister](https://github.com/landjunge/KiraBridge/blob/3afefe57c99342bea9cd0f5058219f2e8d705889/src/kirabridge/browser/cards.py). 42 Leseergebnisse haben eine fachliche Objektbeschreibung. Vier Gruppen unterscheiden die Ergebnisse der auswählbaren Schritte bei Discord-Orten, Entwürfen, gespeicherten Suchen und Treffervergleichen. Die Vertragsregeln sind Hinweise für den Aufrufer. Sie ändern weder die ausführbaren Schritte noch Berechtigungen.
* Der Abgleich mit den KiraBridge-Quellmodulen hat für alle 1.314 Einträge denselben Vertrag und dieselbe Bindung wie der Roboter ergeben. 1.252 Bindungen unterscheiden sich vom Ausgangsstand. Alte Beobachtungen bleiben bei ihrer bisherigen Bindung. Sie gelten für die geänderte Beschreibung erst wieder nach passender Prüfung.

## Die 15 geklärten Ergebnisse

Die Typen folgen den vorhandenen Prüfprogrammen. Eine neue Geräteausführung wäre ein eigener Nachweis. Die [Zuordnung im Code](../appatlas/contracts/properties.py) hält die jeweilige Nachkontrolle fest.

| Karte und Aktion | Fachliches Ergebnis und Grenze | Quelle |
| --- | --- | --- |
| Kontakte · `get.person.birth-date` | Geburtstag als lokaler Kalendertag aus dem Zeitstempel | [Kontakte](../appatlas/apps/contacts.py) |
| Kontakte · `get.custom-date.value` | Kalendertag des konkreten Datumseintrags derselben Person | [Kontakte](../appatlas/apps/contacts.py) |
| Image Events · `get.image.bit-depth` | Textbezeichnung der Farbstufen. Keine numerische Bitzahl ableiten. | [Bildprüfung](../appatlas/apps/image_events.py) |
| Image Events · `get.image.color-space` | Farbraumname wie Gray oder RGB | [Bildprüfung](../appatlas/apps/image_events.py) |
| Image Events · `get.image.file-type` | Formatname aus der Bilddatei | [Bildprüfung](../appatlas/apps/image_events.py) |
| Image Events · `get.image.location` | Kennzeichnung des Elternordners. Als undurchsichtigen Wert behandeln, keinesfalls als Pfad verwenden. | [Bildprüfung](../appatlas/apps/image_events.py) |
| Image Events · `get.image.resolution` | Zwei Dichtewerte in Pixel pro Zoll, mit den Metadaten abgleichen | [Bildprüfung](../appatlas/apps/image_events.py) |
| Mail · `make.to_recipient` | Zustandsänderung am selben ungesendeten Entwurf. Die Adresse zurücklesen, keine ID voraussetzen. | [Mail](../appatlas/apps/mail.py) |
| Mail · `get.signature.content` | Signaturtext erhalten. Der historische Vergleich ignoriert Leerraum am Ende. | [Mail](../appatlas/apps/mail.py) |
| Erinnerungen · `get.list.color` | Farbcode als Text im Format `#RRGGBB` | [Erinnerungen](../appatlas/apps/reminders.py) |
| Erinnerungen · `get.list.emblem` | Symbolkennung als Text | [Erinnerungen](../appatlas/apps/reminders.py) |
| System Events · `get.property-list-item.kind` | Bezeichnung des Plist-Typs | [System Events](../appatlas/providers.py) |
| System Events · `get.property-list-item.value` | Typabhängiger Plist-Wert. Nur der Textfall ist hier durch die Probe gedeckt. | [System Events](../appatlas/providers.py) |
| System Events · `get.xml-element.value` | Elementtext am gewählten XML-Element | [System Events](../appatlas/providers.py) |
| Terminal · `get.tab.processes` | Liste von Prozessnamen im betreffenden Tab. Keine Prozess-IDs ableiten. | [Terminal](../appatlas/apps/terminal.py) |

## Was offen bleibt

| Bereich | Anzahl | Erforderliche Klärung |
| --- | ---: | --- |
| Musik und Erinnerungen | 12 | Vollständige zulässige Grenzen für zehn EQ-Bänder, Vorverstärkung und Priorität. Einzelne Prüfwerte genügen dafür nicht. Minima und Maxima sind im Paketformat optional. |
| Erinnerungen | 1 | Beim Löschen einer Liste den Verbleib aller zugehörigen Erinnerungen nachweisen. |
| plutil | 1 | `lint` ist als Lesen deklariert und schreibt die Standardausgabe in eine neue Datei. Wirkung und Berechtigung vor einer Routenänderung neu prüfen. |
| Windows | 2 | Bei Explorer die Wiederherstellung aus dem Papierkorb belegen. Bei Notepad den Erhalt der Codierung beim Überschreiben prüfen. |
| Web | 68 | Zu den Bedienfunktionen ist keine Maske exportiert. 22 Seitenöffnungen, 19 Suchen, 21 Textvorbereitungen, drei Entwürfe, eine Nachricht, eine Vorschau und eine Maskenumschaltung brauchen je nach Weg eine passende Bindung oder eine belegte maskeunabhängige Ausführung. |
| Kleinanzeigen | 2 | `nachrichten.lesen` enthält `anfragen.lesen` mit Wirkung Bedienung. `schablone.karte` enthält den Schreibschritt `schablone.erfassen`. Beide sind aus dem reinen Leseumfang ausgeklammert. Eine Änderung der veröffentlichten Abläufe braucht eigene Nachweise. |

Die **Beleglage** wird davon getrennt bewertet.

* 1.189 archivierte native Belege, darunter 311 übernommene. 936 enthalten mindestens fünf Läufe und mindestens drei Varianten. 253 beruhen auf einem Lauf. Der Modus `kirabridge` ist in diesen Paketbelegen nicht vertreten.
* Für zwölf Mail-Aktionen stimmt der alte Ausführungspfad nach [der Änderung der Existenz- und Aufräumprüfung](https://github.com/landjunge/KiraBridge-App-Atlas/commit/b883c7f) nicht mehr. Die frühere Mail-Datei ergibt mit den übrigen gebundenen Quellen wieder `348d333e…`, die aktuelle `013aa6ff…`. Eine native Wiederholungsprüfung unter dem aktuellen Fingerabdruck bleibt Pflicht. Auch die beiden neu beschriebenen Mail-Ergebnisse gehören dazu. Der bestehende Pakettest mit passendem Apple-Adapter meldet diesen Befund weiterhin. CI ohne den Adapter überspringt diesen Teil.
* Bei 92 Belegen fehlt die Kaltstartzeit. Betroffen sind Logic Live (48), gespeicherte Logic-Projekte (7), Notizentext (18), Fotos (12) und Safari-Tabs (7). Median und p95 sind vorhanden. Diese Werte erlauben keine Rekonstruktion des ersten Laufs.
* Webstufen laut Profilen sind 109 Übungsseite, 11 ChatGPT, vier Live und ein Entwurf (`kleinanzeigen/suche.verwalten`). Die zwölf Webfunktionen mit Masken behalten ihre exportierten Bindungen. Der Abgleich hat keine Website bedient.
* 143 reguläre Quellmanifeste enthalten 523 identische und 20 weitere Aktionen. Acht Entwurfsmanifeste enthalten 67 identische und 29 weitere Aktionen. Darunter sind `export_track`, `bounce_project` und `bounce_track`. Die drei Teilstände mit 67 identischen Aktionen zählen nicht zusätzlich. Alle diese Manifeste verwenden Format 2. Die 61 separaten Synthesizerprofile verwenden `kb-synthcard/1`. Die [Liste außerhalb der Pakete](../evidence/contract-coverage-20261230.json) benennt die Kandidaten, ohne sie zu importieren.

### Künftige Zeitangaben

Die fünf betroffenen Prüfskripte verwenden jetzt dieselbe Berechnung wie der [Prüfkern](../appatlas/verify.py). `cold_ms` erfasst den ersten gemessenen positiven Aufruf der jeweiligen Aktion, bevor die Zeiten sortiert werden. Bei mehreren Aufrufen zählen für Median und p95 nur die Wiederholungen. Bei einem einzelnen Aufruf stehen alle drei Felder für dieselbe Beobachtung. Die Zahl der Läufe bleibt eins. Diese Adapterzeit sagt weder einen frischen Programmstart noch die Gesamtdauer eines ChatGPT-Auftrags aus. Die historischen 92 Lücken bleiben erhalten.

## Suchprüfung und Reproduktion

Im aktuellen Archiv kommt keine Aktions-ID innerhalb derselben App in mehreren aktiven Karten vor. Bei künftigen Konflikten verlangt die direkte Auflösung einen eindeutigen Treffer und nennt die Auswahl als `Karten-ID@Version/Aktions-ID`. Eine abweichende Versionsangabe führt zum Abbruch. Der Neuaufbau verwirft keine unregistrierten oder lokal veränderten Suchdateien und keine abweichenden Maskenbindungen. Die fünf Prüfskripte reservieren eigene Ausgabeverzeichnisse. Eine fehlgeschlagene Logic-Nachprüfung darf keinen alten Erfolg derselben Aktion übernehmen.

Der Vergleich verwendet auf beiden Seiten denselben [KiraBridge-Quellstand](https://github.com/landjunge/KiraBridge/commit/3afefe57c99342bea9cd0f5058219f2e8d705889), identische Pakete und einen leeren lokalen Ergänzungsindex. Geändert wurden die Begleitdateien. Die Prüfung umfasst vorhandene positive Fälle zu den betroffenen macOS-Karten und Windows sowie die Desktop-Gegenproben aus den fünf Dateien `evidence/search-*.json`. Richtige Ersttreffer stiegen von **65 auf 70 von 74**. Beide Fassungen enthielten sich in **25 von 25** Gegenproben. Kein zuvor richtiger Fall ging verloren. Vier Windows-Anfragen blieben offen.

* [Blindfälle](../evidence/search-blind-20261230.json), Nr. 17, Datei im Explorer markieren.
* [Frühere Schlussstichprobe](../evidence/search-holdout-20261230.json), Nr. 11, 13 und 17, Multiplikation, Subtraktion und Bildumwandlung.

Die zusätzlichen 37 direkten Begriffsprüfungen innerhalb der passenden Karte ergaben sieben und danach 37 richtige Ersttreffer. Sie prüfen gezielt die hinterlegten Begriffe. Sie sind keine unabhängige Stichprobe. Diese Prüfung erhebt keine Zeiten und wiederholt keinen Bedienbenchmark.

Für den vollständigen Abgleich die in [pyproject.toml](../pyproject.toml) festgelegte Apple-Bibliothek und den genannten KiraBridge-Quellstand im Python-Suchpfad bereitstellen. Der Standardaufruf funktioniert ohne beide Zusatzquellen. Fehlt der Apple-Adapter, meldet der Bericht die betroffenen Nachweise als nicht prüfbar.

```sh
python -m appatlas robot coverage
previous=$(mktemp -d)
git archive 2eb6837cd0c35bf3d7eff7312b5ec659f06b84a0 dist | tar -xf - -C "$previous"
python -m appatlas robot coverage --paired --previous-dist "$previous/dist" --out "$previous/report.json"
```

Der Bericht prüft Paketprüfsummen, Suchdateien, Rückgabetypen, Parameter, Kataloge, Projektionen und Bindungen. Er schreibt nur auf ausdrückliche Angabe von `--out` in eine neue Datei. Die getrennten Befehle `python -m appatlas.contracts.catalog` und `python -m appatlas.search` erzeugen die abgeleiteten Dateien nach einer fachlichen Änderung neu. Änderungen daran benötigen eine erneute Prüfung im Arbeitszweig.
