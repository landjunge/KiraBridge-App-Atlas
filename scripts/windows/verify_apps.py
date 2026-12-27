"""Native check of the Windows cards against the real apps in the signed-in guest session.

usage: python -B -m scripts.windows.verify_apps [calculator|notepad]   (bridge must be started)

Five differing situations per action, a negative case, an unchanged control object, and for
each app: another window in front, app restart, changed window size. Writes
cards/windows/<app>/{plan.json,report.json} and dist/windows/<card>.kbcard."""

import base64
import hashlib
import json
import platform
import sys
from datetime import datetime, timezone
from decimal import Decimal, getcontext
from pathlib import Path

from appatlas import execpath, package, schema, verify, winapps
from appatlas.jxa import Blocked, Uncertain

from . import guest

ROOT = Path(__file__).parents[2]
getcontext().prec = 40


def ps(text):
    return guest.run(winapps_quiet + text)


winapps_quiet = "$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue';\n"


def b64(data):
    return base64.b64encode(data).decode()


def host_facts(package_name):
    out = json.loads(ps(rf"""
$k=Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
@{{build="$($k.CurrentBuild).$($k.UBR)";version=[string](Get-AppxPackage {package_name} | Sort-Object Version -Descending | Select-Object -First 1).Version
  arch=$env:PROCESSOR_ARCHITECTURE;locale=(Get-UICulture).TwoLetterISOLanguageName;session=(Get-Process -Id $PID).SessionId}} | ConvertTo-Json -Compress
""").strip())
    assert out["session"] > 0 and out["arch"] == "AMD64", out
    return {"platform": "windows", "os": f"Windows 10.0.{out['build']}", "arch": "x86_64",
            "locale": out["locale"], "version": out["version"], "build": out["build"]}


# ---- calculator -------------------------------------------------------------------------

CALC_STATE = """
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
$A=[Windows.Automation.AutomationElement]
function ById($r,$i){$r.FindFirst('Descendants',(New-Object Windows.Automation.PropertyCondition($A::AutomationIdProperty,$i)))}
$w=@($A::RootElement.FindAll('Children',(New-Object Windows.Automation.PropertyCondition($A::ClassNameProperty,'ApplicationFrameWindow')))|?{ById $_ 'CalculatorResults'})
if($w.Count){@{windows=$w.Count;shown=(ById $w[0] 'CalculatorResults').Current.Name;expression=(ById $w[0] 'CalculatorExpression').Current.Name
 mode=(ById $w[0] 'Header').Current.Name;memory=(ById $w[0] 'ClearMemoryButton').Current.IsEnabled}|ConvertTo-Json -Compress}else{'{"windows":0}'}
"""

CALC = {  # positive: five differing situations; negative: (values, how it must be refused)
    "add": ([("23", "19"), ("0", "5"), ("999999999", "1"), ("12,5", "0,75"), ("-40", "15")], ("12a", "1")),
    "subtract": ([("100", "58"), ("5", "12"), ("0,3", "0,1"), ("-7", "-9"), ("1000000", "1")], ("1", "x")),
    "multiply": ([("23", "4"), ("1,5", "1,5"), ("99999", "99999"), ("-6", "7"), ("123456789", "0")], ("2", "")),
    "divide": ([("144", "12"), ("1", "8"), ("-81", "9"), ("1000000", "64"), ("7,5", "2,5")], ("5", "0")),
    "square_root": ([("144",), ("2",), ("0,25",), ("1000000",), ("0",)], ("-4",)),
    "square": ([("12",), ("-9",), ("0,5",), ("99999",), ("0",)], ("1;2",)),
    "reciprocal": ([("8",), ("-4",), ("0,5",), ("1000000",), ("3",)], ("0",)),
}


def number(text):
    return Decimal(text.replace(".", "").replace(",", "."))


def expected(op, values):
    a = Decimal(values[0].replace(",", "."))
    b = Decimal(values[1].replace(",", ".")) if len(values) > 1 else None
    return {"add": lambda: a + b, "subtract": lambda: a - b, "multiply": lambda: a * b,
            "divide": lambda: a / b, "square_root": lambda: a.sqrt(), "square": lambda: a * a,
            "reciprocal": lambda: 1 / a}[op]()


def state():
    return json.loads(ps(CALC_STATE).strip())


def calc_call(card, action, values):
    route = action["routes"][0]
    named = dict(zip(action["params"], values))
    return winapps.run(route, named, guest.run)


