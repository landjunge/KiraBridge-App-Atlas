#!/usr/bin/python3 -I
"""Convert basic Markdown to an inert HTML fragment with the bundled CLI."""
import hashlib
import re
import subprocess
import sys
import tempfile
from pathlib import Path

CLI = Path("/Applications/QLMarkdown.app/Contents/Resources/qlmarkdown_cli")
DIGEST = "ab685031da6e481fdda27ec9b0a9cdef50095779c6a008638df3e0946d3f6557"


def render(source):
    with source.open("rb") as stream:
        raw = stream.read(262145)
    text = raw.decode("utf-8-sig")
    if len(raw) > 262144 or not text.strip() or any(c in text for c in ("\0", "<", "[")):
        raise ValueError
    if hashlib.sha256(CLI.read_bytes()).hexdigest() != DIGEST:
        raise ValueError
    with tempfile.TemporaryDirectory() as temp:
        file = Path(temp) / "note.md"
        file.write_text(text, encoding="utf-8")
        args = [str(CLI), "--raw-html", "off", "--inline-images", "off", "--autolink", "off",
                "--emoji", "off", "--github-mentions", "off", "--syntax-highlight", "off",
                "--heads-anchor", "off", "--yaml", "off", "--tag-filter", "on", str(file)]
        result = subprocess.run(args, cwd=temp, check=True, timeout=6, capture_output=True,
                                stdin=subprocess.DEVNULL, env={"HOME": temp, "PATH": "/usr/bin:/bin"})
    _, start, rest = result.stdout.decode().partition("<article class='markdown-body'>")
    body, end, _ = rest.partition("<div style='font-size: 72%;")
    body = body.strip()
    tags = r"</?(?:h[1-6]|p|strong|em|ul|ol|li|blockquote|pre|code|table|thead|tbody|tr|th|td|del)>|<(?:hr|br) ?/?>"
    if not start or not end or not body or "<" in re.sub(tags, "", body):
        raise ValueError
    return body + "\n<!-- Generated with QLMarkdown by SBAREX -->"


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "render":
            raise ValueError
        print(render(Path(sys.argv[2])))
    except (ValueError, OSError, subprocess.SubprocessError):
        sys.exit("expected basic UTF-8 Markdown up to 256 KiB without raw HTML or links")
