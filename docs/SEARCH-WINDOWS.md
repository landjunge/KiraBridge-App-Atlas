# Atlas, Fensterservice und Vergleich mit visueller Bedienung

Stand 30.12.2026 auf einem Intel-Mac mit macOS 15.7.4 (24G517), einem Display und Backing-Faktor 2. Atlas-Basis `70bde508`. Die [KiraBridge-Änderung](https://github.com/landjunge/KiraBridge/commit/b934f009856412ce464d596b09a18c2f2316079c) liegt auf einem eigenen Entwicklungszweig. Gemessen wurde aus dem Quellbaum mit frischen Testverzeichnissen. Keine Aktivierung der produktiven Installation.

## Bedienung vom Auftrag bis zum geprüften Ergebnis

| Aufgabe | Fälle je Weg | Karte und Maske, Median | Bildschirmfoto und Maus, Median | Faktor |
| --- | ---: | ---: | ---: | ---: |
| macOS, Bild drehen oder spiegeln | 16 | 147,8 ms | 413,5 ms | 2,80 |
| GitHub Docs, Suchfeld „Search or ask Copilot“ treffen | 4 | 73,6 ms | 330,6 ms | 4,49 |
| Kleinanzeigen, „Finden“ treffen | 4 | 87,2 ms | 375,7 ms | 4,31 |
| Lapstore, „Store“ treffen | 4 | 105,3 ms | 375,2 ms | 3,56 |
| Telegram, „FAQ“ treffen | 4 | 96,5 ms | 311,2 ms | 3,22 |
| Alle Webaufgaben zusammen | 16 | 95,8 ms | 350,6 ms | 3,66 |

Pro Weg gelangen **32 von 32 Versuchen**, davon 16 auf dem Desktop und 16 im Web. Es gab in der abgeschlossenen Messreihe **null falsche Treffer, null ausgelassene Aktionen und null Wiederholungen**. Daraus lässt sich bei dieser kleinen, gezielten Auswahl kein Unterschied der Fehlerraten ableiten. Die Zeilen für die Websites enthalten nur vier Messungen. Der Faktor ist der Quotient der Mediane.

Die Uhr beginnt mit dem vorgegebenen Auftrag bei geöffneter Oberfläche und endet nach der unabhängigen Prüfung. Bild und Ausgangszustand stimmen pro Paar überein. Vier verschiedene Fensterpositionen und -größen, wechselnde Reihenfolge und identische Ausgabekontrolle. Die visuelle Variante bekommt nur das Bild des eigenen Fensters beziehungsweise den oberen Bildstreifen der Seite. Apple Vision findet lokal die Beschriftung. Die Position ergibt sich aus der erkannten Textbox. Beide UI-Wege senden dieselben lokalen AppKit-Mausereignisse. Die visuelle Auswahl verwendet keine DOM- oder Accessibility-Koordinaten. Die anschließende gemeinsame Zielkontrolle verhindert Bedienungen außerhalb des erlaubten Bereichs. Eine nicht zustande gekommene Bedienung wird getrennt von einer falschen Bedienung gezählt. Weder ein entfernter ChatGPT-Aufruf noch die Reaktionszeit einer Person sind in diesen Messungen enthalten.

### Desktop

Ein isoliertes AppKit-Fenster stellt vier Bedienknöpfe für das echte macOS-Programm `/usr/bin/sips` dar. Die Anordnung der Knöpfe wechselt. Aufträge sind horizontales oder vertikales Spiegeln und Drehungen um 90 oder 180 Grad. Beide UI-Wege starten dieselbe Verarbeitung über die tatsächlich gewählte Schaltfläche. Das synthetische, asymmetrische Prüfbild hat 321 × 213 Pixel. Ein unabhängiger Vergleich prüft Formatabmessungen, alle RGB-Werte und die unveränderte Quelldatei. Alle Ausgaben liegen im temporären Verzeichnis.

* Die Maskenvariante sucht die Aktion in 1.166 veröffentlichten Funktionen, löst die Kennung in einer nur für dieses Fenster erzeugten Maske auf und liest Fensterdienst und aktuelle Knopfgeometrie erneut. Bis zur Zielkoordinate vergingen im Median 13,8 ms, visuell 280,4 ms.
* Der direkte KiraBridge-Weg über `execute_appcard`, beschränkt auf das Testverzeichnis, lag bei **137,6 ms** und 16/16 korrekten Ausgaben. Er braucht keinen Mausklick. Der Kartenstatus der zugrunde liegenden Aktion bleibt unverändert.
* Das Testfenster ist eine Messvorrichtung. Es ist keine serienmäßig mitgelieferte Oberfläche von sips. AppKit lieferte seine eigenen aktuellen Kontrollelemente. Das Fenster nahm weder Tastaturfokus noch globale Eingaben an. Die normale Fokusprüfung für produktive Systemeingaben bleibt bestehen.
* Der Katalogaufbau für diesen Versuch dauerte 868,2 ms, die Testmaske 2,1 ms. Beim einmaligen Kaltstart kann der visuelle Weg deshalb schneller sein. Die Vorteile gelten vor allem für wiederverwendete Indizes und Masken.

### Webseiten

Die isolierte WebKit-Ansicht hat die öffentlichen Dokumente [GitHub Docs](https://docs.github.com/en), [Kleinanzeigen](https://www.kleinanzeigen.de/), [Lapstore](https://www.lapstore.de/) und [Telegram](https://telegram.org/) geladen. Sie akzeptiert nur die jeweilige Startadresse und ausgewählte Stylesheets und Schriften, ohne Seiten-Skripte, Konten, dauerhaftes Browserprofil oder zusätzliche Tabs. Die Zeit für das Laden des gemeinsamen Ausgangszustands lag je nach Seite bei 0,74 bis 2,84 Sekunden. Sie ist separat ausgewiesen.

Aufgabe ist jeweils der Klick auf das namentlich bezeichnete Bedienelement. Ein unabhängiger Listener in einer isolierten JavaScript-Umgebung verifiziert ein einzelnes vertrauenswürdiges Klickereignis mit dem richtigen tatsächlichen Ziel. Die Standardwirkung bleibt unterdrückt. Dadurch bleiben Navigation, Formularversand, Anmeldung und Käufe außerhalb dieser Prüfung. Die Messung belegt keinen vollständigen Such-, Inserats- oder Bestellvorgang. Sie belegt auch keine Live-Abnahme der Chrome-Erweiterung.

Für Kleinanzeigen kommt der Anker aus der vorhandenen Startseitenmaske, deren Hash mit der Funktionsreferenz verglichen wird. Bei den drei übrigen Profilen gibt es Karten für Links, aber keine passenden gespeicherten DOM-Masken. Die Versuche haben die betreffenden Kopfzeilenanker mit KiraBridges Overlay vorab im Arbeitsspeicher erfasst. Der Aufbau dauerte 16 bis 67 ms je Seite. Diese Messmasken wurden nicht in den Bestand übernommen. Die tatsächliche Seite wird nach jeder Größenänderung neu gelesen.

**Vorlauf und Ausschlüsse.** Die GitHub-Start- und Preisseite führten zu einer unerwarteten Navigation. Die GitHub-Hilfe gehört zum vorhandenen Profil und ließ sich direkt laden. Bei Lapstore war „Partner“ ein nicht zulässiger Zielpunkt. In vier Vorversuchen je Weg erfolgte dort kein Klick. Beim ersten Telegram-Versuch verwarf die Zuordnung den FAQ-Link viermal als Listeninhalt, die visuelle Variante traf viermal. Die Testoberfläche kennzeichnet jetzt den eingegrenzten Navigationsbereich ausdrücklich als Kopfbereich. Die Rohdaten führen diesen Vorlauf getrennt. Das eBay-Profil sieht keine automatisierte Live-Bedienung vor. Es gab dort keinen Vergleichslauf. Die genannten Faktoren gelten für die abgeschlossenen Aufgaben.

## Welche Verknüpfungen stehen zur Verfügung?

* 12 Kleinanzeigen-Funktionen besitzen 16 geprüfte strukturelle Verweise auf sechs gespeicherte Seitenmasken. Jede Referenz enthält Host, Zustand, Karten-ID, Version, Hash und symbolische Anker. Nur der Inhalt der Referenz wurde verglichen. Die Nachweisstufen der Funktionen bleiben erhalten.
* 31 macOS-Aktionen verweisen bei übereinstimmendem Build auf vorhandene Profile für TextEdit, QuickTime, Mail und Musik. Neun Windows-Aktionen besitzen konkrete UI-Automation-Anker für Rechner und Notepad. Die vier Windows-Archive mit 23 Funktionen sind im Katalog lesbar. Ein neuer Windows-Ausführungsweg ist damit nicht freigeschaltet.
* `robot link` erzeugt zu einem bestehenden Paket einen neuen Suchordner. Die Maske hat die Art `fenster` und dieselbe App-ID. Das Feld `funktion` des Elements enthält die eindeutige Aktions-ID oder `karten-id/aktions-id`. Freie Beschreibungen werden nicht als Bindung geraten. Die Zuordnung ist an Paket-Hash, Aktionsdigest und Maskenhash gebunden.
* Ein Suchtreffer ist ein Vorschlag. Bei mehreren Geräten zuerst die Instanz in der Werkzeugantwort prüfen. Den gewählten Treffer auf demselben Gerät mit `appcard.describe` und vor einer Ausführung mit `appcard.preflight` konkretisieren. Bei unklarer Zuordnung keine automatische Auswahl. Schreibrechte und Ausführungswege sind davon unabhängig.

## Fenster prüfen

`appatlas.window_service.resolve` nimmt zwei Lesefunktionen für denselben Gerätekontext an und liest Fenster, aktuelles Element und Fenster erneut. Die Bindung prüft Prozessstart, PID, Fensterkennung, Zustand, aktuelle Größe, Sichtbarkeit und Eindeutigkeit. Ein Dialog, eine abweichende Revision, ein geschützter Anker oder eine verdeckte Position verhindert die Ausgabe eines Bedienpunkts. Bei instabiler Oberfläche neu beobachten. Niemals einen gespeicherten Mittelpunkt ungeprüft verwenden.

macOS erhält globale Punkte. Lokale Backing-Pixel werden erst nach Abzug des Ursprungs des betroffenen Displays berechnet. Der Quotient von CGDisplayPixelsWide und Bildschirmbreite war hier 1, während AppKit den Faktor 2 meldete. Die vier unabhängigen Messungen mit dem echten Window-Service-Code und einem verschobenen, unterschiedlich großen Panel wichen **0 Punkte** vom AppKit-Mittelpunkt ab. Das Panel war nach dem Schließen im Window Server nicht mehr vorhanden. Ein physischer Displaywechsel war auf diesem Mac mit nur einem Bildschirm nicht möglich.

Windows liefert bereits physische Bildschirmkoordinaten. Die Identität enthält zusätzlich Thread-ID und Prozesserstellungszeit. Ein zweiter Monitor, unterschiedliche DPI, maximierte Fenster und Linux-Koordinaten wurden mit definierten Eingabedaten geprüft. Für Linux ist ein explizit in logischen Einheiten gelieferter Compositor-Rahmen nötig. Eine native Linux-Abnahme ist offen.

Bei Webseiten gibt `web locate` die Fenstermetadaten an `schablone.karte` weiter. Der vorhandene Tab muss bereits gewählt sein. Die Antwort muss Karte, Hash, sichtbaren eindeutigen Anker und Fensterabgleich bestätigen. Auf macOS haben Chrome und Core Graphics unterschiedliche Fensterkennungen. Ein aktiver passender Browserprozess und ein eindeutiger Rahmen ersetzen keine vollständige Tiefenordnung gleichrangiger Fenster.

```sh
python3.11 -m appatlas robot link --surface maske.json --dist dist/macos --out out/neu/search
python3.11 -m appatlas robot locate maske.json anker --sample zwei-fensterlesungen.json
python3.11 -m appatlas web locate kleinanzeigen start suchwort --tab 7 --window fenster.json
```

Der zweite Aufruf ist eine Wiedergabe mit den vier Schlüsseln `expected`, `observed`, `before`, `after`. Beispiele stehen in `tests/test_window_service.py`. Der dritte Aufruf setzt die verbundene neue KiraBridge-Version voraus. Er darf nur mit der aktuellen Tabnummer und einem frischen Fensterdienst-Ergebnis verwendet werden. Alle drei Aufrufe erzeugen keine Prüfbelege.

## Nachvollziehen

Die [Messanleitung im KiraBridge-Zweig](https://github.com/landjunge/KiraBridge/blob/b934f009856412ce464d596b09a18c2f2316079c/docs/ATLAS-SEARCH-WINDOWS.md) beschreibt Abhängigkeiten, Kompilierung und Befehle. Für den reinen Geometrieversuch dieselben sieben System-Quellen mit `scripts/atlas_window_probe.swift` aus diesem Atlas kompilieren, dessen JSON-Ausgabe mit `PYTHONPATH=. python3.11 scripts/check_atlas_window.py DATEI` gegen AppKit prüfen. Die getrennte [Kartenbewertung](CARD-QUALITY.md) enthält konkrete Empfehlungen für die Aktionsverträge.

## Suchmessung

Der Test benutzt einen temporären Katalog aus den öffentlichen Archiven. Die Windows-Plattform wurde für den Katalog ausgewählt, ohne einen Windows-Bedienlauf zu behaupten. Die zehn festen Geschwindigkeitsabfragen wurden je zehnmal gestellt. Der vergrößerte Katalog enthält weitere 4.624 Aktionen mit eigenen IDs, gleichem Wortschatz und ohne kopierte Nachweise. Das ist ein Lasttest mit Wiederholungen und keine Sammlung von 5.790 unabhängig geprüften Funktionen.

| Warmer Index | Vorher Median / P95 | Neuer Stand Median / P95 |
| --- | ---: | ---: |
| 1.166 macOS-Aktionen | 74,73 / 189,18 ms | 6,41 / 7,51 ms |
| 5.790 Aktionen im Lasttest | 78,45 / 202,85 ms | 10,16 / 11,92 ms |
| 253 vorhandene Website-Proben | 5,56 / 13,49 ms | 0,40 / 0,61 ms |

Das erste Einlesen dauerte 803 ms für den normalen und 877 ms für den vergrößerten Katalog. Vier zuvor abgewiesene Windows-Archive waren anschließend lesbar. Die 253 Webfragen mit Angabe der Website erreichten 253 statt 248 Ersttreffer. Diese Sätze sind Teil des Katalogs.

Die lokale authentifizierte MCP-Verbindung mit Testidentität ChatGPT erreichte bei vier Anfragen zu Finder, Kalender und TextEdit in fünf warmen Durchgängen **25,43 ms Median und 26,96 ms P95**. Die erste Anfrage benötigte 913 ms. Der Test prüft die Antwort von `tool_search` bis zur gerichteten Folgeoperation `appcard.describe`. Internetlaufzeit, Modell und produktiver Connector wurden nicht gemessen.

### Suchqualität und Grenzen

**Unabhängige Stichprobe nach dem Commit.** Die Datei [search-unseen-20261230.json](../evidence/search-unseen-20261230.json) entstand erst nach dem Push. In 20 positiven Fällen landete die vorgesehene Funktion 13-mal statt sechsmal auf Platz eins. Siebenmal gab es keinen Vorschlag. Es gab keinen falschen Ersttreffer. Alle vier Negativfälle blieben ohne Vorschlag, zuvor drei. Nach der Auswertung dieser Stichprobe wurde der Code nicht weiter angepasst.

| Ziel | Platz eins | Kein Vorschlag |
| --- | ---: | ---: |
| macOS | 6/9 | 3 |
| Windows | 1/5 | 4 |
| Web | 6/6 | 0 |

Offen sind freie Umschreibungen für Abtastrate in Logic, Albuminhalt in Fotos, Tab-Auswahl in Safari, Drehen in Paint, Ordnerinhalt im Explorer und zwei Rechenoperationen. Insbesondere die kleine Windows-Stichprobe erlaubt keine Aussage, dass beliebige Alltagssprache schon zuverlässig verstanden wird.

**Entwicklung und Regression.** Unter den [121 bekannten Fällen](../evidence/search-cases-20261230.json) waren 103 positive und 18 negative. Der Endstand lieferte 101 richtige Ersttreffer und 103 Treffer unter den ersten drei, dazu 18 korrekte Enthaltungen. Bei Safari und Fotos kam eine alternative Funktion vor der erwarteten ID. Die ersten 103 Fälle können direkt mit dem alten Stand verglichen werden. Damals gab es 18/85 Ersttreffer und 11/18 korrekte Enthaltungen. Bei weiteren 18 Aufgaben mit App-Filter lieferte die frühere Fassung keinen einzigen Treffer. Das war der Anlass, unterscheidende Treffer innerhalb einer bekannten App als Teiltreffer zuzulassen. Alle 18 gelangen danach im Wiederholungstest. Diese Wiederholungen messen Regression, keine allgemeine Trefferwahrscheinlichkeit.

[Einzelmessungen und Vorläufe](../evidence/measurement-20261230.json) dokumentieren auch die schwachen ersten Versuche. Die beiden Suchdatensätze lassen sich separat mit dem Benchmark-Skript ausführen. Für die unabhängige Stichprobe nur den Dateinamen austauschen. Richtige und falsche Ziele werden über vollständige Karten- und Aktions-IDs verglichen.

### Prüfstand

Der kombinierte KiraBridge-Lauf ergab 246 bestandene Fälle und einen übersprungenen Chromium-Test. Die letzte Änderung an der Teiltreffersuche bestand anschließend 43 einschlägige Prüfungen. Die Fenster- und Browserkorrekturen bestanden in einem eigenen Lauf 110 Prüfungen. Im Atlas bestanden 48 gezielte Tests, nach der Formatierung nochmals zehn zum Fenster- und Kartenvertrag. Die Gruppen überlappen sich. Beide Swift-Messprogramme wurden mit den KiraBridge-Systemquellen kompiliert. Keine vollständige Releaseprüfung, keine Installation, keine Verschiebung von Produktivdaten.
