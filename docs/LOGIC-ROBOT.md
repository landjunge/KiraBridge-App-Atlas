# Logic Pro mit dem Atlas-Roboter prüfen

Der Roboter nutzt getrennte Wege für gespeicherte Projekte, das offene Projekt
und Plug-in-Fenster. Alle Ausgaben bleiben lokal. Kein Befehl installiert eine
Karte oder startet Logic. Für die Beispiele ist ein Checkout des Atlas nötig.

## Bestand aufbauen

```sh
python3.11 -m appatlas robot logic --out out/logic \
  --bundle "/Applications/Logic Pro.app" --only load_preset
```

Ohne `--bundle` funktioniert der Lauf auch ohne Logic. Die lokale Kurzhilfe
liefert deutsche und englische Namen je Apple-Kennung in `inventory.json`.
Mehrere gleich benannte Schalter bleiben getrennt. Das Inventar enthält keine
Tastenzuweisungen und erteilt keine Ausführungsrechte.

* `report.json` nennt die Prüfsummen, Aktionen ohne passenden Nachweis und den
  Ablauf für die gezielte Nachprüfung. Ohne `--only` plant der Roboter die
  offenen Live-Aktionen. Mehrfaches `--only` verbindet Testabläufe und führt
  gemeinsame Vorbereitungen nur einmal auf.
* `packages/` enthält Karten und Suchdaten aus passenden historischen
  Nachweisen. Die Abgleichsmerkmale umfassen Aktion, Route, Ausführungscode,
  Logic-Version, Build, Prozessor und Sprache. Die Karte behält die ursprüngliche
  Systemangabe im Beleg. Eine abweichende aktuelle Umgebung erfordert Nachprüfung.
* `instrument-drafts/` enthält pro Profil eine eigenständige Karte im Format
  `kb-appcard/2`. Jeder Regler hat eine feste Plug-in- und Parameterwahl und
  ganzzahlige Grenzen. Ein übernommener Einzelschritt belegt keine beliebigen
  Zielwerte oder hörbare Ergebnisse. In `instruments/` bleiben auch andere
  Regler mit ihrem bisherigen Prüfstand sichtbar.
* `unbound_routes` benennt Steuerwege aus dem Vertrag ohne direkte Zuordnung
  zu einer belegten Adapteroperation. Eine andere Route kann dieselbe Aufgabe
  bereits erfüllen. Für eine MCU-Funktion ist etwa ein AX-Beleg unzureichend.

## Neue Fenster kennenlernen

`--observe` liest im ruhenden Projekt die Anzahl sichtbarer Spuren und
Mixerzüge. Bei geschlossenem Mixer bleibt die Zahl unbekannt.
`--capture FENSTERTITEL PLUGIN` liest zusätzlich die bereits geöffnete
Regleransicht. Aus Zeilennamen, Abschnitten, Typen und Grenzen entstehen
`capture.json` und ein Leseentwurf. Kanalname, Projekt und aktuelle Werte
werden nicht im Profil gespeichert. Die Namen der Regler können vom Plug-in
abhängen. Die Ergebnisse vor einer Weitergabe prüfen.

## Native Probe

Nur mit einer eigenständigen Testvorlage ohne Verweise auf produktive Medien,
externe Steuerziele oder Hardware arbeiten. Eine Projektkopie isoliert weder
externe Plug-in-Zustände noch Audioausgänge. Die Sitzung für die gesamte
Prüfung exklusiv halten.

```sh
python3.11 -m appatlas robot logic --fixture /Test/Probe.logicx --out out/kopie
```

Die Kopie aus dem Feld `fixture` als einziges Projekt in der Testsitzung
öffnen. Mixer und Regleransicht des Testkanals vorbereiten. Der nächste
Befehl erwartet in `$KOPIE` den absoluten ausgegebenen Pfad.

```sh
python3.11 -m appatlas robot logic-trial --fixture "$KOPIE" --window Testspur \
  --profile cards/synths/logic/studio_piano.json --test-write main_volume \
  --out out/piano
```

Ohne Schreiboption prüft dieser Lauf ausschließlich die Leseroute.
`--test-write` prüft die genannten Regler, auch einen bisher ungeprüften
numerischen Regler aus `capture.json`. `--test-all-verified` wählt nur Regler
mit früher bestätigter Rückstellung. Nach einem Schritt prüft der Roboter
den Rohwert und die Nachbarregler. Erst bei eindeutiger Wirkung stellt er den
Ausgangswert zurück und liest alle Regler erneut. Bei unklarem Ausgang die
Kopie untersuchen. Für einen weiteren Versuch ist eine frische Kopie nötig.
Nur erfolgreich geprüfte Aktionen erhalten ein lokales Paket mit Einzelbelegen.

Für Projektdateien prüft `python3.11 scripts/logic_check.py out/dateien`
synthetische Projekte und die Spurzahlen der installierten Werksprojekte.
Für umfassendere Live-Aktionen gibt es den separaten Schreiber
`scripts/logic_live_check.py`. Er kann in der Testkopie speichern, abspielen,
Spuren bearbeiten und exportieren. Beispiel für eine gezielte Prüfung mit
einer frischen Kopie, geöffnetem Mixer und eindeutig benannter, ungemuteter
Audiospur mit Testsignal innerhalb der ersten beiden Takte:

```sh
python3.11 scripts/logic_live_check.py "$KOPIE" Testspur - out/render \
  export_track,bounce_project,bounce_track
```

Der Bounce muss in Logic bereits auf WAVE eingestellt sein. Der Roboter prüft
Datei und Spuren separat. Exportdateien bleiben bei der Testkopie. Der Lauf
kann bei unerwarteten Dialogen oder abweichender Oberflächensprache abbrechen.
Ein Einzelnachweis ist keine allgemeine Freigabe. Die Veröffentlichung bleibt
ein getrennter Schritt.
