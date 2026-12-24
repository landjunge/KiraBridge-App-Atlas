"""Writes card.json and plan.json of the app companions: python cards.py <repo root> (macOS)."""

import base64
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
b64 = lambda data: {"base64": base64.b64encode(data).decode()}
IN = {"type": "input_file", "kind": "file"}
INDIR = {"type": "input_file", "kind": "directory"}
OUTF = {"type": "output_file", "kind": "file"}
TEXT = {"type": "text"}
NUM = {"type": "integer", "min": 1, "max": 99999}


def card(folder, bundle, name, source, actions):
    built, plans = [], {}
    for aid, title, de, en, params, tool, args, stdout, positive, negative in actions:
        route = {"id": "cli", "kind": "cli", "tool": tool, "args": args}
        if stdout:
            route["stdout"] = "{target}"
        built.append({"id": aid, "title": title, "effect": "write" if "target" in params else "read",
                      "capability": f"{folder}.{aid}", "on_existing": "fail", "params": params,
                      "intents": {"de": de, "en": en}, "routes": [route]})
        plans[aid] = {"positive": positive, "negative": negative}
    data = {"format": "kb-appcard/2", "id": f"macos.{bundle.lower()}", "version": 1,
            "platform": "macos", "app": {"id": bundle, "name": name},
            "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                       "locales": ["de"]},
            "layers": [], "actions": built,
            "origin": {"author": "KiraBridge App Atlas", "sources": source}}
    target = OUT / folder
    target.mkdir(exist_ok=True)
    (target / "card.json").write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    (target / "plan.json").write_text(json.dumps(plans, indent=1, ensure_ascii=False) + "\n")


def case(files, values, expect, **extra):
    return {"files": files, "values": values, "expect": expect, **extra}


def taken(values):
    """The target already exists: the call must be refused and leave it as it was."""
    return case({"A/out": "bleibt\n"}, {**values, "target": "A/out"},
                [{"file": "A/out", "is": "exact_text", "text": "bleibt\n"}], refused=True)


def missing(values, files=None):
    return case(files or {"A/.keep": "", "B/q.txt": "Suedlicht 47\n"}, {**values, "target": "A/out"},
                [{"file": "A/out", "is": "absent"}], refused=True)


def plain(aid, title, de, en, tool, args, check, **extra):
    return (aid, title, de, en, {"target": OUTF}, tool, args, True,
            case({"A/.keep": ""}, {"target": "A/out"}, [{"file": "A/out", "is": check, **extra}]),
            taken({}))


def profiler(aid, title, de, en, kind):
    return plain(aid, title, de, en, "system_profiler", ["-json", kind], f"profile_{aid.split('-')[0]}")


card("system-information", "com.apple.SystemProfiler", "Systeminformationen", ["man system_profiler"], [
    profiler("software-overview", "Systemversion auslesen", ["welche macOS-Version läuft", "Systemsoftware auslesen"],
             ["which macOS version is running"], "SPSoftwareDataType"),
    profiler("hardware-overview", "Hardwaredaten auslesen", ["welcher Mac ist das", "Arbeitsspeicher und Prozessor auslesen"],
             ["read hardware overview"], "SPHardwareDataType"),
    profiler("storage-volumes", "Volumes und Speicherplatz auslesen", ["wie groß ist die Festplatte", "Volumes auflisten"],
             ["list volumes and capacity"], "SPStorageDataType"),
    profiler("displays-list", "Grafikkarten und Bildschirme auslesen", ["welche Bildschirme sind angeschlossen"],
             ["list displays"], "SPDisplaysDataType"),
    profiler("network-services", "Netzwerkdienste auslesen", ["Netzwerkschnittstellen anzeigen"],
             ["list network services"], "SPNetworkDataType"),
    profiler("installs-history", "Installationsverlauf auslesen", ["was wurde installiert", "Installationsverlauf zeigen"],
             ["show install history"], "SPInstallHistoryDataType"),
])
card("audio-midi-setup", "com.apple.audio.AudioMIDISetup", "Audio-MIDI-Setup", ["man system_profiler"], [
    profiler("audio-devices", "Audiogeräte auflisten", ["welche Audiogeräte gibt es", "Soundkarten auflisten"],
             ["list audio devices"], "SPAudioDataType"),
])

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


