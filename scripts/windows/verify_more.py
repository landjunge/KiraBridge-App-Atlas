"""Native check of the Explorer and Paint cards. Bridge must be started.

usage: python -B -m scripts.windows.verify_more [explorer|paint] [action id ...]"""

import base64
import hashlib
import json
import sys
import uuid
from pathlib import Path

from appatlas import execpath, package, schema, verify
from appatlas.jxa import Blocked, Uncertain
from appatlas.winapps import files

from . import guest, images
from .verify_apps import ROOT, b64, ps

LONG = "lang " * 14 + "(Kopie) & 'x'"
NAMES = ["einfach", "mit Leerzeichen Ümlaut ß", "(Kopie) 'x' & y", LONG, "komma, und [klammer] #1"]


class Folder:
    def __init__(self, content):
        """content: relative path -> bytes, or None for a folder."""
        self.path = ps(r"""$d="$env:USERPROFILE\AppAtlas-Test\run-$([guid]::NewGuid().ToString('N').Substring(0,8))";New-Item -ItemType Directory -Force $d|Out-Null;$d""").strip()
        rows = [f"{b64(n.encode())} {'-' if d is None else '+' + b64(d)}" for n, d in content.items()]
        ps(rf"""foreach($row in @({",".join(f"'{r}'" for r in rows) or ''})){{ $n,$d=$row.Split(' ')
$f=Join-Path '{self.path}' ([Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($n)))
if($d -eq '-'){{ [void][IO.Directory]::CreateDirectory($f) }} else {{ [void][IO.Directory]::CreateDirectory((Split-Path -Parent $f))
[IO.File]::WriteAllBytes($f,[Convert]::FromBase64String($d.Substring(1))) }} }}""")

    def full(self, relative):
        return self.path + "\\" + relative.replace("/", "\\")

    def snapshot(self):
        out = ps(rf"""$root='{self.path}'; Get-ChildItem -LiteralPath $root -Recurse -Force|%{{ $n=$_.FullName.Substring($root.Length+1).Replace('\','/')
$d=if($_.PSIsContainer){{'-'}}else{{'='+[Convert]::ToBase64String([IO.File]::ReadAllBytes($_.FullName))}}
[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($n))+' '+$d }}""")
        found = {}
        for row in out.splitlines():
            if row.strip():
                name, data = row.split(" ")
                found[base64.b64decode(name).decode()] = None if data == "-" else base64.b64decode(data[1:])
        return found

    def remove(self):
        ps(f"Remove-Item -Recurse -Force -LiteralPath '{self.path}'")


# ---- cases: (files, parameters, expected(folder, before, after, result) -> bool) ---------

def changed(add=(), drop=()):
    """After = before without drop, plus add. Everything else byte equal."""
    def expected(folder, before, after, result):
        want = {k: v for k, v in before.items() if k not in drop}
        want.update({new: (None if old is None else before[old]) for new, old in add})
        return after == want
    return expected


