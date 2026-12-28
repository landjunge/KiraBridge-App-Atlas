"""Writes card.json and plan.json of the app companions, five different cases per function.

    python3 scripts/headless_apps/cards.py <repo root>      # macOS only
    python3 scripts/headless_apps/release.py                # from the repo root

Fixtures (packages, archives, PDFs, profiles, certificates) are built here and embedded in the
plans. The expected states come from what was put in, never from the tool under test.
"""

import base64
import ctypes
import hashlib
import json
import os
import re
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

OUT = Path(sys.argv[1]) / "cards" / "macos"
TOOLS = Path(__file__).resolve().parents[2] / "appatlas" / "tools" / "native"
IN = {"type": "input_file", "kind": "file"}
INDIR = {"type": "input_file", "kind": "directory"}
OUTF = {"type": "output_file", "kind": "file"}
TEXT = {"type": "text"}


def number(low=1, high=99999, unit=None):
    return {"type": "integer", "min": low, "max": high, **({"unit": unit} if unit else {})}


def b64(data):
    return {"base64": base64.b64encode(data).decode()}


def case(files, values, expect, **extra):
    return {"files": files, "values": values, "expect": expect, **extra}


def card(folder, bundle, name, sources, actions, version=1):
    built, plans = [], {}
    for action in actions:
        route = {"id": "cli", "kind": "cli", "tool": action["tool"], "args": action["args"]}
        if action.get("stdout", True):
            route["stdout"] = "{target}"
        params = action["params"]
        built.append({"id": action["id"], "title": action["title"],
                      "effect": "write" if "target" in params else "read",
                      "capability": f"{folder}.{action['id']}", "on_existing": "fail",
                      "params": params,
                      "intents": {"de": action["de"], "en": action["en"]}, "routes": [route]})
        positive = action["positive"]
        assert len({json.dumps(c, sort_keys=True) for c in positive}) == 5, action["id"]
        plans[action["id"]] = {"positive": positive, "negative": action["negative"]}
    data = {"format": "kb-appcard/2", "id": f"macos.{bundle.lower()}", "version": version,
            "platform": "macos", "app": {"id": bundle, "name": name},
            "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                       "locales": ["de"]},
            "layers": [], "actions": built,
            "origin": {"author": "KiraBridge App Atlas", "sources": sources}}
    target = OUT / folder
    target.mkdir(parents=True, exist_ok=True)
    (target / "card.json").write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    (target / "plan.json").write_text(json.dumps(plans, indent=1, ensure_ascii=False) + "\n")


def action(aid, title, de, en, params, tool, args, positive, negative, stdout=True):
    return {"id": aid, "title": title, "de": de, "en": en, "params": params, "tool": tool,
            "args": args, "positive": positive, "negative": negative, "stdout": stdout}


def taken(values):
    """The target already exists: the call must be refused and leave it as it was."""
    return case({"A/out": "bleibt\n"}, {**values, "target": "A/out"},
                [{"file": "A/out", "is": "exact_text", "text": "bleibt\n"}], refused=True)


def missing(values, files=None):
    return case(files or {"A/.keep": ""}, {**values, "target": "A/out"},
                [{"file": "A/out", "is": "absent"}], refused=True)


# A function without input can only differ in where its result goes and what lies around it.
PLACES = (({"A/.keep": ""}, "A/out"),
          ({"A/unter/.keep": ""}, "A/unter/out"),
          ({"A/.keep": "", "A/nachbar.txt": "bleibt\n"}, "A/ergebnis"),
          ({"A/b/c/d/.keep": ""}, "A/b/c/d/bericht"),
          ({"A/.versteckt/.keep": ""}, "A/.versteckt/liste"))


def places(check, extras=None, **expect):
    return [case(files, {"target": target},
                 [{"file": target, "is": check, **expect, **(extras[i] if extras else {})}])
            for i, (files, target) in enumerate(PLACES)]


def plain(aid, title, de, en, tool, args, check, extras=None, **expect):
    return action(aid, title, de, en, {"target": OUTF}, tool, args,
                  places(check, extras, **expect), taken({}))


