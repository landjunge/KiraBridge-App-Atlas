"""Run PowerShell in a UTM Windows guest, either as the guest agent (SYSTEM) or, through
agent.ps1, in the signed-in user's session. Test tooling only; nothing here ships in a card.

usage: python guest.py start | stop | run <file.ps1>
"""

import base64
import os
import subprocess
import sys
import time
import uuid
from pathlib import Path

UTMCTL = str(Path.home() / "Applications/UTM.app/Contents/MacOS/utmctl")
VM = os.environ.get("APPATLAS_WINDOWS_VM", "2B6EE828-02F0-42AE-B4FE-BE57C448F65E")
ROOT = r"C:\ProgramData\kira-atlas"
TASK = "KiraAtlasTestAgent"
CMD = r"C:\Windows\System32\cmd.exe"


def utm(*args, data=None, timeout=120):
    done = subprocess.run([UTMCTL, *args], input=data, capture_output=True, timeout=timeout)
    if done.returncode:
        raise RuntimeError(done.stderr.decode("utf-8", "replace").strip() or "utmctl failed")
    return done.stdout


def pull(path):
    try:
        return utm("file", "pull", VM, path)
    except RuntimeError:
        return b""


def push(path, data):
    utm("file", "push", VM, path, data=data)


def system(script, wait=90):
    """PowerShell as SYSTEM in session 0; returns its output."""
    token = uuid.uuid4().hex[:10]
    out, done = rf"C:\Windows\Temp\kira-{token}.txt", rf"C:\Windows\Temp\kira-{token}.done"
    script = "$ProgressPreference='SilentlyContinue';" + script
    encoded = base64.b64encode(script.encode("utf-16-le")).decode()
    utm("exec", VM, "--cmd", CMD, "/c",
        f"powershell.exe -NoProfile -NonInteractive -EncodedCommand {encoded} > {out} 2>&1"
        f" & echo ok > {done}")
    end = time.time() + wait
    while time.time() < end:
        if pull(done).strip():
            text = pull(out).decode("cp850", "replace")
            utm("exec", VM, "--cmd", CMD, "/c", f"del {out} {done}")
            return text
        time.sleep(1)
    raise TimeoutError("guest command did not finish")


def start():
    # in\ is read-only for ordinary users, so only the host decides what the agent runs.
    print(system(rf"""
$r='{ROOT}'; New-Item -ItemType Directory -Force "$r\in","$r\out" | Out-Null
icacls $r /inheritance:r /grant:r '*S-1-5-18:(OI)(CI)F' '*S-1-5-32-544:(OI)(CI)F' 'kiradev:(OI)(CI)RX' | Out-Null
icacls "$r\out" /grant 'kiradev:(OI)(CI)M' | Out-Null
Remove-Item "$r\in\*","$r\out\*" -Force -ErrorAction SilentlyContinue
'folders ready'"""))
    push(rf"{ROOT}\agent.ps1", Path(__file__).with_name("agent.ps1").read_bytes())
    print(system(rf"""
$c = Get-Content -Raw '{ROOT}\agent.ps1'
$e = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($c))
$a = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument "-NoProfile -NonInteractive -WindowStyle Hidden -EncodedCommand $e"
$p = New-ScheduledTaskPrincipal -UserId 'kiradev' -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName '{TASK}' -Action $a -Principal $p -Force | Out-Null
Start-ScheduledTask -TaskName '{TASK}'
Start-Sleep 2; (Get-ScheduledTask -TaskName '{TASK}').State"""))


def stop():
    push(rf"{ROOT}\in\stop.go", b"stop")
    time.sleep(2)
    print(system(rf"""
Unregister-ScheduledTask -TaskName '{TASK}' -Confirm:$false -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force '{ROOT}' -ErrorAction SilentlyContinue
"task left: $([bool](Get-ScheduledTask -TaskName '{TASK}' -ErrorAction SilentlyContinue))  folder left: $(Test-Path '{ROOT}')" """))


def run(script, wait=120):
    """PowerShell in the signed-in session; the agent must be running."""
    name = f"{int(time.time() * 1000)}-{uuid.uuid4().hex[:6]}"
    push(rf"{ROOT}\in\{name}.ps1", script.encode("utf-8-sig"))
    push(rf"{ROOT}\in\{name}.go", b"go")
    end = time.time() + wait
    while time.time() < end:
        if pull(rf"{ROOT}\out\{name}.done").strip():
            text = pull(rf"{ROOT}\out\{name}.txt").decode("utf-8", "replace")
            if text.startswith("KIRA-ERROR"):
                raise RuntimeError(text.strip())
            return text
        time.sleep(0.5)
    raise TimeoutError("no answer from the session agent")


if __name__ == "__main__":
    if sys.argv[1:2] == ["start"]:
        start()
    elif sys.argv[1:2] == ["stop"]:
        stop()
    else:
        print(run(Path(sys.argv[2]).read_text(encoding="utf-8")))
