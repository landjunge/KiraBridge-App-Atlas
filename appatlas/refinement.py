"""Advisory card layer. No receipt, command or permission is produced here."""

import math
import re
import statistics
from collections import defaultdict

from . import contracts
from .schema import digest, need

FORMAT = "kb-action-contract/1"
INDEX = "kb-discovery-delta/1"
FLAG = {
    "uncertain": "reconcile_before_retry",
    "wrong_target": "check_identity_and_scope",
    "mismatch": "check_postcondition",
    "ambiguous": "disambiguate_target",
    "unavailable": "check_prerequisites",
    "slow": "repeat_timed_comparison",
    "wrong_hit": "review_search_confusion",
    "miss": "expand_search_tests",
    "mask_miss": "check_discovery_and_live_anchor",
}
SHA = re.compile("[0-9a-f]{64}")
# Controlled domain vocabulary. A query may select an expression for a known
# subject. It can never contribute free text, arguments, URLs or new commands.
VOCABULARY = {
    "macos.com.apple.finder/get.file.size": ["Nutzdatenlänge", "Dateilänge", "logical length"],
    "macos.com.apple.finder/get.file.physical-size": [
        "Plattenbelegung",
        "Speicherbedarf",
        "allocated bytes",
        "disk allocation",
    ],
    "macos.com.apple.notes.text/append": ["Nachtrag", "anhängen", "postscript"],
    "macos.com.apple.notes.text/attachments": ["Beilagen", "enclosures"],
    "macos.com.apple.reminders/get.reminder.allday-due-date": [
        "Fälligkeitstag",
        "calendar day",
        "Fälligkeitsdatum ohne Uhrzeit",
    ],
    "macos.com.apple.logic10.project/sample-rate": ["Abtastfrequenz", "sampling frequency", "kHz"],
    "macos.com.apple.photos.photokit/album-assets": ["Albumfotos", "album pictures"],
    "macos.com.apple.safari.tabs/select": ["Tabwechsel", "foreground"],
    "windows.microsoft.windowscalculator/math.subtract": ["Restbetrag", "verbleibend", "remainder"],
    "windows.microsoft.windowscalculator/math.reciprocal": ["Multiplikationsinverse", "reciprocal"],
    "windows.microsoft.windows.explorer/folder.list": [
        "Ordnerinhalt",
        "Verzeichnisinhalt",
        "directory listing",
    ],
    "windows.microsoft.windowsnotepad/file.read_text": ["Textinhalt", "Dateiinhalt", "plaintext"],
    "windows.microsoft.paint/image.flip_horizontal": ["seitenverkehrt", "sideways mirror"],
    "windows.microsoft.paint/image.rotate_right": ["Rechtsdrehung", "clockwise"],
    "github/github.stand": ["Betriebsstörung", "Systemausfall", "downtime"],
    "kleinanzeigen/anzeigen.reservieren": ["zurücklegen", "vormerken"],
    "ebay/ebay.uebung": ["Biettraining", "practice bidding"],
}


def record(key, platform, source, body):
    # The description and any new lexical cues participate in invalidation too.
    return {
        "format": FORMAT,
        "key": key,
        "platform": platform,
        "source": source,
        "binding": digest([FORMAT, key, platform, source, body, VOCABULARY.get(key, [])]),
        "contract": body,
    }


def desktop(item, doc):
    from .schema import action_digest

    card, action, meta = item["card"], doc["action"], doc["entry"]
    key = card["id"] + "/" + action["id"]
    source = {
        "package": item["sha256"],
        "metadata": digest(meta),
        "routes": {r["id"]: action_digest(card, action, r) for r in action["routes"]},
    }
    body = contracts.desktop(card, action, meta, receipts=item.get("receipts"))
    return record(key, card["platform"], source, body)


def website(entry):
    site = entry["website"]
    fn = {
        k: entry[k]
        for k in ("id", "titel", "worte", "wirkung", "ablauf", "hinweis", "masken")
        if k in entry
    }
    return record(
        site + "/" + fn["id"], "web", {"function": digest([site, fn])}, contracts.website(site, fn)
    )


