"""The website bot: checks page states and flows of a profile through KiraBridge.

It operates nothing itself. KiraBridge's browser cards do, in the person's own Chrome, with the
switch and the releases of the overlay. A run opens each page of the profile once, reads only what
belongs to the person, and stops at a login or a security check. It never calls a card that
publishes, sends or deletes at the website: such functions are proven by a trial with the person,
which `record` takes down."""

import json
import re
import shutil
import subprocess
import tempfile
import time
from datetime import datetime
from pathlib import Path

from . import site as sites
from . import surface
from .schema import CardError, digest, need

LIMIT = 100  # seconds for one card; filling a form with photos takes about 30
STOPS = ("anmeldung_noetig", "seite_sperrt", "schablone_aus", "pausiert", "kein_tab",
         "chrome_antwortet_nicht", "browser_zu", "reiter_weg")


class Stopped(RuntimeError):
    """The person has to act first. Nothing is tried again."""


class Bridge:
    """KiraBridge as it is started from a command line."""

    def __init__(self, program="kirabridge"):
        # On Windows a name without its ending finds an .exe only, not a start file.
        self.program = shutil.which(str(program)) or str(program)

    def call(self, card, params=None):
        done = subprocess.run(
            [self.program, "browser", card, "-"],
            # Through the input: a Windows start file would trip over quotes and percent signs.
            input=json.dumps(params or {}, ensure_ascii=False).encode(),
            capture_output=True, timeout=LIMIT, check=False)
        try:
            return json.loads(done.stdout.decode("utf-8"))
        except ValueError:
            said = (done.stderr or done.stdout).decode("utf-8", "replace")
            raise CardError(f"KiraBridge gave no answer to {card}: {said[-200:]}") from None

    def version(self):
        done = subprocess.run([self.program, "--version"], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=30, check=False)
        name = (done.stdout or done.stderr).strip()[:60] or "unbekannt"
        # A development copy carries the number of the last release; the commit tells them apart.
        folder = Path(shutil.which(self.program) or self.program).resolve().parent
        commit = subprocess.run(["git", "-C", str(folder), "rev-parse", "--short=8", "HEAD"],
                                capture_output=True, text=True, encoding="utf-8",
                                errors="replace", timeout=30, check=False)
        return f"{name} {commit.stdout.strip()}".strip() if commit.returncode == 0 else name


def stamp():
    return datetime.now().astimezone().isoformat(timespec="microseconds")


def halt(answer):
    reason = answer.get("wartet_auf") or answer.get("fehler")
    if reason in STOPS:
        raise Stopped(f"{reason}: {answer.get('hinweis', '')}")


class OneTab:
    """A bridge that stays in one tab: an answer from another one ends the run."""

    def __init__(self, bridge, tab):
        self.bridge, self.tab = bridge, tab

    def call(self, card, params=None):
        answer = self.bridge.call(card, params)
        other = answer.get("im_reiter", self.tab)
        if other != self.tab:
            raise Stopped(f"anderer_reiter: begonnen in Reiter {self.tab}, Antwort aus {other}")
        return answer


def settle_tab(bridge, wanted=None):
    """The one tab a run works in. The run opens pages there, so among several it is not guessed."""
    ready = bridge.call("schablone.stand")
    halt(ready)
    on = [t for t in ready.get("tabs", []) if t.get("schablone") in ("an", "arbeitet")]
    if wanted is None and len(on) > 1:
        raise Stopped("mehrere_reiter: --tab angeben, eingeschaltet sind "
                      + ", ".join(f"{t['tab']} ({t['seite'][:40]})" for t in on))
    if wanted is not None:
        if wanted not in [t["tab"] for t in on]:
            raise Stopped(f"Reiter {wanted} ist nicht da oder nicht eingeschaltet")
        chosen = bridge.call("browser.reiter", {"reiter": wanted})
        halt(chosen)
        need(chosen.get("ok"), f"tab not chosen: {chosen.get('hinweis', '')}")
        return OneTab(bridge, wanted)
    if not ready.get("bedienbar"):
        raise Stopped(f"Schablone nicht bereit: {ready.get('hinweis', '')}")
    return OneTab(bridge, on[0]["tab"]) if on else bridge


