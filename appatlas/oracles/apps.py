"""Expectations for the framework helpers, read from the produced and the system's own files.

None of these use PDFKit, AppKit or Dictionary Services.
"""

import html
import re
import struct
import zlib
from functools import lru_cache
from pathlib import Path

DICTIONARIES = "com_apple_MobileAsset_DictionaryServices_dictionaryOSX"


def pdf_objects(data):
    return {int(n): body for n, body in re.findall(rb"(\d+) 0 obj(.*?)endobj", data, re.S)}


def page_order(objects, number):
    body = objects[number]
    kids = re.search(rb"/Kids\s*\[(.*?)\]", body, re.S)
    if not kids:
        return [number]
    return [p for k in re.findall(rb"(\d+) 0 R", kids[1]) for p in page_order(objects, int(k))]


def pdf_text(objects, body):
    refs = re.search(rb"/Contents\s*(\[.*?\]|\d+ 0 R)", body, re.S)
    words = []
    for ref in re.findall(rb"(\d+) 0 R", refs[1]) if refs else []:
        stream = objects[int(ref)].split(b"stream", 1)[1].lstrip(b"\r\n").rsplit(b"endstream", 1)[0]
        try:
            stream = zlib.decompressobj().decompress(stream)
        except zlib.error:
            pass
        for shown in re.findall(rb"(\[.*?\]\s*TJ|\(.*?\)\s*Tj)", stream, re.S):
            words.append(b"".join(re.findall(rb"\((.*?)\)", shown)).decode("latin-1"))
    return " ".join(words)


def pdf_pages(path, expect, root):
    """Exactly these pages in this order, each given as [text, rotation]."""
    data = path.read_bytes()
    objects = pdf_objects(data)
    catalog = next(b for b in objects.values() if re.search(rb"/Type\s*/Catalog", b))
    top = int(re.search(rb"/Pages (\d+) 0 R", catalog)[1])
    found = []
    for number in page_order(objects, top):
        turned = re.search(rb"/Rotate (\d+)", objects[number])
        found.append([pdf_text(objects, objects[number]), int(turned[1]) % 360 if turned else 0])
    return data.startswith(b"%PDF-") and found == expect["pages"]


