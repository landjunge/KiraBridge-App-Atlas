"""Writes drafts/macos/<app>/card.json and cases.json for apps that need the screen.

    python3 scripts/next_apps/drafts.py

Only what OBSERVED lists has been run against an app (see live*.json). Drafts stay outside cards/ and dist/, carry no
receipts and therefore count as "unverified".
"""

import json
from pathlib import Path

OUT = Path("drafts/macos")
GUIDE = "https://support.apple.com/guide/"
TEXT = {"type": "text"}
# Observed on 24.12.2026, macOS 15.7.4. Observations are not release receipts.
OBSERVED = {
            ("calculator", "view-basic"): "observed 5/5 (live.json)",
            ("calculator", "view-scientific"): "observed 5/5 (live.json)",
            ("calculator", "view-programmer"): "observed 5/5 (live.json)",
            ("calculator", "calculate"): "observed 5/5 (live.json)",
            ("calculator", "clear-all"): "observed 5/5 (live.json)",
            ("clock", "show-world-clock"): "observed 5/5 (live.json)",
            ("clock", "show-alarms"): "observed 5/5 (live.json)",
            ("clock", "show-stopwatch"): "observed 5/5 (live.json)",
            ("clock", "show-timers"): "observed 5/5 (live.json)",
            ("books", "contents-show"): "observed 5/5 (live.json)",
            ("books", "page-next"): "unclear 4/5, readback includes cached pages (live.json)",
            ("books", "page-previous"): "unclear 4/5, readback includes cached pages (live.json)",
            ("books", "chapter-next"): "unclear 1/5, readback includes cached pages (live.json)",
            ("books", "bookmark-toggle"): "observed 1/1, other four not run (live.json)",
}
OUTF = {"type": "output_file", "kind": "file"}


def action(aid, title, de, en, route, cases, check, cleanup, needs, effect="write",
           params=None, source="guide"):
    """cases: (setup, values, expectation), five different ones."""
    params = params or {}
    assert len({json.dumps(c, sort_keys=True) for c in cases}) == 5, aid
    entry = {"id": aid, "title": title, "effect": effect, "capability": aid.replace("-", "."),
             "params": params, "intents": {"de": [de], "en": [en]},
             "routes": [{"id": route["kind"], **route}]}
    if any(p["type"] == "output_file" for p in params.values()):
        entry["on_existing"] = "fail"
    plan = {"live_status": "not_run", "route_source": source, "needs": needs, "check": check,
            "cleanup": cleanup,
            "cases": [{"id": i, "setup": s, "values": v, "expect": e}
                      for i, (s, v, e) in enumerate(cases, 1)]}
    return entry, plan


def card(folder, bundle, name, version, build, sources, actions, open_points):
    target = OUT / folder
    target.mkdir(parents=True, exist_ok=True)
    for entry, plan in actions:
        plan["live_status"] = OBSERVED.get((folder, entry["id"]), "not_run")
    data = {"format": "kb-appcard/2", "id": f"macos.{bundle.lower()}", "version": 1,
            "platform": "macos", "app": {"id": bundle, "name": name},
            "compat": {"builds": [{"version": version, "build": build}], "archs": ["x86_64"],
                       "locales": ["de"]},
            "layers": [], "actions": [a for a, _ in actions],
            "origin": {"author": "KiraBridge App Atlas (Entwurf)", "sources": sources}}
    plans = {"status": "unverified", "not_live_tested": not any(k[0] == folder for k in OBSERVED), "open": open_points,
             "actions": {a["id"]: p for a, p in actions}}
    (target / "card.json").write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n",
                                      encoding="utf-8")
    (target / "cases.json").write_text(json.dumps(plans, indent=1, ensure_ascii=False) + "\n",
                                       encoding="utf-8")


def key(*keys):
    return {"kind": "hotkey", "keys": list(keys)}


def menu(*path):
    return {"kind": "menu", "path": list(path)}


def link(url):
    return {"kind": "url", "url": "https://maps.apple.com/" + url}


def shortcut(name):
    return {"kind": "shortcut", "name": name}


def five(*rows):
    return list(rows)


