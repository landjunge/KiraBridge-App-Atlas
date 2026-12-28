#!/usr/bin/python3 -I
"""Compile our fixed source in a private folder and run with the app JVM and tag reader."""
import subprocess
import sys
import tempfile
from pathlib import Path

APP = Path("/Applications/beaTunes5.app/Contents")
JAVA = APP / "PlugIns/Java/Contents/Home/bin/java"
JAR = APP / "Java/jaudiotagger-2.2.6-SNAPSHOT.jar"
JAVAC = "/Applications/Android Studio.app/Contents/jre/Contents/Home/bin/javac"


def report(source):
    if source.suffix != ".wav" or not source.is_file() or source.stat().st_size > 64 * 1024**2:
        raise ValueError
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(PATH="/usr/bin:/bin", HOME=tmp, TMPDIR=tmp)
        subprocess.run([JAVAC, "-proc:none", "-d", tmp, "-cp", JAR,
                        Path(__file__).resolve().with_name("WaveInfo.java")],
                       cwd=tmp, env=env, check=True, timeout=12, capture_output=True)
        return subprocess.run([JAVA, "-Djava.awt.headless=true", "-cp", f"{JAR}:{tmp}",
                               "WaveInfo", source.resolve()], cwd=tmp, env=env, check=True,
                              timeout=10, capture_output=True).stdout


if __name__ == "__main__":
    try:
        mode, source = sys.argv[1:]
        if mode != "header":
            raise ValueError
        sys.stdout.buffer.write(report(Path(source)))
    except (OSError, ValueError, subprocess.SubprocessError):
        sys.exit("Expected a valid .wav file, beaTunes 5.2.35 and the Android Studio Java compiler")
