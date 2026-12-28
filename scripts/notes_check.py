"""Native check of the Notes text card on notes and a folder the run makes itself.

    python -B -m scripts.notes_check cards/drafts/notes-text

Every other note must keep its id and modification date. Titles and texts of notes that
are not the run's own are never read out or printed. Evidence is written only for actions
whose every case passed. Deleted test notes stay in "Recently Deleted" of Notes.
"""

import json
import platform
import signal
import statistics
import tempfile
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

from appatlas import discover, execpath, notes_adapter as notes, package, robot, schema

RUN = "atlas-" + uuid.uuid4().hex[:8]
CURLY = str.maketrans({"'": "\u2019"})
TITLES = ("eins", "Ümläute ß 🎹", "mit 'Apostroph' & <Winkeln>", "lang " + "x" * 80,
          "[Klammer], #1")
BODIES = ("eine Zeile", "zwei\nZeilen", "  eingerückt\n    tiefer", "a  b   c\n\nnach Leerzeile",
          "\"Zitat\" \\ /pfad & <tag> &amp;")
PARAMS = {"folders": (), "list": (), "find": ("query",), "read": ("note",), "create": ("text",),
          "create_in": ("folder", "text"), "append": ("note", "text", "formatting"),
          "edit": ("note", "old", "new", "formatting"),
          "replace": ("note", "text"), "rename": ("note", "title", "formatting"), "move": ("note", "folder"), "delete": ("note",)}


PARAMS.update({k: notes.OPERATIONS[k][1] for k in ['create_folder', 'rename_folder', 'delete_empty_folder', 'list_folder', 'attachments', 'accounts']})


def card():
    def action(name, effect, title, capability):
        return {"id": name, "title": title, "effect": effect, "capability": capability,
                "params": {p: {"type": "text"} for p in PARAMS[name]},
                "routes": [{"id": "apple-events", "kind": "adapter", "adapter": notes.ADAPTER,
                            "operation": name,
                            "params": {p: "{%s}" % p for p in PARAMS[name]}}]}

    app = discover.macos_app("/System/Applications/Notes.app")[0]
    host = discover.host()
    return {
        "format": "kb-appcard/2", "id": "macos.com.apple.notes.text", "version": 4,
        "platform": "macos", "app": {"id": "com.apple.Notes", "name": "Notes (Textnotizen)"},
        "compat": {"builds": [{"version": app["version"], "build": app["build"]}],
                   "archs": [host["arch"]], "locales": [host["locale"]]},
        "layers": [], "origin": {"author": "KiraBridge App Atlas",
                                 "sources": ["Notes-Skriptwörterbuch, gemessen 25.12.2026"]},
        "actions": [
            action("create_folder", "write", "Ordner für Notizen erstellen", "folder.create"),
            action("rename_folder", "destructive", "Ordner für Notizen umbenennen", "folder.rename"),
            action("delete_empty_folder", "destructive", "Leeren Ordner für Notizen löschen mit bestätigtem Namen und Ordner-ID", "folder.delete_empty"),
            action("list_folder", "read", "Notizen im Ordner auflisten", "folder.notes"),
            action("attachments", "read", "Anhänge der Notiz auflisten", "note.attachments"),
            action("accounts", "read", "Notizen Accounts auflisten", "accounts.list"),
            action("folders", "read", "Notizordner mit Anzahl auflisten", "folders.list"),
            action("list", "read", "Notizen auflisten, neueste zuerst", "notes.list"),
            action("find", "read", "Notiz nach Titel oder Text suchen", "notes.find"),
            action("read", "read", "Notiz lesen", "note.read"),
            action("create", "write", "Neue Notiz anlegen", "note.create"),
            action("create_in", "write", "Neue Notiz in einem Ordner anlegen", "note.create_in"),
            action("append", "destructive", "Text an eine Notiz anhängen", "note.append"),
            action("edit", "destructive", "Textstelle in einer Notiz ändern", "note.edit"),
            action("replace", "destructive", "Text einer Notiz ersetzen", "note.replace"),
            action("rename", "destructive", "Notiz umbenennen", "note.rename"),
            action("move", "write", "Notiz in einen Ordner verschieben", "note.move"),
            action("delete", "destructive", "Notiz löschen", "note.delete"),
        ],
    }


def script(code):
    done = subprocess.run(["/usr/bin/osascript", "-l", "JavaScript", "-e", code],
                          capture_output=True, text=True, timeout=60, check=True)
    return json.loads(done.stdout)


SNAPSHOT = """const N=Application('Notes'); JSON.stringify([N.folders.notes.id(),
  N.folders.notes.modificationDate()])"""


