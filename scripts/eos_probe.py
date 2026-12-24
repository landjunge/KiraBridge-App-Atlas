"""Talk to an offline ETC Eos over OSC 1.1 (SLIP) on TCP 3037 and watch for DMX packets.

    eos_probe.py dmx <seconds>              listen for sACN and Art-Net, with a positive control
    eos_probe.py send <seconds> <msg> ...   send messages on one connection and print replies

A message is an address followed by typed arguments separated by "|":
    "/eos/newcmd|s:Go_To_Cue 1 / 1 Enter"   "/eos/get/version"   "/eos/subscribe|i:1"
"""

import json
import socket
import struct
import subprocess
import sys
import time

HOST, PORT = "127.0.0.1", 3037
END, ESC, ESC_END, ESC_ESC = 0xC0, 0xDB, 0xDC, 0xDD


def _pad(data):
    return data + b"\0" * (4 - len(data) % 4)


def encode(address, *arguments):
    tags, body = ",", b""
    for value in arguments:
        if isinstance(value, str):
            tags, body = tags + "s", body + _pad(value.encode())
        elif isinstance(value, int):
            tags, body = tags + "i", body + struct.pack(">i", value)
        else:
            tags, body = tags + "f", body + struct.pack(">f", value)
    return _pad(address.encode()) + _pad(tags.encode()) + body


def decode(packet):
    def text(at):
        end = packet.index(b"\0", at)
        return packet[at:end].decode("utf-8", "replace"), (end // 4 + 1) * 4

    address, at = text(0)
    if at >= len(packet):
        return address, []
    tags, at = text(at)
    values = []
    for tag in tags[1:]:
        if tag in "sS":
            value, at = text(at)
        elif tag in "if":
            value = struct.unpack_from(">" + tag, packet, at)[0]
            at += 4
        elif tag in "hd":
            value = struct.unpack_from(">" + ("q" if tag == "h" else "d"), packet, at)[0]
            at += 8
        elif tag == "b":
            size = struct.unpack_from(">i", packet, at)[0]
            value = packet[at + 4 : at + 4 + size].hex()
            at += 4 + (size + 3) // 4 * 4
        else:
            value = {"T": True, "F": False}.get(tag)
        values.append(value)
    return address, values


def frame(packet):
    escaped = packet.replace(bytes([ESC]), bytes([ESC, ESC_ESC]))
    escaped = escaped.replace(bytes([END]), bytes([ESC, ESC_END]))
    return bytes([END]) + escaped + bytes([END])


class Eos:
    """One held connection with its own OSC user, so the console user is not touched."""

    def __init__(self, user=90, timeout=5):
        self.socket = socket.create_connection((HOST, PORT), timeout=timeout)
        self.buffer = b""
        if user is not None:
            self.send("/eos/user", user)

    def send(self, address, *arguments):
        self.socket.sendall(frame(encode(address, *arguments)))

    def receive(self, seconds):
        deadline, messages = time.time() + seconds, []
        while (left := deadline - time.time()) > 0:
            self.socket.settimeout(left)
            try:
                data = self.socket.recv(65536)
            except socket.timeout:
                break
            if not data:
                break
            self.buffer += data
            *packets, self.buffer = self.buffer.split(bytes([END]))
            for raw in packets:
                if raw:
                    raw = raw.replace(bytes([ESC, ESC_END]), bytes([END]))
                    messages.append(decode(raw.replace(bytes([ESC, ESC_ESC]), bytes([ESC]))))
        return messages


def _interfaces():
    lines = subprocess.run(["ifconfig"], capture_output=True, text=True).stdout.split()
    return [lines[i + 1] for i, word in enumerate(lines) if word == "inet"]


def listen_dmx(seconds, universes=range(1, 9)):
    """Count sACN and Art-Net packets. A probe packet of our own proves the listener works."""
    sockets = {}
    for name, port in (("sacn", 5568), ("artnet", 6454)):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
        sock.bind(("", port))
        sock.setblocking(False)
        sockets[name] = sock
    for address in _interfaces():
        for universe in universes:
            member = socket.inet_aton(f"239.255.0.{universe}") + socket.inet_aton(address)
            try:
                sockets["sacn"].setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, member)
            except OSError:
                pass
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    probe.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton("127.0.0.1"))
    probe.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 0)
    probe.sendto(b"ATLAS-PROBE", ("239.255.0.1", 5568))
    probe.sendto(b"ATLAS-PROBE", ("127.0.0.1", 6454))
    result = {name: {"control": False, "other": 0, "sources": []} for name in sockets}
    deadline = time.time() + seconds
    while time.time() < deadline:
        for name, sock in sockets.items():
            try:
                data, (source, _) = sock.recvfrom(2048)
            except BlockingIOError:
                continue
            if data == b"ATLAS-PROBE":
                result[name]["control"] = True
            else:
                result[name]["other"] += 1
                if source not in result[name]["sources"]:
                    result[name]["sources"].append(source)
        time.sleep(0.002)
    return result


def parse(text):
    address, *arguments = text.split("|")
    kinds = {"s": str, "i": int, "f": float}
    return address, [kinds[a[0]](a[2:]) for a in arguments]


def main(argv):
    if len(argv) >= 2 and argv[0] == "dmx":
        print(json.dumps(listen_dmx(float(argv[1]))))
        return
    if len(argv) >= 3 and argv[0] == "send":
        console = Eos()
        console.receive(0.3)
        for message in argv[2:]:
            address, arguments = parse(message)
            console.send(address, *arguments)
            print(">", address, arguments)
            for reply in console.receive(float(argv[1])):
                print("  ", reply[0], reply[1])
        return
    sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
