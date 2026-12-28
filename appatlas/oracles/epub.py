"""Check the package, reading order, navigation and visible paragraphs independently."""
import xml.etree.ElementTree as ET
import zipfile


def book(path, expect, root):
    try:
        with zipfile.ZipFile(path) as z:
            first = z.infolist()[0]
            if first.filename != "mimetype" or first.compress_type or first.extra:
                return False
            if z.read(first) != b"application/epub+zip" or z.testzip() is not None:
                return False
            container = ET.fromstring(z.read("META-INF/container.xml"))
            package = ET.fromstring(z.read(container.find(".//{*}rootfile").attrib["full-path"]))
            files = {i.attrib["id"]: i.attrib["href"] for i in package.findall(".//{*}item")}
            chapter = files[package.find(".//{*}itemref").attrib["idref"]]
            nav = ET.fromstring(z.read(files["toc"]))
            content = ET.fromstring(z.read(chapter))
            return (package.findtext(".//{*}title") == expect["title"] == content.findtext(".//{*}h1")
                    and nav.find(".//{*}a").attrib["href"] == chapter
                    and nav.findtext(".//{*}a") == expect["title"]
                    and [p.text for p in content.findall(".//{*}p")] == expect["paragraphs"])
    except (OSError, KeyError, AttributeError, IndexError, ET.ParseError, zipfile.BadZipFile):
        return False


ORACLES = {"epub_book": book}
