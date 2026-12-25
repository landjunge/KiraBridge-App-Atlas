# Logic-Steuerung: Stand der Abnahme (24.12.2026, Logic Pro 12.2, deutsch, Intel)

Geprüft an einem gespeicherten Projekt. 45 Aktionen (`cards/drafts/logic-live`, Belege in
`evidence/`, Lauf `scripts/logic_live_check.py`) sind über den Adapter `macos.logic.live` ausführbar:
tracks, mixer, transport, parameters, set_parameter, set_strip, set_bypass, insert_effect, remove_effect, add/rename/delete_track, automation_points, create/set/move/clear
(siehe Karte). dazu open_window, save_project, save_project_as, close_project,
open_project. Mit Sends/Routing 45 Aktionen: mit Transport/Markern/Regionen 45 von 45 auf einer Testkopie, Kanäle danach unverändert. KiraBridge braucht dafür den
Zweig `feat/logic-live-adapter`; installiert ist er nicht. Ob der installierte KiraBridge-Dienst die
Bedienungshilfen-Freigabe dafür hat, ist ungeprüft (getestet wurde aus einem Terminal).

| Funktion | Weg | Stand |
|---|---|---|
| Spuren (Nummer, Name, Fokus, Mute, Solo, Pegel) | `appatlas.logic_live tracks` | gelesen; nur sichtbare Köpfe; Typ, Stacks, ausgeblendete Spuren fehlen |
| Mixerzüge, Instrument, Effekt-Slots, Bypass, Automationsmodus | `logic_live mixer` | gelesen, Mixer muss offen sein; Sends nur als Vorhandensein |
| Transport, Takt, Tempo, Taktart, Offene Dialoge | `logic_live transport` | gelesen |
| Plug-in-Parameter lesen | `logic_write parameters`, `scripts/logic_controls.py` | Karten in `cards/synths/` |
| Parameter auf Zielwert (Rohwert) mit Vorschau und Rücklesen | `logic_write parameter` | belegt an Studio Horns; Retro Synth über `scripts/logic_synth.py` |
| Volume, Pan, Mute, Solo, Bypass setzen | `logic_write strip` | gesetzt, zurückgelesen, zurückgestellt |
| Übrige Zahlenregler je Instrument | Karten, `write_step` | eine Stufe hin und zurück |
| Auswahllisten und Schalter in der Regleransicht | | nur gelesen |
| Effekt anhängen und entfernen (Slot in Signalreihenfolge) | `logic_write.effect` | belegt mit Tape Delay; Verschieben und Ersetzen fehlen |
| Spur anlegen (Instrument), umbenennen, löschen | `logic_tracks` | belegt an neuer Testspur; Verschieben, Stacks, Duplizieren fehlen; bringt Logic nach vorn |
| Automationspunkte lesen, anlegen (Volume/Pan/Sends), Wert, Position, Leeren | `logic_automation` (Eventliste, Ctrl-Cmd-E) | belegt ohne Wiedergabe an Testspur; Plug-in-Parameter, einzelner Punkt löschen/anlegen, Kurven, Regionsautomation, Read/Touch/Latch/Write fehlen |
| Instrument laden | `logic_controls.py` (Kanalmenü) | belegt, ersetzt das Instrument des Testkanals |

Noch nicht begonnen: Neues Projekt/Vorlage/MIDI-Import, Spuren verschieben/duplizieren/Stacks, Presets,
Sends/Returns/I-O, Effekte verschieben/ersetzen, Regionen und Editoren,
Freeze/Bounce/Export, Dialogbehandlung. 

Grenzen: Omnisphere, Trilian, Keyscape melden Platzhalternamen. Hörprobe: keine.

Ein Absturz eines Testskripts hinterlässt eine Systemmeldung, die Logics Menüs sperrt, bis sie geschlossen ist.

## Speichern und Neuöffnen (Testkopie, 24.12.2026)

Nach Sichern, Schließen und Neuöffnen gleich: Spuren, Retro-Synth-Cutoff, Mute, Effektkette,
Automationspunkte. Volume und Pan bleiben auf einem Kanal ohne Controllerdaten erhalten; hat die Spur
Volume-/Pan-Daten in den Regionen, setzt Logic den Regler beim Laden wieder auf diese Werte.