# --- Rechner ----------------------------------------------------------------------------------

FOCUS = ["Bildschirmfokus", "Bedienungshilfen-Freigabe"]
MODE_CHECK = "Fensterbreite und vorhandene Tasten über Bedienungshilfen lesen"
MODE_CLEAN = "vorher gemerkten Modus wiederherstellen"


def mode(aid, title, de, en, keys, shows):
    return action(aid, title, de, en, key(keys), five(
        ("Modus Standard, Anzeige 0", {}, shows), ("Modus Wissenschaftlich, Anzeige 0", {}, shows),
        ("Modus Programmieren, Anzeige 0", {}, shows), ("eingegeben: 47, noch ohne =", {}, shows),
        ("Fenster verschoben an den rechten Rand", {}, shows)), MODE_CHECK, MODE_CLEAN, FOCUS)


card("calculator", "com.apple.calculator", "Rechner", "11.0", "224",
     [GUIDE + "calculator/calce87b2f66/mac"], [
    mode("view-basic", "Standardrechner zeigen", "Rechner auf Standard", "show basic calculator",
         "cmd+1", "keine wissenschaftlichen Tasten sichtbar"),
    mode("view-scientific", "Wissenschaftlichen Rechner zeigen", "wissenschaftlicher Rechner",
         "show scientific calculator", "cmd+2", "Tasten wie sin, cos, √ sichtbar"),
    mode("view-programmer", "Programmierrechner zeigen", "Programmiermodus",
         "show programmer calculator", "cmd+3", "Tasten AND, OR und Basiswahl sichtbar"),
    action("calculate", "Ausdruck eintippen und ausrechnen", "rechne das aus", "calculate",
           key("escape", "{expression}", "="), five(
        ("Modus Standard", {"expression": "12+7"}, "Anzeige 19"),
        ("Modus Standard", {"expression": "9*8"}, "Anzeige 72"),
        ("Modus Standard", {"expression": "100/8"}, "Anzeige 12,5 (deutsches Komma)"),
        ("Modus Standard", {"expression": "5-12"}, "Anzeige −7 (Minuszeichen U+2212 möglich)"),
        ("Modus Standard", {"expression": "1234567+1"}, "Anzeige 1234568 (Tausenderpunkte je nach Einstellung)")),
           "Anzeige über Bedienungshilfen lesen und mit Python-Rechnung vergleichen",
           "Esc", FOCUS, params={"expression": TEXT}),
    action("clear-all", "Alles löschen", "Rechner leeren", "clear all", key("escape"), five(
        ("Anzeige 47", {}, "Anzeige 0"), ("offene Rechnung 3+4", {}, "Anzeige 0, keine Rechnung"),
        ("Ergebnis nach =", {}, "Anzeige 0"), ("Fehleranzeige nach 1/0", {}, "Anzeige 0"),
        ("Anzeige bereits 0", {}, "Anzeige 0")),
           "Anzeige über Bedienungshilfen lesen", "nichts", FOCUS),
], ["Ergebnis lesen braucht einen Adapter für Bedienungshilfen; Kennungen erst live ermittelbar.",
    "Option-Esc (laut Handbuch „alles löschen“) hatte am 24.12.2026 keine Wirkung; Esc wirkt.",
    "Umrechnen (Option-Command-C) und Rechennotizen sind nicht entworfen."])

# --- Uhr --------------------------------------------------------------------------------------


def view(aid, title, de, en, item):
    shows = f"Ansicht {item} ist gewählt"
    others = [n for n in ("Weltuhr", "Wecker", "Stoppuhr", "Timer") if n != item]
    return action(aid, title, de, en, menu("Darstellung", item), five(
        *[(f"Ansicht {n} offen", {}, shows) for n in others],
        ("Uhr läuft, Fenster minimiert", {}, shows), (f"Ansicht {item} schon offen", {}, shows)),
        "gewählten Reiter über Bedienungshilfen lesen", "vorherige Ansicht wählen", FOCUS,
        source="Apple-Handbuch (View-Menü), deutsche Titel aus der App; Menüpfad ungeprüft")


