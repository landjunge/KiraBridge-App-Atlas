"""Website profiles `kb-site/1`: the web branch of the App Atlas.

A profile says for one website which way in was chosen and why, what its terms ask for, which
states its pages have, by which controls a state is recognised, and which prepared flows serve
which request. The layout itself is in one `kb-surface/1` map per state. Receipts say how far a
function was really tried. Everything here is data; nothing here operates a page."""

import json
from datetime import datetime
from fnmatch import fnmatchcase
from pathlib import Path

from . import surface
from .schema import CardError, digest, ident, keys, need, strings, text, unique

FORMAT = "kb-site/1"
PROOF = "kb-siteproof/1"
# How far a function was tried, weakest first.
LEVELS = ("uebungsseite", "live", "chatgpt")
EFFECTS = ("lesen", "schreiben", "bedienen", "freigabe")
WAYS = ("gewaehlt", "ersatz", "nicht_gefunden", "nicht_geeignet")
ROOT = Path(__file__).resolve().parent.parent / "sites"


def validate(site):
    keys(site, ("format", "id", "version", "name", "host", "zugang", "regeln", "zustaende",
                "funktionen"), where="site")
    need(site["format"] == FORMAT, "unsupported format")
    ident(site["id"], "id")
    need(type(site["version"]) is int and site["version"] >= 1, "version: integer >= 1")
    text(site["name"], "name")
    text(site["host"], "host")
    need(isinstance(site["zugang"], list) and site["zugang"], "zugang: compare the ways in")
    for way in site["zugang"]:
        keys(way, ("weg", "ergebnis", "grund", "stand"), ("quelle",), "zugang")
        need(way["ergebnis"] in WAYS, "zugang: ergebnis")
        text(way["grund"], "zugang.grund")
    need(sum(w["ergebnis"] == "gewaehlt" for w in site["zugang"]) == 1,
         "zugang: exactly one way is chosen")
    need(isinstance(site["regeln"], list) and site["regeln"], "regeln: required")
    for rule in site["regeln"]:
        keys(rule, ("regel", "quelle", "stand"), where="regeln")
    states = unique(site["zustaende"], "zustaende")
    for state in site["zustaende"]:
        where = f"zustand {state['id']}"
        keys(state, ("id", "titel", "karte", "erreichen", "anker", "bereiche"), where=where)
        keys(state["erreichen"], ("karte", "angaben"), ("vorher",), where)
        need(isinstance(state["anker"], dict) and len(state["anker"]) >= 2,
             f"{where}: at least two anchors")
        for name, pattern in state["anker"].items():
            ident(name, where)
            text(pattern, where)
        need(isinstance(state["bereiche"], dict) and state["bereiche"], f"{where}: bereiche")
        for area, members in state["bereiche"].items():
            ident(area, where)
            strings(members, f"{where}.{area}", state["anker"])
    unique(site["funktionen"], "funktionen")
    for function in site["funktionen"]:
        where = f"funktion {function['id']}"
        keys(function, ("id", "titel", "worte", "wirkung", "ablauf", "zustaende", "pflicht",
                        "probe"), ("hinweis",), where)
        need(function["wirkung"] in EFFECTS, f"{where}: wirkung")
        need(type(function["pflicht"]) is bool, f"{where}: pflicht")
        for field in ("titel", "worte"):
            keys(function[field], ("de", "en"), where=f"{where}.{field}")
        for language in ("de", "en"):
            text(function["titel"][language], where)
            strings(function["worte"][language], where)
        strings(function["ablauf"], f"{where}.ablauf")
        need(isinstance(function["zustaende"], list) and set(function["zustaende"]) <= states,
             f"{where}: unknown zustand")
        probe = function["probe"]
        keys(probe, ("auftraege", "erwartet", "gegenprobe"), ("lesen",), f"{where}.probe")
        strings(probe["auftraege"], f"{where}.probe")
        if "lesen" in probe:
            need(function["wirkung"] == "lesen", f"{where}: only reading is tried by the bot")
            keys(probe["lesen"], ("karte", "angaben", "felder"), where=f"{where}.probe.lesen")
            need(probe["lesen"]["karte"] in function["ablauf"], f"{where}: probe outside ablauf")
        # Whatever changes something for others ends in a click of the person and is asked after.
        if function["wirkung"] == "freigabe":
            need(function["ablauf"][-1] == "freigabe.stand",
                 f"{where}: a release ends with freigabe.stand")
    return site


