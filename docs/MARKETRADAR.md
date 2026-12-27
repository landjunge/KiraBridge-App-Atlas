# MarketRadar im Website-Atlas

Stand 27. Dezember 2026 · isolierter Python-3.11-Quellstand · Deutschland, EUR

## Einstieg

Aus dem Atlas-Verzeichnis starten. Die Ausgabe nennt eine zufällige lokale Adresse. Strg+C beendet den Prozess.

```sh
python3 -m appatlas.marketradar --apple
```

**Markt** zeigt erfasste Angebote und den Preisverlauf. **Geräte** findet auch Modelle ohne Preis. Beispielsweise öffnet die Suche nach A3287 die [iPhone-16-Karte](marketradar/apple.png). **Beobachtung** zeigt lokale Änderungen und Preisgrenzen. **Quellen** zeigt den Kartenvertrag und den Importstand. Öffnen einer Suche und Empfang strukturierter Ergebnisse sind getrennte Schritte. Die Übersicht markiert die Live-Ergebnisübergabe als nicht angebunden. Ein Suchentwurf zählt nie als Treffer.

Für dauerhafte Beobachtungen eine private Datenbank anlegen und später dieselbe Datei öffnen. Der erneute Start mit Seed ist idempotent. Nur vom eigenen Benutzer beschreibbare Verzeichnisse verwenden.

```sh
umask 077
mkdir -p "$HOME/.local/share/marketradar"
db="$HOME/.local/share/marketradar/markt.sqlite"
python3 -m appatlas.marketradar --db "$db" --seed-apple --request '{"action":"devices","q":"A3287"}'
python3 -m appatlas.marketradar --db "$db"
```

Die Option `--apple` verwendet dieselben öffentlichen Daten im Arbeitsspeicher. `--demo` lädt ausschließlich erfundene Testszenarien in eine separate flüchtige Datenbank. Die [Testauktion](marketradar/demo.png) demonstriert Reparatur und Gebotsberechnung. Keine Verkaufsbelege aus der Demo fließen in den Apple-Bestand ein.

## Inhalt und Grenzen

[Geräte](../appatlas/marketradar/data/apple.jsonl) · [Preisbeobachtungen](../appatlas/marketradar/data/offers.jsonl) · [Abdeckung und SHA-256](marketradar/coverage.json)

| Daten | Umfang | Einordnung |
|---|---:|---|
| Modellvarianten | 425 | 133 MacBooks, 118 weitere Macs, 67 iPhones, 107 iPads. Eine Kennung kann mehrere regionale Nummern haben. |
| Kennungen, Modellnummern, Jahr, Architektur und OS-Stand | 425 | Jahr der ersten erfassten Auslieferung. Letzter zugeordneter Release, keine Supportgarantie. |
| Chip / RAM / Speicher | 240 / 117 / 217 | Besonders ältere Macs haben Lücken. Separate Optionen sind kein Beleg für jede Kombination. |
| Platinen | 84 | GPU-Kerne, RAM und SSD aus fünf Ersatzteillisten. Servicevarianten sind keine Aussage zur Verfügbarkeit im Handel. |
| Akku | 65 | Kapazitätsangaben je Modell, weitere 118 Geräte mit Netzbetrieb. Tatsächlicher Verschleiß offen. |
| CPU-Leistung | 26 | Single- und Multi-Core je Modell mit Quellenlink. Kein Einzelgerätetest. |
| Reparaturkarten | 8 | Vier MacBook Air, iMac M4 mit zwei Anschlüssen, iPhone 16 und zwei iPad Air M3 11-Zoll-Varianten. |
| Preise | 14 Beobachtungen für 13 Angebote | 11 Apple, ein Refurbed-Angebot zweimal und ein Back-Market-Angebot. Alle Händler, generalüberholt, keine belegten Verkäufe. |

