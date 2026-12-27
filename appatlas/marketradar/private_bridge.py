"""Private, explicitly configured loopback offer handoff, never public."""

import hashlib
import hmac
import os
import re
import stat
import time

MAX_REQUEST_BYTES = 262_144
MAX_RESPONSE_BYTES = 524_288
WINDOW = 30
NONCE = re.compile(r"[0-9a-f]{32}\Z")
SIGNATURE = re.compile(r"[0-9a-f]{64}\Z")


def private_key(path):
    """Read an existing owner-only token without following links or blocking on FIFOs."""
    if not hasattr(os, "getuid") or not hasattr(os, "O_NOFOLLOW"):
        raise ValueError("Private bridge requires an owner-checked Unix token file")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        info = os.fstat(fd)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.getuid()
            or info.st_mode & 0o077
            or info.st_size > 128
        ):
            raise ValueError("Private bridge token must be an owner-only regular file")
        token = os.read(fd, 129).decode("ascii").strip()
        if not SIGNATURE.fullmatch(token):
            raise ValueError("Private bridge token must contain 64 lowercase hex characters")
        return bytes.fromhex(token)
    finally:
        os.close(fd)


def sign_request(key, nonce, stamp, body):
    return hmac.new(
        key,
        b"marketradar-request-v1\n"
        + nonce.encode("ascii")
        + b"\n"
        + stamp.encode("ascii")
        + b"\n"
        + body,
        hashlib.sha256,
    ).hexdigest()


def sign_response(key, nonce, body):
    return hmac.new(
        key,
        b"marketradar-response-v1\n" + nonce.encode("ascii") + b"\n" + body,
        hashlib.sha256,
    ).hexdigest()


def authenticate(server, headers, body):
    """Authenticate and consume one bounded request nonce before any database operation."""
    key = getattr(server, "bridge_key", None)
    if not key:
        return None

    def unique(name):
        values = headers.get_all(name, [])
        return values[0] if len(values) == 1 else ""

    nonce, stamp, sig = (
        unique("X-MarketRadar-Nonce"),
        unique("X-MarketRadar-Time"),
        unique("X-MarketRadar-Signature"),
    )
    now = int(time.time())
    if (
        not NONCE.fullmatch(nonce)
        or not re.fullmatch(r"[0-9]{1,12}", stamp)
        or abs(now - int(stamp)) > WINDOW
        or not SIGNATURE.fullmatch(sig)
        or not hmac.compare_digest(sig, sign_request(key, nonce, stamp, body))
    ):
        return None
    recent = server.bridge_nonces
    for old in [old for old, until in recent.items() if until < now]:
        del recent[old]
    if nonce in recent or len(recent) >= 1024:
        return None
    recent[nonce] = now + 2 * WINDOW
    return nonce
