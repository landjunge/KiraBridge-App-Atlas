"""Run from the Atlas root with PYTHONPATH=. after the private panel probe."""

import json
import sys
from pathlib import Path

from appatlas import survey, window_service
from appatlas.schema import need


def check(report):
    need(report.get("window_absent_after_close") is True, "test window left behind")
    tested = []
    for sample in report["samples"]:
        (row,) = sample["windows"]
        expected = {
            "pid": row["owner_pid"],
            "window_id": row["window_id"],
            "started": row["application_start"],
            "app_id": row.get("owner_bundle_id"),
        }
        rect, _, unit = window_service.frame(expected, sample)
        control = survey.project_relative(rect, sample["relative"])
        result = window_service.geometry(control, sample, sample, unit)
        delta = max(
            abs(a - b) for a, b in zip(sample["expected_center"], result["center"], strict=True)
        )
        need(
            delta < 0.01 and result["backing_scale"] == sample["backing_scale"],
            "AppKit center or backing scale disagrees",
        )
        tested.append(
            {
                "bounds": rect,
                "center": result["center"],
                "max_error_points": delta,
                "scale": result["backing_scale"],
            }
        )
    need(len(tested) >= 4, "incomplete probe")
    return {"geometry_only": True, "closed": True, "samples": tested}


if __name__ == "__main__":
    print(json.dumps(check(json.loads(Path(sys.argv[1]).read_text())), indent=2))
