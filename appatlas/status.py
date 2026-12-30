"""Status is computed from receipts and host facts. A package cannot declare it."""

import math
from datetime import datetime

from . import execpath, schema

MIN_REPEATS = 5
MIN_VARIANTS = 3
REQUIRED = ("positive", "negative", "control_unchanged")
GUI_REQUIRED = ("wrong_window", "restart", "layout_change")
# Routes that act on a window. CLI and Apple events address files and objects directly.
GUI_KINDS = ("hotkey", "menu", "accessibility", "visual")
# "tested_once": every case passed, but in fewer than MIN_REPEATS runs.
ORDER = ("blocked", "incompatible", "recheck", "unverified", "carried", "tested_once", "reported",
         "native_verified", "approved")


def compatibility(card, host):
    """host: platform, arch, locale, app_id, version, build."""
    if card["platform"] != host["platform"] or card["app"]["id"] != host["app_id"]:
        return "incompatible"
    if host["arch"] not in card["compat"]["archs"]:
        return "incompatible"
    if host["locale"] not in card["compat"]["locales"]:
        return "incompatible"
    exact = {"version": host["version"], "build": host["build"]} in card["compat"]["builds"]
    return "ok" if exact else "recheck"


def adapter_values(receipt):
    """Every recorded value for the adapter code this receipt counts for. Format 2 stores the
    library's execution fingerprint as sha256 and the digest over its files beside it."""
    used, carried = receipt.get("adapter") or {}, receipt.get("carried") or {}
    return [v for v in (used.get("sha256"), used.get("files"), carried.get("adapter"),
                        carried.get("files")) if v]


def apple_app(card, route):
    """What execpath.fingerprint needs besides the route kind."""
    if route["kind"] == "cli":
        return (route["tool"],)
    if route["kind"] == "adapter":
        return (route["adapter"],)
    return (card["app"]["id"],) if route["kind"] == "apple_event" else ()


def covers(receipt, key, current):
    """Proven with this code, or carried over to it by a recorded maintainer decision."""
    carried = receipt.get("carried") or {}
    return current in (receipt.get(key), carried.get(key))


def bound(receipt, card, action, route, host, mode):
    """Match the subject before looking at success. Failed attempts also have a subject."""
    try:
        if receipt["format"] != "kb-receipt/1" or receipt["mode"] != mode:
            return False
        if (receipt.get("action", action["id"]) != action["id"]
                or receipt.get("route", route["id"]) != route["id"]
                or receipt["digest"] != schema.action_digest(card, action, route)):
            return False
        for key in ("build", "arch", "locale", "platform", "version", "os"):
            if key in host and receipt["host"].get(key) != host[key]:
                return False
        if not all(key in host for key in ("build", "arch", "locale")):
            return False
        if route["kind"] == "apple_event" and host.get("adapter") not in adapter_values(receipt):
            return False
        if (route["kind"] == "adapter"
                and host.get("adapters", {}).get(route["adapter"]) not in adapter_values(receipt)):
            return False
        moved = receipt.get("carried")
        if moved and not (isinstance(moved.get("reason"), str) and moved["reason"].strip()):
            return False
        return card.get("format") != schema.FORMAT_2 or covers(
            receipt, "path", execpath.fingerprint(route["kind"], *apple_app(card, route)))
    except (KeyError, TypeError, AttributeError):
        return False


def passes(receipt, card, action, route, host, mode, once=False):
    if not bound(receipt, card, action, route, host, mode):
        return False
    required = REQUIRED + (GUI_REQUIRED if route["kind"] in GUI_KINDS else ())
    runs, variants, cases = receipt.get("runs"), receipt.get("variants"), receipt.get("cases")
    return (type(runs) is int and type(receipt.get("passed")) is int
            and runs == receipt["passed"] and runs >= (1 if once else MIN_REPEATS)
            and isinstance(cases, dict) and all(cases.get(k) == "pass" for k in required)
            and all(value == "pass" for value in cases.values())
            and (card.get("format") != schema.FORMAT_2 or
                 (type(variants) is int and (1 if once else MIN_VARIANTS) <= variants <= runs)))


