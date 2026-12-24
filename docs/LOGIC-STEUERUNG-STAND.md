# Logic-Steuerung: Stand der Abnahme (24.12.2026, Logic Pro 12.2, deutsch, Intel)

Geprüft an einem gespeicherten Projekt. Neun Aktionen (`cards/drafts/logic-live`, Belege in
`evidence/`, Lauf `scripts/logic_live_check.py`) sind über den Adapter `macos.logic.live` ausführbar:
tracks, mixer, transport, parameters, set_parameter, set_strip, set_bypass, insert_effect, remove_effect. KiraBridge braucht dafür den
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
| Instrument laden | `logic_controls.py` (Kanalmenü) | belegt, ersetzt das Instrument des Testkanals |

Noch nicht begonnen: Projekt-Lebenszyklus, Spuren anlegen/umbenennen/verschieben/Stacks, Presets,
Sends/Returns/I-O, Effekte verschieben/ersetzen, Automation, Regionen und Editoren,
Freeze/Bounce/Export, Dialogbehandlung. Speichern und Neuöffnen der gesetzten Werte ist ungeprüft.

Grenzen: Omnisphere, Trilian, Keyscape melden Platzhalternamen. Hörprobe: keine.