def function_digest(site, function):
    """What a receipt is about. Another flow or another anchor needs another trial; words do not."""
    used = {s["id"]: [s["erreichen"], s["anker"], s["bereiche"]]
            for s in site["zustaende"] if s["id"] in function["zustaende"]}
    return digest({"host": site["host"], "id": function["id"], "wirkung": function["wirkung"],
                   "ablauf": function["ablauf"], "zustaende": used})


def one(pattern, elements):
    """The one control an anchor means. None or several are both an error."""
    hits = [e for e in elements if fnmatchcase(e["id"], pattern)]
    return hits[0] if len(hits) == 1 else len(hits)


def bounds(rects):
    left, top = min(r[0] for r in rects), min(r[1] for r in rects)
    return [round(v, 4) for v in (left, top, max(r[0] + r[2] for r in rects) - left,
                                  max(r[1] + r[3] for r in rects) - top)]


def overlaps(a, b, slack=0.001):
    return (a[0] + slack < b[0] + b[2] and b[0] + slack < a[0] + a[2]
            and a[1] + slack < b[1] + b[3] and b[1] + slack < a[1] + a[3])


def inspect(state, elements):
    """Whether a state is clear to operate: every anchor once, with a place, areas apart.

    The places come from the elements given, so the same test serves a stored map and a live
    page of any size. Returns the live rectangle of every area and what is wrong."""
    faults, found = [], {}
    for name, pattern in state["anker"].items():
        hit = one(pattern, elements)
        if isinstance(hit, int):
            faults.append(f"{name}: {'fehlt' if not hit else f'{hit}-mal vorhanden'}")
            continue
        x, y, width, height = hit["relativ"]
        if width <= 0 or height <= 0:
            faults.append(f"{name}: ohne Fläche")
        elif x < -0.001 or x + width > 1.001 or y < -0.001:
            faults.append(f"{name}: außerhalb der Seite")
        else:
            found[name] = hit["relativ"]
    areas = {area: bounds([found[m] for m in members if m in found])
             for area, members in state["bereiche"].items() if any(m in found for m in members)}
    names = sorted(areas)
    faults += [f"Bereiche {a} und {b} überschneiden sich" for i, a in enumerate(names)
               for b in names[i + 1:] if overlaps(areas[a], areas[b])]
    return {"bereiche": areas, "fehler": faults}


def load(name, root=ROOT):
    """A profile with its maps and receipts, all of them checked."""
    folder = Path(root) / ident(name, "site")
    if not (folder / "site.json").exists():
        raise CardError(f"no profile for {name}")
    site = validate(json.loads((folder / "site.json").read_text("utf-8")))
    maps = {}
    for path in sorted((folder / "karten").glob("*.json")):
        card = surface.validate(json.loads(path.read_text("utf-8")))
        need(card["flaeche"]["id"] == site["host"], f"{path.name}: another website")
        need(card["id"] not in maps, "duplicate surface id")
        maps[card["id"]] = card
    proofs = [check_proof(json.loads(p.read_text("utf-8")), site)
              for p in sorted((folder / "belege").glob("*.json"))]
    return {"site": site, "karten": maps, "belege": proofs, "ordner": folder}


def check_proof(proof, site):
    keys(proof, ("format", "website", "funktion", "digest", "stufe", "bestanden", "am",
                 "kirabridge", "beobachtet"), ("ms", "probe_digest", "basis"), "beleg")
    need(proof["format"] == PROOF and proof["website"] == site["id"], "beleg: another website")
    need(proof["stufe"] in LEVELS, "beleg: stufe")
    need(proof.get("basis", "recorded") in ("recorded", "response", "simulated"), "beleg: basis")
    need(type(proof["bestanden"]) is bool, "beleg: bestanden")
    text(proof["beobachtet"], "beleg.beobachtet", 600)
    need(not surface.PRIVATE.search(proof["beobachtet"]), "beleg: looks personal")
    return proof


def standing(site, function, proofs):
    """The highest level passed with this very definition; the newest trial of a level counts."""
    wanted, newest = function_digest(site, function), {}
    for proof in proofs:
        # Automated shape checks do not certify a result. A failed real probe still blocks.
        if proof.get("basis") == "simulated" or (proof.get("basis") == "response"
                                                 and proof["bestanden"]):
            continue
        if (proof["funktion"] == function["id"] and proof["digest"] == wanted
                and ("probe_digest" not in proof or proof["probe_digest"] == digest(function["probe"]))):
            old = newest.get(proof["stufe"])
            if not old or (datetime.fromisoformat(proof["am"]), not proof["bestanden"]) >= (
                    datetime.fromisoformat(old["am"]), not old["bestanden"]):
                newest[proof["stufe"]] = proof
    passed = [level for level in LEVELS if level in newest and newest[level]["bestanden"]]
    return {"stufe": passed[-1] if passed else "entwurf",
            "gescheitert": [s for s, p in newest.items() if not p["bestanden"]],
            "ms": newest[passed[-1]].get("ms") if passed else None}


