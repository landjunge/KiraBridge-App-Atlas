"""Writes docs/APPLE-PLAN.md from this Mac: every Apple app and system tool, its group and state.

Needs build/apps.json (app scan) and build/consent.json (Automation state, read without prompts).
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Who works on what. Anything not listed is "waiting" (apps) or "not assigned" (tools).
TEAM_APPS = {}
DONE_APPS = {"com.apple.finder": "33 Aktionen", "com.apple.Notes": "20 Aktionen",
             "com.apple.systemevents": "177 Aktionen (Dateien, Property-Listen, XML)"}
TOOL_GROUPS = {
    "A · Bild, Audio, Dokument": "sips tiffutil iconutil afconvert afinfo say textutil",
    "B · Dateien und Daten": "plutil ditto zip unzip tar gzip bzip2 shasum md5 base64 file stat "
                            "xattr iconv uuidgen cp mv mkdir split",
}
EXCLUDED_APPS = {
    "com.apple.Terminal": "jeder Befehl führt Code aus",
    "com.apple.ScriptEditor2": "führt beliebigen Code aus",
    "com.apple.mail": "Versand und echte Postfächer; nur mit eigenem Testkonto",
    "com.apple.MobileSMS": "Versand an echte Personen",
    "com.apple.FaceTime": "Anrufe an echte Personen",
    "com.apple.Passwords": "Zugangsdaten",
}
EXCLUDED_TOOLS = {
    "Code ausführen": "sh bash zsh csh tcsh ksh dash python3 perl ruby osascript osacompile awk "
                      "env xargs find make swift git ssh scp sftp nc curl launchctl at crontab",
    "Rechte, Konten, Schlüssel": "sudo su login passwd security codesign spctl tccutil dscl "
                                 "sysadminctl profiles defaults",
    "Datenträger und System": "diskutil hdiutil newfs_hfs newfs_apfs mount umount asr bless "
                              "nvram csrutil shutdown reboot halt softwareupdate installer pmset "
                              "scutil networksetup ifconfig route kill killall pkill rm rmdir "
                              "dd srm",
    "Bildschirm, Zwischenablage, Fenster des Nutzers": "screencapture pbcopy pbpaste open",
}


def cell(value):
    return str(value).replace("|", "/")


def main():
    apps = json.loads((ROOT / "build/apps.json").read_text())
    consent = json.loads((ROOT / "build/consent.json").read_text())
    granted = json.loads((ROOT / "build/granted.json").read_text())
    lines = ["# Apple-Programme und Systemwerkzeuge: Bestand und Arbeitsplan", "",
             "Erzeugt mit `scripts/apple_inventory.py` auf macOS 15.7.4 (24G517). Je Funktion "
             "Ein bestandener Lauf mit Gegenprobe ergibt „einmal geprüft“, fünf ergeben die volle Stufe.", "",
             "## Arbeitsplan", "",
             "| Welle | Inhalt | Wer |", "|---|---|---|",
             "| 0 (fertig) | Finder, Notizen, `textutil` | Atlas |",
             "| 1 (fertig) | Systemwerkzeuge Bild, Audio, Dokument | Agent A |",
             "| 1 (fertig) | Systemwerkzeuge Dateien und Daten | Agent B |",
             "| 1 (fertig) | System Events; Safari offen, nicht sicher ansprechbar | Agent C |",
             "| 2 | Apps mit Skriptwörterbuch; „Automation“ ist erteilt | offen |",
             "| 3 | Apps ohne Skriptwörterbuch: Bedienungshilfen, Menüs, Tastatur; Runner fehlen "
             "| offen |", "",
             "## Apps", "", "| App | Version | Skriptwörterbuch (Klassen/Befehle) | Stand |",
             "|---|---|---|---|"]
    for app in sorted(apps, key=lambda a: Path(a["path"]).stem.lower()):
        ident, dictionary = app["id"], app["sdef"]
        scriptable = isinstance(dictionary, list) and dictionary[2] > 0
        if app["bg"] and not scriptable:
            continue
        if ident in DONE_APPS:
            state = f"fertig: {DONE_APPS[ident]}"
        elif ident in EXCLUDED_APPS:
            state = f"ausgeschlossen: {EXCLUDED_APPS[ident]}"
        elif ident in TEAM_APPS:
            state = f"Welle 1, Agent {TEAM_APPS[ident]}"
        elif scriptable:
            found = consent.get(ident) or app["consent"]
            state = ("Welle 2: offen, Automation erlaubt" if granted.get(ident) == "erlaubt"
                     else f"Welle 2: wartet auf Freigabe ({found})")
        else:
            state = "Welle 3: braucht Oberflächen-Runner"
        shape = f"{dictionary[0]}/{dictionary[2]}" if scriptable else "–"
        lines.append(f"| {cell(Path(app['path']).stem)} | {cell(app['version'])} | {shape} "
                     f"| {state} |")
    hidden = sorted(Path(a["path"]).stem for a in apps
                    if a["bg"] and not (isinstance(a["sdef"], list) and a["sdef"][2] > 0))
    lines += ["", f"Hintergrunddienste ohne eigene Bedienfunktion ({len(hidden)}), nicht "
              "eingeplant: " + ", ".join(hidden) + ".", "", "## Systemwerkzeuge", ""]
    assigned = {name: group for group, names in TOOL_GROUPS.items() for name in names.split()}
    excluded = {name: why for why, names in EXCLUDED_TOOLS.items() for name in names.split()}
    present = {}
    for folder in ("/bin", "/usr/bin", "/sbin", "/usr/sbin", "/usr/libexec"):
        for entry in sorted(Path(folder).iterdir()):
            present.setdefault(entry.name, folder)
    for group, names in TOOL_GROUPS.items():
        lines.append(f"**Welle 1, {group}:** " + ", ".join(
            f"`{n}`" for n in names.split() if n in present))
        lines.append("")
    for why, names in EXCLUDED_TOOLS.items():
        lines.append(f"**Ausgeschlossen, {why}:** " + ", ".join(
            f"`{n}`" for n in names.split() if n in present))
        lines.append("")
    rest = [n for n in present if n not in assigned and n not in excluded]
    lines.append(f"### Noch nicht zugeordnet ({len(rest)} von {len(present)})")
    lines.append("")
    lines.append("Vor einer Karte je Werkzeug einzeln zu prüfen (Handbuch, Nebenwirkungen).")
    for folder in ("/bin", "/usr/bin", "/sbin", "/usr/sbin", "/usr/libexec"):
        names = [n for n in rest if present[n] == folder]
        lines += ["", f"`{folder}` ({len(names)}): " + " ".join(f"`{cell(n)}`" for n in names)]
    (ROOT / "docs/APPLE-PLAN.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(len(apps), "apps,", len(present), "tools,", len(rest), "unassigned")


if __name__ == "__main__":
    main()