def locate(loaded, bridge, state_id, anchor, tab, service):
    """Read the selected tab once. Never open, select, scroll, fill or save a page."""
    from .window_service import numbers, payload, rows
    states = [s for s in loaded["site"]["zustaende"] if s["id"] == state_id]
    need(len(states) == 1 and anchor in states[0]["anker"], "unknown state or anchor")
    state = states[0]
    mask = loaded["karten"].get(state["karte"])
    need(mask and mask["flaeche"]["art"] == "website" and
         mask["flaeche"]["id"] == loaded["site"]["host"], "website mask unavailable")
    element = sites.one(state["anker"][anchor], mask["elemente"])
    need(isinstance(element, dict) and element["wirkung"] == "bedienen"
         and not element.get("in_jeder_zeile"), "ambiguous or protected anchor")
    data = payload(service)
    # Whitelist the service identity and geometry. No titles or other window content.
    fields = ("window_id", "owner_pid", "owner_bundle_id", "owner_active",
              "application_start", "layer", "on_screen", "revision",
              "foreground", "minimized", "visible", "class_name")
    safe = []
    for row in rows(data):
        ref = {k: row[k] for k in fields if k in row}
        for key in ("rect", "bounds"):
            if key in row:
                ref[key] = {k: v for k, v in row[key].items()
                            if k.lower() in ("x", "y", "width", "height")}
        if "target" in row:
            ref["target"] = {k: row["target"].get(k)
                             for k in ("hwnd", "pid", "thread_id", "process_created_100ns")}
        safe.append(ref)
    frame = {"windows": safe, "truncated": False}
    if "coordinate_space" in data:
        frame["coordinate_space"] = data["coordinate_space"]
    answer = OneTab(bridge, tab).call("schablone.karte", {
        "fenster": frame, "suche": element["id"], "reiter": tab})
    halt(answer)
    screen = answer.get("abgleich", {})
    need(answer.get("ok") and answer.get("passt") is True
         and answer.get("karte") == mask["id"] and answer.get("version") == mask["version"]
         and answer.get("surface_sha256") == digest(mask), "different page mask")
    need(screen.get("window_service") == "stimmt überein"
         and screen.get("sicher") in ("gemessen", "berechnet")
         and screen.get("einheit") in ("Punkte", "Bildschirmpixel"), "window not confirmed")
    hits = answer.get("elemente", [])
    need(len(hits) == 1 and hits[0]["id"] == element["id"]
         and hits[0].get("sichtbar") is True and hits[0].get("bedienbar") is not False
         and hits[0].get("im_bild") is not False and not hits[0].get("grund")
         and not hits[0].get("verdeckt"), "control ambiguous, invisible or obstructed")
    return {"karte": mask["id"], "version": mask["version"], "anker": anchor,
            "center": numbers(hits[0].get("bildschirm"), 2), "unit": screen["einheit"],
            "basis": screen["sicher"], "effect_attempted": False}


def see(bridge, state):
    """The state as it is on the page now: recognised, every anchor once, areas apart."""
    # A map answer holds a limited number of controls, so the rest is asked for by anchor.
    answer = bridge.call("schablone.karte")
    halt(answer)
    if not answer.get("ok"):
        return {"erkannt": None, "bereiche": {}, "fehler": [answer.get("hinweis", "keine Karte")]}
    live = {e["id"]: e for e in answer["elemente"]}
    need(len(live) == len(answer["elemente"]), "ambiguous controls")
    for pattern in state["anker"].values():
        # One hit for a pattern may have a twin that the limited answer left out.
        if "*" in pattern or isinstance(sites.one(pattern, live.values()), int):
            word = max(re.split(r"[*.]", pattern), key=len)
            more = bridge.call("schablone.karte", {"suche": word})
            halt(more)
            if not more.get("ok"):
                return {"erkannt": answer["karte"], "bereiche": {},
                        "fehler": [f"{pattern}: {more.get('hinweis', 'keine Antwort')}"]}
            need(more.get("karte") == answer["karte"] and more.get("passt") is True,
                 "page changed during anchor resolution")
            need(len({e["id"] for e in more["elemente"]}) == len(more["elemente"]),
                 "ambiguous filtered controls")
            for entry in more["elemente"]:
                live[entry["id"]] = entry
    elements = [{"id": key, "relativ": e["rechteck"]} for key, e in live.items()]
    result = sites.inspect(state, elements)
    if answer["karte"] != state["karte"]:
        result["fehler"].insert(0, f"Seite als {answer['karte']} erkannt")
    if not answer["passt"]:
        result["fehler"].append(f"Karte passt nur zu {round(answer['uebereinstimmung'] * 100)} %")
    return {"erkannt": answer["karte"], "uebereinstimmung": answer["uebereinstimmung"],
            "anderes_format": answer["darstellung_anders"], **result}


