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

## Exportabschluss, Befund vom 31.12.2026

Der zweite Exportversuch wurde nicht umbenannt. Die gefundene Datei
`Atlas Audio Test.wav` entstand am 30.12. um 22:18:04, enthielt keine Audiodaten
und lag um 22:18:08 im Papierkorb. Der Adapter wartete danach auf den
verschwundenen Pfad. `_wait_file` beendet das Warten jetzt nach 10 Sekunden ohne
Datei oder nach 60 Sekunden mit leerer WAV-Datei. Eine WAV ohne Audiodaten gilt
nicht mehr als vollständig. Warum Logic den Export verworfen hat, ist offen.

Die Änderung ändert den Fingerabdruck des Adapters. Die 48 vorhandenen
Live-Belege gelten dafür nicht mehr und müssen nativ erneuert werden. Bis dahin
schlagen vier Belegprüfungen der Testsuite erwartungsgemäß fehl. Der Stand liegt
deshalb getrennt auf `fix/logic-export-wait-004`.
