"""Private loopback endpoint tests; never call an external marketplace."""

import http.client
import json
import os
import queue
import secrets
import tempfile
import threading
import time
from contextlib import closing
from http.server import HTTPServer
from pathlib import Path
from unittest import TestCase

from test_marketradar_bridge import MODEL, answer

from appatlas.marketradar import catalog, private_bridge
from appatlas.marketradar.__main__ import Handler
from appatlas.marketradar.store import Radar


class PrivateBridgeTest(TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "offers.sqlite"
        self.key = secrets.token_bytes(32)

    def serve(self, key):
        ready = queue.Queue()

        def run():
            radar = Radar(self.path)
            catalog.add(radar, [MODEL])
            with HTTPServer(("127.0.0.1", 0), Handler) as server:
                server.radar = radar
                server.demo = False
                server.bridge_key = key
                server.bridge_nonces = {}
                server.address = f"127.0.0.1:{server.server_port}"
                ready.put(server)
                try:
                    server.serve_forever(poll_interval=0.02)
                finally:
                    radar.close()

        thread = threading.Thread(target=run)
        thread.start()
        server = ready.get(timeout=5)
        self.addCleanup(thread.join, 5)
        self.addCleanup(server.shutdown)
        return server

    def send(self, server, *, secret=None, nonce=None, origin=False, malformed=False):
        data = answer()
        data["angebote"][0]["marktradar"]["zeile"]["seen"] = int(time.time()) - 1
        if not hasattr(self, "payload"):
            self.payload = json.dumps(data).encode()
        body = self.payload
        nonce = nonce or secrets.token_hex(16)
        stamp = str(int(time.time()))
        headers = {"Content-Type": "application/json"}
        if secret:
            headers.update(
                {
                    "X-MarketRadar-Nonce": nonce,
                    "X-MarketRadar-Time": stamp,
                    "X-MarketRadar-Signature": private_bridge.sign_request(
                        secret, nonce, stamp, body
                    ),
                }
            )
        if origin:
            headers["Origin"] = "http://" + server.address
        if malformed:
            headers["Content-Length"] = str(private_bridge.MAX_REQUEST_BYTES + 1)
        conn = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=3)
        try:
            conn.request("POST", "/bridge/v1/offers", body=body, headers=headers)
            response = conn.getresponse()
            raw = response.read()
            sig = response.getheader("X-MarketRadar-Signature")
            return response.status, json.loads(raw), sig, nonce, raw
        finally:
            conn.close()

    def test_explicit_private_channel_and_replay(self):
        server = self.serve(self.key)
        assert self.send(server)[0] == 403
        assert self.send(server, secret=b"x" * 32)[0] == 403
        assert self.send(server, secret=self.key, origin=True)[0] == 403
        assert self.send(server, secret=self.key, malformed=True)[0] == 413
        status, result, sig, nonce, raw = self.send(server, secret=self.key)
        assert status == 200 and result["count"] == 1
        assert sig == private_bridge.sign_response(self.key, nonce, raw)
        assert result["complete"] is False and result["requirements_verified"] is False
        assert result["accepted"][0]["row"]["status"] == "offer"
        assert self.send(server, secret=self.key, nonce=nonce)[0] == 403
        assert self.send(server, secret=self.key)[1]["count"] == 0
        with closing(Radar(self.path)) as reader:
            db = reader.db
            assert db.execute("SELECT COUNT(*) FROM observation").fetchone()[0] == 1
            assert db.execute("SELECT COUNT(*) FROM evidence").fetchone()[0] == 0

    def test_disabled_endpoint_never_imports(self):
        server = self.serve(None)
        assert self.send(server, secret=self.key)[0] == 404

    def test_owner_only_token_file(self):
        if not hasattr(os, "getuid") or not hasattr(os, "O_NOFOLLOW"):
            self.skipTest("Owner-checked Unix token required")
        p = self.path.with_name("bridge.token")
        p.write_text(self.key.hex(), encoding="ascii")
        p.chmod(0o600)
        assert private_bridge.private_key(p) == self.key
        p.chmod(0o644)
        with self.assertRaises(ValueError):
            private_bridge.private_key(p)
        p.chmod(0o600)
        alias = p.with_name("alias.token")
        alias.symlink_to(p)
        with self.assertRaises(OSError):
            private_bridge.private_key(alias)
