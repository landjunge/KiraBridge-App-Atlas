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

## Logic starten, öffnen, schließen (24.12.2026, je einmal gemessen)

Nur über Logics Standard-Skriptbefehle und `open`, ohne Bildschirmsteuerung.

| Schritt | Beobachtung |
| --- | --- |
| `open -g -a` ohne Datei | nach 7,8 s antwortet Logic; in 60 s kein Dokument und kein per Skript sichtbares Fenster |
| `open -g -a` mit Projekt, Logic läuft | Dokument nach 13,2 s beim ersten, 1,9 s beim zweiten Mal |
| Kaltstart mit Projekt | Dokument nach 47,0 s |
| Speichern | `command.save` mit Ziel über den Dokumentnamen; danach `modified` = false |
| Schließen | `command.close` (kein Parameter `saving`); vorher `modified` prüfen |
| Beenden | `command.quit` ohne offene Dokumente, 1,4 bis 1,5 s |

Regeln für einen Bot: `documents` allein genügt nicht (nach einem abgebrochenen Schließen meldete
Logic keine Dokumente, obwohl ein Projektfenster offen war), deshalb zusätzlich die Fenster prüfen; bei `modified` = true nichts schließen, sondern
fragen; das Dokument über seinen Namen ansprechen (ein Index wird für Änderungen abgelehnt);
auf das erwartete Dokument warten statt auf eine feste Zeit (mindestens 90 s Geduld).

Offen: ob beim Start ohne Datei ein Projektwähler erscheint (braucht den Bildschirm) und was
die gespeicherte Einstellung `startupAction` = 6 bedeutet.

## Durchlauf mit neuem Projekt (24.12.2026, je einmal)

Bildschirmsteuerung (Hintergrund) für „Ablage > Neu“, 3 leere Audiospuren und Schließen; der
Name im Speicherdialog wurde von Hand eingegeben, weil Hintergrundtippen dort gesperrt ist.

- Gespeichert von Logic Pro 12.2 (6644). Alle sieben Funktionen bestanden (0,2 bis 1,0 ms),
  die Dateien blieben dabei unverändert. 120 BPM, 4/4, C-Dur und `Audio 1` bis `Audio 3`
  entsprechen der Anzeige; die Abtastrate (48000) wurde nicht am Bildschirm gegengelesen.
- Zusätzlich an einer Kopie der Werksvorlage „Songwriter“: angezeigte Nummern 1 bis 5 und
  Namen gleich der Datei-Lesung. Spurstapel und ausgeblendete Spuren sind nicht geprüft.
- Mixer über den Knopf in der Steuerungsleiste geöffnet; Lautstärke (0,0 dB) und Panorama
  (+63) dort sichtbar. Dafür hat Atlas keinen Ausführer und keine Funktion.
- Schließen ohne Rückfrage, erneut geöffnet nach 1,3 s, `modified` = false, danach beendet.
- Nicht geprüft: Editor, Instrument/Patch, Control Surface.

Andere Projekte lesen Lautstärke und Panorama live über die Bedienungshilfen, etwa
`MongLong0214/logic-pro-mcp` (MIT; laut README an Logic 13.0 qualifiziert). Nicht
installiert und nicht erprobt. Die Dateistruktur beschreibt ebenso
<https://miyagawa.co/blog/logic-projectdata> (Logic 12.4).

## Steuerwege: virtueller Mackie Control (24.12.2026, je einmal)

`scripts/logic_mcu_probe.py` legt per CoreMIDI zwei virtuelle Ports („Atlas MCU“) an; Transport
und Aufnahme sind darin gesperrt. Logic 12.2 erkannte das Gerät selbst und legte es als
„Mackie Control“ an. An einer eigenen Kopie der Vorlage „Songwriter“, nichts abgespielt.