card("clock", "com.apple.clock", "Uhr", "1.1", "62", [GUIDE + "clock-mac/toc"], [
    view("show-world-clock", "Weltuhr zeigen", "Weltuhr öffnen", "show world clock", "Weltuhr"),
    view("show-alarms", "Wecker zeigen", "Wecker öffnen", "show alarms", "Wecker"),
    view("show-stopwatch", "Stoppuhr zeigen", "Stoppuhr öffnen", "show stopwatch", "Stoppuhr"),
    view("show-timers", "Timer zeigen", "Timer öffnen", "show timers", "Timer"),
], ["Apple dokumentiert keine Tastenkurzbefehle.",
    "Timer starten/abbrechen, Wecker anlegen/löschen, Stadt hinzufügen, Stoppuhr: laut Handbuch "
    "nur über Tasten im Fenster. Kennungen erst live ermittelbar, deshalb noch keine Karte.",
    "Testwecker und -timer nur selbst anlegen, ohne Ton, und danach entfernen."])

# --- Bücher -----------------------------------------------------------------------------------

BOOK = "eigenes Test-EPUB (5 Kapitel, je 10 Seiten) geöffnet"
OWN = FOCUS + ["eigenes Test-EPUB; keine Bücher aus der Mediathek anfassen"]
AWAY = "Test-EPUB schließen und aus der Mediathek entfernen"


def reader(aid, title, de, en, keys, rows, check):
    return action(aid, title, de, en, key(keys), [(f"{BOOK}, {s}", {}, e) for s, e in rows],
                  check, AWAY, OWN)


def moved(name, what):
    return [("Kapitel 1, Seite 1", f"{what} ab Kapitel 1, Seite 1"),
            ("Kapitel 1, letzte Seite", f"{what} über die Kapitelgrenze"),
            ("Kapitel 3, Seite 5", f"{what} ab der Mitte"),
            ("Kapitel 5, letzte Seite", f"am Buchende: {name}"),
            ("Kapitel 3, Seite 5, Schrift vergrößert", f"{what} bei anderem Umbruch")]


PAGE = "sichtbaren Text über Bedienungshilfen lesen; jede Testseite trägt eine eigene Marke"


def panel(name):
    return [("Kapitel 1", f"{name} offen"), ("Kapitel 3", f"{name} offen"),
            ("letzte Seite", f"{name} offen"), ("Vollbild", f"{name} offen"),
            (f"{name} bereits offen", "kein zweites Fenster; Verhalten festhalten")]


card("books", "com.apple.iBooksX", "Bücher", "7.6", "6387",
     [GUIDE + "books/ibk0a716cf4-9a70-485b-9835-72e3c7ed6c29/mac"], [
    reader("page-next", "Nächste Seite", "weiterblättern", "next page", "right",
           moved("Seite bleibt", "eine Seite weiter"), PAGE),
    reader("page-previous", "Vorige Seite", "zurückblättern", "previous page", "left",
           [("Kapitel 1, Seite 1", "am Anfang: Seite bleibt"), ("Kapitel 2, Seite 1", "Kapitel 1"),
            ("Kapitel 3, Seite 5", "Seite 4"), ("Kapitel 5, letzte Seite", "vorletzte Seite"),
            ("Kapitel 3, Schrift vergrößert", "eine Seite zurück")], PAGE),
    reader("chapter-next", "Nächstes Kapitel", "nächstes Kapitel", "next chapter", "opt+right",
           moved("Kapitel bleibt", "nächstes Kapitel"), PAGE),
    reader("contents-show", "Inhaltsverzeichnis zeigen", "Inhaltsverzeichnis öffnen",
           "show table of contents", "cmd+t", panel("Inhaltsverzeichnis"),
           "Liste über Bedienungshilfen: genau die 5 Kapitelnamen"),
    reader("bookmark-toggle", "Lesezeichen setzen", "Seite merken", "bookmark page", "cmd+d",
           [("Kapitel 1, Seite 1", "Lesezeichen gesetzt"), ("Kapitel 3, Seite 5", "gesetzt"),
            ("letzte Seite", "gesetzt"), ("Seite mit Lesezeichen", "Lesezeichen entfernt"),
            ("Vollbild, Seite ohne Lesezeichen", "gesetzt")],
           "Lesezeichenliste (Shift-Command-D) lesen"),
    reader("font-bigger", "Schrift vergrößern", "Schrift größer", "increase font size", "cmd++",
           [("Standardgröße", "größer"), ("kleinste Größe", "größer"),
            ("größte Größe", "unverändert"), ("zweimal verkleinert", "eine Stufe größer"),
            ("Vollbild", "größer")], "Wortzahl der sichtbaren Seite sinkt"),
], ["Cmd-Plus hängt am Tastaturlayout; live auf deutschem Layout prüfen.",
    "App-Intents (z. B. Open Book, Set Audiobook Sleep Timer) brauchen je einen Kurzbefehl."])

