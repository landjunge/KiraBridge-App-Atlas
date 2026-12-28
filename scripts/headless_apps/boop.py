"""Generate independent expectations for a fixed subset of Boop's installed routines."""
import json
from pathlib import Path
from urllib.parse import quote

folder = Path("cards/macos/boop")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
for mode, de, en in [
    ("Upcase", "Text in Großbuchstaben umwandeln", "uppercase text"),
    ("Downcase", "Text in Kleinbuchstaben umwandeln", "lowercase text"),
    ("Trim", "Leerraum am Textrand entfernen", "trim whitespace"),
    ("ReverseLines", "Zeilenfolge umkehren", "reverse line order"),
    ("MarkdownQuote", "Zeilen als Markdown-Zitat formatieren", "quote Markdown lines"),
    ("RemoveDuplicates", "Doppelte Zeilen entfernen", "remove duplicate lines"),
    ("FormatJSON", "JSON übersichtlich formatieren", "pretty print JSON"),
    ("MinifyJSON", "JSON kompakt speichern", "minify JSON"),
    ("URLEncode", "URL-Komponente kodieren", "encode URL component"),
    ("URLDecode", "URL-Komponente dekodieren", "decode URL component"),
]:
    key = mode.lower()
    actions.append({"id": key, "capability": "boop." + key, "effect": "write",
                    "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                    "params": {"source": {"type": "input_file", "kind": "file"},
                               "target": {"type": "output_file", "kind": "file"}},
                    "routes": [{"id": "cli", "kind": "cli", "tool": "boop-text",
                                "stdout": "{target}", "args": [mode, "{source}"]}]})
    cases = []
    for value in ("Öl", "A & B", "Zwei/Wörter", "10%", "a+b"):
        text = f" {value}\nZwei\nZwei\nEnde "
        lines = text.split("\n")
        data = {"text": value, "n": 5}
        encoded = quote(text, safe="")
        src, result = {
            "Upcase": (text, text.upper()), "Downcase": (text, text.lower()),
            "Trim": (text, text.strip()), "ReverseLines": (text, "\n".join(reversed(lines))),
            "MarkdownQuote": (text, "\n".join("> " + line for line in lines)),
            "RemoveDuplicates": (text, "\n".join(dict.fromkeys(lines))),
            "FormatJSON": (json.dumps(data), json.dumps(data, ensure_ascii=False, indent=2)),
            "MinifyJSON": (json.dumps(data, indent=2), json.dumps(data, ensure_ascii=False, separators=(",", ":"))),
            "URLEncode": (text, encoded), "URLDecode": (encoded, text),
        }[mode]
        cases.append({"files": {"Text.txt": src, "keep": "control"},
                      "values": {"source": "Text.txt", "target": "Report.txt"},
                      "expect": [{"file": "Report.txt", "is": "equals", "text": result}]})
    bad = "{" if mode.endswith("JSON") else "%GG" if mode == "URLDecode" else {"base64": "/w=="}
    negative = {"files": {"Text.txt": bad, "keep": "control"}, "values": cases[0]["values"],
                "expect": [{"file": "Report.txt", "is": "absent"}], "refused": True}
    plan[key] = {"positive": cases, "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.okatbest.boop", "version": 1,
        "platform": "macos", "app": {"id": "com.okatbest.boop", "name": "Boop"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["Installed Boop resources/scripts"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
