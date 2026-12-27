"""Tiny PNG/BMP writer and reader for the Paint checks, independent of the guest."""

import struct
import zlib


def png(rows):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    head = struct.pack(">IIBBBBB", len(rows[0]), len(rows), 8, 2, 0, 0, 0)
    body = b"".join(b"\0" + bytes(v for pixel in row for v in pixel) for row in rows)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(body)) + chunk(b"IEND", b"")


def bmp(rows):
    width, height = len(rows[0]), len(rows)
    pad = b"\0" * (-width * 3 % 4)
    body = b"".join(bytes(v for p in row for v in p[::-1]) + pad for row in reversed(rows))
    return (b"BM" + struct.pack("<IHHI", 54 + len(body), 0, 0, 54)
            + struct.pack("<IiiHHIIiiII", 40, width, height, 1, 24, 0, len(body), 2835, 2835, 0, 0) + body)


def read(data):
    """Rows of (r, g, b). PNG: 8 bit RGB or RGBA, not interlaced. BMP: 24 or 32 bit."""
    if data[:2] == b"BM":
        offset = struct.unpack_from("<I", data, 10)[0]
        width, height = struct.unpack_from("<ii", data, 18)
        depth = struct.unpack_from("<H", data, 28)[0] // 8
        stride = (width * depth + 3) & ~3
        lines = [data[offset + y * stride:offset + y * stride + width * depth] for y in range(abs(height))]
        rows = [[tuple(line[x * depth:x * depth + 3][::-1]) for x in range(width)] for line in lines]
        return rows[::-1] if height > 0 else rows
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a png"
    at, packed = 8, b""
    while at < len(data):
        size, kind = struct.unpack_from(">I4s", data, at)
        body = data[at + 8:at + 8 + size]
        if kind == b"IHDR":
            width, height, bits, color, _, _, lace = struct.unpack(">IIBBBBB", body)
            assert bits == 8 and color in (2, 6) and not lace, "unsupported png"
            step = 3 if color == 2 else 4
        elif kind == b"IDAT":
            packed += body
        at += size + 12
    raw, prior, rows = zlib.decompress(packed), bytearray(width * step), []
    for y in range(height):
        start = y * (width * step + 1)
        mode, line = raw[start], bytearray(raw[start + 1:start + 1 + width * step])
        for i in range(len(line)):
            a = line[i - step] if i >= step else 0
            b, c = prior[i], prior[i - step] if i >= step else 0
            p = a + b - c
            paeth = min((abs(p - a), 0, a), (abs(p - b), 1, b), (abs(p - c), 2, c))[2]
            line[i] = (line[i] + (0, a, b, (a + b) // 2, paeth)[mode]) & 255
        prior = line
        rows.append([tuple(line[x * step:x * step + 3]) for x in range(width)])
    return rows


def jpeg_size(data):
    assert data[:2] == b"\xff\xd8", "not a jpeg"
    at = 2
    while at < len(data):
        marker, size = data[at + 1], struct.unpack_from(">H", data, at + 2)[0]
        if marker in (0xC0, 0xC1, 0xC2):
            height, width = struct.unpack_from(">HH", data, at + 5)
            return width, height
        at += size + 2
    raise ValueError("no frame header")