| Funktion | Erste Rückmeldung | Rücklesen |
| --- | --- | --- |
| Spurnamen (gekürzt auf 6 Zeichen) und Fader aller 8 Kanäle | sofort | Anzeige |
| Fader setzen (Kanal 2) | 48 ms | Echo 9990 bei 10000, −5,8 dB; Fader in der Anzeige bewegt |
| Pan per V-Pot | 3 bis 8 ms | LCD +3 und −4; Regler in der Anzeige gedreht |
| Mute, Solo, Auswahl | 24 bis 26 ms | LEDs und Anzeige |
| Ansicht Pan / Spur / Instrument | 21 bis 33 ms | LCD; Instrumentansicht nennt `DrmKit`, `Piano` |
| Kanalfenster um eins verschieben | 26 bis 34 ms | LCD |

Die Zeiten sind die erste MIDI-Antwort nach dem Senden, nicht die Bestätigung des Werts.

Zu beachten: Ein bereits eingerichtetes Gerät (hier „MCU Pro“) verschiebt das neue um 8 Kanäle
(Faderbank-Versatz, von Hand auf 0 gestellt). Befehle wirken je nach gewählter Ansicht
anders (ein V-Pot-Befehl blieb wirkungslos), deshalb vorher das LCD lesen. Die
Einstellungsdatei `com.apple.logic.pro.cs` wurde vorher gesichert und nach dem Beenden
byte-gleich wiederhergestellt.

**Vergleich Bedienungshilfen:** Spurköpfe und Regler sind sichtbar, Pan und Lautstärke lassen
sich laut KiraBridge (`logic_control.py`) nur schrittweise ändern; Menüs gingen, Aufklappmenüs
und das Tippen im Speicherdialog nicht. Latenz hier nicht messbar.

**Vorhandene Route:** KiraBridge hat denselben Weg bereits (`mcu.py`, `midi_mcu_bank.py`,
Portpaare „KiraBridge MCU“, XT 1–3); dort weiterbauen, nicht in Atlas doppeln.

**Netzwerk:** Logic hört auf UDP 7000 und einem TCP-Port. Nicht erprobt; ein dokumentiertes
offenes Protokoll wurde nicht gefunden (TouchOSC und Logic Remote richten sich selbst ein).

**Offen:** Instrument wechseln, Spur anlegen/umbenennen, 16 und mehr Kanäle (XT oder
Bankwechsel um 8), Plug-in-Parameter, Editor, OSC.

### Mehr als 8 Kanäle (Kopie „Hip Hop“, 34 Spuren laut Datei)

- Mit Versatz 8 zeigte das Gerät die Kanäle ab 9; „Bank rechts“ rückte nur um 2 weiter, weil
  dort mit `Output` und `Master` das Ende erreicht war; „Bank links“ ging zurück (26 bis 36 ms).
  Kanäle deshalb über den LCD-Namen zuordnen, nicht durch Rechnen mit der Bankgröße.
- Fader auf Kanal 2 des verschobenen Fensters: 52 ms, −7,6 dB; nach „Bank links“ steht derselbe
  Wert auf dem erwarteten Kanal. Nicht am Bildschirm gegengelesen.
- Ein zweites Drücken von „Spur“ zeigt den Kanalzug eines einzelnen Kanals mit Volume, Pan,
  Instrument (`DMD`) und Inserts (`Comprs`, `Ovrdrv`).
- Die Ansicht endete vor 34 Spuren, weil der Stapel „Trap Heat“ eingeklappt war (siehe unten).

### Restliche Funktionen (24.12.2026, je einmal, an eigenen Kopien)