def vocabulary(row):
    return set(VOCABULARY.get(row["key"], [])) | {
        s
        for s in row["contract"]["terms"]
        if isinstance(s, str)
        and re.fullmatch(r"[^\W\d_]+(?:[ -][^\W\d_]+){0,4}", s)
        and 3 <= len(s) <= 64
    }


def overlay(row, changes):
    """Treat the optional local file as untrusted. Rebuild all semantics from installed code."""
    patch = changes.get(row["key"])
    if not isinstance(patch, dict) or patch.get("binding") != row["binding"]:
        return [], []
    terms, warnings = patch.get("terms"), patch.get("warnings")
    if not (
        isinstance(terms, list)
        and isinstance(warnings, list)
        and all(isinstance(s, str) for s in terms + warnings)
        and set(terms) <= vocabulary(row)
        and set(warnings) <= set(FLAG.values())
    ):
        return [], []
    return sorted(set(terms)), sorted(set(warnings))


def alerts(rows, previous, batch):
    """Import only negative, explicit execution signals from the same package and route."""
    need(previous and isinstance(batch, list), "alerts require a previous cycle and a list")
    subjects = defaultdict(list)
    for key, row in previous["rows"].items():
        source = row["source"]
        for route in source.get("routes", {}).values():
            subjects[digest([source["package"], route])].append(key)
    for item in batch:
        need(
            isinstance(item, dict) and set(item) == {"alert", "environment"},
            "expected only alert and environment",
        )
        a = item["alert"]
        need(
            isinstance(a, dict)
            and set(a) == {"format", "attempt", "reason", "subject"}
            and a["format"] == "kb-action-alert/1"
            and a["reason"] in ("reply_only", "not_confirmed")
            and isinstance(a["subject"], str)
            and len(subjects.get(a["subject"], [])) == 1,
            "unknown, ambiguous or malformed action alert",
        )
        (key,) = subjects[a["subject"]]
        row = previous["rows"][key]
        need(
            row["contract"]["effect"] in ("write", "destructive")
            and rows.get(key, {}).get("binding") == row["binding"],
            "stale or non-write alert",
        )
        yield event(
            row["binding"],
            a["attempt"],
            "uncertain",
            item["environment"],
            readback=digest(a),
            subject=a["subject"],
        )


def readbacks(rows, batch):
    """Reduce independent postcondition checks to observations, never to receipts."""
    need(isinstance(batch, list), "expected a list of readbacks")
    current = {row["binding"]: row["contract"]["verification"]["after"] for row in rows.values()}
    for data in batch:
        need(
            isinstance(data, dict)
            and set(data) - {"resolves"}
            == {"binding", "attempt", "environment", "independent", "checks"},
            "unexpected readback fields",
        )
        binding, checks = data["binding"], data["checks"]
        need(isinstance(binding, str) and binding in current, "unknown or stale readback binding")
        required = set(current[binding])
        need(
            type(data["independent"]) is bool
            and isinstance(checks, dict)
            and checks.keys() <= required
            and all(type(v) is bool for v in checks.values()),
            "expected only boolean checks from this contract",
        )
        outcome = "uncertain"
        if False in checks.values():
            outcome = "mismatch"
        elif data["independent"] and required and checks.keys() == required:
            outcome = "observed"
        if "resolves" in data:
            need(outcome == "observed", "reconciliation requires all independent checks")
            outcome = "reconciled"
        yield event(
            binding,
            data["attempt"],
            outcome,
            data["environment"],
            readback=digest([data["independent"], checks]),
            resolves=data.get("resolves"),
        )


