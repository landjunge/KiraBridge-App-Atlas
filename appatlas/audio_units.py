"""Read AUv3 declarations without loading third-party audio code."""

import plistlib
import re


def declarations(contents, parts, gaps):
    for path in sorted(contents.glob("PlugIns/*.appex/Contents/Info.plist")):
        source = str(path.relative_to(contents))
        if not path.resolve().is_relative_to(contents.resolve()):
            gaps.append(f"external extension metadata: {source}")
            continue
        try:
            info = plistlib.loads(path.read_bytes())
            ext = info.get("NSExtension", {})
            if ext.get("NSExtensionPointIdentifier") not in (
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
