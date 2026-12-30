"""Prepare one review-only map from supplied observations. No capture, installation or action."""

from . import site, surface, survey, window_service
from .schema import digest, ident, need

# Public, non-personal roles for a first map on a profile with no state definitions.
# Any new control stays protected until someone independently reviews the step.
_FIRST = ("feld.suche", "knopf.finden", "link.start", "knopf.zurueck", "auswahl.kategorie")


def _element(raw, anchor, meaning, *, protected=False):
    role = raw.get("art")
    need(role in surface.KINDS, "unknown role")
    box = window_service.numbers(raw.get("relativ"), 4)
    survey.project_relative([0, 0, 1, 1], box)
    # Copy no label, screen ID, path, HTML, page value, PID or absolute location.
    return {
        "id": anchor,
        "art": role,
        "name": anchor,
        "funktion": meaning,
        "wirkung": "freigabe" if protected else "bedienen",
        "relativ": box,
    }


def _website(draft, sample, sites):
    name, function = draft["target"].split("/", 1)
    loaded = site.load(name, sites)
    profile = loaded["site"]
    control = next(f for f in profile["funktionen"] if f["id"] == function)
    state_id = sample["state"]
    need(
        sample["host"] == profile["host"] and draft["step"] in control["ablauf"],
        "different website, function or state",
    )
    if control["zustaende"]:
        need(state_id in control["zustaende"], "state outside selected function")
        state = next(s for s in profile["zustaende"] if s["id"] == state_id)
    else:
        need(state_id == function, "unbound state")
        anchors = {
            s.split(".")[1]: s for s in _FIRST if any(e["id"] == s for e in sample["elements"])
        }
        need(len(anchors) >= 2, "need two public anchors for a new state")
        state = {
            "karte": "draft." + draft["subject"][:16],
            "anker": anchors,
            "bereiche": {k: [k] for k in anchors},
        }
    current = loaded["karten"].get(state["karte"])
    need(not current or digest(current) in draft["known_surfaces"], "different mask version")
    need(
        sample["before"] == sample["after"] and sample["hit_test"] is True,
        "page changed or no hit test",
    )
    from .navigation import opaque

    need(opaque(sample["before"]), "expected window, tab, document and viewport fingerprint")
    elements = []
    for meaning, symbol in state["anker"].items():
        # No guessing from row patterns or dynamic personal IDs.
        matched = site.one(symbol, sample["elements"])
        need(
            isinstance(matched, dict)
            and matched.get("bedienbar") is True
            and matched.get("im_bild") is True
            and matched.get("frei") is True
            and not any(
                matched.get(k) for k in ("teilweise", "verdeckt", "in_jeder_zeile", "gesperrt")
            ),
            "anchor not uniquely reachable",
        )
        anchor = ident(matched["id"], "public anchor")
        old = site.one(symbol, current["elemente"]) if current else None
        if anchor != symbol:
            # A wildcard is a selector, not permission to copy a private row/value.
            need(isinstance(old, dict) and old["id"] == anchor, "unreviewed public anchor")
        if not current:
            need(anchor.startswith(matched["art"] + "."), "new anchor has wrong role")
        need(not isinstance(old, dict) or old["art"] == matched["art"], "anchor role changed")
        # A new control cannot silently bypass a previously required approval.
        protected = (
            not isinstance(old, dict)
            or old["wirkung"] == "freigabe"
            or matched.get("wirkung") != "bedienen"
        )
        elements.append(_element(matched, anchor, meaning, protected=protected))
    need(not site.inspect(state, elements)["fehler"], "ambiguous map areas")
    return {
        "id": state["karte"],
        "version": current["version"] + 1 if current else 1,
        "flaeche": {"art": "website", "id": profile["host"], "name": name},
        "zustand": state["karte"],
        "elemente": elements,
    }


def _desktop(draft, sample, apps):
    card, action = draft["target"].split("/", 1)
    app = apps[card]
    expected, observed = sample["expected"], sample["observed"]
    need(
        expected["app_id"] == app and expected["platform"] == draft["platform"],
        "different desktop application",
    )
    state = observed["state"]
    need(
        state in ("main", "info", "editor", "settings", "document", "list", "details", "toolbar"),
        "unknown state needs a reviewed symbolic identifier",
    )
    anchor = sample["anchor"]
    need(anchor in (action, action.split(".")[-1]), "unreviewed desktop anchor")
    hits = [e for e in observed["elements"] if e["id"] == anchor]
    need(
        len(hits) == 1 and hits[0].get("wirkung") == "bedienen" and not hits[0].get("gesperrt"),
        "missing or protected anchor",
    )
    return {
        "id": "draft." + draft["subject"][:16],
        "version": 1,
        "flaeche": {"art": "fenster", "id": app, "name": card},
        "zustand": state,
        "elemente": [_element(hits[0], anchor, action)],
    }


def prepare(draft, sample, sites, apps):
    need(
        sample.get("direct_available") is False
        and all(sample.get(k) == draft[k] for k in ("binding", "subject", "environment")),
        "direct route unresolved or wrong attempt binding",
    )
    web = draft["platform"] == "web"
    info = _website(draft, sample, sites) if web else _desktop(draft, sample, apps)
    view = sample["view"]
    dimensions = {k: view[k] for k in ("breite", "hoehe", "dpr", "zoom")}
    need(min(window_service.numbers(list(dimensions.values()), 4)) > 0, "invalid viewport")
    card = surface.validate(
        {
            "format": surface.FORMAT,
            **info,
            "erfasst": "draft",
            "darstellung": {**dimensions, "bildschirm": None},
        }
    )
    if not web:
        expected = sample["expected"]
        need(
            [dimensions["breite"], dimensions["hoehe"]] == sample["observed"]["bounds"][2:],
            "wrong viewport",
        )
        projected = window_service.project(
            card, sample["anchor"], expected, sample["observed"], sample["before"], sample["after"]
        )
        need(
            projected.get("backing_scale", dimensions["dpr"]) == dimensions["dpr"],
            "display scale mismatch",
        )
    return card


def stage(nav, samples, sites, pairs):
    if not samples:
        return
    apps = {
        item["card"]["id"]: item["card"]["app"]["id"]
        for group in pairs.values()
        for item, _ in group
    }
    for sample in samples:
        need(
            isinstance(sample, dict)
            and isinstance(sample.get("attempt"), str)
            and sample["attempt"] in nav["drafts"],
            "no matching open gap",
        )
        draft = nav["drafts"][sample["attempt"]]
        try:
            candidate = prepare(draft, sample, sites, apps)
            need(
                "surface" not in draft or draft["surface"] == candidate,
                "different geometry for the same attempt",
            )
            draft["surface"] = candidate
        except (KeyError, AttributeError, TypeError, IndexError, StopIteration) as exc:
            from .schema import CardError

            raise CardError("incomplete surface observation") from exc