def event(
    binding,
    attempt,
    outcome,
    environment,
    *,
    elapsed_ms=None,
    resolves=None,
    readback=None,
    subject=None,
):
    """Explicit observation input. Use an opaque attempt id, not a hash of the query."""
    need(
        all(isinstance(x, str) and SHA.fullmatch(x) for x in (binding, attempt, environment)),
        "expected a binding, opaque attempt id and environment digest",
    )
    need(
        isinstance(outcome, str) and outcome in {*FLAG, "observed", "reconciled"}, "invalid outcome"
    )
    data = {"binding": binding, "attempt": attempt, "outcome": outcome, "environment": environment}
    if readback is not None:
        need(
            outcome in {"observed", "uncertain", "mismatch", "reconciled"}
            and isinstance(readback, str)
            and SHA.fullmatch(readback),
            "invalid check digest",
        )
        data["readback"] = readback
    if subject is not None:
        need(
            outcome == "uncertain"
            and readback
            and isinstance(subject, str)
            and SHA.fullmatch(subject),
            "invalid execution subject",
        )
        data["subject"] = subject
    if elapsed_ms is not None:
        need(type(elapsed_ms) in (float, int) and 0 < elapsed_ms <= 86_400_000, "invalid duration")
        data["elapsed_ms"] = elapsed_ms
    if outcome == "reconciled":
        need(
            isinstance(resolves, str) and SHA.fullmatch(resolves) and resolves != attempt,
            "expected an earlier observation",
        )
        data["resolves"] = resolves
    else:
        need(resolves is None, "only reconciliation can close an observation")
    return data


def accumulate(rows, previous, incoming):
    """Deduplicate by attempt across batches. Partial or superseded subjects remain historical."""
    seen, closed = {}, set()
    grouped = defaultdict(lambda: defaultdict(list))
    bindings = {r["binding"]: k for k, r in rows.items()}
    for batch in (previous, incoming):
        need(isinstance(batch, list), "expected an observation list")
        for raw in batch:
            need(
                isinstance(raw, dict)
                and set(raw)
                <= {
                    "binding",
                    "attempt",
                    "environment",
                    "outcome",
                    "elapsed_ms",
                    "resolves",
                    "readback",
                    "subject",
                }
                and {"binding", "attempt", "environment", "outcome"} <= set(raw),
                "unexpected observation data",
            )
            e = event(**raw)
            need(e == raw, "non-canonical observation")
            key = e["attempt"]
            if key in seen:
                need(seen[key] == e, "conflicting outcome for one attempt")
                continue
            if "resolves" in e:
                target = seen.get(e["resolves"])
                need(
                    target
                    and target["outcome"] in FLAG
                    and e["resolves"] not in closed
                    and all(target[k] == e[k] for k in ("binding", "environment")),
                    "reconcile the original subject and environment",
                )
                closed.add(e["resolves"])
            seen[key] = e
            if e["binding"] in bindings:
                action = bindings[e["binding"]]
                if "subject" in e:
                    source = rows[action]["source"]
                    need(
                        sum(
                            digest([source["package"], r]) == e["subject"]
                            for r in source.get("routes", {}).values()
                        )
                        == 1,
                        "wrong execution route",
                    )
                grouped[action][e["environment"]].append(e)
    for key, environments in grouped.items():
        reports, warnings = {}, set()
        for env, events in environments.items():
            active = [e for e in events if e["outcome"] in FLAG and e["attempt"] not in closed]
            warnings.update(FLAG[e["outcome"]] for e in active)
            times = sorted(
                e["elapsed_ms"] for e in events if e["outcome"] == "observed" and "elapsed_ms" in e
            )
            report = {
                "observations": len(events),
                "open": [e["attempt"] for e in active],
                "durations": len(times),
            }
            if any("subject" in e for e in active):
                source = rows[key]["source"]
                routes = {digest([source["package"], v]): k for k, v in source["routes"].items()}
                report["open_routes"] = {
                    e["attempt"]: routes[e["subject"]] for e in active if "subject" in e
                }
            if times:
                report.update(
                    p50_ms=statistics.median(times), p95_ms=times[math.ceil(0.95 * len(times)) - 1]
                )
            reports[env] = report
        rows[key].update(experience=reports, warnings=sorted(warnings))
    return list(seen.values()), sum(e["binding"] not in bindings for e in seen.values())
