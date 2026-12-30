"""Documentation-first function inventory with sources and honest coverage.

`kb-inventory/1`: every function starts as `documented`; only a passing native
receipt lets it count as `verified`.
"""

FORMAT = "kb-inventory/1"


def merge(app, parts, handbook=None):
    """Combine discovery results and hand-collected handbook entries by function id."""
    sources, functions = [], {}
    for part in [*parts, *([handbook] if handbook else [])]:
        sources += part["sources"]
        for f in part["functions"]:
            entry = functions.setdefault(f["id"], {**f, "sources": [], "state": "documented"})
            entry["sources"] = sorted({*entry["sources"], *f["sources"]})
            entry["state"] = f.get("state", entry["state"])
    return {"format": FORMAT, "app": app, "sources": sources,
            "functions": [functions[k] for k in sorted(functions)]}


def coverage(inventory, card=None, receipts=(), *, host=None):
    from . import status
    ids = {f["id"] for f in inventory["functions"]}

    if card and inventory["app"]["id"] != card["app"]["id"]:
        raise ValueError("inventory belongs to another app")
    actions = card["actions"] if card else []
    mapped = {a["id"] for a in actions}
    proven, carried = set(), set()
    if host and card and status.compatibility(card, host) == "ok":
        for action in actions:
            for route in action["routes"]:
                for proof in status.matching(card, action, route, receipts, host):
                    (carried if proof.get("carried") else proven).add(action["id"])
    # A scenario for one class does not prove all uses of the parent command.
    unreachable = {f["id"] for f in inventory["functions"] if f["state"] == "unreachable"}
    return {"total": len(ids), "verified": sorted(ids & proven),
            "mapped_unverified": sorted((ids & mapped) - proven - carried),
            "carried": sorted((ids & carried) - proven),
            "unreachable": sorted(unreachable),
            "open": len(ids - mapped - proven - unreachable),
            "not_in_inventory": sorted(mapped - ids),
            "handbook_read": any(s["kind"] == "handbook" for s in inventory["sources"])}


def diff(old, new):
    """What to re-check after an app update."""
    a = {f["id"]: f for f in old["functions"]}
    b = {f["id"]: f for f in new["functions"]}
    changed_app = old["app"] != new["app"]
    return {"app_changed": changed_app,
            "added": sorted(set(b) - set(a)), "removed": sorted(set(a) - set(b)),
            "changed": sorted(k for k in set(a) & set(b)
                              if a[k] != b[k]),
            "recheck": sorted(k for k in b if changed_app or b[k] != a.get(k))}


def gaps_by_source(listing, cards):
    """Match exact functions and flag possible routes for review, never infer test success."""
    import re

    def terms(value):
        words = re.sub(r"([a-z])([A-Z])", r"\1 \2", value)
        return set(re.findall(r"[a-z]+", words.lower())) - {"intent", "link", "action", "to"}

    actions = {}
    for card in cards:
        if card["app"]["id"].casefold() != listing["app"]["id"].casefold():
            continue
        for action in card["actions"]:
            key = card["id"] + "/" + action["id"]
            actions[key] = (action["id"], terms(action.get("capability", "") + " " + action["id"]))
    result = []
    for function in listing["functions"]:
        fid = function["id"]
        exact = [k for k, (aid, _) in actions.items() if fid == aid]
        words = terms(function["title"])
        related = [k for k, (_, tokens) in actions.items()
                   if len(words) >= 2 and words <= tokens and k not in exact]
        result.append({"function": fid, "title": function["title"], "sources": function["sources"],
                       "mapped": sorted(exact), "review": sorted(related)})
    return result
