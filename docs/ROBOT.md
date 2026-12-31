# Atlas-Roboter für Erkundung und gezielte Prüfungen

Stand 30.12.2026. Der Roboter setzt den [Kartenstandard](CARD-STANDARD.md) um.
Er nutzt die vorhandenen
App Adapters, KiraBridge-Verträge, Website-Profile, Prüfserien und Paketleser.

Die [Kartenbewertung](CARD-QUALITY.md) beschreibt den Ausgangsstand. Die Anleitungen
zu [Suchindex und Fensterbindung](SEARCH-WINDOWS.md) und zur
[gezielten Nachprüfung](EVOLUTION.md) erläutern die Arbeit mit den Ergebnissen.

Für [Logic Pro](LOGIC-ROBOT.md) erstellt der Roboter zusätzlich Karten für Instrumente, erfasst Regleransichten und plant zusammenhängende Prüfungen auf einer Projektkopie.

## Vorgehen und Grenzen

Für den [Bestandsabgleich](CONTRACT-COVERAGE.md) prüft `python -m appatlas robot coverage` die veröffentlichten Pakete, Suchdateien und Website-Profile. Der Schalter `--paired` vergleicht die Verträge mit den tatsächlich im KiraBridge-Quellstand aufgebauten Indizes. Beide Varianten laufen ohne Gerätebedienung.

Bei mehreren Paketversionen prüft das Archiv die Prüfsumme jeder Datei. Die
Zählung der Aktionen und Wege bezieht sich auf die höchste gültige Version je
Karten-ID. Unter `history` bleiben ältere Versionen mit ihrer Prüfsumme und
Belegzahl sichtbar. Ein späterer Fehlschlag oder ungewisser Ausgang entkräftet
einen älteren Erfolg für denselben Weg in derselben Umgebung auch im Katalog.

`robot link` behält die Suchdatei jeder Paketversion bei und bindet die Maske
nur an die höchste Version je Karten-ID. Bei Webseiten vergleicht der Roboter
dieselbe vollständige Maske wie der Export. Eine Änderung von Version, Zoom,
Pixeldichte oder Abmessungen markiert den Zustand und seine abhängigen Abläufe
zur Nachprüfung. Beim Wechsel von einem Bericht, der nur Elemente verglich,
werden die betroffenen Masken einmalig erneut zur Prüfung vorgemerkt.

**Offene Nachprüfung für Mail.** Beim Abgleich mit den App Adapters am
30.12.2026 passten die zwölf Belege aus `macos.com.apple.mail-1.kbcard` bereits
auf dem Ausgangsstand `308aff9` nicht zum aktuellen Ausführungspfad. Der
Mail-Code wurde nach der Paketerstellung in `b883c7f` geändert. Paket und
Belege bleiben unverändert. Ein Archivtest ohne App Adapters kann diesen
Abgleich nicht leisten und bestätigt keine neue Ausführung.

1. **Inventar erstellen.** Die öffentlichen Beschreibungen einer Funktion und die
   freigegebenen Karten werden getrennt eingelesen. Quellen, nicht untersuchte Bereiche,
   fehlende Zielbindungen und fehlende Ergebnisprüfungen stehen im Bericht. Die Gesamtzahl
   aller möglichen Nutzeraufgaben bleibt unbekannt. Ein Handbuchthema, ein Bedienelement
   und ein Skriptbefehl können dieselbe Aufgabe betreffen.
2. **Lücken bearbeiten.** Der Roboter prüft App-ID, Plattform, alle zugehörigen Pakete,
   exakte Aktionskennung und einzelne Routen. Wortähnlichkeit erzeugt einen Prüfhinweis.
   Für eindeutig beschriebene Leseeigenschaften entstehen typisierte /2-Aktionsentwürfe.
   Die Entwürfe haben weder ausführbare Freigabe noch Beleg. Für die Aktivierung fehlen
   häufig noch eindeutige Objektauflösung, Fehlerfall und unabhängige Erwartung.
3. **Wege vergleichen.** Eine gemeinsame Fähigkeit allein reicht nicht. Wirkung,
   Parameter, Dateiart und Kollisionsregeln müssen passen. Andere Apps sind Alternativen
   für einen neuen Versuch. Die tatsächlich ausführbaren Vergleiche nutzen fest geprüfte
   Szenarien und frische eigene Daten. Der Roboter führt keinen Befehl aus einer
   Handbuchseite, einem Manifest oder einem Suchtreffer aus.
4. **Wirkung prüfen.** Für eine Variante existieren Ziel A, ein unbeteiligtes Objekt B,
   ein unabhängiger Sollwert und ein Negativfall. Ein unklarer Ausgang beendet die Serie.
   Ein weiterer Weg darf erst nach geklärtem Ausgang an einem neuen Testziel beginnen.
   Ein Ergebnis aus der App selbst bleibt als `app_readback` erkennbar.
5. **Änderungen eingrenzen.** Der Vergleich mit einem früheren Bericht berücksichtigt
   Ausführungsdateien, Parameter, Versionen, Adapter, Pläne, Belege und Abhängigkeiten.
   Der Verlauf bleibt erhalten. Ein Standortwechsel wird über das Inventar sichtbar.
   Prüfbelege werden nach dem Host und dem Ausführungspfad bewertet.

