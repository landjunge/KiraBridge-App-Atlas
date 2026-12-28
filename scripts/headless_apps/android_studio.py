"""Generate deterministic, original class and archive fixtures without running any class."""

import base64
import io
import json
import subprocess
import tempfile
import zipfile
from pathlib import Path

JDK = Path("/Applications/Android Studio.app/Contents/jre/Contents/Home/bin")
folder = Path("cards/macos/android-studio")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    names = [f"Example{n}" for n in range(5)]
    for name in names:
        (root / f"{name}.java").write_text(
            f"public interface {name} {{ public int value(); }}\n")
    subprocess.run([JDK / "javac", "-proc:none", "-g:none", *sorted(root.glob("*.java"))],
                   cwd=root, check=True)
    classes = [(root / f"{name}.class").read_bytes() for name in names]


def trial(kind, n):
    name = names[n]
    data = classes[n]
    if kind == "archive":
        file = "Test.jar"
        content = io.BytesIO()
        with zipfile.ZipFile(content, "w") as archive:
            archive.writestr(zipfile.ZipInfo(name + ".class"), data)
            archive.writestr(zipfile.ZipInfo("res/label.txt"), "fixture")
        data = content.getvalue()
        text = f"{name}.class\nres/label.txt\n"
    else:
        file = name + ".class"
        text = f"public interface {name} {{\n  public abstract int value();\n}}\n"
    return {"files": {file: {"base64": base64.b64encode(data).decode()}, "control": "keep"},
            "values": {"source": file, "target": "report.txt"},
            "expect": [{"file": "report.txt", "is": "equals", "text": text}]}


for kind, tool, mode, de, en in [
    ("archive", "studio-jar", "tf", "Dateien in APK oder JAR auflisten", "list APK or JAR entries"),
    ("declarations", "studio-javap", "-public", "Öffentliche Java-Deklarationen auflisten",
     "list public Java class declarations"),
]:
    actions.append({"id": kind, "capability": "studio." + kind, "effect": "write",
                    "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                    "params": {"source": {"type": "input_file", "kind": "file"},
                               "target": {"type": "output_file", "kind": "file"}},
                    "routes": [{"id": "cli", "kind": "cli", "tool": tool, "stdout": "{target}",
                                "args": [mode, "{source}"]}]})
    negative = trial(kind, 0)
    negative["files"][negative["values"]["source"]] = "invalid"
    negative.update(refused=True, expect=[{"file": "report.txt", "is": "absent"}])
    plan[kind] = {"positive": [trial(kind, n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.google.android.studio", "version": 1,
        "platform": "macos", "app": {"id": "com.google.android.studio", "name": "Android Studio"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["Bundled JDK jar and javap help"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
