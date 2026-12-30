# Bedienkarten aus Erfahrungen weiterentwickeln

## Welche Aussage eine Karte trägt

`kb-appcard/2` bleibt die Grundlage für die Ausführung. `kb-action-contract/1` ergänzt pro Aktion die beabsichtigte Änderung, Nebenwirkungen, Geltungsbereich einer Referenz, Eingabegrenzen, Ergebnisbedeutung, Vorbedingungen, unabhängige Nachkontrolle, Verhalten bei Abbruch und offene Fragen. Der Vertrag beschreibt die erforderliche Prüfung. Eine tatsächliche Bestätigung braucht weiterhin einen eigenen Beleg. Eine neue Beschreibung erhält weder ein neues Prüfdatum noch einen Vertrauensstatus.

Die Bindung umfasst die Paketprüfsumme, alle Routendigestwerte, die passende Suchbeschreibung, Plattform, Vertragsinhalt und hinterlegte Suchbegriffe. Bei Websites zählt die exportierte Funktion einschließlich Ablauf und Masken. Die Nachweisstufe bleibt ein separates Feld. Aus einer veränderten Maskenfassung entsteht eine andere Bindung. Ältere Beobachtungen bleiben im Bericht. Die Laufzeit leitet die Beschreibung aus dem installierten Atlas ab. Ein lokaler Ergänzungsindex kann ausschließlich bereits bekannte Ausdrücke und Prüfhilfen auswählen.

| Komponente | Besonderheit | Beispiel |
| --- | --- | --- |
| macOS | Apple Events, Objektbezug, Adapter, Arbeitsdateien | Finder unterscheidet logische Länge und Plattenbelegung in Byte. Bei einer Notiz muss nach einem Abbruch der Inhalt vor einem weiteren Anhängen kontrolliert werden. |
| Windows | Laufwerkspfade, Dateikonflikte, UI Automation und Ergebnisform | Der Texteditor ersetzt vorhandenen Inhalt. Der Rechner liefert einen Zahlenwert. |
| Linux | Werkzeugidentität, Benutzer und Dateirechte, Anzeigeprotokoll und AT-SPI | Bei einem Wechsel von Sitzung oder Compositor muss der Fensterbezug neu geprüft werden. |
| Web | Herkunft, Tab, Dokument, aktive Maske, Konto und Freigabegrenze | Ein Anzeigenentwurf bleibt lokal in Vorbereitung. Die Veröffentlichung verlangt eine eigene Entscheidung und Kontrolle am selben Objekt. |

Die Plattformen sind unter `appatlas/contracts/` getrennt. Ergänzungen definieren ihre fachlichen Regeln in der passenden Komponente und nutzen gemeinsame Prüf- und Messfelder. Unbekannte Einheiten, Lebensdauern, Nebenwirkungen und Nachbedingungen bleiben als Lücken sichtbar. Ein beschriebener Adapter ist keine Zusage, dass er auf dem Gerät läuft.

## Wiederholbarer Lernlauf

Aus dem Atlas-Checkout mit Python 3.11, den Entwicklungsabhängigkeiten von KiraBridge und dem passenden App-Adapters-Paket ausführen. Die Vergleiche schreiben nur in neue Arbeitsordner. Die CLI unterstützt ausdrücklich ausgewählte Beobachtungen. Es gibt keine passive Aufzeichnung der ChatGPT-Unterhaltungen.

```sh
export PYTHONPATH="$PWD:/path/to/KiraBridge/src:/path/to/KiraBridge-App-Adapters/src"
python3.11 -m appatlas robot improve \
  --cases evidence/search-cases-20261230.json \
  --cases evidence/search-unseen-20261230.json \
  --cases evidence/search-domain-20261230.json --out out/start

python3.11 -m appatlas robot compare --out out/messung-1
python3.11 -m appatlas robot compare --out out/messung-2
python3.11 -m appatlas robot improve \
  --cases evidence/search-cases-20261230.json \
  --cases evidence/search-unseen-20261230.json \
  --cases evidence/search-domain-20261230.json \
  --previous out/start --comparison out/messung-1 --comparison out/messung-2 \
  --flows /path/to/results.json --out out/folge
```