def report(loaded):
    """What works, how surely, and whether this website is accepted."""
    site, maps = loaded["site"], loaded["karten"]
    states = []
    for state in site["zustaende"]:
        card = maps.get(state["karte"])
        seen = inspect(state, card["elemente"]) if card else {"bereiche": {}, "fehler": [
            "keine Bedienkarte"]}
        states.append({"zustand": state["id"], "karte": state["karte"],
                       "version": card["version"] if card else None, **seen})
    rows = [{"funktion": f["id"], "titel": f["titel"]["de"], "pflicht": f["pflicht"],
             "wirkung": f["wirkung"], **standing(site, f, loaded["belege"])}
            for f in site["funktionen"]]
    missing = [r["funktion"] for r in rows
               if r["pflicht"] and (r["stufe"] != "chatgpt" or r["gescheitert"])]
    faults = [f"{s['zustand']}: {e}" for s in states for e in s["fehler"]]
    return {"website": site["id"], "abgenommen": not missing and not faults,
            "fehlt_zur_abnahme": missing, "fehler": faults, "zustaende": states,
            "funktionen": rows}


def order(root=ROOT):
    return json.loads((Path(root) / "reihenfolge.json").read_text("utf-8"))


def section(name, root=ROOT):
    """The heading a website stands under in menus; it changes nothing about its cards."""
    headings = json.loads((Path(root) / "rubriken.json").read_text("utf-8"))
    return next((h for h, names in headings.items() if name in names), None)


def prepared(state):
    """Every needed function has passed at least on the practice page, so the source stands.
    That is not the acceptance: only ``chatgpt`` counts for that."""
    return not state["fehler"] and all(
        f["stufe"] in LEVELS and not f["gescheitert"] for f in state["funktionen"] if f["pflicht"])


def upcoming(root=ROOT):
    """The website whose acceptance is due. A later one waits for the one before it."""
    for name in order(root):
        if not (Path(root) / name / "site.json").exists():
            return {"website": name, "wartet_auf": []}
        state = report(load(name, root))
        if not state["abgenommen"]:
            return {"website": name, "wartet_auf": state["fehlt_zur_abnahme"] + state["fehler"]}
    return {"website": None, "wartet_auf": []}


def _map_references(loaded):
    """Resolve the declared states once. Export symbolic aliases, never matched page text."""
    site = loaded["site"]
    needed = {name for f in site["funktionen"] for name in f["zustaende"]}
    references = {}
    for state in site["zustaende"]:
        name = state["id"]
        if name not in needed:
            continue
        key = ident(state["karte"], f"{name}.karte")
        card = loaded["karten"].get(key)
        need(card is not None, f"{name}: missing surface {key}")
        surface.validate(card)
        need(card["id"] == key and card["flaeche"]["art"] == "website"
             and card["flaeche"]["id"] == site["host"], f"{name}: wrong surface")
        # inspect uses one() for every pattern, then checks the geometry of the areas.
        faults = inspect(state, card["elemente"])["fehler"]
        need(not faults, f"{name}: {', '.join(faults)}")
        anchors = sorted(state["anker"])
        need(not any(surface.PRIVATE.search(i) for i in [name, key, *anchors]),
             f"{name}: private surface reference")
        references[name] = {"zustand": name, "karte": key, "version": card["version"],
                            "sha256": digest(card), "anker": anchors, "host": site["host"]}
    return references


def export(loaded):
    """What KiraBridge takes over: how to find a function and which steps serve it."""
    site = loaded["site"]
    references = _map_references(loaded)
    functions = []
    for f in site["funktionen"]:
        entry = {"id": f["id"], "titel": f["titel"], "worte": f["worte"], "wirkung": f["wirkung"],
                 "ablauf": f["ablauf"],
                 "geprueft": standing(site, f, loaded["belege"])["stufe"]}
        if "hinweis" in f:
            entry["hinweis"] = f["hinweis"]
        if f["zustaende"]:
            entry["masken"] = [references[name] for name in f["zustaende"]]
        functions.append(entry)
    return {"format": "kb-sitefunctions/1", "website": site["id"], "name": site["name"],
            "version": site["version"], "rubrik": section(site["id"], loaded["ordner"].parent),
            "funktionen": functions}