# Fixtures for packages and archives, made here with the system's own builders.
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    (tmp / "root").mkdir()
    (tmp / "root" / "eins.txt").write_text("Nordlicht 47\n")
    (tmp / "root" / "zwei.txt").write_text("Suedlicht 47\n")
    os.environ["COPYFILE_DISABLE"] = "1"
    subprocess.run(["/usr/bin/xattr", "-cr", str(tmp / "root")], check=True)
    subprocess.run(["/usr/bin/pkgbuild", "--root", "root", "--identifier", "de.example.atlas",
                    "--version", "1.0", "p.pkg"], cwd=tmp, check=True, capture_output=True)
    subprocess.run(["/usr/bin/xar", "-cf", "../a.xar", "eins.txt", "zwei.txt"], cwd=tmp / "root", check=True)
    subprocess.run(["/usr/bin/aa", "archive", "-d", "root", "-o", "a.aar"], cwd=tmp, check=True)
    fixtures = {n: (tmp / n).read_bytes() for n in ("p.pkg", "a.xar", "a.aar")}
    for n in ("p.pkg", "a.xar"):
        fixtures[n] = ownerless(fixtures[n])
        (tmp / n).write_bytes(fixtures[n])
    listed = {}
    for n, cmd in (("p.pkg", ["/usr/sbin/pkgutil", "--payload-files"]), ("a.aar", ["/usr/bin/aa", "list", "-i"])):
        listed[n] = subprocess.run([*cmd, n], cwd=tmp, check=True, capture_output=True, text=True).stdout.splitlines()
    print(listed)
# The expected names are what was put in, not what the tool under test answers.
PAYLOAD = [".", "./eins.txt", "./zwei.txt"]
AA = ["", "eins.txt", "zwei.txt"]


def listing(aid, title, de, en, tool, args, name, fixture, lines):
    return (aid, title, de, en, {"source": IN, "target": OUTF}, tool, args, True,
            case({f"A/{name}": b64(fixture)}, {"source": f"A/{name}", "target": "A/out"},
                 [{"file": "A/out", "is": "line_set", "lines": lines}]),
            missing({"source": "A/fehlt"}))


