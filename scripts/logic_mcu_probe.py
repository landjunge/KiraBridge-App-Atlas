"""A virtual Mackie Control over CoreMIDI for one probe run. Transport and record are refused.

usage: logic_mcu_probe.py <folder> [units]   (reads <folder>/cmd-*.json, writes res-*.json)

units 2 adds an extender ("Atlas MCU XT"); commands and results then name it with "unit": 1.
"""

import ctypes
import json
import sys
import time
from ctypes import POINTER, byref, c_char_p, c_size_t, c_uint32, c_uint64, c_void_p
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
cm.MIDIObjectSetIntegerProperty.argtypes = [c_uint32, c_void_p, ctypes.c_int32]
UNIQUE_ID = c_void_p.in_dll(cm, "kMIDIPropertyUniqueID")

UNITS = [("Atlas MCU", 0x14), ("Atlas MCU XT", 0x15)][:int(sys.argv[2]) if len(sys.argv) > 2 else 1]


class Unit:
    def __init__(self, model):
        self.model = model
        self.lcd = [" "] * 112
        self.faders, self.leds, self.rings = {}, {}, {}
        self.messages = 0
        self.stream = bytearray()
        self.source = c_uint32()


units = [Unit(model) for _, model in UNITS]
events = open(OUT / "events.jsonl", "a", buffering=1)


def name(text):
    return cf.CFStringCreateWithCString(None, text.encode(), 0x08000100)


def send(unit, data):
    buffer = ctypes.create_string_buffer(1024)
    packet = cm.MIDIPacketListInit(buffer)
    cm.MIDIPacketListAdd(buffer, 1024, packet, 0, len(data), bytes(data))
    cm.MIDIReceived(unit.source, buffer)


def handle(unit, message):
    unit.messages += 1
    status = message[0]
    events.write(json.dumps({"t": time.monotonic(), "u": units.index(unit), "m": message.hex()}) + "\n")
    head = bytes((0xF0, 0x00, 0x00, 0x66, unit.model))
    if message[:5] == head:
        kind = message[5]
        if kind == 0x12:
            offset = message[6]
            for i, byte in enumerate(message[7:-1]):
                if offset + i < 112:
                    unit.lcd[offset + i] = chr(byte)
        elif kind == 0x00:
            send(unit, head + b"\x01ATLAS0" + bytes((0x31 + units.index(unit), 1, 2, 3, 4, 0xF7)))
        elif kind == 0x13:
            send(unit, head + b"\x14V1.00\xf7")
    elif status & 0xF0 == 0xE0:
        unit.faders[status & 0x0F] = message[1] | message[2] << 7
    elif status & 0xF0 == 0x90:
        unit.leds[message[1]] = message[2]
    elif status & 0xF0 == 0xB0 and 0x30 <= message[1] <= 0x37:
        unit.rings[message[1] - 0x30] = message[2]


def parse(unit):
    stream = unit.stream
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
        handle(unit, bytes(stream[:size]))
        del stream[:size]


def reader(unit):
    def received(packets, _ref, _source):
        offset = packets + 4
        for _ in range(c_uint32.from_address(packets).value):
            length = ctypes.c_uint16.from_address(offset + 8).value
            unit.stream.extend(ctypes.string_at(offset + 10, length))
            offset += 10 + length  # Intel packet lists are not padded
        parse(unit)
    return READ(received)


client, destinations, readers = c_uint32(), [], []
assert cm.MIDIClientCreate(name("Atlas MCU Probe"), None, None, byref(client)) == 0
for (port, _), unit in zip(UNITS, units, strict=True):
    destination = c_uint32()
    readers.append(reader(unit))
    assert cm.MIDISourceCreate(client, name(port), byref(unit.source)) == 0
    assert cm.MIDIDestinationCreate(client, name(port), readers[-1], None, byref(destination)) == 0
    # A fixed identity lets Logic recognise the ports again on the next run.
    base = 0x41744C00 + units.index(unit) * 2
    for endpoint, unique in ((unit.source, base + 1), (destination, base + 2)):
        cm.MIDIObjectSetIntegerProperty(endpoint, UNIQUE_ID, unique)
    destinations.append(destination)


def state(unit):
    text = "".join(unit.lcd)
    return {"lcd_top": [text[i:i + 7] for i in range(0, 56, 7)],
            "lcd_bottom": [text[i:i + 7] for i in range(56, 112, 7)],
            "faders": unit.faders, "rings": unit.rings,
            "leds_on": sorted(k for k, v in unit.leds.items() if v), "messages": unit.messages}


def note(unit, number):
    if 0x00 <= number <= 0x07 or 0x5B <= number <= 0x5F:
        raise ValueError("record arm and transport are not allowed")
    send(unit, bytes((0x90, number, 0x7F)))
    time.sleep(0.02)
    send(unit, bytes((0x90, number, 0)))


def wait_for(match, start, limit=1.0):
    while time.monotonic() - start < limit:
        if match():
            return round((time.monotonic() - start) * 1000, 1)
        time.sleep(0.0005)
    return None


def run(command):
    unit = units[command.get("unit", 0)]
    seen = unit.messages
    start = time.monotonic()
    echo = None
    if "fader" in command:
        channel, value = command["fader"]
        unit.faders.pop(channel, None)
        send(unit, bytes((0x90, 0x68 + channel, 0x7F)))
        start = time.monotonic()
        send(unit, bytes((0xE0 | channel, value & 0x7F, value >> 7)))
        echo = wait_for(lambda: channel in unit.faders, start, 0.3)
        send(unit, bytes((0x90, 0x68 + channel, 0)))
        if echo is None:
            echo = wait_for(lambda: channel in unit.faders, start)
    elif "vpot" in command:
        channel, ticks = command["vpot"]
        send(unit, bytes((0xB0, 0x10 + channel, ticks if ticks > 0 else 0x40 | -ticks)))
        echo = wait_for(lambda: unit.messages > seen, start)
    elif "note" in command:
        note(unit, command["note"])
        echo = wait_for(lambda: unit.messages > seen, start)
    time.sleep(command.get("settle", 0.4))
    result = {"first_echo_ms": echo, "new_messages": unit.messages - seen, **state(unit)}
    if len(units) > 1:
        result["units"] = [state(other) for other in units]
    return result


stop = time.monotonic() + 1800
while time.monotonic() < stop and not (OUT / "stop").exists():
    for path in sorted(OUT.glob("cmd-*.json")):
        try:
            result = run(json.loads(path.read_text()))
        except (ValueError, KeyError, IndexError, json.JSONDecodeError) as exc:
            result = {"error": str(exc)}
        path.unlink()
        path.with_name("res" + path.name[3:]).write_text(json.dumps(result, ensure_ascii=False))
    time.sleep(0.005)
for unit in units:
    cm.MIDIEndpointDispose(unit.source)
for destination in destinations:
    cm.MIDIEndpointDispose(destination)