def png_picture(path, expect, root):
    """A PNG of this size that is neither blank nor filled: dark ink on a mostly light page."""
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return False
    width, height, depth, colour = struct.unpack(">IIBB", data[16:26])
    if (width, height, depth, colour) != (expect["width"], expect["height"], 8, 6):
        return False
    packed, at = b"", 8
    while at < len(data):
        size = struct.unpack(">I", data[at:at + 4])[0]
        if data[at + 4:at + 8] == b"IDAT":
            packed += data[at + 8:at + 8 + size]
        at += 12 + size
    raw, stride, previous, dark = zlib.decompress(packed), width * 4, bytearray(width * 4), 0
    for row in range(height):
        kind = raw[row * (stride + 1)]
        line = bytearray(raw[row * (stride + 1) + 1:(row + 1) * (stride + 1)])
        for i in range(stride):
            left = line[i - 4] if i >= 4 else 0
            up, corner = previous[i], previous[i - 4] if i >= 4 else 0
            if kind == 4:
                guess = left + up - corner
                add = min((left, up, corner), key=lambda v: abs(guess - v))
            else:
                add = (0, left, up, (left + up) // 2)[kind]
            line[i] = (line[i] + add) & 255
        dark += sum(line[i] < 128 for i in range(0, stride, 4))
        previous = line
    return 0 < dark < width * height // 4


def font_names(file):
    """{name id: set of values} for every face in a sfnt or collection file."""
    data = Path(file).read_bytes()
    starts = [0]
    if data[:4] == b"ttcf":
        count = struct.unpack(">I", data[8:12])[0]
        starts = struct.unpack(f">{count}I", data[12:12 + 4 * count])
    faces = []
    for start in starts:
        tables = struct.unpack(">H", data[start + 4:start + 6])[0]
        records = [struct.unpack(">4sIII", data[start + 12 + 16 * i:start + 28 + 16 * i])
                   for i in range(tables)]
        offset = next(r[2] for r in records if r[0] == b"name")
        _, count, strings = struct.unpack(">HHH", data[offset:offset + 6])
        names = {}
        for i in range(count):
            platform, _, _, number, length, at = struct.unpack(
                ">6H", data[offset + 6 + 12 * i:offset + 18 + 12 * i])
            raw = data[offset + strings + at:offset + strings + at + length]
            codec = "mac_roman" if platform == 1 else "utf-16-be"
            names.setdefault(number, set()).add(raw.decode(codec, "replace"))
        faces.append(names)
    return faces


def font_path(path, expect, root):
    told = path.read_text(encoding="utf-8").rstrip("\n")
    return told == expect["path"] and any(expect["face"] in f.get(6, ()) for f in font_names(told))


def font_family(path, expect, root):
    told = path.read_text(encoding="utf-8").rstrip("\n")
    faces = [f for f in font_names(expect["path"]) if expect["face"] in f.get(6, ())]
    return told == expect["family"] and any(told in f.get(1, set()) | f.get(16, set())
                                            for f in faces)


def font_faces(path, expect, root):
    """Every listed face is in the family's file, and the expected ones are listed."""
    told = path.read_text(encoding="utf-8").split()
    known = {n for f in font_names(expect["path"]) for n in f.get(6, ())}
    return set(expect["faces"]) <= set(told) <= known


def font_families(path, expect, root):
    told = path.read_text(encoding="utf-8").splitlines()
    return len(told) == len(set(told)) and set(expect["families"]) <= set(told)


@lru_cache(maxsize=1)
def german_entries():
    """{title: plain words} of the installed German dictionary, read from its data file."""
    [body] = Path("/System/Library/AssetsV2", DICTIONARIES).glob(
        "*/AssetData/Duden Dictionary Data Set I.dictionary/Contents/Resources/Body.data")
    data, found = body.read_bytes(), {}
    view = memoryview(data)
    for match in re.finditer(rb"\x78\xda", data):
        try:
            block = zlib.decompressobj().decompress(view[match.start():])
        except zlib.error:
            continue
        for title, entry in re.findall(rb'<d:entry [^>]*?d:title="([^"]+)"(.*?)</d:entry>',
                                       block, re.S):
            text = html.unescape(re.sub(r"<[^>]+>", " ", entry.decode("utf-8", "replace")))
            found.setdefault(html.unescape(title.decode()), set()).update(re.findall(r"\w+", text))
    return found


def definition_of(path, expect, root):
    """The answer is about this headword and uses the words of its entry in the data file."""
    told = path.read_text(encoding="utf-8")
    words = [w for w in re.findall(r"\w+", told) if len(w) > 3][:40]
    entry = german_entries().get(expect["word"], set())
    return (told.startswith(expect["word"]) and len(words) >= 5
            and sum(w in entry for w in words) >= 0.9 * len(words))


def certificate_subject(path, expect, root):
    name = expect["subject"]
    return (path.read_text(encoding="utf-8") == name + "\n"
            and name.encode() in (root / expect["source"]).read_bytes())


def profile_fact(path, expect, root):
    """The answer against the profile's own header and description tag."""
    data = (root / expect["source"]).read_bytes()
    space = data[16:20].decode().strip()
    if expect["fact"] == "model":
        wanted = space
    elif expect["fact"] == "components":
        wanted = str({"GRAY": 1, "RGB": 3, "CMYK": 4, "Lab": 3}[space])
    else:
        tags = struct.unpack(">I", data[128:132])[0]
        entries = [struct.unpack(">4sII", data[132 + 12 * i:144 + 12 * i]) for i in range(tags)]
        at = next(e[1] for e in entries if e[0] == b"desc")
        length = struct.unpack(">I", data[at + 8:at + 12])[0]
        wanted = data[at + 12:at + 12 + length - 1].decode("ascii")
    return path.read_text(encoding="utf-8") == wanted + "\n"


ORACLES = {f.__name__: f for f in (
    pdf_pages, png_picture, font_path, font_family, font_faces, font_families, definition_of,
    certificate_subject, profile_fact)}
