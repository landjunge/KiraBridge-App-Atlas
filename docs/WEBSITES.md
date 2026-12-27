# Web-Zweig: Website-Bot

Teil des App Atlas, kein zweiter Atlas (ThreadDesk 2c58ca720475, Eintrag 146). Der Bot prüft Websites über die Browser-Karten von KiraBridge im angemeldeten Chrome des Menschen. Er klickt selbst nichts, umgeht keine Sperre und hält bei Anmeldung oder Sicherheitsabfrage an.

## Aufbau je Website

| Datei | Inhalt |
|---|---|
| `sites/<name>/site.json` | Profil `kb-site/1`: Zugangswege im Vergleich, Regeln mit Quelle, Seitenzustände, Funktionen mit Ablauf und Proben |
| `sites/<name>/karten/` | je Zustand eine Bedienkarte `kb-surface/1`: Namen und Lage, keine Inhalte |
| `sites/<name>/belege/` | je Funktion und Stufe der letzte Versuch `kb-siteproof/1` |
| `sites/reihenfolge.json` | Reihenfolge der Websites |
| `sites/rubriken.json` | Überschrift je Website für Menüs; ohne Einfluss auf Karten und Reihenfolge |

Ein **Zustand** wird an Ankern erkannt; jeder Anker muss genau einmal da sein, eine Fläche haben und in der Seite liegen. Ein **Bereich** ist das kleinste Rechteck um seine Anker. Es wird bei jeder Prüfung aus der lebenden Seite neu berechnet, Bereiche dürfen sich nicht überschneiden. Eine gespeicherte Lage wird nie angeklickt.

## Stufen

`entwurf` (kein Beleg) → `uebungsseite` (nachgebaute Seite) → `live` (echte Seite, über KiraBridge) → `chatgpt` (derselbe Auftrag in ChatGPT über das installierte KiraBridge). Ein Beleg gilt nur für genau diesen Ablauf und diese Anker; ändern sie sich, zählt er nicht mehr. Eine leere Liste ist kein Beleg.

Abgenommen ist eine Website, wenn alle Pflichtfunktionen die Stufe `chatgpt` haben und alle Zustände fehlerfrei sind.

Ein **geprüfter Quellstand** hat für alle Pflichtfunktionen mindestens `uebungsseite` und keinen gescheiterten Versuch. Dann darf die nächste Website beginnen; mehrere Quellstände teilen sich ein Paket und werden danach einzeln in ChatGPT abgenommen. Ein Quellstand ist keine Abnahme.

Darf eine Website nicht in ihren Seiten bedient werden, bleiben `zustaende` leer. Ihre Funktionen kommen dann ohne Reiter und Schablone aus; `check` probiert nur die lesenden.

## Befehle

```sh
python3 -m appatlas web status kleinanzeigen
python3 -m appatlas web check kleinanzeigen --kirabridge PFAD           # liest nur, ändert nichts
python3 -m appatlas web check kleinanzeigen --draft e1 --state kategorie-waehlen --state anzeige-formular
python3 -m appatlas web learn kleinanzeigen --kirabridge PFAD           # Karten neu holen
python3 -m appatlas web find kleinanzeigen --kirabridge PFAD            # Funktionen aus Alltagssätzen
python3 -m appatlas web tasks kleinanzeigen                             # Testbogen für ChatGPT
python3 -m appatlas web record kleinanzeigen anzeigen.liste --level chatgpt --passed --seen "…"
python3 -m appatlas web export kleinanzeigen --out …/browser/sites/kleinanzeigen.json
python3 -m appatlas web new ebay                                        # erst nach geprüftem Quellstand der vorigen
```

`--draft` trägt einen Testentwurf in das echte Formular ein und verlässt es danach. Gespeichert oder veröffentlicht wird nichts. Veröffentlichen, Senden und Löschen ruft der Bot nie auf; das prüft der Mensch mit dem Testbogen.

## Stand Discord, 26.12.2026