CLT = "com.apple.pkg.CoreTypes.1410A35"
card("installer", "com.apple.installer", "Installationsprogramm", ["man pkgutil"], [
    listing("payload-files", "Inhalt eines Installationspakets auflisten", ["was steckt in diesem pkg", "Paketinhalt auflisten"],
            ["list files in an installer package"], "pkgutil", ["--payload-files", "{source}"], "paket.pkg", fixtures["p.pkg"], PAYLOAD),
    plain("installed-packages", "Installierte Pakete auflisten", ["welche Pakete sind installiert"],
          ["list installed package ids"], "pkgutil", ["--pkgs"], "package_list"),
    ("package-info", "Angaben zu einem installierten Paket", ["Version eines installierten Pakets"],
     ["show info for an installed package"], {"package": TEXT, "target": OUTF}, "pkgutil",
     ["--pkg-info-plist", "{package}"], True,
     case({"A/.keep": ""}, {"package": CLT, "target": "A/out"},
          [{"file": "A/out", "is": "package_info", "package": CLT}]),
     missing({"package": "de.example.gibt.es.nicht"})),
])
card("archive-utility", "com.apple.archiveutility", "Archivierungsprogramm", ["man xar", "man aa", "man compression_tool"], [
    listing("xar-list", "Inhalt eines XAR-Archivs auflisten", ["xar-Archiv anzeigen"], ["list a xar archive"],
            "xar", ["-tf", "{source}"], "paket.xar", fixtures["a.xar"], ["eins.txt", "zwei.txt"]),
    listing("aar-list", "Inhalt eines Apple-Archivs auflisten", ["aar-Archiv anzeigen"], ["list an Apple archive"],
            "aa", ["list", "-i", "{source}"], "paket.aar", fixtures["a.aar"], AA),
    ("aar-create", "Ordner als Apple-Archiv sichern (unkomprimiert)", ["Ordner als aar packen"],
     ["pack a folder into an Apple archive"], {"source": INDIR, "target": OUTF}, "aa",
     ["archive", "-a", "raw", "-d", "{source}", "-o", "{target}"], False,
     case({"A/d/eins.txt": "Nordlicht 47\n", "A/d/zwei.txt": "Suedlicht 47\n"}, {"source": "A/d", "target": "A/out.aar"},
          [{"file": "A/out.aar", "is": "apple_archive_of", "source": "A/d"}]),
     missing({"source": "A/fehlt"})),
    *[(f"{algorithm}-compress", title, [f"Datei mit {algorithm} komprimieren"], [f"compress a file with {algorithm}"],
       {"source": IN, "target": OUTF}, "compression_tool",
       ["-encode", "-a", algorithm, "-i", "{source}", "-o", "{target}"], False,
       case({"A/in.txt": "Nordlicht 47\n" * 40}, {"source": "A/in.txt", "target": "A/out"},
            [{"file": "A/out", "is": check, "source": "A/in.txt"}]),
       missing({"source": "A/fehlt"}))
      for algorithm, title, check in (("zlib", "Datei mit zlib komprimieren (ohne Kopf)", "raw_deflate_of"),
                                       ("lzma", "Datei mit LZMA komprimieren (xz)", "xz_of"))],
])
card("activity-monitor", "com.apple.ActivityMonitor", "Aktivitätsanzeige", ["man ps", "man vm_stat"], [
    plain("processes-list", "Laufende Prozesse auflisten", ["was läuft gerade", "Prozessliste"],
          ["list running processes"], "ps", ["-A", "-o", "pid,comm"], "process_table"),
    ("process-program", "Programm zu einer Prozessnummer", ["welches Programm hat diese PID"],
     ["which program has this process id"], {"pid": NUM, "target": OUTF}, "ps", ["-p", "{pid}", "-o", "comm="], True,
     case({"A/.keep": ""}, {"pid": 1, "target": "A/out"}, [{"file": "A/out", "is": "exact_text", "text": "/sbin/launchd\n"}]),
     taken({"pid": 1})),
    plain("memory-statistics", "Speicherstatistik auslesen", ["wie voll ist der Arbeitsspeicher"],
          ["show virtual memory statistics"], "vm_stat", ["-c", "1"], "vm_statistics"),
])
FILE = "A/probe.txt"


def attribute(aid, title, de, en, key, check):
    return (aid, title, de, en, {"source": IN, "target": OUTF}, "mdls", ["-raw", "-name", key, "{source}"], True,
            case({FILE: "Nordlicht 47\n"}, {"source": FILE, "target": "A/out"},
                 [{"file": "A/out", "is": check, "source": FILE}]),
            missing({"source": "A/fehlt"}))


card("spotlight", "com.apple.Spotlight", "Spotlight", ["man mdls"], [
    attribute("file-size", "Dateigröße aus den Metadaten lesen", ["wie groß ist die Datei laut Spotlight"],
              ["read file size metadata"], "kMDItemFSSize", "file_size_text"),
    attribute("file-name", "Dateiname aus den Metadaten lesen", ["Spotlight-Dateiname lesen"],
              ["read file name metadata"], "kMDItemFSName", "file_name_text"),
])


