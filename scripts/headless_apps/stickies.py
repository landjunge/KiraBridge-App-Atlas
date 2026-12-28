"""Use existing textutil routes on the text portion of Stickies notes."""
import json
from pathlib import Path

base = Path("cards/macos/textutil-documents")
dest = base.parent / "stickies"
dest.mkdir(exist_ok=True)
original = json.loads((base / "card.json").read_text())
cases = json.loads((base / "plan.json").read_text())
actions, plan = [], {}
for mode, de, en in [
    ("rtf-to-text", "Text aus einer Stickies-Notizdatei TXT.rtf lesen",
     "read text from a Stickies TXT.rtf file"),
    ("text-to-rtf", "RTF für einen Stickies-Import vorbereiten",
     "prepare RTF for import into Stickies"),
]:
    action = next(a for a in original["actions"] if a["id"] == mode)
    action.update(id="stickies-" + mode, title=de, intents={"de": [de], "en": [en]}, capability="stickies." + mode)
    actions.append(action)
    sample = json.dumps(cases[mode]["positive"])
    plan["stickies-" + mode] = {"positive": [json.loads(sample.replace("Nordlicht", word)) for word in
                               ["Notiz", "Idee", "Test", "Termin", "Pause"]],
                  "negative": cases[mode]["negative"]}
card = {"format": "kb-appcard/2", "id": "macos.com.apple.stickies", "version": 1,
        "platform": "macos", "app": {"id": "com.apple.Stickies", "name": "Stickies"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas",
                   "sources": ["Stickies bundled RTFD notes and public.rtf service"]}}
for key, data in (("card", card), ("plan", plan)):
    (dest / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