def looked_up(aid, title, de, en, name, spec, tool, args, check, rows, negative):
    """One value in, one answer out. rows: (value, extra expectation)."""
    return action(aid, title, de, en, {name: spec, "target": OUTF}, tool, args,
                  [case({"A/.keep": ""}, {name: value, "target": "A/out"},
                        [{"file": "A/out", "is": check, **expect}]) for value, expect in rows],
                  missing({name: negative}))


def from_file(aid, title, de, en, tool, args, fixtures, check, broken, params=None,
              suffix="", stdout=True, target="A/out"):
    """One input file per case. fixtures: (name, content, values, expectation)."""
    params = {"source": IN, **(params or {}), "target": OUTF}
    positive = [case({f"A/{name}": content}, {"source": f"A/{name}", **values, "target": target},
                     [{"file": target, "is": check,
                       **({"source": f"A/{name}"} if expect.pop("with_source", False) else {}),
                       **expect}])
                for name, content, values, expect in (
                    (n, c, v, dict(e)) for n, c, v, e in fixtures)]
    refused = case({"A/.keep": "", **({f"A/{broken[0]}": broken[1]} if broken[1] else {})},
                   {"source": f"A/{broken[0]}", **broken[2], "target": target},
                   [{"file": target, "is": "absent"}], refused=True)
    return action(aid, title, de, en, params, tool, args, positive, refused, stdout)


# --- System Information, Audio MIDI Setup, Wireless Diagnostics ------------------------------

def profiler(aid, title, de, en, kind):
    return plain(aid, title, de, en, "system_profiler", ["-json", kind],
                 f"profile_{aid.split('-')[0]}")


card("system-information", "com.apple.SystemProfiler", "System Information",
     ["man system_profiler"], [
    profiler("software-overview", "Systemversion auslesen",
             ["welche macOS-Version läuft", "Systemsoftware auslesen"],
             ["which macOS version is running"], "SPSoftwareDataType"),
    profiler("hardware-overview", "Hardwaredaten auslesen",
             ["welcher Mac ist das", "Arbeitsspeicher und Prozessor auslesen"],
             ["read hardware overview"], "SPHardwareDataType"),
    profiler("storage-volumes", "Volumes und Speicherplatz auslesen",
             ["wie groß ist die Festplatte", "Volumes auflisten"],
             ["list volumes and capacity"], "SPStorageDataType"),
    profiler("displays-list", "Grafikkarten und Bildschirme auslesen",
             ["welche Bildschirme sind angeschlossen"], ["list displays"], "SPDisplaysDataType"),
    profiler("network-services", "Netzwerkdienste auslesen", ["Netzwerkschnittstellen anzeigen"],
             ["list network services"], "SPNetworkDataType"),
    profiler("installs-history", "Installationsverlauf auslesen",
             ["was wurde installiert", "Installationsverlauf zeigen"],
             ["show install history"], "SPInstallHistoryDataType"),
], version=2)
card("audio-midi-setup", "com.apple.audio.AudioMIDISetup", "Audio MIDI Setup",
     ["man system_profiler"], [
    profiler("audio-devices", "Audiogeräte auflisten",
             ["welche Audiogeräte gibt es", "Soundkarten auflisten"], ["list audio devices"],
             "SPAudioDataType"),
], version=2)
card("wireless-diagnostics", "com.apple.wifi.diagnostics",
     "Wireless Diagnostics", ["man system_profiler"], [
    profiler("airport-status", "WLAN-Angaben auslesen",
             ["WLAN-Status anzeigen", "welche WLAN-Schnittstellen gibt es"],
             ["show Wi-Fi information"], "SPAirPortDataType"),
], version=2)


# --- Installer, Archive Utility --------------------------------------------------------------

def ownerless(data):
    """The same xar without the builder's account name in its table of contents."""
    header, packed = struct.unpack(">H", data[4:6])[0], struct.unpack(">Q", data[8:16])[0]
    toc = zlib.decompress(data[header:header + packed])
    for tag, value in ((b"user", b"root"), (b"group", b"wheel"), (b"uid", b"0"), (b"gid", b"0")):
        toc = re.sub(rb"<%s>[^<]*</%s>" % (tag, tag), b"<%s>%s</%s>" % (tag, value, tag), toc)
    again = zlib.compress(toc, 9)
    heap = data[header + packed:]
    assert struct.unpack(">I", data[24:28])[0] == 1  # SHA-1 of the packed table, at heap start
    return (data[:8] + struct.pack(">QQ", len(again), len(toc)) + data[24:header] + again
            + hashlib.sha1(again).digest() + heap[20:])


