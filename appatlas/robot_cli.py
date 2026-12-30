"""Non-installing discovery, comparisons and targeted rechecks for the App Atlas robot."""

import tempfile
from pathlib import Path

from . import competition, schema, survey


def arguments(sub):
    robot = sub.add_parser("robot", help="discover gaps and compare safe routes, without installing")
    commands = robot.add_subparsers(dest="job", required=True)
    logic = commands.add_parser("logic", help="compile Logic cards, controls and recheck plans")
    logic.add_argument("--root", type=Path, default=Path("."))
    logic.add_argument("--out", type=Path, required=True)
    logic.add_argument("--bundle", type=Path, help="inventory local Logic QuickHelp in DE/EN")
    logic.add_argument("--fixture", type=Path, help="copy an explicit test .logicx without opening")
    logic.add_argument("--observe", action="store_true", help="read visible counts in idle Logic")
    logic.add_argument("--capture", nargs=2, metavar=("WINDOW", "PLUGIN"),
                       help="discover an open Controls view, read only")
    logic.add_argument("--only", action="append", default=[], help="live action to plan")
    trial = commands.add_parser("logic-trial", help="test controls on an open robot copy only")
    trial.add_argument("--root", type=Path, default=Path("."))
    trial.add_argument("--out", type=Path, required=True)
    trial.add_argument("--fixture", type=Path, required=True)
    trial.add_argument("--window", required=True)
    trial.add_argument("--profile", type=Path, required=True)
    writes = trial.add_mutually_exclusive_group()
    writes.add_argument("--test-write", action="append", default=[], metavar="PARAMETER")
    writes.add_argument("--test-all-verified", action="store_true",
                        help="exercise each previously restored numeric control on the test copy")
    coverage = commands.add_parser("coverage", help="audit public contracts and search offline")
    coverage.add_argument("--root", type=Path, default=Path("."))
    coverage.add_argument("--paired", action="store_true", help="also check KiraBridge source indexes")
    coverage.add_argument("--previous-dist", type=Path, help="prior dist for scoped lookup checks")
    coverage.add_argument("--out", type=Path, help="new report file, default stdout")
    improve = commands.add_parser("improve", help="refine contracts and test discovery offline")
    improve.add_argument("--dist", type=Path, default=Path("dist"))
    improve.add_argument("--sites", type=Path, default=Path("sites"))
    improve.add_argument("--cases", type=Path, action="append", required=True)
    improve.add_argument("--comparison", type=Path, action="append", default=[])
    improve.add_argument("--flows", type=Path, action="append", default=[],
                         help="paired fixture report measured against --previous")
    improve.add_argument("--events", type=Path, action="append", default=[])
    improve.add_argument("--experience", type=Path, action="append", default=[],
                         help="explicit local appcard.feedback export page or record list")
    improve.add_argument("--surface-sample", type=Path, action="append", default=[],
                         help="one offline observation for a bound mask gap, draft only")
    improve.add_argument("--path-checks", type=Path, action="append", default=[],
                         help="independent path boundaries and end-to-end times")
    improve.add_argument("--alerts", type=Path, action="append", default=[],
                         help="explicit KiraBridge write alerts bound to --previous")
    improve.add_argument("--readbacks", type=Path, action="append", default=[],
                         help="independent boolean checks for the current action contracts")
    improve.add_argument("--previous", type=Path)
    improve.add_argument("--out", type=Path, required=True)
    link = commands.add_parser("link", help="build new search companions with desktop masks")
    link.add_argument("--surface", type=Path, action="append", required=True)
    link.add_argument("--dist", type=Path, default=Path("dist/macos"))
    link.add_argument("--cards", type=Path, default=Path("cards"))
    link.add_argument("--out", type=Path, required=True, help="new search directory")
    locate = commands.add_parser("locate", help="check a control against two Window Service reads")
    locate.add_argument("surface", type=Path)
    locate.add_argument("anchor")
    locate.add_argument("--sample", type=Path, required=True)
    work = commands.add_parser("work", help="inventory apps and sites, then compare reviewed scenarios")
    work.add_argument("targets", nargs="*", type=Path, help="desktop targets, default installed providers")
    work.add_argument("--installed", action="store_true", help="inventory all App Adapters installs")
    work.add_argument("--dist", type=Path, default=Path("dist"))
    work.add_argument("--sites", type=Path, default=Path("sites"))
    work.add_argument("--cache", type=Path, default=Path("out"), help="root of app handbook caches")
    work.add_argument("--bridge", type=Path, help="catalog-only appcard.find metadata")
    work.add_argument("--previous", type=Path, help="earlier work or comparison directory")
    work.add_argument("--budget", type=int, default=64)
    work.add_argument("--finder", action="store_true", help="include read-only Finder in comparisons")
    work.add_argument("--out", type=Path, required=True)
    audit = commands.add_parser("audit", help="check the archive and site profiles without launching apps")
    audit.add_argument("--dist", type=Path, default=Path("dist"))
    audit.add_argument("--sites", type=Path, default=Path("sites"))
    audit.add_argument("--previous", type=Path)
    audit.add_argument("--out", type=Path)
    scan = commands.add_parser("scan", help="inventory a desktop app, archive or website profile")
    scan.add_argument("target", type=Path)
    scan.add_argument("--dist", default="dist", type=Path)
    scan.add_argument("--cards", default="cards", type=Path, help="directory of source plans")
    scan.add_argument("--previous", type=Path, help="earlier scan JSON of this target")
    scan.add_argument("--bridge", type=Path, help="appcard.find JSON response")
    scan.add_argument("--manual", type=Path, help="inventory with app.id and platform")
    scan.add_argument("--surface", type=Path, action="append", default=[], help="kb-surface/1")
    scan.add_argument("--dbus", type=Path, help="saved introspection XML for this desktop file")
    scan.add_argument("--cache", type=Path, default=Path("out/cache"))
    scan.add_argument("--fetch", action="store_true", help="allow the public Apple handbook request")
    scan.add_argument("--out", type=Path, help="new report file, default stdout")
    compare = commands.add_parser("compare", help="stage native /2 cards for isolated file tasks")
    compare.add_argument("capabilities", nargs="*", metavar="CAPABILITY",
                         help="one or more of " + ", ".join(competition.SCENARIOS))
    compare.add_argument("--budget", type=int, default=64, help="maximum attempts across all routes")
    compare.add_argument("--finder", action="store_true", help="include read-only Finder via App Adapters")
    compare.add_argument("--out", type=Path, required=True, help="new directory")
    compare.add_argument("--previous", type=Path, help="earlier comparison directory")