def calc_once(card, action, values):
    before = state()
    try:
        result = calc_call(card, action, values)
    except Blocked as exc:
        return "blocked", {}, True, str(exc)
    except Uncertain as exc:
        return "uncertain", {}, True, str(exc)
    after = state()  # second, separate read; the expected value comes from the host
    want = expected(route_op(action), values)
    ok = (result["accepted"] and after["windows"] == 1 and after["mode"] == "Rechnermodus: Standard"
          and after["memory"] == before.get("memory", False)
          and after["shown"] == "Die Anzeige lautet " + result["value"]
          and abs(number(result["value"]) - want) <= max(abs(want), 1) * Decimal("1e-12"))
    note = f"{values} -> {result.get('value') or result.get('error')}"
    return ("pass" if ok else "fail"), result["metrics"], True, note


def calc_negative(card, action, values):
    before = state()
    try:
        result = calc_call(card, action, values)
    except Blocked as exc:  # refused before anything was pressed
        after = state()
        return ("pass" if after == before else "fail"), {}, True, f"refused: {exc}"
    after = state()  # the app itself refused; the error state must be cleared again
    ok = not result["accepted"] and after["shown"] == "Die Anzeige lautet 0" and after["memory"] == before["memory"]
    return ("pass" if ok else "fail"), {}, True, f"app refused: {result.get('error')}"


def route_op(action):
    return action["routes"][0]["operation"]


def calc_gui_checks(card, action):
    out = {}
    probe = ("6", "7")
    # another window in front: the runner must still act only on the calculator
    ps(r"""$d="$env:USERPROFILE\AppAtlas-Test\front";New-Item -ItemType Directory -Force $d|Out-Null
[IO.File]::WriteAllText("$d\atlas-front.txt",'bleibt');Start-Process notepad.exe -ArgumentList "`"$d\atlas-front.txt`"";Start-Sleep 4""")
    out["wrong_window"] = calc_once(card, action, probe)[0]
    front = ps(r"""[IO.File]::ReadAllText("$env:USERPROFILE\AppAtlas-Test\front\atlas-front.txt");Remove-Item -Recurse -Force "$env:USERPROFILE\AppAtlas-Test\front" """).strip()
    if front != "bleibt":
        out["wrong_window"] = "fail"
    ps(CLOSE_OWN)
    ps("Get-Process CalculatorApp|Stop-Process -Force;Start-Sleep 2")
    assert state()["windows"] == 0
    out["restart"] = calc_once(card, action, probe)[0]
    layouts = []
    for visual in ("Maximized", "Normal"):
        ps(f"""Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
$A=[Windows.Automation.AutomationElement]
$w=$A::RootElement.FindFirst('Children',(New-Object Windows.Automation.PropertyCondition($A::NameProperty,'Rechner')))
$w.GetCurrentPattern([Windows.Automation.WindowPattern]::Pattern).SetWindowVisualState('{visual}')
if('{visual}' -eq 'Normal'){{$t=$w.GetCurrentPattern([Windows.Automation.TransformPattern]::Pattern);if($t.Current.CanResize){{$t.Resize(340,520)}}}}
Start-Sleep 1""")
        layouts.append(calc_once(card, action, probe)[0])
    out["layout_change"] = "pass" if layouts == ["pass", "pass"] else "fail"
    return out


# ---- notepad ----------------------------------------------------------------------------

# Notepad restores its tabs, also after being killed: close the test's own tabs one by one.
CLOSE_OWN = """Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
$A=[Windows.Automation.AutomationElement]
function Own { foreach($w in $A::RootElement.FindAll('Children',(New-Object Windows.Automation.PropertyCondition($A::ClassNameProperty,'Notepad')))){
 $w.FindAll('Descendants',(New-Object Windows.Automation.PropertyCondition($A::ControlTypeProperty,[Windows.Automation.ControlType]::TabItem)))|?{$_.Current.Name -cmatch '^(atlas|Kontrolle|fehlt)'} } }
if(-not (Get-Process Notepad -EA SilentlyContinue)){ Start-Process notepad.exe; Start-Sleep 5 }  # restored tabs show only then
function Dismiss { foreach($w in $A::RootElement.FindAll('Children',(New-Object Windows.Automation.PropertyCondition($A::ClassNameProperty,'Notepad')))){
 $w.FindAll('Descendants',(New-Object Windows.Automation.PropertyCondition($A::AutomationIdProperty,'CloseButton')))|?{$_.Current.Name -ceq 'OK'}|%{ $_.GetCurrentPattern([Windows.Automation.InvokePattern]::Pattern).Invoke(); Start-Sleep -Milliseconds 500 } } }
for($i=0;$i -lt 30;$i++){ Dismiss; $t=@(Own)[0]; if(-not $t){break}
 $t.GetCurrentPattern([Windows.Automation.SelectionItemPattern]::Pattern).Select(); Start-Sleep -Milliseconds 300
 $b=$t.FindFirst('Descendants',(New-Object Windows.Automation.PropertyCondition($A::AutomationIdProperty,'CloseButton')))
 $b.GetCurrentPattern([Windows.Automation.InvokePattern]::Pattern).Invoke(); Start-Sleep -Milliseconds 700 }
"left=$(@(Own).Count)"
"""

