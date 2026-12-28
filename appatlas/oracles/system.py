"""Expectations for the app companions, judged from the kernel, system files and the bytes."""

import ctypes
import json
import lzma
import os
import platform
import plistlib
import socket
import unicodedata
import zlib
from pathlib import Path

RECEIPTS = (Path("/var/db/receipts"), Path("/Library/Apple/System/Library/Receipts"))


def sysctl(name):
    libc = ctypes.CDLL("/usr/lib/libSystem.dylib")
    size = ctypes.c_size_t(0)
    libc.sysctlbyname(name.encode(), None, ctypes.byref(size), None, 0)
    buffer = ctypes.create_string_buffer(size.value)
    libc.sysctlbyname(name.encode(), buffer, ctypes.byref(size), None, 0)
    return buffer.raw[:size.value]


def number(name):
    return int.from_bytes(sysctl(name), "little")


def profile(path, key):
    return json.loads(path.read_bytes())[key]


def profile_software(path, expect, root):
    [entry] = profile(path, "SPSoftwareDataType")
    release = platform.mac_ver()[0]
    build = sysctl("kern.osversion").rstrip(b"\0").decode()
    return entry["os_version"] == f"macOS {release} ({build})"


def profile_hardware(path, expect, root):
    [entry] = profile(path, "SPHardwareDataType")
    model = sysctl("hw.model").rstrip(b"\0").decode()
    memory = f"{number('hw.memsize') // 2**30} GB"
    return (entry["machine_model"] == model and entry["physical_memory"] == memory
            and entry["number_processors"] == number("hw.physicalcpu"))


def profile_storage(path, expect, root):
    stat = os.statvfs("/")
    return any(v.get("mount_point") == "/" and v.get("size_in_bytes") == stat.f_blocks * stat.f_frsize
               for v in profile(path, "SPStorageDataType"))


def profile_displays(path, expect, root):
    graphics = ctypes.CDLL("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics")
    count = ctypes.c_uint32(0)
    graphics.CGGetOnlineDisplayList(0, None, ctypes.byref(count))
    cards = profile(path, "SPDisplaysDataType")
    return count.value > 0 and sum(len(c.get("spdisplays_ndrvs", [])) for c in cards) == count.value


def profile_network(path, expect, root):
    names = {name for _, name in socket.if_nameindex()}
    found = {v.get("interface") for v in profile(path, "SPNetworkDataType")} - {None, ""}
    return bool(found) and found & names != set()


def profile_installs(path, expect, root):
    with open("/Library/Receipts/InstallHistory.plist", "rb") as handle:
        history = plistlib.load(handle)
    names = [e["_name"] for e in profile(path, "SPInstallHistoryDataType")]
    known = [h.get("displayName") for h in history]
    # The report leaves a few hidden entries out; it must never invent one.
    return (set(names) <= set(known) and known[-1] in names
            and len(history) - 10 <= len(names) <= len(history))


def profile_audio(path, expect, root):
    """As many devices as CoreAudio itself lists."""
    audio = ctypes.CDLL("/System/Library/Frameworks/CoreAudio.framework/CoreAudio")
    address = (ctypes.c_uint32 * 3)(*(int.from_bytes(c, "big") for c in (b"dev#", b"glob")), 0)
    size = ctypes.c_uint32(0)
    audio.AudioObjectGetPropertyDataSize(1, address, 0, None, ctypes.byref(size))
    devices = [d for group in profile(path, "SPAudioDataType") for d in group.get("_items", [])]
    return size.value > 0 and len(devices) == size.value // 4


def receipts():
    found = {}
    for file in (f for folder in RECEIPTS for f in folder.glob("*.plist")):
        with open(file, "rb") as handle:
            entry = plistlib.load(handle)
        found[entry["PackageIdentifier"]] = entry
    return found


def package_list(path, expect, root):
    listed = set(path.read_text().split())
    return bool(listed) and set(receipts()) <= listed


def package_info(path, expect, root):
    told = plistlib.loads(path.read_bytes())
    stored = receipts()[expect["package"]]
    return (told["pkgid"] == expect["package"] and told["pkg-version"] == stored["PackageVersion"]
            and told["install-time"] == int(stored["InstallDate"].timestamp()) + utc_offset(stored))


def utc_offset(stored):
    # plistlib returns UTC as a naive time; timestamp() reads it as local time.
    moment = stored["InstallDate"]
    return int(moment.astimezone().utcoffset().total_seconds())


def line_set(path, expect, root):
    """Exactly these lines, in any order."""
    def plain(lines):  # HFS+ and packages return names decomposed
        return sorted(unicodedata.normalize("NFC", line) for line in lines)

    return plain(path.read_text(encoding="utf-8").splitlines()) == plain(expect["lines"])