def instant(proof):
    try:
        return datetime.fromisoformat(proof["utc"]).timestamp()
    except (KeyError, ValueError, TypeError, OverflowError, OSError):
        return 0


def matching(card, action, route, receipts, host, mode="native"):
    """Retain history, but a failed or uncertain run supersedes earlier successes."""
    relevant = [r for r in receipts if bound(r, card, action, route, host, mode)]
    good = [r for r in relevant if passes(r, card, action, route, host, mode, once=True)]
    cutoff = max((instant(r) for r in relevant if r not in good), default=-math.inf)
    return sorted((r for r in good if instant(r) > cutoff), key=lambda r: (
        not r.get("carried"), passes(r, card, action, route, host, mode), instant(r),
        schema.digest(r)), reverse=True)


def route_status(card, action, route, receipts, host, revoked=False, trusted=False):
    """trusted: the package digest is listed in a signature-checked catalog."""
    if revoked:
        return "blocked"
    state = compatibility(card, host)
    if state != "ok":
        return state
    best = matching(card, action, route, receipts, host)
    if not best:
        return "unverified"
    if best[0].get("carried"):
        return "carried"
    if not passes(best[0], card, action, route, host, "native"):
        return "tested_once"
    if not trusted:
        return "reported"
    bridge = matching(card, action, route, receipts, host, "kirabridge")
    if (not bridge or bridge[0].get("carried")
            or not passes(bridge[0], card, action, route, host, "kirabridge")):
        return "native_verified"
    return "approved"


def missing_evidence(card, receipts):
    """Actions without a native receipt that passed at least once for a declared build, arch
    and language."""
    hosts = [{**build, "arch": arch, "locale": lang} for build in card["compat"]["builds"]
             for arch in card["compat"]["archs"] for lang in card["compat"]["locales"]]
    by_digest = {}
    for r in receipts:
        if isinstance(r, dict) and isinstance(r.get("digest"), str):
            by_digest.setdefault(r["digest"], []).append(r)

    def proven(action):
        for route in action["routes"]:
            group = by_digest.get(schema.action_digest(card, action, route), [])
            if not group:
                continue
            # Keep hosts and implementations separate, but always judge the
            # entire matching history, including later failures or uncertainty.
            codes = {None}
            if route["kind"] in {"adapter", "apple_event"}:
                codes = {r["adapter"]["sha256"] for r in group
                         if isinstance(r.get("adapter"), dict)
                         and isinstance(r["adapter"].get("sha256"), str)}
            for host in hosts:
                for code in codes:
                    target = {**host, "adapter": code, "adapters": {route.get("adapter"): code}}
                    if matching(card, action, route, group, target):
                        return True
        return False

    return [a["id"] for a in card["actions"] if not proven(a)]


def rank(card, action, receipts, host, **trust):
    """Best usable routes first: status, then reliability, p95, CPU, memory."""
    rows = []
    for route in action["routes"]:
        state = route_status(card, action, route, receipts, host, **trust)
        best = matching(card, action, route, receipts, host)
        metrics = best[0].get("metrics") if best else None
        metrics = metrics if isinstance(metrics, dict) else {}
        numbers = {k: metrics[k] for k in ("p50_ms", "p95_ms", "cpu_ms", "max_rss_kb")
                   if type(metrics.get(k)) in (int, float)
                   and 0 <= metrics[k] < math.inf}
        rows.append({"route": route["id"], "kind": route["kind"], "status": state,
                     "runs": best[0]["runs"] if best else 0,
                     "carried": bool(best and best[0].get("carried")),
                     "ack_reliable": bool(best and best[0].get("ack_reliable") is True),
                     **numbers})
    big = float("inf")
    # Beyond the required repeats, more runs say nothing about which route is better.
    rows.sort(key=lambda r: (r["status"] in ORDER[:4], not r["ack_reliable"],
                             r["carried"], -ORDER.index(r["status"]), r.get("p95_ms", big),
                             r.get("cpu_ms", big), r.get("max_rss_kb", big)))
    return rows
