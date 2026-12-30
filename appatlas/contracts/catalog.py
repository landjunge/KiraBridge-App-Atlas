"""Reproducible descriptions for offline use. No plan values or executable steps."""

import json
from copy import deepcopy
from functools import lru_cache
from pathlib import Path

from .. import schema


def action_key(card, action):
    return schema.digest([card["id"], card["version"], card["platform"], card["app"]["id"], action])


def function_key(site_id, fn):
    return schema.digest([site_id, fn["id"], fn["wirkung"], fn["ablauf"]])


@lru_cache(maxsize=2)
def _load(name):
    try:
        return json.loads(Path(__file__).with_name(name + ".json").read_text("utf-8"))
    except FileNotFoundError:
        return {}


def output(card, action, receipts=None):
    if not card.get("id") or not card.get("version"):
        return None
    rule = _load("outputs").get(action_key(card, action))
    if rule and receipts is not None:
        route = action["routes"][0]
        digest = schema.action_digest(card, action, route)
        plans = {r.get("plan_sha256") for r in receipts if r.get("digest") == digest}
        if plans != {rule["plan_sha256"]}:
            return None
    return deepcopy(rule)


def steps(site_id, fn):
    table = _load("web_steps")
    if table.get("bindings", {}).get(site_id + "/" + fn["id"]) != function_key(site_id, fn):
        return []
    descriptions = table.get("steps", {})
    if not all(descriptions.get(s, {}).get("id") == s for s in fn["ablauf"]):
        return []
    return [deepcopy(descriptions[name]) for name in fn["ablauf"]]


def outputs(dist, plans):
    from .. import package
    from ..oracles import ORACLES

    rules = {}
    for path in sorted(dist.glob("*.kbcard")):
        item = package.read(path)
        card = item["card"]
        for action in card["actions"]:
            if len(action["routes"]) != 1 or action["routes"][0]["kind"] != "cli":
                continue
            digest = schema.action_digest(card, action, action["routes"][0])
            ids = {r["plan_sha256"] for r in item["receipts"] if r["digest"] == digest}
            schema.need(len(ids) == 1, "ambiguous or missing plan: " + action["id"])
            key = ids.pop()
            plan = plans.get(key)
            schema.need(plan and schema.digest(plan) == key, "missing or changed plan: " + key)
            positive = plan["positive"]
            variants = []
            for case in positive if isinstance(positive, list) else [positive]:
                checks = []
                for expected in case["expect"]:
                    oracle = expected["is"]
                    schema.need(oracle == "absent" or oracle in ORACLES, "unknown output check")
                    fields = sorted(set(expected) - {"file", "is"})
                    checks.append({"oracle": oracle, "fields": fields})
                schema.need(checks, "empty check")
                if checks not in variants:
                    variants.append(checks)
            schema.need(variants, "no positive case")
            rules[action_key(card, action)] = {"plan_sha256": key, "check_shapes": variants}
    return rules


def web_steps(root, described):
    from .. import site

    bindings, descriptions = {}, {}
    for path in sorted(root.glob("*/site.json")):
        data = site.export(site.load(path.parent.name, root))
        name = data["website"]
        for fn in data["funktionen"]:
            bindings[name + "/" + fn["id"]] = function_key(name, fn)
            for step in fn["ablauf"]:
                spec = described(step)
                schema.need(spec["karte"] == step, "foreign step")
                params = {}
                for key, p in spec["angaben"].items():
                    schema.need(type(p["noetig"]) is bool and p["bedeutung"].strip(), "bad field")
                    params[key] = {"required": p["noetig"], "meaning": p["bedeutung"]}
                descriptions[step] = {"id": step, "effect": spec["wirkung"], "inputs": params}
    return {"bindings": bindings, "steps": descriptions}


def encode(table):
    # One record per line keeps regenerated diffs local.
    return "{\n" + ",\n".join(
        json.dumps(k) + ": " + json.dumps(v, ensure_ascii=False, sort_keys=True)
        for k, v in sorted(table.items())
    ) + "\n}\n"


if __name__ == "__main__":
    # Explicit offline regeneration from the paired KiraBridge source only.
    from kirabridge.browser.cards import described

    from ..search import load_plans

    cli = outputs(Path("dist/macos"), load_plans("cards"))
    web = web_steps(Path("sites"), described)
    Path(__file__).with_name("outputs.json").write_text(encode(cli), encoding="utf-8")
    Path(__file__).with_name("web_steps.json").write_text(
        json.dumps(web, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
