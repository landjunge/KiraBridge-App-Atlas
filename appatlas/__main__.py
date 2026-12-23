"""Command line. Every command prints JSON; exit 1 means refused or not passed."""

import argparse
import json
import subprocess
import sys
from pathlib import Path

from . import catalog, discover, inventory, package, schema
from .library import Library
from .verify import verify


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def parser():
    p = argparse.ArgumentParser(prog="appatlas")
    p.add_argument("--library", default=str(Path.home() / ".kirabridge-app-atlas"))
    sub = p.add_subparsers(dest="command", required=True)
    s = sub.add_parser("inventory", help="functions of an installed app (static, read-only)")
    s.add_argument("app")
    s.add_argument("--handbook", help="JSON with documented functions and sources")
    s = sub.add_parser("verify", help="native trial on generated test files")
    s.add_argument("card")
    s.add_argument("plan")
    s.add_argument("--version", required=True, help="installed app version")
    s.add_argument("--build", required=True, help="installed app build")
    s.add_argument("--runs", type=int, default=5)
    s.add_argument("--out", required=True, help="folder for the receipts")
    s = sub.add_parser("pack")
    s.add_argument("card")
    s.add_argument("--receipts")
    s.add_argument("--icon")
    s.add_argument("--out", required=True)
    s = sub.add_parser("import")
    s.add_argument("package")
    sub.add_parser("list")
    s = sub.add_parser("select", help="usable routes for one installed app build")
    for name in ("app-id", "version", "build"):
        s.add_argument(f"--{name}", required=True)
    s = sub.add_parser("rollback")
    s.add_argument("card_id")
    s = sub.add_parser("publish", help="reviewer: add to a signed platform catalog")
    s.add_argument("directory")
    s.add_argument("packages", nargs="*")
    s.add_argument("--platform", required=True, choices=schema.PLATFORMS)
    s.add_argument("--key", required=True)
    s.add_argument("--revoke", action="append", default=[], metavar="ID:VERSION")
    s = sub.add_parser("update", help="apply revocations and fetch cards for chosen apps")
    s.add_argument("source")
    s.add_argument("--signers", required=True)
    s.add_argument("--identity", required=True)
    s.add_argument("--app-id", action="append", default=[])
    return p


def execute(args):
    library = Library(args.library)
    host = discover.host()
    if args.command == "inventory":
        app, parts, gaps = discover.discover(args.app)
        handbook = load_json(args.handbook) if args.handbook else None
        result = inventory.merge(app, parts, handbook)
        return {**result, "gaps": gaps, "coverage": inventory.coverage(result)}, True
    if args.command == "verify":
        card, plans = schema.validate(load_json(args.card)), load_json(args.plan)
        host.update(version=args.version, build=args.build)
        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        receipts = []
        for action in card["actions"]:
            for route in action["routes"]:
                receipt = verify(card, action["id"], route["id"], plans[action["id"]], host,
                                 args.runs)
                (out / f"{action['id']}--{route['id']}.json").write_text(
                    json.dumps(receipt, indent=2), encoding="utf-8")
                receipts.append(receipt)
        ok = all(r["cases"].get("negative") == "pass" and r["passed"] == r["runs"]
                 for r in receipts)
        return receipts, ok
    if args.command == "pack":
        folder = Path(args.receipts) if args.receipts else None
        receipts = [load_json(f) for f in sorted(folder.glob("*.json"))] if folder else []
        icon = Path(args.icon).read_bytes() if args.icon else None
        data = package.build(load_json(args.card), receipts, icon)
        Path(args.out).write_bytes(data)
        return {"package": args.out, "sha256": schema.digest(data)}, True
    if args.command == "import":
        card = library.add(Path(args.package).read_bytes())
        return {"imported": card["id"], "version": card["version"], "trusted": False}, True
    if args.command == "list":
        rows = [i if "error" in i else
                {"id": i["card"]["id"], "version": i["card"]["version"],
                 "app": i["card"]["app"]["id"], "trusted": i["trusted"], "revoked": i["revoked"]}
                for i in library.cards(host["platform"])]
        return rows, not any("error" in r for r in rows)
    if args.command == "select":
        host.update(app_id=args.app_id, version=args.version, build=args.build)
        rows = library.select(host)
        return rows, not any("error" in r for r in rows)
    if args.command == "rollback":
        return {"active": library.rollback(host["platform"], args.card_id)}, True
    if args.command == "publish":
        revoked = [(r.rpartition(":")[0], int(r.rpartition(":")[2])) for r in args.revoke]
        packages = [Path(f).read_bytes() for f in args.packages]
        return catalog.publish(args.directory, args.platform, packages, args.key, revoked), True
    installed = catalog.update(library, args.source, host["platform"], args.signers,
                               args.identity, args.app_id)
    return {"installed": installed}, True


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        result, ok = execute(args)
    except (ValueError, OSError, KeyError, TypeError, StopIteration,
            subprocess.CalledProcessError) as exc:
        print(json.dumps({"error": f"{type(exc).__name__}: {exc}"}), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
