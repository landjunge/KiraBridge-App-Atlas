# Mail und Safari: Bedienwege

Stand 24.12.2026, macOS 15.7, Mail 16.0, Safari 26.3. Quelle: Skriptwörterbücher der installierten
Apps und `appatlas/frameworks.py`. „Geprüft“ heißt ein nativer Lauf an eigenen Testobjekten.

## Geprüft (in den Paketen)

- Mail (12): Entwurf vorhanden, Betreff lesen/ändern, Sichtbarkeit lesen, Empfänger anlegen;
  Signatur vorhanden, Inhalt lesen/ändern, löschen; Postfach vorhanden, Name, Anzahl ungelesen.
  Der Entwurf ist unsichtbar und wird nie gesendet oder gesichert.
- Safari (7): eigene Testseite vorhanden; Name, URL, Text, Quelltext, Änderungsstatus lesen;
  URL setzen.

## Offen oder ausgeschlossen (Apple-Events)

| Funktion | Grund |
| --- | --- |
| Mail send, reply, forward, redirect, bounce, mailto | würde Mail versenden oder vorbereiten |
| Mail Nachrichten lesen, markieren, verschieben, löschen | keine eigene Testnachricht ohne Versand |
| Mail Konten, Server, Regeln | persönliche Einstellungen; Regeln wirken dauerhaft |
| Mail Postfach anlegen/löschen | Anlegen geht, Löschen per Skript schlägt fehl (-10000) |
| Mail Signatur anlegen | kein Negativfall möglich |
| Safari do JavaScript | braucht eine Entwicklereinstellung |
| Safari Leseliste hinzufügen | per Skript nicht wieder entfernbar |
| Safari email contents, search the web, Lesezeichen | Mail-Inhalt, Netzanfrage, persönliche Daten |
| Safari Tabs und Fenster | noch kein Prüfszenario |

## Alternative Wege (ungeprüft, keine Karte)

- `open -a Safari <Datei>` bzw. `open mailto:…`: öffnet Seite oder Entwurfsfenster. Karten dürfen
  keine festen Adressen nennen; eine Route mit URL-Parameter ist noch nicht geprüft.
- ScriptingBridge: derselbe Apple-Event-Weg, kein zusätzlicher Funktionsumfang.
- AppIntents/Kurzbefehle (Mail): Kandidat, braucht einen eigenen Kurzbefehl.
- MailKit, SafariServices: nur als App-Erweiterung, kein Fernsteuerweg.
- Bedienungshilfen (ApplicationServices): Rückfallweg, Atlas hat dafür noch keinen Ausführer.
