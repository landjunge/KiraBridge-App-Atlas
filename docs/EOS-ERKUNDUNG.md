# ETC Eos 3.3.11 (macOS, offline): geprüfte OSC-Wege

Stand 2026-12-24. Maschinenlesbar: [`contracts/eos-routes-v1.json`](contracts/eos-routes-v1.json) (`kb-eosroutes/1`).
Vorwissen: PR 15 in KiraBridge-App-Adapters. Werkzeug: `scripts/eos_probe.py`.

## Aufbau des Tests

- Leere Show: Patch, Cuelisten, Gruppen und Subs standen vor dem ersten Schreiben auf 0.
- DMX aus: sACN und Art-Net auf allen Netzwerkeinträgen 0, `OfflineOutputEnable=0`.
  Ein Mithörer (sACN-Universen 1–8, Art-Net 6454) empfing seine eigene Gegenprobe und
  vor den Schreibtests sowie danach kein fremdes Paket.
- OSC war nur auf `bridge100` (internes VM-Netz) eingeschaltet. Eos lauschte damit auf
  `127.0.0.1` und dieser Adresse, nicht im WLAN.
- Einstellungen und Show wurden danach byte-identisch zurückgesetzt, das Show-Archiv blieb gleich.
- Geschrieben wurde auf **ungepatchte** Kanäle. DMX-Werte sind damit nicht geprüft.

## Für die Anbindung

1. Eine Verbindung offen halten: OSC 1.1 SLIP, TCP 3037, eigener OSC-Benutzer.
2. Cue vor dem Schalten lesen und die UID vergleichen.
3. Mit `Go_To_Cue <Liste> / <Cue> Enter` schalten.
4. Erfolg nur, wenn `/eos/out/event/cue/<Liste>/<Cue>/fire` mit denselben Nummern kommt.
5. **`/eos/cue/…/fire` nie verwenden.** Es meldet Cue 1/0 und setzte den geprüften Kanal auf 0.
   `etc_play_cue` in KiraBridge nutzt nach PR 15 diese Adresse und sollte umgestellt werden.

## Cue-Identität

| Vorgang | UID |
|---|---|
| Beschriftung ändern (auch durch anderen OSC-Benutzer) | bleibt |
| Überschreiben mit Bestätigung | bleibt |
| `Move_To` auf andere Nummer | **neu** |
| Löschen und unter gleicher Nummer neu aufnehmen | **neu** |
| Speichern und erneut öffnen | nicht geprüft |

## Gemessen

- Pegel setzen und zurücklesen: Median 74 ms, höchstens 101 ms (20 Läufe).
- Cue mit UID lesen: Median 23 ms, höchstens 30 ms (20 Läufe).
- `Go_To_Cue` bis zum Fire-Ereignis: 40–70 ms (3 Läufe).

## Nicht oder noch nicht nutzbar

`go_0`/`Go_0` ohne Wirkung; `Go_To_Cue Previous` sprang nicht zurück; Patchen per Kommandozeile
scheiterte mit „Syntax Error“. Cue-Inhalte (Pegel) liefert die Cue-Abfrage nicht.
Offen: Gruppen, Presets, Subs, Makros, Stop/Back, Parts, weitere Cuelisten, echtes Pult.

## Wiederholen

```
python3 -B scripts/eos_probe.py dmx 6
python3 -B scripts/eos_probe.py send 2 /eos/get/version /eos/get/cue/1/1
```