def visit(bridge, state, draft=None):
    """Go to one state and look at it. Returns the finding with the time it took."""
    given = {k: draft if v == "{testentwurf}" else v
             for k, v in state["erreichen"]["angaben"].items()}
    begin = time.monotonic()
    answer = bridge.call(state["erreichen"]["karte"], given)
    halt(answer)
    if not answer.get("ok"):
        return {"zustand": state["id"], "ms": None, "bereiche": {},
                "fehler": [f"nicht erreicht: {answer.get('hinweis', '')[:160]}"]}
    reached = round((time.monotonic() - begin) * 1000)
    seen = see(bridge, state)
    if missing := answer.get("offen"):
        seen["fehler"].append(f"nicht ausgefüllt: {str(missing)[:200]}")
    return {"zustand": state["id"], "ms": reached, **seen}


def proof(site, function, level, passed, seen, bridge_version, ms=None, basis="recorded"):
    entry = {"format": sites.PROOF, "website": site["id"], "funktion": function["id"],
             "probe_digest": digest(function["probe"]), "basis": basis,
             "digest": sites.function_digest(site, function), "stufe": level, "bestanden": passed,
             "am": stamp(), "kirabridge": bridge_version, "beobachtet": seen}
    if ms is not None:
        entry["ms"] = ms
    return sites.check_proof(entry, site)


def keep(loaded, entry):
    folder = loaded["ordner"] / "belege"
    folder.mkdir(exist_ok=True)
    key = digest(entry)
    try:
        stream = (folder / f"{key}.json").open("x", encoding="utf-8")
    except FileExistsError:
        # Two observations may share a clock tick and duration. Preserve both
        # without changing the timestamp or repeating the website operation.
        stream = tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=folder,
                                             prefix=key + "-", suffix=".json", delete=False)
    with stream as file:
        json.dump(entry, file, ensure_ascii=False, indent=1)
        file.write("\n")
    loaded["belege"].append(entry)