## Zielidentität

- Gleichnamige Kanäle: Fenster öffnen und Parameter setzen lehnen ab (`channel_name_not_unique`), solange
  der Mixer offen ist. Bei geschlossenem Mixer ist das nicht prüfbar.
- Plug-in-Fenster mit „Link“ folgt der Spurauswahl (Titel wechselt); der Titel wird vor jeder Stufe geprüft.
- Spuren wählen über die Auswahl der Spurspalte. Der Knopf „Hat Fokus“ wirkt nicht auf andere Spuren;
  KiraBridges `select_track` nutzt diesen Knopf (nicht geändert, zu prüfen).
- Stumme oder soloierte Spuren tragen den Zusatz „, stumm“ in der Beschriftung.
- Spur löschen mit Regionen: Logic fragt nach; die Frage wird gemeldet, nicht beantwortet.

## Sends und Routing (24.12.2026)

add_send, set_send_level, set_send_mode, set_send_bypass, remove_send, set_output, set_input; `mixer`
liefert je Kanal sends (slot, bus, level_db, bypassed), output und input. Nach Sichern, Schließen und
Neuöffnen gleich: Send, Pegel, Modus, Umgehen, Ausgang, Aux-Kanäle.

- Sends waren vorher als Effekt mitgezählt (verschobene Slotnummern). Unterschieden wird am Öffnen-Knopf.
- Send-Pegel: ein Schreibzugriff bewegt eine Stufe (grob 2 dB weit unten, feiner nahe 0 dB); gesetzt wird
  die nächstliegende Stufe. Ab „Bus 10“ kürzt Logic die Beschriftung zu „B 10“.
- Ein Send/Ausgang auf einen unbenutzten Bus legt einen Aux an; er bleibt nach Entfernen bestehen.
- Offen: Panorama im Send, unabhängiges Panorama, Gruppen, Summing-Stacks, Surround-Ausgänge,
  umbenannte Busse (I/O-Beschriftungen).

## select_track in KiraBridge

Knopf „Hat Fokus“ wechselt nicht auf andere Spuren (an Logic nachgestellt); Fix im KiraBridge-Zweig
`fix/logic-select-track`. Der geänderte native Helfer ist noch nicht installiert geprüft.

## Effekte und Presets (24.12.2026)

insert_effect_at, replace_effect, move_effect, open_effect_window, presets, load_preset.

- Entfernen aus der Mitte lässt in Logic eine Lücke; `slot` zählt nur belegte Slots. Anhängen nimmt den
  freien Slot direkt unter dem letzten Effekt (vorher landete es in der Lücke).
- Verschieben: Einstellung kopieren, am Ziel einsetzen, alle Werte der Regleransicht vergleichen, erst dann
  das Original entfernen. Automation des Plug-ins wandert nicht mit; mit Sidechain wird abgelehnt.
- Belegte Busse heißen in den Menüs „Bus 9 → Aux 1“ und werden so gefunden.

## Transport, Marker, Regionen (24.12.2026)

regions, split_region, move_region, delete_region, markers, create_marker, delete_marker,
set_playhead, set_cycle, set_playback. Trimmen ist Teilen plus Löschen.

- Eine Position wird vom Projektanfang aus angefahren: die Steuerungsleiste zeigt nur Takt und Beat,
  ein Rest darunter bliebe sonst stehen (beobachtet: Teilung bei „33 4 19“ statt 33).
- `AXSelected` einer Region schaltet um. Stopp geht über „Stoppen“; „Wiedergabe“ erneut startet nur neu.
- Beim Bewegen der Abspielposition führt Logic Fader den Controllerdaten/der Automation nach; die
  Abnahme vergleicht für diese Aktionen Pegel und Pan deshalb nicht.
- Die Abnahme spielt stumm (Stereo Out) und hebt die Stummschaltung erst nach bestätigtem Stopp auf.
- Offen: Marker umbenennen, Cycle-Bereich setzen, Tempo/Taktart, Piano Roll, Event-/Notations-/Audioeditor,
  Rückfrage beim Teilen überlappender Noten (wird gemeldet, nicht beantwortet).

