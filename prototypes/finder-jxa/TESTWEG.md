# L06 · Finder #16/#19 · 23.12.2026

**Stand** Bibliothek ohne Startpunkt. Keine Finder-Abfrage, keine Auswahl ausgelöst. Die aktuelle UID 501 bleibt gesperrt. Kein Nachweis einer nativen Auswahl.

## Reproduzierbare lokale Prüfung

Im ursprünglichen Arbeitsordner `sh check` ausführen. Die Sandbox für Compiler und JXA sperrt Netzwerk und Apple Events sowie andere Benutzerpfade. Die zwei temporären Kopien aus #16 müssen den SHA-256-Werten aus #15 entsprechen. Fenster 101 und 102 und die beobachtete Zeile sind eingespeiste Testwerte. JXA prüft die tatsächliche Dateisystem-ID über Foundation gegen stat. Nur das passende A darf match mit Fenster, Gerät und Inode liefern. Vier Abweichungen müssen stop liefern. Für den Swift-Typcheck im selben Verzeichnis:

    export D="$PWD"
    sh offline "$(xcrun --find swiftc)" -sdk "$(xcrun --show-sdk-path)" -typecheck FinderJXA.swift

## Native Abnahme nur im isolierten, unbenutzten Testgast

1. Freigegebenen Offline-Testgast mit bestehender Test-UID über 501, geprüftem Rücksetzpunkt und vorhandenen AX-Rechten verwenden. Falls nicht vorhanden, hier stoppen. Keine Rechteabfrage, kein Benutzerwechsel. Im Gast dieselben geprüften Quellen verwenden, neu kompilieren und den Digest der geprüften receipt.scpt getrennt festhalten. Keine Übernahme der lokalen Fenster- oder Datei-IDs. Kein automatischer Start.
2. Zwei frische private Kopien A und B mit gleichem Dateinamen, unterschiedlichen Markern und den angegebenen Prüfsummen erstellen. Pfad, Gerät und Inode beider Ordner und Dateien binden. Links ausschließen. Nur vom Testhost selbst erzeugte Fenster mit je einem Tab und leerer Auswahl benutzen. Fenster- und Tabkennungen beim Erzeugen erfassen. Keine Suche in vorhandenen Fenstern.
3. **Fehlender Anschluss** Der Testhost muss authorizedSample bereitstellen. Bereits vor der Bindung Fokus-, Tab-, Ziel- und Auswahlsprünge über einen unabhängig laufenden AX-Beobachter erfassen, auch A→B→A. Bei Beobachtungslücke, Dialog, Fokusverlust, unbekanntem Ziel, geändertem Zähler oder nicht leerem B sofort nil. Nur bekannte AX-Referenzen verwenden. Aus der sichtbaren, einzigen markierten Zeile von A erst die URL mit der erlaubten URL vergleichen, erst danach deren Identität lesen. Keine fremden URLs auflösen. BoundRow aus der Beobachtung bilden, niemals aus dem Sollwert. Ohne diese Nachweise bleibt der Einstieg gesperrt.
4. Negativfall vor Auslösung mit B als falschem Ziel. Erwartet werden stopped, null NSWorkspace-Aufrufe und beide Auswahlen leer. Für einen separaten positiven Fall neu binden. Nur bei stabilem A darf NSWorkspace einmal die A-Datei auswählen. Diese API garantiert kein bestimmtes Fenster. Keine Nutzung während Nutzerarbeit.
5. Finder.sdef definiert selection für das vorderste Fenster. Deshalb liest JXA weder globale Auswahl noch Fensterlisten. Der AX-Leser belegt die Auswahl. JXA prüft die übergebenen Fenster- und Pfadwerte sowie unabhängig die Datei-ID. Swift vergleicht die vollständige Rückgabe und verlangt nochmals dieselbe sichtbare A-Zeile und unverändertes B innerhalb von fünf Sekunden. Bei Unklarheit nach Auslösung bleibt das Ergebnis open. Kein erneutes Auslösen oder Fokuskorrektur.
6. Nur eindeutig zugeordnete eigene Fenster und Testkopien zurücknehmen. Bei unklarer Zuordnung stoppen und den isolierten Testklon über den geprüften Rückweg verwerfen.
