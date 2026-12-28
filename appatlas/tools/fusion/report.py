#!/usr/bin/python3 -I
"""Count paired Fusion design streams without extracting assets or disclosing member names."""
import sys
import zipfile
from pathlib import Path


def report(path):
    if path.suffix.lower() != ".f3d" or path.stat().st_size > 64 * 1024**2:
        raise ValueError
    with zipfile.ZipFile(path) as archive:
        members = archive.infolist()
        names = {m.filename for m in members}
        if len(names) != len(members) or len(names) > 10000:
            raise ValueError
        manifest = archive.getinfo("Manifest.dat")
        if manifest.file_size > 65536 or manifest.compress_type not in (0, 8):
            raise ValueError
        if b"FusionDocType" not in archive.read(manifest):
            raise ValueError
        bulk = {n.rsplit("/", 1)[0] for n in names if n.endswith("/BulkStream.dat")}
        meta = {n.rsplit("/", 1)[0] for n in names if n.endswith("/MetaStream.dat")}
        if not bulk or bulk != meta:
            raise ValueError
        previews = sum("/Previews/" in n and n.endswith(".png") for n in names)
        return f"Design stream pairs={len(bulk)} PNG previews={previews}"


if __name__ == "__main__":
    try:
        mode, source = sys.argv[1:]
        if mode != "summary":
            raise ValueError
        print(report(Path(source)))
    except (OSError, KeyError, ValueError, RuntimeError, zipfile.BadZipFile):
        sys.exit("Expected a supported local Fusion F3D archive with matching streams")
