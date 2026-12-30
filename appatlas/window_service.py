"""Join a current control inspection to two Window Service reads. No input events."""

import math

from . import survey
from .schema import digest, need


def numbers(values, count):
    need(
        isinstance(values, (list, tuple))
        and len(values) == count
        and all(type(x) in (float, int) and -1e12 < x < 1e12 and math.isfinite(x) for x in values),
        "invalid coordinates",
    )
    return list(values)


def bounds(value):
    need(isinstance(value, dict), "missing window dimensions")
    keys = ("x", "y", "width", "height")
    if "X" in value:
        keys = tuple(k.title() for k in keys)
    rect = numbers([value.get(k) for k in keys], 4)
    need(min(rect[2:]) > 0, "empty rectangle")
    return rect


def contains(rect, point):
    x, y, w, h = rect
    return x <= point[0] < x + w and y <= point[1] < y + h


def payload(response):
    need(isinstance(response, dict) and "error" not in response
         and response.get("success", True) is True, "window service failed")
    data = response.get("result", response)
    need(isinstance(data, dict) and "error" not in data and data.get("success", True) is True,
         "no usable window data")
    return data


def rows(data):
    need(not ("windows" in data and "window" in data), "ambiguous window response")
    if "windows" not in data:
        row = data.get("window", data)
        need(isinstance(row, dict), "invalid window")
        return [row]
    found = data["windows"]
    need(
        isinstance(found, list)
        and data.get("truncated") is False
        and data.get("offset", 0) == 0
        and data.get("total", len(found)) == len(found)
        and all(isinstance(row, dict) for row in found),
        "incomplete window list",
    )
    return found


def frame(expected, data, *, require_active=False):
    """Reading a frame can include a non-activating panel. Resolving a control cannot."""
    platform = expected.get("platform", "macos")
    ident, pid, start = (expected.get(k) for k in ("window_id", "pid", "started"))
    if platform == "windows":
        target = {
            "hwnd": ident,
            "pid": pid,
            "process_created_100ns": start,
            "thread_id": expected.get("thread_id"),
        }
        need(
            all(
                isinstance(v, str)
                and v.isascii()
                and v.isdecimal()
                and not v.startswith("0")
                and len(v) <= 20
                for v in target.values()
            ),
            "invalid Windows identity",
        )
        inventory = rows(data)
        matches = [r for r in inventory if r.get("target") == target]
        need(
            len(matches) == 1 and sum(r.get("foreground") is True for r in inventory) == 1
            and data.get("coordinate_space") == "physical_screen_pixels"
            and matches[0].get("coordinate_space", "physical_screen_pixels") == "physical_screen_pixels",
            "unknown Windows target or units",
        )
        row = matches[0]
        need(
            row.get("foreground") is True
            and row.get("visible") is True
            and row.get("minimized") is False,
            "window not available",
        )
        return bounds(row.get("rect")), target, "physical_screen_pixels"
    need(platform in ("macos", "linux"), "unknown window service")
    need(
        type(pid) is int
        and pid > 0
        and type(ident) is int
        and ident > 0
        and isinstance(start, str)
        and start.strip(),
        "invalid process identity",
    )
    matches = [r for r in rows(data) if r.get("window_id") == ident]
    need(len(matches) == 1, "window missing or ambiguous")
    row = matches[0]
    need(
        row.get("owner_pid") == pid
        and type(row.get("owner_pid")) is int and type(row.get("window_id")) is int
        and (not require_active or row.get("owner_active", True) is True)
        and row.get("application_start") == start
        and row.get("on_screen") is True
        and row.get("layer") == 0
        and row.get("revision"),
        "window identity or visibility changed",
    )
    if platform == "linux":
        need(data.get("coordinate_space") == "compositor_logical"
             and row.get("coordinate_space", "compositor_logical") == "compositor_logical",
             "unknown compositor units")
        for field in ("seat", "session"):
            if field in expected:
                need(isinstance(expected[field], str) and expected[field].strip()
                     and data.get(field) == expected[field], "Linux desktop session changed")
    else:
        need(data.get("coordinate_space", "points") == "points"
             and row.get("coordinate_space", "points") == "points", "unexpected macOS units")
    if row.get("owner_bundle_id"):
        need(row["owner_bundle_id"] == expected["app_id"], "window owned by another app")
    return (
        bounds(row.get("bounds")),
        row["revision"],
        ("points" if platform == "macos" else "compositor_logical"),
    )


def project(card, anchor, expected, observed, before, after):
    """Only live relative geometry is used. A resize can change the layout itself."""
    first, last = payload(before), payload(after)
    rect, revision, unit = frame(expected, first, require_active=True)
    need(
        frame(expected, last, require_active=True) == (rect, revision, unit)
        and first.get("displays") == last.get("displays"),
        "window or display layout changed",
    )
    need(
        numbers(observed.get("bounds"), 4) == rect and observed.get("state") == card["zustand"],
        "control snapshot is from another layout",
    )
    if expected.get("platform") == "windows":
        need(observed.get("thread_id") == expected["thread_id"], "window thread changed")
    if "sha256" in expected:
        need(digest(card) == expected["sha256"], "surface revision mismatch")
    hits = [e for e in observed["elements"] if e["id"] == anchor]
    need(len(hits) == 1 and hits[0].get("frei") is True, "control ambiguous or covered")
    numbers(hits[0].get("relativ"), 4)
    control = survey.window_anchor(card, anchor, expected, observed)
    return {
        "surface": card["id"],
        "version": card["version"],
        "anchor": anchor,
        **geometry(control, first, last, unit),
        "effect_attempted": False,
    }


def geometry(control, first, last, unit):
    """Report a resolved rectangle in its native global space and its display-local backing."""
    x, y, w, h = numbers(control, 4)
    center = [x + w / 2, y + h / 2]
    result = {"rect": [x, y, w, h], "center": center, "unit": unit}
    if unit == "physical_screen_pixels":
        return result  # UIA and Window Service already use physical screen pixels.
    inventory = first.get("displays")
    need(isinstance(inventory, list) and all(isinstance(d, dict) for d in inventory),
         "display inventory missing")
    displays = [d for d in inventory if contains(bounds(d.get("bounds")), center)]
    need(
        len(displays) == 1 and displays[0].get("display_id") is not None,
        "control outside displays or display ambiguous",
    )
    display = displays[0]
    need(sum(d.get("display_id") == display["display_id"] for d in inventory) == 1,
         "duplicate display identity")
    result["display_id"] = display["display_id"]
    for row in rows(first) + rows(last):
        if row.get("on_screen") is True and row.get("layer", 0) > 0:
            need(not contains(bounds(row["bounds"]), center), "higher layer covers control")
    scale = display.get("backing_scale")
    if scale is not None:
        need(0 < numbers([scale], 1)[0] <= 16, "invalid backing scale")
        left, top, _, _ = bounds(display["bounds"])
        result.update(
            backing_scale=scale,
            display_backing_pixels=[(center[0] - left) * scale, (center[1] - top) * scale],
        )
    return result


def resolve(card, anchor, expected, read_windows, read_controls):
    """The callbacks belong to one device session and perform reads only."""
    first = read_windows()
    frame(expected, payload(first), require_active=True)
    observed = read_controls()
    return project(card, anchor, expected, observed, first, read_windows())
