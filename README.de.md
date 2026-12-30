<p align="center"><a href="README.md">English</a> &nbsp;|&nbsp; <strong>Deutsch</strong></p>

# KiraBridge App Atlas

<p align="center"><a href="https://github.com/landjunge/KiraBridge-App-Atlas/archive/refs/heads/main.zip">Quellcode herunterladen (ZIP)</a></p>

## Einstieg

**Künstliche Intelligenz soll Programme und Webseiten gezielt bedienen können, statt für jede Aktion den Bildschirm neu durchsuchen zu müssen.**

Atlas ist das Entwicklungs- und Prüfwerkzeug für die Bedienkarten von [KiraBridge](https://github.com/landjunge/KiraBridge/blob/main/README.de.md). Es untersucht installierte Programme und Webseiten, ermittelt unterschiedliche technische Bedienwege und vergleicht sie im praktischen Test. Entscheidend ist, welcher Weg am konkreten Ziel schneller und zuverlässiger funktioniert.

Die daraus entstehenden Karten beschreiben verfügbare Funktionen und ihre Voraussetzungen. KiraBridge kann geprüfte Karten importieren und unterstützte Funktionen auf Wunsch der Nutzer gezielt aufrufen. [App Adapters](https://github.com/landjunge/KiraBridge-App-Adapters-Public/blob/main/README.de.md) stellt wiederverwendbare technische Schnittstellen bereit. Atlas ist ein eigenständiges Entwicklungswerkzeug, keine weitere Endnutzer-App.

## Was ist bereits verfügbar?

- Der gemeinsame Kern ist plattformneutral; der Schwerpunkt der praktischen Tests liegt derzeit auf macOS. Windows und Linux sind weitere Entwicklungsbereiche.
- Der aktuelle Quellstand enthält zahlreiche App-Kartenpakete unter `dist/macos/`, unter anderem für Finder, Notizen und Logic Pro. Jede Karte hat eigene Voraussetzungen und einen eigenen Prüfstand. Nicht jede Karte ist vollständig über KiraBridge abgenommen.
- Der Website-Bereich wird weiter ausgebaut. Die verfügbaren Schnittstellen und die Regeln der Plattformen gelten weiterhin.

## Installation und erste Schritte

Python ab 3.11 und `ssh-keygen` für Katalogsignaturen. Der Quellstand enthält die CLI und die Kartenpakete; er ist kein fertiger Desktop-Installer. Die optionale Apple-Events-Integration verwendet den in [pyproject.toml](pyproject.toml) festgelegten öffentlichen Adapterstand. Bestehende Nachweise bleiben an ihre ursprünglich geprüfte Adapterversion gebunden.

```sh
uv venv -p 3.11 build/venv
uv pip install -p build/venv/bin/python -e ".[apple]"
build/venv/bin/python -m appatlas --help
```

## Dokumentation und Mitmachen

- [Kartenformat und Importschnittstelle](docs/IMPORT-INTERFACE.md)
- [Kartenstandard](docs/CARD-STANDARD.md)
- [Ausführliche technische Referenz und bisherige Prüfstände](README-TECHNICAL.de.md)
- [KiraBridge Family](https://github.com/landjunge/KiraBridge-Family#readme)

Neue Bedienkarten, Verbesserungsvorschläge, praktische Tests, Fehlerberichte und Entwicklungsbeiträge sind willkommen. [Aufgaben und Fehler](https://github.com/landjunge/KiraBridge-App-Atlas/issues).

## Lizenz

**Netzwerkpunkt Personal Use License 1.0 — individuelle Source-available-Lizenz.**

Private, nicht geschäftliche Nutzung ist kostenlos erlaubt, einschließlich Installation, privater Anpassungen und privatem Self-Hosting. Interner Firmeneinsatz, berufliche Nutzung, Weiterverkauf und kostenpflichtige Dienste benötigen eine vorherige schriftliche Erlaubnis oder gesonderte Lizenz. Es gibt keine allgemeine Weiterverteilungserlaubnis.

Maßgeblich ist die [vollständige Lizenz auf Deutsch mit englischer Übersetzung](LICENSE). Dies ist keine Open-Source-Standardlizenz. Bereits eingeräumte Rechte historischer Fassungen bleiben erhalten.