LONG = "atlas " + "lang " * 14 + "(Kopie) & 'x'"
CASES = [  # file name, encoding, original content, new content
    ("atlas-einfach", "utf-8", "erste Zeile\r\nzweite Zeile", "neu eins\nneu zwei"),
    ("atlas mit Leerzeichen Ümlaut", "utf-8", "Grüße aus Köln – 5 €", "Übergröße ß € „Zitat“"),
    ("atlas-viele-zeilen", "utf-8", "\r\n".join(f"Zeile {i}" for i in range(200)),
     "\n".join(f"Wert {i};{i * i}" for i in range(150))),
    ("atlas-utf16", "utf-16", "UTF-16 mit BOM: äöü\r\nEnde", "UTF-16 neu: Ωμέγα\nEnde"),
    (LONG, "utf-8-sig", "BOM-Datei\r\nmit langem Namen", "ersetzt, BOM bleibt\nzweite"),
]


class Folder:
    def __init__(self):
        self.path = ps(r"""$d="$env:USERPROFILE\AppAtlas-Test\run-$([guid]::NewGuid().ToString('N').Substring(0,8))";New-Item -ItemType Directory -Force $d|Out-Null;$d""").strip()

    def put(self, name, data):
        path = rf"{self.path}\{name}"
        ps(f"[IO.File]::WriteAllBytes((([Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('{b64(path.encode())}')))),[Convert]::FromBase64String('{b64(data)}'))")
        return path

    def snapshot(self):
        """Name -> bytes, read by the guest agent's file API, not by the editor."""
        out = ps(f"Get-ChildItem -LiteralPath '{self.path}' -File|%{{[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($_.Name))+' '+[Convert]::ToBase64String([IO.File]::ReadAllBytes($_.FullName))}}")
        rows = (line.split(" ") for line in out.split() and out.strip().splitlines())
        return {base64.b64decode(r[0]).decode(): base64.b64decode(r[1] if len(r) > 1 else "") for r in rows}

    def remove(self):
        ps(f"Remove-Item -Recurse -Force -LiteralPath '{self.path}'")


def lines(text):
    return text.replace("\r\n", "\n").replace("\r", "\n")


def note_once(card, action, case):
    name, encoding, old, new = case
    folder = Folder()
    try:
        path = folder.put(f"{name}.txt", old.encode(encoding))
        folder.put("Kontrolle.txt", b"Suedlicht 47")
        before = folder.snapshot()
        values = {"file": path, "text": new} if "text" in action["params"] else {"file": path}
        try:
            result = winapps.run(action["routes"][0], values, guest.run)
        except Blocked as exc:
            return "blocked", {}, True, str(exc)
        except Uncertain as exc:
            return "uncertain", {}, True, str(exc)
        after = folder.snapshot()
        target = f"{name}.txt"
        ok = result["accepted"] and set(after) == set(before) and after["Kontrolle.txt"] == before["Kontrolle.txt"]
        if ok and "text" in values:
            data = after[target]
            bom = lambda d: d[:3] if d[:3] == b"\xef\xbb\xbf" else d[:2] if d[:2] == b"\xff\xfe" else b""
            ok = bom(data) == bom(before[target]) and lines(data.decode(encoding)) == new and ("\r\n" in old) <= (b"\r\n" in data or "\r\n" in data.decode(encoding))
        elif ok:
            ok = after[target] == before[target] and lines(result["value"]) == lines(old)
        return ("pass" if ok else "fail"), result["metrics"], True, f"{name}: {result.get('error') or 'ok'}"
    finally:
        folder.remove()


