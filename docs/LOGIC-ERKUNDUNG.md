# Logic Pro: erste Erkundung (24.12.2026)

Logic Pro 12.2 (6644). Die laufende App wurde nicht angefasst: kein Apple-Event, keine
Oberfläche, kein eigenes Projekt. Gelesen wurden die App-Datei und die mitgelieferten Vorlagen
und Demos. Nichts wurde abgespielt, erzeugt oder geändert. Noch keine Karte, keine Belege.

## Befund: direkter Dateiweg zu Projektdaten

Ein `.logicx`-Projekt ist ein Ordner. `Alternatives/000/MetaData.plist` enthält Angaben zum
Stand des letzten Sicherns, lesbar mit `plutil -extract <Schlüssel> raw -o - <Datei>`, ohne Logic.

| Angabe | Schlüssel | in 43 Werksprojekten |
| --- | --- | --- |
| Tempo | `BeatsPerMinute` | 43 |
| Tonart, Dur/Moll | `SongKey`, `SongGenderKey` | 43 |
| Taktart | `SongSignatureNumerator`, `SongSignatureDenominator` | 43 |
| Anzahl Spuren | `NumberOfTracks` | 43 |
| Abtastrate | `SampleRate` | 43 |
| benutzte Dateien | `AudioFiles`, `SamplerInstrumentsFiles`, `ImpulsResponsesFiles`, `VideoFiles` u. a. | je nach Projekt |

Gemessen an der Kopie eines Demoprojekts: rund 75 ms je Wert, ein fehlender Schlüssel endet mit
Status 1, die Datei blieb byte-gleich. Weitere Dateien: `Resources/ProjectInformation.plist`
(zuletzt gesichert mit, Variantennamen), `Resources/com.apple.musicapps.tags.plist`.

**Neue Funktion, die sich daraus ergibt:** Vollständigkeit eines Projekts prüfen (fehlen
benutzte Dateien?), auch über viele Projekte, ohne eines zu öffnen. An den Werksprojekten
gezählt: 5823 Verweise, 5818 mit festem Pfad, davon fehlt keiner. Die 5 relativen sind nicht
aufgelöst.

Grenzen: nicht gesicherte Änderungen stehen nicht darin; nur Alternative `000` betrachtet;
`ProjectData` (Spuren, Regionen, Noten) ist binär und wurde nicht ausgewertet.

## Weitere Wege (nicht erprobt)

| Weg | Befund | Einschätzung |
| --- | --- | --- |
| Skriptwörterbuch | nur Standardbefehle, Dokument und Fenster; keine Spuren, kein Transport | wenig Nutzen; würde das laufende Projekt lesen |
| URL-Schemata `logicpro://`, `applelogicpro://` | in der Info.plist, Befehle unbekannt | offen |
| Bedienoberflächen-Module (16, u. a. TouchOSC, Logic Control, HUI) | OSC bzw. MIDI, Einrichtung in Logic nötig | einziger erkennbarer Weg zu Transport und Mixer; verändert die laufende Sitzung, nur mit eigenem Testprojekt |
| Menüs und Tastenbefehle (Bedienungshilfen) | Atlas hat keinen Ausführer | offen |

## Gebaut: Karte `macos.com.apple.logic10.project`

Sechs lesende Funktionen (Tempo, Tonart, Takt, Spurzahl, Abtastrate, fehlende Dateien), je
einmal geprüft mit `scripts/logic_check.py` an selbst erzeugten Projektordnern (nur
`MetaData.plist`, XML und binär, ohne Musik). `plutil` las dieselben Werte als zweiter Leser.
Dass Logic die Schlüssel so schreibt, ist an den 43 Werksprojekten beobachtet, nicht durch
einen Speichervorgang in Logic geprüft.

Projekte mit mehreren Alternativen werden abgelehnt. Relative Dateiverweise gelten als
`unresolved`, nicht als fehlend. Steuerung (OSC/MIDI) bleibt offen und braucht eine eigene
Freigabe mit leerem Testprojekt.

## Version 2: Spurliste (Nummer und Name), 24.12.2026

`ProjectData` besteht aus Blöcken (36 Byte Kopf, Länge an Stelle 28). Spureinträge (`Trak`)
einer Sequenz (`MSeq`) verweisen auf Kanalzug-Objekte (`Envi`), die den Namen tragen. An den
Werksprojekten hat genau eine Sequenz außer dem Automationsordner `NumberOfTracks` Einträge
plus einen für den Ausgang. Gegenprobe ist diese von Logic selbst geschriebene Zahl.
Gemessen: 45 Projekte, Median 4 ms, höchstens 11 ms, 5 bis 165 Spuren.

Nicht belegt: dass Logic dieselbe Nummer anzeigt (keine Gegenprobe in der App); die Namen
haben keine zweite Quelle; das Format ist undokumentiert und kann sich mit jeder Version
ändern. Passt es nicht, wird abgelehnt.

## Offen, nicht erprobt

Während in Logic gearbeitet wird, wurde nichts an der laufenden App versucht: Jede dieser
Routen liest oder verändert das dort offene Projekt. Nötig sind Logic mit einem leeren
Testprojekt und eine Freigabe dafür.

| Ziel | Kandidat | Was fehlt |
| --- | --- | --- |
| Lautstärke, Panorama | Control Surface (Logic Control über virtuellen MIDI-Port); in den Dateien nicht zugeordnet | Testprojekt; Einrichtung der Surface ändert Logic-Einstellungen |
| Instrument, Patch | `AuCU`-Blöcke nennen Plug-ins, Zuordnung zum Kanalzug ungeklärt | zweite Quelle zum Gegenlesen |
| Mixer, Editor öffnen | Tastenbefehl oder Bedienungshilfen | ändert die Oberfläche; Atlas hat keinen Ausführer |
| Live-Spurliste | Bedienungshilfen oder Control Surface | Testprojekt |