## Ein vollständiger Arbeitslauf

```sh
python3.11 -m appatlas robot work --installed --out out/erster-lauf
python3.11 -m appatlas robot work --installed --previous out/erster-lauf --out out/zweiter-lauf
```

Der Befehl liest zunächst das Archiv und alle Website-Profile. Mit `--installed` verwendet
er die lokale Installationssuche der App Adapters. Kopien an verschiedenen Standorten
werden getrennt untersucht. Die Ergebnisse enthalten Funktionslisten je Installation,
Quellen, mögliche Schnittstellen, offene Prüfungen und die Änderungen seit dem letzten
Lauf. Ohne dieses Flag verwendet macOS die bekannten Testanbieter. Auf Windows und
Linux dient die Installationssuche als Voreinstellung. Einzelne Pfade können stattdessen
als Argumente angegeben werden. Die Auswahl der Desktop-Ziele begrenzt das Inventar.
Die unabhängige Vergleichsserie unten gilt für den Rechner.

Im breiten Scan werden für ältere Mac-Apps ohne Anbieter keine Skriptwörterbücher
generiert. Der Bericht weist diese Lücke aus. Ein Einzelscan kann die fehlenden
Wörterbücher nachholen. Dokumentrollen, Dienste, Aktivitäten und MIME-Zuordnungen
sind Hinweise. Ein Eintrag ohne bekannte Funktion bleibt offen. `--cache` erwartet
im Arbeitslauf den Stammordner mit Unterordnern wie `Finder/cache`. Der Arbeitslauf
ist offline. `--finder` ergänzt auf macOS die Lesemessung mit App Adapters.

Der Roboter ordnet lokale Testfälle anhand von App, Wirkung, Parametertypen,
Kollisionsregel und konkreter Ausführung zu. Bei genau einem Ein- und Ausgang
dürfen die Bezeichner abweichen. Er untersucht auch Implementierungen, die im
Archiv fehlen. `work.json` nennt die Zuordnungen in `archive_matches`, neue Wege
in `unregistered`, ausstehende Versuche in `pending` und fehlende Beobachtungen
in `not_observed`. Der Rang gilt für den geprüften Testfall. Insbesondere sind
die Größe als Ganzzahl und als Textdatei verschiedene Aufrufverträge. Ein
Vergleich ersetzt keinen Kartenbeleg. Bei einem Inventarfehler bleibt ein
`incomplete.json` erhalten und der Roboter startet keine Versuche. Als erste
Basis kann auch ein früheres Verzeichnis von `robot compare` dienen.

## Einzelbefehle

Ab dem Repository-Stamm mit Python 3.11. Für die Apple-Schnittstellen ist die Bibliothek
KiraBridge App Adapters erforderlich. Die Beispiele benutzen neue Ausgabeorte.

```sh
python3.11 -m appatlas robot audit --out out/archiv.json
python3.11 -m appatlas robot audit --previous out/archiv.json --out out/aenderungen.json
python3.11 -m appatlas robot scan /System/Applications/Notes.app --out out/notes.json
python3.11 -m appatlas robot scan sites/kleinanzeigen/site.json --out out/website.json
python3.11 -m appatlas robot scan dist/windows/windows.microsoft.windowsnotepad-1.kbcard
python3.11 -m appatlas robot scan AppxManifest.xml --surface testfenster.json
python3.11 -m appatlas robot scan demo.desktop --dbus introspection.xml
python3.11 -m appatlas auto --offline --out out/erhebung
```

* `audit` kontrolliert Prüfsummen, Aktionen, vorhandene Nachweise und Website-Abläufe.
  Die Bindung wird für eine deklarierte Kombination aus Build, Architektur und Sprache
  bewertet. `archive_only` belegt keine Installation. `errors` nennt unlesbare oder
  fehlende Pakete. `open` enthält auch nutzbare Wege mit einem Verbesserungsbedarf.
* `scan` liest lokale Quellen. `--cache` nutzt vorhandene Apple-Handbücher,
  `--fetch` erlaubt deren Abruf. Eigene Ergänzungen mit `--manual` enthalten
  `platform`, `app.id`, `sources` und `functions` wie im Inventar.
  `--bridge` verarbeitet den JSON-Block `results` aus `appcard.find` samt
  `card_id`, `action_id`, `status`, `available` und `parameters`.
  Seiten über `next_offset` vollständig einlesen. Ein fehlender Treffer ist kein
  Negativbeleg. Bei `catalog_only` bleibt die Verfügbarkeit ungeprüft.
* Windows unterstützt Appx-Verträge und EXE-Metadaten, Linux Desktop-Aktionen und
  übergebenes D-Bus-XML. Ein Paketname oder eine Desktop-Datei belegt keinen laufenden
  Prozess. `--surface` verarbeitet gespeicherte Fensterkarten. `survey.window_anchor`
  verlangt App, PID, Prozessstart, Fenster-ID, Fokus, Dialogfreiheit und ein einziges
  aktiviertes Element. Es berechnet dessen Lage aus der aktuellen Fenstergeometrie.
  Es gibt keine automatische Mausaktion.