def check(loaded, bridge, draft=None, log=lambda _: None, only=(), tab=None):
    """One pass over the website, or over the states in `only`. Reading functions are tried,
    nothing is changed there."""
    site, version, seen, reading = loaded["site"], bridge.version(), {}, []
    basis = "response" if type(bridge) is Bridge else "simulated"
    level = "live" if basis == "response" else "uebungsseite"
    if site["zustaende"]:
        bridge = settle_tab(bridge, tab)

    def read(function):
        probe = function["probe"]["lesen"]
        begin = time.monotonic()
        answer = bridge.call(probe["karte"], probe["angaben"])
        halt(answer)
        ms = round((time.monotonic() - begin) * 1000)
        missing = [k for k in probe["felder"] if answer.get(k) is None or answer[k] == ""]
        faults = [f"{s}: {e}" for s in function["zustaende"]
                  for e in seen.get(s, {"fehler": ["nicht geprüft"]})["fehler"]]
        passed = answer.get("ok") is True and bool(probe["felder"]) and not missing and not faults
        shown = {k: v for k, v in answer.items() if k in probe["felder"]}
        if passed and any(v == [] or v == {} for v in shown.values()):
            # A reader that finds nothing looks the same as one that is broken.
            reading.append({"funktion": function["id"], "bestanden": None, "ms": ms,
                            "befund": "Liste ist leer, kein Beleg"})
            log(f"{function['id']}: Liste ist leer, kein Beleg")
            return
        # How much the person has there is not written down.
        # A non-empty response is evidence of reachability, not independent verification.
        text = ("Antwortfelder vorhanden, Inhalt nicht unabhängig geprüft" if passed
                else "Lesefehler, fehlendes Feld oder unklarer Zustand")
        keep(loaded, proof(site, function, level, passed, text, version, ms, basis))
        reading.append({"funktion": function["id"], "bestanden": passed, "ms": ms, "befund": text})
        log(f"{function['id']}: {text}")

    pending = [f for f in site["funktionen"] if "lesen" in f["probe"]]
    unknown = set(only) - {s["id"] for s in site["zustaende"]}
    need(not unknown, f"no state {sorted(unknown)}")
    for state in site["zustaende"]:
        if only and state["id"] not in only:
            continue
        if state["erreichen"].get("vorher") and not draft:
            seen[state["id"]] = {"zustand": state["id"], "ms": None, "bereiche": {},
                                 "fehler": ["nicht geprüft: braucht einen Testentwurf"]}
            continue
        seen[state["id"]] = visit(bridge, state, draft)
        log(f"{state['id']}: {seen[state['id']]['fehler'] or 'in Ordnung'}")
        if state["erreichen"].get("vorher"):
            # Our own test entries: given up here, so Chrome need not ask the person about them.
            left = bridge.call("browser.oeffnen", {"seite": "start", "verwerfen": True})
            halt(left)
            need(left.get("ok"), f"form not left: {left.get('hinweis', '')}")
        # A reading function is tried while its last page is open: no page is opened twice.
        for function in [f for f in pending if set(f["zustaende"]) <= set(seen)]:
            pending.remove(function)
            read(function)
    if not site["zustaende"]:
        # Such a website is not operated in its pages, so there is no tab and no overlay.
        for function in pending:
            read(function)
    if draft:
        for function in site["funktionen"]:
            if function["id"] == "anzeige.ausfuellen" and set(function["zustaende"]) <= set(seen):
                faults = [e for s in function["zustaende"] for e in seen[s]["fehler"]]
                keep(loaded, proof(site, function, level, not faults,
                                   "Formularzustand nicht bestätigt" if faults else
                                   "Formularzustand und Anker erkannt, Feldinhalte unbestätigt",
                                   version, seen["anzeige-formular"]["ms"], basis))
    return {"website": site["id"], "am": stamp(), "kirabridge": version,
            "zustaende": list(seen.values()), "gelesen": reading,
            "basis": basis, "funktionsnachweis": False,
            "bestanden": bool(seen or reading) and not any(s["fehler"] for s in seen.values())
            and all(r["bestanden"] is True for r in reading)}


def learn(loaded, bridge, log=lambda _: None, tab=None):
    """Fetch the maps of all states that open without filling anything in."""
    folder, result = loaded["ordner"] / "karten", []
    folder.mkdir(exist_ok=True)
    bridge = settle_tab(bridge, tab)
    for state in loaded["site"]["zustaende"]:
        if state["erreichen"].get("vorher"):
            continue
        answer = bridge.call(state["erreichen"]["karte"], state["erreichen"]["angaben"])
        halt(answer)
        need(answer.get("ok"), f"{state['id']} not reached: {answer.get('hinweis', '')}")
        taken = bridge.call("schablone.erfassen")
        halt(taken)
        need(taken.get("ok"), f"{state['id']}: {taken.get('hinweis', '')}")
        whole = bridge.call("schablone.karten", {"karte": taken["karte_der_seite"]})
        halt(whole)
        need(len(whole.get("bedienkarten", [])) == 1, "expected exactly one surface")
        card = whole["bedienkarten"][0]
        # Which monitor the person uses is nobody's business.
        card["darstellung"]["bildschirm"] = None
        surface.validate(card)
        need(card["flaeche"]["id"] == loaded["site"]["host"], "another website is open")
        need(card["id"] == state["karte"] and card["flaeche"]["art"] == "website",
             "another page was captured")
        faults = sites.inspect(state, card["elemente"])["fehler"]
        if not faults:
            path = folder / f"{card['id']}.json"
            if path.exists():
                old = path.read_bytes()
                archive = folder / "history" / (digest(old) + ".json")
                archive.parent.mkdir(exist_ok=True)
                if not archive.exists():
                    with archive.open("xb") as file:
                        file.write(old)
                need(archive.read_bytes() == old and path.read_bytes() == old,
                     "map changed during capture")
            with tempfile.NamedTemporaryFile(dir=folder, delete=False) as file:
                file.write((json.dumps(card, ensure_ascii=False, indent=1) + "\n").encode())
            Path(file.name).replace(path)
            loaded["karten"][card["id"]] = card
        result.append({"zustand": state["id"], "karte": card["id"], "version": card["version"],
                       "ergebnis": taken["ergebnis"], "fehler": faults})
        log(f"{state['id']}: {taken['ergebnis']} {faults or ''}")
    return result