Der Ablaufbericht muss gegen den als `--previous` angegebenen Kartenstand gemessen worden sein. Das Beispiel für die Erzeugung steht in KiraBridge unter `docs/ATLAS-FLOWS.md`. Nur mit der vorigen Momentaufnahme kann der Import eine Position im Ablauf einer damaligen Karte zuordnen. Der Import prüft Paarigkeit, Aufgaben, Ziel, Klickfolge und Ergebnis. Die Autorenschaft externer Dateien ist damit nicht beglaubigt. Nur Dateien aus eigener Messung verwenden. Aus Kartenläufen gehen die gemessenen Such- und Ortungszeiten pro Schritt unter einer separaten Umgebungskennung ein. Die Gesamtdauer eines Ablaufs und die Fehler der visuellen Vergleichsgruppe bleiben im Benchmark.

* `report.json` enthält die Verträge, Änderungen, entfernten Ziele, offene Beobachtungen, Suchentwicklung und geprüften Alternativen. `cycle.json` schließt den Lauf mit den Fingerabdrücken von Bericht und Suchergänzung ab. Ein Ordner ohne Abschluss ist kein Fortsetzungspunkt.
* `--events` liest eine Liste der Daten aus `appatlas.refinement.event`. Pflichtfelder sind Bindung, zufällige 64-stellige Hexkennung des Versuchs, Umgebungsdigest und Ereignisart. Zulässig sind beispielsweise `ambiguous`, `wrong_target`, `mismatch`, `uncertain`, `slow`, `miss`, `wrong_hit` und `observed`. Zeiten sind endlich und positiv. Keine Pfade, Nutzertexte oder Screenshotdaten übergeben. Widersprüche unter derselben Versuchskennung brechen den Import ab. Ein normaler Erfolg beseitigt keinen ungewissen Schreibausgang. Nach separater Klärung muss `reconciled` die ursprüngliche Versuchskennung in `resolves` und dieselbe Umgebung nennen.
* `--comparison` akzeptiert auch die Unterordner `trials` aus `robot work`. Der Roboter rekonstruiert zugelassene Karten, Pläne, Ausführungscode und Binärbindung und rechnet die Ergebniszeiten aus den geprüften Stichproben nach. Für eine Empfehlung sind mindestens zwei vollständige Reihen mit unabhängigen Belegen, gleichem Sieger und jeweils mindestens zehn Prozent Vorsprung beim warmen P95 erforderlich. Die Empfehlung gilt nur im geprüften Szenario. Dateikopien mit allen Metadaten oder Rechteerhalt brauchen eigene Nachbedingungen. Finder, stat und wc liefern verschiedene Wert- und Dateiformate. Die Zeiten dürfen angezeigt werden, ein automatischer Austausch wäre fachlich falsch.
* `evolution.json` ist eine reversible lokale Suchergänzung. Die KiraBridge-Entwicklungsversion liest sie aus dem jeweiligen Appcard-Speicher. In dieser Abnahme wird sie nur in temporären Testkatalogen verwendet. Das Ausführen über `exact_find` bleibt getrennt.

## Suchqualität und Nachprüfung

Die Prüfsätze enthalten Plattform, gegebenenfalls App oder Website, eine bewusst formulierte Aufgabe und zulässige Ziel-IDs. Eine leere Zielliste verlangt Enthaltung. Jeder Lernlauf verlangt die bisherigen Beispiele. Zusätzlich werden für jede Desktop-Aktion die verfügbaren Titel innerhalb der exakten Karte und für Websites die hinterlegten Probeaufträge geprüft. Diese Titelmessung belegt Auffindbarkeit mit bekanntem Kartennamen. Freie Formulierungen werden gesondert ausgewiesen.

Bei einem bekannten Fehlgriff darf das System einen passenden Ausdruck aus dem kontrollierten Wortschatz der Zielaktion übernehmen. Jede so geänderte Aktion muss bei mindestens einer beschrifteten Nutzeraufgabe auf Platz eins vorrücken. Beim Vergleich mit Grundindex und vorheriger gültiger Ergänzung werden Rückschritte und neue falsche Antworten auf Negativfälle verworfen. Ein Treffer ändert keine Berechtigung. Neue Karten ohne geeignetes Nutzerbeispiel erhalten Vertrags- und Strukturprüfungen, jedoch keinen behaupteten Gewinn für natürliche Sprache. Fehlende Einträge und unbekannte Objekte müssen gezielt ergänzt werden. Der Roboter lernt mit jedem Aufruf aus den übergebenen Ergebnissen. Er betreibt keinen Hintergrunddienst.

