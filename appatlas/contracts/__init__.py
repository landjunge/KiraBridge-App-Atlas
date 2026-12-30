"""Derive separate, JSON-serializable action contracts. No execution or proof promotion."""

from . import core, linux, macos, web, windows

PLATFORMS = {"macos": macos, "windows": windows, "linux": linux}


def desktop(card, action, meta, *, receipts=None):
    """From a desktop manifest, one action and its matching search companion entry or {}."""
    c = core.desktop_fields(card, action, meta)
    routes = action.get("routes", [])
    c["interfaces"] = [r["kind"] for r in routes]
    if len(routes) != 1:
        c["gaps"].append("route.ambiguous" if routes else "route.missing")
    elif card["platform"] == "macos" and routes[0]["kind"] == "cli":
        from .catalog import output
        macos.describe(c, card["app"]["id"], action, routes[0], output(card, action, receipts))
    elif card["platform"] in PLATFORMS:
        PLATFORMS[card["platform"]].describe(c, card["app"]["id"], action, routes[0])
    else:
        c["gaps"].append("platform.unsupported")
    return core.finish(c)


def website(site_id, function):
    """From the website identifier and one entry of site.export(...)[‘funktionen’]."""
    return core.finish(web.describe(site_id, function))
