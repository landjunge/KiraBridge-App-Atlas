#!/usr/bin/python3 -I
"""Reduce KieselWesen run exports to node IDs and weighted edges."""
import json
import math
import sys
from pathlib import Path


def identifier(value):
    if not isinstance(value, str) or not value.strip() or "::" in value:
        raise ValueError
    return value


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError
    return result


def graph(source):
    with source.open("rb") as stream:
        raw = stream.read(8388609)
    if len(raw) > 8388608:
        raise ValueError
    run = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)
    if not isinstance(run["nodes"], list) or not isinstance(run["edges"], list):
        raise TypeError
    nodes = [{"id": identifier(n["id"])} for n in run["nodes"]]
    known = {n["id"] for n in nodes}
    if len(known) != len(nodes):
        raise ValueError
    edges, ids, pairs = [], set(), set()
    for edge in run["edges"]:
        key = identifier(edge["id"])
        a, b = identifier(edge["nodeA"]), identifier(edge["nodeB"])
        strength = edge["strength"]
        pair = frozenset((a, b))
        if key in ids or pair in pairs or a == b or a not in known or b not in known:
            raise ValueError
        if type(strength) not in (int, float) or not math.isfinite(strength):
            raise ValueError
        ids.add(key)
        pairs.add(pair)
        edges.append({"id": key, "nodeA": a, "nodeB": b, "strength": strength})
    return {"nodes": nodes, "edges": edges}


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "export":
            raise ValueError
        print(json.dumps(graph(Path(sys.argv[2])), ensure_ascii=False, indent=2))
    except (ValueError, KeyError, TypeError, RecursionError, OverflowError, OSError):
        sys.exit("expected KieselWesen JSON up to 8 MiB with unique nodes and valid weighted edges")
