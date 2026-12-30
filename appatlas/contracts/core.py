"""Pure descriptors for validated cards. A required check is never evidence it ran."""

from copy import deepcopy


def contract(platform, effect):
    return {
        "platform": platform,
        "operation": "unknown",
        "effect": effect,
        "side_effects": [],
        "safety": {
            "publication": "not_authorized",
            "authorization": "existing_host_policy",
            "automatic_retry": False,
            "rollback": "not_offered",
            "on_ambiguity": "stop_and_disambiguate",
            "on_unknown_outcome": "stop_and_reconcile_by_readback",
        },
        "inputs": {},
        "references": {},
        "result": {"kind": "unknown", "value_type": None},
        "verification": {
            "before": ["bind_device_and_application", "resolve_unique_target"],
            "after": [],
            "independent": "required",
            "on_interruption": ["preserve_operation_identity", "compare_before_and_current_state"],
        },
        "measurement": {
            "status": "not_measured",
            "interval": "resolution_start_to_independent_confirmation",
            "metrics": ["cold_ms", "p50_ms", "p95_ms", "confirmed_runs", "failed_runs"],
            "compare_if_equal": ["target", "inputs", "effect", "side_effects", "conflict_policy",
                                 "result", "postconditions", "device_and_version"],
            "retest_on_change": ["app_build", "route", "inputs", "target_resolution",
                                 "effect", "result", "verification"],
        },
        "terms": [],
        "gaps": [],
    }


def terms(c, *phrases):
    """Only public phrases. Never index actual inputs, receipt examples or captured text."""
    for phrase in phrases:
        if isinstance(phrase, str) and phrase.strip():
            c["terms"].append(" ".join(phrase.split()))


def reference(c, name, cls, by, *scope, lifetime="unknown", source=None):
    ref = {"object_class": cls, "by": by, "scope": list(scope), "lifetime": lifetime,
           "revalidate": "before_each_use"}
    if source:
        ref["from_action"] = source
    c["references"][name] = ref


def result(c, kind, value_type=None, **details):
    c["result"] = {"kind": kind, "value_type": value_type, **details}


def finish(c):
    checks = c["verification"]
    for name, ref in c["references"].items():
        for key in ("object_class", "by", "lifetime"):
            if not ref[key] or ref[key] == "unknown":
                c["gaps"].append(f"reference.{name}.{key}")
    for name, spec in c["inputs"].items():
        if spec["type"] == "integer":
            if "min" not in spec or ("max" not in spec and not spec.get("max_from")):
                c["gaps"].append(f"input.{name}.bounds")
            if "unit" not in spec and name in {
                "width", "height", "x", "y", "duration", "offset", "level", "delay", "rate"
            }:
                c["gaps"].append(f"input.{name}.unit")
        if spec["type"] == "text" and not spec.get("format") and name not in c["references"]:
            c["gaps"].append(f"input.{name}.format")
    if c["operation"] == "unknown":
        c["gaps"].append("operation")
    if c["result"]["kind"] == "unknown":
        c["gaps"].append("result.kind")
    if c["result"]["kind"] in {"value", "list"} and not c["result"]["value_type"]:
        c["gaps"].append("result.value_type")
    if not checks["after"]:
        c["gaps"].append("verification.postcondition")
    for seq in (checks, c):
        for key in ("before", "after", "side_effects", "gaps", "terms"):
            if key in seq:
                seq[key] = list(dict.fromkeys(seq[key]))
    return c


def desktop_fields(card, action, meta):
    c = contract(card["platform"], action.get("effect", "unknown"))
    if meta.get("id", action["id"]) != action["id"]:
        raise ValueError("metadata belongs to a different action")
    if c["effect"] not in {"read", "write", "destructive"}:
        c["gaps"].append("effect")
    if c["effect"] == "destructive":
        c["safety"]["authorization"] = "explicit_destructive_scope"
    c["inputs"] = deepcopy(action.get("params", {}))
    for language in ("de", "en"):
        terms(c, meta.get("title", {}).get(language), *action.get("intents", {}).get(language, []))
    terms(c, action.get("title"))
    info = meta.get("result") or {}
    if info.get("kind") == "state_change" and c["effect"] == "read":
        c["gaps"].append("metadata.read_as_state_change")
    elif info.get("kind"):
        result(c, info["kind"], info.get("value_type"))
    c["safety"]["permissions"] = list(meta.get("requires", {}).get("permissions", []))
    targets = {p["name"]: p["target"] for p in meta.get("params", []) if p.get("target")}
    for name, spec in c["inputs"].items():
        if spec["type"] == "app_object":
            t = targets.get(name, {})
            reference(c, name, "unknown", t.get("by", "unknown"), "app",
                      source=t.get("from_action"))
        if spec["type"] in ("input_file", "output_file"):
            how = "drive_path" if card["platform"] == "windows" else "posix_path"
            reference(c, name, spec.get("kind", "unknown"), how, "device", "filesystem",
                      lifetime="until_moved_replaced_or_deleted")
        if spec["type"] == "output_file":
            policy = action.get("on_existing")
            c["safety"]["on_existing"] = policy or "unknown"
            if policy == "fail":
                c["verification"]["before"].append("destination_absent")
            elif policy == "replace":
                c["verification"]["before"].append("confirm_existing_destination_and_version")
                c["side_effects"].append("may_replace_existing_output")
            else:
                c["gaps"].append("safety.output_conflict")
            if c["effect"] == "read":
                c["gaps"].append("effect.read_with_output")
            c["side_effects"].append("writes_output_path")
            result(c, "directory" if spec.get("kind") == "directory" else "file",
                   spec.get("kind"))
            c["verification"]["after"].append("reopen_output_and_validate_contents")
    return c


def generic(c, action, route, output_plan=None):
    """Shared file-tool contract, no implicit guarantee about a new tool's semantics."""
    kind = route.get("kind")
    if kind == "cli":
        c["operation"] = action.get("capability") or action["id"]
        c["verification"]["before"].append("match_tool_version_and_declared_arguments")
        if output_plan:
            return
        if "writes_output_path" in c["side_effects"]:
            c["gaps"].append("verification.output_semantics")
        elif c["effect"] != "read":
            c["gaps"].append("effect.implicit_output")
            if action["id"].endswith("-in-place"):
                c["side_effects"].append("replaces_original")
                c["verification"]["before"].append("capture_original_and_confirm_replacement")
                c["verification"]["after"].append("verify_transformation_and_source_disposition")
            elif action["id"].endswith("-keep") or action["id"] == "compress-with-suffix":
                c["verification"]["after"].append("verify_derived_output_and_original_unchanged")
    elif kind in {"menu", "accessibility", "hotkey", "visual"}:
        c["verification"]["before"].extend(["bind_foreground_window", "verify_uncovered_control"])
        c["measurement"]["retest_on_change"].extend(["surface", "display_scale", "locale"])
        c["gaps"].append("surface.control_binding")
    else:
        c["gaps"].append("route.semantics")


def rename(c, field):
    c["operation"] = "rename_file"
    c["safety"]["on_existing"] = "fail"
    if field in c["inputs"]:
        c["inputs"][field]["format"] = "filename_without_path_separators"
    c["verification"]["before"].extend(["capture_file_identity_and_parent", "destination_absent"])
    c["verification"]["after"].extend([
        "same_file_identity_at_new_name", "same_parent", "old_name_no_longer_resolves_to_file",
    ])
    terms(c, "Datei umbenennen", "Dateinamen ändern", "rename file", "change file name")