def exact_text(path, expect, root):
    return path.read_bytes() == expect["text"].encode()


def process_table(path, expect, root):
    """A `ps` listing that holds launchd and the very process that checks it."""
    pids = {line.split(None, 1)[0] for line in path.read_text(errors="replace").splitlines()[1:]}
    return {"1", str(os.getpid())} <= pids


def vm_statistics(path, expect, root):
    lines = path.read_text().splitlines()
    size = os.sysconf("SC_PAGE_SIZE")
    return (lines[0] == f"Mach Virtual Memory Statistics: (page size of {size} bytes)"
            and any(line.startswith("Pages free:") for line in lines))


def file_size_text(path, expect, root):
    return path.read_text() == str((root / expect["source"]).stat().st_size)


def file_name_text(path, expect, root):
    name = (root / expect["source"]).name
    return unicodedata.normalize("NFC", path.read_text()) == unicodedata.normalize("NFC", name)


def raw_deflate_of(path, expect, root):
    stream = zlib.decompressobj(-15)
    return stream.decompress(path.read_bytes()) == (root / expect["source"]).read_bytes()


def xz_of(path, expect, root):
    return lzma.decompress(path.read_bytes()) == (root / expect["source"]).read_bytes()


def apple_archive_of(path, expect, root):
    """An uncompressed Apple Archive that holds every file of the folder, name and content."""
    data = path.read_bytes()
    source = root / expect["source"]
    files = [p for p in source.rglob("*") if p.is_file()]
    return data[:4] == b"AA01" and bool(files) and all(
        p.name.encode() in data and p.read_bytes() in data for p in files)


def profile_airport(path, expect, root):
    names = {name for _, name in socket.if_nameindex()}
    cards = profile(path, "SPAirPortDataType")
    found = {i["_name"] for c in cards for i in c.get("spairport_airport_interfaces", [])}
    return bool(found) and found <= names


def account_user(path, expect, root):
    import pwd  # POSIX only; the module itself loads on every platform

    return path.read_text() == pwd.getpwuid(expect["uid"]).pw_name + "\n"


def account_group(path, expect, root):
    import grp

    return path.read_text() == grp.getgrgid(expect["gid"]).gr_name + "\n"


def printable_pdf(path, expect, root):
    data = path.read_bytes()
    return data.startswith(b"%PDF-") and data.rstrip().endswith(b"%%EOF") and b"/Page" in data


def simulator_entries(path, expect, root):
    """Every listed entry is a bundle on disk that carries the very identifier reported."""
    entries = json.loads(path.read_bytes())[expect["key"]]
    for entry in entries:
        with open(Path(entry["bundlePath"]) / "Contents" / "Info.plist", "rb") as handle:
            if plistlib.load(handle)["CFBundleIdentifier"] != entry["identifier"]:
                return False
    return bool(entries)


def simulator_devices(path, expect, root):
    """Compare the complete default set with independent CoreSimulator metadata."""
    base = Path.home() / "Library/Developer/CoreSimulator/Devices"
    known = {}
    for folder in base.glob("*/device.plist"):
        if folder.is_symlink() or folder.parent.is_symlink():
            return False
        entry = plistlib.loads(folder.read_bytes())
        if entry.get("isDeleted"):
            continue
        uid = entry["UDID"]
        if uid != folder.parent.name or uid in known:
            return False
        known[uid] = (entry["runtime"], entry["deviceType"], entry["name"],
                      {1: "Shutdown", 3: "Booted"}.get(entry["state"]))
    seen = set()
    for runtime, entries in json.loads(path.read_bytes())["devices"].items():
        for item in entries:
            uid = item["udid"]
            if uid in seen or item["state"] not in ("Shutdown", "Booted"):
                return False
            if known.get(uid) != (runtime, item["deviceTypeIdentifier"], item["name"], item["state"]):
                return False
            seen.add(uid)
    return bool(seen) and seen == known.keys()


def process_path(path, expect, root):
    """The program of this process as the kernel tells it, without asking `ps`."""
    libc = ctypes.CDLL("/usr/lib/libSystem.dylib")
    buffer = ctypes.create_string_buffer(4096)
    length = libc.proc_pidpath(expect["pid"], buffer, len(buffer))
    return length > 0 and path.read_text() == buffer.value.decode() + "\n"


ORACLES = {f.__name__: f for f in (
    profile_software, profile_hardware, profile_storage, profile_displays, profile_network,
    profile_installs, profile_audio, package_list, package_info, line_set, exact_text,
    process_table, vm_statistics, file_size_text, file_name_text, raw_deflate_of, xz_of,
    apple_archive_of, profile_airport, account_user, account_group, printable_pdf,
    simulator_entries, simulator_devices, process_path)}
