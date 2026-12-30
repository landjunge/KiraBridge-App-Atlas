# Praktischer Vergleich vollständiger Abläufe

Auf dem Intel-Mac mit macOS 15.7.4 liefen pro Aufgabe zwei Fensterlagen in zwei Wiederholungen mit gewechselter Reihenfolge. Eine erfolgreiche Zeile in der Tabelle setzt ein fachlich vollständiges Ergebnis voraus. Alle Zeiten sind Mediane erfolgreicher Abläufe in Millisekunden. Ein Strich bedeutet, dass es für dieses Verfahren keinen vollständigen Durchlauf gab.

## Aufgaben und Resultate

| Aufgabe | Schritte | Karten erfolgreich | Visuell erfolgreich | Karten ms | Visuell ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| Plakat drehen, auf 80 × 128 beschneiden und als PNG im ZIP liefern | 5 | 4/4 | 4/4 | 941 | 2886 |
| Landkarte horizontal spiegeln, Banner zuschneiden und als BMP speichern | 5 | 4/4 | 0/4 | 951 | – |
| Plakat um 180° drehen, quadratisch zuschneiden, TIFF mit gzip komprimieren | 5 | 4/4 | 4/4 | 952 | 2943 |
| Landkarte vertikal spiegeln, auf 128 × 96 beschneiden, PNG als Base64 ausgeben | 5 | 4/4 | 0/4 | 938 | – |
| Bestand aus Tabelle lesen, die drei größten Mengen sortiert speichern | 5 | 4/4 | 4/4 | 970 | 2964 |
| Mehrfach vorkommende Artikel alphabetisch als ZIP-Liste liefern | 5 | 4/4 | 4/4 | 926 | 2997 |
| Drei eindeutige Regionen ermitteln, sortieren und als Base64 liefern | 5 | 4/4 | 4/4 | 934 | 3003 |
| Nord-Archiv wiederherstellen, drei höchste Artikelcodes absteigend mit gzip liefern | 6 | 4/4 | 4/4 | 1126 | 3638 |
| West-Archiv wiederherstellen, einmalige Produkte alphabetisch als ZIP liefern | 6 | 4/4 | 4/4 | 1131 | 3588 |
| Ost-Archiv wiederherstellen und die drei kleinsten Lagerbestände ausgeben | 6 | 4/4 | 4/4 | 1134 | 3541 |
| Kleinanzeigen · Abholentwurf für gebrauchte Gitarre zu 96 Euro speichern | 6 | 4/4 | 4/4 | 1324 | 3530 |
| Kleinanzeigen · Stagepiano für 450 Euro bis Sonntag reservieren | 5 | 4/4 | 4/4 | 1093 | 2896 |
| Kleinanzeigen · Fahrrad um 15 Prozent auf 204 Euro reduzieren | 5 | 4/4 | 4/4 | 1095 | 2903 |
| Kleinanzeigen · Freundliche Antwort zur Zeltausstattung als Entwurf behalten | 5 | 4/4 | 4/4 | 1098 | 2915 |
| eBay · Gebrauchte Kameras bis 250 Euro filtern und günstigste zuerst zeigen | 6 | 4/4 | 4/4 | 1317 | 3385 |
| eBay · Maximalgebot für ein Stativ mit Zeitvorgabe simulieren | 5 | 4/4 | 4/4 | 1095 | 2879 |
| GitHub · Dringendes Issue zu CSV-Import im richtigen Repository vorbereiten | 5 | 4/4 | 4/4 | 1107 | 2873 |
| GitHub · Offene Pull Requests mit ausstehendem Review nach Alter ausgeben | 6 | 4/4 | 4/4 | 1315 | 3462 |
| OpenRouter · Testtarif und Tokenmengen auswählen und Musterkosten berechnen | 5 | 4/4 | 4/4 | 1099 | 2911 |
| LapStore · Günstigstes Lenovo mit mindestens 16 GB und zwei Jahren Garantie ermitteln | 5 | 4/4 | 4/4 | 1096 | 2843 |

## Einordnung

