# L06 · #16–18 · 23.12.2026 · macOS 15.7.4 (24G517)

Lokale Benutzer ab UID 500 laut dscl nur 501, Konsole 501. Kein nachgewiesenes isoliertes Notes-Profil. Die beiden sichtbaren UTM-Pakete im üblichen VM-Ordner sind als Windows benannt. Keine VM gestartet. Ein anderes HOME isoliert den Notes-Dienst nicht.

AppleScript auch außerhalb der Sandbox bei reiner Arithmetik nicht verfügbar (no such component "AppleScript", ohne Sprachwahl can't open default scripting component). Keine Systemänderung. JavaScript for Automation als OSA-Ausweichweg funktioniert für Kompilierung und Ausführung der appfreien Probe. sh check im Originalordner verwendet das pfadgebundene guard.sb mit gesperrtem Netzwerk und Apple Events. AXIsProcessTrusted ohne Prompt nur für diesen Prüfprozess positiv. Keine Aussage zu Notes-Fenstern, TCC für Apple Events oder einem anderen Benutzer. AX könnte die bestehende Auswahl offenlegen. VisibleNotesQuery bietet laut bisheriger Karte keinen belegten Kontofilter, die Suchanzeige öffnet die App. Beide Wege bleiben gesperrt.

scope.js ist nur eine kompilierte Bibliothek ohne App-Verbindung. Keine Laufzeitprüfung der Notes-Objekte, IDs, Feldnamen oder Datumsgenauigkeit. Kein Modelllauf, keine native Suche, keine Quittung. Die alte Karte bleibt unverändert.

## Nächster Schritt

1. Auf einem separaten Test-Mac oder in einer freigegebenen macOS-VM ohne Netzwerk, synchronisierte Konten oder geteilte Ordner ein frisches lokales Profil mit ausschließlich „Auf meinem Mac“ bereitstellen. Keine Umschaltung der laufenden Sitzung. Vorhandenes Automationsrecht des konkreten Prozesses ohne Dialog prüfen.
2. Nur die beiden anhand SHA256SUMS geprüften Vorlagen aus L06-Notes.nHh11b8U/fixtures in je einen eigenen direkten Testordner A und B übernehmen. Unabhängig vor der Suche Konto-, Ordner- und Notiz-IDs, Titel und native Änderungszeiten festhalten. Freigabe und Sperre ausschließen. Bei fehlendem Nachweis abbrechen.
3. Separaten Testtreiber ausschließlich dort an diese Sitzung und die geprüften Referenzen binden. Einmal in A suchen. B enthält dasselbe Stichwort und darf nicht als Treffer erscheinen. Titel und Änderungszeit unabhängig mit der Voraberfassung und der Notes-Ansicht im Testprofil abgleichen. Bei Unsicherheit stoppen.