# --- Karten -----------------------------------------------------------------------------------

NET = FOCUS + ["Netzwerk", "Karten darf keinen Verlauf mit privaten Orten anzeigen"]
READ = "Titel und Ortskarte über Bedienungshilfen lesen; Bildschirmfoto als Beleg"
CLOSE = "Route bzw. Suche schließen"


def place(aid, title, de, en, url, params, rows):
    return action(aid, title, de, en, link(url), [("Karten offen", v, e) for v, e in rows],
                  READ, CLOSE, NET, "read", params,
                  "Apple Unified Maps URLs (macOS 15.4+)")


ROUTES = [("Brandenburger Tor, Berlin", "Alexanderplatz, Berlin", "walking"),
          ("Kölner Dom", "Köln Hauptbahnhof", "walking"),
          ("Hamburg Hauptbahnhof", "Elbphilharmonie, Hamburg", "transit"),
          ("Marienplatz, München", "Olympiapark, München", "cycling"),
          ("Frankfurt am Main", "Mainz", "driving")]
PLACES = ["Brandenburger Tor, Berlin", "Kölner Dom", "Elbphilharmonie, Hamburg",
          "Zugspitze", "Königsstraße 1A, Stuttgart"]
card("maps", "com.apple.Maps", "Karten", "3.0", "2864.26.4.18.4",
     [GUIDE + "maps/mps36380d1ed/mac",
      "https://developer.apple.com/documentation/mapkit/unified-map-urls"], [
    place("route-show", "Route zwischen zwei Orten zeigen", "Route von A nach B",
          "show directions", "directions?source={source}&destination={destination}&mode={mode}",
          {"source": TEXT, "destination": TEXT,
           "mode": {"type": "choice", "choices": ["driving", "walking", "transit", "cycling"]}},
          [({"source": a, "destination": b, "mode": m},
            f"Route von {a} nach {b}, Modus {m}") for a, b, m in ROUTES]),
    place("search-places", "Orte suchen", "suche in Karten", "search places",
          "search?query={query}", {"query": TEXT},
          [({"query": q}, f"Trefferliste zu {q}") for q in
           ("Café Köln", "Apotheke Hamburg", "Bahnhof", "Museum München", "Eis & Waffeln Berlin")]),
    place("place-show", "Adresse zeigen", "zeig mir den Ort", "show a place",
          "place?address={address}", {"address": TEXT},
          [({"address": a}, f"Ortskarte zu {a}") for a in PLACES]),
    action("view-satellite", "Satellitenansicht", "Satellit zeigen", "satellite view",
           key("cmd+4"), five(("Entdecken-Ansicht", {}, "Satellit"), ("Fahren-Ansicht", {}, "Satellit"),
                              ("ÖPNV-Ansicht", {}, "Satellit"), ("3D an", {}, "Satellit"),
                              ("Satellit schon gewählt", {}, "Satellit")),
           "gewählten Kartentyp im Menü Darstellung lesen", "Command-1", FOCUS),
    action("zoom-in", "Hineinzoomen", "näher ran", "zoom in", key("cmd++"), five(
        ("Maßstab Land", {}, "Maßstab kleiner"), ("Maßstab Stadt", {}, "Maßstab kleiner"),
        ("Maßstab Straße", {}, "Maßstab kleiner"), ("größte Vergrößerung", {}, "unverändert"),
        ("Satellitenansicht", {}, "Maßstab kleiner")),
           "Maßstabsleiste lesen", "Command-Minus", FOCUS),
], ["Apple zeigt die /directions-Beispiele teils fehlerhaft; maßgeblich ist die Parametertabelle.",
    "Command-L (eigener Standort) ist bewusst nicht entworfen: verrät den Standort."])

