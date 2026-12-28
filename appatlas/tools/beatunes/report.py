#!/usr/bin/python3 -I
"""Compile our fixed source in a private folder and run with the app JVM and tag reader."""
import hashlib
import os
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

APP = Path("/Applications/beaTunes5.app/Contents")
JAVA = APP / "PlugIns/Java/Contents/Home/bin/java"
JAR = APP / "Java/jaudiotagger-2.2.6-SNAPSHOT.jar"
JAVAC = "/Applications/Android Studio.app/Contents/jre/Contents/Home/bin/javac"


CLASS_SHA = "919d05902537b64f3a948555b1848cf92dcf40e7fdc5ff4ee52041292197ea49"


def reuse(cache, target):
    """Copy only bounded, verified bytes into a fresh private classpath."""
    try:
        fd = os.open(cache, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid():
                return False
            data = stream.read(65537)
    except OSError:
        return False
    if hashlib.sha256(data).hexdigest() != CLASS_SHA:
        return False
    target.write_bytes(data)
    return True


def compile_reader(tmp, env):
    cache = Path(tempfile.gettempdir()) / ("atlas-beatunes-" + CLASS_SHA)
    target = Path(tmp) / "WaveInfo.class"
    if reuse(cache, target):
        return
    subprocess.run([JAVAC, "-proc:none", "-d", tmp, "-cp", JAR,
                    Path(__file__).resolve().with_name("WaveInfo.java")],
                   cwd=tmp, env=env, check=True, timeout=12, capture_output=True)
    data = target.read_bytes()
    if hashlib.sha256(data).hexdigest() == CLASS_SHA:
        try:
            with os.fdopen(os.open(cache, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as out:
                out.write(data)
        except OSError:
            pass  # A non-writable or occupied cache never prevents the local run.


def report(source):
    if source.suffix != ".wav" or not source.is_file() or source.stat().st_size > 64 * 1024**2:
        raise ValueError
    with tempfile.TemporaryDirectory() as tmp:
        env = {"PATH": "/usr/bin:/bin", "HOME": tmp, "TMPDIR": tmp}
        compile_reader(tmp, env)
        return subprocess.run([JAVA, "-XX:TieredStopAtLevel=1", "-Djava.awt.headless=true", "-cp", f"{JAR}:{tmp}",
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
