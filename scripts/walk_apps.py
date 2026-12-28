"""All recognised apps along Kira's path -> evidence/app-walk.json and docs/APP-WALK.md.

    python3 -m kirabridge.app_controls catalog --installed > catalog.json
    python3 scripts/walk_apps.py catalog.json [--ready DIR] [--drafts DIR]
"""

import argparse
import json
import os
import plistlib
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, ".")
from appatlas import pathway, walk  # noqa: E402

p = argparse.ArgumentParser()
p.add_argument("catalog")
p.add_argument("--ready", help="folder with verified packages that are not installed yet")
p.add_argument("--drafts", help="drafts/macos folder")
args = p.parse_args()

paths = {}
for root in ("/System/Applications", "/Applications", str(Path.home() / "Applications"),
             "/System/Library/CoreServices", "/Library/Apple/System/Applications",
             "/Library/Developer/Applications", "/System/Cryptexes/App/System/Applications"):
    for folder, dirs, _ in os.walk(root):
        for name in [d for d in dirs if d.endswith(".app")]:
            app = Path(folder, name)
            try:
                info = plistlib.loads((app / "Contents/Info.plist").read_bytes())
                paths.setdefault(info["CFBundleIdentifier"], app)
            except (OSError, KeyError, ValueError):
                pass
        dirs[:] = [d for d in dirs if "." not in d]

apps = json.loads(Path(args.catalog).read_text(encoding="utf-8"))["apps"]
installed = walk.cards_in("dist/macos")
have = {i["card"]["app"]["id"] for i in installed}
ready = [i for i in walk.cards_in(args.ready) if i["card"]["app"]["id"] not in have] \
    if args.ready else []
drafts = [json.loads(f.read_text(encoding="utf-8"))["app"]["id"]
          for f in Path(args.drafts).glob("*/card.json")] if args.drafts else []
kira = json.loads(Path("evidence/kira-entry-98.json").read_text(encoding="utf-8"))["apps"]
rows = walk.walk(apps, paths, installed, ready, drafts, kira)
Path("evidence/app-walk.json").write_text(
    json.dumps(rows, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

count = Counter(r["status"] for r in rows)
first = Counter(r["first_missing_step"] for r in rows)
head = [f"# Alle {len(rows)} erkannten Apps auf Kiras Optimalweg", "",
        "Erzeugt mit `scripts/walk_apps.py` aus Katalog, Karten, Belegen, Programmpaketen und "
        "Kiras Eintrag 98. Es wurde keine App gestartet. „Keiner im Kartencheck“ heißt nicht "
        "live abgenommen.", "",
        "Die Schritte: " + "; ".join(f"**{n}** {t}" for n, t in pathway.STEPS.items()) + ".", "",
        "Stand: " + ", ".join(f"{v} {k}" for k, v in count.most_common()) + ". Erster fehlender "
        "Schritt: " + ", ".join(f"Schritt {k}: {v}" if k else f"keiner: {v}"
                                for k, v in sorted(first.items(), key=lambda x: x[0] or 9)) + ".",
        "", "Optimalwege ohne „geprüft“ oder Kira-Befund sind Kandidaten aus dem Programmpaket, "
        "keine Nachweise.", ""]
Path("docs/APP-WALK.md").write_text("\n".join(head) + walk.report(rows) + "\n", encoding="utf-8")
print(len(rows), dict(count), dict(first), "without bundle path:",
      sum(r["bundle"] not in paths for r in rows))
