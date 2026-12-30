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
