"""No automatic access, scheduled tasks or connection to another service."""

import argparse
import json
from contextlib import closing
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from . import bridge, catalog, knowledge, private_bridge
from .demo import examples, guide
from .service import service
from .store import Radar


class Handler(BaseHTTPRequestHandler):
    timeout = 5

    def log_message(self, *args):
        pass

    def send(self, data, status=200, nonce=None):
        html = isinstance(data, bytes)
        body = data if html else json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header(
            "Content-Type", ("text/html" if html else "application/json") + "; charset=utf-8"
        )
        self.send_header("Cache-Control", "no-store")
        if nonce:
            self.send_header(
                "X-MarketRadar-Signature",
                private_bridge.sign_response(self.server.bridge_key, nonce, body),
            )
        self.send_header("Content-Length", str(len(body)))
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
        )
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get("Host") != self.server.address or self.path != "/":
            return self.send({}, 404)
        view = Path(__file__).with_name("ui.html").read_bytes()
        self.send(
            view.replace(b"__MODE__", b"Beispieldaten" if self.server.demo else b"Lokaler Bestand")
        )

    def do_POST(self):
        if self.path == "/bridge/v1/offers":
            return self.receive_bridge()
        if (
            self.path != "/api"
            or self.headers.get("Host") != self.server.address
            or self.headers.get("Origin") != "http://" + self.server.address
            or self.headers.get_content_type() != "application/json"
        ):
            return self.send({}, 403)
        try:
            n = int(self.headers.get("Content-Length", 0))
            if not 0 < n <= 8192:
                return self.send({}, 413)
            data = json.loads(self.rfile.read(n))
            result = service(self.server.radar, **data)
        except (
            ValueError,
            TypeError,
            KeyError,
            AttributeError,
            RecursionError,
            OverflowError,
        ) as exc:
            return self.send({"error": str(exc)}, 400)
        self.send(result)

    def receive_bridge(self):
        # The UI route remains Origin-bound; this separate machine route is disabled
        # unless the local database owner explicitly provided a private key file.
        if not getattr(self.server, "bridge_key", None):
            return self.send({}, 404)
        if (
            self.headers.get("Host") != self.server.address
            or self.headers.get("Origin") is not None
            or self.headers.get_content_type() != "application/json"
            or self.headers.get("Transfer-Encoding") is not None
        ):
            return self.send({}, 403)
        try:
            sizes = self.headers.get_all("Content-Length", [])
            n = int(sizes[0]) if len(sizes) == 1 else 0
            if not 0 < n <= private_bridge.MAX_REQUEST_BYTES:
                return self.send({}, 413)
            body = self.rfile.read(n)
            if len(body) != n:
                return self.send({}, 400)
        except (ValueError, OSError):
            return self.send({}, 400)
        nonce = private_bridge.authenticate(self.server, self.headers, body)
        if not nonce:
            return self.send({}, 403)
        try:
            result = bridge.ingest(self.server.radar, json.loads(body))
        except (ValueError, TypeError, KeyError, AttributeError, RecursionError, OverflowError):
            return self.send({"error": "Angebotsantwort abgewiesen"}, 400, nonce=nonce)
        return self.send(result, nonce=nonce)


def serve(radar, demo, *, port=0, bridge_key=None):
    with HTTPServer(("127.0.0.1", port), Handler) as server:
        server.radar = radar
        server.demo = demo
        server.bridge_key = bridge_key
        server.bridge_nonces = {}
        server.address = f"127.0.0.1:{server.server_port}"
        print("http://" + server.address, flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--db", type=Path)
    mode.add_argument("--apple", action="store_true")
    parser.add_argument("--seed-apple", action="store_true")
    mode.add_argument("--demo", action="store_true")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--import-jsonl", type=Path)
    action.add_argument(
        "--import-bridge", type=Path, help="Freigegebene angebote.suchen-JSON-Antwort"
    )
    action.add_argument("--evaluate-bridge", type=Path, help="Angebotsantwort ohne Import bewerten")
    action.add_argument("--devices", type=Path)
    action.add_argument("--knowledge", type=Path)
    action.add_argument("--request", help="JSON")
    parser.add_argument("--source")
    parser.add_argument("--cursor")
    parser.add_argument("--expected")
    parser.add_argument("--port", type=int, default=0, help="Festgelegter Loopback-Port")
    parser.add_argument(
        "--bridge-token-file", type=Path, help="Private Schlüsseldaten für den KiraBridge-Kanal"
    )
    args = parser.parse_args()
    has_action = any(
        (
            args.import_jsonl,
            args.import_bridge,
            args.evaluate_bridge,
            args.devices,
            args.knowledge,
            args.request,
        )
    )
    if not 0 <= args.port <= 65535:
        parser.error("Ungültiger Loopback-Port")
    if args.bridge_token_file and (not args.db or has_action or args.demo or args.apple):
        parser.error("Der private Kanal benötigt eine eigene dauerhafte --db im Servermodus")
    key = None
    if args.bridge_token_file:
        try:
            key = private_bridge.private_key(args.bridge_token_file)
        except (OSError, ValueError, UnicodeError):
            parser.error("Private Schlüsseldatei fehlt oder ist nicht geschützt")
    if not args.db and (
        args.devices or args.knowledge or args.import_jsonl or args.import_bridge or args.seed_apple
    ):
        parser.error("Dauerhafte Importe nur mit --db")
    with closing(Radar(args.db or ":memory:")) as radar:
        if args.apple or args.seed_apple:
            catalog.seed(radar)
        if args.demo:
            radar.ingest(examples(int(radar.clock())))
            knowledge.add(radar, [guide(int(radar.clock()))])
        if args.import_jsonl:
            if args.demo or not args.source or not args.cursor:
                parser.error("--db, --source und --cursor erforderlich")
            with args.import_jsonl.open(encoding="utf-8") as file:
                print(
                    radar.ingest(
                        (json.loads(line) for line in file),
                        source=args.source,
                        cursor=args.cursor,
                        expected=args.expected,
                    )
                )
        elif args.import_bridge or args.evaluate_bridge:
            if args.source or args.cursor or args.expected:
                parser.error("KiraBridge übernimmt die Quellenzuordnung aus der Antwort")
            path = args.import_bridge or args.evaluate_bridge
            if path.stat().st_size > 2_000_000:
                parser.error("KiraBridge-Antwort zu groß")
            with path.open(encoding="utf-8") as file:
                response = json.load(file)
            operation = bridge.ingest if args.import_bridge else bridge.evaluate
            print(json.dumps(operation(radar, response), ensure_ascii=False))
        elif args.devices:
            print(catalog.add(radar, catalog.lines(args.devices)))
        elif args.knowledge:
            with args.knowledge.open(encoding="utf-8") as file:
                print(knowledge.add(radar, (json.loads(line) for line in file)))
        elif args.request:
            print(json.dumps(service(radar, **json.loads(args.request)), ensure_ascii=False))
        else:
            serve(radar, args.demo, port=args.port, bridge_key=key)


if __name__ == "__main__":
    main()
