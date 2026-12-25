"""Every recognised app against Kira's path: what is proven, which step is missing, which way next.

Reads bundles, cards and recorded findings. Starts nothing and asks no app anything.
"""

import json
import plistlib
from collections import Counter
from pathlib import Path

from . import package, pathway


def bundle_facts(path):
    """Ways a bundle offers, read from its files only."""
    contents = Path(path) / "Contents"
    try:
        info = plistlib.loads((contents / "Info.plist").read_bytes())
    except (OSError, ValueError):
        return {}
    resources = contents / "Resources"
    intents = resources / "Metadata.appintents" / "extract.actionsdata"
    try:
        actions = len(json.loads(intents.read_bytes()).get("actions", {}))
    except (OSError, ValueError, AttributeError):
        actions = 0
    return {"sdef": bool(info.get("OSAScriptingDefinition") or info.get("NSAppleScriptEnabled")),
            "intents": actions,
            "schemes": sorted(s for t in info.get("CFBundleURLTypes", [])
                              for s in t.get("CFBundleURLSchemes", []))}


def cards_in(folder):
    return [package.read(p) for p in sorted(Path(folder).glob("*.kbcard"))]


def candidate(facts):
    """The most direct way a bundle announces. A candidate, not a proof."""
    if facts.get("sdef"):
        return "Apple events laut Skriptwörterbuch"
    if facts.get("intents"):
        return f"App-Intent über einen Kurzbefehl ({facts['intents']} Intents)"
    if facts.get("schemes"):
        return f"Adresse öffnen ({facts['schemes'][0]}:)"
    return "Bedienungshilfen oder Tasten am Fenster"


def row(app, facts, installed, ready, drafts, kira):
    bundle = app["bundle"]
    out = {"bundle": bundle, "name": app["name"].replace("\u00ad", ""), "version": app["version"],
           "card": None, "actions": 0, "status": "", "missing": [], "best": "",
           "facts": facts,
           "catalog": dict(Counter(a["status"] for a in app.get("actions", [])))}
    items = installed.get(bundle) or ready.get(bundle) or []
    if items:
        gaps = Counter()
        for item in items:
            out["actions"] += len(item["card"]["actions"])
            for step, actions in pathway.audit(item["card"], item["receipts"]).items():
                gaps[step] += len(actions)
        out["card"] = "installiert" if bundle in installed else "bereit (PR 11)"
        kinds = sorted({r["kind"] for i in items for a in i["card"]["actions"] for r in a["routes"]})
        out["best"] = "geprüfte Kartenroute: " + ", ".join(kinds)
        texts = {3: "{} Funktionen brauchen eine interne Kennung",
                 4: "{} Funktionen ohne Beleg", 5: "{} Änderungen ohne Rückleseweg"}
        out["missing"] = [{"step": s, "what": texts[s].format(n)} for s, n in sorted(gaps.items())]
        if bundle not in installed:
            out["missing"].insert(0, {"step": 4, "what": "Karte nicht installiert"})
            if kinds == ["cli"]:
                out["best"] = "Systemwerkzeug oder Framework-Helfer ohne die App (PR 11)"
    elif bundle in drafts:
        out.update(card="Entwurf (PR 11)", status="Entwurf",
                   best="Kurzbefehl, Menü oder Adresse laut Entwurf",
                   missing=[{"step": 4, "what": "kein Beleg nach Kartenstandard"},
                            {"step": 5, "what": "Rückleseweg nicht in der Karte"}])
    else:
        out.update(status="keine Karte", best=candidate(facts),
                   missing=[{"step": 2, "what": "keine Karte: Funktionen nicht auffindbar"}])
    if bundle in kira:
        found = kira[bundle]
        out["kira"] = found
        out["best"] = found["best"]
        out["missing"].insert(0, {"step": found["step"], "what": "Kira: " + found["missing"]})
    if out["card"] in ("installiert", "bereit (PR 11)"):  # Kira's findings count too
        out["status"] = "Karte mit Lücken" if out["missing"] else "ohne bekannte Lücke"
    out["first_missing_step"] = min((m["step"] for m in out["missing"]), default=None)
    return out


def walk(apps, paths, installed, ready=None, drafts=(), kira=None):
    """apps: catalogue entries; paths: {bundle id: bundle path}."""
    def by_app(items):
        found = {}
        for item in items:
            found.setdefault(item["card"]["app"]["id"], []).append(item)
        return found

    installed, ready = by_app(installed), by_app(ready or [])
    return [row(app, bundle_facts(paths[app["bundle"]]) if app["bundle"] in paths else {},
                installed, ready, set(drafts), kira or {}) for app in apps]


def report(rows):
    lines = ["| App | Stand | Fehlender Schritt | Optimalweg |", "|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: (r["status"] == "keine Karte", r["name"].casefold())):
        gaps = "; ".join(f"{m['step']}: {m['what']}" for m in r["missing"]) or "keiner im Kartencheck"
        cells = (r["name"], r["status"], gaps, r["best"])
        lines.append("| " + " | ".join(c.replace("|", "/") for c in cells) + " |")
    return "\n".join(lines)