# Five differently shaped folders: one file, several, nested, odd names, many and empty.
TREES = (("einzeln", {"eins.txt": "Nordlicht 47\n"}),
         ("zwei", {"eins.txt": "Nordlicht 47\n", "zwei.txt": "Suedlicht 47\n"}),
         ("tief", {"a/b/unten.txt": "tief unten\n", "oben.txt": "oben\n"}),
         ("namen", {"mit Leerzeichen.txt": "x\n", "Ümlaut ß.txt": "y\n", "(1) 'x'.txt": "z\n"}),
         ("viele", {**{f"datei{i:02}.txt": f"Inhalt {i}\n" for i in range(12)}, "leer.txt": ""}))


def entries(tree):
    found = set()
    for name in tree:
        parts = name.split("/")
        found.update("/".join(parts[:i]) for i in range(1, len(parts) + 1))
    return sorted(found)


packages, xars, aars = [], [], []
os.environ["COPYFILE_DISABLE"] = "1"
for name, tree in TREES:
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for file, text in tree.items():
            path = tmp / "root" / file
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        subprocess.run(["/usr/bin/xattr", "-cr", "root"], cwd=tmp, check=True)
        subprocess.run(["/usr/bin/pkgbuild", "--root", "root", "--identifier",
                        f"de.example.{name}", "--version", "1.0", "p.pkg"],
                       cwd=tmp, check=True, capture_output=True)
        subprocess.run(["/usr/bin/xar", "-cf", "../a.xar", *sorted(os.listdir(tmp / "root"))],
                       cwd=tmp / "root", check=True)
        subprocess.run(["/usr/bin/aa", "archive", "-d", "root", "-o", "a.aar"], cwd=tmp,
                       check=True)
        packages.append((f"{name}.pkg", b64(ownerless((tmp / "p.pkg").read_bytes())), {},
                         {"lines": [".", *(f"./{e}" for e in entries(tree))]}))
        xars.append((f"{name}.xar", b64(ownerless((tmp / "a.xar").read_bytes())), {},
                     {"lines": entries(tree)}))
        aars.append((f"{name}.aar", b64((tmp / "a.aar").read_bytes()), {},
                     {"lines": ["", *entries(tree)]}))


