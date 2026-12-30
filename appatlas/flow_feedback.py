"""Convert paired fixture measurements to bounded discovery observations only."""

from .refinement import SHA, event
from .schema import digest, need


def observations(report, baseline):
    """The pre-run snapshot supplies immutable bindings, never today's catalog.

    Each event measures *locating* a step. No UI or CLI proof, user content, whole
    flow duration, or failure of the visual comparator becomes a card measurement.
    """
    need(
        baseline
        and report["format"] == "kb-flow-benchmark/1"
        and report["protocol"] == "paired-layouts-one-reobserve/1",
        "flow input requires its pre-run contract snapshot",
    )
    repeats = report["repeats"]
    need(type(repeats) is int and 1 <= repeats <= 100, "invalid repeat count")
    for kind, group in report["groups"].items():
        need(
            kind in ("desktop", "web")
            and group["closed"] is True
            and SHA.fullmatch(group["suite"]),
            "unfinished flow",
        )
        cases = {case["id"]: case for case in group["cases"]}
        need(len(cases) == len(group["cases"]) == 10, "missing or duplicate tasks")
        missing = {
            (k, n, l, m)
            for k in cases
            for n in range(repeats)
            for l in (0, 1)
            for m in ("vision", "cards")
        }
        for row in group["trials"]:
            ident, method = row["id"], row["method"]
            key = (ident, row["cycle"], row["layout"], method)
            need(key in missing, "unexpected or repeated trial")
            missing.remove(key)
            if method == "vision":
                continue
            case = cases[ident]
            labels = case["steps"]
            targets = case["targets"]
            need(len(targets) == (1 if kind == "web" else len(labels)), "incomplete step binding")
            success = row["success"]
            steps = row["steps"]
            need(type(success) is bool and len(steps) <= len(labels), "invalid trial")
            if success:
                need(
                    row["status"] == "confirmed"
                    and len(steps) == len(labels) == row["clicks"]
                    and digest(row["result"]) == digest(case["expected"]),
                    "unconfirmed trial",
                )
            for i, step in enumerate(steps):
                target = targets[i if kind == "desktop" else 0]
                subject = baseline["rows"][target]
                need(
                    (subject["platform"] == "web") == (kind == "web")
                    and step["index"] == i
                    and step["expected"] == labels[i],
                    "different flow binding",
                )
                env = digest(
                    [
                        "fixture_location_ms",
                        report["host"],
                        report["code"],
                        group["suite"],
                        group["driver"],
                        group["binary"],
                        row["layout"],
                        ident,
                        i,
                    ]
                )
                attempt = digest([group.get("measured_utc", report["utc"]), group["suite"], key, i])
                if success:
                    need(
                        step["actual"] == labels[i] and step["attempts"][-1]["found"] is True,
                        "unexpected click",
                    )
                    times = [a["locate_ms"] for a in step["attempts"]]
                    need(
                        len(times) in (1, 2)
                        and all(type(t) in (float, int) and t > 0 for t in times),
                        "invalid lookup duration",
                    )
                    yield event(subject["binding"], attempt, "observed", env, elapsed_ms=sum(times))
                elif i == len(steps) - 1:
                    issue = {
                        "not_located": "mask_miss",
                        "wrong_control": "wrong_target",
                        "no_control": "mask_miss",
                    }.get(row["status"])
                    if issue:
                        yield event(subject["binding"], attempt, issue, env)
        need(not missing, "missing paired measurement")