def icc(space):
    """A minimal grey display profile: description, copyright, white point and tone curve."""
    pad = lambda data: data + b"\0" * (-len(data) % 4)
    text = b"Atlas\0"
    tags = [(b"desc", b"desc" + b"\0" * 4 + struct.pack(">I", len(text)) + text + b"\0" * 78),
            (b"cprt", b"text" + b"\0" * 4 + b"frei\0"),
            (b"wtpt", b"XYZ " + b"\0" * 4 + struct.pack(">3i", 63190, 65536, 54061)),
            (b"kTRC", b"curv" + b"\0" * 4 + struct.pack(">IH", 1, 563))]
    offset, table, body = 128 + 4 + 12 * len(tags), struct.pack(">I", len(tags)), b""
    for name, data in tags:
        table += name + struct.pack(">II", offset + len(body), len(data))
        body += pad(data)
    size = offset + len(body)
    head = struct.pack(">I4sI4s4s4s", size, b"appl", 0x02400000, b"mntr", space, b"XYZ ")
    head += struct.pack(">6H", 2026, 12, 24, 0, 0, 0) + b"acsp" + b"APPL"
    head += b"\0" * (68 - len(head)) + struct.pack(">3i", 63190, 65536, 54061)
    return head + b"\0" * (128 - len(head)) + table + body


card("colorsync-utility", "com.apple.ColorSyncUtility", "ColorSync-Dienstprogramm", ["man sips"], [
    ("profile-space", "Farbraum eines ICC-Profils lesen", ["welchen Farbraum hat dieses Profil"],
     ["read the colour space of an ICC profile"], {"source": IN, "target": OUTF}, "sips", ["-g", "space", "{source}"], True,
     case({"A/probe.icc": b64(icc(b"GRAY"))}, {"source": "A/probe.icc", "target": "A/out"},
          [{"file": "A/out", "is": "icc_space", "source": "A/probe.icc"}]),
     missing({"source": "A/fehlt.icc"})),
])
card("wireless-diagnostics", "com.apple.wifi.diagnostics", "Diagnose für drahtlose Umgebungen", ["man system_profiler"], [
    profiler("airport-status", "WLAN-Angaben auslesen", ["WLAN-Status anzeigen", "welche WLAN-Schnittstellen gibt es"],
             ["show Wi-Fi information"], "SPAirPortDataType"),
])


def account(aid, title, de, en, key, category):
    number = {"type": "integer", "min": 0, "max": 999999}
    return (aid, title, de, en, {key: number, "target": OUTF}, "dscacheutil",
            ["-q", category, "-a", key, f"{{{key}}}"], True,
            case({"A/.keep": ""}, {key: 0, "target": "A/out"}, [{"file": "A/out", "is": f"account_{category}", key: 0}]),
            taken({key: 0}))


card("directory-utility", "com.apple.DirectoryUtility", "Verzeichnisdienste", ["man dscacheutil"], [
    account("user-by-id", "Benutzer zu einer Nummer nachschlagen", ["welcher Benutzer hat diese UID"],
            ["look up a user by id"], "uid", "user"),
    account("group-by-id", "Gruppe zu einer Nummer nachschlagen", ["welche Gruppe hat diese GID"],
            ["look up a group by id"], "gid", "group"),
])
card("print-center", "com.apple.printcenter", "Druckzentrum", ["man cupsfilter"], [
    ("print-preview", "Textdatei als Druck-PDF erzeugen", ["Text so als PDF wie beim Drucken", "Druckvorschau als PDF"],
     ["render a text file to a printable PDF"], {"source": IN, "target": OUTF}, "cupsfilter", ["{source}"], True,
     case({"A/in.txt": "Nordlicht 47\n"}, {"source": "A/in.txt", "target": "A/out.pdf"},
          [{"file": "A/out.pdf", "is": "printable_pdf"}]),
     missing({"source": "A/fehlt.txt"})),
])
card("simulator", "com.apple.iphonesimulator", "Simulator", ["xcrun simctl help list"], [
    plain(aid, title, de, en, "simctl", ["list", "-j", kind], "simulator_entries", key=kind)
    for aid, title, de, en, kind in (
        ("device-types", "Simulator-Gerätetypen auflisten", ["welche iPhone-Simulatoren gibt es"],
         ["list simulator device types"], "devicetypes"),
        ("runtimes-list", "Simulator-Laufzeiten auflisten", ["welche iOS-Versionen hat der Simulator"],
         ["list simulator runtimes"], "runtimes"))
])
