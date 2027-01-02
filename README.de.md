<p align="center"><a href="README.md">English</a> &nbsp;|&nbsp; <strong>Deutsch</strong></p>

# KiraBridge App Atlas

<p align="center"><a href="https://github.com/landjunge/KiraBridge-App-Atlas/archive/refs/heads/main.zip">Quellcode herunterladen (ZIP)</a></p>

## Einstieg

**Künstliche Intelligenz soll Programme und Webseiten gezielt bedienen können, statt für jede Aktion den Bildschirm neu durchsuchen zu müssen.**

Atlas ist das Entwicklungs- und Prüfwerkzeug für die Bedienkarten von [KiraBridge](https://github.com/landjunge/KiraBridge/blob/main/README.de.md). Es untersucht installierte Programme und Webseiten, ermittelt unterschiedliche technische Bedienwege und vergleicht sie im praktischen Test. Entscheidend ist, welcher Weg am konkreten Ziel schneller und zuverlässiger funktioniert.

Die daraus entstehenden Karten beschreiben verfügbare Funktionen und ihre Voraussetzungen. KiraBridge kann geprüfte Karten importieren und unterstützte Funktionen auf Wunsch der Nutzer gezielt aufrufen. [App Adapters](https://github.com/landjunge/KiraBridge-App-Adapters-Public#readme) stellt wiederverwendbare technische Schnittstellen bereit. Atlas ist ein eigenständiges Entwicklungswerkzeug, keine weitere Endnutzer-App.

## Bedienkarten und natives Codex Computer Use im Vergleich

Beide Bedienwege erzeugten die Archivkopie und den gewünschten Notiztext. Nur über die Karten erreichte die Hauptnotiz den Zielordner.

![KiraBridge RC114 gegen Codex Computer Use. Finder 7,274 s gegenüber mindestens 210,410 s; eBay 20,655 s gegenüber 281,998 s.](docs/benchmark-2026-12-30/times-rc114.de.svg)

Am 30.12.2026 benötigte der MCP-Lauf im **Finder mindestens 58,74 % weniger Zeit** als der visuelle Lauf, in **Notizen 76,83 % weniger**. Die gemessenen Zeitverhältnisse (mindestens 2,42× und 4,32×) umfassen Teilerfolge. Eine Textänderung über MCP blieb unbestätigt. Bei eBay enthielt nur der Kartenlauf eine Übungsauktion. Bei Kleinanzeigen endete der visuelle Lauf nach der Vorprüfung. Ein Gesamtfaktor wäre irreführend.

[Messwerte, Teilaufgaben und Berechnung](docs/benchmark-2026-12-30/README.de.md)

Ein weiterer [Live-MCP-Kartenbenchmark von Kira](docs/benchmark-kira-mcp-2027-01-02/README.de.md) dokumentiert ausgewählte RC118-Aufrufe, getrennte MCP-/Server-/Adapterzeiten und teilweise oder nur per Antwort belegte Ergebnisse. Es ist eine Zwischenstichprobe, keine Abnahme der ganzen Veröffentlichung und kein allgemeiner Geschwindigkeitsvergleich.

## Was ist bereits verfügbar?

- Der gemeinsame Kern ist plattformneutral; der Schwerpunkt der praktischen Tests liegt derzeit auf macOS. Windows und Linux sind weitere Entwicklungsbereiche.
- Der aktuelle Quellstand enthält zahlreiche App-Kartenpakete unter `dist/macos/`, unter anderem für Finder, Notizen und Logic Pro. Jede Karte hat eigene Voraussetzungen und einen eigenen Prüfstand. Nicht jede Karte ist vollständig über KiraBridge abgenommen.
- Der Website-Bereich wird weiter ausgebaut. Die verfügbaren Schnittstellen und die Regeln der Plattformen gelten weiterhin.

## Wie der Atlas-Roboter Karten entwickelt

1. Er ermittelt App-, OS- und Versionsstand und recherchiert Herstellerhandbücher, Funktionsreferenzen und verfügbare Schnittstellen.
2. Er erstellt ein Funktionsinventar und sucht verschiedene Bedienwege, etwa APIs, CLI, Apple Events, Tastatur, Accessibility oder visuelle Bedienung.
3. Er prüft die Wege mit eindeutig zugeordneten Testobjekten, Positiv- und Negativproben. Er liest das Ergebnis unabhängig zurück.
4. Er vergleicht Zuverlässigkeit und Dauer bei gleicher Wirkung. Ist der Vorsprung belegt, kann er einen Weg empfehlen. Alternativen und Voraussetzungen bleiben dokumentiert.
5. Nach dem Import folgt die Abnahme über die installierte KiraBridge. Atlas merkt neue oder geänderte Funktionen zur gezielten Nachprüfung vor und erhält gültige Belege.

Der [Logic-Roboter](docs/LOGIC-ROBOT.md) erstellt Kartenentwürfe aus Plug-in-Reglern und prüft sie auf einer gesonderten Projektkopie.

[Atlas-Roboter](docs/ROBOT.md) · [Kartenqualität und Nachprüfung](docs/EVOLUTION.md) · [Kartenstandard](docs/CARD-STANDARD.md) · [Recherche und technische Vorgeschichte](docs/RESEARCH.md)

## Zusammenspiel mit App Adapters und KiraBridge

Die Ausführungsbibliothek [App Adapters](https://github.com/landjunge/KiraBridge-App-Adapters-Public#readme) ist eine separat installierbare Komponente. KiraBridge lädt sie in der eigenen Python-Umgebung oder aus dem Adapterordner für App-Karten. Bei Apple Events nutzt KiraBridge dieselbe Übersetzung und dieselben technischen Adapter wie Atlas. Ein Versions- oder Fingerabdruckwechsel kann einen vorhandenen Prüfbeleg ungültig machen. Ein Kartenimport erteilt keine zusätzlichen Rechte. Die konkrete Einbindung beschreibt [KiraBridges Karten-Dokumentation](https://github.com/landjunge/KiraBridge/blob/main/docs/APP-CARDS.md).

## Kartenkatalog nach Betriebssystem

Die Pakete enthalten **164 macOS-Karten (1.172 Aktionen) und 4 Windows-Karten (23 Aktionen)**. Die Zahlen beziehen sich auf die Paketmanifeste. Die Abnahme über KiraBridge hängt von Programmversion und Gerät ab. Die neue native Windows-Abnahme steht aus. Die Symbole kennzeichnen Kartenarten. Die Pakete enthalten noch keine individuellen App-Logos.

Für die zwölf Mail-Aktionen steht eine [erneute native Prüfung](docs/ROBOT.md) aus. Ihr Ausführungspfad hat sich seit der Aufzeichnung geändert.

Der [Abgleich des Kartenstandards](docs/CONTRACT-COVERAGE.md) umfasst 1.189 Desktop-Aktionen und 125 Webfunktionen. Alle 15 zuvor unklaren macOS-Ergebnisse sind beschrieben. Bei 1.228 von 1.314 Funktionen findet der Roboter keine offene Beschreibungsfrage mehr. Der [Prüfbericht](evidence/contract-coverage-20261230.json) trennt die 86 verbleibenden Fälle von fehlenden Ausführungsbelegen. Die Prüfung lief offline.

Das [lernende Karten-Navi](docs/EVOLUTION.md#lernendes-karten-navi) verarbeitet ausdrücklich übergebene Erfahrungen. Wenn etwa die Suche gelingt und die Kategorieauswahl scheitert, bleibt die bestätigte Teilstrecke erhalten. Für die Lücke kann der Roboter eine Schablone zur Prüfung vorbereiten. Dafür braucht er passende Beobachtungen aus dem betroffenen Fenster oder der Webseite.

<details>
<summary>🍎 macOS – 164 Karten</summary>

| Karte | Version | Aktionen | Paket |
| --- | ---: | ---: | --- |
| ▣ A2M Audio to MIDI | 1 | 1 | [Paket](dist/macos/macos.com.beatbars.a2m-au-1.kbcard) |
| ▣ Ableton Live 12 Suite | 1 | 2 | [Paket](dist/macos/macos.com.ableton.live-1.kbcard) |
| ▣ Activity Monitor | 2 | 3 | [Paket](dist/macos/macos.com.apple.activitymonitor-2.kbcard) |
| ⌘ afconvert (Systemwerkzeug) | 2 | 37 | [Paket](dist/macos/macos.afconvert-2.kbcard) |
| ⌘ afinfo (Systemwerkzeug) | 2 | 7 | [Paket](dist/macos/macos.afinfo-2.kbcard) |
| ▣ Agent Authority | 1 | 2 | [Paket](dist/macos/macos.de.agentauthority.observer-1.kbcard) |
| ▣ ALCOM | 1 | 1 | [Paket](dist/macos/macos.com.anatawa12.vrc-get-gui-1.kbcard) |
| ▣ Android Studio | 1 | 2 | [Paket](dist/macos/macos.com.google.android.studio-1.kbcard) |
| ▣ Antigravity IDE | 1 | 2 | [Paket](dist/macos/macos.com.google.antigravity-ide-1.kbcard) |
| ▣ AnyTrans | 1 | 1 | [Paket](dist/macos/macos.com.imobie.anytrans-1.kbcard) |
| ▣ Archivierungsprogramm | 1 | 5 | [Paket](dist/macos/macos.com.apple.archiveutility-1.kbcard) |
| ▣ Audacity 4 | 2 | 2 | [Paket](dist/macos/macos.org.audacityteam.audacity4-2.kbcard) |
| ▣ Audio MIDI Setup | 2 | 1 | [Paket](dist/macos/macos.com.apple.audio.audiomidisetup-2.kbcard) |
| ▣ Autodesk Fusion 360 | 1 | 1 | [Paket](dist/macos/macos.com.autodesk.fusion360-1.kbcard) |
| ▣ Automator | 1 | 3 | [Paket](dist/macos/macos.com.apple.automator-1.kbcard) |
| ⌘ base64 (Systemwerkzeug) | 2 | 4 | [Paket](dist/macos/macos.base64-2.kbcard) |
| ▣ beaTunes5 | 2 | 1 | [Paket](dist/macos/macos.com.tagtraum.beatunes-2.kbcard) |
| ▣ Blender | 1 | 2 | [Paket](dist/macos/macos.org.blenderfoundation.blender-1.kbcard) |
| ▣ Books | 1 | 1 | [Paket](dist/macos/macos.com.apple.ibooksx.epub-1.kbcard) |
| ▣ Boop | 1 | 10 | [Paket](dist/macos/macos.com.okatbest.boop-1.kbcard) |
| ▣ BOSS TONE STUDIO for RC | 1 | 2 | [Paket](dist/macos/macos.jp.co.roland.boss-tone-studio-for-rc-1.kbcard) |
| ⌘ bzip2 (Systemwerkzeug) | 2 | 8 | [Paket](dist/macos/macos.bzip2-2.kbcard) |
| ▣ Calendar | 2 | 28 | [Paket](dist/macos/macos.com.apple.ical-2.kbcard) |
| ▣ CapCut | 1 | 3 | [Paket](dist/macos/macos.com.lemon.lvoverseas-1.kbcard) |
| ▣ Carbon Copy Cloner | 1 | 1 | [Paket](dist/macos/macos.com.bombich.ccc-1.kbcard) |
| ▣ Certificate Assistant | 2 | 1 | [Paket](dist/macos/macos.com.apple.certificateassistant-2.kbcard) |
| ▣ Chess | 1 | 1 | [Paket](dist/macos/macos.com.apple.chess-1.kbcard) |
| ⌘ cksum (Systemwerkzeug) | 1 | 1 | [Paket](dist/macos/macos.cksum-1.kbcard) |
| ⌘ cmp (Systemwerkzeug) | 1 | 2 | [Paket](dist/macos/macos.cmp-1.kbcard) |
| ▣ CodeCows | 1 | 1 | [Paket](dist/macos/macos.de.zeezide.cows.codecows-1.kbcard) |
| ▣ CODEX | 1 | 1 | [Paket](dist/macos/macos.com.wavesaudio.codex-1.kbcard) |
| ▣ ColorSync Utility | 2 | 3 | [Paket](dist/macos/macos.com.apple.colorsyncutility-2.kbcard) |
| ⌘ comm (Systemwerkzeug) | 1 | 4 | [Paket](dist/macos/macos.comm-1.kbcard) |
| ▣ Contacts | 2 | 120 | [Paket](dist/macos/macos.com.apple.addressbook-2.kbcard) |
| ⌘ cp (Systemwerkzeug) | 2 | 7 | [Paket](dist/macos/macos.cp-2.kbcard) |
| ▣ CR8 Sampler | 1 | 1 | [Paket](dist/macos/macos.com.wavesaudio.cr8-sampler-1.kbcard) |
| ▣ CrossOver | 1 | 1 | [Paket](dist/macos/macos.com.codeweavers.crossover-1.kbcard) |
| ▣ CueMix FX | 1 | 1 | [Paket](dist/macos/macos.com.motu.cuemixfx-1.kbcard) |
| ▣ Cursor | 1 | 2 | [Paket](dist/macos/macos.com.todesktop.230313mzl4w4u92-1.kbcard) |
| ⌘ cut (Systemwerkzeug) | 1 | 3 | [Paket](dist/macos/macos.cut-1.kbcard) |
| ▣ DaVinci Resolve | 1 | 1 | [Paket](dist/macos/macos.com.blackmagic-design.davinciresolvelite-1.kbcard) |
| ▣ Directory Utility | 3 | 2 | [Paket](dist/macos/macos.com.apple.directoryutility-3.kbcard) |
| ▣ Disk Utility | 1 | 1 | [Paket](dist/macos/macos.com.apple.diskutility-1.kbcard) |
| ⌘ ditto (Systemwerkzeug) | 2 | 11 | [Paket](dist/macos/macos.ditto-2.kbcard) |
| ▣ djay Pro | 1 | 1 | [Paket](dist/macos/macos.com.algoriddim.djay-iphone-free-1.kbcard) |
| ⌘ du (Systemwerkzeug) | 1 | 2 | [Paket](dist/macos/macos.du-1.kbcard) |
| ▣ Electric Grand 80 | 1 | 1 | [Paket](dist/macos/macos.com.wavesaudio.electric-grand-80-1.kbcard) |
| ▣ Electric88 | 1 | 1 | [Paket](dist/macos/macos.com.wavesaudio.electric88-1.kbcard) |
| ▣ Electric200 | 1 | 1 | [Paket](dist/macos/macos.com.wavesaudio.electric200-1.kbcard) |
| ▣ Element | 1 | 1 | [Paket](dist/macos/macos.com.wavesaudio.element-1.kbcard) |
| ▣ Eos Family Welcome Screen | 1 | 1 | [Paket](dist/macos/macos.com.etc.eoswelcomescreen-1.kbcard) |
| ▣ EZmix | 1 | 1 | [Paket](dist/macos/macos.com.toontrack.ezmixhost-1.kbcard) |
| ⌘ file (Systemwerkzeug) | 2 | 5 | [Paket](dist/macos/macos.file-2.kbcard) |
| ▣ Finder | 2 | 33 | [Paket](dist/macos/macos.com.apple.finder-2.kbcard) |
| ▣ FL Studio 20 | 1 | 1 | [Paket](dist/macos/macos.com.image-line.flstudio-1.kbcard) |
| ▣ Flow Motion | 1 | 1 | [Paket](dist/macos/macos.com.wavesaudio.flow-motion-1.kbcard) |
| ▣ Font Book | 2 | 4 | [Paket](dist/macos/macos.com.apple.fontbook-2.kbcard) |
| ▣ Fotos (PhotoKit) | 1 | 12 | [Paket](dist/macos/macos.com.apple.photos.photokit-1.kbcard) |
| ▣ GarageBand | 1 | 1 | [Paket](dist/macos/macos.com.apple.garageband10-1.kbcard) |
| ▣ GitHub Desktop | 1 | 1 | [Paket](dist/macos/macos.com.github.githubclient-1.kbcard) |
| ▣ Grand Rhapsody | 1 | 1 | [Paket](dist/macos/macos.com.wavesaudio.grand-rhapsody-1.kbcard) |
| ▣ Grapher | 1 | 1 | [Paket](dist/macos/macos.com.apple.grapher-1.kbcard) |
| ⌘ grep (Systemwerkzeug) | 1 | 9 | [Paket](dist/macos/macos.grep-1.kbcard) |
| ▣ GTR 3.5 | 1 | 1 | [Paket](dist/macos/macos.com.wavesaudio.gtr-3.5-1.kbcard) |
| ▣ GTRSolo 3.5 | 1 | 1 | [Paket](dist/macos/macos.com.wavesaudio.gtrsolo-3.5-1.kbcard) |
| ⌘ gzip (Systemwerkzeug) | 2 | 11 | [Paket](dist/macos/macos.gzip-2.kbcard) |
| ⌘ head (Systemwerkzeug) | 1 | 2 | [Paket](dist/macos/macos.head-1.kbcard) |
| ▣ Heat Up 3 | 1 | 1 | [Paket](dist/macos/macos.com.initialaudio.heatup3-1.kbcard) |
| ▣ HTML5 and CSS QuickLook Guide | 1 | 1 | [Paket](dist/macos/macos.com.appomator.aom000712-1.kbcard) |
| ▣ Hybrid | 1 | 1 | [Paket](dist/macos/macos.com.hybrid.standalone-1.kbcard) |
| ▣ Hype4 | 1 | 1 | [Paket](dist/macos/macos.com.tumult.hype4-1.kbcard) |
| ▣ iControls Pro Mapper | 1 | 1 | [Paket](dist/macos/macos.com.landjunge.icontrolspromapper-1.kbcard) |
| ⌘ iconutil (Systemwerkzeug) | 2 | 2 | [Paket](dist/macos/macos.iconutil-2.kbcard) |
| ⌘ iconv (Systemwerkzeug) | 2 | 6 | [Paket](dist/macos/macos.iconv-2.kbcard) |
| ▣ IDLE | 1 | 1 | [Paket](dist/macos/macos.org.python.idle-1.kbcard) |
| ▣ Image Events | 1 | 8 | [Paket](dist/macos/macos.com.apple.imageevents-1.kbcard) |
| ▣ Image Events (Dateien via sips) | 1 | 12 | [Paket](dist/macos/macos.com.apple.imageevents.files-1.kbcard) |
| ▣ iMazing | 1 | 1 | [Paket](dist/macos/macos.com.digidna.imazing3mac-1.kbcard) |
| ▣ iMovie | 1 | 1 | [Paket](dist/macos/macos.com.apple.imovieapp-1.kbcard) |
| ▣ Installer | 2 | 3 | [Paket](dist/macos/macos.com.apple.installer-2.kbcard) |
| ▣ IntroMate | 1 | 1 | [Paket](dist/macos/macos.de.totalmotion.intromatemac-1.kbcard) |
| ▣ iTerm | 1 | 1 | [Paket](dist/macos/macos.com.googlecode.iterm2-1.kbcard) |
| ▣ iZotope RX 12 Audio Editor | 1 | 1 | [Paket](dist/macos/macos.com.izotope.rx12-1.kbcard) |
| ⌘ join (Systemwerkzeug) | 1 | 4 | [Paket](dist/macos/macos.join-1.kbcard) |
| ▣ Keka | 1 | 2 | [Paket](dist/macos/macos.com.aone.keka-1.kbcard) |
| ▣ KieselWesen | 1 | 1 | [Paket](dist/macos/macos.de.netzwerkpunkt.kieselwesen-1.kbcard) |
| ▣ Lexikon | 2 | 1 | [Paket](dist/macos/macos.com.apple.dictionary-2.kbcard) |
| ▣ Logic Pro (Kurzbefehle) | 2 | 3 | [Paket](dist/macos/macos.com.apple.logic10.keys-2.kbcard) |
| ▣ Logic Pro (offenes Projekt) | 9 | 51 | [Paket](dist/macos/macos.com.apple.logic10.live-9.kbcard) |
| ▣ Logic Pro (Projektdateien) | 2 | 7 | [Paket](dist/macos/macos.com.apple.logic10.project-2.kbcard) |
| ▣ LyricsX | 1 | 1 | [Paket](dist/macos/macos.ddddxxx.lyricsx-1.kbcard) |
| ▣ Mail | 1 | 12 | [Paket](dist/macos/macos.com.apple.mail-1.kbcard) |
| ▣ MAMP | 1 | 1 | [Paket](dist/macos/macos.de.appsolute.mamp-1.kbcard) |
| ⌘ md5 (Systemwerkzeug) | 2 | 4 | [Paket](dist/macos/macos.md5-2.kbcard) |
| ▣ Motion Designer | 1 | 1 | [Paket](dist/macos/macos.de.totalmotion.motiondesigner-1.kbcard) |
| ▣ MovieMator Video Editor | 1 | 1 | [Paket](dist/macos/macos.com.macvideostudio.moviemator-free-1.kbcard) |
| ▣ MPC Beats | 1 | 1 | [Paket](dist/macos/macos.com.akaipro.mpc-1.kbcard) |
| ▣ MPC Expansion Builder | 1 | 1 | [Paket](dist/macos/macos.com.akaipro.mpcv.expansionbuilder-1.kbcard) |
| ▣ Music | 1 | 57 | [Paket](dist/macos/macos.com.apple.music-1.kbcard) |
| ⌘ mv (Systemwerkzeug) | 2 | 4 | [Paket](dist/macos/macos.mv-2.kbcard) |
| ▣ Mylio | 1 | 1 | [Paket](dist/macos/macos.mylollc.mylio-1.kbcard) |
| ▣ Notability | 1 | 1 | [Paket](dist/macos/macos.com.gingerlabs.notability-1.kbcard) |
| ▣ Notes | 2 | 20 | [Paket](dist/macos/macos.com.apple.notes-2.kbcard) |
| ▣ Notes (Textnotizen) | 4 | 18 | [Paket](dist/macos/macos.com.apple.notes.text-4.kbcard) |
| ▣ OrbStack | 1 | 1 | [Paket](dist/macos/macos.dev.kdrag0n.macvirt-1.kbcard) |
| ▣ OVox | 1 | 1 | [Paket](dist/macos/macos.com.wavesaudio.ovox-1.kbcard) |
| ⌘ paste (Systemwerkzeug) | 1 | 3 | [Paket](dist/macos/macos.paste-1.kbcard) |
| ▣ Photos | 1 | 12 | [Paket](dist/macos/macos.com.apple.photos-1.kbcard) |
| ⌘ plutil (Systemwerkzeug) | 2 | 24 | [Paket](dist/macos/macos.plutil-2.kbcard) |
| ▣ Print Center (Druckzentrum) | 2 | 1 | [Paket](dist/macos/macos.com.apple.printcenter-2.kbcard) |
| ▣ PRS Archon | 1 | 1 | [Paket](dist/macos/macos.com.wavesaudio.prs-archon-1.kbcard) |
| ▣ PRS Dallas | 1 | 1 | [Paket](dist/macos/macos.com.wavesaudio.prs-dallas-1.kbcard) |
| ▣ PRS V9 | 1 | 1 | [Paket](dist/macos/macos.com.wavesaudio.prs-v9-1.kbcard) |
| ▣ QLMarkdown | 1 | 1 | [Paket](dist/macos/macos.org.sbarex.qlmarkdown-1.kbcard) |
| ▣ QuickTime Player | 1 | 4 | [Paket](dist/macos/macos.com.apple.quicktimeplayerx-1.kbcard) |
| ▣ Reminders | 2 | 36 | [Paket](dist/macos/macos.com.apple.reminders-2.kbcard) |
| ▣ RODE Central | 1 | 1 | [Paket](dist/macos/macos.com.rode.rodecentral-1.kbcard) |
| ▣ Safari | 1 | 7 | [Paket](dist/macos/macos.com.apple.safari-1.kbcard) |
| ▣ Safari (Tabs) | 1 | 7 | [Paket](dist/macos/macos.com.apple.safari.tabs-1.kbcard) |
| ⌘ say (Systemwerkzeug) | 2 | 12 | [Paket](dist/macos/macos.say-2.kbcard) |
| ▣ Shapr3D | 1 | 1 | [Paket](dist/macos/macos.com.shapr3d.shapr-1.kbcard) |
| ⌘ shasum (Systemwerkzeug) | 3 | 8 | [Paket](dist/macos/macos.shasum-3.kbcard) |
| ▣ Shortcuts | 3 | 6 | [Paket](dist/macos/macos.com.apple.shortcuts-3.kbcard) |
| ▣ Simulator | 2 | 3 | [Paket](dist/macos/macos.com.apple.iphonesimulator-2.kbcard) |
| ⌘ sips (Systemwerkzeug) | 2 | 43 | [Paket](dist/macos/macos.sips-2.kbcard) |
| ⌘ sort (Systemwerkzeug) | 1 | 6 | [Paket](dist/macos/macos.sort-1.kbcard) |
| ⌘ split (Systemwerkzeug) | 2 | 7 | [Paket](dist/macos/macos.split-2.kbcard) |
| ▣ Spotlight | 1 | 2 | [Paket](dist/macos/macos.com.apple.spotlight-1.kbcard) |
| ⌘ stat (Systemwerkzeug) | 2 | 9 | [Paket](dist/macos/macos.stat-2.kbcard) |
| ▣ Stickies | 1 | 2 | [Paket](dist/macos/macos.com.apple.stickies-1.kbcard) |
| ▣ Studio One 7 | 1 | 2 | [Paket](dist/macos/macos.com.presonus.studioone2-1.kbcard) |
| ▣ StudioVerse Instruments | 1 | 1 | [Paket](dist/macos/macos.com.wavesaudio.studioverse-instruments-1.kbcard) |
| ▣ Suspicious Package | 1 | 1 | [Paket](dist/macos/macos.com.mothersruin.suspiciouspackageapp-1.kbcard) |
| ▣ Swift Playground | 1 | 4 | [Paket](dist/macos/macos.com.apple.playgroundsmac-1.kbcard) |
| ▣ System Events | 2 | 177 | [Paket](dist/macos/macos.com.apple.systemevents-2.kbcard) |
| ▣ System Information | 2 | 6 | [Paket](dist/macos/macos.com.apple.systemprofiler-2.kbcard) |
| ▣ System Settings | 1 | 2 | [Paket](dist/macos/macos.com.apple.systempreferences-1.kbcard) |
| ▣ TabifyIndents | 1 | 6 | [Paket](dist/macos/macos.net.homeunix.hio.app.tabifyindents-1.kbcard) |
| ⌘ tail (Systemwerkzeug) | 1 | 3 | [Paket](dist/macos/macos.tail-1.kbcard) |
| ▣ Terminal | 1 | 5 | [Paket](dist/macos/macos.com.apple.terminal-1.kbcard) |
| ▣ TextEdit | 1 | 6 | [Paket](dist/macos/macos.com.apple.textedit-1.kbcard) |
| ⌘ textutil (Systemwerkzeug) | 2 | 1 | [Paket](dist/macos/macos.textutil-2.kbcard) |
| ⌘ textutil (Systemwerkzeug) | 2 | 36 | [Paket](dist/macos/macos.textutil.documents-2.kbcard) |
| ⌘ tiffutil (Systemwerkzeug) | 2 | 9 | [Paket](dist/macos/macos.tiffutil-2.kbcard) |
| ▣ Time Machine | 1 | 1 | [Paket](dist/macos/macos.com.apple.backup.launcher-1.kbcard) |
| ▣ Turtle Beach | 1 | 12 | [Paket](dist/macos/macos.com.turtlebeach.efahformac-1.kbcard) |
| ▣ TV | 1 | 24 | [Paket](dist/macos/macos.com.apple.tv-1.kbcard) |
| ▣ Ulysses | 1 | 2 | [Paket](dist/macos/macos.com.ulyssesapp.mac-1.kbcard) |
| ⌘ uniq (Systemwerkzeug) | 1 | 5 | [Paket](dist/macos/macos.uniq-1.kbcard) |
| ▣ Unity | 1 | 3 | [Paket](dist/macos/macos.com.unity3d.unityeditor5.x-1.kbcard) |
| ▣ Unity Hub | 1 | 1 | [Paket](dist/macos/macos.com.unity3d.unityhub-1.kbcard) |
| ▣ UNO Synth Pro Editor | 1 | 1 | [Paket](dist/macos/macos.com.ikmultimedia.unosynthproeditor-1.kbcard) |
| ⌘ unzip (Systemwerkzeug) | 2 | 14 | [Paket](dist/macos/macos.unzip-2.kbcard) |
| ▣ Velvet | 1 | 1 | [Paket](dist/macos/macos.com.velvet.standalone-1.kbcard) |
| ▣ VideoEraser | 1 | 1 | [Paket](dist/macos/macos.polymath.shortvideomaker-1.kbcard) |
| ▣ Visual Studio Code | 1 | 2 | [Paket](dist/macos/macos.com.microsoft.vscode-1.kbcard) |
| ▣ VLC | 1 | 1 | [Paket](dist/macos/macos.org.videolan.vlc-1.kbcard) |
| ▣ VMware Fusion | 1 | 1 | [Paket](dist/macos/macos.com.vmware.fusion-1.kbcard) |
| ▣ Vorschau | 2 | 6 | [Paket](dist/macos/macos.com.apple.preview-2.kbcard) |
| ⌘ wc (Systemwerkzeug) | 1 | 5 | [Paket](dist/macos/macos.wc-1.kbcard) |
| ▣ Wireless Diagnostics | 2 | 1 | [Paket](dist/macos/macos.com.apple.wifi.diagnostics-2.kbcard) |
| ▣ XCFormat | 1 | 2 | [Paket](dist/macos/macos.com.sugarmo.xcformat-1.kbcard) |
| ▣ Xcode | 2 | 5 | [Paket](dist/macos/macos.com.apple.dt.xcode-2.kbcard) |
| ⌘ xmllint (Systemwerkzeug) | 1 | 4 | [Paket](dist/macos/macos.xmllint-1.kbcard) |

</details>

<details>
<summary>🪟 Windows – 4 Karten</summary>

| Karte | Version | Aktionen | Paket |
| --- | ---: | ---: | --- |
| 🪟 Windows Calculator | 1 | 7 | [Paket](dist/windows/windows.microsoft.windowscalculator-1.kbcard) |
| 🪟 Windows Explorer | 1 | 8 | [Paket](dist/windows/windows.microsoft.windows.explorer-1.kbcard) |
| 🪟 Windows Notepad | 1 | 2 | [Paket](dist/windows/windows.microsoft.windowsnotepad-1.kbcard) |
| 🪟 Windows Paint | 1 | 6 | [Paket](dist/windows/windows.microsoft.paint-1.kbcard) |

</details>

### 🐧 Linux

Für Linux sind in diesem Stand noch keine Kartenpakete veröffentlicht.

### 🌐 Webseiten (betriebssystemübergreifend)

Die folgenden Kartenbereiche sind unterschiedlich weit entwickelt und geprüft.

[Alibaba](sites/alibaba/) · [AliExpress](sites/aliexpress/) · [Amazon](sites/amazon/) · [Back Market](sites/backmarket/) · [buyZOXS](sites/buyzoxs/) · [Discord](sites/discord/) · [eBay](sites/ebay/) · [Facebook](sites/facebook/) · [GitHub](sites/github/) · [Instagram](sites/instagram/) · [Kleinanzeigen](sites/kleinanzeigen/) · [LapStore](sites/lapstore/) · [LinkedIn](sites/linkedin/) · [OpenRouter](sites/openrouter/) · [Quoka](sites/quoka/) · [Rebuy](sites/rebuy/) · [Reddit](sites/reddit/) · [Refurbed](sites/refurbed/) · [Reverb](sites/reverb/) · [Suno](sites/suno/) · [Telegram](sites/telegram/) · [TikTok](sites/tiktok/) · [YouTube](sites/youtube/). Der gemeinsame Bereich [Angebote](sites/angebote/) ergänzt die Marktplätze. Eine vorhandene Vorlage bedeutet keine vollständige Live-Abnahme.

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