| Funktion | Weg | Ergebnis | Rücklesen |
| --- | --- | --- | --- |
| Spur duplizieren/anlegen | Menü `Spur > Neue Spur für Software-Instrument` | ging | Anzeige, LCD (`Inst 3`), Projektdatei |
| Spur umbenennen | Menü `Spur > Spur umbenennen`, Feld über Bedienungshilfen, dann andere Spur anklicken | ging; Return allein schloss das Feld nicht | Anzeige, LCD, Projektdatei |
| Instrument wechseln | MCU Instrumentansicht: V-Pot drehen, V-Pot drücken | `Piano` → `Bass` | Kanalzug am Bildschirm |
| Plug-in-Parameter | MCU nach dem Laden: V-Pot drehen (`Tone` 100 → 90 %), 5 ms | ging | nur LCD |
| EQ-Ansicht | MCU | zeigt Frequenzen | nur LCD |
| Editor ein-/ausblenden | Menü `Ansicht > Editor` | ging | Anzeige |
| Spurstapel erzeugen | Menü und Dialog | **nicht belegt**: Dialog bestätigt, kein Stapel sichtbar | Anzeige |

**Eingeklappte Stapel:** Am Bildschirm standen Spur 1 und 27 bis 34. `track_list` lieferte alle
34 mit denselben Nummern. MCU zeigt nur die sichtbaren Spuren (plus Aux, Output, Master).
Für die vollständige Liste ist die Projektdatei der richtige Weg.

**Start:** Ein Hinweisfenster (nicht verfügbares Plug-in, geänderte MIDI-Ports) kann beim Öffnen
alle Menübefehle sperren; erst „Weiter“, dann arbeiten. Das Setup-Fenster öffnet sich bei einem
neuen Gerät von selbst.

**OSC:** Nicht erprobt. Apples Seite „OSC message paths“ ließ sich nicht laden (nur
Inhaltsverzeichnis); ein offenes Protokoll ohne Registrierung ist damit unbelegt.

**Offen:** OSC, Spurstapel, ausgeblendete Spuren, Regionen im Editor bearbeiten, mehr als ein
MCU-Gerät (XT).

### Zweite Runde (24.12.2026): 16 Kanäle, ausgeblendete Spuren, Stapel

Maschinenlesbar in `docs/contracts/logic-control-routes-v1.json` (`kb-logicroutes/1`).

- MCU und Extender (`logic_mcu_probe.py <ordner> 2`) erkannte Logic selbst. Mit Versatz 0 (XT)
  und 8 (MCU) standen 16 aufeinanderfolgende Kanäle gleichzeitig da. Fader auf beiden (42 bis
  57 ms) und Pan auf dem XT (12 ms); XT am Bildschirm gegengelesen.
- `Spur > Spurstapel reduzieren` **löst den Stapel auf** (34 → 33 Spuren in der Datei), es
  klappt ihn nicht ein. Ein oben beschriebener Versuch mit diesem Titel ist so zu lesen.
- Ausgeblendete Spuren verschwinden vom Controller; die Datei enthält sie mit den Nummern, die
  Logic anzeigt. Nach „Alle Spuren einblenden“ waren sie wieder da.
- Der Editor-Reiter „Notation“ ließ sich über die Bedienungshilfen wählen.
- Testvorlage „Hip Hop“: ohne `ChromaGlow`, das auf Intel den M1-Hinweis auslöst (den bringt
  „Songwriter“ mit).

### Automation (24.12.2026, abgebrochen)

An einer eigenen Kopie von „05 Multi-Track Stereo Production“ (25 Audiospuren, keine Regionen
sichtbar): `Mix > Automation einblenden` ging; je Spur standen Modus `Read`, Parameter
`Main: 7 = Volume` und `+0,0 dB` da. `Mix > Spurautomation erstellen > 1 Automationspunkt für
sichtbaren Parameter erstellen` war im Hintergrund gesperrt (Ursache nicht geklärt). Vor dem
Test der Ereignisliste (Ctrl-Cmd-E) meldete das Werkzeug einen offenen Systemdialog mit
Nutzereingabe, danach war Logic beendet. Nichts wurde angelegt oder gespeichert.

### Automation (24.12.2026, zweiter Lauf, je einmal)

