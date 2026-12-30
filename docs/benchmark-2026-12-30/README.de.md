[English](README.md) · **Deutsch** · [Einzelwerte als CSV](timings.csv)

# Bedienkarten und visuelle Steuerung am Mac

Am 30. Dezember 2026 bediente Kira über die installierte KiraBridge per Model Context Protocol (MCP) zwei Programme und zwei Webseiten. Codex bearbeitete die gleichen Aufträge mit nativem Computer Use (CUA) über Screenshots, Maus und Tastatur. **Beide Wege erzeugten die Archivkopie und den gewünschten Haupttext. Nur im Kartenlauf lag die Hauptnotiz am Ende im Zielordner.** Die Webaufträge hatten keinen gemeinsamen vollständigen Abschluss.

![RC114-Vergleich: Finder und eBay.](times-rc114.de.svg)

## RC114-Nachmessung: Finder in 7,274 Sekunden

Am 30. Dezember 2026 wurde derselbe Finder-Auftrag auf dem Intel-Mac allein wiederholt (KiraBridge 0.8.0rc114, Build `c50a66659414620eff52fb2a37eada74fb6908fb`). Alle 37 Aufrufe für 33 unterschiedliche Funktionen gingen gemeinsam in **einem** MCP-Sammelauftrag durch den ChatGPT-Tunnel.

| Finder-Messung | Zeit |
| --- | ---: |
| Ursprünglicher Computer-Use-Lauf (Untergrenze) | ≥ 210,410 s |
| Ursprünglicher MCP-Lauf | 86,812 s |
| RC111, Einzelaufruf-Wiederholung | 75,837 s |
| RC114, Finder parallel mit Notizen | 26,861 s |
| **RC114, Finder allein** | **7,274 s** |

**37/37 erfolgreich, 37/37 Feedback-Einträge gespeichert, kein Abbruch.** Original und fertige Markdown-Archivkopie sind bytegleich (38 Bytes, SHA-256 `2579007d80a06ca2b0a70459511b0a04a183282f2f68d7747a3cbf27db75adb4`). Gegenüber der dokumentierten CUA-Untergrenze sind das mindestens **28,93× bzw. 96,54 % weniger Laufzeit** (203,136 s). Die 7,274 s messen den gesamten Sammelaufruf einschließlich Tunnel; Vorbereitung und zusätzlicher unabhängiger Datei-Readback sind separat. CUA erhielt denselben Finder-Auftrag, jedoch blieben zwei numerische Etiketten, eine separate URL und der exakte Bytevergleich in dessen Nachweis offen. Die ursprüngliche Tabelle und Grafik darunter bleiben als historische Messung erhalten.

## RC114-Nachmessung: eBay

Der dokumentierte eBay-Ablauf wurde am selben Mac erneut über die installierte KiraBridge (RC114) ausgeführt: **20,655 s**, 9/9 Kartenaktionen erfolgreich, 9/9 Feedback-Einträge gespeichert, erfundene Übungsauktion gestoppt. Gegenüber dem früheren CUA-Lauf mit 281,998 s (einschließlich Browserwechsel) sind das **13,65× bzw. 92,68 % weniger Laufzeit**. Dieser Faktor vergleicht gemessene Laufzeiten, nicht vollständig identische Ergebnisse: Der CUA-Lauf umfasste keine vollständige Übungsauktion. Keine echte Auktion, keine Nachricht und kein Kauf.

Das neue Diagramm zeigt nur Finder und eBay; Kleinanzeigen wird mangels abgeschlossenem CUA-Vergleich bewusst nicht aufgenommen. Die ursprüngliche Grafik und Messwerttabelle folgen als Historie.

![Laufzeiten am Mac mit abweichenden Endzuständen. Die Werte stehen in der folgenden Tabelle.](times.de.svg)

## Gemessene Laufzeiten

| Bereich | KiraBridge MCP | Codex CUA | Differenz | Verhältnis CUA/MCP | Kürzere Laufzeit relativ zu CUA |
| --- | ---: | ---: | ---: | ---: | ---: |
| Finder | 86,812 s | ≥ 210,410 s | ≥ 123,598 s | ≥ 2,42× | ≥ 58,74 % |
| Apple Notizen | 91,614 s | 395,354 s | 303,740 s | 4,32× | 76,83 % |
| eBay | 57,946 s inkl. Übung | 281,998 s inkl. Browserwechsel | — | — | — |
| Kleinanzeigen | 42,510 s | 40,920 s nur Vorprüfung | — | — | — |

