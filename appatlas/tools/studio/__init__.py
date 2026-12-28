"""Read compiled artifacts with the Android Studio 2020.3 bundled JDK."""

from ...flags import FLAGS, STRICT

BIN = "/Applications/Android Studio.app/Contents/jre/Contents/Home/bin/"
TOOLS = {"macos": {"studio-jar": BIN + "jar", "studio-javap": BIN + "javap"}}
FLAGS.update({"studio-jar": set(), "studio-javap": {"-public"}})
STRICT.update(TOOLS["macos"])
