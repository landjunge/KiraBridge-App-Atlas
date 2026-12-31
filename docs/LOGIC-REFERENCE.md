# Persönliche Logic-Referenzkarte

Arbeitsstand 30.12.2026, vor nativer Gesamtabnahme.

Die bestehenden JSON-Karten bleiben die Ausführungsverträge. `appatlas.personal.Workspace`
verwaltet eine separate persönliche RAM-Fassung mit Besitzerkennung. `put`, `edit` und
`note` aktualisieren deren Index synchron. `get` liefert eine Kopie. Mutationen benötigen
bei Bearbeitung den erwarteten Digest. Hinweise sind Suchdaten. Sie ändern weder
Berechtigungen noch Ausführungsbelege.

`save` und `export` erzeugen im angegebenen persönlichen Kartenordner fortlaufende
Snapshots `KARTEN-ID.000001.json`, mit Dateimodus 0600 und exklusiver Neuanlage.
Der Aufrufer bindet den Ordner an das authentifizierte Konto. Diese Bibliothek ist
kein Mehrbenutzer-Server. Git-Originale werden nur gelesen. `load` kontrolliert
Besitzer, Digest und Kartenschema vor der Übernahme in den RAM.

`import_package` liest das bestehende kbcard-Format mit vorgegebener Prüfsumme.
Für eine schon persönlich bearbeitete Karte ist `merge` mit expliziter Basis
vorgesehen. Konflikte bleiben sichtbar und verändern den RAM nicht. Der Import
bestätigt keine Herausgeberidentität. Freigabe und Rechteprüfung bleiben im
bestehenden KiraBridge-Importweg aus #732.

`routes` verwendet die vorhandenen gebundenen Nachweise aus `status.rank`.
Erst werden Wege mit passendem Nachweis berücksichtigt. Innerhalb dieser Gruppe
folgen direkte Adapter/API/CLI, deklarative Schablonen, Accessibility und visuelle
Bedienung. Die numerische Priorität und ein benannter Status mit Hex-Farbe sind
maschinenlesbar. Historische Nachweise können bei geändertem Ausführungsvertrag
keinen neuen Erfolg bestätigen. Eine gemessene schnelle Route bleibt nur innerhalb
ihrer App-, Plattform- und Ausführungsbindung aussagekräftig.

`workflow` löst deklarative Schritte mit Kartendigest, Parametern und Vorgängern
auf. Es erzeugt einen überprüfbaren Plan. Ausführung, aktuelle Zielkontrolle und
Autorisierung bleiben beim bestehenden Executor. Es entsteht kein ausführbares
Community-Skript. Das spätere Store-Protokoll, Herausgebersignaturen und eine
Veröffentlichungsoberfläche sind noch offen.

## Abnahme vor Mermaid

Die bisher belegten 7 Projekt- und 48 Live-Aktionen bilden die Ausgangsbasis.
Die übrigen 3 Live-Aktionen und die spezialisierten Instrumentenkarten brauchen
native Proben auf einer exklusiven Testkopie. Der vorhandene Robot erzeugt dafür
Inventar und Prüfpläne gemäß [LOGIC-ROBOT.md](LOGIC-ROBOT.md).
Die 9.706 Hilfseinträge belegen keine vollständige Ausführung von Logic.

Die Mermaid-Referenz wird erst nach dieser Abnahme aus den nachgewiesenen
Karten und Übergängen erzeugt. Eine vollständige Logic-Referenz ist noch nicht
abgenommen. Kein Diagramm stellt diesen Zwischenstand als vollständig dar.

## Persönliche Agentensitzung

`python3.11 -m appatlas personal --owner BENUTZER --folder /ABSOLUT/KARTENORDNER`
öffnet eine lokale JSON-Lines-Sitzung. Jeder Aufruf enthält `id`, `operation` und
`args`; jede Antwort dieselbe Kennung, Erfolg und RAM-Generation. `catalog`
liefert die genaue Argumentliste. Die Sitzung hält Karten im selben Prozess.

Die Operationen `create`, `get`, `find`, `edit`, `note`, `describe`, `routes`,
`save`, `export`, `load`, `import`, `merge` und `workflow` stehen zur Verfügung.
`describe` liefert den vollständigen Aktionsvertrag, aktuelle Routenzustände,
Farben und den Robot-Hinweis in einer Antwort. `edit`, `note` und `merge`
verlangen zusätzlich zur Kartenprüfsumme die RAM-Revision aus `get`. Damit
kann auch eine neue Notiz keine unbemerkt gleichzeitig bearbeitete Notiz ersetzen.

Die persönliche Suche benutzt einen invertierten RAM-Index. Beim Ändern werden
alte Worte entfernt und neue synchron aufgenommen. Sie ergänzt die persönliche
Bearbeitung; die KiraBridge-Katalogsuche aus #732 bleibt eigenständig.

Snapshots werden zunächst vollständig geschrieben und synchronisiert. Erst dann
wird der nächste freie Versionsname exklusiv angelegt. Nach einem Schreibfehler
erscheint keine teilweise geschriebene Versionsdatei. `load` ersetzt keine bereits
im RAM bearbeitete Karte stillschweigend. Der persönliche Ordner muss als
kanonischer Pfad ohne symbolische Links angegeben sein.

## Native Teilabnahme am 30.12.2026

