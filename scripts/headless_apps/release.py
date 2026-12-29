"""Stamps each app's installed version into its card and releases it with five runs.

    python3 scripts/headless_apps/release.py [--dist dist] [folder ...]      # from the repo root
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, ".")
from appatlas import release

SYSTEM, TOOLS = "/System/Applications", "/System/Applications/Utilities"
CORE = "/System/Library/CoreServices"
APPS = {
    "xcformat": "/Applications/XCFormat.app",
    "vmware": "/Applications/VMware Fusion.app",
    "vlc": "/Applications/VLC.app",
    "vscode": "/Applications/Visual Studio Code.app",
    "videoeraser": "/Applications/VideoEraser.app",
    "velvet": "/Applications/Velvet.app",
    "unosynth": "/Applications/UNO Synth Pro Editor.app",
    "unityhub": "/Applications/Unity Hub.app",
    "unity": "/Applications/Unity/Hub/Editor/6000.6.0f1/Unity.app",
    "ulysses": "/Applications/UlyssesMac.app",
    "turtlebeach": "/Applications/Turtle Beach.app",
    "timemachine": "/System/Applications/Time Machine.app",
    "tabify": "/Applications/TabifyIndents.app",
    "playgrounds": "/Applications/Swift Playground.app",
    "spkg": "/Applications/Suspicious Package.app",
    "studioverse": "/Applications/Waves/Applications V15/StudioVerse Instruments.app",
    "studioone": "/Applications/Studio One 7.app",
    "stickies": f"{SYSTEM}/Stickies.app",
    "shapr3d": "/Applications/Shapr3D.app",
    "rodecentral": "/Applications/RODE Central.app",
    "qlmarkdown": "/Applications/QLMarkdown.app",
    "prsdallas": "/Applications/Waves/Applications V15/PRS Dallas.app",
    "prsv9": "/Applications/Waves/Applications V15/PRS V9.app",
    "prsarchon": "/Applications/Waves/Applications V15/PRS Archon.app",
    "ovox": "/Applications/Waves/Applications V15/OVox.app",
    "orbstack": "/Applications/OrbStack.app",
    "notability": "/Applications/Notability.app",
    "mylio": "/Applications/Mylio.app",
    "mpcexpansion": "/Applications/Utilities/MPC Expansion Builder.app",
    "mpcbeats": "/Applications/MPC Beats.app",
    "moviemator": "/Applications/MovieMator Video Editor.app",
    "motiondesigner": "/Applications/Motion Designer.app",
    "mamp": "/Applications/MAMP/MAMP.app",
    "lyricsx": "/Applications/LyricsX.app",
    "kiesel": "/Applications/KieselWesen.app",
    "keka": "/Applications/Keka.app",
    "rx12": "/Applications/iZotope RX 12 Audio Editor.app",
    "iterm": "/Applications/iTerm.app",
    "intromate": "/Applications/IntroMate.app",
    "imovie": "/Applications/iMovie.app",
    "imazing": "/Applications/iMazing.app",
    "idle": "/Applications/Python 3.8/IDLE.app",
    "icontrols": "/Applications/iControls Pro Mapper.app",
    "hype": "/Applications/Hype4.app",
    "hybrid": "/Applications/Hybrid.app",
    "htmlguide": "/Applications/HTML5 and CSS QuickLook Guide.app",
    "heatup": "/Applications/Heat Up 3.app",
    "gtrsolo": "/Applications/Waves/Applications V15/GTRSolo 3.5.app",
    "gtr": "/Applications/Waves/Applications V15/GTR 3.5.app",
    "grapher": "/System/Applications/Utilities/Grapher.app",
    "rhapsody": "/Applications/Waves/Applications V15/Grand Rhapsody.app",
    "desktop": "/Applications/GitHub Desktop.app",
    "garageband": "/Applications/GarageBand.app",
    "flow-motion": "/Applications/Waves/Applications V15/Flow Motion.app",
    "flstudio": "/Applications/FL Studio 20.app",
    "ezmix": "/Applications/Toontrack/EZmix.app",
    "eos": "/Applications/Eos Family Welcome Screen.app",
    "element": "/Applications/Waves/Applications V15/Element.app",
    "electric88": "/Applications/Waves/Applications V15/Electric88.app",
    "electric200": "/Applications/Waves/Applications V15/Electric200.app",
    "electric-grand": "/Applications/Waves/Applications V15/Electric Grand 80.app",
    "djay": "/Applications/djay Pro.app",
    "disk-utility": f"{TOOLS}/Disk Utility.app",
    "resolve": "/Applications/DaVinci Resolve.app",
    "cursor": "/Applications/Cursor.app",
    "cuemix": "/Applications/CueMix FX.app",
    "crossover": str(Path.home() / "Applications/CrossOver.app"),
    "cr8": "/Applications/Waves/Applications V15/CR8 Sampler.app",
    "waves-codex": "/Applications/Waves/Applications V15/CODEX.app",
    "codecows": "/Applications/CodeCows.app",
    "chess": f"{SYSTEM}/Chess.app",
    "ccc": "/Applications/Carbon Copy Cloner.app",
    "capcut": "/Applications/CapCut.app",
    "boss": "/Applications/BOSS/RC/BOSS TONE STUDIO for RC.app",
    "boop": "/Applications/Boop.app",
    "books": f"{SYSTEM}/Books.app",
    "blender": "/Applications/Blender.app",
    "beatunes": "/Applications/beaTunes5.app",
    "automator": f"{SYSTEM}/Automator.app",
    "fusion": None,
    "audacity": "/Applications/Audacity 4.app",
    "anytrans": "/Applications/AnyTrans.app",
    "ide-search": "/Applications/Antigravity IDE.app",
    "android-studio": "/Applications/Android Studio.app",
    "alcom": "/Applications/ALCOM.app",
    "authority": "/Applications/Agent Authority.app",
    "live-set": "/Applications/Ableton Live 12 Suite.app",
    "a2m": "/Applications/A2M Audio to MIDI.app",
    "system-information": f"{TOOLS}/System Information.app",
    "audio-midi-setup": f"{TOOLS}/Audio MIDI Setup.app",
    "wireless-diagnostics": f"{CORE}/Applications/Wireless Diagnostics.app",
    "installer": f"{CORE}/Installer.app",
    "archive-utility": f"{CORE}/Applications/Archive Utility.app",
    "activity-monitor": f"{TOOLS}/Activity Monitor.app",
    "spotlight": f"{CORE}/Spotlight.app",
    "directory-utility": f"{CORE}/Applications/Directory Utility.app",
    "print-center": f"{TOOLS}/Print Center.app",
    "simulator": "/Applications/Xcode.app/Contents/Developer/Applications/Simulator.app",
    "preview": f"{SYSTEM}/Preview.app",
    "dictionary": f"{SYSTEM}/Dictionary.app",
    "font-book": f"{SYSTEM}/Font Book.app",
    "colorsync-utility": f"{TOOLS}/ColorSync Utility.app",
    "certificate-assistant": f"{CORE}/Certificate Assistant.app",
}


def read(app, key):
    if key == "CFBundleShortVersionString" and app == APPS["flstudio"]:
        import plistlib
        info = plistlib.loads((Path(app) / "Contents/Info.plist").read_bytes())
        if info.get("CFBundleIdentifier") != "com.image-line.flstudio":
            raise ValueError("Unexpected FL Studio installation")
        return info.get(key, info["CFBundleVersion"])
    return subprocess.run(["/usr/bin/plutil", "-extract", key, "raw", "-o", "-",
                           f"{app}/Contents/Info.plist"],
                          capture_output=True, text=True, check=True).stdout.strip()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dist", default="dist")
    parser.add_argument("folders", nargs="*", default=list(APPS))
    args = parser.parse_args()
    complete = True
    for folder in args.folders:
        app = APPS[folder]
        if folder == "fusion":
            base = Path.home() / "Library/Application Support/Autodesk/webdeploy/production"
            app, = base.glob("*/Autodesk Fusion 360.app")
            if read(app, "CFBundleIdentifier") != "com.autodesk.fusion360":
                raise ValueError("Unexpected Fusion installation")
        version, build = read(app, "CFBundleShortVersionString"), read(app, "CFBundleVersion")
        if folder in ("xcformat", "unosynth", "unity", "ulysses", "turtlebeach", "rodecentral", "stickies", "studioone", "playgrounds"):
            # This route runs only system tools. KiraBridge ranks it against macOS.
            card_id = {"xcformat": "com.sugarmo.XCFormat",
                       "unosynth": "com.ikmultimedia.UNOSynthProEditor",
                       "unity": "com.unity3d.UnityEditor5.x",
                       "ulysses": "com.ulyssesapp.mac", "turtlebeach": "com.turtlebeach.efahformac",
                       "playgrounds": "com.apple.PlaygroundsMac",
                       "studioone": "com.presonus.studioone2",
                       "stickies": "com.apple.Stickies", "rodecentral": "com.rode.rodecentral"}
            if read(app, "CFBundleIdentifier") != card_id[folder]:
                raise ValueError("Unexpected system tool target")
            version, build = (subprocess.check_output(["/usr/bin/sw_vers", flag],
                                                      text=True).strip()
                              for flag in ("-productVersion", "-buildVersion"))
        path = Path("cards/macos") / folder / "card.json"
        card = json.loads(path.read_text(encoding="utf-8"))
        card["compat"]["builds"] = [{"version": version, "build": build}]
        path.write_text(json.dumps(card, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        report = release.release(path.parent, args.dist, version, build, runs=6 if folder in ("authority", "cuemix") else 5)
        complete &= not report["failed"]
        print(json.dumps(report, ensure_ascii=False), flush=True)
    return 0 if complete else 1


if __name__ == "__main__":
    sys.exit(main())
