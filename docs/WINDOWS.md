# Windows-App-Karten

Stand 25.12.2026. Nativ geprüft in einer Windows-11-VM (UTM), Build 26300.10251, x86_64, Deutsch, in der angemeldeten Benutzersitzung.

| Karte | App-Version | Aktionen | Ergebnis-Gegenprüfung |
|---|---|---|---|
| Rechner (`Microsoft.WindowsCalculator`) | 11.2607.0.0 | addieren, subtrahieren, multiplizieren, dividieren, Wurzel, Quadrat, Kehrwert | Sollwert auf dem Host berechnet, Anzeige in einem zweiten Aufruf gelesen |
| Editor (`Microsoft.WindowsNotepad`) | 11.2609.11.0 | Textdatei lesen; Inhalt ersetzen und speichern | Dateibytes unabhängig vom Editor gelesen, Kontrolldatei unverändert |
| Explorer | 10.0.26100.1421 | Ordner anlegen, auflisten, zeigen; Datei kopieren, verschieben, umbenennen, markieren, in den Papierkorb | Dateibytes, Kontrolldatei, Papierkorb bzw. Fensterliste der Shell |
| Paint (`Microsoft.Paint`) | 11.2609.441.0 | drehen, spiegeln, skalieren, zuschneiden, Format ändern, in Paint öffnen | Pixel auf dem Host dekodiert (JPEG nur Maße), Fenstertitel |

Je Aktion: fünf verschiedene Situationen, ein Ablehnungsfall, unverändertes Kontrollobjekt. Rechner und Editor zusätzlich: anderes Fenster davor, App-Neustart, geänderte Fenstergröße. Fensteraktionen von Explorer und Paint: zusätzlich anderes Fenster davor. Status der Pakete: `reported` (nativ belegt, nicht signiert, nicht über KiraBridge abgenommen).

## Ein Weg je Aktion (Explorer, Paint)

Die Karte enthält nur den schnellsten geprüften Weg; die Vergleichszeiten stehen in `cards/windows/<app>/candidates.json`. Dateifunktionen laufen über .NET ohne Fenster. Die Bildfunktionen von Paint laufen über System.Drawing, **ohne Paint zu öffnen**. Die Bedienung der App-Fenster per UI Automation wurde nicht gemessen.

## Grenzen

- Explorer und Paint: nur absolute Pfade auf Laufwerken, nichts wird überschrieben. Bildbearbeitung verliert Metadaten; BMP und JPEG verlieren Transparenz; JPEG-Pixel sind nicht geprüft.
- `file.rename` und `file.recycle` prüfen zur Laufzeit selbst, ob die Datei da bzw. weg ist; einen zweiten Lesezugriff hat die Karte dafür nicht.

- Nur deutsche Oberfläche, Rechner nur im Standardmodus.
- Der Editor lehnt ab, wenn eine Datei gleichen Namens schon geöffnet ist (auch in einer wiederhergestellten Registerkarte).
- Belegzeiten sind im Gast gemessen und enthalten nicht den Transportweg über UTM.
- Die Rechnergegenprobe liest dieselbe UI-Automation-Schnittstelle wie die Route; unabhängig ist der Sollwert.
- Anderer App- oder OS-Build: Status `recheck`.
- KiraBridge hat noch keinen Ausführer für die vier `windows.*`-Adapter; Kiras Optimalweg (`feat/kira-path`) ruft sie noch nicht auf.

## Prüfen

`scripts/windows/guest.py` ist nur Prüfwerkzeug: Es startet über den UTM-Gastagenten eine befristete geplante Aufgabe in der angemeldeten Sitzung (`start`) und entfernt sie wieder (`stop`).

```sh
python -B scripts/windows/guest.py start
python -B -m scripts.windows.make_cards
python -B -m scripts.windows.verify_apps
python -B -m scripts.windows.make_more_cards
python -B -m scripts.windows.verify_more explorer   # nur noch nicht belegte Aktionen
python -B -m scripts.windows.verify_more paint
python -B scripts/windows/guest.py stop
```

## Erkenntnisse

- Der Rechner zeigt Fehlermeldungen im Ergebnisfeld; nur eine Zahl gilt als Ergebnis.
- Der Editor lässt `&` im Fenstertitel weg; gebunden wird an den Namen der ausgewählten Registerkarte.
- Der Editor stellt Registerkarten nach dem Beenden wieder her.