**Die Faktoren beschreiben die Dauer dieser Läufe.** Die Ergebnisse, der Prüfumfang und die ausführenden Assistenten unterschieden sich. Daraus lässt sich weder die Zeitersparnis bei identischem Endzustand noch der isolierte Effekt der Karten ableiten. Für die vier gültigen MCP-Läufe ergeben sich 86,812 + 91,614 + 57,946 + 42,510 = **278,882 s** (4 min 38,882 s). Die Vorprüfung bei Kleinanzeigen ersetzt keinen CUA-Lauf. Daher gibt es keine vergleichbare Vierersumme und keinen Gesamtfaktor.

## Welche Ergebnisse stimmen überein?

- **Finder.** Beide Seiten begannen mit getrennten Kopien derselben 38-Byte-Textdatei. Sie legten einen Ordner an, duplizierten, benannten um, verschoben, kommentierten, änderten die Dateiendung und prüften Sperren. Original und Markdown-Kopie blieben erhalten. MCP meldete **33/33** Funktionen erfolgreich und las die Zieldatei unabhängig zurück. CUA bestätigte Pfad, sichtbaren Text und Größe. Zwei numerische Etiketten, die separate URL und ein Bytevergleich einschließlich letztem Zeilenumbruch blieben offen. Nach einem wirkungslosen Ziehen gelang das Verschieben per Tastatur.
- **Apple Notizen.** Beide erstellten drei Testnotizen, änderten den Haupttext und lasen ihn in der Endfassung zurück. Der MCP-Bericht nennt **38 Erfolgsmeldungen auf Funktionsebene**. Die 42 Aufrufe einschließlich Wiederholungen verteilen sich auf 17 mit `ok`, 24 mit `reply_only` und einen mit `unconfirmed`. Bei der älteren Textänderung `set.note.body` fehlte die Bestätigung. Für `script.move.note` und `script.delete.folder` gab es zunächst nur Antworten, das Verschieben war indirekt belegt. CUA korrigierte einen Eingabefehler in der eigenen dritten Notiz. Das Verschieben scheiterte. Die Hauptnotiz blieb im Eingang, der daher erhalten blieb. Beide Nebenobjekte wurden gelöscht. Objekt-IDs, getrennte Textformate, Anhänge und Schutzmerkmale waren visuell nur teilweise prüfbar.
- **eBay.** Gemeinsame Aufgabe war eine Suche nach einem gebrauchten Herrenrad bis 150 € mit Sortierung nach Preis inklusive Versand. Die Suchkarte meldete Erfolg. CUA sah nach neuer Suche **null exakte Treffer**. Die Auswahl der Sortierung war sichtbar, die Reihenfolge ließ sich nicht belegen. Ab bestätigter Startseite dauerte die Suche 115,100 s, ab der ersten eigenen eBay-Bedienung 151,882 s. Diese Zeiten sind in 281,998 s enthalten. MCP deckte **8/9** Funktionen ab, einschließlich Titelentwurf und lokaler Übungsauktion. Die Auktionsplanung wurde ausgelassen. CUA hielt den Titel nur im Protokoll fest. Es gab kein echtes Gebot.
- **Kleinanzeigen.** **17/17** ausgewählte Karten im gültigen Lauf, darunter lokaler Entwurf, Preisänderung, Vorschau, Löschen, Testsuche und fiktiver Preisvergleich. Der erste explorative Lauf (225,042 s) entfiel wegen unsicherer Formularübernahme und fehlender Suchmaske. Bei CUA blieb die Atlas-Schablone auf der Startseite sichtbar. Abbruch vor dem eigentlichen Vergleich, ohne sie zu nutzen oder Einstellungen zu ändern. Es wurde kein Live-Entwurf angelegt, nichts gekauft, verschickt oder veröffentlicht.

## Gleiche Funktionen, unterschiedliche Zeitgrenzen

Die folgenden Paare ordnen dieselbe Tätigkeit zu. Links steht die vom Connector gemeldete Laufzeit eines Aufrufs oder einer ausdrücklich genannten Gruppe. Rechts steht ein visueller Arbeitsabschnitt einschließlich Navigation, Modellwartezeit, möglicher Korrektur und Kontrolle. **Für diese Zeilen gibt es keine paarweise gemessene Ende-zu-Ende-Ersparnis.** Eine eigenständige MCP-Gesamtzeit je Einzelschritt fehlt.