- Discord untersagt veränderte Oberflächen, automatisch bediente Konten und automatisches Auslesen (Quellen im Profil). Deshalb keine Seitenkarten, kein Lesen, kein Senden.
- `live`: Dienststatus von discordstatus.com, Auskunft über die Grenzen.
- `uebungsseite`: öffnen, Nachricht bereitlegen, Orte merken. Chrome nahm den Link zur Discord-Startseite an; was dort erschien, wurde nicht angesehen.
- Neun Runden mit je 30 frischen Aufträgen. In der letzten, vorher nicht gesehenen stand die richtige Funktion bei 22 von 30 an erster Stelle. Seitdem nennt die Suche bei genannter Website alle Funktionen; die richtige fehlte bei keinem der 270 Aufträge.
- `chatgpt`: alle fünf Pflichtfunktionen, geprüft am 26. und 27.12.2026 mit KiraBridge 0.8.0rc98 und rc99. Discord ist damit abgenommen.
- Nach der Installation einmal in ChatGPT unter Einstellungen → Plugins → KiraBridge „Tools aktualisieren“; ChatGPT arbeitet sonst mit der alten Werkzeugliste. Fragen nach dem Dienststatus ohne das Wort KiraBridge beantwortet es aus der eigenen Websuche.
- Offene Entscheidung: Lesen und Schreiben über einen offiziellen Discord-Bot, den der Betreiber selbst anlegt.

## Stand Kleinanzeigen, 26.12.2026

- Sechs Seitenzustände auf der echten Seite geprüft, Karten passen zu 99 bis 100 %.
- `live`: Formular ausfüllen, Nachrichten lesen, Schablone prüfen, Seite erkennen.
- `uebungsseite`: übrige Funktionen, außer `suche.verwalten` (Löschen einer Suche ungeprüft).
- `anzeigen.liste`: auf der echten Seite noch kein Beleg, weil dort keine Anzeige steht.
- `chatgpt`: noch keine. Dafür muss KiraBridge mit den Browser-Karten installiert sein.
- Die Proben sind beim Entwickeln verwendet worden. Mit 12 frischen Sätzen fand die Suche 9 sofort und 11 unter den ersten drei.
- Offizielle Schnittstelle: in der Websuche keine gefunden, bei Kleinanzeigen nicht nachgefragt.

## One tab per run

`check` and `learn` open pages, so they work in exactly one browser tab. With several switched on
they stop and ask for `--tab N` (numbers from `schablone.stand`). A closed tab or an answer from
another one ends the run.

## Windows

The bot is written to run on Windows as well. It finds `kirabridge.exe` or a start file such as
`KiraBridge.cmd` by name or by `--kirabridge PATH`, and passes values through the input, so quotes,
percent signs and every letter arrive unchanged. The page maps are the same on all systems.

## Stand eBay, 27.12.2026

- eBay untersagt automatisierten Zugriff und KI-Bots ohne Genehmigung, erlaubt laut Hilfe aber Sniper-Software (Quellen im Profil). Deshalb keine Seitenkarten, kein Auslesen, kein echtes Gebot, kein Kauf.
- Bei echten Auktionen erinnert KiraBridge mit Artikel und Limit, der Mensch bietet. Das automatische Gebot läuft nur an einer erfundenen Auktion.
- `uebungsseite`: alle sechs Funktionen mit eigenen Tests, dazu ein Durchlauf mit echtem Zeitgeber-Prozess. In Chrome gesehen: gefilterte Suche und Beobachtungsliste. Die übrigen Bereiche hinter der Anmeldung sind nicht angesehen.
- `chatgpt`: alle sechs Pflichtfunktionen, geprüft am 27.12.2026 mit KiraBridge 0.8.0rc101. eBay ist damit abgenommen. Die Erinnerung lief mit einer erfundenen Artikelnummer, geboten wurde nichts.
- Einschränkung: Ohne das Wort „KiraBridge“ im Auftrag rief ChatGPT bei der Suche keine Karte auf, sondern fragte nur nach der Gitarrenart.
- Nicht live gestellt: ein Kaufauftrag, weil das echte Konto angemeldet war. Die Absage ist nur in Tests belegt.
- Offene Entscheidung: eine Genehmigung von eBay oder die offizielle Schnittstelle für echte Gebote.

## Stand Quoka, 27.12.2026

