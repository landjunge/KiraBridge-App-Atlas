#!/usr/bin/python3 -I
"""Read the duration of a local media file using the bundled VLC 3 parser."""
import ctypes as c
import os
import sys
import time
import shutil
import tempfile
from pathlib import Path

BASE = "/Applications/VLC.app/Contents/MacOS"


def duration(source):
    if source.is_symlink() or not source.is_file() or source.stat().st_size > 512 * 1024**2:
        raise ValueError
    with source.open("rb") as stream, tempfile.TemporaryDirectory() as folder:
        head = stream.read(16)
        if not (head.startswith(b"fLaC") or (head[:4] == b"RIFF" and head[8:12] == b"WAVE")
                or head[4:8] == b"ftyp" and head[8:12] in (b"qt  ", b"isom", b"mp42", b"mp41")):
            raise ValueError
        stream.seek(0)
        isolated = Path(folder) / ("input." + ("wav" if head[:4] == b"RIFF" else "flac" if head[:4] == b"fLaC" else "mp4"))
        with isolated.open("xb") as target:
            shutil.copyfileobj(stream, target)
        os.environ["VLC_PLUGIN_PATH"] = BASE + "/plugins"
        c.CDLL(BASE + "/lib/libvlccore.dylib", mode=c.RTLD_GLOBAL)
        lib = c.CDLL(BASE + "/lib/libvlc.5.dylib")
        ptr, integer = c.c_void_p, c.c_int

        def bind(name, result, *args):
            f = getattr(lib, "libvlc_" + name)
            f.argtypes, f.restype = args, result
            return f

        new = bind("new", ptr, integer, c.POINTER(c.c_char_p))
        release = bind("release", None, ptr)
        media = bind("media_new_path", ptr, ptr, c.c_char_p)
        close = bind("media_release", None, ptr)
        parse = bind("media_parse_with_options", integer, ptr, integer, integer)
        status = bind("media_get_parsed_status", integer, ptr)
        read = bind("media_get_duration", c.c_int64, ptr)
        flags = [b"--ignore-config", b"--no-metadata-network-access", b"--no-sub-autodetect-file",
                 b"--no-audio", b"--no-video", b"--no-media-library", b"--quiet"]
        vlc = new(len(flags), (c.c_char_p * len(flags))(*flags))
        if not vlc:
            raise ValueError
        try:
            item = media(vlc, os.fsencode(isolated))
            if not item:
                raise ValueError
            try:
                if parse(item, 0, 4000):
                    raise ValueError
                deadline = time.monotonic() + 5
                while status(item) == 0 and time.monotonic() < deadline:
                    time.sleep(0.01)
                if status(item) != 4:
                    raise ValueError
                value = read(item)
                if value <= 0:
                    raise ValueError
                return value
            finally:
                close(item)
        finally:
            release(vlc)


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "inspect":
            raise ValueError
        print(f"{duration(Path(sys.argv[2]))} ms")
    except (ValueError, OSError, AttributeError):
        sys.exit("VLC could not confirm the duration of this local WAV, FLAC, MP4 or MOV")
