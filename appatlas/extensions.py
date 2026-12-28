"""Read hosted extension declarations without starting a host or its plug-ins."""

import hashlib
import plistlib
import re


HOSTS = {"com.apple.photo-editing": "Photos",
         "com.apple.Safari.web-extension": "Safari",
         "com.apple.dt.Xcode.extension.source-editor": "Xcode"}


def hosted(host, info, ext, source, parts, gaps):
    bundle = info.get("CFBundleIdentifier")
    if not isinstance(bundle, str) or not bundle:
        gaps.append(f"missing extension identity: {source}")
        return
    commands = [{"id": bundle, "name": bundle}]
    if host == "Xcode":
        definitions = ext.get("NSExtensionAttributes", {}).get("XCSourceEditorCommandDefinitions")
        if not isinstance(definitions, list) or not definitions:
            gaps.append(f"no static Xcode commands: {source}")
            return
        commands = [{"id": d.get("XCSourceEditorCommandIdentifier"),
                     "name": d.get("XCSourceEditorCommandName")} if isinstance(d, dict) else {}
                    for d in definitions]
    functions = []
    for command in commands:
        if not all(isinstance(command.get(k), str) and command[k].strip() for k in ("id", "name")):
            gaps.append(f"invalid {host} command: {source}")
            continue
        key = hashlib.sha256((bundle + "/" + command["id"]).encode()).hexdigest()[:24]
        functions.append({"id": f"extension.{host.lower()}.{key}",
                          "title": f"{host} · {command['name']}", "detail": command["id"],
                          "sources": [source]})
    if functions:
        gaps.append(f"{host} extension declared, activation and execution unverified: {source}")
        parts.append({"sources": [{"kind": "host_extension", "name": source}],
                      "functions": functions})


def declarations(contents, parts, gaps):
    for path in sorted(contents.glob("PlugIns/*.appex/Contents/Info.plist")):
        source = str(path.relative_to(contents))
        if not path.resolve().is_relative_to(contents.resolve()):
            gaps.append(f"external extension metadata: {source}")
            continue
        try:
            info = plistlib.loads(path.read_bytes())
            ext = info.get("NSExtension", {})
            point = ext.get("NSExtensionPointIdentifier")
            if isinstance(point, str) and point in HOSTS:
                hosted(HOSTS[point], info, ext, source, parts, gaps)
                continue
            if point not in (
                "com.apple.AudioUnit", "com.apple.AudioUnit-UI"
            ):
                continue
            components = ext.get("NSExtensionAttributes", {}).get("AudioComponents")
        except (OSError, ValueError, AttributeError, plistlib.InvalidFileException):
            gaps.append(f"unreadable: {source}")
            continue
        if not isinstance(components, list) or not components:
            gaps.append(f"missing AudioComponents: {source}")
            continue
        for item in components:
            codes = [item.get(k) for k in ("type", "subtype", "manufacturer")] if isinstance(
                item, dict) else []
            if not codes or not all(isinstance(c, str) and re.fullmatch(r"[ -~]{4}", c)
                                    for c in codes):
                gaps.append(f"invalid AudioComponent: {source}")
                continue
            # Four-character codes are case and space sensitive.
            identifier = ".".join(c.encode("ascii").hex() for c in codes)
            title = item.get("name")
            if not isinstance(title, str) or not title.strip():
                title = " / ".join(codes)
            parts.append({"sources": [{"kind": "audio_unit", "name": source}],
                          "functions": [{"id": "au.host." + identifier, "title": title,
                                         "detail": "AUv3 " + " / ".join(codes),
                                         "sources": [source]}]})