## Frühere Messergebnisse vom 30. Dezember 2026

Der spätere [Bestandsabgleich](CONTRACT-COVERAGE.md) erklärt die 15 offenen Ergebnisse dieses Laufs und weist die heutigen Lücken je Funktion aus. Die folgenden Zahlen gehören weiterhin zum damaligen Stand.

[Einzelergebnisse und Prüfsummen](../evidence/evolution-20261230.json) beziehen sich auf Atlas `70bde508` mit der lokalen Erweiterung und den KiraBridge-Vergleich `b934f009` gegen [5335478b](https://github.com/landjunge/KiraBridge/commit/5335478b5ae3e0bf5206a4c7235c927a22ecbd61). Die öffentliche Sammlung umfasst 1.166 macOS-Aktionen, 23 Windows-Aktionen und 125 Webfunktionen. Alle erhielten Verträge. Von 339 ursprünglich untypisierten Wertergebnissen konnten 324 fachlich abgeleitet werden. 15 blieben ungeklärt. Die vorgeschlagenen Typen beschreiben den fachlichen Wert. Ein neuer Abgleich der tatsächlichen Rückgabedaten steht aus. Insgesamt weisen 1.075 Verträge mindestens eine Lücke aus, darunter 502 Fälle zur genauen Bedeutung von Ausgabedateien.

| Suchaufgaben | Vorher | Neuer Stand |
| --- | ---: | ---: |
| Bekannte positive Fälle auf Platz eins | 134/174 | 174/174 |
| Bekannte Negativfälle ohne Vorschlag | 33/34 | 34/34 |
| Frische positive Fälle auf Platz eins | 17/24 | 17/24 |
| Frische Negativfälle ohne Vorschlag | 6/6 | 6/6 |
| Hinterlegte Web-Probeaufträge auf Platz eins | 253/253 | 253/253 |

Die 208 bekannten Fälle umfassen 121 frühere Regressionstests, 24 frühere Fremdformulierungen, 23 neue Fachbegriffsproben und 40 separat formulierte Aufgaben. Die letzten 40 erzielten vor der Nacharbeit nur 17 von 32 Ersttreffern und sieben von acht Enthaltungen. Anschließend wurden sie zur Entwicklung benutzt. Die eigentliche [Schlussstichprobe](../evidence/search-holdout-20261230.json) umfasst 30 weitere separat formulierte Fälle. Sie blieb von der Optimierung ausgeschlossen. Je acht positive Aufgaben ergaben sechs Ersttreffer auf macOS, vier auf Windows und sieben im Web. Es gab vier fehlende Vorschläge und drei falsche Ersttreffer. Auffällig bleiben die Unterscheidung zwischen aktueller Safari-Adresse und Tab-Suche, Dateikopie gegenüber Ordneranlage und Anzeigenentwürfen gegenüber veröffentlichten Anzeigen. Eine allgemeine Verbesserung für bisher ungesehene Wünsche lässt sich damit nicht belegen.

Im neuen Code allein bewirkte die gemessene Ergänzung zu zehn Zielen einen Anstieg von 162 auf 174 Ersttreffer in den bekannten Fällen. Alle 34 Enthaltungen und 2.608 Titel- beziehungsweise Webproben blieben richtig. Die Tests laufen über den echten lokalen Index. Windows wurde nur als Katalog geprüft. Die größere Sammlung enthält 4.624 künstliche Lastfälle zusätzlich. Für sie wurden keine Belege kopiert.

| Warmer Katalog | Vorher Median / P95 | Neuer Stand Median / P95 |
| --- | ---: | ---: |
| 1.166 Aktionen | 6,55 / 7,97 ms | 5,28 / 6,39 ms |
| 5.790 Aktionen | 10,20 / 13,10 ms | 7,38 / 9,12 ms |

Je 200 Abfragen pro Version und Größe liefen abwechselnd in zwei warmen Prozessen. Die Messung umfasst die lokale Katalogaktualisierung und Suche. Der erste, nacheinander gemessene Vorlauf hatte auf dem belasteten Rechner beim großen Katalog bis zu 66,94 ms P95 erreicht. Danach wurde die erneute Auswertung unveränderter Verzeichnisse optimiert und die Reihenfolge der beiden Versionen abgewechselt. Alle 238 Ranglisten sowie die 253 Webseitenproben blieben nach der Optimierung identisch.

[Die Ablaufmessungen](WORKFLOW-RESULTS.md) lieferten 584 erfolgreiche Kartenortungen einschließlich der vollständigen und der abgebrochenen Webserie. Sie betreffen 22 Desktop-Aktionen und zehn Webfunktionen. 424 davon gehören zur endgültigen Vergleichsserie. Ein erneuter Import ergab dieselben 584 Beobachtungen, null geänderte Ziele und null neue Kartenbelege. Der erste Folgezyklus betraf 65 Einträge einschließlich der ergänzten Suchaufgaben. Von zwei neuen Reihen mit je sechs nativen Prüfwegen und sechs Messungen je Weg erhielt kein Weg eine dauerhafte Präferenz. Der Vorsprung war zu klein oder die Ausgabeformen waren verschieden.

38 gezielte Atlas-Tests bestanden. Nach Ergänzung des Imports zusammengesetzter Messreihen bestanden alle neun Tests zur Lernschleife erneut. In KiraBridge bestanden die Prüfungen zur Suche, der authentifizierten lokalen MCP-Verbindung mit Testidentität, den Abläufen und den bisherigen Karten. Drei Fehler mit verkürzten Testkarten wurden korrigiert und gezielt nachgeprüft. Der letzte Lauf zur Indexaktualisierung umfasste 74 bestandene Tests. Keine Installation oder produktive Aktivierung. Native Windows- und Linux-Prüfungen sowie eine Abnahme über den produktiven ChatGPT-Anschluss stehen aus.

## Rückmeldungen zu einzelnen Änderungen

Eine positive Antwort auf einen Schreibauftrag kann vorliegen, obwohl die App die Änderung beim Nachlesen noch nicht zeigt. In diesem Fall liefert KiraBridge neben dem ursprünglichen Ergebnis `result_confirmed: false`, `automatic_retry: false` und bei bekannter Paketfassung ein separates Objekt `atlas_alert`. Zur Übernahme ausschließlich dieses Objekt und einen technischen Umgebungsdigest verwenden. Der Rest der Antwort kann Pfade und Inhalte enthalten. Der Roboter sammelt keine Aufträge im Hintergrund.

1. Beim ersten Lernlauf den Ausgangsstand mit den gewählten `--cases` sichern.
2. Für den nächsten Lauf `--previous` auf diesen Stand setzen und dieselben Suchfälle mitgeben. `--alerts` liest eine JSON-Liste von Objekten mit `alert` und `environment`. Das Feld `alert` enthält genau das unveränderte Objekt `atlas_alert` mit Format `kb-action-alert/1`, Versuch, Grund und Fingerabdruck aus Paket und Bedienweg. Der Import verlangt genau einen zugehörigen Bedienweg des vorherigen Stands und eine unveränderte Kartenbindung. Ein Versuch zählt auch bei erneutem Import nur einmal.
3. Im Feld `recheck` von `report.json` stehen die betroffene Aktion, die offenen Versuche je Umgebung, bekannte Wege je Versuch, die erforderlichen Nachkontrollen und verfehlte Suchfälle. Die Suchergänzung zeigt den Prüfhinweis bereits im Treffer. Ein ungeklärter Versuch ist kein Anlass, eine Schreibaktion erneut auszulösen.
4. Zum Abgleich den erreichten Zustand separat lesen. `--readbacks` akzeptiert eine JSON-Liste mit genau `binding`, `attempt`, `environment`, `independent` und `checks`. Für den Bezug zu einem früheren Versuch optional `resolves` ergänzen. Bindung aus `recheck` übernehmen, für den Versuch eine neue zufällige 64-stellige Hexkennung bilden und die ursprüngliche Umgebung beibehalten. Die Prüfnamen entsprechen exakt `verification.after` des Vertrags. Nur boolesche Werte verwenden. Ein fehlender Check lässt das Ergebnis offen, ein falscher Wert meldet eine Abweichung. Für `resolves` müssen sämtliche Nachkontrollen unabhängig und positiv sein. Ein anderer Erfolg allein schließt keinen offenen Versuch.

Die Dateien enthalten ausgewählte Aussagen der Prüfenden. Der Import kann deren Herkunft oder Unabhängigkeit nicht beglaubigen. Er prüft die Prüfsummen von Bericht und Ergänzungsindex. Die ursprüngliche Beobachtung bleibt auch nach einer Klärung erhalten. Weder ein Hinweis noch eine Klärung erzeugt einen Ausführungsbeleg oder ändert die Reifestufe.

### Gezielte Suchkorrekturen vom 30. Dezember

[34 einzelne Regressionen](../evidence/search-review-20261230.csv) vergleichen KiraBridge `5335478b` und die Folgeänderung. Beide lesen dieselben Atlas-Pakete aus `dist/macos` und `dist/windows` in einem temporären Speicher. Die Desktop-Abfragen verwenden den Plattformfilter und die angegebene App mit `catalog_only`. Im Web wird der Anbieter im Auftrag genannt. Leere Ergebnisfelder bedeuten keinen Treffer. Erfolg verlangt die erwartete erste Funktions-ID bzw. bei den vier Negativfällen eine leere Trefferliste.

| Auswahl | Vorher | Jetzt |
| --- | ---: | ---: |
| Desktop, erster Treffer | 12/18 | 18/18 |
| Desktop, zu Recht kein Treffer | 3/4 | 4/4 |
| Web, erster Treffer | 7/12 | 12/12 |

Die Auswahl stammt aus den konkreten Fehlerbildern der Bedienversuche und wurde zur Entwicklung benutzt. Sie misst weder die allgemeine Trefferquote noch Laufzeit oder Ausführungserfolg. Die Prüfungen liegen in KiraBridge unter `tests/test_retrieval_intents.py` und `tests/test_website_index.py`. Die früheren Messungen und die damalige Schlussstichprobe bleiben getrennt.

## Lernendes Karten-Navi

Die [KiraBridge-Entwicklungsversion](https://github.com/landjunge/KiraBridge/blob/edd4d0e07e0fd33627904b2eb149c1a43efc0cbc/docs/ATLAS-CARD-SELECTION.md#erfahrung-pro-schritt) führt pro Aufrufer ein privates Register. `robot improve` ergänzt denselben Lernlauf um drei optionale Eingaben. Ohne Export liest Atlas keine Auftragsdaten. Die Arbeitsordner bleiben privat. Die Kartenpakete, freigegebenen Masken und bisherigen Belege bleiben unverändert.

### Vom Versuch zur gezielten Nachprüfung

1. Über `appcard.feedback` mit `mode=export` und dem letzten gesicherten Cursor in `after` die neuen Seiten abrufen. Nur das Ergebnisobjekt mit `records`, `next` und `more` lokal ablegen. Alle Seiten bis `more=false` verarbeiten. Den neuen Cursor erst nach Abschluss des Lernlaufs übernehmen.
2. Je Seite einmal `--experience` ergänzen. Der erste Lauf braucht keine Vorgeschichte. Folgezyklen erhalten `--previous` und alle bisherigen Suchfälle. Doppelte Versuche oder nachgereichte Notizen erhöhen die Versuchszahl nicht. Eine Kollision stoppt den Import. Alte Bindungen und uneindeutige Zuordnungen bleiben unter `navigation.historical` sichtbar.
3. Unter `navigation.active` stehen Schlüssel, Schritt, offene Probleme und die Kennungen für die Nachprüfung. Die technischen Ausgänge und die optionale Einschätzung stehen separat in `navigation.attempts`. Ein gelungener Ausweichweg schließt die fehlerhafte Stelle nicht. `--readbacks` akzeptiert ausschließlich die bekannten Prüffelder des Vertrags. Zum Bestätigen eines Schritts müssen Versuch, Umgebung und Bindung übereinstimmen und alle unabhängigen Nachbedingungen positiv sein. Zur Klärung eines Fehlers erhält die neue Prüfung eine eigene Kennung und nennt die offene Signal-ID in `resolves`.
4. Die Zustände `reported`, `open`, `investigated`, `recheck` und `confirmed` beschreiben den einzelnen Versuch. Eine geklärte Fehlermeldung bleibt als damaliger Fehler erkennbar. Ein neuer Versuch benötigt einen eigenen Beleg. Die Suchergänzung enthält nur bekannte Schrittbezeichnungen in `open_steps` und `segment_review`. Sie verändert weder Berechtigung noch Prüfstufe.

```sh
python3.11 -m appatlas robot improve \
  --cases evidence/search-cases-20261230.json \
  --cases evidence/search-unseen-20261230.json \
  --cases evidence/search-domain-20261230.json \
  --previous out/start --experience private/page.json \
  --readbacks private/checks.json --path-checks private/paths.json \
  --out private/next
```

### Kürzester und schnellster Weg

`--path-checks` liest eine Liste unabhängig geprüfter Abschnitte mit `independent=true`, `scenario` als Fingerabdruck des Vergleichsfalls, `steps` als geordnete Versuchskennungen, `states` als Fingerabdrücke von Start und jedem Zwischen- und Endzustand sowie `elapsed_ms` als unabhängig gemessene Gesamtzeit einschließlich aller Wartezeiten bis zur Kontrolle. Die Kennungen sind 64-stellige Hexwerte. Nur autorisierte Prüfdaten verwenden. Der Import kann die Herkunft eines externen Belegs nicht selbst bezeugen.

Die [Auswertung](../appatlas/navigation.py) prüft Reihenfolge, eindeutige Übergänge und unabhängige Kontrollwerte. Bei einem Fehler in der Mitte bleiben die bestätigten Übergänge davor und danach als getrennte Segmente erhalten. Es gibt keine erfundene direkte Verbindung über die Lücke. Ein Vergleich verlangt dasselbe Szenario, dieselbe Umgebung, Start- und Endzustand, vergleichbare Wirkung und Ergebnisanforderungen, keine offenen Vertragslücken und mindestens zwei getrennte, vollständig erfolgreiche Versuche pro Weg. `fewest` zählt Schritte, `fastest` vergleicht den Median der gemessenen Gesamtdauern. Gleichstände bleiben sichtbar. Die Notizdauer dient als Kontext. Es gibt keine automatische Routenumstellung.

### Fehlende Schablone

Ein `mask_miss` erzeugt einen einzelnen Prüfentwurf in `surface-drafts/` mit Ziel, Schritt, zuletzt bestätigtem Abschnitt und nötigen Kontrollen. Ein reiner Suchfehler erzeugt keine Schablone. Ist ein anderer direkter Desktop-Weg für dieselbe Aktion in der gleichen Umgebung unabhängig bestätigt, verweist der Roboter auf diesen Weg. Ohne geometrische Beobachtung enthält der Entwurf keine Position.

`--surface-sample` liest eine lokale Beobachtung mit `attempt`, `binding`, `subject`, `environment`, geprüftem `direct_available=false` und `view` mit Breite, Höhe, DPR und Zoom. Das [Format mit ausführbaren Tests](../tests/test_navigation.py) nutzt bei Fenstern die beiden Window-Service-Lesungen `before` und `after`, `expected`, `observed` und `anchor`. Die erste Fassung unterstützt eine begrenzte Menge symbolischer Zustände und eindeutig zur Aktion gehörige Anker.

Bei Webseiten müssen Host, Zustand, aktive Funktion und Seitenidentität zum beobachteten Abschnitt passen. `before` und `after` bezeichnen denselben geprüften Fenster-, Tab-, Dokument- und Ansichtsstand. Der Entwurf verlangt einen erfolgreichen Treffertest und freie, vollständig erreichbare Anker. Bei einer ersten Maske ohne vorhandenes Zustandsmodell müssen mindestens zwei der [bekannten öffentlichen Rollen](../appatlas/surface_drafts.py) erkennbar sein. Neue Bedienelemente bleiben geschützt. Eine verschachtelte `kb-surface/1` ist weiterhin ein Entwurf. Die echte Bedienung und unabhängige Wirkungskontrolle stehen gesondert aus.

### Prüfumfang

Die isolierten Tests verwenden künstliche Abläufe und Zeiten, ein vorhandenes öffentliches Kleinanzeigen-Profil, die lokale MCP-Auskunft zu eBay und gespeicherte Fensterbeispiele. Sie enthalten keine Live-Abnahme. Der gepaarte Katalogabgleich mit KiraBridge `edd4d0e0` ergab dieselbe Prüfsumme wie vor dem Navi-Zusatz (`53a4c1fec94cfacf8bf7b862a1e7fbc1f160aa2c531bc12cac28cb474df50a16`). Alle 74 bestehenden positiven Fälle und 25 Enthaltungen blieben korrekt. Die [ältere Einzelprüfung des Atlas](CONTRACT-COVERAGE.md) mit einer anderen KiraBridge-Fassung bleibt getrennt.
