"""A virtual Mackie Control over CoreMIDI for one probe run. Transport and record are refused.

usage: mcu_probe.py <folder>   (reads <folder>/cmd-*.json, writes state.json, events.jsonl)
"""

import ctypes
import json
import sys
import time
from ctypes import POINTER, byref, c_char_p, c_int, c_long, c_size_t, c_uint32, c_uint64, c_void_p
from pathlib import Path

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
cm = ctypes.CDLL("/System/Library/Frameworks/CoreMIDI.framework/CoreMIDI")
cf = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
cf.CFStringCreateWithCString.restype = c_void_p
cf.CFStringCreateWithCString.argtypes = [c_void_p, c_char_p, c_uint32]
READ = ctypes.CFUNCTYPE(None, c_void_p, c_void_p, c_void_p)
cm.MIDIClientCreate.argtypes = [c_void_p, c_void_p, c_void_p, POINTER(c_uint32)]
cm.MIDISourceCreate.argtypes = [c_uint32, c_void_p, POINTER(c_uint32)]
cm.MIDIDestinationCreate.argtypes = [c_uint32, c_void_p, READ, c_void_p, POINTER(c_uint32)]
cm.MIDIPacketListInit.restype = c_void_p
cm.MIDIPacketListInit.argtypes = [c_void_p]
cm.MIDIPacketListAdd.restype = c_void_p
cm.MIDIPacketListAdd.argtypes = [c_void_p, c_size_t, c_void_p, c_uint64, c_size_t, c_char_p]
cm.MIDIReceived.argtypes = [c_uint32, c_void_p]
cm.MIDIEndpointDispose.argtypes = [c_uint32]

lcd = [" "] * 112
faders, leds, rings = {}, {}, {}
counts = {"messages": 0}
stream = bytearray()
events = open(OUT / "events.jsonl", "a", buffering=1)


def name(text):
    return cf.CFStringCreateWithCString(None, text.encode(), 0x08000100)


def send(data):
    buffer = ctypes.create_string_buffer(1024)
    packet = cm.MIDIPacketListInit(buffer)
    cm.MIDIPacketListAdd(buffer, 1024, packet, 0, len(data), bytes(data))
    cm.MIDIReceived(source, buffer)


def handle(message):
    counts["messages"] += 1
    status = message[0]
    events.write(json.dumps({"t": time.monotonic(), "m": message.hex()}) + "\n")
    if status == 0xF0 and message[1:5] == b"\x00\x00\x66\x14":
        kind = message[5]
        if kind == 0x12:
            offset = message[6]
            for i, byte in enumerate(message[7:-1]):
                if offset + i < 112:
                    lcd[offset + i] = chr(byte)
        elif kind == 0x00:
            send(b"\xf0\x00\x00\x66\x14\x01ATLAS01\x01\x02\x03\x04\xf7")
        elif kind == 0x13:
            send(b"\xf0\x00\x00\x66\x14\x14V1.00\xf7")
    elif status & 0xF0 == 0xE0:
        faders[status & 0x0F] = message[1] | message[2] << 7
    elif status & 0xF0 == 0x90:
        leds[message[1]] = message[2]
    elif status & 0xF0 == 0xB0 and 0x30 <= message[1] <= 0x37:
        rings[message[1] - 0x30] = message[2]


def parse():
    while stream:
        status = stream[0]
        if status == 0xF0:
            end = stream.find(0xF7)
            if end < 0:
                return
            size = end + 1
        elif status & 0x80:
            size = 2 if status & 0xF0 in (0xC0, 0xD0) else 3 if status < 0xF0 else 1
        else:
            del stream[0]
            continue
        if len(stream) < size:
            return
        handle(bytes(stream[:size]))
        del stream[:size]


@READ
def received(packets, _ref, _source):
    offset = packets + 4
    for _ in range(c_uint32.from_address(packets).value):
        length = ctypes.c_uint16.from_address(offset + 8).value
        stream.extend(ctypes.string_at(offset + 10, length))
        offset += 10 + length  # Intel packet lists are not padded
    parse()


client, source, destination = c_uint32(), c_uint32(), c_uint32()
assert cm.MIDIClientCreate(name("Atlas MCU Probe"), None, None, byref(client)) == 0
assert cm.MIDISourceCreate(client, name("Atlas MCU"), byref(source)) == 0
assert cm.MIDIDestinationCreate(client, name("Atlas MCU"), received, None, byref(destination)) == 0


def state():
    text = "".join(lcd)
    return {"lcd_top": [text[i:i + 7] for i in range(0, 56, 7)],
            "lcd_bottom": [text[i:i + 7] for i in range(56, 112, 7)],
            "faders": faders, "rings": rings,
            "leds_on": sorted(k for k, v in leds.items() if v), "messages": counts["messages"]}


def note(number):
    if 0x00 <= number <= 0x07 or 0x5B <= number <= 0x5F:
        raise ValueError("record arm and transport are not allowed")
    send(bytes((0x90, number, 0x7F)))
    time.sleep(0.02)
    send(bytes((0x90, number, 0)))


def wait_for(match, start, limit=1.0):
    while time.monotonic() - start < limit:
        if match():
            return round((time.monotonic() - start) * 1000, 1)
        time.sleep(0.0005)
    return None


def run(command):
    seen = counts["messages"]
    start = time.monotonic()
    echo = None
    if "fader" in command:
        channel, value = command["fader"]
        faders.pop(channel, None)
        send(bytes((0x90, 0x68 + channel, 0x7F)))
        start = time.monotonic()
        send(bytes((0xE0 | channel, value & 0x7F, value >> 7)))
        echo = wait_for(lambda: channel in faders, start, 0.3)
        send(bytes((0x90, 0x68 + channel, 0)))
        if echo is None:
            echo = wait_for(lambda: channel in faders, start)
    elif "vpot" in command:
        channel, ticks = command["vpot"]
        before = counts["messages"]
        send(bytes((0xB0, 0x10 + channel, ticks if ticks > 0 else 0x40 | -ticks)))
        echo = wait_for(lambda: counts["messages"] > before, start)
    elif "note" in command:
        before = counts["messages"]
        note(command["note"])
        echo = wait_for(lambda: counts["messages"] > before, start)
    time.sleep(command.get("settle", 0.4))
    return {"first_echo_ms": echo, "new_messages": counts["messages"] - seen, **state()}


stop = time.monotonic() + 1800
while time.monotonic() < stop and not (OUT / "stop").exists():
    for path in sorted(OUT.glob("cmd-*.json")):
        try:
            result = run(json.loads(path.read_text()))
        except (ValueError, KeyError, json.JSONDecodeError) as exc:
            result = {"error": str(exc)}
        path.unlink()
        path.with_name("res" + path.name[3:]).write_text(json.dumps(result, ensure_ascii=False))
    time.sleep(0.005)
cm.MIDIEndpointDispose(source)
cm.MIDIEndpointDispose(destination)
