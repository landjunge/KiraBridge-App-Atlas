"""Explorer and Paint functions by their fastest checked route (cards/windows/*/candidates.json).

Kept apart from __init__.py so that the calculator and Notepad receipts stay valid."""

import json
import base64

from ..jxa import Blocked, Uncertain
from ..schema import digest
from . import HERE, local_shell

SCRIPTS = {"windows.explorer": "explorer.ps1", "windows.paint": "paint.ps1"}
NAME_FORBIDDEN = set('\\/:*?"<>|')


def fingerprint(adapter):
    files = ("__init__.py", "files.py", "common.ps1", SCRIPTS[adapter])
    return digest({n: digest((HERE / n).read_bytes().replace(b"\r\n", b"\n")) for n in files})


def script(adapter, operation, values):
    data = base64.b64encode(json.dumps({"op": operation, **values}).encode()).decode()
    head = ("$p=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('"
            f"{data}'))|ConvertFrom-Json\n")
    return head + "".join((HERE / n).read_text(encoding="utf-8")
                          for n in ("common.ps1", SCRIPTS[adapter]))


def check(values):
    """Refuse before anything is touched: absolute drive paths, plain names, positive sizes."""
    for name, value in values.items():
        if name in ("source", "target", "file", "folder"):
            if not (len(value) > 3 and value[1:3] == ":\\" and ".." not in value.split("\\")):
                raise Blocked(f"{name}: absolute path on a drive needed")
        elif name == "name":
            if not value or value.strip(". ") != value or NAME_FORBIDDEN & set(value):
                raise Blocked("name: not a plain file name")
        elif not value.isdigit() or not (name in ("x", "y") or int(value) > 0) or int(value) > 20000:
            raise Blocked(f"{name}: whole number from 1 to 20000 needed")


def run(route, values, shell=local_shell):
    adapter = route["adapter"]
    bound = {name: str(values[item[1:-1]]) for name, item in route["params"].items()}
    check(bound)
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
            "metrics": {"ms": reply.get("ms", 0)}}