Pro Versuchsarm waren 424 Schritte vorgesehen. Die Karten erreichten 80 von 80 vollständigen Ergebnissen, 424 Klicks, keine Fehllokalisierung und keinen erkannten Fehlklick. Visuell wurden 72 von 80 Ergebnissen vollständig erreicht. 384 Klicks, 16 erfolglose Ortungen und acht Abbrüche wurden aufgezeichnet. In beiden Layouts scheiterte die OCR beim Start der zwei Landkartenaufgaben am Wort „Map“. Diese acht Versuche hätten Hilfe benötigt. Kein Mensch griff in einen Durchlauf ein. Ein falscher Klick wurde in keinem Arm beobachtet.

| Messwert | Desktop Karten | Desktop visuell | Web Karten | Web visuell |
| --- | ---: | ---: | ---: | ---: |
| Gesamtzeit aller Versuche in Sekunden | 40,42 | 108,99 | 46,66 | 122,80 |
| Mit Aufbau und Reset in Sekunden | 46,49 | 113,68 | 55,26 | 129,06 |
| Median erfolgreicher Abläufe in ms | 951 | 3.031 | 1.099 | 2.915 |
| P95 erfolgreicher Abläufe in ms | 1.146 | 3.659 | 1.323 | 3.526 |
| Begonnene Schritte | 212 | 180 | 212 | 212 |
| Ergebnisqualität im Mittel | 100 % | 80 % | 100 % | 100 % |

Bei 32 beidseitig erfolgreichen Desktop-Paaren war der Median der Zeitverhältnisse visuell zu Karten **3,15**. Bei 40 Webpaaren lag er bei **2,64**. Ein gemeinsames Prüfprogramm verglich die gelieferten Dateien beziehungsweise die im Dokument angezeigten Ergebnisfelder. Es prüfte Pixelwerte, Maße, Reihenfolge, Entwurfsstatus oder konkrete Rechenergebnisse. Die Qualität ist der Anteil zutreffender Sollfelder. Nur exakte Übereinstimmung mit allen Sollfeldern und die vollständig richtige Schrittfolge zählen als Erfolg.

**Erste Webserie aufbewahrt.** Bei der zweiten Runde fiel die Sichtbarkeit während der Auktionssimulation aus. Die Window-Server-Abfrage zeigte drei vollständig überdeckende Rahmen. Ein laufender Versuch und 19 weitere Aufbauversuche scheiterten. Beide Arme erreichten je 30 von 40. Das nicht aktivierende WebKit-Testpanel wird jetzt zu Beginn des nächsten Versuchs erneut sichtbar gemacht. Die komplette Webmessung mit dieser Anpassung ist die Referenz. Die erste Serie bleibt im Paket unter `raw/paired.json`. Es wurden keine Einzelversuche aus beiden Webserien zusammengemischt.

**Geltungsbereich.** Die Schritte sind vorgegeben. Karten suchen nach englischer Aktionsbezeichnung mit Anbieter oder nach Website-Auftrag und verwenden Masken für die Testoberflächen. Der visuelle Arm bekommt einen Bildschirmausschnitt des Testfensters und ermittelt das jeweilige Ziel über Apple Vision. Nur bei fehlender eindeutiger Position ist vor dem ersten Klick eine zweite Beobachtung erlaubt. Beide Wege verwenden lokale Mausereignisse. Gemessen wurde vom ersten Suchen oder Erfassen bis zum geprüften Ergebnis einschließlich Darstellungszeiten. Die Geräte-, Datei- und Fensteroperationen liefen real. Die Webseiten waren lokale, interaktive WebKit-Prüfseiten. Persönliche Browserprofile, echte Konten, Netzwerklaufzeit, Modellplanung und produktiver ChatGPT-Transport sind ausgenommen. Die Ergebnisse erlauben keine Hochrechnung auf beliebige Websites oder visuelle Agenten.

Die [wiederverwendbare Messanleitung](https://github.com/landjunge/KiraBridge/blob/5335478b5ae3e0bf5206a4c7235c927a22ecbd61/docs/ATLAS-FLOWS.md) benennt Datenquellen und Startbedingungen. Die [Referenzdatei](https://github.com/landjunge/KiraBridge/blob/5335478b5ae3e0bf5206a4c7235c927a22ecbd61/benchmarks/atlas/paired-v1.json) umfasst Einzelzeiten, Versuche, Soll- und Ist-Ergebnisse, Reihenfolge, Umgebung und Dateifingerabdrücke. Der Vergleich mit sich selbst ergab überall null Differenz. Die Suche wurde nach den UI-Läufen weiterentwickelt. Die gemessenen Quellstände stehen jeweils im Bericht.