def explorer_cases(op):
    control = {"Kontrolle.txt": b"Suedlicht 47"}
    for index, name in enumerate(NAMES):
        data = bytes(range(256)) * 800 if index == 3 else f"Inhalt {name}".encode()
        source, target = f"{name}.txt", f"ziel/{name}.txt"
        if op == "create_folder":
            where = f"ziel/{name}" if index % 2 else name
            yield {**control, "ziel": None}, {"target": where}, changed(add=[(where, None)])
        elif op in ("copy", "move"):
            yield ({**control, "ziel": None, source: data}, {"source": source, "target": target},
                   changed(add=[(target, source)], drop=() if op == "copy" else (source,)))
        elif op == "rename":
            yield ({**control, "alt.txt": data}, {"file": "alt.txt", "name": source},
                   changed(add=[(source, "alt.txt")], drop=("alt.txt",)))
        elif op == "recycle":
            unique = f"{name} {uuid.uuid4().hex[:6]}.txt"

            def binned(folder, before, after, result, unique=unique):
                count = ps(rf"""$n=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('{b64(unique.encode())}'))
$hit=@((New-Object -ComObject Shell.Application).NameSpace(10).Items()|?{{ $_.Name -ceq $n -or $_.Name -ceq [IO.Path]::GetFileNameWithoutExtension($n) }})
$hit.Count; $hit|%{{ Remove-Item -LiteralPath $_.Path -Force }}""").strip()
                return count == "1" and changed(drop=(unique,))(folder, before, after, result)
            yield {**control, unique: data}, {"file": unique}, binned
        elif op == "list":
            content = [{}, {"a.txt": b"1"}, {"b.txt": b"22", "unter": None, "a.txt": b""},
                       {f"{n}.txt": n.encode() for n in NAMES},
                       {f"Datei {i:02}.txt": b"x" * i for i in range(60)}][index]

            def listed(folder, before, after, result, content=content):
                got = sorted((r["name"], r["kind"], r["size"]) for r in (result["value"] or []))
                want = sorted((n, "folder" if d is None else "file", 0 if d is None else len(d))
                              for n, d in content.items())
                return got == want and after == before
            yield {"o": None, **{f"o/{n}": d for n, d in content.items()}}, {"folder": "o"}, listed
        elif op == "open_folder":
            def shown(folder, before, after, result, name=name):
                seen = windows_shown()
                return seen == [(folder.full(name), [])] and after == before
            yield {**control, name: None}, {"folder": name}, shown
        elif op == "reveal":
            def marked(folder, before, after, result, source=source):
                seen = windows_shown()
                return seen == [(folder.path, [folder.full(source)])] and after == before
            yield {**control, source: data}, {"file": source}, marked


def explorer_negative(op):
    content = {"Kontrolle.txt": b"Suedlicht 47", "da.txt": b"alt", "ziel": None, "ziel/da.txt": b"bleibt"}
    values = {"create_folder": {"target": "ziel"}, "copy": {"source": "da.txt", "target": "ziel/da.txt"},
              "move": {"source": "da.txt", "target": "ziel/da.txt"},
              "rename": {"file": "da.txt", "name": "Kontrolle.txt"}, "recycle": {"file": "fehlt.txt"},
              "list": {"folder": "fehlt"}, "open_folder": {"folder": "fehlt"}, "reveal": {"file": "fehlt.txt"}}
    return content, values[op]


def pattern(width, height, seed):
    return [[((x * 37 + seed) % 256, (y * 53 + seed * 3) % 256, (x * y + seed * 7) % 256)
             for x in range(width)] for y in range(height)]


SIZES = [(3, 2), (64, 48), (100, 1), (17, 31), (200, 150)]
BLOCKS = [[(200, 30, 30), (30, 200, 30)], [(30, 30, 200), (220, 220, 40)]]


