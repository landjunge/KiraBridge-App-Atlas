#!/usr/bin/python3 -I
"""Build a one-chapter EPUB from plain text. No external resources or scripts."""
import datetime
import io
import sys
import uuid
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape


def create(path, title):
    if (path.stat().st_size > 1048576 or not title.strip() or len(title) > 200
            or any(ord(c) < 32 for c in title)):
        raise ValueError
    text = path.read_text(encoding="utf-8-sig")
    if (not text.strip() or any(ord(c) < 32 and c not in "\t\n\r" for c in text)
            or any(c in text or c in title for c in ("\ufffe", "\uffff"))):
        raise ValueError
    lines = "".join("<p>" + escape(s) + "</p>" for s in text.splitlines() if s.strip())
    title = escape(title)
    modified = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    result = io.BytesIO()
    with zipfile.ZipFile(result, "w") as archive:
        archive.writestr("mimetype", "application/epub+zip")
        archive.writestr("META-INF/container.xml", """<container version="1.0"
 xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles>
 <rootfile full-path="book.opf" media-type="application/oebps-package+xml"/>
 </rootfiles></container>""")
        archive.writestr("book.opf", f"""<package xmlns="http://www.idpf.org/2007/opf"
 version="3.0" unique-identifier="uid"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
 <dc:identifier id="uid">urn:uuid:{uuid.uuid4()}</dc:identifier>
 <dc:title>{title}</dc:title><dc:language>de</dc:language>
 <meta property="dcterms:modified">{modified}</meta></metadata>
 <manifest><item id="toc" properties="nav" href="nav.xhtml" media-type="application/xhtml+xml"/>
 <item id="content" href="text.xhtml" media-type="application/xhtml+xml"/></manifest>
 <spine><itemref idref="content"/></spine></package>""")
        header = f"""<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="de"
 xmlns:epub="http://www.idpf.org/2007/ops"><head><title>{title}</title></head><body>"""
        archive.writestr("nav.xhtml", header + '<nav epub:type="toc"><ol><li>'
                         f'<a href="text.xhtml">{title}</a></li></ol></nav></body></html>')
        archive.writestr("text.xhtml", header + f"<h1>{title}</h1>{lines}</body></html>")
    return result.getvalue()


if __name__ == "__main__":
    try:
        mode, source, title = sys.argv[1:]
        if mode != "create":
            raise ValueError
        sys.stdout.buffer.write(create(Path(source), title))
    except (OSError, ValueError):
        sys.exit("Expected nonempty German UTF-8 text up to 1 MiB and a short title")
