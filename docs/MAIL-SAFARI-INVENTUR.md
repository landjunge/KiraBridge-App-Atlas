# Mail und Safari: vollständige Funktionsliste und Testplan

Stand 24.12.2026, Mail 16.0, Safari 26.3, aus den Skriptwörterbüchern und den Paketen erzeugt.
„Offen“ heißt: keine Karte, kein Beleg. Ein Wörterbucheintrag belegt nicht, dass der Weg funktioniert.

## Mail

### Konten

| Klasse | Geprüft | Offen lesen | Offen ändern |
| --- | --- | --- | --- |
| account | – | account directory, account type, authentication, delivery account, email addresses, empty junk messages frequency, empty junk messages on quit, empty sent messages frequency, empty sent messages on quit, empty trash frequency, empty trash on quit, enabled, full name, id, include when getting new mail, move deleted messages to trash, name, password, port, server name, user name, uses ssl | authentication, delivery account, email addresses, empty junk messages frequency, empty junk messages on quit, empty sent messages frequency, empty sent messages on quit, empty trash frequency, empty trash on quit, enabled, full name, include when getting new mail, move deleted messages to trash, name, password, port, server name, user name, uses ssl |
| imap account | – | compact mailboxes when closing, message caching, store deleted messages on server, store drafts on server, store junk mail on server, store sent messages on server | compact mailboxes when closing, message caching, store deleted messages on server, store drafts on server, store junk mail on server, store sent messages on server |
| iCloud account | – | – | – |
| pop account | – | big message warning size, delayed message deletion interval, delete mail on server, delete messages when moved from inbox | big message warning size, delayed message deletion interval, delete mail on server, delete messages when moved from inbox |
| smtp server | – | account type, authentication, enabled, name, password, port, server name, user name, uses ssl | authentication, enabled, password, port, server name, user name, uses ssl |
| ldap server | – | enabled, host name, name, port, scope, search base | enabled, host name, name, port, scope, search base |

Offen. Liest und ändert echte Kontodaten. Sicher: nur lesend `exists`/`enabled` eines vom Nutzer benannten Kontos, ohne Werte in Belegen; `password` nie; Ändern nur mit eigenem Testkonto.

### Postfächer

| Klasse | Geprüft | Offen lesen | Offen ändern |
| --- | --- | --- | --- |
| mailbox | exists, get name, get unread count | account, container | name |

Teilweise geprüft. Offen: anlegen, umbenennen, Zähler. Vor `make` muss ein Löschweg feststehen (Skript scheitert mit -10000, bleibt Oberfläche/Mensch).

### Lesen

| Klasse | Geprüft | Offen lesen | Offen ändern |
| --- | --- | --- | --- |
| message | – | all headers, background color, content, date received, date sent, deleted status, flag index, flagged status, id, junk mail status, mailbox, message id, message size, read status, reply to, sender, source, subject, was forwarded, was redirected, was replied to | background color, deleted status, flag index, flagged status, junk mail status, mailbox, read status |
| header | – | content, name | content, name |
| recipient | – | address, name | address, name |
| to recipient | make | – | – |
| cc recipient | – | – | – |
| bcc recipient | – | – | – |
| container | – | – | – |

Offen. Braucht eigene Testnachricht: synthetische .emlx/.mbox mit example.invalid-Adressen in ein eigenes lokales Testpostfach importieren (`import Mail mailbox`, erzeugt ein Postfach, Entfernen vorher klären). Nie Posteingang.

### Anhänge

| Klasse | Geprüft | Offen lesen | Offen ändern |
| --- | --- | --- | --- |
| mail attachment | – | MIME type, downloaded, file size, id, name | – |

Offen. Dieselbe Testnachricht mit kleiner Textdatei; Name, Typ, Größe lesen, `save` in neuen Testordner.

### Entwürfe

| Klasse | Geprüft | Offen lesen | Offen ändern |
| --- | --- | --- | --- |
| outgoing message | exists, get subject, get visible, set subject | html content, id, message signature, sender, vcard path | html content, message signature, sender, vcard path, visible |
| message viewer | – | drafts mailbox, id, inbox, junk mailbox, mailbox list visible, outbox, preview pane is visible, selected mailboxes, selected messages, sent mailbox, sort column, sorted ascending, trash mailbox, visible columns, visible messages | mailbox list visible, preview pane is visible, selected mailboxes, selected messages, sort column, sorted ascending, visible columns, visible messages |

Teilweise geprüft (unsichtbar, nie gesendet). Offen: Text (`content` lehnt der gemeinsame Treiber ab), CC/BCC, Anhang, Sichern als Entwurf (landet auf dem Server: nur mit Testkonto).

### Regeln und Signaturen