def finding(loaded, bridge):
    """Whether KiraBridge finds every function from the everyday sentences of its trial."""
    rows = []
    for function in loaded["site"]["funktionen"]:
        for words in function["probe"]["auftraege"]:
            answer = bridge.call("karten", {"suche": words})
            hits = [f["funktion"] for f in answer.get("funktionen", [])]
            rows.append({"auftrag": words, "soll": function["id"], "gefunden": hits,
                         "platz": hits.index(function["id"]) + 1 if function["id"] in hits else 0,
                         "zeichen": len(json.dumps(answer, ensure_ascii=False))})
    first = sum(r["platz"] == 1 for r in rows)
    return {"auftraege": len(rows), "sofort": first,
            "unter_den_ersten": sum(r["platz"] > 0 for r in rows),
            "daneben": [r for r in rows if r["platz"] != 1]}


def tasks(loaded):
    """The sheet for the trial in ChatGPT: only everyday sentences, no card names in them."""
    site = loaded["site"]
    chrome = "Chrome offen, Schablone an" if site["zustaende"] else "Google Chrome vorhanden"
    lines = [f"# {site['name']}: Abnahme in ChatGPT", "",
             ("Voraussetzung: KiraBridge mit den Browser-Karten ist installiert, "
              f"{chrome}."),
             ("Jeden Auftrag wörtlich stellen, ohne Kartennamen zu nennen. "
              "Nur eigene Testdaten verwenden."), ""]
    for f in site["funktionen"]:
        state = sites.standing(site, f, loaded["belege"])
        lines += [f"## {f['titel']['de']}" + ("" if f["pflicht"] else " (nicht Pflicht)"), "",
                  f"- Funktion: `{f['id']}`, bisher: {state['stufe']}",
                  f"- Auftrag: „{f['probe']['auftraege'][0]}“",
                  f"- Erwartet: {f['probe']['erwartet']}",
                  f"- Gegenprobe: {f['probe']['gegenprobe']}"]
        if f["wirkung"] == "freigabe":
            lines.append("- Den Klick im Freigabefenster macht der Mensch.")
        lines += [(f"- Eintragen: `appatlas web record {site['id']} {f['id']} --level chatgpt "
                   "--passed --ms ZEIT --seen \"…\"` (sonst `--failed`)"), ""]
    return "\n".join(lines)


def record(loaded, function_id, level, passed, seen, version, ms=None):
    """Take down a trial that was not run by the bot. A missing remark is no evidence."""
    site = loaded["site"]
    function = next((f for f in site["funktionen"] if f["id"] == function_id), None)
    need(function, f"no function {function_id}")
    need(len(seen.split()) >= 3, "say what was seen at the website")
    entry = proof(site, function, level, passed, seen, version, ms)
    keep(loaded, entry)
    return entry