Eigene Kopie von „05 Multi-Track Stereo Production“, nichts abgespielt, keine Noten.

- `Mix > Automation einblenden`, dann `… > 1 Automationspunkt für sichtbaren Parameter erstellen`:
  ein Volume-Punkt auf Spur 1 bei `1 1 1 1`, Wert 90 (0,0 dB).
- Ctrl-Cmd-E öffnet die Ereignisliste: Position, Nummer (7 Volume, 10 Pan), Wert, Name.
- Jedes Drücken auf einen Regler der Zeile ändert das Feld um 1. So auf `5 1 1 1` und 87 gebracht.
- Speichern, Beenden, Neuöffnen: Volume-Punkt unverändert. Danach Nummer auf 10 (Pan),
  erneut gespeichert und neu geöffnet: unverändert.
- Nicht erreicht: ein zweiter Punkt, Plug-in-Parameter, Schreibmodi (bräuchten Wiedergabe).

## Retro Synth: Parameter per Skript

Vertrag `docs/contracts/logic-retro-synth-v1.json`, Aufruf `scripts/logic_synth.py` (`list`, `get`, `set`).
Voraussetzungen: Retro-Synth-Fenster in der Ansicht „Regler“ offen, Bedienungshilfen-Zugriff
für das aufrufende Programm, Projektname beginnt mit `Atlas-` (sonst `--project NAME`).

- Je Modus gelesen: Sync 65, FM 66, Analog 66, Table 69 Parameter (79 verschiedene), etwa 1,5 s.
- 47 Zahlenregler: beide Grenzwerte angefahren, alter Wert wiederhergestellt.
- Ein geschriebener Reglerwert bewegt nur einen Rastschritt; das Skript läuft schrittweise.
- Pulsbreiten laufen rückwärts, Zeiten wechseln in der Anzeige zwischen ms und s.
- Auswahlmenüs (auch der Oszillator-Typ) sind lesbar, aber nicht setzbar.
- Der virtuelle Mackie-Controller erreicht 32 Parameter; Cutoff und Resonance fehlen dort.
- Feste CoreMIDI-Kennung: nach Logic-Neustart einmal wiedererkannt. Zwei gleichzeitig
  laufende Controller erzeugen dagegen ein zweites Gerät.

## Leere Mehrspur-Vorlage

Datei `templates/logic/atlas-multitrack-empty.mid`, erzeugt von `scripts/logic_midi_template.py`.
Sieben Spuren (Bass, Akkorde, Pad, Lead, Arp, Pluck, FX), keine Noten.

- Ohne jedes Ereignis importiert Logic keine Spur; daher je Spur Controller 119 = 0.
- Richtiger Weg: Logic starten, leeres Projekt mit Instrumentenspur laden, warten bis die Spur da ist,
  dann Ablage > Importieren > MIDI-Datei. Voraussetzungen stehen in den Routen `project_start`, `midi_import`.
- Ergebnis am 24.12.: 7 neue Spuren; umbenannt nach Rolle, Retro Synth im Mixer für alle sieben
  markierten Kanäle geladen, leere Startspur entfernt.
- Gespeichert als `~/Music/Logic/Atlas-Mehrspur-RetroSynth.logicx`. Frisch geöffnet: 46 s bis alle
  Spurköpfe da sind; Dateiadapter liest 120 BPM, 4/4, 7 Spuren (Bass, Akkorde, Pad, Lead, Arp, Pluck, FX),
  keine fehlenden Dateien.
- Zu beachten: die Effekte der von Logic geladenen Patches bleiben auf den Kanälen.
- Apple-Doku (ältere Fassung 9.1.6/10.2.1) nennt für den Import ins offene Projekt nur Bereiche;
  Logic 12.2 legte hier Spuren an.
- Tastenfolgen nie tippen, bevor das Namensfeld sichtbar ist: die Buchstaben laufen sonst als Befehle.
