"""Windows app adapters: fixed UI Automation scripts, values passed only as data.

`run(route, values, shell)` executes once. `shell(script) -> str` runs PowerShell in the
signed-in user's session; on Windows the default does that for the current session."""

import base64
import json
import re
import subprocess
import sys
from pathlib import Path

from ..flags import STRICT  # noqa: F401  (same package rules as the other runners)
from ..jxa import Blocked, Uncertain
from ..schema import digest

HERE = Path(__file__).parent
SCRIPTS = {"windows.calculator": "calculator.ps1", "windows.notepad": "notepad.ps1"}
NUMBER = re.compile(r"-?\d{1,9}(,\d{1,6})?")


def fingerprint(adapter):
    files = ("__init__.py", "common.ps1", SCRIPTS[adapter])
    return digest({n: digest((HERE / n).read_bytes().replace(b"\r\n", b"\n")) for n in files})


def script(adapter, operation, values):
    data = base64.b64encode(json.dumps({"op": operation, **values}).encode()).decode()
    head = ("$p=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('"
            f"{data}'))|ConvertFrom-Json\n")
    return head + "".join((HERE / n).read_text(encoding="utf-8")
                          for n in ("common.ps1", SCRIPTS[adapter]))


def local_shell(text):
    if sys.platform != "win32":
        raise Blocked("needs a Windows session (pass a shell)")
    encoded = base64.b64encode(("[Console]::OutputEncoding=[Text.Encoding]::UTF8\n" + text)
                               .encode("utf-16-le")).decode()
    try:
        done = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive",
                               "-EncodedCommand", encoded], capture_output=True, timeout=60)
    except subprocess.TimeoutExpired:
        raise Uncertain("timeout") from None
    return done.stdout.decode("utf-8", "replace")


def check(adapter, values):
    """Refuse before anything is touched."""
    if adapter == "windows.calculator":
        for name, value in values.items():
            if not NUMBER.fullmatch(value):
                raise Blocked(f"{name}: not a number like -12,5")
    elif "text" in values and any(c < " " and c not in "\n\t" for c in values["text"]):
        raise Blocked("text: control characters")


def run(route, values, shell=local_shell):
    adapter = route["adapter"]
    bound = {name: values[item[1:-1]] for name, item in route["params"].items()}
    check(adapter, bound)
    try:
        output = shell(script(adapter, route["operation"], bound))
        reply = json.loads(output.strip().splitlines()[-1])
    except Blocked:
        raise
    except Exception as exc:  # after dispatch nothing is known
        raise Uncertain(str(exc)[:500]) from exc
    if "blocked" in reply:
        raise Blocked(reply["blocked"])
    return {"accepted": reply["ok"], "value": reply.get("value"), "error": reply.get("error"),
            "seen": reply.get("seen"), "metrics": {"ms": reply.get("ms", 0)}}