Die Erfassung ist eine datierte Stichprobe. Links können auf andere Varianten wechseln, veralten oder verschwinden. Uhrzeiten bezeichnen die Erfassungsfenster der öffentlich abrufbaren Seitenstände, keine Transaktionszeit oder garantierte Live-Verfügbarkeit. [Apple iPhone](https://www.apple.com/de/shop/refurbished/iphone) und [Apple iPad](https://www.apple.com/de/shop/refurbished/ipad) liefern Listenpreise, die Einzelartikel sind über Produktcodes verlinkt. Apple-Standardversand nach [Versandbedingungen](https://www.apple.com/de/shop/help/shipping_delivery). [Refurbed 12998489](https://www.refurbed.de/p/apple-macbook-air-m1-2020/12939b/?offer=12998489) zeigte für DE, sehr gut, 8/256 GB, sieben GPU-Kerne 554,99 und 548,99 Euro. Die Abweichung kann auch durch unterschiedliche Seitenstände entstehen. [Back Market](https://www.backmarket.de/de-de/p/macbook-air-m1-series) ist eine variable Auswahlseite. 488 Euro für die beobachtete DE-Variante „Gut“ und mindestens 49 Cent Gebühr. Der unbekannte Endpreis bleibt aus Summen, Grenzalarmen und Leistungsvergleichen ausgeschlossen.

## Herkunft und Pflege

- [AppleDB](https://github.com/littlebyteorg/appledb) mit [MIT-Lizenz](../appatlas/marketradar/data/AppleDB-LICENSE.txt). [Gerätedaten](https://api.appledb.dev/device/main.json) SHA-256 `80a8a101b54d46346bb35be711dce6363f46cf32554ca5bdc29752a58a28748f`. [OS-Daten](https://api.appledb.dev/ios/main.json) SHA-256 `45e2bff636a6f9f4bcb67ffe915c2cacece7278b5bf9b7b745b0860da589047f`. Zuordnung über deviceMap und Geräteschlüssel, jüngstes veröffentlichtes Datum bis zum Stichtag, bei Gleichstand höhere Version. Beta und RC ausgeschlossen. Katalogschlüssel können Bauform-Zusätze enthalten. Hardwarekennungen stehen in identifiers.
- [Apple iPhone](https://support.apple.com/de-de/108044) und [Apple iPad](https://support.apple.com/de-de/108043) über A-Nummern. Getrennte Speichergruppen bei iPad8 und iPad13 berücksichtigt. 1 TB wird im Variantenindex als 1024 GB geführt. Individuelle technische Datenblätter, EU-Angaben, ergänzende 9to5Mac-Tabellen und Apple-Teilelisten stehen am Datensatz. Informationen zur Reparatur stammen z. B. aus [Apple](https://support.apple.com/de-de/120648) und [iFixit](https://www.ifixit.com/Guide/MacBook%2BAir%2B13-Inch%2BLate%2B2020%2BBattery%2BReplacement/142559). Drei Zeitspannen sind Schätzungen zum Akkuwechsel. Prüfhinweise sind keine Ausfallstatistik. Historische Kit- und Servicepreise ersetzen kein konkretes Teileangebot.
- [Geekbench Browser](https://browser.geekbench.com/ios_devices/iphone-16) liefert Modellmittel derselben Seitenreihe. Die abgerufenen Seiten nennen teils Geekbench 6 bei der Datenherkunft und 7 bei der Kalibrierung. Die Anzeige dient der Orientierung innerhalb dieser Momentaufnahme. Keine gesicherte Versionsgleichheit mit anderen Messreihen. Multi-Core-Punkte mal 100 geteilt durch den Gesamtpreis in Euro bewerten allein die CPU. Die API weist gemischte Reihen zurück.
- Für Korrekturen die nächste vollständige Revision mit Quellen und Datum ergänzen. Ein Import mit gleicher Revision und abweichendem Inhalt scheitert. Hersteller und Modell bilden den Schlüssel, weitere Smartphone-Marken benötigen keine eigene Tabelle. Der Angebotsdatensatz verwendet specs.brand und specs.model entsprechend dem Katalog. Für Mobilgeräte gehören category und variant dazu. Sämtliche Konfigurationsfelder beeinflussen den Preisvergleich.

## Datenaufnahme und API

```sh
python3 -m appatlas.marketradar --db "$db" --request '{"action":"card"}'
python3 -m appatlas.marketradar --db "$db" --request '{"action":"search","q":"MacBook Air M1","sort":"price"}'
python3 -m appatlas.marketradar --db "$db" --request '{"action":"detail","id":1}'
python3 -m appatlas.marketradar --db "$db" --request '{"action":"compare","ids":[1,2]}'
```

Die CLI und POST /api verwenden dieselbe [Servicefunktion](../appatlas/marketradar/service.py). Die Aktion card beschreibt Parameter und Einheiten. Zeitangaben sind Unix-Sekunden, Geldwerte ganzzahlige Cent. Pro Preisereignis gelten Quelle, Inserat und Erfassungszeit als eindeutiger Schlüssel. Gleiche URLs mit widersprüchlicher Identität werden abgewiesen. Nur explizit verknüpfte Inserate teilen sich über same_item eine Auswertung. Der unveränderliche Verlauf bleibt auch nach einer Schließung erhalten. Die Standardansicht berücksichtigt 30 Tage.

```sh
python3 -m appatlas.marketradar --db "$db" --devices modelle.jsonl
python3 -m appatlas.marketradar --db "$db" --knowledge wissen.jsonl
python3 -m appatlas.marketradar --db "$db" --import-jsonl delta.jsonl --source ebay --cursor v1
python3 -m appatlas.marketradar --db "$db" --import-jsonl folge.jsonl --source ebay --expected v1 --cursor v2
```

Nur geprüfte, erlaubte Zulieferungen importieren. Ein Delta wird zusammen mit dem Quellenstand transaktional übernommen. Radar.refresh akzeptiert eine autorisierte Leserfunktion höchstens einmal täglich je Quelle, auch nach einer Sperre. Keine Hintergrundabfragen. Ein späterer KiraBridge-Adapter liefert state=authorized, source, cursor und rows im Importformat. Zugangssperren, fehlende Rechte und bloße Suchseiten liefern keine Angebote. Für eine belastbare Bewertung müssen Kamera, Funktionen und Versand durch die Quelle belegt sein, wenn der Suchauftrag dies verlangt. Die reale KiraBridge-Trefferrückgabe ist noch nicht abgenommen. Die im Quellcode vorhandene strukturierte Karte `angebote.suchen` liefert für LapStore mit `marktradar=ja` die Importzeilen. MarketRadar kann die unveränderte Antwort jetzt offline prüfen und auswerten. Kopiere ausschließlich die freigegebene JSON-Antwort (das Objekt mit `angebote`, `quellen`, `anzahl`) in eine lokale Datei. Mit einer einzelnen Zeile in identisch aufgebauter Antwort ist dieselbe Bewertung möglich. Für KiraBridge ist die Karte erst nach der echten Live-Abnahme als verbunden zu melden.

```bash
# Nur Bewertung, keine Preisbeobachtung eintragen:
python3 -m appatlas.marketradar --db "$db" --evaluate-bridge antwort.json
# Expliziter lokaler Import der bereits freigegebenen Antwort:
python3 -m appatlas.marketradar --db "$db" --import-bridge antwort.json
```

Der Import übernimmt nur belegte LapStore-Händlerangebote als `offer`, niemals als Verkauf, und trägt jede akzeptierte Beobachtung mit ihrer Erfassungszeit über `Radar.ingest` transaktional ein. Wiederholte gleiche Beobachtungen werden nicht doppelt gezählt. Nicht gelesene Quellen, nicht importierbare Angaben, Suchentwürfe und als ausverkauft gemeldete Angebote ergeben keine falschen Treffer. Bei unbekannter Lieferbarkeit bleibt diese ausdrücklich offen. Die Modellzuordnung verwendet eindeutig belegte Apple-Katalogdaten, einschließlich des LapStore-Namens „iPhone SE 2020 Gen 2“. Notebook-Daten mit fehlendem Baujahr oder Ausstattung bleiben offen. Kamera, Akkuzustand und Grundfunktionen sind auf der Seite nicht einzeln bestätigt, selbst wenn der Preis die Suche erfüllt. Die Bewertung zeigt diese offenen Punkte und darf keinen vollständigen Suchtreffer behaupten; ein belastbarer Marktwert erfordert mindestens drei passende belegte Verkäufe. Ohne ausdrücklich eingerichteten privaten Kanal wird keine neue externe Berechtigung erteilt, keine Quelle nachgeladen und kein automatischer Import oder Serverwechsel gestartet.

#### Privater automatischer KiraBridge-Kanal

Im Quellstand ist ein optionaler Maschinenweg auf `127.0.0.1` hinzugefügt. Er ist standardmäßig abgeschaltet. Für eine eigene dauerhafte Benutzer-Datenbank startet der Eigentümer den Dienst mit einem geschützten zufällig erzeugten 64-stelligen Hex-Schlüssel (Dateimodus 0600, keine Freigabe an andere Benutzer) und festem Port:

```bash
python3 -m appatlas.marketradar --db "$db" --port 48329 --bridge-token-file "$HOME/.local/share/marketradar/bridge.token"
```

Der KiraBridge-Browserdienst erhält denselben Schlüssel als lokale geschützte `marketradar.token` und die ausdrücklich gewählte Principal-Zuordnung in `marketradar.json`. Nur der eingetragene authentifizierte Principal darf bei `angebote.suchen` den Kanal nutzen. POST `/bridge/v1/offers` akzeptiert ausschließlich signierte, kurzlebige Anfragen mit eindeutiger Nonce und begrenztem JSON-Inhalt; Antwort und Importstatus werden mit demselben Schlüssel an den Aufruf gebunden. Der Schlüssel selbst wird nicht übertragen. Die bestehende Browser-API bleibt unverändert Origin-gebunden und erteilt keine Importrechte. Keine öffentliche Bindung, kein fremder Datenbestand, keine zusätzliche Shop-Abfrage. Die Schritte müssen erst im konkreten privaten Mac-/Debian-Aufbau live abgenommen werden.

Für die spätere Suchwebsite bleibt der Datenbestand im internen Dienst. Die UI erhält ausschließlich freigegebene Projektionen über dieselbe API. Die isolierte Version bindet an Loopback, prüft Host und Origin und hat keine öffentliche Anmeldung. Vor einem Debian-Betrieb sind Family-Identität, serverseitig getrennte Benutzerbereiche für Beobachtung und Entwürfe, Leserechte, begrenzte Abfragen und getrennte Importrechte erforderlich. Keine Datenbankdatei ins Webverzeichnis legen. Kein Serverwechsel oder produktiver Zugriff in diesem Stand.

## Berechnung

Angebot, geschlossen, gemeldeter Verkauf und belegter Verkauf werden getrennt geführt. Nur sold mit einer eindeutigen Belegreferenz geht in den Verkaufsmedian ein. Die Belegprüfung selbst ist Aufgabe der autorisierten Datenquelle. Privat und Händler sowie Zustände und exakte Konfigurationen bleiben getrennt. Monatsauswertungen zählen ein Objekt pro Segment und Monat einmal. Saisonwerte benötigen mehrere Jahre, die Schätzung für den laufenden Monat sechs aufeinanderfolgende vollständige Monate mit mindestens fünf Verkäufen je Monat und hinreichend stabilen Änderungen.

Defekte werden gegen gebrauchte funktionsfähige Vergleichsgeräte bewertet. Nur kompatible verfügbare, höchstens 30 Tage alte Teile mit Teilenummer, Werkzeug, Leitfaden und Risikoreserve zählen. Die volle Mindestmenge einschließlich Einfuhr, Gebühren und Versand belastet den Einzelkauf. Die anteiligen Stückkosten stehen separat. Arbeit, Werkzeug und weitere Risiken kommen hinzu. Fehlende Belege sperren die Kalkulation. Die Wissenskarte trennt Fakten, Prüfungen und Schätzungen.

Das Höchstgebot ist der kleinste Betrag aus Verkaufsmedian abzüglich Nebenkosten, Risikopuffer und Zielvorteil, Gesamtlimit abzüglich Nebenkosten und Puffer sowie der Vertragsgrenze. Mindestens drei belegte Vergleichsverkäufe innerhalb von 90 Tagen, begrenzte Streuung und eine aktuelle laufende eBay-Auktion sind nötig. Die Vorschau verlangt eine explizite Betragsbestätigung. Keine automatische Abgabe oder Nachricht.

Öffentliche Hinweise wie Konto unter 30 Tagen, weniger als fünf Bewertungen, Preis unter halbem Median und explizit gemeldete Widersprüche werden einzeln angezeigt und lassen sich über den gemeinsamen Warnfilter finden. Fehlende Angaben bleiben unbekannt. Die Hinweise verändern den Preisvorteil nicht und begründen kein Betrugsurteil.

## Prüfung und Messung

```sh
python3 -m unittest discover -s tests -v
node tests/marketradar_ui.mjs
APPLE=1 node tests/marketradar_ui.mjs
python3 -m appatlas.marketradar.benchmark
python3 -m appatlas.marketradar.benchmark --count 1000000
```

Chromium benötigt vorhandenes Playwright. Beide Durchläufe blockieren externe Browseranfragen. [100.000](marketradar/benchmark.json) und [1 Million](marketradar/million.json) verwenden temporäre SQLite-Dateien, 1.000 Konfigurationen, 10.000 synthetische Verkaufsereignisse und 100 nachgelagerte Aktualisierungen. Pro Abfrage ein Aufwärmlauf und 30 Messungen für die erste Seite einschließlich Python-Aufbereitung. Keine Netzlatenz, keine Mehrbenutzerlast. Die große Messung entstand vor Ergänzung des optionalen Warnfilters. Maximaler residenter Prozessspeicher laut macOS time -l 110.006.272 Byte. Die Datenbankgröße gilt nach WAL-Checkpoint. Während des Imports ist zusätzlicher Platz für das Journal erforderlich.

#### Gemeinsamer Offline-Abnahmetest

Mit dem jeweils geprüften KiraBridge-Quellstand und seinen vorhandenen Test-Abhängigkeiten:

```bash
KB=/pfad/zum/KiraBridge-Checkout
PYTHONPATH="$KB/src:$KB/tests:.:tests" "$KB/.venv/bin/python" scripts/check_marketradar_kirabridge.py
```

Der Test nutzt den echten authentifizierten MCP-Aufruf `action_request` → `browser.card` → `angebote.suchen`, synthetische Shopseiten, einen Loopback-Dienst und eine temporäre SQLite-Datei. Drei reine Test-Verkäufe demonstrieren die Bewertung; ein Angebot wird importiert, eines mit offenen Versandkosten ausdrücklich abgewiesen. Wiederholung, falscher Principal, Opt-out und Dienst-Ausfall werden überprüft. Kein externer Marktplatzabruf, keine produktive Datenbank.