- Die AGB nennen weder Bots noch KI, der Server weist Programme aber ab und die robots.txt sperrt Suche, eigenen Bereich und Nachrichten für sie (Quellen im Profil). Deshalb vorerst keine Seitenkarten, kein Lesen, kein Veröffentlichen.
- `uebungsseite`: alle vier Funktionen mit eigenen Tests, 20 von 20 Alltagssätzen gefunden. In Chrome gesehen: nur die Startseite; die Suche nach „gitarre“ öffnete einen Reiter mit passendem Titel.
- `chatgpt`: offen, wartet auf den nächsten Sammelbuild. Quoka ist nicht abgenommen.
- Offene Entscheidung: eine Schablone für das eigene Anzeigenformular wie bei Kleinanzeigen.

## Stand Reverb bis LinkedIn, 27.12.2026

- Elf Websites als Quellstand: Reverb, Suno, OpenRouter, YouTube mit Studio, Telegram Web, Facebook, TikTok, Instagram, GitHub, Reddit, LinkedIn. Weg: Links in Chrome, geprüfte Texte, Grenzen; dazu öffentliche Schnittstellen bei OpenRouter und GitHub sowie drei Statusseiten.
- `uebungsseite`: alle Funktionen mit eigenen Tests. 58 von 58 Alltagssätzen und 112 von 113 Proben standen an erster Stelle, die letzte an zweiter. Die Suchwörter wurden nach dem ersten Durchlauf an diesen Sätzen nachgebessert; das ist also keine unabhängige Messung.
- Die öffentlichen Schnittstellen und Statusseiten antworteten bei einem Probelauf aus dem Quellcode. Keine Seite der elf Websites wurde in Chrome angesehen.
- Ohne den Namen der Website wird keine der elf gefunden; das ist Absicht.
- `chatgpt`: offen für alle elf, wartet auf den nächsten Sammelbuild. Keine ist abgenommen.
- Nicht abrufbar waren die Bedingungen von Reverb, Instagram und Reddit. Offizielle Schnittstellen mit eigenem Zugang (Reverb, YouTube, Telegram-Bot, Meta, TikTok, Reddit) sind nicht angeschlossen; das wäre je eine Entscheidung des Betreibers.

## Stand AliExpress bis buyZOXS, 27.12.2026

- Acht Läden als Quellstand: AliExpress, Alibaba, Amazon (mit Retourenkauf), Refurbed, Back Market, Rebuy, LapStore, buyZOXS. Gezielte Suche öffnen, Bedingungen erklären, Nachricht bereitlegen. Kein Kauf. Preise und Treffer liest nur `angebote.suchen`.
- `angebote.suchen` (Quellstand): echte Angebote mit Modell, Zustand, Mängeln, Preis samt Versand, Verkäufer, offenen Angaben und Link. Gelesen wird LapStore (robots.txt gibt Such- und Artikelseiten frei, AGB ohne Regel dagegen), dazu Treffer aus Suchaufträgen von Kleinanzeigen. Alle anderen Marktplätze meldet die Karte als nicht unterstützt, mit Grund und Voraussetzung. Mit `marktradar=ja` kommt je Angebot eine Zeile im Importformat von MarketRadar.
- `uebungsseite`: alle Funktionen mit eigenen Tests, 24 von 24 Alltagssätzen und 52 von 52 Proben an erster Stelle, nach Nachbesserung an diesen Sätzen.
- Suchadressen mit Quelle: AliExpress, Alibaba, Back Market, Rebuy (Pfad und Parameter aus der robots.txt). Amazon entspricht dem bekannten Aufbau. LapStore nennt seine Suchadresse in den Seitendaten. Für Refurbed und buyZOXS ist keine belegt; dort sucht Google auf der Website.
- Nicht lesbar waren die Nutzungsbedingungen von AliExpress, Alibaba, Amazon und Rebuy; buyZOXS weist Programme ab. Das wurde nicht umgangen.
- `chatgpt`: offen für alle acht, wartet auf den nächsten Sammelbuild. In Chrome wurde keine Seite angesehen.
- MarketRadar ist ein eigener Auftrag und hier nicht enthalten. Preise für einen Vergleich liefert dieser Weg nicht; dafür braucht es erlaubte Schnittstellen.