| Tätigkeit | Connector (s) | CUA-Abschnitt (s) |
| --- | ---: | ---: |
| Finder · Ordner anlegen | 22,760 | 37,891 |
| Finder · Duplizieren | 1,785 | 11,997 |
| Finder · Dateinamen ändern | 1,001 | 17,341 |
| Finder · Datei verschieben | 1,285 | 23,215 |
| Finder · Datei sperren, prüfen und entsperren | 1,028 + 1,221 + 1,090 | 10,879 |
| Finder · Ordner sperren, prüfen und entsperren | 1,239 + 1,070 + 1,149 | 10,149 |
| Notizen · Hauptnotiz anlegen | 2,110 | 15,251 |
| Notizen · Zweite und dritte Notiz anlegen | 1,396 / 2,035 | 22,054 / 14,623 |
| Notizen · Suchen | 2,579 | 18,025 |
| Notizen · Umbenennen und Text anhängen | 1,620 + 1,237 | 22,790 |
| Notizen · Uhrzeit und Gesamttext ändern | 1,295 + 1,426 | 13,868 |
| Notizen · Archiv zweimal umbenennen | 1,039 / 1,158 | 19,922 / 21,360 |
| eBay · Gefilterte Suche | 1,647 | 115,100 ab Startseite |

## Wie die Zahlen entstanden

Je Bereich zählt ein ausgewählter Durchlauf pro Weg auf demselben Mac. Die Uhr lief ab dem ersten Werkzeugaufruf bis zum letzten Ergebnis bzw. Abbruch, einschließlich Kommunikation und Wartezeiten innerhalb des Bereichs. Der visuelle Lauf nutzte keine Karten, Skripte, DOM-Steuerung oder eigene OCR. Es wurden weder frühere Mausvergleiche noch Testfenster oder neue Messungen eingerechnet.

- **Rechnung.** Für CUA-Zeit V und MCP-Zeit M ist die Differenz V − M, der Faktor V / M und die relative Zeitdifferenz 100 × (V − M) / V. Bei Notizen gilt 395,354 − 91,614 = 303,740 s. Erst das Ergebnis wird gerundet. Bei Finder fehlen zwischen Anbindung (rund 4,660 s) und der durchgehenden Messung (205,753 s) Zeitmarken. Als konservative Untergrenze verwenden wir 210,410 s. Die Lücke wird nicht geschätzt.
- **Fehlversuche.** In Notizen entfielen 75,249 s auf Zeitprüfung und Verschiebeversuche und 18,705 s auf einen weiteren Verschiebeversuch. Der erste Abschnitt enthält auch eine erfolgreiche Prüfung. Beide Abschnitte bleiben in der Gesamtzeit. Bei eBay entfielen 117,356 s auf Browserzugriff, Fensterwechsel und Wartezeit bis zum Tabwechsel. Zwei Koordinatenklicks scheiterten, die Tastaturbedienung gelang.
- **Daten.** Die [anonymisierten Einzelwerte](timings.csv) enthalten pro Bereich und Zeitart die Reihenfolge, die Funktion und Millisekunden. `connector` bezeichnet einzelne Aufrufe, `visual` die Abschnitte der sichtbaren Bedienung. Wiederholungen bleiben erhalten. Der erste Eintrag `create_folder` in Notizen ist im Protokoll ohne Paketpräfix und Dauer verzeichnet. Bei der Zählung nach Funktionsnamen gehört er wie die späteren Aufrufe zu `create_folder`. Das leere Feld bedeutet unbekannt. Die 37 Finder-Aufrufe summieren sich auf 97,908 s und überschreiten damit die gestoppte Laufzeit. Den zeitlichen Zusammenhang der Aufrufe kann man daraus nicht rekonstruieren. Maßgeblich für die Tabelle sind die unabhängig gestoppten Gesamtzeiten.
- **Belegstärke.** `ok` steht für eine Erfolgsmeldung, `reply_only` für einen reinen Antwortbeleg, `unconfirmed` für die unbestätigte Änderung. `observed` beschreibt einen sichtbaren Abschnitt. Die übrigen Markierungen benennen Messlücke, fehlgeschlagenes Verschieben, falschen Zielordner oder Vorprüfung. Die 96 gemeldeten Funktionen (33 + 38 + 8 + 17) sind keine 96 unabhängigen Ergebnisprüfungen. Ein Lauf erlaubt keine Aussage über typische Geschwindigkeit oder Erfolgswahrscheinlichkeit.
