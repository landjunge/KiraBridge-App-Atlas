# Windows-App-Karten

Stand 25.12.2026. Nativ geprüft in einer Windows-11-VM (UTM), Build 26300.10251, x86_64, Deutsch, in der angemeldeten Benutzersitzung.

| Karte | App-Version | Aktionen | Ergebnis-Gegenprüfung |
|---|---|---|---|
| Rechner (`Microsoft.WindowsCalculator`) | 11.2607.0.0 | addieren, subtrahieren, multiplizieren, dividieren, Wurzel, Quadrat, Kehrwert | Sollwert auf dem Host berechnet, Anzeige in einem zweiten Aufruf gelesen |
| Editor (`Microsoft.WindowsNotepad`) | 11.2609.11.0 | Textdatei lesen; Inhalt ersetzen und speichern | Dateibytes unabhängig vom Editor gelesen, Kontrolldatei unverändert |

Je Aktion: fünf verschiedene Situationen, ein Ablehnungsfall, unverändertes Kontrollobjekt, anderes Fenster davor, App-Neustart, geänderte Fenstergröße. Status der Pakete: `reported` (nativ belegt, nicht signiert, nicht über KiraBridge abgenommen).

## Grenzen

- Nur deutsche Oberfläche, Rechner nur im Standardmodus.
- Der Editor lehnt ab, wenn eine Datei gleichen Namens schon geöffnet ist (auch in einer wiederhergestellten Registerkarte).
- Belegzeiten sind im Gast gemessen und enthalten nicht den Transportweg über UTM.
- Die Rechnergegenprobe liest dieselbe UI-Automation-Schnittstelle wie die Route; unabhängig ist der Sollwert.
- Anderer App- oder OS-Build: Status `recheck`.
- KiraBridge hat noch keinen Ausführer für `windows.calculator` und `windows.notepad`.

## Prüfen

`scripts/windows/guest.py` ist nur Prüfwerkzeug: Es startet über den UTM-Gastagenten eine befristete geplante Aufgabe in der angemeldeten Sitzung (`start`) und entfernt sie wieder (`stop`).

```sh
python -B scripts/windows/guest.py start
python -B -m scripts.windows.make_cards
python -B -m scripts.windows.verify_apps
python -B scripts/windows/guest.py stop
```

## Erkenntnisse

- Der Rechner zeigt Fehlermeldungen im Ergebnisfeld; nur eine Zahl gilt als Ergebnis.
- Der Editor lässt `&` im Fenstertitel weg; gebunden wird an den Namen der ausgewählten Registerkarte.
- Der Editor stellt Registerkarten nach dem Beenden wieder her.
