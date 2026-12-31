"""Give every Logic command without a key its own code, which exists on no keyboard.

python -B scripts/logic_keys_assign.py <new-backup-folder>

Logic Pro has to be closed. Keys the user has set are never changed. The backup is the whole
preferences file; restore it with `defaults import com.apple.logic10 <backup>`.
"""

import plistlib
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from appatlas import logic_key_names as names  # noqa: E402
from appatlas import logic_keys  # noqa: E402

PREFERENCES = Path.home() / "Library/Preferences/com.apple.logic10.plist"
# Logic shows a code without modifiers as empty, so each one gets at least one.
MODIFIERS = (1, 8, 9, 4, 5, 12, 13, 32, 33, 40, 41, 36, 37, 44, 45)


def missing(stored):
    """{number: entry} for every command without a key, each with a code still unused."""
    used = {(e["Key"], e["Modifier"]) for e in stored.values() if e["Flags"] & 1}
    free = ((key, mark) for mark in MODIFIERS for key in range(logic_keys.PROGRAM, 256)
            if (key, mark) not in used)
    return {str(number): {"Key": key, "Modifier": mark, "CharCode": 0, "Flags": 1}
            for number, (key, mark) in zip(
                (n for n in sorted(names.COMMANDS) if str(n) not in stored), free)}


def main(folder):
    if not subprocess.run(["pgrep", "-x", "Logic Pro"], capture_output=True).returncode:
        raise SystemExit("close Logic Pro first")
    if logic_keys._build() != names.BUILD:
        raise SystemExit("the command numbers belong to another Logic version")
    folder = Path(folder)
    folder.mkdir(parents=True)
    backup = shutil.copy2(PREFERENCES, folder / "com.apple.logic10.plist")
    settings = plistlib.loads(PREFERENCES.read_bytes())
    new = missing(settings["KeyCommands"])
    settings["KeyCommands"] |= new
    changed = folder / "new.plist"
    changed.write_bytes(plistlib.dumps(settings, fmt=plistlib.FMT_BINARY))
    subprocess.run(["defaults", "import", "com.apple.logic10", str(changed)], check=True)
    left = sum(str(n) not in settings["KeyCommands"] for n in names.COMMANDS)
    print(f"{len(new)} commands got a code, {left} are left without. Backup: {backup}")


if __name__ == "__main__":
    main(*sys.argv[1:2])