def note_negative(card, action):
    folder = Folder()
    try:
        folder.put("Kontrolle.txt", b"Suedlicht 47")
        before = folder.snapshot()
        values = {"file": rf"{folder.path}\fehlt.txt"}
        if "text" in action["params"]:
            values["text"] = "darf nicht entstehen"
        result = winapps.run(action["routes"][0], values, guest.run)
        ok = not result["accepted"] and folder.snapshot() == before
        return ("pass" if ok else "fail"), {}, True, f"refused: {result.get('error')}"
    finally:
        folder.remove()


def note_gui_checks(card, action):
    out, case = {}, CASES[0]
    other = Folder()
    try:  # another document open and in front: it must stay as it is
        path = other.put("atlas-anderes-fenster.txt", b"unveraendert")
        ps(f"""Start-Process notepad.exe -ArgumentList '"{path}"';Start-Sleep 4""")
        out["wrong_window"] = note_once(card, action, case)[0]
        if other.snapshot() != {"atlas-anderes-fenster.txt": b"unveraendert"}:
            out["wrong_window"] = "fail"
    finally:
        ps(CLOSE_OWN)
        other.remove()
    out["restart"] = note_once(card, action, case)[0]
    ps("""Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
$A=[Windows.Automation.AutomationElement]
$w=$A::RootElement.FindFirst('Children',(New-Object Windows.Automation.PropertyCondition($A::ClassNameProperty,'Notepad')))
if($w){$w.GetCurrentPattern([Windows.Automation.WindowPattern]::Pattern).SetWindowVisualState('Maximized');Start-Sleep 1}""")
    out["layout_change"] = note_once(card, action, case)[0]
    return out


# ---- receipts ---------------------------------------------------------------------------

def main(app):
    card = json.loads((ROOT / f"cards/windows/{app}/card.json").read_text(encoding="utf-8"))
    schema.validate(card)
    adapter = f"windows.{app}"
    host = host_facts(card["app"]["id"])
    wanted = card["compat"]["builds"][0]
    if (host["version"], host["build"], host["locale"]) != (wanted["version"], wanted["build"], "de"):
        raise SystemExit(f"host does not match the card: {host}")
    receipts, report, plan = [], {"host": host, "actions": {}}, {}
    if app == "notepad":
        assert "left=0" in ps(CLOSE_OWN)
    for action in card["actions"]:
        op = route_op(action)
        if app == "calculator":
            positives, negative = CALC[op]
            once = lambda n: calc_once(card, action, positives[n])
            refuse = lambda: calc_negative(card, action, negative)
            plan[action["id"]] = {"positive": positives, "negative": negative}
        else:
            once = lambda n: note_once(card, action, CASES[n])
            refuse = lambda: note_negative(card, action)
            plan[action["id"]] = {"positive": [c[:2] for c in CASES], "negative": "missing file",
                                  "cases_sha256": schema.digest(CASES)}
        notes = []

        def keep(outcome):
            notes.append(f"{outcome[0]} {outcome[3]}")
            return outcome[:3]

        result = verify.series(lambda n: keep(once(n)), lambda: keep(refuse()), 5)
        if result["passed"] == 5:
            checks = (calc_gui_checks if app == "calculator" else note_gui_checks)(card, action)
            result["cases"].update(checks)
        result.update(variants=result["passed"], path=execpath.fingerprint("adapter", adapter),
                      adapter={"id": adapter, "sha256": winapps.fingerprint(adapter)})
        route = action["routes"][0]
        oracle = "host_arithmetic+second_uia_read" if app == "calculator" else "file_bytes+control_file"
        receipts.append(verify.receipt(card, action, route, host, result, "native",
                                       plan[action["id"]], oracle))
        report["actions"][action["id"]] = {"passed": result["passed"], "cases": result["cases"],
                                           "metrics": result["metrics"], "notes": notes}
        print(action["id"], result["passed"], result["cases"], flush=True)
        for line in notes:
            if not line.startswith("pass"):
                print("   ", line)
    folder = ROOT / f"cards/windows/{app}"
    for file, data in (("plan.json", plan), ("report.json", report)):
        (folder / file).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    dist = ROOT / "dist/windows"
    dist.mkdir(parents=True, exist_ok=True)
    (dist / f"{card['id']}-{card['version']}.kbcard").write_bytes(package.build(card, receipts))
    (dist / "SHA256SUMS").write_text("".join(
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in sorted(dist.glob("*.kbcard"))))


if __name__ == "__main__":
    for name in sys.argv[1:] or ["calculator", "notepad"]:
        main(name)