def paint_cases(op):
    control = {"Kontrolle.txt": b"Suedlicht 47"}
    for index, name in enumerate(NAMES):
        width, height = SIZES[index]
        rows = pattern(width, height, index + 1)
        source, target = f"{name}.png", f"neu {name}.png"
        if op == "open":
            def shown(folder, before, after, result, source=source):
                out = ps("Get-Process mspaint -EA SilentlyContinue|%{[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($_.MainWindowTitle))}").split()
                names = [base64.b64decode(t).decode() for t in out]
                stem = source.rpartition(".")[0]
                return names in ([f"{source} - Paint"], [f"{stem} - Paint"]) and after == before
            yield {**control, source: images.png(rows)}, {"file": source}, shown
            continue
        data, values, want = images.png(rows), {"source": source, "target": target}, None
        if op == "rotate_right":
            want = [list(column[::-1]) for column in zip(*rows)]
        elif op == "flip_horizontal":
            want = [row[::-1] for row in rows]
        elif op == "crop":
            x, y, w, h = [(1, 0, 2, 2), (0, 0, 64, 48), (99, 0, 1, 1), (5, 7, 10, 20), (50, 25, 100, 100)][index]
            values.update(x=x, y=y, width=w, height=h)
            want = [row[x:x + w] for row in rows[y:y + h]]
        elif op == "resize":
            factor_x, factor_y = [(4, 4), (16, 8), (50, 50), (8, 32), (100, 75)][index]
            data = images.png([[BLOCKS[y * 2 // 8][x * 2 // 8] for x in range(8)] for y in range(8)])
            values.update(width=8 * factor_x, height=8 * factor_y)
        elif op == "convert":
            kind = ["bmp", "png", "jpg", "bmp", "jpg"][index]
            values["target"] = target = f"neu {name}.{kind}"
            if index == 1:
                source = f"{name}.bmp"
                data, values["source"] = images.bmp(rows), source
            want = rows

        def picture(folder, before, after, result, source=source, target=target, want=want,
                    values=values):
            if set(after) != set(before) | {target} or any(after[k] != before[k] for k in before):
                return False
            out = after[target]
            size = (result["value"]["width"], result["value"]["height"])
            if op == "resize":
                got = images.read(out)
                w, h = values["width"], values["height"]
                return size == (w, h) == (len(got[0]), len(got)) and all(
                    abs(got[h * (2 * j + 1) // 4][w * (2 * i + 1) // 4][c] - BLOCKS[j][i][c]) <= 8
                    for i in (0, 1) for j in (0, 1) for c in range(3))
            if target.endswith(".jpg"):
                return images.jpeg_size(out) == size == (len(want[0]), len(want))
            return images.read(out) == want and size == (len(want[0]), len(want))
        yield {**control, source: data}, values, picture


def paint_negative(op):
    good = images.png(pattern(4, 4, 9))
    content = {"a.png": good, "da.png": good, "Kontrolle.txt": b"Suedlicht 47"}
    if op == "open":
        return content, {"file": "fehlt.png"}
    values = {"source": "a.png", "target": "da.png"}
    if op == "resize":
        values.update(width=8, height=8)
    if op == "crop":
        values = {"source": "a.png", "target": "neu.png", "x": 2, "y": 2, "width": 3, "height": 3}
    return content, values


# ---- running ------------------------------------------------------------------------------

WINDOWS = """$out=@((New-Object -ComObject Shell.Application).Windows()|%{ try{ $f=$_.Document.Folder.Self.Path
if($f -like "$env:USERPROFILE\\AppAtlas-Test\\*"){ @{folder=$f;selected=@($_.Document.SelectedItems()|%{$_.Path})} } }catch{} })
'['+(($out|%{ConvertTo-Json -Compress $_}) -join ',')+']'"""
CLOSE = """foreach($w in @((New-Object -ComObject Shell.Application).Windows())){ try{ if($w.Document.Folder.Self.Path -like "$env:USERPROFILE\\AppAtlas-Test\\*"){$w.Quit()} }catch{} }
Get-Process mspaint -EA SilentlyContinue|Stop-Process -Force; Start-Sleep 1"""


def windows_shown():
    return [(w["folder"], w["selected"]) for w in json.loads(ps(WINDOWS).strip())]


def shows(op):
    return op in ("open", "open_folder", "reveal")


def bound(action, folder, values):
    out = {}
    for name, value in values.items():
        kind = action["params"][name]["type"]
        out[name] = folder.full(value) if kind in ("input_file", "output_file") else str(value)
    return out


def attempt(action, case, refused=False):
    content, values = case[0], case[1]
    op = action["routes"][0]["operation"]
    folder = Folder(content)
    try:
        before = folder.snapshot()
        try:
            result = files.run(action["routes"][0], bound(action, folder, values), guest.run)
        except Blocked as exc:
            return "blocked", {}, True, str(exc)
        except Uncertain as exc:
            return "uncertain", {}, True, str(exc)
        after = folder.snapshot()
        if refused:
            ok = not result["accepted"] and after == before and not windows_shown()
        else:
            ok = result["accepted"] and case[2](folder, before, after, result)
        note = f"{ {k: v for k, v in values.items()} } {result.get('error') or ''}"
        return ("pass" if ok else "fail"), result["metrics"], True, note
    finally:
        if shows(op):
            ps(CLOSE)
        folder.remove()


def host_facts(app):
    version = ("(Get-Item $env:WINDIR\\explorer.exe).VersionInfo.ProductVersion" if app == "explorer"
               else "(Get-AppxPackage Microsoft.Paint|Sort-Object Version -Descending|Select-Object -First 1).Version")
    out = json.loads(ps(rf"""$k=Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
@{{build="$($k.CurrentBuild).$($k.UBR)";version=[string]{version};arch=$env:PROCESSOR_ARCHITECTURE
locale=(Get-UICulture).TwoLetterISOLanguageName;session=(Get-Process -Id $PID).SessionId}}|ConvertTo-Json -Compress""").strip())
    assert out["session"] > 0 and out["arch"] == "AMD64", out
    return {"platform": "windows", "os": f"Windows 10.0.{out['build']}", "arch": "x86_64",
            "locale": out["locale"], "version": out["version"], "build": out["build"]}


def main(app, only=()):
    card = json.loads((ROOT / f"cards/windows/{app}/card.json").read_text(encoding="utf-8"))
    schema.validate(card)
    adapter = f"windows.{app}"
    host = host_facts(app)
    wanted = card["compat"]["builds"][0]
    if (host["version"], host["build"], host["locale"]) != (wanted["version"], wanted["build"], "de"):
        raise SystemExit(f"host does not match the card: {host}")
    cases_of, negative_of = (explorer_cases, explorer_negative) if app == "explorer" else (paint_cases, paint_negative)
    folder = ROOT / f"cards/windows/{app}"
    target = ROOT / "dist/windows" / f"{card['id']}-{card['version']}.kbcard"
    # Keep what is already proven; only the named (or still unproven) actions run.
    kept = {r["action"]: r for r in package.read(target)["receipts"]} if target.exists() else {}
    report = json.loads((folder / "report.json").read_text()) if (folder / "report.json").exists() else {"host": host, "actions": {}}
    plan = json.loads((folder / "plan.json").read_text()) if (folder / "plan.json").exists() else {}
    ps(CLOSE)
    for action in card["actions"]:
        ident, op = action["id"], action["routes"][0]["operation"]
        if ident in only or (not only and ident not in kept):
            cases = list(cases_of(op))
            empty = negative_of(op)
            plan[ident] = {"positive": [{"files": sorted(c[0]), "values": c[1]} for c in cases],
                           "negative": {"files": sorted(empty[0]), "values": empty[1]}}
            notes = []

            def keep(outcome):
                notes.append(f"{outcome[0]} {outcome[3]}")
                return outcome[:3]

            result = verify.series(lambda n: keep(attempt(action, cases[n])),
                                   lambda: keep(attempt(action, empty, refused=True)), 5)
            if result["passed"] == 5 and shows(op):
                # another window of the same kind is already open and must not count
                other = Folder({"anderes": None, "anderes.png": images.png(pattern(4, 4, 2))})
                try:
                    ps(f"Start-Process explorer.exe '\"{other.full('anderes')}\"'" if app == "explorer"
                       else f"Start-Process mspaint.exe '\"{other.full('anderes.png')}\"'")
                    ps("Start-Sleep 3")
                    got = files.run(action["routes"][0], bound(action, other, {"folder": "anderes"} if op == "open_folder"
                                    else {"file": "anderes.png"}), guest.run)
                    # already open: Paint refuses, Explorer may reuse the window
                    result["cases"]["wrong_window"] = "pass" if got["accepted"] else "fail"
                except Blocked:
                    result["cases"]["wrong_window"] = "pass"
                finally:
                    ps(CLOSE)
                    other.remove()
            result.update(variants=result["passed"], path=execpath.fingerprint("adapter", adapter),
                          adapter={"id": adapter, "sha256": files.fingerprint(adapter)})
            oracle = "shell_window+file_bytes" if shows(op) else "file_bytes+control_file"
            if result["passed"] == 5 and result["cases"].get("negative") == "pass":
                kept[ident] = verify.receipt(card, action, action["routes"][0], host, result,
                                             "native", plan[ident], oracle)
            else:
                kept.pop(ident, None)
            report["actions"][ident] = {"passed": result["passed"], "cases": result["cases"],
                                        "metrics": result["metrics"], "notes": notes}
            print(ident, result["passed"], result["cases"], result["metrics"].get("p50_ms"), flush=True)
            for line in notes:
                if not line.startswith("pass"):
                    print("   ", line[:400], flush=True)
            for file, data in (("plan.json", plan), ("report.json", report)):
                (folder / file).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
            target.write_bytes(package.build(card, list(kept.values())))
    (target.parent / "SHA256SUMS").write_text("".join(
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in sorted(target.parent.glob("*.kbcard"))))


if __name__ == "__main__":
    main(sys.argv[1], tuple(sys.argv[2:]))
