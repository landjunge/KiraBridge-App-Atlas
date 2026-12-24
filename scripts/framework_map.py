"""Writes docs/FRAMEWORKS.md: candidate direct routes per installed Apple app."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from appatlas import frameworks  # noqa: E402

SHOWN = ("AppKit", "ApplicationServices")  # apply to every app, named once in the head


def main():
    rows, direct = [], 0
    for app in sorted(Path("/System/Applications").glob("*.app"), key=lambda p: p.stem.lower()):
        found = [c for c in frameworks.evaluate(app) if c["framework"] not in SHOWN]
        direct += any(c["tier"] == frameworks.DATA_API for c in found)
        names = ", ".join(f"{c['framework']} ({c['tier']})" for c in found) or "–"
        rows.append(f"| {app.stem} | {names} |")
    levels = "; ".join(f"{k} = {v}" for k, v in frameworks.KINDS.items())
    (ROOT / "docs/FRAMEWORKS.md").write_text(
        "# Direkte Bedienwege je App (Kandidaten)\n\n"
        "Erzeugt mit `scripts/framework_map.py`; dieselbe Bewertung schreibt der Roboter in jeden "
        "Baubericht (`route_candidates`). Kandidat heißt: noch nicht an der App belegt. "
        "Grundlage: ThreadDesk „App-Landkarten“ #79. Keine privaten Frameworks.\n\n"
        f"Stufen (kleiner zuerst): {levels}. Für jede App zusätzlich AppKit (Prozess) und, als "
        f"letzter Ausweg, ApplicationServices (Oberfläche). Apps mit direkter Daten-API: {direct}."
        "\n\n| App | Kandidaten (Stufe) |\n|---|---|\n" + "\n".join(rows) + "\n",
        encoding="utf-8")


if __name__ == "__main__":
    main()
