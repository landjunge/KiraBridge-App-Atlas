# L06 · Notizen · privater Entdeckungsroboter

Ausführung im eigenen Ordner mit `sh run`. Der Einstieg prüft den aktuellen statischen Befund gegen card.json. robot.py prüft zusätzlich deren festgelegten SHA-256. Bei Abweichung keine alte Karte weiterverwenden. Erst die Änderungen prüfen, eine neue Karte unabhängig abnehmen und separat binden. Keine automatische Neufreigabe.

## Was tatsächlich untersucht wurde

macOS 15.7.4 (24G517), Notizen 4.12.7 (2998.63.0.1). discover.py liest nur feste Systemressourcen. Der Sandbox-Lauf sperrt Netzwerk und Apple Events sowie andere Benutzerverzeichnisse und erlaubt Schreibzugriffe nur im temporären Testbereich. Der Robotercode startet keine Apps und besitzt keinen Schreibadapter.

- Notes.sdef enthält Konto-, Ordner- und Notiz-IDs, Container, Freigabe, Kennwortschutz, Name, Klartext und Änderungsdatum. Das ist der bevorzugte Suchvertrag. Keine Aussage über die tatsächliche Suchfunktion oder deren Rechte.
- Metadata.appintents/extract.actionsdata enthält VisibleNotesQuery mit sechs Feldern einschließlich Ordner, Inhalt und Änderungsdatum. Ein Kontofilter ist in dieser Liste nicht nachgewiesen. ShowNotesAppSearchResultsLinkAction meldet openAppWhenRun=true. Kein Aufruf und keine Abfrage der persönlichen Kurzbefehle.
- AX wurde nur über HIServices BridgeSupport auf vorhandene API-Symbole geprüft. Zugänglichkeit von Notizen, sichtbare Auswahl und Rechte sind offen. Keine Fensterabfrage.
- AppleScript-Komponente und Compilerdatei vorhanden. Die isolierte Übersetzung von return 1 scheiterte laut compiler.log. Keine Schlussfolgerung über die Verfügbarkeit außerhalb der Sandbox.

## Was das Modell nachweist

Die A/B-Kopien sind über SHA-256 an #15 gebunden. checks.py stammt aus 12b7948c. Das Modell prüft die Notizsuche mit Unicode-Normalisierung. Beide Vorlagen enthalten das Stichwort. Im freigegebenen Modellbereich A muss genau die synthetische ID test-A passen. Der getrennte Sollabgleich nutzt die vorab erfasste Dateiidentität, Prüfsummen, einen festen Solltitel und den Zeitstempel der Testkopie. Der Zeitstempel ersetzt im Modell das Änderungsdatum. Keine native Quittung. Ergebnisse enthalten keine Textauszüge.

22 Modellfälle. Auch ein B-Treffer mit gleichem Titel und Datum scheitert. Eine Alternative ist nur im Modell bei vorab feststehender Nichtverfügbarkeit, expliziter Freigabe, frischer unveränderter Ist-Prüfung und klarem Schreibstatus erlaubt. Bei fehlendem Recht, falschem Treffer, unklarer Änderung oder Timeout endet der Versuch. Kein Wechsel nach Auslösung, keine Wiederholung. Die Adapterbezeichnungen im Protokoll stehen für simulierte Wege.

## Native Restlücke

Nur in einem separaten, lokalen, nicht synchronisierten Profil mit vorhandenen Rechten und funktionierender OSA-Komponente fortsetzen. Zwei eigene Testordner und direkte A/B-Notizen laut #15 vorbereiten. Konto, Ordner, Notiz-ID, ungeteilten und entsperrten Zustand sowie tatsächliche Änderungszeit separat erfassen. Vor jedem Leseversuch die Abgrenzung erneut prüfen. Nur Titel und Änderungszeit gegen die unabhängige Referenz bestätigen. Ohne belegte Eingrenzung weder Shortcut noch AX freigeben. Unklaren Schreibausgang zuerst auf dem ursprünglichen Ziel klären.
