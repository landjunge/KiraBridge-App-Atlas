"""Static, read-only discovery from installed app files. Starts no app."""

import hashlib
import json
import locale
import platform
import plistlib
import re
import sys
from pathlib import Path
from xml.etree import ElementTree

from . import extensions

NO_INTERFACE = "no machine-readable interface found; use handbook and UI inspection"
ARCH = {"amd64": "x86_64", "x86_64": "x86_64", "arm64": "arm64", "aarch64": "arm64"}


def host():
    system = {"darwin": "macos", "win32": "windows"}.get(sys.platform, "linux")
    lang = (locale.getlocale()[0] or "en_US").split("_")[0].lower()
    lang = {"german": "de", "english": "en", "c": "en"}.get(lang, lang)
    if system == "macos":
        os_version = platform.mac_ver()[0]
        prefs = Path.home() / "Library/Preferences/.GlobalPreferences.plist"
        try:
            lang = plistlib.loads(prefs.read_bytes())["AppleLanguages"][0].split("-")[0]
        except (OSError, KeyError, IndexError, plistlib.InvalidFileException):
            pass
    else:
        os_version = platform.release()
    return {"platform": system, "os": os_version,
            "arch": ARCH.get(platform.machine().lower(), platform.machine()), "locale": lang}


def slug(*parts):
    return ".".join(re.sub(r"[^a-z0-9]+", "-", p.lower()).strip("-") for p in parts)


def function(prefix, title, source, detail=""):
    return {"id": slug(prefix, title), "title": title, "detail": detail, "sources": [source]}


def declarations(info):
    """Public contracts only. Group type aliases by role, never infer an editor action."""
    source = "Info.plist"
    found = []

    def add(kind, title, detail):
        key = hashlib.sha256(title.encode()).hexdigest()[:20]
        found.append({"id": kind + "." + key, "title": title, "sources": [source],
                      "detail": detail})

    roles = {}
    for entry in info.get("CFBundleDocumentTypes") or []:
        if not isinstance(entry, dict):
            continue
        role = entry.get("CFBundleTypeRole")
        if role not in ("Viewer", "Editor", "Shell"):
            continue
        for key in ("LSItemContentTypes", "CFBundleTypeExtensions", "CFBundleTypeMIMETypes"):
            values = entry.get(key) or []
            if isinstance(values, list):
                roles.setdefault(role, set()).update(key + "/" + v for v in values
                                                     if isinstance(v, str) and v)
    for role, types in sorted(roles.items()):
        if types:
            add("document", "Document role " + role, sorted(types))
    for activity in info.get("NSUserActivityTypes") or []:
        if isinstance(activity, str) and activity:
            add("activity", activity, "NSUserActivityTypes")
    for service in info.get("NSServices") or []:
        if isinstance(service, dict) and isinstance(service.get("NSMessage"), str):
            add("service", service["NSMessage"], {
                k: service[k] for k in ("NSReturnTypes", "NSSendTypes") if k in service})
    return {"sources": [{"kind": "contracts", "name": source}], "functions": found}


def macos_app(bundle):
    contents = Path(bundle) / "Contents"
    info = plistlib.loads((contents / "Info.plist").read_bytes())
    app = {"id": info["CFBundleIdentifier"], "name": info.get("CFBundleName", Path(bundle).stem),
           "version": info.get("CFBundleShortVersionString", "?"),
           "build": info.get("CFBundleVersion", "?")}
    parts, gaps = [], []
    for sdef in sorted((contents / "Resources").glob("*.sdef")):
        try:
            found = [function("script", c.get("name"), sdef.name, c.get("description", ""))
                     for c in ElementTree.parse(sdef).iter("command")]
        except ElementTree.ParseError:
            gaps.append(f"unreadable: {sdef.name}")
            continue
        parts.append({"sources": [{"kind": "scripting_dictionary", "name": sdef.name}],
                      "functions": found})
    intents = contents / "Resources/Metadata.appintents/extract.actionsdata"
    if intents.is_file():
        try:
            actions = json.loads(intents.read_bytes()).get("actions", {})
            parts.append({"sources": [{"kind": "app_intents", "name": intents.name}],
                          "functions": [function("intent", n, intents.name) for n in actions]})
        except (ValueError, AttributeError):
            gaps.append("unreadable: App Intents metadata")
    contracts = declarations(info)
    if contracts["functions"]:
        parts.append(contracts)
    extensions.declarations(contents, parts, gaps)
    if not parts:
        gaps.append(NO_INTERFACE)
    gaps.append("menus, shortcuts and windows not inspected (needs a running app)")
    return app, parts, gaps


def linux_app(desktop_file):
    """A .desktop entry documents launcher actions; D-Bus and AT-SPI need a running app."""
    path = Path(desktop_file)
    sections, current = {}, None
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("["):
            current = sections.setdefault(line.strip("[]"), {})
        elif "=" in line and not line.startswith("#") and current is not None:
            key, value = line.split("=", 1)
            current[key.strip()] = value.strip()
    entry = sections["Desktop Entry"]
    # The entry's Version key is the spec version, not the app version.
    app = {"id": path.stem, "name": entry.get("Name", path.stem), "version": "?", "build": "?"}
    found = [function("launcher", s.get("Name", name), path.name)
             for name, s in sections.items() if name.startswith("Desktop Action ")]
    for mime in sorted(set(entry.get("MimeType", "").split(";")) - {""}):
        found.append(function("mime", mime, path.name, "desktop association"))
    parts = [{"sources": [{"kind": "desktop_entry", "name": path.name}], "functions": found}]
    return app, parts, ["app version and build must come from the package manager",
                        "D-Bus and AT-SPI not inspected"]


def discover(path):
    path = Path(path)
    if path.suffix == ".app":
        return macos_app(path)
    if path.suffix == ".desktop":
        return linux_app(path)
    if path.name.lower() == "appxmanifest.xml" or path.suffix.lower() == ".exe":
        from .survey import windows
        return windows(path)
    raise ValueError("supported: .app, .desktop, .exe, AppxManifest.xml")
