# Alle 110 erkannten Apps auf Kiras Optimalweg

Erzeugt mit `scripts/walk_apps.py` aus Katalog, Karten, Belegen, Programmpaketen und Kiras Eintrag 98. Es wurde keine App gestartet. „Keiner im Kartencheck“ heißt nicht live abgenommen.

Die Schritte: **1** App finden und starten; **2** Funktion finden; **3** Ziel auflösen; **4** geprüfte Route ausführen; **5** Ergebnis bestätigen.

Stand: 74 keine Karte, 29 Karte mit Lücken, 5 Entwurf, 2 ohne bekannte Lücke. Erster fehlender Schritt: Schritt 1: 2, Schritt 2: 74, Schritt 3: 12, Schritt 4: 19, Schritt 5: 1, keiner: 2.

Optimalwege ohne „geprüft“ oder Kira-Befund sind Kandidaten aus dem Programmpaket, keine Nachweise.
| App | Stand | Fehlender Schritt | Optimalweg |
|---|---|---|---|
| Aktivitätsanzeige | Karte mit Lücken | 4: Karte nicht installiert | Systemwerkzeug oder Framework-Helfer ohne die App (PR 11) |
| Archivierungsprogramm | Karte mit Lücken | 4: Karte nicht installiert | Systemwerkzeug oder Framework-Helfer ohne die App (PR 11) |
| Audio-MIDI-Setup | Karte mit Lücken | 4: Karte nicht installiert | Systemwerkzeug oder Framework-Helfer ohne die App (PR 11) |
| Bücher | Entwurf | 4: kein Beleg nach Kartenstandard; 5: Rückleseweg nicht in der Karte | Kurzbefehl, Menü oder Adresse laut Entwurf |
| ColorSync-Dienstprogramm | Karte mit Lücken | 4: Karte nicht installiert | Systemwerkzeug oder Framework-Helfer ohne die App (PR 11) |
| Diagnose für drahtlose Umgebungen | Karte mit Lücken | 4: Karte nicht installiert | Systemwerkzeug oder Framework-Helfer ohne die App (PR 11) |
| Druckzentrale | Karte mit Lücken | 4: Karte nicht installiert | Systemwerkzeug oder Framework-Helfer ohne die App (PR 11) |
| Erinnerungen | Karte mit Lücken | 3: Kira: Listen-ID nötig, keine Auflistung; 3: 1 Funktionen brauchen eine interne Kennung; 5: 1 Änderungen ohne Rückleseweg | Liste oder Standardliste auflösen → anlegen oder abfragen → ID und Zustand |
| Finder | Karte mit Lücken | 1: Kira: Finder fehlt in apps.list; apps.launch meldet macos_launch_unknown; 5: 2 Änderungen ohne Rückleseweg | Finder als Systemprozess per Bundle-ID erkennen → Datei per Pfad → Zustand rücklesen (belegt: Größe 346 ms, Name 67 ms) |
| Fotos | Karte mit Lücken | 3: 4 Funktionen brauchen eine interne Kennung; 5: 8 Änderungen ohne Rückleseweg | geprüfte Kartenroute: adapter, apple_event |
| Installationsprogramm | Karte mit Lücken | 4: Karte nicht installiert | Systemwerkzeug oder Framework-Helfer ohne die App (PR 11) |
| Kalender | Karte mit Lücken | 3: Kira: Kalendername oder ID nötig, keine Kalenderliste; 3: 20 Funktionen brauchen eine interne Kennung | Kalenderliste oder Standardkalender → Ziel → Terminaktion → rücklesen |
| Karten | Entwurf | 4: kein Beleg nach Kartenstandard; 5: Rückleseweg nicht in der Karte | Kurzbefehl, Menü oder Adresse laut Entwurf |
| Kontakte | Karte mit Lücken | 3: Kira: keine Kontaktsuche, Zielkennung Pflicht; 3: 72 Funktionen brauchen eine interne Kennung; 5: 2 Änderungen ohne Rückleseweg | Name oder ID suchen mit eindeutiger Trefferliste → Funktion → Zustand zurück |
| Kurzbefehle | Karte mit Lücken | 5: 1 Änderungen ohne Rückleseweg | geprüfte Kartenroute: apple_event |
| Lexikon | Karte mit Lücken | 4: Karte nicht installiert | Systemwerkzeug oder Framework-Helfer ohne die App (PR 11) |
| Logic Pro | ohne bekannte Lücke | keiner im Kartencheck | geprüfte Kartenroute: adapter |
| Mail | Karte mit Lücken | 3: 5 Funktionen brauchen eine interne Kennung; 5: 1 Änderungen ohne Rückleseweg | geprüfte Kartenroute: apple_event |
| Musik | Karte mit Lücken | 3: 3 Funktionen brauchen eine interne Kennung; 5: 2 Änderungen ohne Rückleseweg | geprüfte Kartenroute: apple_event |
| Notizen | Karte mit Lücken | 3: Kira: make.note verlangt eine Ordner-ID; Katalog löst den Standardordner nicht auf; 5: 2 Änderungen ohne Rückleseweg | Standardordner oder Name auflösen → make.note → ID → Text rücklesen (belegt: 983 ms Dienst, 4,23 s gesamt) |
| QuickTime Player | ohne bekannte Lücke | keiner im Kartencheck | geprüfte Kartenroute: apple_event |
| Rechner | Entwurf | 4: Kira: kein installiertes Kartenpaket, kein strukturierter Ergebniswert; Vollbaum der Bedienungshilfen bricht ab; 4: kein Beleg nach Kartenstandard; 5: Rückleseweg nicht in der Karte | Rechenfunktion direkt → Zahl oder Fehler; belegt über Tasten: 7×8=56, 2,2 s gesamt |
| Safari | Karte mit Lücken | 3: Kira: kein Tab- oder Dokumentfinder; document.url per Titel target_missing nach 8,7 s | Bundle-ID → neuer Tab mit URL in einem Aufruf → URL, Titel, Ladestatus, stabile Tab-ID |
| Schriftsammlung | Karte mit Lücken | 4: Karte nicht installiert | Systemwerkzeug oder Framework-Helfer ohne die App (PR 11) |
| Simulator | Karte mit Lücken | 4: Karte nicht installiert | Systemwerkzeug oder Framework-Helfer ohne die App (PR 11) |
| Sprachmemos | Entwurf | 4: kein Beleg nach Kartenstandard; 5: Rückleseweg nicht in der Karte | Kurzbefehl, Menü oder Adresse laut Entwurf |
| Systemeinstellungen | Karte mit Lücken | 3: Kira: nur 2 Lesefunktionen, keine Bereichsliste oder Navigation | Bereich nach Name oder ID → anzeigen → bestätigen |
| Systeminformationen | Karte mit Lücken | 4: Karte nicht installiert | Systemwerkzeug oder Framework-Helfer ohne die App (PR 11) |
| Terminal | Karte mit Lücken | 3: 5 Funktionen brauchen eine interne Kennung | geprüfte Kartenroute: apple_event |
| TextEdit | Karte mit Lücken | 3: Kira: Karte ändert Text, legt aber kein Dokument an und listet keine Objekte; Tastatur scheitert an der Taste A | Dokument neu mit Text → Text und ID zurück → bei Bedarf sichern; Tastatur nur als Ersatz |
| TV | Karte mit Lücken | 3: 3 Funktionen brauchen eine interne Kennung; 5: 2 Änderungen ohne Rückleseweg | geprüfte Kartenroute: apple_event |
| Uhr | Entwurf | 4: kein Beleg nach Kartenstandard; 5: Rückleseweg nicht in der Karte | Kurzbefehl, Menü oder Adresse laut Entwurf |
| Verzeichnisdienste | Karte mit Lücken | 4: Karte nicht installiert | Systemwerkzeug oder Framework-Helfer ohne die App (PR 11) |
| Vorschau | Karte mit Lücken | 4: Karte nicht installiert | Systemwerkzeug oder Framework-Helfer ohne die App (PR 11) |
| Xcode | Karte mit Lücken | 1: Kira: Start und Bereitschaft nicht getrennt; Negativtest lief 22,4 s ins Zeitlimit | App finden → Bereitschaft und Fenster bestätigen → Projekt auflösen → geprüfte Aktion |
| Zertifikatsassistent | Karte mit Lücken | 4: Karte nicht installiert | Systemwerkzeug oder Framework-Helfer ohne die App (PR 11) |
| Accessibility Inspector | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| AirPort-Dienstprogramm | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Adresse öffnen (apconfig:) |
| Aktien | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Adresse öffnen (stocks:) |
| App Store | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | App-Intent über einen Kurzbefehl (1 Intents) |
| Apple Diagnose | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| Automator | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Apple events laut Skriptwörterbuch |
| AVB-Konfiguration | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| Batterien | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| Bildschirmfoto | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| Bildschirmfreigabe | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Apple events laut Skriptwörterbuch |
| Bildschirmzeit | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| Bluetooth-Assistent | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| Bluetooth-Datenaustausch | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Apple events laut Skriptwörterbuch |
| Boot Camp-Assistent | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| Create ML | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| Dienstprogramm für Erweiterungssteckplätze | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| Digital Color Meter | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| Digitale Bilder | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| DVD-Player | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| Erweiterte Protokollierung | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Adresse öffnen (diagnostics:) |
| FaceTime | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Adresse öffnen (facetime:) |
| Family Request | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| Feedback-Assistent | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Adresse öffnen (applefeedback:) |
| Festplattendienstprogramm | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| FileMerge | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| Freeform | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | App-Intent über einen Kurzbefehl (23 Intents) |
| GarageBand | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Apple events laut Skriptwörterbuch |
| Gekoppelte Geräte | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| Grapher | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| Home | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | App-Intent über einen Kurzbefehl (4 Intents) |
| iMovie | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Apple events laut Skriptwörterbuch |
| Instruments | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| iOS-App-Installationsprogramm | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Adresse öffnen (itms-services:) |
| iPhone-Synchronisierung | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| iPhoto | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Apple events laut Skriptwörterbuch |
| Konsole | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Apple events laut Skriptwörterbuch |
| Launchpad | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| Löschassistent | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| MediaMLPluginApp | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| Migrationsassistent | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| Mission Control | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| Musikerkennung | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| Nachrichten | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Apple events laut Skriptwörterbuch |
| News | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | App-Intent über einen Kurzbefehl (1 Intents) |
| Notizzettel | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| Ordneraktionen konfigurieren | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Apple events laut Skriptwörterbuch |
| Passwörter | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Adresse öffnen (apple-otpauth:) |
| Photo Booth | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| Playground | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Adresse öffnen (imageplayground.open:) |
| Podcasts | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Adresse öffnen (itms-podcasts:) |
| Pro Display-Kalibrierung | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| rcd | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| Reality Composer Pro | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| Remote Desktop | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Apple events laut Skriptwörterbuch |
| Rosetta 2 Updater | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| Schach | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| Schlüsselbundverwaltung | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Apple events laut Skriptwörterbuch |
| Schreibtischansicht | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Adresse öffnen (deskcam:) |
| ShortcutsActions | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| Siri | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| Skripteditor | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Apple events laut Skriptwörterbuch |
| Sprachauswahl | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| Swift Playground | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Adresse öffnen (x-com-apple-playgrounds:) |
| Systemassistent | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| TestFlight | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Adresse öffnen (itms-beta:) |
| Ticket-Viewer | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| Time Machine | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| Tipps | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | App-Intent über einen Kurzbefehl (1 Intents) |
| UserNotificationCenter | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| VoiceOver-Dienstprogramm | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| Wetter | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | App-Intent über einen Kurzbefehl (6 Intents) |
| WidgetKit Simulator | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
| Wo ist? | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Adresse öffnen (findmy:) |
| Über diesen Mac | keine Karte | 2: keine Karte: Funktionen nicht auffindbar | Bedienungshilfen oder Tasten am Fenster |