## Plug-in-Automation beim Verschieben, Aux-Rückmeldung, Export (24.12.2026)

- Eventliste: Kanal = Zahl im Spurkopf-Parameter („2 Compressor: Threshold“ → Kanal 3); Kanal 1 ist der
  Kanalzug. Logic führt die Punkte beim Einfügen darüber selbst nach und **löscht** sie beim Entfernen
  des Plug-ins. `move_effect` hängt sie deshalb vor dem Entfernen auf den Kanal der Kopie um, schreibt
  die Werte zurück (ein Antippen bei stehendem Zeiger rundet den Punkt darunter) und vergleicht alle
  Punkte. Belegt: hin und zurück, nach Speichern/Neuöffnen gleich. `replace_effect` und
  `remove_effect` löschen die Automation des ersetzten Plug-ins weiterhin mit.
- Nach einem Plug-in-Fenster kommt Logics Kurzbefehl für die Automations-Eventliste nicht an; Öffnen und
  Schließen der normalen Event-Liste über das Menü stellt ihn wieder her.
- Spurauswahl: Bei mehreren markierten Spuren schaltet `AXSelectedChildren` die übergebene Spur nur um.
- Pegel/Pan folgen der Abspielposition: `mixer` meldet sie mit; verglichen wird an gleicher Position.
- `add_send`/`set_output` auf einen Bus melden die Kanäle mit diesem Eingang (`receivers`).
- Projekt-Bounce und Spurexport rendern offline in den Projektordner (im Dialog aus den zuletzt benutzten
  Ordnern gewählt). Der Spurexport benennt nach der Spur mit laufender Nummer und brauchte für 640 s
  Audio rund zehn Minuten; Logic schreibt den WAV-Kopf vorab, fertig ist erst die vollständige Datei.
- Offen: Freeze/Unfreeze (nur als konfigurierbare Spurkopf-Taste), Stems aller Spuren, AAF/FCPXML,
  „Und alle Spuren ersetzen“, Lizenz-/Intel-/Startdialoge (nur allgemein über `dialogs`/`answer_dialog`,
  nicht einzeln belegt).

### Wiedergabe mit Bluetooth-Headset (Audio-Setup, getrennt bewertet)

Mit einem Bluetooth-Headset als Ein- und Ausgabe (16 kHz) meldete Logic beim Abspielen „Fehler beim
Synchronisieren von Audio und MIDI. Abtastrate 17.425 erkannt.“ Das ist eine Eigenheit des
Audio-Setups, kein nachgewiesener Logic-, Karten- oder Exportfehler (Bewertung Daniel, 24.12.2026).
Ein dadurch nicht durchführbarer Wiedergabetest (`set_playback`) gilt als **nicht belegt**, nicht als
Fehlschlag der übrigen Aktionen. Audioeinstellungen werden nicht geändert.

## Abnahme 25.12.2026: 48 von 51 belegt (Adapter b647e6db1e2e)

43 Belege aus dem Gesamtlauf, 5 aus einem Teillauf nur mit den offenen Aktionen
(clear_automation, add_send, set_send_mode, set_input, dialogs). Das Prüfskript kann dafür eine
Liste von Aktionen prüfen und die übrigen Belege desselben Adapters übernehmen.
Die Negativprobe von `dialogs` ist eine Route mit einem Parameter, den die Operation nicht kennt.

Offen:

- `export_track`: Die Datei entsteht vollständig, der Adapter meldet es aber nicht. Er merkt sich die
  erste neue WAV-Datei; verschwindet diese wieder, wartet er bis zu 30 Minuten (im Teillauf nach
  10 Minuten abgebrochen). Die Behebung ändert den Adapter und macht damit alle Belege ungültig.
- `bounce_project`, `bounce_track`: noch nicht gelaufen. Logic muss dafür auf dem sichtbaren
  Space bleiben; liegt es auf einem anderen, meldet der Adapter `project_not_open`.