def plans(folder):
    result = {}
    for path in sorted(folder.glob("*/*/plan.json")):
        manifest = path.with_name("card.json")
        if manifest.is_file():
            card = survey.read(manifest)
            result[card["id"]] = survey.read(path)
    return result


def execute(args):
    if args.job == "logic":
        from .logic_robot import build
        return build(args.root, args.out, args.only, visible=args.observe,
                     source=args.fixture, bundle=args.bundle, capture=args.capture), True
    if args.job == "logic-trial":
        from .logic_trial import trial
        return trial(args.root, args.fixture, args.window, args.profile,
                     args.test_write, args.out, all_verified=args.test_all_verified), True
    if args.job == "coverage":
        from .coverage import report
        data = report(args.root, paired=args.paired, previous=args.previous_dist)
        if not args.out:
            return data, True
        args.out.parent.mkdir(parents=True, exist_ok=True)
        competition.write(args.out.parent, args.out.name, data)
        return {"out": str(args.out), "coverage": data["coverage"],
                "sha256": schema.digest(args.out.read_bytes())}, True
    if args.job == "improve":
        from .evolution import improve
        return improve(args)
    if args.job == "locate":
        from .window_service import project
        sample = survey.read(args.sample)
        return {**project(survey.read(args.surface), args.anchor, sample["expected"],
                          sample["observed"], sample["before"], sample["after"]), "replay": True}, True
    if args.job == "link":
        from .search import files
        data = files(args.dist, args.cards, [survey.read(p) for p in args.surface])
        args.out.mkdir(parents=True, exist_ok=False)
        for name, content in data.items():
            with (args.out / name).open("xb") as file:
                file.write(content)
        return {"out": str(args.out), "packages": len(data)-1, "masks": len(args.surface),
                "index_sha256": schema.digest(data["index.json"])}, True
    if args.job == "work":
        from .work import cycle
        return cycle(args)
    if args.job == "compare":
        result = competition.compare(args.out, args.capabilities, budget=args.budget,
                                     previous=args.previous, finder=args.finder)
        return result, bool(result["trials"]) and all(t["qualified"] for t in result["trials"])
    previous = survey.read(args.previous) if args.previous else None
    if args.job == "audit":
        result = survey.audit(args.dist, args.sites, previous)
    else:
        result = survey.scan(
            args.target, args.dist, previous,
            bridge=survey.bridge_index(survey.read(args.bridge)) if args.bridge else None,
            plans=plans(args.cards), manual=args.manual, maps=args.surface, introspection=args.dbus,
            cache=args.cache, fetch=args.fetch)
    ok = not result.get("errors")
    if not args.out:
        return result, ok
    args.out.parent.mkdir(parents=True, exist_ok=True)
    competition.write(args.out.parent, args.out.name, result)
    return {"target": result["target"], "counts": result["counts"], "open": len(result["open"]),
            "recheck": len(result["recheck"]), "removed": len(result["removed"]),
            "errors": result.get("errors", []), "out": str(args.out),
            "sha256": schema.digest(args.out.read_bytes())}, ok


def scout(args, library):
    """Autonomous inventory also discovers functions absent from an otherwise current card."""
    from . import robot, walk

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="survey-", dir=out))
    items = {i["card"]["id"]: i for i in walk.cards_in(Path("dist/macos"))}
    for item in library.cards("macos"):
        if "card" in item:
            items[item["card"]["id"]] = item
    result = []
    for app_id, provider in robot.PROVIDERS.items():
        path = Path(provider.bundle)
        if not path.is_dir():
            continue
        try:
            platform, listing, gaps, routes = survey.desktop(
                path, cache=out / path.stem.replace(" ", "-") / "cache", fetch=not args.offline)
            schema.need(listing["app"]["id"] == app_id, "unexpected installed identity")
            report = survey.desktop_report(platform, listing, gaps, routes, list(items.values()))
            competition.write(folder, app_id + ".json", report)
            result.append({"app": app_id, **report["counts"], "open": len(report["open"])})
        except (ValueError, KeyError, OSError, RuntimeError) as exc:
            result.append({"app": app_id, "error": str(exc)})
    return {"out": str(folder), "inventories": result, "new_trials": 0}, not any(
        "error" in row for row in result)
