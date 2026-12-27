"""Manual cross-repository offline proof; run with the KiraBridge development environment.
Only synthetic marketplace pages and a temporary MarketRadar database are used.
"""

import asyncio
import json
import queue
import secrets
import tempfile
import threading
import time
import uuid
from http.server import HTTPServer
from pathlib import Path

from kirabridge.bridge_core.bridge import INPUTS, Bridge
from kirabridge.bridge_core.config import Config, PrincipalConfig
from kirabridge.browser import (
    cards,  # noqa: F401 - register cards before importing offers
    offers,
    service,
)
from kirabridge.mcp_gateway.server import create_server
from mcp.shared.memory import create_connected_server_and_client_session as connect
from test_marketradar_bridge import EXPECTED, MODEL
from test_offers import ROBOTS, article, place, row

from appatlas.marketradar import catalog
from appatlas.marketradar.__main__ import Handler
from appatlas.marketradar.store import Radar


async def main():
    key = secrets.token_bytes(32)
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        home = root / "browser"
        home.mkdir(mode=0o700)
        db = root / "private.sqlite"
        ready = queue.Queue()

        def server_thread():
            radar = Radar(db)
            catalog.add(radar, [MODEL])
            now = int(time.time())
            radar.ingest(
                [
                    {
                        "source": "ebay",
                        "listing": str(i),
                        "url": f"https://www.ebay.de/itm/{i}",
                        "title": "Fixture sale",
                        "price": p,
                        "shipping": 490,
                        "fees": 0,
                        "currency": "EUR",
                        "country": "DE",
                        "seller": "händler",
                        "grade": "gebraucht",
                        "status": "sold",
                        "proof": f"fixture:sale:{i}",
                        "seen": now - 100,
                        "specs": EXPECTED,
                    }
                    for i, p in enumerate([10000, 11000, 12000])
                ]
            )
            with HTTPServer(("127.0.0.1", 0), Handler) as server:
                server.radar = radar
                server.demo = False
                server.address = f"127.0.0.1:{server.server_port}"
                server.bridge_key = key
                server.bridge_nonces = {}
                ready.put(server)
                try:
                    server.serve_forever(poll_interval=0.02)
                finally:
                    radar.close()

        thread = threading.Thread(target=server_thread, daemon=True)
        thread.start()
        server = ready.get(timeout=5)
        (home / "marketradar.json").write_text(
            json.dumps({"enabled": True, "principal": "chatgpt", "port": server.server_port})
        )
        (home / "marketradar.token").write_text(key.hex())
        (home / "marketradar.json").chmod(0o600)
        (home / "marketradar.token").chmod(0o600)
        service.folder = lambda: home
        title = "iPhone SE 2020 Gen 2"
        pages = {
            f"{offers.SHOP}/robots.txt": ROBOTS,
            place(1): article(1, title, "80.00", Serie=title),
            place(2): article(2, title, "60.00", ship="", Serie=title),
        }
        search = (
            "<h1>Suchergebnisse</h1><div id='search-term'>x</div>"
            + row(1, title, "80,00")
            + row(2, title, "60,00")
        )
        calls = []

        def local_load(address):
            calls.append(address)
            if "/search.php" in address:
                return address, search
            if address in pages:
                return address, pages[address]
            raise OSError("fixture: unknown address")

        offers.load = local_load
        offers._seen.clear()
        policy = PrincipalConfig(
            approval_mode="automatic",
            client_type="chatgpt",
            roots=[str(root)],
            capabilities=[*INPUTS, "bridge.health", "task.read", "accessibility.action"],
        )
        b = Bridge(
            Config(
                data_dir=str(root / "state"),
                concurrency=2,
                principals={"chatgpt": policy, "guest": policy},
            )
        )
        await b.tasks.start()
        stopped = False
        try:

            async def call(client, **params):
                k = uuid.uuid4().hex
                r = await client.call_tool(
                    "action_request",
                    {
                        "request": {
                            "task_id": k,
                            "idempotency_key": k,
                            "operation": "browser.card",
                            "arguments": {
                                "card": "angebote.suchen",
                                "params": {"suche": "iPhone", "quellen": "lapstore"} | params,
                            },
                        }
                    },
                )
                result = r.structuredContent
                assert result["state"] == "completed", result
                return result["result"]

            async with connect(create_server(b, principal="chatgpt")._mcp_server) as client:
                first = await call(client)
                m = first["market_radar"]
                assert first["ok"] and first["vollstaendig"] is False
                assert m["state"] == "imported" and m["count"] == 1, m
                assert m["accepted"][0]["market"]["advantage"] == 3000, m
                assert m["requirements_verified"] is False and len(m["skipped"]) == 1, m
                old_calls = list(calls)
                second = await call(client)
                assert (
                    second["market_radar"]["state"] == "imported"
                    and second["market_radar"]["count"] == 0
                ), second
                assert calls == old_calls
                opt = await call(client, marktradar="nein")
                assert "market_radar" not in opt
                async with connect(create_server(b, principal="guest")._mcp_server) as guest:
                    g = await call(guest)
                    assert g["market_radar"]["state"] == "not_authorized", g
                server.shutdown()
                thread.join(5)
                stopped = True
                unavailable = await call(client)
                assert (
                    unavailable["ok"]
                    and unavailable["market_radar"]["state"] == "unconfirmed"
                    and unavailable["angebote"]
                ), unavailable
                print(
                    "Actual authenticated MCP browser.card: 1 offer imported; 1 incomplete skipped; verified 3000-cent synthetic market advantage; cached repeat adds 0; opt-out/guest blocked; service outage retains search."
                )
        finally:
            if not stopped:
                server.shutdown()
                thread.join(5)
            await b.tasks.stop()
            b.store.close()
        r = Radar(db)
        assert (
            r.db.execute("SELECT COUNT(*) FROM observation WHERE status='offer'").fetchone()[0] == 1
        )
        assert r.db.execute("SELECT COUNT(*) FROM evidence").fetchone()[0] == 3
        assert r.search()[0]["specs"] == EXPECTED
        r.close()
        print(
            "Persistent DB reopened: exactly one offer, only three separately seeded synthetic sales."
        )


if __name__ == "__main__":
    asyncio.run(main())