* Website-Berichte prüfen gespeicherte Zustände, Anker, Regeln, Zugangswege und Proben.
  `unbound_controls` benennt Elemente ohne eindeutige Ankerzuordnung. Sie sind zunächst
  zu sichten. Es wird kein Tab geöffnet. Bei `web check` beschreibt `bestanden` die
  abgefragte Struktur. Simulierte und reine Antwortprüfungen erhöhen die Funktionsstufe
  nicht. Die manuelle Abnahme über `web record` bleibt eine getrennte Aussage.
* `--previous` wählt geänderte Punkte sowie abhängige Lese- und Schreibwege oder
  betroffene Website-Abläufe. `removed` meldet entfallene Punkte. `open` bleibt bei
  unverändertem Befund sichtbar, auch wenn `recheck` leer ist.
* **Geändertes Verhalten von `auto`**. Ohne Provider erfasst der Roboter alle lokal
  gefundenen unterstützten Mac-Apps. `--offline` unterbindet Handbuchabrufe.
  Der bisherige App-Testlauf wird über `auto --provider APP_ID` eingegrenzt.
  Wie `build` kann er im angemeldeten Konto Objekte erzeugen oder Anwendungen öffnen.
  Nur in geeigneten Testprofilen verwenden. `build --only` prüft gezielt Aktionen.
  Eine abweichende Signatur, ein geänderter Vertrag, ein Fehler, eine unvollständige
  Basis oder eine unsichere Bereinigung verhindert die automatische Aktivierung des
  Kandidaten. Bestehende signierte Pakete bleiben aktiv.

## Automatische Versuche

```sh
python3.11 -m appatlas robot compare --out out/serie
python3.11 -m appatlas robot compare --previous out/serie --out out/nachlauf
python3.11 -m appatlas robot compare file.size --finder --out out/groesse
```

| Aufgabe | Geprüfte Implementierungen im Roboter | Unabhängige Kontrolle |
|---|---|---|
| Dateiinhalt kopieren | macOS cp und ditto, Linux cp und cat, Windows Explorer über den vorhandenen .NET-Adapter | SHA-256 der Zielbytes, unveränderte Quelle und Kontrolle |
| ZIP entpacken | macOS ditto und unzip | vollständige erwartete Dateiliste und Inhalt zweier Dateien |
| Bytezahl bestimmen | macOS stat und wc, optional Finder über Apple Events | bekannte Binärdaten bzw. Dateisystemwert und gleichnamige Gegenprobe |

`--finder` nutzt ausschließlich neu angelegte Testdateien im Ausgabebereich.
Für Finder muss dieser im Benutzerbereich erreichbar sein. Windows verwendet die
Explorer-Dateiversion aus App Adapters. Ein einzelner bestandener Weg ergibt keinen
Geschwindigkeitssieger. Die Plattform eines tatsächlichen Laufs steht im Beleg.

Das Standardbudget umfasst 64 Versuche. Pro Weg sind sechs positive Läufe einschließlich
Erstaufruf sowie zwei Gegenproben vorgesehen. `--budget` begrenzt die Zahl vor Beginn
einer Serie. Einträge mit `source=previous` behalten ihren ursprünglichen Zeitpunkt
und Beleg. `spent` zählt nur neue Versuche. Bei einem Abbruch bleiben Startmarken und
fertige Belege im eigenen Ordner. Ein unklarer oder unvollständiger Lauf kann nicht
als abgeschlossene Vergleichsbasis dienen.

Der Roboter sortiert qualifizierte Wege nach warmem p95 inklusive Kontrolle und dann
nach Median. Bei fünf warmen Werten ist p95 das Maximum. `metrics` enthält die
Runner-Messung, `checked` umfasst auch die Rückprüfung. Beide gelten für den lokalen
Testbestand. KiraBridge-Taskdauer und die ChatGPT-Antwortzeit erfordern eigene Messungen.
Ein Vergleich mit früheren Durchläufen ist an `sources` erkennbar.

Die Ergebnisse liegen in `comparison.json`, Einzelplänen, Kandidaten, Belegen und
lokalen `.kbcard`-Paketen für bestandene Prüfungen. Sie sind weder signiert noch
installiert. Weder `dist` noch das aktive KiraBridge-Verzeichnis werden beschrieben.
Neue Szenarien benötigen einen geprüften Runner, eine präzise erlaubte Argumentfolge,
einen eigenen Datenbestand und eine unabhängige Prüfmethode. Die normalen Karten
bleiben im bestehenden Format `kb-appcard/2`.

## Nachweise

Die [Messzusammenfassung](../evidence/robot-20261230.json) trennt Archiv, native
Versuche und die beiden KiraBridge-Beobachtungen. Die Regressionstests laufen mit
`python3.11 -m unittest discover -s tests -v`. Ein Durchlauf mit App Adapters prüft
zusätzlich die Apple-Ausführungspfade. Ein abweichender Pfad muss getrennt untersucht
werden. Ein allgemeines Übertragen alter Belege ist dafür keine Lösung.
