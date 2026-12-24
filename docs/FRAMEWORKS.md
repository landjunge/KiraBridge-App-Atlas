# Direkte Bedienwege je App (Kandidaten)

Erzeugt mit `scripts/framework_map.py`; dieselbe Bewertung schreibt der Roboter in jeden Baubericht (`route_candidates`). Kandidat heißt: noch nicht an der App belegt. Grundlage: ThreadDesk „App-Landkarten“ #79. Keine privaten Frameworks.

Stufen (kleiner zuerst): 1 = public data API; 2 = app interface; 3 = own files, not the app; 4 = needs an app extension; 5 = user interface fallback. Für jede App zusätzlich AppKit (Prozess) und, als letzter Ausweg, ApplicationServices (Oberfläche). Apps mit direkter Daten-API: 5.

| App | Kandidaten (Stufe) |
|---|---|
| App Store | AppIntents (2) |
| Automator | – |
| Books | AppIntents (2), AVFoundation (3), PDFKit (3) |
| Calculator | AppIntents (2) |
| Calendar | EventKit (1), ScriptingBridge (2) |
| Chess | – |
| Clock | – |
| Contacts | Contacts (1), ScriptingBridge (2) |
| Dictionary | – |
| FaceTime | – |
| FindMy | – |
| Font Book | – |
| Freeform | AppIntents (2) |
| Home | AppIntents (2) |
| Image Capture | – |
| Image Playground | CoreImage (3), ImageIO (3), Vision (3) |
| iPhone Mirroring | – |
| Launchpad | – |
| Mail | AppIntents (2), ScriptingBridge (2), MailKit (4) |
| Maps | AppIntents (2), MapKit (3) |
| Messages | ScriptingBridge (2), CoreImage (3), ImageIO (3), Vision (3) |
| Mission Control | – |
| Music | MusicKit (1), iTunesLibrary (1), AppIntents (2), ScriptingBridge (2) |
| News | AppIntents (2) |
| Notes | AppIntents (2), ScriptingBridge (2), Foundation (3), NaturalLanguage (3) |
| Passwords | – |
| Photo Booth | – |
| Photos | Photos (1), ScriptingBridge (2) |
| Podcasts | AppIntents (2) |
| Preview | AppIntents (2), CoreImage (3), ImageIO (3), PDFKit (3), Vision (3) |
| QuickTime Player | ScriptingBridge (2), AVFoundation (3), CoreImage (3), ImageIO (3), Vision (3) |
| Reminders | EventKit (1), AppIntents (2), ScriptingBridge (2) |
| Shortcuts | AppIntents (2), ScriptingBridge (2) |
| Siri | – |
| Stickies | – |
| Stocks | – |
| System Settings | ScriptingBridge (2) |
| TextEdit | Foundation (3), NaturalLanguage (3) |
| Time Machine | – |
| Tips | AppIntents (2) |
| TV | ScriptingBridge (2), AVFoundation (3) |
| VoiceMemos | AppIntents (2) |
| Weather | AppIntents (2) |
