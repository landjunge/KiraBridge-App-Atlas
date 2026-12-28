#!/usr/bin/python3 -I
"""Check or convert ordinary PCM WAV files without contacting an instrument."""
import subprocess
import sys
import tempfile
import wave
from pathlib import Path


def header(path):
    if path.suffix.lower() != ".wav" or path.stat().st_size > 32 * 1024**2:
        raise ValueError
    with wave.open(str(path), "rb") as f:
        rate, frames = f.getframerate(), f.getnframes()
        channels, bits = f.getnchannels(), 8 * f.getsampwidth()
        if not (1 <= channels <= 2 and bits in (16, 24) and 8000 <= rate <= 192000):
            raise ValueError
        if frames * channels * (bits // 8) != len(f.readframes(frames)):
            raise ValueError
        return rate, frames, channels, bits


def prepare(mode, path):
    rate, frames, channels, bits = header(path)
    if mode == "check":
        status = "rate" if rate != 44100 else "short" if frames < 2205 else "ready"
        return f"RC={status} Rate={rate} Frames={frames} Channels={channels} Bits={bits}\n".encode()
    if mode != "convert" or frames * 20 < rate or frames * 44100 > rate * 8000000:
        raise ValueError
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "Loop.wav"
        subprocess.run(["/usr/bin/afconvert", path, target, "-f", "WAVE", "-d", "LEI16@44100"],
                       timeout=12, check=True, capture_output=True)
        hz, count, ch, depth = header(target)
        if (hz, ch, depth) != (44100, channels, 16) or count < 2205 or abs(count-frames*hz/rate) > 1:
            raise ValueError
        return target.read_bytes()


if __name__ == "__main__":
    try:
        mode, source = sys.argv[1:]
        sys.stdout.buffer.write(prepare(mode, Path(source)))
    except (OSError, EOFError, ValueError, wave.Error, subprocess.SubprocessError):
        sys.exit("Expected a complete mono or stereo 16/24-bit PCM WAV within the RC adapter limits")
