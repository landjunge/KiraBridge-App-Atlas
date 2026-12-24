"""Carry existing native evidence over to newer execution code, visibly.

A receipt keeps what it proved, with which code and when. "carried" adds which code it now
also counts for, and why. Only use it when the change cannot alter what the route does; test
new, failed or functionally changed routes instead. The reason is part of the package.
"""

from datetime import datetime, timezone

from . import execpath, jxa, package, status


def carry(data, extra, reason):
    """data: {"card", "receipts"}; extra: further such results whose actions and receipts win.
    Returns the merged package bytes, every Apple event receipt carried to the current code."""
    if not reason.strip():
        raise ValueError("a reason is required")
    card = data["card"]
    actions = {a["id"]: a for a in card["actions"]}
    receipts = {(r["action"], r["route"]): r for r in data["receipts"]}
    for item in extra:
        actions.update({a["id"]: a for a in item["card"]["actions"]})
        receipts.update({(r["action"], r["route"]): r for r in item["receipts"]})
    card = {**card, "actions": [actions[k] for k in sorted(actions)]}
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    result = []
    for (action_id, route_id), receipt in sorted(receipts.items()):
        route = next(r for r in actions[action_id]["routes"] if r["id"] == route_id)
        current = execpath.fingerprint(route["kind"], *status.apple_app(card, route))
        proven = receipt.get("carried") or receipt
        if route["kind"] == "apple_event" and (
                proven.get("path") != current
                or (proven.get("adapter") or {}).get("sha256", proven.get("adapter"))
                != jxa.fingerprint()):
            receipt = {**receipt, "carried": {"path": current, "adapter": jxa.fingerprint(),
                                              "reason": reason, "utc": now}}
        result.append(receipt)
    return package.build(card, result)