def begin(name, root=sites.ROOT):
    """Start the profile of a website. Refused while one before it has neither been accepted nor
    prepared as a tested source; several prepared ones share one package and are then accepted
    one by one."""
    need(name in sites.order(root), f"{name} is not in the order of websites")
    need(not (Path(root) / name / "site.json").exists(), f"{name} has a profile already")
    for earlier in sites.order(root)[:sites.order(root).index(name)]:
        if not (Path(root) / earlier / "site.json").exists():
            raise CardError(f"{name} wartet: zuerst {earlier}, es fehlt das Profil")
        state = sites.report(sites.load(earlier, root))
        if not state["abgenommen"] and not sites.prepared(state):
            raise CardError(f"{name} wartet: zuerst {earlier} als geprüften Quellstand sichern")
    folder = Path(root) / name
    (folder / "karten").mkdir(parents=True)
    (folder / "belege").mkdir()
    draft = {"format": sites.FORMAT, "id": name, "version": 1, "name": name, "host": "",
             "zugang": [], "regeln": [], "zustaende": [], "funktionen": []}
    # Not named site.json: it becomes the profile when ways in, terms, states and flows are there.
    path = folder / "site.entwurf.json"
    path.write_text(json.dumps(draft, ensure_ascii=False, indent=1) + "\n", "utf-8")
    return {"angelegt": str(path)}


def arguments(sub):
    web = sub.add_parser("web", help="websites: page states, flows, trials")
    act = web.add_subparsers(dest="web", required=True)
    for name, about in (("locate", "locate an anchor in the current tab without navigation"),
                        ("status", "what is proven, what is missing"),
                        ("check", "try the reading functions and all page states live"),
                        ("learn", "fetch the page maps through KiraBridge"),
                        ("find", "does KiraBridge find each function from everyday sentences"),
                        ("tasks", "sheet for the trial in ChatGPT"),
                        ("export", "file KiraBridge takes over"),
                        ("record", "take down a trial"),
                        ("new", "start the next website once those before are tested sources")):
        s = act.add_parser(name, help=about)
        s.add_argument("site")
        if name in ("check", "learn", "find", "record", "locate"):
            s.add_argument("--kirabridge", default="kirabridge", help="program to use")
        if name in ("check", "learn"):
            s.add_argument("--tab", type=int, help="number of the browser tab to work in")
        if name == "locate":
            s.add_argument("state")
            s.add_argument("anchor")
            s.add_argument("--tab", type=int, required=True)
            s.add_argument("--window", type=Path, required=True, help="Window Service response")
        if name == "check":
            s.add_argument("--draft", help="id of a test draft: also fills the form, saves nothing")
            s.add_argument("--state", action="append", default=[], help="only this page state")
        if name == "export":
            s.add_argument("--out", required=True)
        if name == "record":
            s.add_argument("function")
            s.add_argument("--level", choices=("uebungsseite", "chatgpt"), required=True)
            result = s.add_mutually_exclusive_group(required=True)
            result.add_argument("--passed", action="store_true")
            result.add_argument("--failed", action="store_true")
            s.add_argument("--seen", required=True, help="what was seen, without private data")
            s.add_argument("--ms", type=int)


def execute(args, log):
    if args.web == "new":
        return begin(args.site), True
    loaded = sites.load(args.site)
    if args.web == "status":
        result = sites.report(loaded)
        return result, not result["fehler"]
    if args.web == "tasks":
        return tasks(loaded), True
    if args.web == "export":
        data = json.dumps(sites.export(loaded), ensure_ascii=False, indent=1) + "\n"
        Path(args.out).write_text(data, "utf-8")
        return {"geschrieben": args.out}, True
    bridge = Bridge(args.kirabridge)
    if args.web == "locate":
        return locate(loaded, bridge, args.state, args.anchor, args.tab,
                      json.loads(args.window.read_text("utf-8"))), True
    if args.web == "record":
        return record(loaded, args.function, args.level, args.passed, args.seen,
                      bridge.version(), args.ms), True
    if args.web == "find":
        result = finding(loaded, bridge)
        return result, result["sofort"] == result["auftraege"]
    if args.web == "learn":
        result = learn(loaded, bridge, log, args.tab)
        return result, not any(r["fehler"] for r in result)
    result = check(loaded, bridge, args.draft, log, args.state, args.tab)
    return result, result["bestanden"]
