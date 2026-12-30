> Historischer technischer README-Stand vor der zweisprachigen Neuordnung. Die aktuellen Einstiegsschritte und Abhängigkeiten stehen in [README.de.md](README.de.md) und [pyproject.toml](pyproject.toml). Historische Prüfungen werden nicht als neue Abnahmen ausgegeben.

# KiraBridge App Atlas – Architekturentscheidung 23.12.2026

Eigenständiges Werkzeug und eigenes Repository mit öffentlich zugänglichem Quellcode, unabhängig von KiraBridge. Der alte Bot-Entwicklungszweig wird nicht in KiraBridge gemergt. KiraBridge konsumiert nur die geprüften, importierbaren Kartenpakete und eine stabile Importschnittstelle.

- Gemeinsamer plattformneutraler Kern; native Runner/Adapter für macOS, Windows und Linux. Drei logisch getrennte Online-Kataloge mit je passenden App-Paketen, kein riesiger Komplettdownload. Die installierte Plattform bestimmt den verfügbaren Katalog; Karten zusätzlich nach App-Version, Architektur, Sprache, Fenstertyp/Layout kompatibel auswählen.
- App-Paket: Name, Icon, Version/Kompatibilität, deklarative Aktionen und alternative Bedienwege, mehrere dynamische Layer für Hauptfenster, Dialoge, Editor/Plugin/Mixer, Ergebnisbelege, Herkunft, Prüfstatus. Nach Import lokal/offline nutzbar. Neue Karten unabhängig von KiraBridge-Releases. Werkzeuge → App-Karten: Meine Karten, Community, Prüfstatus/Updates.
- Atlas entdeckt, entwickelt und testet automatisch möglichst viele geeignete Bedienwege, vergleicht Zuverlässigkeit, Tempo, Einfachheit und Ressourcenverbrauch in mehreren Apps und im Dauerbetrieb; keine starre Rangfolge. Direkte APIs/CLI/App Intents, AppleScript/JXA, Kurzbefehle und selbst angelegte Hotkeys, AX/UIA/AT-SPI, MIDI/Control Surface bei Logic; visuelle dynamische transparente Fenster-Layer zunächst letzter Rückfallweg, bevorzugt wenn Tests ihn als besten Weg belegen. „Vormachen und lernen“ ergänzend. Keine weitere KI als Voraussetzung im regulären Betrieb.
- Unabhängige Ergebnisprüfung: exakte Objekt-/Fensteridentität, Testdaten, erwarteter realer Sollzustand, Negativproben, Wiederanlauf/Versionen/Layoutwechsel, Latenz und Ressourcen. Karten nur mit belegter Abnahme freigeben, offene/simulierte Fälle klar ausweisen.
- Nutzer können lokale/private Karten und eigene Bibliotheken bereitstellen; gemeinsamer Katalog mit unabhängiger Prüfung, Versionierung, Herkunft, Integrität, Sperrung/Entzug und Rückweg. Deklarative Karten; Import gewährt keine zusätzlichen Rechte.
- Erst vorhandene Arbeiten weiterverwenden. Ziel ist automatische Entdeckung/Prüfung und verlässlicher Kartenaustausch, nicht ein zweites KiraBridge. Reale Testdaten in eigens dafür angelegten Testordnern, Notizen und Projekten; persönliche Inhalte nicht verändern. Logic ist ein weiterer Pilot neben Finder, Notizen, Kalender und später Explorer/Notepad.

## Übernommener Stand
Die ursprünglichen, unveränderten Bot-Dateien aus KiraBridge-Zweig local/apple-cards-2c58 (50dd6891f1c9105589cb60ff6e5439f9a6f60abd, 12b7948c86947f57341821923f89f26eef660a77) liegen unter scripts/apple_pilot. Die gesonderten L06-Quellprototypen und Prüfberichte liegen unter prototypes/. Historische Pfade in Berichten bleiben bewusst unverändert; dies ist eine Migration, keine erneute native Abnahme. 3/3 synthetische Apple-Fälle, 14/14 Modell-Stopptests, Finder 9 Modellfälle, Notizen 22 Modellfälle, JXA appfreie Probe und AX-Wächter kompiliert; keine vollständige native Abnahme bislang. Windows-VMs nicht gestartet. Originale bleiben unangetastet.

ThreadDesk: KiraBridge App-Landkarten – Apple-Apps zuerst, #1–24. Siehe docs/RESEARCH.md für die zuletzt abgestimmten Ansätze. 

 
## Zweistufige Abnahme
App Atlas weist den realen Bedienweg nativ am Zielgerät nach. Die vollständige Freigabe erfordert zusätzlich den Import in die tatsächlich installierte KiraBridge und den erfolgreichen Aufruf derselben Funktion über deren für Kira verfügbaren Werkzeuge mit unabhängiger Ergebnisprüfung. Der Bot bleibt eigenständig; die Import- und Ausführungsschnittstelle gehört zu KiraBridge. Die historischen KiraBridge-Katalog- und View-Quellbelege des Referenzcommits liegen als eingefrorene Testreferenzen im Pilotordner, nicht als Laufzeitabhängigkeit.

## Recherche vor Bedienkartierung
Vor jeder neuen App zunächst die zum installierten App-/OS-Stand passende Herstellerdokumentation, Handbücher, Funktions-/Befehlsreferenzen, integrierte Hilfe sowie öffentlich dokumentierte Schnittstellen auswerten. Ein möglichst vollständiges, versioniertes Funktionsinventar mit Quellen und Abdeckung erstellen. Für jede Funktion anschließend automatisch geeignete Bedienwege entdecken, vergleichen und unabhängig am realen Ergebnis prüfen; nicht nur zufällig entdeckte Buttons kartieren. Fehlende, nicht erreichbare und noch nicht bestätigte Funktionen explizit kennzeichnen, Änderungen bei App-Updates gezielt nachprüfen.

## Benutzung

