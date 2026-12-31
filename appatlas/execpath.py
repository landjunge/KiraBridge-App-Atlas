"""Which code turns a route into an effect. A receipt is only worth as much as this stays equal."""

import re
import sys
from functools import lru_cache
from pathlib import Path

from . import jxa
from .schema import digest

ROOT = Path(__file__).parent
FILES = {"cli": ("runners.py", "flags.py", "tools/*.py"),
         "apple_event": ("runners.py", "jxa.py"),
         "adapter": ("runners.py", "photokit.py")}


def app_files(app_id):
    """The module that addresses this app, and the sibling modules it builds on."""
    from .apps import PROVIDERS

    provider = PROVIDERS.get(app_id)
    if not provider or not provider.__module__.startswith(__package__ + ".apps."):
        return []
    found, waiting = [], [Path(sys.modules[provider.__module__].__file__)]
    while waiting:
        path = waiting.pop()
        if path not in found:
            found.append(path)
            names = re.findall(r"^from \.(\w+) import", path.read_text(encoding="utf-8"), re.M)
            waiting += [path.with_name(f"{name}.py") for name in names]
    return sorted(found)


@lru_cache(maxsize=None)
def fingerprint(kind, app_id=None):
    """Atlas' own execution files, plus the shared adapter library for Apple events. For
    ``cli`` routes ``app_id`` is the tool, for
    ``adapter`` routes the adapter."""
    patterns = FILES.get(kind, ("runners.py",))
    if (kind, app_id) == ("adapter", "macos.logic"):
        patterns = ("logic.py",)
    if (kind, app_id) in (("adapter", "macos.logic.live"), ("adapter", "macos.logic.keys")):
        patterns = ("logic_adapter.py", "logic_live.py", "logic_write.py", "logic_tracks.py",
                    "logic_automation.py", "logic_project.py", "logic_routing.py", "logic_effects.py", "logic_timeline.py", "logic_render.py")
    if (kind, app_id) == ("adapter", "macos.logic.keys"):
        patterns = ("logic_keys.py", "logic_key_names.py") + patterns
    if (kind, app_id) == ("adapter", "macos.notes"):
        patterns = ("notes_adapter.py", "script_host.py", "notes_driver.js")
    if (kind, app_id) == ("adapter", "macos.safari"):
        patterns = ("safari_adapter.py", "safari_driver.js")
    if kind == "adapter" and str(app_id).startswith("windows."):
        patterns = ("winapps/__init__.py", "winapps/common.ps1",
                    f"winapps/{app_id.split('.')[1]}.ps1")
    if kind == "adapter" and app_id in ("windows.explorer", "windows.paint"):
        patterns = ("winapps/__init__.py", "winapps/files.py", "winapps/common.ps1",
                    f"winapps/{app_id.split('.')[1]}.ps1")
    if kind == "cli":
        if app_id in ("linux-copy", "linux-cat"):
            patterns += ("tools/linux_files/__init__.py",)
        if app_id == "atlas-liveset":
            patterns += ("tools/liveset/__init__.py", "tools/liveset/live.py")
        if app_id == "atlas-authority":
            patterns += ("tools/authority/__init__.py", "tools/authority/report.py")
        if app_id == "vrc-get":
            patterns += ("tools/alcom/__init__.py",)
        if app_id == "anytrans-wav":
            patterns += ("tools/anytrans/__init__.py",)
        if app_id == "audacity-check":
            patterns += ("tools/audacity/__init__.py", "tools/audacity/check.pl")
        if app_id == "fusion-report":
            patterns += ("tools/fusion/__init__.py", "tools/fusion/report.py")
        if app_id == "automator-filter":
            patterns += ("tools/automator/__init__.py", "tools/automator/filter.js")
        if app_id == "beatunes-report":
            patterns += ("tools/beatunes/__init__.py", "tools/beatunes/report.py",
                         "tools/beatunes/run.pl", "tools/beatunes/WaveInfo.java")
        if app_id == "blender-solid":
            patterns += ("tools/blender/__init__.py", "tools/blender/export.py", "tools/blender/solid.py")
        if app_id == "books-epub":
            patterns += ("tools/books/__init__.py", "tools/books/book.py")
        if app_id == "boop-text":
            patterns += ("tools/boop/__init__.py", "tools/boop/transform.js")
        if app_id == "codex-parameter":
            patterns += ("tools/waves_codex/__init__.py", "tools/waves_codex/parameter.py")
        if app_id == "waves-scale":
            patterns += ("tools/waves/__init__.py", "tools/waves/parameter.py")
        if app_id == "cr8-parameter":
            patterns += ("tools/cr8/__init__.py", "tools/cr8/parameter.py")
        if app_id == "crossover-cab":
            patterns += ("tools/crossover/__init__.py", "tools/crossover/catalog.py")
        if app_id == "cuemix-layout":
            patterns += ("tools/cuemix/__init__.py", "tools/cuemix/layout.py")
        if app_id == "resolve-lut":
            patterns += ("tools/resolve/__init__.py", "tools/resolve/cube.py")
        if app_id == "disk-image-info":
            patterns += ("tools/disk_utility/__init__.py", "tools/disk_utility/info.py")
        if app_id == "djay-mapping":
            patterns += ("tools/djay/__init__.py", "tools/djay/mapping.py")
        if app_id == "element-scale":
            patterns += ("tools/element/__init__.py", "tools/element/parameter.py")
        if app_id == "eos-default":
            patterns += ("tools/eos/__init__.py", "tools/eos/feature.py")
        if app_id == "ezmix-check":
            patterns += ("tools/ezmix/__init__.py", "tools/ezmix/check.py")
        if app_id == "flp-header":
            patterns += ("tools/flstudio/__init__.py", "tools/flstudio/header.py")
        if app_id == "band-info":
            patterns += ("tools/garageband/__init__.py", "tools/garageband/info.py")
        if app_id == "desktop-patch":
            patterns += ("tools/desktop/__init__.py", "tools/desktop/stats.py")
        if app_id == "gtr-scale":
            patterns += ("tools/gtr/__init__.py", "tools/gtr/parameter.py")
        if app_id == "gtrsolo-scale":
            patterns += ("tools/gtrsolo/__init__.py", "tools/gtrsolo/parameter.py")
        if app_id == "ovox-scale":
            patterns += ("tools/ovox/__init__.py", "tools/ovox/parameter.py")
        if app_id == "prssupermodels-scale":
            patterns += ("tools/prssupermodels/__init__.py", "tools/prssupermodels/parameter.py")
        if app_id == "studioverse-scale":
            patterns += ("tools/studioverse/__init__.py", "tools/studioverse/parameter.py")
        if app_id == "rhapsody-scale":
            patterns += ("tools/rhapsody/__init__.py", "tools/rhapsody/parameter.py")
        if app_id == "grapher-form":
            patterns += ("tools/grapher/__init__.py", "tools/grapher/form.py")
        if app_id == "heatup-check":
            patterns += ("tools/heatup/__init__.py", "tools/heatup/check.py")
        if app_id == "guide-time":
            patterns += ("tools/htmlguide/__init__.py", "tools/htmlguide/timeinfo.py")
        if app_id == "videoeraser-info":
            patterns += ("tools/videoeraser/__init__.py", "tools/videoeraser/parameter.py")
        if app_id == "velvet-info":
            patterns += ("tools/velvet/__init__.py", "tools/velvet/parameter.py")
        if app_id == "hybrid-info":
            patterns += ("tools/hybrid/__init__.py", "tools/hybrid/parameter.py")
        if app_id == "hype-index":
            patterns += ("tools/hype/__init__.py", "tools/hype/index.py")
        if app_id == "icontrols-index":
            patterns += ("tools/icontrols/__init__.py", "tools/icontrols/index.py")
        if app_id == "idle-index":
            patterns += ("tools/idle/__init__.py", "tools/idle/index.py")
        if app_id == "imazing-index":
            patterns += ("tools/imazing/__init__.py", "tools/imazing/index.py")
        if app_id == "imovie-index":
            patterns += ("tools/imovie/__init__.py", "tools/imovie/index.py")
        if app_id == "intromate-index":
            patterns += ("tools/intromate/__init__.py", "tools/intromate/index.py")
        if app_id == "iterm-index":
            patterns += ("tools/iterm/__init__.py", "tools/iterm/index.py")
        if app_id == "rx12-index":
            patterns += ("tools/rx12/__init__.py", "tools/rx12/index.py")
        if app_id == "keka-xz":
            patterns += ("tools/keka/__init__.py", "tools/keka/index.py")
        if app_id == "kiesel-graph":
            patterns += ("tools/kiesel/__init__.py", "tools/kiesel/index.py")
        if app_id == "lyricsx-index":
            patterns += ("tools/lyricsx/__init__.py", "tools/lyricsx/index.py")
        if app_id == "mamp-index":
            patterns += ("tools/mamp/__init__.py", "tools/mamp/index.py")
        if app_id == "motiondesigner-index":
            patterns += ("tools/motiondesigner/__init__.py", "tools/motiondesigner/index.py", "tools/intromate/index.py")
        if app_id == "moviemator-index":
            patterns += ("tools/moviemator/__init__.py", "tools/moviemator/index.py")
        if app_id == "mpcbeats-index":
            patterns += ("tools/mpcbeats/__init__.py", "tools/mpcbeats/index.py")
        if app_id == "mpcexpansion-index":
            patterns += ("tools/mpcexpansion/__init__.py", "tools/mpcexpansion/index.py")
        if app_id == "mylio-index":
            patterns += ("tools/mylio/__init__.py", "tools/mylio/index.py")
        if app_id == "notability-index":
            patterns += ("tools/notability/__init__.py", "tools/notability/index.py")
        if app_id == "orbstack-index":
            patterns += ("tools/orbstack/__init__.py", "tools/orbstack/index.py")
        if app_id == "qlmarkdown-render":
            patterns += ("tools/qlmarkdown/__init__.py", "tools/qlmarkdown/index.py")
        if app_id == "shapr3d-index":
            patterns += ("tools/shapr3d/__init__.py", "tools/shapr3d/index.py")
        if app_id == "spkg-index":
            patterns += ("tools/spkg/__init__.py", "tools/spkg/index.py")
        if app_id == "tabify-index":
            patterns += ("tools/tabify/__init__.py", "tools/tabify/index.py")
        if app_id == "timemachine-index":
            patterns += ("tools/timemachine/__init__.py", "tools/timemachine/index.py")
        if app_id == "vlc-index":
            patterns += ("tools/vlc/__init__.py", "tools/vlc/index.py")
        if app_id == "vmware-index":
            patterns += ("tools/vmware/__init__.py", "tools/vmware/index.py")
        if app_id == "unityhub-index":
            patterns += ("tools/unityhub/__init__.py", "tools/unityhub/index.py")
        if app_id == "codecows-find":
            patterns += ("tools/codecows/__init__.py", "tools/codecows/find.py")
        if app_id == "chess-board":
            patterns += ("tools/chess/__init__.py", "tools/chess/board.py")
        if app_id == "ccc-details":
            patterns += ("tools/ccc/__init__.py", "tools/ccc/details.py")
        if app_id == "capcut-crop":
            patterns += ("tools/capcut/__init__.py", "tools/capcut/crop.py")
        if app_id == "boss-wave":
            patterns += ("tools/boss/__init__.py", "tools/boss/prepare.py")
        if app_id == "vscode-search":
            patterns += ("tools/vscode/__init__.py",)
        if app_id == "cursor-search":
            patterns += ("tools/cursor/__init__.py",)
        if app_id == "ide-search":
            patterns += ("tools/ide/__init__.py",)
        if app_id in ("studio-jar", "studio-javap"):
            patterns += ("tools/studio/__init__.py",)
        if app_id == "atlas-a2m":
            patterns += ("tools/audio/__init__.py", "tools/audio/a2m.swift")
        from .tools.inspect import TOOLS as later

        if any(app_id in table for table in later.values()):
            patterns += ("tools/inspect/__init__.py",)
        from .tools.system import TOOLS as system

        if any(app_id in table for table in system.values()):
            patterns += ("tools/system/__init__.py",)
        from .tools.native import FILES as helpers

        if app_id in helpers:
            patterns += ("tools/native/__init__.py", f"tools/native/{helpers[app_id]}")
    files = {p.relative_to(ROOT).as_posix(): digest(p.read_bytes().replace(b"\r\n", b"\n"))
             for pattern in patterns for p in sorted(ROOT.glob(pattern))}
    if kind == "apple_event":
        # One app's translation must not void the evidence for the others.
        files.update({p.relative_to(ROOT).as_posix():
                      digest(p.read_bytes().replace(b"\r\n", b"\n")) for p in app_files(app_id)})
        files["shared"] = jxa.fingerprint()
    return digest(files)