def snapshot():
    ids, dates = script(SNAPSHOT)
    return {i: d for some, when in zip(ids, dates) for i, d in zip(some, when)}


def main(out):
    out = Path(out).resolve()
    value = card()
    schema.validate(value)
    routes = {a["id"]: a["routes"][0] for a in value["actions"]}
    before = snapshot()
    own = set()
    folder = RUN + " Testordner"
    script("const N=Application('Notes'); const f=N.Folder({name: %s}); "
           "N.defaultAccount.folders.push(f); '0'" % json.dumps(folder))
    other = RUN + " Zielordner"
    script("const N=Application('Notes'); const f=N.Folder({name: %s}); "
           "N.defaultAccount.folders.push(f); '0'" % json.dumps(other))
    count = 0

    def run(operation, **values):
        reply = notes.run(routes[operation], values)
        if reply["accepted"] and operation in ("create", "create_in"):
            own.add(reply["value"]["note"])
        return reply

    def fresh(number):
        """A new note of this run: (id, title, text)."""
        nonlocal count
        count += 1
        title = f"{RUN} {count} {TITLES[number]}".translate(CURLY)
        text = f"{title}\n{BODIES[number]}"
        reply = run("create_in", folder=folder, text=text)
        assert reply["accepted"], reply
        return reply["value"]["note"], title, text

    def plain(text):
        lines = text.replace("\t", "    ").replace("\xa0", " ").split("\n")
        return "\n".join(line.rstrip() for line in lines).rstrip("\n")

    def shown(note):
        return plain(run("read", note=note)["value"]["text"])

    def untouched():
        now = snapshot()
        return all(now.get(i) == d for i, d in before.items() if i not in own)

    def refused(operation, **values):
        try:
            return not run(operation, **values)["accepted"]
        except notes.Blocked:
            return True

    def positive(name, number):
        """(passed, milliseconds of the action itself)"""
        if name == "accounts":
            reply = run(name)
            actual = script("JSON.stringify(Application('Notes').defaultAccount.id())")
            return [a["account"] for a in reply["value"] if a["is_default"]] == [actual], reply["metrics"]["ms"]
        if name in ("create_folder", "rename_folder", "delete_empty_folder"):
            label = f"{RUN} {name} {TITLES[number]}"
            made = run("create_folder", name=label)
            assert made.get("verification") == "readback"
            fid = made["value"]["folder"]
            try:
                reply = made
                if name == "rename_folder":
                    label += " neu"
                    reply = run(name, folder=fid, name=label)
                if name == "delete_empty_folder":
                    reply = run(name, folder=fid, name=label)
                listed = {f["folder"]: f["name"] for f in run("folders")["value"]}
                ok = (fid not in listed and reply.get("verification") == "absent"
                      if name == "delete_empty_folder" else
                      listed.get(fid) == label and reply.get("verification") == "readback")
                return ok, reply["metrics"]["ms"]
            finally:
                if name != "delete_empty_folder":
                    assert run("delete_empty_folder", folder=fid, name=label).get("verification") == "absent"
        if name in ("attachments", "list_folder"):
            note, title, _ = fresh(number)
            if name == "attachments":
                assert run(name, note=note)["value"]["attachments"] == []
                with tempfile.TemporaryDirectory() as tmp:
                    path = Path(tmp) / f"{RUN}-{number}.txt"
                    path.write_text(f"Test {number}", encoding="utf-8")
                    # Fixture setup only. Use only a note ID created in this run.
                    assert note in own
                    script("const N=Application('Notes'); const n=N.folders.byName(%s).notes.byId(%s); "
                           "N.make({new:'attachment',at:n,withData:Path(%s)}); '0'"
                           % (json.dumps(folder), json.dumps(note), json.dumps(str(path))))
                    reply = run(name, note=note)
                    items = reply["value"]["attachments"]
                    ok = (reply["value"]["note"] == note and reply["value"]["total"] == 1
                          and len(items) == 1 and items[0]["name"] == path.name
                          and bool(items[0]["attachment"])
                          and run("read", note=note)["value"]["attachments"] == 1
                          and refused("replace", note=note, text="blocked"))
            else:
                reply = run(name, folder=folder)
                # Notes shortens long displayed names. Check the actual title and full body separately.
                actual = run("read", note=note)["value"]
                row = next(r for r in reply["value"]["notes"] if r["note"] == note)
                chain = json.loads(row["ref"].removeprefix("kbref:"))
                ok = (row["title"] == actual["title"] and row["ref"] == actual["ref"]
                      and chain == [{"class": "folder", "id": reply["value"]["folder"]},
                                    {"class": "note", "id": note}]
                      and actual["text"].splitlines()[0] == title)
            return ok, reply["metrics"]["ms"]
        if name in ("create", "create_in"):
            title = f"{RUN} neu {name} {TITLES[number]}"
            text = f"{title}\n{BODIES[number]}"
            extra = {"folder": folder} if name == "create_in" else {}
            reply = run(name, text=text, **extra)
            ok = reply["accepted"] and reply.get("verification") == "readback" \
                and shown(reply["value"]["note"]) == plain(text)
            return ok, reply["metrics"]["ms"]
        note, title, text = fresh(number)
        part = title.removeprefix(RUN + " ")
        plain_title = title.replace("\u2019", "'")
        # Reading takes part of a title, a change the whole one or the id.
        target = [note, f"  {plain_title} ", title.upper(),
                  part if name in ("folders", "find", "read") else title, note][number]
        if name == "folders":
            reply = run("folders")
            return any(f["name"] == folder and f["notes"] >= 1 for f in reply["value"]), \
                reply["metrics"]["ms"]
        if name == "list":
            reply = run("list")
            listed = reply["value"]["notes"]
            return listed[0]["note"] == note and reply["value"]["total"] >= len(listed), \
                reply["metrics"]["ms"]
        if name == "find":
            word = title if number < 4 else f"nurimtext{count}{RUN}"
            if number == 4:  # found through the text alone
                run("append", note=note, text=word)
            reply = run("find", query=word)
            value = reply["value"]
            ok = [n["note"] for n in value["notes"]] == [note] \
                and value["where"] == ("text" if number == 4 else "title")
            if number == 4:  # a title that holds it too must not hide the text
                named = run("create", text=f"{RUN} {word}")["value"]["note"]
                own.add(named)
                value = run("find", query=word)["value"]
                ok = ok and value["total"] == 2 and value["where"] == "title and text" \
                    and [(n["note"], n["where"]) for n in value["notes"]] == [
                        (named, "title"), (note, "text")]
            return ok, reply["metrics"]["ms"]
        if name == "read":
            reply = run("read", note=target)
            return reply["accepted"] and plain(reply["value"]["text"]) == plain(text), \
                reply["metrics"]["ms"]
        if name == "append":
            more = BODIES[(number + 2) % 5]
            reply = run("append", note=target, text=more)
            return reply["accepted"] and reply.get("verification") == "readback" \
                and shown(note) == plain(text + "\n" + more), reply["metrics"]["ms"]
        if name == "edit":
            old = BODIES[number].split("\n")[-1].strip()
            fresh_part = ["neu & <x>", "", "a  b", "zwei\nZeilen", "€ 🎹"][number]
            reply = run("edit", note=target, old=old, new=fresh_part)
            return reply["accepted"] and reply.get("verification") == "readback" \
                and shown(note) == plain(text.replace(old, fresh_part)), reply["metrics"]["ms"]
        if name == "replace":
            new = f"{RUN} ersetzt {count} {TITLES[number]}\n{BODIES[(number + 1) % 5]}"
            reply = run("replace", note=target, text=new)
            return reply["accepted"] and reply.get("verification") == "readback" \
                and shown(note) == plain(new), reply["metrics"]["ms"]
        if name == "rename":
            new = f"{RUN} neuer Titel {count} {TITLES[(number + 1) % 5]}"
            reply = run("rename", note=target, title=new)
            return reply["accepted"] and reply.get("verification") == "readback" \
                and shown(note) == plain(new + "\n" + text.split("\n", 1)[1]), \
                reply["metrics"]["ms"]
        if name == "move":
            reply = run("move", note=target, folder=other)
            there = run("find", query=title)["value"]["notes"]
            return reply["accepted"] and reply.get("verification") == "readback" \
                and [n["folder"] for n in there] == [other] and shown(note) == plain(text), \
                reply["metrics"]["ms"]
        reply = run("delete", note=target)
        return reply["accepted"] and reply.get("verification") == "absent" \
            and refused("read", note=note), reply["metrics"]["ms"]

    def negative(name):
        missing = RUN + " gibt es nicht"
        held = snapshot()
        if name == "accounts":
            ok = len({a["account"] for a in run(name)["value"]}) == len(run(name)["value"])
        elif name == "create_folder":
            ok = refused(name, name=folder) and refused(name, name=" ")
        elif name == "rename_folder":
            ok = refused(name, folder=missing, name=other)
        elif name == "delete_empty_folder":
            fid = next(f["folder"] for f in run("folders")["value"] if f["name"] == folder)
            ok = refused(name, folder=fid, name=folder) and refused(name, folder=fid, name=other)
        elif name == "list_folder":
            ok = refused(name, folder=missing)
        elif name == "attachments":
            ok = refused(name, note=missing)
        elif name == "folders":
            ok = refused("find", query=" ")
        elif name == "list":
            ok = len(run("list")["value"]["notes"]) <= 25
        elif name == "find":
            ok = run("find", query=missing)["value"]["total"] == 0
        elif name == "create":
            ok = refused("create", text="  ") and refused("create", text="a\x07b")
        elif name == "create_in":
            ok = refused("create_in", folder=missing, text="x")
        else:  # several notes of this run match, or none: nothing may happen
            more = {"append": {"text": "x"}, "edit": {"old": "eine", "new": "x"}, "replace": {"text": "x"}, "rename": {"title": "x"},
                    "move": {"folder": other}}.get(name, {})
            ok = refused(name, note=RUN, **more) and refused(name, note=missing, **more)
            if name != "read":  # one note only, but just a part of its title
                only = fresh(0)[1].removeprefix(RUN + " ").removesuffix(" eins")
                held = snapshot()
                ok = ok and refused(name, note=only, **more)
            if name in notes.FORMATTING:  # a list may be a checklist: only with consent
                title = f"{RUN} liste {name}"
                made = script(
                    "const f=Application('Notes').folders.byName(%s); "
                    "const n=Application('Notes').Note({body:'<div>'+%s+'</div><ul><li>eine</li>"
                    "</ul>'}); f.notes.push(n); JSON.stringify(n.id())"
                    % (json.dumps(folder), json.dumps(title)))
                own.add(made)
                held = snapshot()
                ok = ok and refused(name, note=made, **more) and snapshot() == held
                return ok and run(name, note=made, formatting="may_change", **more)["accepted"]
        return ok and snapshot() == held

    receipts, done = [], []
    try:
        fresh(0)
        fresh(0)
        for action in value["actions"]:
            name, route = action["id"], action["routes"][0]
            results = [positive(name, number) for number in range(5)]
            cases = {"positive": "pass" if all(r[0] for r in results) else "fail",
                     "negative": "pass" if negative(name) else "fail",
                     "control_unchanged": "pass" if untouched() else "fail"}
            times = sorted(r[1] for r in results)
            print(name, cases, [r[0] for r in results], round(statistics.median(times)),
                  flush=True)
            if set(cases.values()) != {"pass"}:
                continue
            host = discover.host()
            host.update(value["compat"]["builds"][0])
            receipts.append({
                "format": "kb-receipt/1", "mode": "native", "action": name, "route": route["id"],
                "digest": schema.action_digest(value, action, route),
                "plan_sha256": schema.digest(Path(__file__).read_bytes()),
                "oracle": "own_objects+separate_apple_events_read",
                "host": {k: host[k]
                         for k in ("platform", "os", "arch", "locale", "version", "build")},
                "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "python": platform.python_version(), "runs": 5, "passed": 5, "variants": 5,
                "cases": cases,
                "metrics": {"p50_ms": round(statistics.median(times), 1),
                            "p95_ms": round(times[-1], 1)},
                "ack_reliable": True,
                "path": execpath.fingerprint("adapter", notes.ADAPTER),
                "adapter": {"library": "app-atlas", "adapter": notes.ADAPTER,
                            "sha256": notes.fingerprint()}})
            done.append(name)
    finally:
        left = script(
            "const N=Application('Notes'); const own=%s; let n=0; "
            "const f=N.folders.byName(%s); const g=N.folders.byName(%s); "
            "const names=N.folders.name(), fids=N.folders.id(), all=N.folders.notes.id(); "
            "all.forEach((ids,k)=>{if(['Recently Deleted','Zuletzt gelöscht'].includes(names[k]))"
            "return; ids.filter(i=>own.includes(i)).forEach(i=>{"
            "N.delete(N.folders.byId(fids[k]).notes.byId(i)); n++})}); "
            "if(f.exists() && f.notes.length===0) N.delete(f); "
            "if(g.exists() && g.notes.length===0) N.delete(g); "
            "JSON.stringify({removed:n, folder:f.exists()})"
            % (json.dumps(sorted(own)), json.dumps(folder), json.dumps(other)))
        print("cleanup", left, "own notes made", len(own), flush=True)
    if done:
        value = {**value, "actions": [a for a in value["actions"] if a["id"] in done]}
        out.mkdir(parents=True, exist_ok=True)
        robot.checkpoint(out, value, receipts)
        (out / f"{value['id']}-{value['version']}.kbcard").write_bytes(
            package.build(value, receipts))
    print("verified", len(done), "of 18")


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda *_: sys.exit("stopped"))  # still cleans up
    main(sys.argv[1])