Python ab 3.11; `ssh-keygen` für Katalogsignaturen. Paketformat, Bibliothek und Katalog brauchen keine Zusatzpakete. Apple Events (bauen und ausführen) laufen über die gemeinsame Bibliothek [KiraBridge App Adapters](https://github.com/landjunge/KiraBridge-App-Adapters), die KiraBridge ebenfalls verwenden soll. Atlas pinnt deren Release v0.5.0 (`d251c6e`):

```sh
uv venv -p 3.11 build/venv && uv pip install -p build/venv/bin/python -e ".[apple]"
alias python3="$PWD/build/venv/bin/python"
```

## Fertige Karten

`dist/macos/` enthält 163 Pakete mit `SHA256SUMS` und dem Suchindex in `search/`. Die unsignierten Belege gelten für den jeweiligen App-Build, die Architektur, Sprache und den konkreten Adaptercode. Sie ersetzen die Abnahme über KiraBridge nicht.

Beim Schreiben einer einzelnen HTML-Überschrift in Notizen erkennt die Rückleseprüfung auch die von der App erzeugte Darstellung in fetter 24-Pixel-Schrift. Zusätzliche Absätze und geänderter Text bleiben unbestätigt.

Die Karten für Notizen nach Namen (`macos.com.apple.notes.text`, Version 4, 18 Aktionen) und Safari-Tabs (`macos.com.apple.safari.tabs`, 7 Aktionen) ergänzen die bisherigen Apple-Events-Karten. Für jede Aktion liegen fünf native Durchläufe vor. Logic Live v8 enthält 48 Aktionen mit je einem nativen Durchlauf. Weitere 15 [Apple-Apps ohne Bildschirmfokus](docs/HEADLESS-APPS.md) liefern 41 Funktionen. Die übrigen Entwürfe sind keine installierbaren Pakete.

Die Textkarte v4 erfordert KiraBridge ab 0.8.0rc110 und den passenden Atlas-Adapter. Sie erstellt Ordner im Standardaccount, listet deren Inhalt sowie Accounts und Anhangnamen auf und benennt eigene Ordner per ID um. Löschen erfordert einen leeren, ungeteilten Ordner auf oberster Ebene, seine ID und den exakten Namen. Der Standardordner ist geschützt. Anhänge werden anhand ihrer ID gezählt. Gleichnamige Dateien mit verschiedenen IDs bleiben getrennt. Für gezielte Folgeabfragen gibt die Karte bei einer Suche oder beim Lesen eine Ordner und Notiz verbindende Referenz `ref` aus. Diese passt als `object` zur Apple-Events-Karte. Nach einem Verschieben gilt die neu ausgegebene Referenz. Der native Prüflauf ist von der Abnahme über ChatGPT getrennt.

Mit `python3 -m appatlas gaps /System/Applications/Notes.app --dist dist/macos --cache /tmp/atlas-guide` vergleicht der Robot Herstellerhandbuch, App Intents, Skriptwörterbuch und deklarierte Erweiterungen für Audio Units, Xcode, Fotos und Safari mit vorhandenen Aktionen. `--offline` verwendet nur vorhandene Quellen. Ähnliche Bezeichnungen sind Prüfkandidaten. Eine identische ID allein belegt keine erfolgreiche Bedienung. Das Lesen der AUv3-Metadaten startet keinen Audio-Host. Die tatsächliche Verarbeitung von Audio und MIDI muss separat geprüft werden. Ein deklarierter Xcode-Befehl kann im Editor deaktiviert sein. Atlas zählt ihn bis zum Nachweis im Host als offen.

Die Karte für A2M Audio to MIDI 1.1.0 nutzt eine eigene AUv3-Instanz ohne Mikrofon, Wiedergabe oder MIDI-Gerät. Für `midi.events` braucht sie die Swift-Werkzeuge, eine Mono- oder Stereo-WAV-Datei mit 48 kHz bis 30 Sekunden und einen freien Zielpfad. Die Ausgangswerte sind `gate=-62` dB, `gain=0` dB und `velocity=50`. Die Textdatei enthält pro Ereignis den Beginn des 512-Frame-Blocks, on/off, Notennummer und Anschlagstärke. Bei Stille bleibt nur die Kopfzeile. Zum Prüfen erzeugt `python3 scripts/headless_apps/a2m.py` fünf einzelne Testtöne und eine defekte Datei im Prüfplan.

Die Karte für Ableton Live 12 Suite liest Spur- und Szenenzahlen sowie das manuelle Grundtempo aus einer ALS-Datei. Sie kann eine neue Kopie mit geändertem Grundtempo schreiben. Die Tempoautomation wird dabei erhalten und kann das hörbare Tempo bestimmen. Das Werkzeug prüft die Dateistruktur offline. Vor dem produktiven Einsatz die Kopie in Live öffnen und prüfen. [Handbuch zu Live-Sets](https://www.ableton.com/en/live-manual/12/managing-files-and-sets/).

Die Karte für Agent Authority 0.1.0 (Build 5) erstellt mit der installierten Engine Berichte über lokale JSON-Beobachtungen und JSONL-Workflow-Ereignisse. Quellordner, Quellenkennung und Ausgabeformat sind Pflicht. Bei Workflows kommt das Quellprogramm hinzu. Der Bericht ist eine Beobachtung und bestätigt keine Identität oder Rechte. Es gibt keinen automatischen Zugriff auf einen ThreadDesk-Speicher.

Die Karte für [ALCOM](https://vrc-get.anatawa12.com/alcom/) schreibt die Unity-Version und die Paketliste eines ausgewählten Projekts in eine neue JSON-Datei. Geprüft mit vrc-get 1.9.2 unter `/usr/local/Cellar/vrc-get/1.9.2/bin/vrc-get`. Die Abfrage benötigt weder Unity noch einen Abruf der Paketquellen.

Waves CODEX V15 liefert Beschriftung, Minimum, Maximum, Auflösung und Skalentyp für eine einzelne Parameter-ID wie PARAM_OSC1_OCT aus einer Textdatei. Die Abfrage liest die installierte ParamXML und erzeugt eine neue Berichtdatei ohne Audioausgabe.

Waves CR8 Sampler V15 liefert Beschriftung, Minimum, Maximum, Auflösung und Skalentyp für eine einzelne Parameter-ID wie PARAM_OUT_GAIN aus einer Textdatei. Die Abfrage liest die installierte ParamXML und erzeugt eine neue Berichtsdatei ohne Audioausgabe.

CrossOver 25.0.1 kann mit dem geprüften cabextract der Installation unter ~/Applications einzelne CAB-Dateien bis 16 MiB auflisten. Die Karte schreibt einen neuen Textbericht ohne Entpacken oder Start einer Windows-Umgebung.

CueMix FX 1.7 liest für eine Zeile wie /reverb time den Typ und den internen Pfad aus dem installierten TouchOSC-Layout. Platzhalter im Pfad bleiben erhalten. Die Karte sendet keine OSC-Nachrichten.

Cursor 3.17.14 sucht mit dem mitgelieferten ripgrep in einer einzelnen Textdatei nach TODO und FIXME oder Git-Konfliktmarkern. Treffer stehen mit Zeilennummern in einer neuen Datei. Ohne Treffer wird keine Datei angelegt.

DaVinci Resolve 19.0.2 erhält eine lokale Strukturprüfung für .cube-Dateien bis 32 MiB. Sie prüft Größen, Eingabebereiche, endliche RGB-Werte und Zeilenzahlen bei 1D- und 3D-Tabellen mit optionalem 1D-Shaper. Das Projekt bleibt geschlossen.

Das Festplattendienstprogramm erhält über hdiutil eine lokale Abfrage für unverschlüsselte einzelne UDIF-Dateien mit der Endung .dmg bis 128 MiB. Der Bericht enthält Format, Sektorzahl und logische Größe. Das Image wird nicht eingebunden.

djay Pro 5.1.6 sucht in den mitgelieferten MIDI-Profilen nach einem Modellnamen aus einer Textdatei. Pro Treffer nennt der Bericht die Anzahl der Einträge in controls und outputs. Die Suche prüft keine angeschlossene Hardware.

Waves Electric Grand 80 erhält eine lokale Abfrage für Parameter-ID, Beschriftung, Grenzen, Auflösung und Skalentyp ohne Audioausgabe.

Waves Electric200 erhält eine lokale Abfrage für Parameter-ID, Beschriftung, Grenzen, Auflösung und Skalentyp ohne Audioausgabe.

Waves Electric88 erhält eine lokale Abfrage für Parameter-ID, Beschriftung, Grenzen, Auflösung und Skalentyp ohne Audioausgabe.

Waves Element kann eine Parameter-ID der installierten Element2-Tabelle nachschlagen. Der Bericht unterscheidet vollständige Wertebereiche, OmitFromMap-Verweise und fehlende Skalen.

FL Studio 20 liest aus lokalen FLP-Projektköpfen die gespeicherte Version, Kanalzahl, PPQ und Datenlänge. Die Karte prüft die Blocklänge und das erste Versionsfeld, ohne Plugins oder Projekte zu öffnen. Sie prüft keine Noten oder Effekte. Bei fehlender Kurzversion dient die Bundle-Version als Versionsangabe.

GarageBand 10.4.13 liest aus der gewählten Datei `Alternatives/000/MetaData.plist` eines Band-Projekts Spurenanzahl, Abtastrate, Tempo, Takt und Tonart. Bei mehreren Alternativen die passende Nummer wählen. Die Karte schreibt einen separaten Bericht ohne Medienpfade.

GitHub Desktop 3.6.3 wertet lokale Unified-Diff-Dateien bis 1 MiB mit dem enthaltenen Git im Statistikmodus aus. Der JSON-Bericht nennt pro Eintrag den Dateipfad und hinzugefügte und entfernte Zeilen. Binäre Änderungen erhalten null als Zähler. Die Karte wendet keinen Patch an.

Grapher 2.7 gibt die installierte Gleichungsvorlage als Rohtext mit Platzhaltern aus. Eine Textdatei mit Dimension und englischer Bezeichnung wie `2D Polar Curve` wählt die Vorlage. Die Karte öffnet kein Fenster und berechnet keine Werte.

Heat Up 3 Version 3.6.3 prüft die vier Master-ADSR-Regler 48 bis 51 in einer eigenen Audio Unit. Eingabe sind vier normierte ganzzahlige Prozentwerte in der Reihenfolge Attack, Decay, Sustain, Release. Die Karte liest die gesetzten Werte zurück und speichert einen Bericht. Es werden keine Zeiten in Millisekunden abgeleitet und keine Presets verändert.

HTML5 and CSS QuickLook Guide 7.1.5 liest die Laufzeit aus dem MP4-Dateikopf einer installierten Lektion. Eingabe ist eine Textdatei mit der Nummer 1 bis 20 oder `all` für die Einzelzeiten und ihre Summe in Millisekunden. Die Kopfzeit kann durch Rundung geringfügig von der Spurdauer abweichen. Keine Wiedergabe.

Hybrid 1.0.0 liest anhand der VST-Nummer oder eines eindeutigen Parameternamens Bereich, Einheit und Standardwert aus der installierten Hybrid-Komponente. Bei mehrfach vorkommenden Namen die Nummer angeben. Die Karte liest keine laufende Sitzung.

Hype4 4.1.17 liest aus exportiertem UTF-8-HTML bis 2 MiB die HYPE_document-IDs und je eine Skriptadresse als JSON. Die Karte lädt keine Ressourcen und führt kein JavaScript aus. Die Prüfung umfasst die Verweise im HTML, keine Aussage über Erreichbarkeit oder Wiedergabe.

Mapper 0.2.1 liest vier Standardebenen einer .iControlsPro-Datei bis 16 KiB als JSON. Je Ebene enthält controls die Tags 1 bis 66 und 70 mit [MIDI-Kanal 1–16, Wertindex], dazu mode und status als Index. Kein MIDI-Versand.

IDLE 3.8.0 prüft UTF-8-Module bis 128 KiB auf Syntax und mehrdeutige Einrückung. Der lokale Systemparser nutzt den Grammatikmodus 3.8 als Näherung. Der Bericht enthält OK oder Fehlerart und Zeile. Der Quelltext wird weder importiert noch ausgeführt.

iMazing 3.0.4 liest die mitgelieferten Manifeste des Profileditors. Eine Textdatei mit dem exakten Dateinamen ohne .plist (etwa com.apple.dock) liefert Titel, Domäne und Anzahl der Felder auf oberster Ebene. Die Karte öffnet keine Backups und installiert keine Profile.

iMovie 10.4.4 liest die Szeneneinstellungen einer Motion-Vorlage bis 2 MiB (.motn, .moti, .motr, .moef) als JSON. Breite und Höhe in Pixeln, Dauer in Frames, nominale Bildrate und NTSC-Flag stammen direkt aus sceneSettings. Keine verknüpften Medien oder Mediatheken werden geöffnet.

IntroMate 1.1.5 liest die Dauer der 19 mitgelieferten Videoeffekte in Millisekunden. Die Eingabedatei enthält den exakten Namen ohne .mov (etwa Smoke) oder all für alle Clips. Keine Wiedergabe.

iTerm 3.6.6 liest die Standardfarben der elf integrierten Farbvorlagen. Eingabe als Textdatei mit exaktem Namen oder all. Ausgabe je Vorlage Vordergrund / Hintergrund als RGB-Hexwerte im angegebenen Farbraum (default bei fehlender Angabe). Keine Profiländerung oder Shell.

iZotope RX 12 Audio Editor 12.0.0 liest Presets bis 8 MiB nach Inhalt. XML liefert Modul, Preset-Version und Anzahl der Param-Elemente. Bei JSON-Modulketten mit .xml-Endung zählt die Karte die Aktionsblöcke ohne sie zu öffnen oder auszuführen.

Keka 1.5.1 erhält zwei lokale XZ-Dateiaktionen. Das Systemwerkzeug compression_tool komprimiert. Der LZMA-Adapter entpackt genau einen XZ-Datenstrom bis 16 MiB je Ein- und Ausgabe mit 64 MiB Dekodierlimit. Beide schreiben nur neue Dateien. Die Oberfläche und internen Sandbox-Helfer werden nicht gestartet.

Audacity 4 v2 nutzt das mit macOS gelieferte Perl für die beiden festen Diagnosebefehle. Jeder Aufruf erhält einen eigenen temporären Ordner und ein Zeitlimit von zwölf Sekunden. Die Karte prüft die tatsächliche Programmausgabe.

KieselWesen 0.1.0 exportiert aus einer JSON-Laufdatei bis 8 MiB einen Graphen mit Knoten-IDs, Kanten und Stärken. Die Karte lehnt doppelte oder fehlende Verweise ab und übernimmt keine Ereignisprotokolle, Vorschläge oder Lernhistorie.

LyricsX 1.6.1 zählt führende Zeitmarken, Wiederholungen und Rücksprünge in UTF-8-Dateien (.lrc, .lrcx, bis 2 MiB). Die Ausgabe enthält keine Texte. Metadaten und globale Offsets bleiben unberücksichtigt.

MAMP 6.6 vergleicht post_max_size mit upload_max_filesize und nennt memory_limit in Bytes. Für UTF-8-INI-Dateien bis 1 MiB mit eindeutigen positiven Ganzzahlen und optional K/M/G. Keine PATH- oder HOST-Abschnitte. Bei gleichen Grenzen kann der zusätzliche Platzbedarf für Formulardaten den Upload verhindern. Die Karte liest Dateiangaben, der laufende Server kann abweichen.

Motion Designer 1.0.1 verwendet den MOV-Leser von IntroMate für die 19 eigenen Videoeffekte. Die Eingabedatei enthält den exakten Namen ohne .mov oder all. Die Ausgabe nennt die Dauer in Millisekunden.

MovieMator Video Editor 3.2.0 zählt in MMP- und MLT-Dateien Quellen, Listen, Spuren, Einträge, Filter und Übergänge. Die Karte meldet fehlende interne Verweise von parent, entry und track. Sie öffnet keine Medien und lädt keine Plugins. UTF-8 bis 8 MiB.

MPC Beats 2.12.1.42 zählt in XMM-Dateien Zuordnungspaare, verschiedene Ziele, Kanalwerte und umgekehrte Regler. UTF-8 bis 2 MiB. Initialisierungsnachrichten bleiben ungenutzt.

MPC Expansion Builder 2.12.1.42 prüft acht Felder im Expansion-XML 1.0 und vergleicht Bild- und Ordnernamen mit der Kennung. UTF-8 bis 256 KiB. Der Bericht bestätigt keine Dateiexistenz und folgt keinen Pfaden.

Mylio 24.3.7758 meldet in XMP-Dateien (UTF-8 bis 8 MiB) die Präsenz von sieben Feldern für Urheber, Stichwörter, Bewertung, Aufnahmezeit, GPS-Breite, GPS-Länge und Regionen. 1 bedeutet Feld vorhanden, auch bei leerem Inhalt. Keine Feldwerte oder Bilder im Bericht. Die Prüfung deckt nur diese Felder ab.

Notability 14.5.3 zählt Dateien, PDFs unter PDFs/ und Dateien unter Images/ im Verzeichnis eines .note-Archivs bis 32 MiB. Ein Stammordner mit Session.plist und metadata.plist ist erforderlich. Die Prüfung entpackt keine Inhalte und bestätigt keine Lesbarkeit der Notiz.

OrbStack 2.3.1 liest aus einer ASCII-Datei bis 64 Byte die Anfrage status, version oder help BEFEHL. Die Ausgabe ist die erste Zeile der lokalen Antwort. Nur die geprüfte orbctl-Datei wird verwendet. Keine Maschine wird gestartet oder geändert.

TabifyIndents 1.1 hat einen separaten Dateiweg für UTF-8-Text bis 1 MiB. Er ersetzt führende Leerzeichen und Tabs mit Tabstopps bei 2, 4 oder 8 Spalten. Auch Einrückungen in mehrzeiligen Zeichenketten werden geändert. Es entsteht eine neue Datei.

XCFormat 1.2.7 exportiert die Regelzeilen aus swiftformat.yaml und Zuweisungen aus uncrustify.cfg im mitgelieferten Zeilenformat. Beide Aktionen schreiben eine neue Textdatei und lassen Code und Konfiguration unverändert.

VMware Fusion 13 liest die deklarierte virtuelle Größe einer monolithicSparse-VMDK v1 mit Flags 3. Header und eingebettete Beschreibung müssen übereinstimmen. Die Karte prüft keine Sektorinhalte und öffnet keine referenzierte Datei.

VLC 3.0.24 bestimmt mit libVLC die Dauer lokaler WAV-, FLAC-, MP4- und MOV-Dateien bis 512 MiB in Millisekunden. Die temporäre Kopie wird ohne Wiedergabe geprüft und entfernt.

Visual Studio Code 1.143.1 nutzt das mitgelieferte ripgrep 15 für TODO, FIXME und Git-Konfliktmarker in einer einzelnen Datei. Das Ergebnis enthält Zeilennummern. Ohne Treffer entsteht keine Datei.

VideoEraser 7.8.35 zählt Einträge im lokalen Effekt- oder Bewegungskatalog. Die Suchdatei enthält etwa `effect:Transition` oder `motion:Transition`. Bei mehrdeutigen Namen ist die genaue Großschreibung erforderlich.

Velvet liest Parameternummern, Namen, Bereiche und Standardwerte aus der lokalen Tabelle der Audio Unit. Die Reihenfolge der Grenzen bleibt bei umgekehrten Skalen erhalten.

UNO Synth Pro Editor 1.0.0 exportiert Regler, Schaltflächen, Auswahllisten und Beschriftungen mit ID aus einer Panel-XML-Datei als XML-Fragmente in Dateireihenfolge. Die Werte am Gerät bleiben unberührt.

Unity liest Paketnamen, Versionen und Abhängigkeiten aus package.json. Das Feld dependencies lässt sich auch aus Packages/manifest.json exportieren. Der Editor bleibt geschlossen.

Ulysses 34.3 exportiert aus einer Kopie der Content.xml eines Blattes den strukturierten Inhalt oder die Auszeichnungsregeln als separate XML-Datei.

Turtle Beach 3.4.9 exportiert vier einzelne Profile aus einer Kopie von headset_data.plist und acht einzelne Menüs aus menu_list.plist als XML. Das angeschlossene Gerät bleibt unverändert.

Time Machine 1.3 prüft mit tmutil isexcluded eine einzelne Datei. Der Bericht Included oder Excluded sagt nichts über bereits vorhandene Sicherungen aus. Für den Robot-Test muss TMPDIR in einem einbezogenen Ordner liegen.

Unity Hub 3.21.1 prüft die in ProjectVersion.txt verlangte Editorversion mit editors verify. Die Prüfung startet weder Editor noch Installation.

Swift Playground 4.7 liest aus Kopien von Manifest.plist die Kapitelliste und Swift-Version des Buchs, die Startseiten eines Kapitels oder den Namen einer Seite. Jede Abfrage schreibt eine neue XML-Plist und führt keinen Swift-Code aus.

Suspicious Package 4.6.1 meldet Signaturstatus und Komponenten einer lokalen flachen .pkg-Datei mit spkg. Der Bericht ist keine Freigabe zur Installation.

Studio One 7 liest aus lokalen XML-Kopien den Titel einer Songvorlage oder die Befehle mit Tastenbelegung als XML-Fragmente. Plattformbedingungen in den Befehlsdateien bleiben erhalten. Die Karte schaltet keine Tastaturbelegung um.

Stickies 10.3 liest den Text aus einer kopierten TXT.rtf und bereitet UTF-8-Text als neue RTF-Datei für den Import vor. Anhänge, Notizfenster und der persönliche Notizbestand bleiben unberührt. Die Karte nutzt die Dateiausgabe, da die Terminalausgabe bei gemischter Schreibrichtung Unicode-Steuerzeichen hinzufügen kann.

Shapr3D 5.730.0 zählt Dateien sowie DWG- und PNG-Einträge unter drawings/ in lokalen .shapr-Archiven bis 32 MiB. Ein nicht leerer workspace-Eintrag ist erforderlich. Das Archiv bleibt gepackt. Geometrie und Lesbarkeit werden nicht geprüft.

RØDE Central 2.0.103 exportiert die Geräteliste samt Funktionen aus einer lokalen Kopie von devices.json oder devices_mackie.json als XML-Plist. Die Einträge beschreiben Voreinstellungen und sagen nichts über angeschlossene Geräte aus.

QLMarkdown 1.5.0 wandelt einfache UTF-8-Markdown-Dateien bis 256 KiB mit der lokalen CLI in HTML-Fragmente um. Überschriften, Absätze, Listen und Hervorhebungen sind möglich. Spitz öffnende und eckig öffnende Klammern sowie nicht unterstützte HTML-Elemente werden abgewiesen.

EZmix 2.2.1 prüft in einer separaten Instanz der Toontrack Audio Unit 2.2.4 vier ganze Prozentwerte aus einer Textdatei (Shape1 Shape2 Output Input, je 0 bis 100). Die Karte setzt die Werte, liest sie zurück und schreibt einen neuen Bericht. Projekte und laufende Mixer bleiben unverändert.

Eos Family Welcome Screen 3.3.11 erhält eine Offline-Abfrage zu den mitgelieferten Fixture-Standardwerten. Eine Textdatei mit dem exakten Merkmal wie Pan liefert alle Varianten samt Hint. Die Werte beschreiben die lokalen Vorgaben für fehlende Kalibrierung. Die Karte verbindet sich mit keiner Show.

Waves Flow Motion erhält eine lokale Abfrage für Parameter-ID, Beschriftung, Grenzen, Auflösung und Skalentyp ohne Audioausgabe.

Waves GTR 3.5 liest für eine Kombination aus Modul und Parameter-ID wie GTRAmp PARAM_DRIVE den Skalenstatus aus den installierten V15-Tabellen. Module sind GTRToolRack, GTRAmp, GTRStomp, GTRTuner. Der Bericht ändert keine Einstellungen.

Waves GTRSolo 3.5 liest für eine Kombination aus Modul und Parameter-ID wie GTRSoloToolRack PARAM_TEMPO den Skalenstatus aus den installierten V15-Tabellen. Module sind GTRSoloToolRack. Der Bericht ändert keine Einstellungen.

Waves OVox liest für eine Kombination aus Modul und Parameter-ID wie OVox PARAM_MORPH_GAIN den Skalenstatus aus den installierten V15-Tabellen. Der Bericht ändert keine Einstellungen.

Waves PRS Dallas unterstützt die Parameterabfrage über die gemeinsame Tabelle von PRS Supermodels.

Waves PRS V9 unterstützt die Parameterabfrage über die gemeinsame Tabelle von PRS Supermodels.

Waves PRS Archon liest für eine Parameter-ID wie PARAM_PREGAIN den Skalenstatus aus der gemeinsamen PRS-Supermodels-Tabelle. Die Tabelle enthält auch Parameter, die im einzelnen Verstärker nicht sichtbar sind. Der Bericht ändert keine Einstellungen.

Waves StudioVerse Instruments liest für eine Kombination aus Modul und Parameter-ID wie Main PARAM_INPUT den Skalenstatus aus den installierten V15-Tabellen. Module sind Main, MIDI, Parallel, Xover. Der Bericht ändert keine Einstellungen.

Waves Grand Rhapsody kann eine Parameter-ID der installierten GrandRhapsody-Tabelle nachschlagen. Der Bericht unterscheidet vollständige Wertebereiche und fehlende Skalen.

CodeCows 1.0.12 durchsucht den installierten Katalog nach einer Textzeile aus einer UTF-8-Datei mit 2 bis 120 Zeichen. Die neue Ergebnisdatei enthält Treffer mit Zeilennummern. Zwischenablage und Xcode bleiben unverändert.

Schach 3.18 prüft mit Sjeng 1 bis 128 Koordinatenzüge ab Grundstellung, etwa e2e4 e7e5. Die neue Textdatei zeigt Reihen 8 bis 1 aus weißer Sicht. Großbuchstaben markieren Weiß, Kleinbuchstaben Schwarz und Punkte leere Felder.

Carbon Copy Cloner 7.0.3 meldet logische und zugeordnete Bytes einer Datei über das mitgelieferte ccc. Der Bericht erfordert Übereinstimmung mit den Dateisystemdaten. Gemeinsam genutzte Blöcke können den tatsächlich freigebbaren Platz reduzieren.

CapCut 8.3.0 liefert die Vorlagen für mittige PNG-Zuschnitte mit sips in 9:16, 16:9 und 1:1. Die Karte schreibt jeweils eine neue Bilddatei und öffnet keine Projekte. Eingabe bis 16 MiB und 16 Megapixel.

BOSS TONE STUDIO for RC 1.3.0 erhält eine lokale Prüfung für RC-5, RC-500, RC-600 und RC-505mkII sowie eine Konvertierung nach 44,1 kHz PCM16. Der Adapter akzeptiert Mono- und Stereo-WAV mit 16 oder 24 Bit PCM bis 32 MiB und 8 bis 192 kHz. Die Konvertierung erfordert mindestens 50 ms und höchstens 8 Millionen Zielframes. Es erfolgt kein Gerätetransfer.

Boop 1.4.0 verarbeitet UTF-8-Dateien bis 1 MiB mit zehn fest ausgewählten, lokal installierten Funktionen für Text, Markdown, URL-Komponenten und JSON. Eingaben werden als Text übergeben, das Ergebnis in eine neue Datei geschrieben.

Apple Books 7.6 erhält eine Karte zum Erstellen lokaler EPUB-Dateien mit Navigation aus deutschem UTF-8-Text bis 1 MiB. Jede nichtleere Zeile wird zu einem Absatz. Die Mediathek bleibt unverändert.

Blender 4.5.13 erzeugt offline Quader und Zylinder als neue OBJ-Dateien. Die Maße sind ganze Blender-Einheiten von 1 bis 1000. Der Export verwendet eine leere Szene und öffnet keine Nutzerprojekte.

beaTunes5 5.2.35 liest Abtastrate, Kanäle und Bittiefe lokaler WAV-Dateien bis 64 MiB mit seinem eigenen Audioleser. Der Adapter benötigt für den festen Java-Quelltext zusätzlich den lokalen Java-Compiler von Android Studio 2020.3. Version 2 hält nur den kompilierten Helfer im temporären Verzeichnis vor. Vor jeder Wiederverwendung prüft sie den SHA-256-Wert und kopiert die geprüften Bytes in einen privaten Klassenpfad.

Automator 2.10 filtert nichtleere Zeilen einer UTF-8-Datei bis 1 MiB nach Anfang, enthaltenem oder ausgeschlossenem Text. Dafür verwendet die Karte direkt Apples Aktion „Absätze filtern“. Sie öffnet keine Workflow-Dateien.

Autodesk Fusion 360 2.0.9442 erhält einen lokalen Strukturbericht für F3D-Archive bis 64 MiB mit Manifest und zusammengehörigen Bulk- und Metadatenströmen. Er zählt auch PNG-Vorschauen. Die Modellgeometrie bleibt ungeprüft.

Audacity 4.0.2 meldet Build und Qt-Version und prüft beim eingebauten Plug-in-Selbsttest die Initialisierung von Nyquist. Die Karte registriert keine externen Plug-ins.

AnyTrans 8.9 wandelt mit dem mitgelieferten FFmpeg lokale WAV-Dateien in neue Mono-WAV-Dateien mit 16 kHz und 16 Bit um. Der Vorgang benötigt kein Mobilgerät.

Antigravity IDE 2.0.4 verwendet das mitgelieferte ripgrep, um TODO und FIXME oder Git-Konfliktmarker in einer einzelnen Textdatei zu finden. Der neue Bericht enthält Zeilennummern. Ohne Treffer entsteht keine Datei.

Die Karte für Android Studio 2020.3 verwendet das mitgelieferte JDK zum Auflisten von APK- und JAR-Einträgen und zum Lesen öffentlicher Java-Deklarationen. Sie führt keine Klasse aus und extrahiert keine Dateien. Das Prüfskript erzeugt eigene Java-Schnittstellen.

Bei TextEdit erzeugt macOS das Skriptwörterbuch aus einer älteren Schnittstellenbeschreibung. Sobald der Robot Befehle oder Eigenschaften daraus liest, entfällt der Hinweis auf eine fehlende Schnittstelle. Ungeprüfte Menüs und fehlende Handbücher bleiben als Lücken sichtbar.

Bei der TV-App liest der Robot das [Apple-Handbuch](https://support.apple.com/de-de/guide/tvapp-mac/welcome/mac) ohne Zugriff auf die Mediathek. Zum Testen verwendet er eigene leere Wiedergabelisten.

Für Erinnerungen liest `python3 -m appatlas gaps /System/Applications/Reminders.app --dist dist/macos --cache /tmp/atlas-guide` auch das [Apple-Handbuch](https://support.apple.com/de-de/guide/reminders/welcome/mac). Ein Handbuchthema ohne passende Aktion bleibt zur Prüfung offen.

Für `notes.text` v1 gilt das Archiv aus `650c75a` mit der Suche in Titel und Inhalt. Die ältere Variante aus `af033b4` trägt dieselbe Versionsnummer, aber einen anderen Hash. Beide Archive dürfen nicht unter derselben ID und Version überschrieben werden. Vor dem Import einen vorhandenen Bestand anhand von `SHA256SUMS` vergleichen und abweichende Kandidaten separat sichern. Die eigenständige Karte `macos.com.apple.notes` bleibt erhalten.

`dist/windows/` enthält separat die vier [Windows-Pakete](docs/WINDOWS.md) für Rechner, Editor, Explorer und Paint samt eigenen Prüfsummen. Diese Pakete gehören ausschließlich in den Windows-Katalog.

Selbstständiger Lauf für alle unterstützten Apps (macOS, derzeit Finder und Notizen). Er legt eigene Testordner und Testnotizen an und entfernt sie wieder:

```sh
python3 -m appatlas auto --out build/cards
python3 -m appatlas run macos.com.apple.finder get.file.comment --param object=/Pfad/zur/Datei
```

Der Prozess braucht die macOS-Freigabe „Automation“ für die jeweilige App. Einzelschritte:

```sh
python3 -m appatlas inventory /System/Applications/Notes.app
python3 -m appatlas verify cards/macos/textutil/card.json cards/macos/textutil/plan.json --version 15.7.4 --build 24G517 --out out/receipts
python3 -m appatlas pack cards/macos/textutil/card.json --receipts out/receipts --out out/textutil.kbcard
python3 -m appatlas import out/textutil.kbcard
python3 -m appatlas select --app-id com.apple.textutil --version 15.7.4 --build 24G517
python3 -m unittest discover -s tests
```

`publish` und `update` verwalten signierte Kataloge (`--help`). Format und Importvertrag: [docs/IMPORT-INTERFACE.md](docs/IMPORT-INTERFACE.md). Was belegt und was offen ist: [docs/STAND.md](docs/STAND.md).

Websites (Seitenzustände, Abläufe, Abnahme): [docs/WEBSITES.md](docs/WEBSITES.md).

## Lizenz / License

[Netzwerkpunkt Personal Use License 1.0](LICENSE) – kostenlose private Nutzung; geschäftliche Nutzung und Weiterverteilung benötigen eine gesonderte Erlaubnis. Source-available, keine Open-Source-Lizenz. Drittbestandteile behalten ihre eigenen Lizenzen.

Free private use; business use and redistribution require separate permission. See the [German and English license terms](LICENSE).

Bei ganztägigen Fälligkeiten prüft die Karte den gewählten Kalendertag und Mitternacht in der Zeitzone des Mac. Bei Fälligkeiten mit Uhrzeit muss der Zeitpunkt übereinstimmen.

Die Karte für Erinnerungen akzeptiert für die Ergebnisprüfung nach dem Anlegen die zurückgegebene `kbref:`-Referenz einer einzelnen Liste oder Erinnerung. Die Objektklasse muss zum Befehl passen.

Für Musik nutzt der Robot das [Apple-Handbuch](https://support.apple.com/de-de/guide/music/welcome/mac) passend zur installierten Version. Das Inventar lässt sich ohne Wiedergabe oder Zugriff auf Titel erstellen. Bei Musik, TV und Mail gibt die Zielsuche numerische IDs als Text an die Karte weiter. Erst beim Aufruf der App wird daraus wieder eine Zahl.

Für Fotos lädt der Robot das [Apple-Handbuch](https://support.apple.com/de-de/guide/photos/welcome/mac) mit `python3 -m appatlas gaps /System/Applications/Photos.app --dist dist/macos --cache /tmp/atlas-guide`. Der Vergleich importiert keine Bilder und verändert keine Alben.

Die [Druckzentrale](https://support.apple.com/de-de/guide/mac-help/mchl33bd189d/mac) heißt auf Englisch „Print Center“. Auch „Druckzentrum“ funktioniert weiterhin. Die Karte erzeugt eine PDF-Vorschau aus einer Textdatei. Sie sendet keinen Druckauftrag.

Der vollständige Aktionstitel aus der Suche funktioniert auch mit dem Zusatz „· System Events“. Neue Property-List-Einträge prüft die Karte über Datei, Schlüssel und Wert.

Für System Events erzeugt der Robot im eigenen Testordner Finder-Aliasse und prüft beim Anlegen das Ziel. Der Pfadschutz von KiraBridge für symbolische Links bleibt aktiv.

Die [Diagnose für drahtlose Umgebungen](https://support.apple.com/de-de/guide/mac-help/mchlf4de377f/mac) ist als „Wireless Diagnostics“ und unter ihrem deutschen Namen auffindbar. WLAN-Berichte können Netzwerknamen und Geräteadressen enthalten. Speichere sie in einem privaten Ordner.

Die [Verzeichnisdienste](https://support.apple.com/de-de/guide/directory-utility/welcome/mac) findest du auch als „Directory Utility“. Eine UID liefert den Benutzernamen, eine GID den Gruppennamen. Für unbekannte Nummern wird keine Ergebnisdatei angelegt.

Der Zertifikatsassistent („Certificate Assistant“) liest den Inhabernamen aus einer DER-Datei. Die Karte importiert keine Zertifikate und greift auf keinen Schlüsselbund zu.

Das Installationsprogramm („Installer“) kann Paketinhalt, installierte Paket-IDs und einzelne Installationsbelege auslesen. Die Karte installiert keine Software.

Die [Aktivitätsanzeige](https://support.apple.com/de-de/guide/activity-monitor/welcome/mac) ist auch als „Activity Monitor“ erreichbar. Für ein einzelnes Programm genügt die Prozessnummer. Die vollständige Prozessliste kann private Pfade enthalten.

Die Karte für [Systeminformationen](https://support.apple.com/de-de/guide/system-information/welcome/mac) ist auch unter „System Information“ erreichbar. Die sechs lokalen JSON-Berichte können persönliche Gerätedaten enthalten. Wähle dafür einen privaten Zielordner.

Das [ColorSync-Dienstprogramm](https://support.apple.com/de-de/guide/colorsync-utility/welcome/mac) liest ICC-Profilnamen, Farbmodelle und Kanalzahlen. Zum Einbetten verwendet die Karte `macos.sips` die Aktion `embed-profile` mit einem zum Bild passenden Farbmodell. Für einen Farbraumwechsel dient `match-profile`.

Die [Schriftsammlung](https://support.apple.com/de-de/guide/font-book/welcome/mac) ist als „Font Book“ und unter ihrem deutschen Namen auffindbar. Die Karte liest Familien, Schnitte und Dateipfade. Sie ändert keine installierte Schrift.

Lexikon unterscheidet leere Eingaben (`word required`) von fehlenden Einträgen (`no definition`). Beide Fälle lassen die Zieldatei unangetastet.

Audio-MIDI-Setup ist auch als „Audio MIDI Setup“ auffindbar. Die Karte exportiert die Audiogeräte als JSON. Der Robot berücksichtigt das [Apple-Handbuch](https://support.apple.com/de-de/guide/audio-midi-setup/welcome/mac). Wenn die Suche über Titel und Stichwörter nichts findet, prüft Atlas auch die vollständigen Formulierungen aus der Karte. Mehrdeutige Treffer erfordern eine Auswahl.

Die Simulator-Karte exportiert Gerätetypen, Laufzeiten und den Status der eingerichteten Geräte als JSON. Der Statusbericht enthält lokale Gerätenamen, Kennungen und Pfade. Er bleibt in der gewählten Datei. Bei der Freigabe prüft Atlas die Zuordnung gegen die Metadaten von CoreSimulator. Die Karte startet und löscht keine Geräte.

Bei Kurzbefehle vergleicht der Robot das [Apple-Handbuch](https://support.apple.com/de-de/guide/shortcuts-mac/welcome/mac) mit dem Skriptwörterbuch. Die sechs Kartenaktionen verwalten Ordner und lesen deren Namen und ID. Zum Wiederfinden nach einer Umbenennung kann man die ID vor und nach der Änderung vergleichen. Nach dem Anlegen prüft der Atlas die Namensreferenz und die Existenz des Ordners. Nach dem Umbenennen muss der alte Name fehlen und der neue vorhanden sein. Das Ausführen eines Kurzbefehls ist eine eigene Aufgabe und wird von dieser Karte noch nicht unterstützt.

Für Image Events gibt es zwei Karten. Acht Apple-Event-Aktionen lesen ein bereits geöffnetes Bild anhand seines Namens. „Bild Speicherort lesen“ liefert eine Referenz auf den Ordner. Für eine Datei auf der Festplatte verwendet die zweite Karte das macOS-Werkzeug `sips`. Mit „Bild in JPEG umwandeln“ sowie `source` und `target` als absoluten Pfaden erzeugt sie eine neue Datei. Auch Maße, PNG, TIFF, Drehen, Spiegeln, Zuschnitt, Auffüllen und proportionales Verkleinern stehen bereit. Vorhandene Ziele werden abgewiesen. `scripts/image_events_files.py` übernimmt die ausgewählten Befehle und Prüfpläne der sips-Karte und prüft sie vor der Veröffentlichung erneut.

Für Vorschau vergleicht der Robot das [Apple-Handbuch](https://support.apple.com/de-de/guide/preview/welcome/mac) mit der Karte. Die sechs PDFKit-Aktionen zählen Seiten, lesen Text, verbinden Dateien, entnehmen oder drehen Seiten und exportieren eine Seite als PNG. Jede Aktion schreibt in eine eigene neue Datei. Version 2 berücksichtigt beim PNG-Export die Seitendrehung. Der Testplan prüft die Maße und den sichtbaren Inhalt bei 0°, 90°, 180° und 270°.

Für QuickTime Player liest der Robot das [Apple-Handbuch](https://support.apple.com/de-de/guide/quicktime-player/welcome/mac). Die vier Kartenaktionen prüfen offene Dokumente. Bei einem Kürzungsversuch kann sich der Name ändern und die Dauer im Dokument veraltet sein. Die Dauer der exportierten Datei separat überprüfen. Kürzen und Export sind noch keine Kartenaktionen.

Für Kontakte vergleicht der Robot die Karte mit dem [Apple-Handbuch](https://support.apple.com/de-de/guide/contacts/welcome/mac). Nach dem Anlegen eines Details prüft er die ID des Eintrags zusammen mit der ID der Person. Eine Referenz auf eine andere Person wird nicht als Bestätigung gewertet. Version 2 enthält für alle 120 Aktionen je fünf native Durchläufe und eine Gegenprobe auf Kontakte 14.0 (2695.500.71).

Für Mail liest der Robot das [Apple-Handbuch](https://support.apple.com/de-de/guide/mail/welcome/mac). Nach den Tests prüft er ID, Betreff und Sichtbarkeit seiner Entwürfe. Er fordert Mail auf, nur eigene unsichtbare Testentwürfe ohne Speichern zu schließen. Mail kann diese Objekte im Speicher behalten. Beim Zurücklesen einer Signatur akzeptiert der Robot den exakten Text sowie ein zusätzliches Leerzeichen am Ende, das Mail selbst anfügt.
