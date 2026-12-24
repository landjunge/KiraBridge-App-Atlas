"""Read what a Logic Pro project says about itself, from its files. Logic is not involved.

A `.logicx` project is a folder; `Alternatives/<n>/MetaData.plist` describes its last saved
state. Nothing is written, and a value that is absent or of another type is an error, never a
guess. A project with several alternatives is refused: which one is meant is not known here.
"""

import os
import plistlib
import time
from pathlib import Path

from .jxa import Blocked
from .schema import digest

ADAPTER = "macos.logic"
LIMIT = 5_000_000  # bytes; the factory projects stay far below
NOT_USED = "UnusedAudioFiles"


def fingerprint():
    return digest(Path(__file__).read_bytes().replace(b"\r\n", b"\n"))


def metadata(project):
    project = Path(project)
    if project.suffix != ".logicx" or not project.is_dir():
        raise Blocked("not a Logic project folder")
    found = sorted((project / "Alternatives").glob("*/MetaData.plist"))
    if len(found) != 1:
        raise Blocked("the project has no or several alternatives")
    if not found[0].is_file() or found[0].stat().st_size > LIMIT:
        raise Blocked("project metadata is not a plain file of plausible size")
    try:
        data = plistlib.loads(found[0].read_bytes())
    except Exception as exc:
        raise Blocked("project metadata is unreadable") from exc
    if not isinstance(data, dict):
        raise Blocked("project metadata is unreadable")
    return data


def value(data, key, kind):
    found = data.get(key)
    if type(found) not in (kind if isinstance(kind, tuple) else (kind,)):
        raise Blocked(f"project metadata has no usable {key}")
    return found


def number(data, key):
    found = value(data, key, int)
    if found <= 0:
        raise Blocked(f"project metadata has no usable {key}")
    return found


def tempo(data, project):
    found = value(data, "BeatsPerMinute", (int, float))
    if not 0 < found < 1000:
        raise Blocked("project metadata has no usable BeatsPerMinute")
    return float(found)


def key(data, project):
    return {"key": value(data, "SongKey", str), "mode": value(data, "SongGenderKey", str)}


def time_signature(data, project):
    return {"numerator": number(data, "SongSignatureNumerator"),
            "denominator": number(data, "SongSignatureDenominator")}


def track_count(data, project):
    return number(data, "NumberOfTracks")


def sample_rate(data, project):
    return number(data, "SampleRate")


def missing_files(data, project):
    """Listed files that are not there. Only absolute paths are judged: what a relative one
    is relative to is not established, so it is reported as unresolved."""
    missing, unresolved, checked = [], [], 0
    for name in sorted(k for k in data if k.endswith("Files") and k != NOT_USED):
        for path in value(data, name, list):
            if not isinstance(path, str) or not path or "\0" in path:
                raise Blocked(f"project metadata has no usable {name}")
            if not os.path.isabs(path):
                unresolved.append(path)
                continue
            checked += 1
            if not os.path.exists(path):
                missing.append(path)
    return {"missing": missing, "unresolved": unresolved, "checked": checked}


OPERATIONS = {f.__name__: f for f in (tempo, key, time_signature, track_count, sample_rate,
                                      missing_files)}


def run(route, values):
    """The runner for adapter routes of this module; same answer shape as runners.run."""
    begun = time.perf_counter()
    operation = OPERATIONS.get(route.get("operation"))
    if route.get("adapter") != ADAPTER or not operation or set(route["params"]) != {"project"}:
        raise Blocked("not a Logic project route")
    try:
        project = values["project"]
        found, error = operation(metadata(project), project), None
    except (Blocked, KeyError, OSError) as exc:
        found, error = None, str(exc)[:300]
    return {"accepted": error is None, "value": found, "error": error,
            "metrics": {"ms": (time.perf_counter() - begun) * 1000}}