def receipts():
    """Five receipts of this Mac that stay across restarts."""
    found = sorted(Path("/Library/Apple/System/Library/Receipts").glob(
        "com.apple.pkg.CoreTypes.*.plist"))
    return [p.stem for p in found[::max(1, len(found) // 5)]][:5]


card("installer", "com.apple.installer", "Installationsprogramm", ["man pkgutil"], [
    from_file("payload-files", "Inhalt eines Installationspakets auflisten",
              ["was steckt in diesem pkg", "Paketinhalt auflisten"],
              ["list files in an installer package"], "pkgutil",
              ["--payload-files", "{source}"], packages, "line_set", ("fehlt.pkg", None, {})),
    plain("installed-packages", "Installierte Pakete auflisten", ["welche Pakete sind installiert"],
          ["list installed package ids"], "pkgutil", ["--pkgs"], "package_list"),
    looked_up("package-info", "Angaben zu einem installierten Paket",
              ["Version eines installierten Pakets"], ["show info for an installed package"],
              "package", TEXT, "pkgutil", ["--pkg-info-plist", "{package}"], "package_info",
              [(i, {"package": i}) for i in receipts()], "de.example.gibt.es.nicht"),
])

SOURCE_TREES = [case({f"A/d/{f}": t for f, t in tree.items()}, {"source": "A/d", "target": "A/out.aar"},
                     [{"file": "A/out.aar", "is": "apple_archive_of", "source": "A/d"}])
                for _, tree in TREES]
CONTENTS = (("kurz.txt", "Nordlicht 47\n"), ("lang.txt", "Nordlicht 47\n" * 4000),
            ("leer.txt", ""), ("umlaute.txt", "Grüße aus Köln – äöüß €\n" * 30),
            ("binaer.bin", b64(bytes(range(256)) * 64)))


def compressor(algorithm, title, check):
    return from_file(
        f"{algorithm}-compress", title, [f"Datei mit {algorithm} komprimieren"],
        [f"compress a file with {algorithm}"], "compression_tool",
        ["-encode", "-a", algorithm, "-i", "{source}", "-o", "{target}"],
        [(n, c, {}, {"with_source": True}) for n, c in CONTENTS], check, ("fehlt.txt", None, {}),
        stdout=False)


card("archive-utility", "com.apple.archiveutility", "Archivierungsprogramm",
     ["man xar", "man aa", "man compression_tool"], [
    from_file("xar-list", "Inhalt eines XAR-Archivs auflisten", ["xar-Archiv anzeigen"],
              ["list a xar archive"], "xar", ["-tf", "{source}"], xars, "line_set",
              ("fehlt.xar", None, {})),
    from_file("aar-list", "Inhalt eines Apple-Archivs auflisten", ["aar-Archiv anzeigen"],
              ["list an Apple archive"], "aa", ["list", "-i", "{source}"], aars, "line_set",
              ("fehlt.aar", None, {})),
    action("aar-create", "Ordner als Apple-Archiv sichern (unkomprimiert)",
           ["Ordner als aar packen"], ["pack a folder into an Apple archive"],
           {"source": INDIR, "target": OUTF}, "aa",
           ["archive", "-a", "raw", "-d", "{source}", "-o", "{target}"], SOURCE_TREES,
           missing({"source": "A/fehlt"}), stdout=False),
    compressor("zlib", "Datei mit zlib komprimieren (ohne Kopf)", "raw_deflate_of"),
    compressor("lzma", "Datei mit LZMA komprimieren (xz)", "xz_of"),
])


# --- Activity Monitor, Spotlight, Directory Utility, Print Center, Simulator ------------------

def programs():
    """Five long lived processes and their number on this Mac."""
    told = subprocess.run(["/bin/ps", "-axo", "pid=,comm="], capture_output=True, text=True,
                          check=True).stdout.split("\n")
    running = {}
    for line in told:
        pid, _, path = line.strip().partition(" ")
        running.setdefault(path.strip().rpartition("/")[2], int(pid or 0))
    libc = ctypes.CDLL("/usr/lib/libSystem.dylib")
    found = []
    for name in ("launchd", "logd", "syslogd", "configd", "distnoted", "mds", "powerd",
                 "cfprefsd", "opendirectoryd"):
        buffer = ctypes.create_string_buffer(4096)
        if name in running and libc.proc_pidpath(running[name], buffer, 4096) > 0:
            found.append(running[name])
    return found[:5]


card("activity-monitor", "com.apple.ActivityMonitor", "Activity Monitor",
     ["man ps", "man vm_stat"], [
    plain("processes-list", "Laufende Prozesse auflisten", ["was läuft gerade", "Prozessliste"],
          ["list running processes"], "ps", ["-A", "-o", "pid,comm"], "process_table"),
    looked_up("process-program", "Programm zu einer Prozessnummer", ["welches Programm hat diese PID"],
              ["which program has this process id"], "pid", number(), "ps",
              ["-p", "{pid}", "-o", "comm="], "process_path",
              [(p, {"pid": p}) for p in programs()], 99999),
    plain("memory-statistics", "Speicherstatistik auslesen", ["wie voll ist der Arbeitsspeicher"],
          ["show virtual memory statistics"], "vm_stat", ["-c", "1"], "vm_statistics"),
], version=2)

FILES = (("probe.txt", "Nordlicht 47\n"), ("leer.txt", ""), ("gross.txt", "0123456789\n" * 5000),
         ("Ümlaut Datei.txt", "ä\n"), ("daten.bin", b64(bytes(range(256)))))


def attribute(aid, title, de, en, key, check):
    return from_file(aid, title, de, en, "mdls", ["-raw", "-name", key, "{source}"],
                     [(n, c, {}, {"with_source": True}) for n, c in FILES], check,
                     ("fehlt", None, {}))


card("spotlight", "com.apple.Spotlight", "Spotlight", ["man mdls"], [
    attribute("file-size", "Dateigröße aus den Metadaten lesen",
              ["wie groß ist die Datei laut Spotlight"], ["read file size metadata"],
              "kMDItemFSSize", "file_size_text"),
    attribute("file-name", "Dateiname aus den Metadaten lesen", ["Spotlight-Dateiname lesen"],
              ["read file name metadata"], "kMDItemFSName", "file_name_text"),
])


def account(aid, title, de, en, key, category, numbers):
    return looked_up(aid, title, de, en, key, number(0, 999999), "atlas-accounts",
                     [category, "{%s}" % key], f"account_{category}",
                     [(n, {key: n}) for n in numbers], 987654)


card("directory-utility", "com.apple.DirectoryUtility", "Directory Utility",
     ["Apple Collaboration CBIdentity"], [
    account("user-by-id", "Benutzername zu einer Nummer", ["welcher Benutzer hat diese UID"],
            ["look up a user name by id"], "uid", "user", (0, 1, 4, 13, 501)),
    account("group-by-id", "Gruppenname zu einer Nummer", ["welche Gruppe hat diese GID"],
            ["look up a group name by id"], "gid", "group", (0, 1, 2, 3, 4)),
], version=3)

TEXTS = (("kurz.txt", "Nordlicht 47\n"), ("zeilen.txt", "Zeile\n" * 40),
         ("seiten.txt", "Seite um Seite\n" * 200), ("umlaute.txt", "Grüße aus Köln äöüß\n"),
         ("breit.txt", "Wort " * 300 + "\n"))
card("print-center", "com.apple.printcenter", "Print Center (Druckzentrum)", ["man cupsfilter"], [
    from_file("print-preview", "Textdatei als Druck-PDF erzeugen",
              ["Text so als PDF wie beim Drucken", "Druckvorschau als PDF"],
              ["render a text file to a printable PDF"], "cupsfilter", ["{source}"],
              [(n, c, {}, {}) for n, c in TEXTS], "printable_pdf", ("fehlt.txt", None, {}),
              target="A/out.pdf"),
], version=2)
card("simulator", "com.apple.iphonesimulator", "Simulator", ["xcrun simctl help list"], [
    plain(aid, title, de, en, "simctl", ["list", "-j", kind], "simulator_entries", key=kind)
    for aid, title, de, en, kind in (
        ("device-types", "Simulator-Gerätetypen auflisten", ["welche iPhone-Simulatoren gibt es"],
         ["list simulator device types"], "devicetypes"),
        ("runtimes-list", "Simulator-Laufzeiten auflisten",
         ["welche iOS-Versionen hat der Simulator"], ["list simulator runtimes"], "runtimes"))
] + [
    plain("devices-list", "Simulator-Geräte mit Status auflisten",
          ["welche Simulatorgeräte sind gestartet", "Status der Simulatorgeräte"],
          ["list simulator devices and their state"], "simctl", ["list", "-j", "devices"],
          "simulator_devices")
], version=2)


# --- Preview ----------------------------------------------------------------------------------

def pdf(words, rotation=0):
    turn = f"/Rotate {rotation} " if rotation else ""
    objects = ["<< /Type /Catalog /Pages 2 0 R >>", None,
               "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    kids = []
    for word in words:
        stream = f"BT /F1 24 Tf 72 700 Td ({word}) Tj ET"
        objects.append(f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream")
        objects.append("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
                       f"{turn}/Resources << /Font << /F1 3 0 R >> >> /Contents {len(objects)} 0 R >>")
        kids.append(f"{len(objects)} 0 R")
    objects[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(kids)} >>"
    out, offsets = b"%PDF-1.4\n", []
    for i, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{body}\nendobj\n".encode()
    table = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    out += b"".join(f"{o:010d} 00000 n \n".encode() for o in offsets)
    out += (f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{table}\n%%EOF\n").encode()
    return out


DOCS = (("brief", ["Nordlicht"]), ("zwei", ["Suedlicht", "Westwind"]),
        ("bericht", ["Alpha", "Bravo", "Charlie"]),
        ("woche", ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]),
        ("jahr", [f"Monat{i}" for i in range(1, 13)]))
PDFS = {name: (words, b64(pdf(words))) for name, words in DOCS}


def pages(words, rotation=0):
    return [[w, rotation] for w in words]


def preview(aid, title, de, en, args, fixtures, check, params=None, broken=None, **more):
    return from_file(aid, title, de, en, "atlas-pdf", args, fixtures, check,
                     broken or ("kaputt.pdf", "kein PDF\n", {}), params, **more)


merges = []
for first, second in (("brief", "zwei"), ("zwei", "brief"), ("bericht", "bericht"),
                      ("brief", "woche"), ("jahr", "zwei")):
    merges.append(case(
        {f"A/{first}-1.pdf": PDFS[first][1], f"B/{second}-2.pdf": PDFS[second][1]},
        {"first": f"A/{first}-1.pdf", "second": f"B/{second}-2.pdf", "target": "A/out.pdf"},
        [{"file": "A/out.pdf", "is": "pdf_pages",
          "pages": pages(PDFS[first][0] + PDFS[second][0])}]))
ranges = (("zwei", 2, 2), ("bericht", 1, 2), ("woche", 3, 5), ("jahr", 1, 12), ("jahr", 12, 12))
turns = (("brief", 1, 90), ("zwei", 2, 180), ("bericht", 2, 270), ("woche", 7, 90),
         ("jahr", 5, 180))
pictures = (("brief", 1, 200, 0), ("zwei", 2, 300, 90), ("bericht", 3, 400, 180), ("woche", 4, 595, 270),
            ("jahr", 11, 150, 0))


def turned(words, page, degrees):
    found = pages(words)
    found[page - 1][1] = degrees
    return found


card("preview", "com.apple.Preview", "Vorschau", ["Apple PDFKit"], [
    preview("page-count", "Seiten eines PDF zählen", ["wie viele Seiten hat das PDF"],
            ["count the pages of a PDF"], ["page-count", "{source}"],
            [(f"{n}.pdf", c, {}, {"text": f"{len(w)}\n"}) for n, (w, c) in PDFS.items()],
            "exact_text"),
    preview("page-text", "Text einer PDF-Seite lesen", ["was steht auf Seite", "PDF-Text auslesen"],
            ["read the text of a PDF page"], ["page-text", "{source}", "{page}"],
            [(f"{n}.pdf", PDFS[n][1], {"page": p}, {"text": PDFS[n][0][p - 1] + "\n"})
             for n, p in (("brief", 1), ("zwei", 2), ("bericht", 1), ("woche", 4), ("jahr", 12))],
            "exact_text", {"page": number()},
            ("kurz.pdf", PDFS["brief"][1], {"page": 2})),
    action("merge", "Zwei PDF zusammenfügen", ["PDFs zusammenführen", "zwei PDF verbinden"],
           ["merge two PDF files"], {"first": IN, "second": IN, "target": OUTF}, "atlas-pdf",
           ["merge", "{first}", "{second}", "{target}"], merges,
           case({"A/a.pdf": PDFS["brief"][1]},
                {"first": "A/a.pdf", "second": "A/fehlt.pdf", "target": "A/out.pdf"},
                [{"file": "A/out.pdf", "is": "absent"}], refused=True), stdout=False),
    preview("extract-pages", "Seitenbereich als neues PDF sichern",
            ["Seiten aus PDF herauslösen", "PDF aufteilen"], ["extract a page range from a PDF"],
            ["extract", "{source}", "{first_page}", "{last_page}", "{target}"],
            [(f"{n}.pdf", PDFS[n][1], {"first_page": a, "last_page": z},
              {"pages": pages(PDFS[n][0][a - 1:z])}) for n, a, z in ranges], "pdf_pages",
            {"first_page": number(), "last_page": number()},
            ("kurz.pdf", PDFS["brief"][1], {"first_page": 1, "last_page": 3}),
            target="A/out.pdf", stdout=False),
    preview("rotate-page", "Eine PDF-Seite drehen", ["PDF-Seite drehen", "Seite hochkant stellen"],
            ["rotate a PDF page"], ["rotate", "{source}", "{page}", "{degrees}", "{target}"],
            [(f"{n}.pdf", PDFS[n][1], {"page": p, "degrees": str(d)},
              {"pages": turned(PDFS[n][0], p, d)}) for n, p, d in turns], "pdf_pages",
            {"page": number(), "degrees": {"type": "choice", "choices": ["90", "180", "270"]}},
            ("kurz.pdf", PDFS["brief"][1], {"page": 5, "degrees": "90"}),
            target="A/out.pdf", stdout=False),
    preview("render-page", "PDF-Seite als PNG-Bild sichern", ["PDF-Seite als Bild", "PDF in PNG wandeln"],
            ["render a PDF page as PNG"], ["render", "{source}", "{page}", "{width}", "{target}"],
            [(f"{n}.pdf", b64(pdf(PDFS[n][0], rotation)), {"page": p, "width": w},
              {"width": w, "height": int(w * (595 / 842 if rotation % 180 else 842 / 595) + 0.5)})
             for n, p, w, rotation in pictures],
            "png_picture", {"page": number(), "width": number(16, 4000, "px")},
            ("kurz.pdf", PDFS["brief"][1], {"page": 9, "width": 200}),
            target="A/out.png", stdout=False),
], version=2)


# --- Dictionary, Font Book --------------------------------------------------------------------

card("dictionary", "com.apple.Dictionary", "Lexikon", ["Apple Dictionary Services"], [
    looked_up("define", "Wort im Lexikon nachschlagen",
              ["was bedeutet das Wort", "Definition nachschlagen"], ["look up a word"],
              "word", TEXT, "atlas-dictionary", ["define", "{word}"], "definition_of",
              [(w, {"word": w}) for w in ("Haus", "Baum", "Fahrrad", "Wasser", "Brücke")],
              "qqxzzvq"),
], version=2)


def installed(face):
    return subprocess.run([str(TOOLS / "fonts.js"), "file-of", face], capture_output=True,
                          text=True, check=True).stdout.strip()


FAMILIES = (("Menlo", ["Menlo-Regular", "Menlo-Bold"]), ("Courier", ["Courier", "Courier-Bold"]),
            ("Helvetica", ["Helvetica", "Helvetica-Light"]), ("Times", ["Times-Roman", "Times-Bold"]),
            ("Avenir", ["Avenir-Book", "Avenir-Heavy"]))
FACES = (("Menlo-Bold", "Menlo"), ("Courier-Oblique", "Courier"), ("Helvetica-Light", "Helvetica"),
         ("Times-Italic", "Times"), ("Avenir-Black", "Avenir"))
card("font-book", "com.apple.FontBook", "Font Book", ["Apple AppKit NSFontManager"], [
    plain("families-list", "Schriftfamilien auflisten", ["welche Schriften sind installiert"],
          ["list installed font families"], "atlas-fonts", ["families"], "font_families",
          [{"families": [f]} for f in ("Menlo", "Helvetica", "Avenir", "Courier New",
                                   "Times New Roman")]),
    looked_up("family-faces", "Schnitte einer Schriftfamilie auflisten", ["welche Schnitte hat die Schrift"],
              ["list the faces of a font family"], "family", TEXT, "atlas-fonts",
              ["faces", "{family}"], "font_faces",
              [(f, {"faces": faces, "path": installed(faces[0])}) for f, faces in FAMILIES],
              "Gibtsnicht Sans"),
    looked_up("family-of-font", "Familie zu einem Schriftnamen", ["zu welcher Familie gehört die Schrift"],
              ["which family does this font belong to"], "font", TEXT, "atlas-fonts",
              ["family-of", "{font}"], "font_family",
              [(face, {"face": face, "family": family, "path": installed(face)})
               for face, family in FACES], "Gibtsnicht-Regular"),
    looked_up("file-of-font", "Datei zu einem Schriftnamen", ["wo liegt die Schriftdatei"],
              ["where is the font file"], "font", TEXT, "atlas-fonts", ["file-of", "{font}"],
              "font_path",
              [(face, {"face": face, "path": installed(face)}) for face, _ in FACES],
              "Gibtsnicht-Regular"),
], version=2)


# --- ColorSync Utility, Certificate Assistant -------------------------------------------------

def icc(space, title, gamma=563):
    """A minimal display profile, grey or RGB."""
    def pad(data):
        return data + b"\0" * (-len(data) % 4)

    def xyz(x, y, z):
        return b"XYZ " + b"\0" * 4 + struct.pack(">3i", x, y, z)

    text = title.encode() + b"\0"
    curve = b"curv" + b"\0" * 4 + struct.pack(">IH", 1, gamma)
    tags = [(b"desc", b"desc" + b"\0" * 4 + struct.pack(">I", len(text)) + text + b"\0" * 78),
            (b"cprt", b"text" + b"\0" * 4 + b"frei\0"), (b"wtpt", xyz(63190, 65536, 54061))]
    if space == b"GRAY":
        tags.append((b"kTRC", curve))
    else:
        tags += [(b"rXYZ", xyz(28578, 14582, 912)), (b"gXYZ", xyz(25241, 46981, 6362)),
                 (b"bXYZ", xyz(9376, 3972, 46799)), (b"rTRC", curve), (b"gTRC", curve),
                 (b"bTRC", curve)]
    offset, table, body = 132 + 12 * len(tags), struct.pack(">I", len(tags)), b""
    for name, data in tags:
        table += name + struct.pack(">II", offset + len(body), len(data))
        body += pad(data)
    size = offset + len(body)
    head = struct.pack(">I4sI4s4s4s", size, b"appl", 0x02400000, b"mntr", space, b"XYZ ")
    head += struct.pack(">6H", 2026, 12, 24, 0, 0, 0) + b"acsp" + b"APPL"
    head += b"\0" * (68 - len(head)) + struct.pack(">3i", 63190, 65536, 54061)
    return head + b"\0" * (128 - len(head)) + table + body


PROFILES = (("grau.icc", icc(b"GRAY", "Atlas Grau")), ("hell.icc", icc(b"GRAY", "Atlas Hell", 461)),
            ("farbe.icc", icc(b"RGB ", "Atlas Farbe")), ("breit.icc", icc(b"RGB ", "Atlas Breit", 461)),
            ("linear.icc", icc(b"GRAY", "Atlas Linear", 256)))


def profile(aid, title, de, en, fact):
    return from_file(aid, title, de, en, "atlas-colorsync", [fact, "{source}"],
                     [(n, b64(c), {}, {"with_source": True, "fact": fact}) for n, c in PROFILES],
                     "profile_fact", ("kaputt.icc", "kein Profil\n", {}))


card("colorsync-utility", "com.apple.ColorSyncUtility", "ColorSync Utility",
     ["Apple AppKit NSColorSpace"], [
    profile("name", "Namen eines Farbprofils lesen", ["wie heißt das Farbprofil"],
            ["read the name of a colour profile"], "name"),
    profile("model", "Farbraum eines Farbprofils lesen", ["welchen Farbraum hat das Profil"],
            ["read the colour model of a profile"], "model"),
    profile("components", "Farbkanäle eines Farbprofils zählen", ["wie viele Farbkanäle"],
            ["count the colour components of a profile"], "components"),
], version=2)


def certificate(subject):
    """A throwaway self signed certificate; the key is deleted with the folder."""
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["/usr/bin/openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
                        "-utf8", "-days", "3650", "-subj", f"/CN={subject}", "-keyout", "k",
                        "-outform", "der", "-out", "c"], cwd=tmp, check=True, capture_output=True)
        return Path(tmp, "c").read_bytes()


SUBJECTS = (("eins.der", "Atlas Pruefzertifikat"), ("zwei.cer", "Nordlicht Test 47"),
            ("umlaut.der", "Müller Büro Köln"), ("zeichen.der", "A & B (Test)"),
            ("lang.der", "Langer Name " * 4 + "Ende"))
card("certificate-assistant", "com.apple.CertificateAssistant", "Certificate Assistant",
     ["Apple Security SecCertificate"], [
    from_file("subject", "Inhaber einer Zertifikatsdatei lesen",
              ["auf wen ist das Zertifikat ausgestellt"], ["read the subject of a certificate file"],
              "atlas-certificate", ["subject", "{source}"],
              [(n, b64(certificate(s)), {}, {"with_source": True, "subject": s})
               for n, s in SUBJECTS], "certificate_subject",
              ("kaputt.der", "kein Zertifikat\n", {})),
], version=2)
