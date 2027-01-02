<p align="center"><strong>English</strong> &nbsp;|&nbsp; <a href="README.de.md">Deutsch</a></p>

# KiraBridge App Atlas

<p align="center"><a href="https://github.com/landjunge/KiraBridge-App-Atlas/archive/refs/heads/main.zip">Download source code (ZIP)</a></p>

## Start here

**AI should be able to operate applications and websites directly, instead of searching the screen again for every action.**

Atlas is the development and testing tool for [KiraBridge](https://github.com/landjunge/KiraBridge#readme) app cards. It examines applications and websites, discovers alternative technical ways to perform actions, and compares them in practical tests. The goal is to select the fastest and most reliable method for each supported action.

The resulting cards describe available functions and their prerequisites. KiraBridge can import checked cards and call supported functions at the user's request. [App Adapters](https://github.com/landjunge/KiraBridge-App-Adapters-Public#readme) provides reusable technical interfaces. Atlas is an independent development tool, not an additional end-user application.

## App cards and native Codex Computer Use compared

Both methods produced the archive copy and the requested note text. Only the card run moved the main note to its destination.

![KiraBridge RC114 vs Codex Computer Use. Finder 7.274 s vs at least 210.410 s; eBay 20.655 s vs 281.998 s.](docs/benchmark-2026-12-30/times-rc114.en.svg)

On 30 December 2026 the MCP runs took **at least 58.74% less time in Finder** and **76.83% less in Notes**. These elapsed-time ratios (at least 2.42× and 4.32×) include partial results. One MCP text change lacked confirmation. Only the card run included an eBay mock auction. On Kleinanzeigen the visual run stopped at the precheck. An overall speedup would be misleading.

[Timings, individual tasks and calculations](docs/benchmark-2026-12-30/README.md)

An additional [live Kira MCP card benchmark](docs/benchmark-kira-mcp-2027-01-02/README.md) records selected RC118 calls, their separate round-trip/server/adapter timings, and partial or reply-only outcomes. It is an intermediate sample, not a release-wide acceptance or a general speed comparison.

## What is available today?

- The shared core is platform-neutral; practical testing currently focuses on macOS. Windows and Linux remain development areas.
- The current source includes numerous app card packages in `dist/macos/`, including Finder, Notes and Logic Pro. Each has its own prerequisites and evidence. Not every card has completed end-to-end acceptance through KiraBridge.
- Website coverage is being expanded. Available interfaces and platform rules still apply.

## How the Atlas robot develops cards

1. Identify the app, OS and version, then research the vendor manuals, function references and available interfaces.
2. Build a function inventory and discover alternative control paths, such as APIs, CLI, Apple Events, keyboard, accessibility and visual control.
3. Test the paths using uniquely identified test objects, positive and negative controls. Read back the result independently.
4. Compare reliability and duration for equivalent outcomes. Recommend a route only when the measurements show a clear advantage. Record alternatives and prerequisites.
5. After import, verify the result through the installed KiraBridge interface. Atlas flags new or changed functions for targeted checks and retains valid evidence.

The [Logic robot (German)](docs/LOGIC-ROBOT.md) builds draft cards from plug-in controls and tests them on a separate project copy.

[Atlas robot (German)](docs/ROBOT.md) · [Card quality and rechecks (German)](docs/EVOLUTION.md) · [Card standard](docs/CARD-STANDARD.md) · [Research and technical history (German)](docs/RESEARCH.md)

## How App Adapters and KiraBridge work together

The [App Adapters](https://github.com/landjunge/KiraBridge-App-Adapters-Public#readme) execution library is installed separately. KiraBridge loads it in its own Python environment or from its app-card adapter directory. For Apple Events, KiraBridge uses the same translation and technical adapters as Atlas. A version or fingerprint change can invalidate existing evidence. Importing a card grants no extra rights. See [KiraBridge's app-card documentation (German)](https://github.com/landjunge/KiraBridge/blob/main/docs/APP-CARDS.md) for the actual integration.

## Card catalogue by operating system

The packages contain **164 macOS cards (1,172 actions) and 4 Windows cards (23 actions)**. These counts come from the package manifests. Acceptance through KiraBridge depends on the application version and device. Native Windows acceptance for this update is pending. The table uses the names stored in the cards, including German application names. The symbols indicate card types. The packages do not yet include individual app logos.

The twelve Mail actions need [native revalidation](docs/ROBOT.md) because their execution path has changed since the receipts were recorded.

The [card standard audit (German)](docs/CONTRACT-COVERAGE.md) covers 1,189 desktop actions and 125 web functions. All 15 previously unclear macOS results now have descriptions. The robot found no remaining description gaps in 1,228 of 1,314 functions. The [audit report](evidence/contract-coverage-20261230.json) lists the other 86 separately from missing execution evidence. These checks ran offline.

[Card navigation in development](docs/EVOLUTION.md#lernendes-karten-navi) learns from explicitly supplied observations. When a search succeeds but the category picker fails, Atlas retains the independently confirmed part of the route. With matching observations from the window or website, it can prepare a draft map for the missing step.

<details>
<summary>🍎 macOS – 164 cards</summary>

| Card | Version | Actions | Package |
| --- | ---: | ---: | --- |
| ▣ A2M Audio to MIDI | 1 | 1 | [Package](dist/macos/macos.com.beatbars.a2m-au-1.kbcard) |
| ▣ Ableton Live 12 Suite | 1 | 2 | [Package](dist/macos/macos.com.ableton.live-1.kbcard) |
| ▣ Activity Monitor | 2 | 3 | [Package](dist/macos/macos.com.apple.activitymonitor-2.kbcard) |
| ⌘ afconvert (Systemwerkzeug) | 2 | 37 | [Package](dist/macos/macos.afconvert-2.kbcard) |
| ⌘ afinfo (Systemwerkzeug) | 2 | 7 | [Package](dist/macos/macos.afinfo-2.kbcard) |
| ▣ Agent Authority | 1 | 2 | [Package](dist/macos/macos.de.agentauthority.observer-1.kbcard) |
| ▣ ALCOM | 1 | 1 | [Package](dist/macos/macos.com.anatawa12.vrc-get-gui-1.kbcard) |
| ▣ Android Studio | 1 | 2 | [Package](dist/macos/macos.com.google.android.studio-1.kbcard) |
| ▣ Antigravity IDE | 1 | 2 | [Package](dist/macos/macos.com.google.antigravity-ide-1.kbcard) |
| ▣ AnyTrans | 1 | 1 | [Package](dist/macos/macos.com.imobie.anytrans-1.kbcard) |
| ▣ Archivierungsprogramm | 1 | 5 | [Package](dist/macos/macos.com.apple.archiveutility-1.kbcard) |
| ▣ Audacity 4 | 2 | 2 | [Package](dist/macos/macos.org.audacityteam.audacity4-2.kbcard) |
| ▣ Audio MIDI Setup | 2 | 1 | [Package](dist/macos/macos.com.apple.audio.audiomidisetup-2.kbcard) |
| ▣ Autodesk Fusion 360 | 1 | 1 | [Package](dist/macos/macos.com.autodesk.fusion360-1.kbcard) |
| ▣ Automator | 1 | 3 | [Package](dist/macos/macos.com.apple.automator-1.kbcard) |
| ⌘ base64 (Systemwerkzeug) | 2 | 4 | [Package](dist/macos/macos.base64-2.kbcard) |
| ▣ beaTunes5 | 2 | 1 | [Package](dist/macos/macos.com.tagtraum.beatunes-2.kbcard) |
| ▣ Blender | 1 | 2 | [Package](dist/macos/macos.org.blenderfoundation.blender-1.kbcard) |
| ▣ Books | 1 | 1 | [Package](dist/macos/macos.com.apple.ibooksx.epub-1.kbcard) |
| ▣ Boop | 1 | 10 | [Package](dist/macos/macos.com.okatbest.boop-1.kbcard) |
| ▣ BOSS TONE STUDIO for RC | 1 | 2 | [Package](dist/macos/macos.jp.co.roland.boss-tone-studio-for-rc-1.kbcard) |
| ⌘ bzip2 (Systemwerkzeug) | 2 | 8 | [Package](dist/macos/macos.bzip2-2.kbcard) |
| ▣ Calendar | 2 | 28 | [Package](dist/macos/macos.com.apple.ical-2.kbcard) |
| ▣ CapCut | 1 | 3 | [Package](dist/macos/macos.com.lemon.lvoverseas-1.kbcard) |
| ▣ Carbon Copy Cloner | 1 | 1 | [Package](dist/macos/macos.com.bombich.ccc-1.kbcard) |
| ▣ Certificate Assistant | 2 | 1 | [Package](dist/macos/macos.com.apple.certificateassistant-2.kbcard) |
| ▣ Chess | 1 | 1 | [Package](dist/macos/macos.com.apple.chess-1.kbcard) |
| ⌘ cksum (Systemwerkzeug) | 1 | 1 | [Package](dist/macos/macos.cksum-1.kbcard) |
| ⌘ cmp (Systemwerkzeug) | 1 | 2 | [Package](dist/macos/macos.cmp-1.kbcard) |
| ▣ CodeCows | 1 | 1 | [Package](dist/macos/macos.de.zeezide.cows.codecows-1.kbcard) |
| ▣ CODEX | 1 | 1 | [Package](dist/macos/macos.com.wavesaudio.codex-1.kbcard) |
| ▣ ColorSync Utility | 2 | 3 | [Package](dist/macos/macos.com.apple.colorsyncutility-2.kbcard) |
| ⌘ comm (Systemwerkzeug) | 1 | 4 | [Package](dist/macos/macos.comm-1.kbcard) |
| ▣ Contacts | 2 | 120 | [Package](dist/macos/macos.com.apple.addressbook-2.kbcard) |
| ⌘ cp (Systemwerkzeug) | 2 | 7 | [Package](dist/macos/macos.cp-2.kbcard) |
| ▣ CR8 Sampler | 1 | 1 | [Package](dist/macos/macos.com.wavesaudio.cr8-sampler-1.kbcard) |
| ▣ CrossOver | 1 | 1 | [Package](dist/macos/macos.com.codeweavers.crossover-1.kbcard) |
| ▣ CueMix FX | 1 | 1 | [Package](dist/macos/macos.com.motu.cuemixfx-1.kbcard) |
| ▣ Cursor | 1 | 2 | [Package](dist/macos/macos.com.todesktop.230313mzl4w4u92-1.kbcard) |
| ⌘ cut (Systemwerkzeug) | 1 | 3 | [Package](dist/macos/macos.cut-1.kbcard) |
| ▣ DaVinci Resolve | 1 | 1 | [Package](dist/macos/macos.com.blackmagic-design.davinciresolvelite-1.kbcard) |
| ▣ Directory Utility | 3 | 2 | [Package](dist/macos/macos.com.apple.directoryutility-3.kbcard) |
| ▣ Disk Utility | 1 | 1 | [Package](dist/macos/macos.com.apple.diskutility-1.kbcard) |
| ⌘ ditto (Systemwerkzeug) | 2 | 11 | [Package](dist/macos/macos.ditto-2.kbcard) |
| ▣ djay Pro | 1 | 1 | [Package](dist/macos/macos.com.algoriddim.djay-iphone-free-1.kbcard) |
| ⌘ du (Systemwerkzeug) | 1 | 2 | [Package](dist/macos/macos.du-1.kbcard) |
| ▣ Electric Grand 80 | 1 | 1 | [Package](dist/macos/macos.com.wavesaudio.electric-grand-80-1.kbcard) |
| ▣ Electric88 | 1 | 1 | [Package](dist/macos/macos.com.wavesaudio.electric88-1.kbcard) |
| ▣ Electric200 | 1 | 1 | [Package](dist/macos/macos.com.wavesaudio.electric200-1.kbcard) |
| ▣ Element | 1 | 1 | [Package](dist/macos/macos.com.wavesaudio.element-1.kbcard) |
| ▣ Eos Family Welcome Screen | 1 | 1 | [Package](dist/macos/macos.com.etc.eoswelcomescreen-1.kbcard) |
| ▣ EZmix | 1 | 1 | [Package](dist/macos/macos.com.toontrack.ezmixhost-1.kbcard) |
| ⌘ file (Systemwerkzeug) | 2 | 5 | [Package](dist/macos/macos.file-2.kbcard) |
| ▣ Finder | 2 | 33 | [Package](dist/macos/macos.com.apple.finder-2.kbcard) |
| ▣ FL Studio 20 | 1 | 1 | [Package](dist/macos/macos.com.image-line.flstudio-1.kbcard) |
| ▣ Flow Motion | 1 | 1 | [Package](dist/macos/macos.com.wavesaudio.flow-motion-1.kbcard) |
| ▣ Font Book | 2 | 4 | [Package](dist/macos/macos.com.apple.fontbook-2.kbcard) |
| ▣ Fotos (PhotoKit) | 1 | 12 | [Package](dist/macos/macos.com.apple.photos.photokit-1.kbcard) |
| ▣ GarageBand | 1 | 1 | [Package](dist/macos/macos.com.apple.garageband10-1.kbcard) |
| ▣ GitHub Desktop | 1 | 1 | [Package](dist/macos/macos.com.github.githubclient-1.kbcard) |
| ▣ Grand Rhapsody | 1 | 1 | [Package](dist/macos/macos.com.wavesaudio.grand-rhapsody-1.kbcard) |
| ▣ Grapher | 1 | 1 | [Package](dist/macos/macos.com.apple.grapher-1.kbcard) |
| ⌘ grep (Systemwerkzeug) | 1 | 9 | [Package](dist/macos/macos.grep-1.kbcard) |
| ▣ GTR 3.5 | 1 | 1 | [Package](dist/macos/macos.com.wavesaudio.gtr-3.5-1.kbcard) |
| ▣ GTRSolo 3.5 | 1 | 1 | [Package](dist/macos/macos.com.wavesaudio.gtrsolo-3.5-1.kbcard) |
| ⌘ gzip (Systemwerkzeug) | 2 | 11 | [Package](dist/macos/macos.gzip-2.kbcard) |
| ⌘ head (Systemwerkzeug) | 1 | 2 | [Package](dist/macos/macos.head-1.kbcard) |
| ▣ Heat Up 3 | 1 | 1 | [Package](dist/macos/macos.com.initialaudio.heatup3-1.kbcard) |
| ▣ HTML5 and CSS QuickLook Guide | 1 | 1 | [Package](dist/macos/macos.com.appomator.aom000712-1.kbcard) |
| ▣ Hybrid | 1 | 1 | [Package](dist/macos/macos.com.hybrid.standalone-1.kbcard) |
| ▣ Hype4 | 1 | 1 | [Package](dist/macos/macos.com.tumult.hype4-1.kbcard) |
| ▣ iControls Pro Mapper | 1 | 1 | [Package](dist/macos/macos.com.landjunge.icontrolspromapper-1.kbcard) |
| ⌘ iconutil (Systemwerkzeug) | 2 | 2 | [Package](dist/macos/macos.iconutil-2.kbcard) |
| ⌘ iconv (Systemwerkzeug) | 2 | 6 | [Package](dist/macos/macos.iconv-2.kbcard) |
| ▣ IDLE | 1 | 1 | [Package](dist/macos/macos.org.python.idle-1.kbcard) |
| ▣ Image Events | 1 | 8 | [Package](dist/macos/macos.com.apple.imageevents-1.kbcard) |
| ▣ Image Events (Dateien via sips) | 1 | 12 | [Package](dist/macos/macos.com.apple.imageevents.files-1.kbcard) |
| ▣ iMazing | 1 | 1 | [Package](dist/macos/macos.com.digidna.imazing3mac-1.kbcard) |
| ▣ iMovie | 1 | 1 | [Package](dist/macos/macos.com.apple.imovieapp-1.kbcard) |
| ▣ Installer | 2 | 3 | [Package](dist/macos/macos.com.apple.installer-2.kbcard) |
| ▣ IntroMate | 1 | 1 | [Package](dist/macos/macos.de.totalmotion.intromatemac-1.kbcard) |
| ▣ iTerm | 1 | 1 | [Package](dist/macos/macos.com.googlecode.iterm2-1.kbcard) |
| ▣ iZotope RX 12 Audio Editor | 1 | 1 | [Package](dist/macos/macos.com.izotope.rx12-1.kbcard) |
| ⌘ join (Systemwerkzeug) | 1 | 4 | [Package](dist/macos/macos.join-1.kbcard) |
| ▣ Keka | 1 | 2 | [Package](dist/macos/macos.com.aone.keka-1.kbcard) |
| ▣ KieselWesen | 1 | 1 | [Package](dist/macos/macos.de.netzwerkpunkt.kieselwesen-1.kbcard) |
| ▣ Lexikon | 2 | 1 | [Package](dist/macos/macos.com.apple.dictionary-2.kbcard) |
| ▣ Logic Pro (Kurzbefehle) | 2 | 3 | [Package](dist/macos/macos.com.apple.logic10.keys-2.kbcard) |
| ▣ Logic Pro (offenes Projekt) | 9 | 51 | [Package](dist/macos/macos.com.apple.logic10.live-9.kbcard) |
| ▣ Logic Pro (Projektdateien) | 2 | 7 | [Package](dist/macos/macos.com.apple.logic10.project-2.kbcard) |
| ▣ LyricsX | 1 | 1 | [Package](dist/macos/macos.ddddxxx.lyricsx-1.kbcard) |
| ▣ Mail | 1 | 12 | [Package](dist/macos/macos.com.apple.mail-1.kbcard) |
| ▣ MAMP | 1 | 1 | [Package](dist/macos/macos.de.appsolute.mamp-1.kbcard) |
| ⌘ md5 (Systemwerkzeug) | 2 | 4 | [Package](dist/macos/macos.md5-2.kbcard) |
| ▣ Motion Designer | 1 | 1 | [Package](dist/macos/macos.de.totalmotion.motiondesigner-1.kbcard) |
| ▣ MovieMator Video Editor | 1 | 1 | [Package](dist/macos/macos.com.macvideostudio.moviemator-free-1.kbcard) |
| ▣ MPC Beats | 1 | 1 | [Package](dist/macos/macos.com.akaipro.mpc-1.kbcard) |
| ▣ MPC Expansion Builder | 1 | 1 | [Package](dist/macos/macos.com.akaipro.mpcv.expansionbuilder-1.kbcard) |
| ▣ Music | 1 | 57 | [Package](dist/macos/macos.com.apple.music-1.kbcard) |
| ⌘ mv (Systemwerkzeug) | 2 | 4 | [Package](dist/macos/macos.mv-2.kbcard) |
| ▣ Mylio | 1 | 1 | [Package](dist/macos/macos.mylollc.mylio-1.kbcard) |
| ▣ Notability | 1 | 1 | [Package](dist/macos/macos.com.gingerlabs.notability-1.kbcard) |
| ▣ Notes | 2 | 20 | [Package](dist/macos/macos.com.apple.notes-2.kbcard) |
| ▣ Notes (Textnotizen) | 4 | 18 | [Package](dist/macos/macos.com.apple.notes.text-4.kbcard) |
| ▣ OrbStack | 1 | 1 | [Package](dist/macos/macos.dev.kdrag0n.macvirt-1.kbcard) |
| ▣ OVox | 1 | 1 | [Package](dist/macos/macos.com.wavesaudio.ovox-1.kbcard) |
| ⌘ paste (Systemwerkzeug) | 1 | 3 | [Package](dist/macos/macos.paste-1.kbcard) |
| ▣ Photos | 1 | 12 | [Package](dist/macos/macos.com.apple.photos-1.kbcard) |
| ⌘ plutil (Systemwerkzeug) | 2 | 24 | [Package](dist/macos/macos.plutil-2.kbcard) |
| ▣ Print Center (Druckzentrum) | 2 | 1 | [Package](dist/macos/macos.com.apple.printcenter-2.kbcard) |
| ▣ PRS Archon | 1 | 1 | [Package](dist/macos/macos.com.wavesaudio.prs-archon-1.kbcard) |
| ▣ PRS Dallas | 1 | 1 | [Package](dist/macos/macos.com.wavesaudio.prs-dallas-1.kbcard) |
| ▣ PRS V9 | 1 | 1 | [Package](dist/macos/macos.com.wavesaudio.prs-v9-1.kbcard) |
| ▣ QLMarkdown | 1 | 1 | [Package](dist/macos/macos.org.sbarex.qlmarkdown-1.kbcard) |
| ▣ QuickTime Player | 1 | 4 | [Package](dist/macos/macos.com.apple.quicktimeplayerx-1.kbcard) |
| ▣ Reminders | 2 | 36 | [Package](dist/macos/macos.com.apple.reminders-2.kbcard) |
| ▣ RODE Central | 1 | 1 | [Package](dist/macos/macos.com.rode.rodecentral-1.kbcard) |
| ▣ Safari | 1 | 7 | [Package](dist/macos/macos.com.apple.safari-1.kbcard) |
| ▣ Safari (Tabs) | 1 | 7 | [Package](dist/macos/macos.com.apple.safari.tabs-1.kbcard) |
| ⌘ say (Systemwerkzeug) | 2 | 12 | [Package](dist/macos/macos.say-2.kbcard) |
| ▣ Shapr3D | 1 | 1 | [Package](dist/macos/macos.com.shapr3d.shapr-1.kbcard) |
| ⌘ shasum (Systemwerkzeug) | 3 | 8 | [Package](dist/macos/macos.shasum-3.kbcard) |
| ▣ Shortcuts | 3 | 6 | [Package](dist/macos/macos.com.apple.shortcuts-3.kbcard) |
| ▣ Simulator | 2 | 3 | [Package](dist/macos/macos.com.apple.iphonesimulator-2.kbcard) |
| ⌘ sips (Systemwerkzeug) | 2 | 43 | [Package](dist/macos/macos.sips-2.kbcard) |
| ⌘ sort (Systemwerkzeug) | 1 | 6 | [Package](dist/macos/macos.sort-1.kbcard) |
| ⌘ split (Systemwerkzeug) | 2 | 7 | [Package](dist/macos/macos.split-2.kbcard) |
| ▣ Spotlight | 1 | 2 | [Package](dist/macos/macos.com.apple.spotlight-1.kbcard) |
| ⌘ stat (Systemwerkzeug) | 2 | 9 | [Package](dist/macos/macos.stat-2.kbcard) |
| ▣ Stickies | 1 | 2 | [Package](dist/macos/macos.com.apple.stickies-1.kbcard) |
| ▣ Studio One 7 | 1 | 2 | [Package](dist/macos/macos.com.presonus.studioone2-1.kbcard) |
| ▣ StudioVerse Instruments | 1 | 1 | [Package](dist/macos/macos.com.wavesaudio.studioverse-instruments-1.kbcard) |
| ▣ Suspicious Package | 1 | 1 | [Package](dist/macos/macos.com.mothersruin.suspiciouspackageapp-1.kbcard) |
| ▣ Swift Playground | 1 | 4 | [Package](dist/macos/macos.com.apple.playgroundsmac-1.kbcard) |
| ▣ System Events | 2 | 177 | [Package](dist/macos/macos.com.apple.systemevents-2.kbcard) |
| ▣ System Information | 2 | 6 | [Package](dist/macos/macos.com.apple.systemprofiler-2.kbcard) |
| ▣ System Settings | 1 | 2 | [Package](dist/macos/macos.com.apple.systempreferences-1.kbcard) |
| ▣ TabifyIndents | 1 | 6 | [Package](dist/macos/macos.net.homeunix.hio.app.tabifyindents-1.kbcard) |
| ⌘ tail (Systemwerkzeug) | 1 | 3 | [Package](dist/macos/macos.tail-1.kbcard) |
| ▣ Terminal | 1 | 5 | [Package](dist/macos/macos.com.apple.terminal-1.kbcard) |
| ▣ TextEdit | 1 | 6 | [Package](dist/macos/macos.com.apple.textedit-1.kbcard) |
| ⌘ textutil (Systemwerkzeug) | 2 | 1 | [Package](dist/macos/macos.textutil-2.kbcard) |
| ⌘ textutil (Systemwerkzeug) | 2 | 36 | [Package](dist/macos/macos.textutil.documents-2.kbcard) |
| ⌘ tiffutil (Systemwerkzeug) | 2 | 9 | [Package](dist/macos/macos.tiffutil-2.kbcard) |
| ▣ Time Machine | 1 | 1 | [Package](dist/macos/macos.com.apple.backup.launcher-1.kbcard) |
| ▣ Turtle Beach | 1 | 12 | [Package](dist/macos/macos.com.turtlebeach.efahformac-1.kbcard) |
| ▣ TV | 1 | 24 | [Package](dist/macos/macos.com.apple.tv-1.kbcard) |
| ▣ Ulysses | 1 | 2 | [Package](dist/macos/macos.com.ulyssesapp.mac-1.kbcard) |
| ⌘ uniq (Systemwerkzeug) | 1 | 5 | [Package](dist/macos/macos.uniq-1.kbcard) |
| ▣ Unity | 1 | 3 | [Package](dist/macos/macos.com.unity3d.unityeditor5.x-1.kbcard) |
| ▣ Unity Hub | 1 | 1 | [Package](dist/macos/macos.com.unity3d.unityhub-1.kbcard) |
| ▣ UNO Synth Pro Editor | 1 | 1 | [Package](dist/macos/macos.com.ikmultimedia.unosynthproeditor-1.kbcard) |
| ⌘ unzip (Systemwerkzeug) | 2 | 14 | [Package](dist/macos/macos.unzip-2.kbcard) |
| ▣ Velvet | 1 | 1 | [Package](dist/macos/macos.com.velvet.standalone-1.kbcard) |
| ▣ VideoEraser | 1 | 1 | [Package](dist/macos/macos.polymath.shortvideomaker-1.kbcard) |
| ▣ Visual Studio Code | 1 | 2 | [Package](dist/macos/macos.com.microsoft.vscode-1.kbcard) |
| ▣ VLC | 1 | 1 | [Package](dist/macos/macos.org.videolan.vlc-1.kbcard) |
| ▣ VMware Fusion | 1 | 1 | [Package](dist/macos/macos.com.vmware.fusion-1.kbcard) |
| ▣ Vorschau | 2 | 6 | [Package](dist/macos/macos.com.apple.preview-2.kbcard) |
| ⌘ wc (Systemwerkzeug) | 1 | 5 | [Package](dist/macos/macos.wc-1.kbcard) |
| ▣ Wireless Diagnostics | 2 | 1 | [Package](dist/macos/macos.com.apple.wifi.diagnostics-2.kbcard) |
| ▣ XCFormat | 1 | 2 | [Package](dist/macos/macos.com.sugarmo.xcformat-1.kbcard) |
| ▣ Xcode | 2 | 5 | [Package](dist/macos/macos.com.apple.dt.xcode-2.kbcard) |
| ⌘ xmllint (Systemwerkzeug) | 1 | 4 | [Package](dist/macos/macos.xmllint-1.kbcard) |

</details>

<details>
<summary>🪟 Windows – 4 cards</summary>

| Card | Version | Actions | Package |
| --- | ---: | ---: | --- |
| 🪟 Windows Calculator | 1 | 7 | [Package](dist/windows/windows.microsoft.windowscalculator-1.kbcard) |
| 🪟 Windows Explorer | 1 | 8 | [Package](dist/windows/windows.microsoft.windows.explorer-1.kbcard) |
| 🪟 Windows Notepad | 1 | 2 | [Package](dist/windows/windows.microsoft.windowsnotepad-1.kbcard) |
| 🪟 Windows Paint | 1 | 6 | [Package](dist/windows/windows.microsoft.paint-1.kbcard) |

</details>

### 🐧 Linux

No Linux card packages have been published in this source state.

### 🌐 Websites (cross-platform)

The following card areas are at different stages of development and verification.

[Alibaba](sites/alibaba/) · [AliExpress](sites/aliexpress/) · [Amazon](sites/amazon/) · [Back Market](sites/backmarket/) · [buyZOXS](sites/buyzoxs/) · [Discord](sites/discord/) · [eBay](sites/ebay/) · [Facebook](sites/facebook/) · [GitHub](sites/github/) · [Instagram](sites/instagram/) · [Kleinanzeigen](sites/kleinanzeigen/) · [LapStore](sites/lapstore/) · [LinkedIn](sites/linkedin/) · [OpenRouter](sites/openrouter/) · [Quoka](sites/quoka/) · [Rebuy](sites/rebuy/) · [Reddit](sites/reddit/) · [Refurbed](sites/refurbed/) · [Reverb](sites/reverb/) · [Suno](sites/suno/) · [Telegram](sites/telegram/) · [TikTok](sites/tiktok/) · [YouTube](sites/youtube/). The shared [offers](sites/angebote/) area complements the marketplaces. A template's presence does not establish full live acceptance.

## Installation and first steps

Python 3.11 or later and `ssh-keygen` for catalogue signatures. The source includes the CLI and card packages; it is not a ready-made desktop installer. The optional Apple Events integration uses the public adapter revision pinned in [pyproject.toml](pyproject.toml). Existing evidence remains bound to the adapter version originally tested.

```sh
uv venv -p 3.11 build/venv
uv pip install -p build/venv/bin/python -e ".[apple]"
build/venv/bin/python -m appatlas --help
```

## Documentation and contributions

- [Card format and import interface](docs/IMPORT-INTERFACE.md)
- [Card standard](docs/CARD-STANDARD.md)
- [Detailed technical reference and previous test evidence (German)](README-TECHNICAL.de.md)
- [KiraBridge Family](https://github.com/landjunge/KiraBridge-Family#readme)

New cards, ideas, practical tests, bug reports and development contributions are welcome. [Tasks and issues](https://github.com/landjunge/KiraBridge-App-Atlas/issues).

## License

**Netzwerkpunkt Personal Use License 1.0 — custom source-available terms.**

Private, non-business use is free, including installation, private modifications and private self-hosting. Internal business or professional use, resale and paid services require prior written permission or a separate license. No general redistribution permission is granted.

See the [full German license and English translation](LICENSE); the German text governs. This is not a standard open-source license. Previously granted historical rights remain intact.