Nach Schließen des Musikprojekts wurde eine neue Kopie der mitgelieferten
Mehrspurvorlage geöffnet. Auf einer eigens angelegten Instrumentenspur bestand
Studio Piano sechs native Einzelprüfungen einschließlich aller fünf ausgewählten
numerischen Parameter. Zielwert, Nachbarregler und Rückstellung wurden kontrolliert.
Das Paket liegt lokal unter `out/native-reference/piano/`, SHA-256
`2f6e805aa1e646b75fbb1f3b47a4ebf41579806231e1b8c0d98bf4adf3b5d7e4`.
Es ist einmal nativ geprüft und wurde nicht veröffentlicht.

Die Exportprobe verwendet eine zweite Projektkopie und eine eigens erzeugte
zweisekündige PCM-Stilledatei. Audioimport setzt den Fokus auf eine Audiospur
voraus; bei Instrumentenfokus war der Menüeintrag deaktiviert. Export und Bounce
sind noch nicht als bestanden belegt. Ein direkter Hilfsskriptaufruf ohne initialisierte
AX-Schreibsignaturen endete vor einer bestätigten UI-Wirkung mit einem Prozessfehler.
Der anschließend gelesene Zustand zeigte keinen geöffneten Dateidialog. Nach
Initialisierung und expliziter Audiospurbindung ließ sich der Dialog öffnen.

Ein zweiter isolierter Exportversuch erreichte einen neuen Dateipfad, bestätigte
aber keinen stabilen WAV-Abschluss. Der Prüfworker wurde gezielt über seinen
Alarmhandler gestoppt; Logic und andere Prozesse blieben bestehen. Es entstand
kein Erfolgsbeleg. Das Projekt war anschließend eindeutig geöffnet, Transport
und Aufnahme standen, und kein Dialog war offen. Der nächste gezielte Lauf muss
den temporären Exportpfad und dessen Dateiumbenennung beobachten. Dafür speichert
der Prüfer bei einem abgebrochenen Dateiwarten die eigenen Zielpfade und vorhandenen
WAV-Dateinamen unter `file-wait.json`. Musikdaten werden dabei nicht gelesen.

Die Studio-Piano-Karte wurde danach in eine isolierte persönliche RAM-Sitzung
importiert, mit einem Robot-Hinweis ergänzt, sofort gefunden und als persönliche
Version 000001 exportiert. Der Status blieb `tested_once`, farblich gelb.
Die Belege liegen unter `out/native-reference/personal-native-proof.json`.

## Export und vollständige Abnahme vom 31.12.2026

**Ergebnis:** Alle 51 Live-Aktionen sind für Logic Pro 12.2 (Build 6644, deutsch,
Intel) nativ belegt, jede mit einem Lauf: Wirkung, Ablehnung eines falschen Ziels,
unveränderte Nachbarkanäle. Karte und Paket tragen Version 9. Die Abnahme lief in
drei Teilen (26, 22 und 3 Aktionen) auf getrennten Kopien mit demselben Adapterstand.

**Warum der Export vom 30.12. hängen blieb:** Das Testsignal war reine Stille. Mit
„Stille am Dateiende trimmen“ blieb eine WAV ohne Audiodaten übrig, die Logic nach
vier Sekunden in den Papierkorb legte. Der Adapter wartete auf den verschwundenen
Pfad. Mit einem hörbaren Ton gelingt der Export. `_wait_file` endet jetzt nach
10 Sekunden ohne Datei oder 60 Sekunden mit leerer WAV-Datei.

**Weitere Befunde und Änderungen:**

* Logic benennt einen Export am Ende um, etwa in `Name_1.wav`. Der Adapter folgt der
  neuen Datei, bis ihr Name stabil bleibt.
* Zielordner werden mit ⇧⌘G über den vollen Pfad gewählt. Das Ortsmenü zeigt nur
  zuletzt benutzte Ordner.
* Menübefehle laufen über den Kurzbefehl, den das Menü gerade anzeigt, sonst über das
  Menü. Eine geänderte Belegung wird dadurch berücksichtigt. Löschbefehle laufen immer
  über das Menü. Nur beim Sichern, Schließen und Öffnen der Exportfenster folgt auf
  eine wirkungslose Taste der Menüpunkt, damit nichts doppelt ausgeführt wird.
* Beim Teilen einer Audioregion heißt der neue Teil `Name.1`. `split_region` nennt ihn
  in `new_region`.
* `export_midi` meldet ein Projekt ohne MIDI mit `project_has_no_midi`. Logic
  hinterlässt dabei eine leere MIDI-Datei.

**Grenze bei breiten Mixern:** Legt Logic einen Kanal außerhalb des sichtbaren Mixers
an, liefern nicht gezeichnete Kanäle Platzhalter, etwa `80 27 4` als Namen. Der Adapter
liest den Namen aus dem Namensfeld und die übrigen Werte aus dem Inspector. Steht der
Kanal dort nicht, trägt er `not_drawn`. Bei einem neuen Aux kann der Eingang ohne diesen
Hinweis fehlen. `receivers` ist dann leer, obwohl der Aux den Bus empfängt. Mixer aus-
und einblenden sowie Rollen per Ereignis halfen nicht. Die Belege stammen aus einem
Projekt, dessen Mixer vollständig sichtbar war.