| Klasse | Geprüft | Offen lesen | Offen ändern |
| --- | --- | --- | --- |
| rule | – | all conditions must be met, color message, copy message, delete message, enabled, forward message, forward text, highlight text using color, mark flag index, mark flagged, mark read, move message, name, play sound, redirect message, reply text, run script, should copy message, should move message, stop evaluating rules | all conditions must be met, color message, copy message, delete message, enabled, forward message, forward text, highlight text using color, mark flag index, mark flagged, mark read, move message, name, play sound, redirect message, reply text, run script, should copy message, should move message, stop evaluating rules |
| rule condition | – | expression, header, qualifier, rule type | expression, header, qualifier, rule type |
| signature | delete, exists, get content, set content | name | name |
| application | – | always bcc myself, always cc myself, application version, background activity count, check spelling while typing, choose signature when composing, color quoted text, default message format, download html attachments, drafts mailbox, expand group addresses, fetch interval, fetches automatically, fixed width font, fixed width font size, framework version, header detail, highlight selected conversation, hosts to log activity on, inbox, include all original message text, junk mailbox, level one quoting color, level three quoting color, level two quoting color, log all socket activity, memory statistics, message font, message font size, message list font, message list font size, new mail sound, outbox, ports to log activity on, primary email, quote original message, same reply format, selected signature, selection, sent mailbox, should play other mail sounds, trash mailbox, use address completion, use fixed width font, use keychain | always bcc myself, always cc myself, check spelling while typing, choose signature when composing, color quoted text, default message format, download html attachments, expand group addresses, fetch interval, fetches automatically, fixed width font, fixed width font size, header detail, highlight selected conversation, hosts to log activity on, include all original message text, level one quoting color, level three quoting color, level two quoting color, log all socket activity, message font, message font size, message list font, message list font size, new mail sound, ports to log activity on, quote original message, same reply format, selected signature, should play other mail sounds, use address completion, use fixed width font, use keychain |

Signaturen teilweise geprüft. Regeln offen: nur deaktivierte Testregel anlegen, lesen, löschen; nie aktivieren. App-Einstellungen nur lesen.

### Suche, Verschieben, Löschen, Versand

| Funktion | Weg | Stand | Sicherer Test |
| --- | --- | --- | --- |
| Suche | kein Skriptbefehl; Filter (`whose`) kann das Kartenformat nicht; Oberfläche | offen | nur im eigenen Testpostfach, eigene Markierung |
| Verschieben, Kopieren | `move`, `duplicate` | offen | nur eigene Testnachricht zwischen zwei eigenen lokalen Postfächern |
| Löschen (Nachricht) | `delete` | offen | nur eigene Testnachricht, danach Zielprüfung; nie wiederholen bei unklarem Ausgang |
| Löschen (Postfach) | `delete` scheitert (-10000) | offen | Oberfläche, durch Menschen bestätigt |
| Versenden | `send`, `reply`, `forward`, `redirect`, `bounce` | offen, ausgeschlossen | nur mit eigenem Testkonto ohne Zustellung nach außen und ausdrücklicher Freigabe |

### Alle Befehle

`delete`, `duplicate`, `move`, `bounce`, `check for new mail`, `extract name from`, `extract address from`, `forward`, `GetURL`, `import Mail mailbox`, `mailto`, `perform mail action with messages`, `redirect`, `reply`, `send`, `synchronize`. Geprüft über die Standardbefehle: make, get, set, exists, delete (nur an den Klassen oben).

## Safari

| Klasse | Geprüft | Offen lesen | Offen ändern |
| --- | --- | --- | --- |
| application | – | – | – |
| window | – | current tab | current tab |
| tab | – | URL, index, name, pid, source, text, visible | URL |
| document | exists, get URL, get modified, get name, get source, get text, set URL | – | – |

Befehle: `add reading list item`, `do JavaScript`, `email contents`, `search the web`, `show bookmarks`, `show extensions preferences`, `dispatch message to extension`, `sync all plist to disk`, `show privacy report`, `show credit card settings`.

| Funktion | Stand | Sicherer Test |
| --- | --- | --- |
| Fenster, Tabs öffnen/wechseln/schließen | offen | nur eigene Fenster mit lokalen Testseiten |
| Text/Quelltext/URL eigener Seite | geprüft | – |
| JavaScript ausführen | offen | braucht Entwicklereinstellung, die nur der Nutzer setzt |
| Leseliste hinzufügen | offen | nicht per Skript entfernbar: nur mit Freigabe und manuellem Entfernen |
| Seite per Mail teilen | offen | erzeugt Mailfenster; nur eigene Seite, nie senden |
| Websuche | offen | Netzanfrage an Suchanbieter; fester Testbegriff |
| Lesezeichen, Verlauf, Downloads, private Fenster, Profile, Einstellungen | offen | keine Skriptschnittstelle für die Daten; Oberfläche, persönliche Daten nicht lesen |
| Alle Tabs/Dokumente auflisten | offen | würde persönliche Seiten lesen; nur auf ausdrücklichen Wunsch |