# --- Sprachmemos ------------------------------------------------------------------------------

SAY = "eigene mit `say` erzeugte Testaufnahme ({}) importiert und ausgewählt"
MEMO = FOCUS + ["nur eigene Testaufnahmen; vorhandene Memos weder öffnen noch abspielen"]
GONE = "Testaufnahmen löschen, auch aus „Zuletzt gelöscht“"
LENGTHS = ("5 s", "30 s", "2 min", "mit 3 s Stille in der Mitte", "Name mit Umlauten und Leerzeichen")


def memo(aid, title, de, en, keys, expect, check, needs=MEMO):
    return action(aid, title, de, en, key(keys),
                  [(SAY.format(n), {}, e) for n, e in zip(LENGTHS, expect)], check, GONE, needs)


card("voice-memos", "com.apple.VoiceMemos", "Sprachmemos", "3.1", "1274",
     [GUIDE + "voice-memos/vm5b49792b0d/mac"], [
    memo("play-pause", "Wiedergabe starten oder anhalten", "Memo abspielen", "play or pause",
         "space", ["Wiedergabe läuft, Zeit steigt"] * 4 + ["läuft"],
         "Zeitanzeige zweimal lesen; Ton vorher stummschalten"),
    memo("duplicate", "Aufnahme duplizieren", "Memo kopieren", "duplicate recording", "cmd+d",
         ["eine Kopie mit 5 s", "Kopie mit 30 s", "Kopie mit 2 min", "Kopie mit Stille",
          "Kopie mit gleichem Namen und Zusatz"], "Liste und Dauer über Bedienungshilfen lesen"),
    memo("skip-forward", "15 Sekunden vorspringen", "vorspulen", "jump forward", "cmd+right",
         ["am Ende (5 s)", "Position 15 s", "Position 15 s", "Position +15 s", "Position +15 s"],
         "Zeitanzeige vor und nach dem Befehl lesen"),
    memo("skip-back", "15 Sekunden zurückspringen", "zurückspulen", "jump backward", "cmd+left",
         ["am Anfang (0 s)", "Position 0 s", "Position -15 s", "Position -15 s", "Position -15 s"],
         "Zeitanzeige vor und nach dem Befehl lesen"),
    memo("sidebar-toggle", "Seitenleiste ein- oder ausblenden", "Seitenleiste", "toggle sidebar",
         "ctrl+cmd+s", ["Sichtbarkeit gewechselt"] * 5, "Vorhandensein der Ordnerliste lesen"),
    action("folder-create", "Ordner anlegen", "neuer Memo-Ordner", "create a folder",
           shortcut("Atlas Sprachmemos Ordner anlegen"), [
        ("Kurzbefehl mit App-Intent „CreateFolder“ angelegt", {"name": n}, f"Ordner {n} vorhanden")
        for n in ("Atlas Test", "Atlas Ümlaut ß", "Atlas (1) 'x' & y", "Atlas " + "lang" * 15,
                  "Atlas 47")],
           "Ordnerliste über Bedienungshilfen lesen", "nur diese Testordner löschen",
           ["Kurzbefehl einmalig von Hand anlegen", "Sprachmemos-Daten"], "write",
           {"name": TEXT}, "App-Intents-Metadaten der App (CreateFolder, auffindbar)"),
], ["Aufnahme starten (Command-N, Intent RecordVoiceMemo) nutzt das Mikrofon und ist bewusst "
    "nicht entworfen; dafür braucht es Daniels ausdrückliche Freigabe.",
    "Kürzen, Verbessern, Stille überspringen und Löschen ändern Daten: erst nach bestandenem "
    "Duplizieren entwerfen.",
    "Der Import-Intent ist in Kurzbefehlen nicht auffindbar; Testaufnahmen per Ziehen ablegen."])
