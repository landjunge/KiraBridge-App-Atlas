"""One offline work cycle. Discover, associate, try isolated scenarios, retain open questions."""

from pathlib import Path

from . import competition, robot, schema, survey


def signature(platform, app_id, action, route):
    """Match reviewed implementations even across renamed parameters or capabilities.

    This is only an association. Neither commands nor evidence are taken from the match.
    """
    roles = survey.file_roles(action["params"])

    def rename(value):
        if isinstance(value, dict):
            return {k: rename(v) for k, v in value.items()}
        if isinstance(value, list):
            return [rename(v) for v in value]
        if isinstance(value, str):
            return schema.PLACEHOLDER.sub(lambda m: "{" + roles[m[1]] + "}", value)
        return value

    return schema.digest([platform, app_id, action.get("effect"), action.get("on_existing"),
                          {roles[k]: v for k, v in action["params"].items()},
                          rename({k: v for k, v in route.items() if k != "id"})])


def associate(rows, host, finder):
    """Group archive routes by their observable result on the current system only."""
    matches = {}
    for row in rows:
        if row.get("platform") != host["platform"] or row.get("state") == "blocked":
            continue
        key = signature(row["platform"], row["app_id"], row, row["way"])
        matches.setdefault(key, []).append(row["key"])
    groups = {}
    for capability, (_, _, platforms) in competition.SCENARIOS.items():
        if host["platform"] not in platforms:
            continue
        group = {}
        for card in competition.candidates(capability, host, finder):
            action = card["actions"][0]
            key = signature(card["platform"], card["app"]["id"], action, action["routes"][0])
            group[card["id"]] = sorted(matches.get(key, []))
        # Also investigate new implementations such as Linux where no archive exists yet.
        groups[capability] = group
    return groups


def baseline(directory):
    if not directory:
        return None, None
    if (directory / "comparison.json").is_file():
        return None, directory
    summary = survey.read(directory / "work.json")
    schema.need(summary["format"] == "kb-work/1" and not summary["uncertain"],
                "incomplete or uncertain work requires reconciliation")
    return directory, directory / "trials" if summary["compared"] else None


def installed_targets(platform, explicit, all_installs):
    schema.need(not (explicit and all_installs), "choose explicit paths or --installed")
    if explicit:
        return {p.resolve(): None for p in explicit}
    if not all_installs and platform == "macos":
        return {Path(p.bundle).resolve(): None for p in robot.PROVIDERS.values()
                if Path(p.bundle).is_dir()}
    try:
        from kirabridge_app_adapters.installs import installs
    except ImportError as exc:
        raise schema.CardError("installed inventory requires App Adapters or explicit paths") from exc
    return {Path(i.path).resolve(): i for i in installs()}


def cycle(args):
    """Operate only on generated fixtures. All inventories and prior receipts are read-only."""
    prior, trials = baseline(args.previous)
    host = competition.local_host()
    schema.need(1 <= args.budget <= 256, "budget must be 1..256")
    schema.need(not args.finder or host["platform"] == "macos", "Finder requires macOS")
    bridge = survey.bridge_index(survey.read(args.bridge)) if args.bridge else None
    targets = installed_targets(host["platform"], args.targets, args.installed)
    out = args.out
    out.mkdir(parents=True, exist_ok=False)
    catalog = []
    audit = survey.audit(args.dist, args.sites, survey.read(prior / "audit.json") if prior else None,
                         catalog=catalog)
    alternatives = survey.alternative_index(catalog)
    competition.write(out, "audit.json", audit)
    summary = {"format": "kb-work/1", "archive": audit["counts"], "open": len(audit["open"]),
               "recheck": len(audit["recheck"]), "removed": audit["removed"], "inventories": [],
               "errors": list(audit["errors"]), "compared": False, "uncertain": False,
               "new_trials": 0, "installed": False}
    for path, installation in targets.items():
        name = "inventory-" + schema.digest(str(path)) + ".json"
        before = prior / name if prior else None
        try:
            report = survey.scan(path, args.dist, survey.read(before) if before and before.exists()
                                 else None, bridge=bridge, fetch=False,
                                 installation=installation, catalog=catalog, alternatives=alternatives,
                                 cache=args.cache / path.stem.replace(" ", "-") / "cache")
            competition.write(out, name, report)
            summary["inventories"].append({"target": report["target"], "file": name,
                                           "counts": report["counts"], "open": len(report["open"]),
                                           "removed": report["removed"], "recheck": len(report["recheck"])})
        except (ValueError, KeyError, OSError, RuntimeError) as exc:
            summary["errors"].append({"file": path.name, "reason": str(exc)})
    previous_names = {r["file"]: r["target"] for r in survey.read(
        prior / "work.json")["inventories"]} if prior else {}
    summary["not_observed"] = [previous_names[k] for k in sorted(
        previous_names.keys() - {r["file"] for r in summary["inventories"]})]
    if summary["errors"]:
        # A partial inventory is still useful. Do not lose a known comparison baseline.
        competition.write(out, "incomplete.json", summary)
        return summary, False
    groups = associate(audit["rows"], host, args.finder)
    result = competition.compare(out / "trials", list(groups), budget=args.budget,
                                 previous=trials, finder=args.finder)
    summary.update(compared=True, uncertain=result["uncertain"], new_trials=result["spent"],
                   decisions=result["decisions"], archive_matches=groups,
                   unregistered=[k for group in groups.values() for k, matches in group.items()
                                 if not matches])
    # Even a successful comparison does not certify any of the archived actions.
    summary["pending"] = [r["id"] for r in result["trials"] if not r["qualified"]]
    competition.write(out, "work.json", summary)
    return summary, not summary["pending"]
