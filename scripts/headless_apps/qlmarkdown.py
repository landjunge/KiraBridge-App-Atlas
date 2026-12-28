"""Exercise local Markdown conversion."""
import json
from pathlib import Path


def trial(n):
    term, result = [
        ("# Test", "<h1>Test</h1>"),
        ("Ä & 例", "<p>Ä &amp; 例</p>"),
        ("**bold**", "<p><strong>bold</strong></p>"),
        ("- one\n- two", "<ul>\n<li>one</li>\n<li>two</li>\n</ul>"),
        ("*word*", "<p><em>word</em></p>"),
    ][n]
    text = result + "\n<!-- Generated with QLMarkdown by SBAREX -->\n"
    return {"files": {"Note.md": term, "other": "keep"},
            "values": {"source": "Note.md", "target": "Result.html"},
            "expect": [{"file": "Result.html", "is": "equals", "text": text}]}


folder = Path("cards/macos/qlmarkdown")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "render"
de = "Markdown in einfaches HTML mit QLMarkdown umwandeln"
en = "render basic Markdown to HTML with QLMarkdown"
actions.append({"id": mode, "capability": "qlmarkdown." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "qlmarkdown-render",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Note.md"] = "<script>bad</script>"
negative.update(refused=True, expect=[{"file": "Result.html", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.org.sbarex.qlmarkdown", "version": 1,
        "platform": "macos", "app": {"id": "org.sbarex.QLMarkdown",
                                     "name": "QLMarkdown"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["QLMarkdown CLI help"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
