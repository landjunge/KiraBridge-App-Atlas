"""One run of the six Logic project routes on synthetic project folders made for it.

usage: python -B scripts/logic_check.py <out>

Logic is neither started nor addressed; only its Info.plist is read for the version the card
names. The test projects are folders with a MetaData.plist written here (no music, no
ProjectData) in a temporary place. Expected values are the written ones; plutil reads the same
files as a second, independent reader.
"""

import hashlib
import json
import platform
import plistlib
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from appatlas import discover, execpath, logic, package, robot, schema  # noqa: E402

LOGIC = "/Applications/Logic Pro.app"
DRAFT = ROOT / "cards/drafts/logic-project/card.json"
PLUTIL = {"tempo": ["BeatsPerMinute"], "key": ["SongKey", "SongGenderKey"],
          "time-signature": ["SongSignatureNumerator", "SongSignatureDenominator"],
          "track-count": ["NumberOfTracks"], "sample-rate": ["SampleRate"], "missing-files": []}


def project(folder, name, data, fmt=plistlib.FMT_XML):
    path = folder / f"{name}.logicx"
    (path / "Alternatives/000").mkdir(parents=True)
    (path / "Alternatives/000/MetaData.plist").write_bytes(plistlib.dumps(data, fmt=fmt))
    return path


def fixtures(work):
    """Subject and control with different values; one listed file exists, one does not."""
    present, absent = work / "vorhanden.wav", work / "fehlt.wav"
    present.write_bytes(b"")
    values = {"BeatsPerMinute": 93.5, "SongKey": "F#", "SongGenderKey": "minor",
              "SongSignatureNumerator": 7, "SongSignatureDenominator": 8, "NumberOfTracks": 11,
              "SampleRate": 48000, "AudioFiles": [str(present), str(absent)],
              "SamplerInstrumentsFiles": ["relativ/instrument.exs"],
              "UnusedAudioFiles": [str(work / "unbenutzt.wav")]}
    other = {**values, "BeatsPerMinute": 120, "SongKey": "C", "SongGenderKey": "major",
             "SongSignatureNumerator": 4, "SongSignatureDenominator": 4, "NumberOfTracks": 2,
             "SampleRate": 44100, "AudioFiles": []}
    expected = {"tempo": 93.5, "key": {"key": "F#", "mode": "minor"},
                "time-signature": {"numerator": 7, "denominator": 8}, "track-count": 11,
                "sample-rate": 48000,
                "missing-files": {"missing": [str(absent)],
                                  "unresolved": ["relativ/instrument.exs"], "checked": 2}}
    return (project(work, "Atlas-Probe", values, plistlib.FMT_BINARY),
            project(work, "Atlas-Kontrolle", other), expected)


def tree(path):
    return {p.relative_to(path).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(path.rglob("*")) if p.is_file()}


def plutil(path, keys):
    meta = str(path / "Alternatives/000/MetaData.plist")
    return [subprocess.run(["/usr/bin/plutil", "-extract", k, "raw", "-o", "-", meta],
                           capture_output=True, text=True, check=True).stdout.strip()
            for k in keys]


def agrees(found, raw):
    values = list(found.values()) if isinstance(found, dict) else [found]
    return all(float(r) == v if isinstance(v, (int, float)) else r == v
               for v, r in zip(values, raw))


def main(out):
    out = Path(out)
    card = json.loads(DRAFT.read_text("utf-8"))
    host = discover.host()
    app = discover.macos_app(LOGIC)[0]
    host.update(version=app["version"], build=app["build"])
    work = Path(tempfile.mkdtemp(prefix="atlas-logic-")).resolve()
    receipts, done = [], []
    try:
        subject, control, expected = fixtures(work)
        before = tree(work)
        for action in card["actions"]:
            route, name = action["routes"][0], action["id"]
            reply = logic.run(route, {"project": str(subject)})
            refused = logic.run(route, {"project": str(work / "Fehlt.logicx")})
            found = reply["value"]
            cases = {
                "positive": "pass" if reply["accepted"] and found == expected[name]
                and agrees(found, plutil(subject, PLUTIL[name])) else "fail",
                "negative": "fail" if refused["accepted"] else "pass",
                "control_unchanged": "pass" if tree(work) == before else "fail"}
            print(name, cases, flush=True)
            if set(cases.values()) != {"pass"}:
                continue
            ms = round(reply["metrics"]["ms"], 2)
            receipts.append({
                "format": "kb-receipt/1", "mode": "native", "action": name, "route": route["id"],
                "digest": schema.action_digest(card, action, route),
                "plan_sha256": schema.digest(Path(__file__).read_bytes()),
                "oracle": "synthetic-project+plutil+filesystem",
                "host": {k: host[k]
                         for k in ("platform", "os", "arch", "locale", "version", "build")},
                "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "python": platform.python_version(), "runs": 1, "passed": 1, "variants": 1,
                "cases": cases, "metrics": {"p50_ms": ms, "p95_ms": ms}, "ack_reliable": True,
                "path": execpath.fingerprint("adapter", logic.ADAPTER),
                "adapter": {"library": "app-atlas", "adapter": logic.ADAPTER,
                            "sha256": logic.fingerprint()}})
            done.append(name)
        if done:
            card = {**card, "actions": [a for a in card["actions"] if a["id"] in done]}
            robot.checkpoint(out, card, receipts)
            (out / f"{card['id']}-{card['version']}.kbcard").write_bytes(
                package.build(card, receipts))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print("verified", len(done), "of 6")


if __name__ == "__main__":
    main(sys.argv[1])
