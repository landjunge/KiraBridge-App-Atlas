"""Writes the own test book: 5 chapters, 10 pages each, every page with its own marker."""

import sys
import zipfile

TITLE = "Atlas Testbuch"


def build(path):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml",
                   '<?xml version="1.0"?><container version="1.0" '
                   'xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles>'
                   '<rootfile full-path="book.opf" media-type="application/oebps-package+xml"/>'
                   '</rootfiles></container>')
        page = ('<?xml version="1.0" encoding="utf-8"?><html xmlns="http://www.w3.org/1999/xhtml" '
                'xmlns:epub="http://www.idpf.org/2007/ops"><head><title>{t}</title></head>'
                '<body>{b}</body></html>')
        chapters = range(1, 6)
        for c in chapters:
            body = "".join(
                f'<div style="page-break-after: always"><h2>Kapitel {c} Seite {s}</h2>'
                f"<p>ATLASMARKE-K{c}-S{s:02d} Dies ist eine Testseite.</p></div>"
                for s in range(1, 11))
            z.writestr(f"k{c}.xhtml", page.format(t=f"Kapitel {c}", b=body))
        toc = "".join(f'<li><a href="k{c}.xhtml">Atlaskapitel {c}</a></li>' for c in chapters)
        z.writestr("nav.xhtml", page.format(t=TITLE, b=f'<nav epub:type="toc"><ol>{toc}</ol></nav>'))
        items = "".join(f'<item id="k{c}" href="k{c}.xhtml" media-type="application/xhtml+xml"/>'
                        for c in chapters)
        refs = "".join(f'<itemref idref="k{c}"/>' for c in chapters)
        z.writestr("book.opf",
                   '<?xml version="1.0" encoding="utf-8"?><package version="3.0" '
                   'xmlns="http://www.idpf.org/2007/opf" unique-identifier="id"><metadata '
                   'xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="id">'
                   f'urn:atlas:testbook</dc:identifier><dc:title>{TITLE}</dc:title>'
                   '<dc:language>de</dc:language><meta property="dcterms:modified">'
                   '2026-12-25T00:00:00Z</meta></metadata><manifest><item id="nav" '
                   'href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>'
                   f"{items}</manifest><spine>{refs}</spine></package>")


if __name__ == "__main__":
    build(sys.argv[1])
