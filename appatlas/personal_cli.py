"""A visible caller-owned JSON-lines session for personal RAM cards."""

import base64
import json
from pathlib import Path

from . import personal, schema

# Exact arguments form a machine-readable contract. Unknown fields never reach a handler.
OPERATIONS = {
    "create": ("card",),
    "get": ("card_id",),
    "find": ("query",),
    "edit": ("card_id", "card", "digest", "revision"),
    "note": ("card_id", "action", "text", "digest", "revision"),
    "save": ("card_id",),
    "export": ("card_id",),
    "load": ("filename",),
    "import": ("package_base64", "sha256"),
    "merge": ("card_id", "base", "incoming", "digest", "revision"),
    "routes": ("card_id", "action", "host"),
    "describe": ("card_id", "action", "host"),
    "workflow": ("steps", "host"),
    "catalog": (),
}


class Session:
    def __init__(self, owner, folder):
        self.workspace = personal.Workspace(owner)
        self.folder = Path(folder)

    def call(self, operation, args):
        schema.need(operation in OPERATIONS and isinstance(args, dict)
                    and set(args) == set(OPERATIONS[operation]), "unknown operation or arguments")
        ram = self.workspace
        key = args.get("card_id")
        if operation == "catalog":
            return {"format": "kb-personal-session/1", "operations": OPERATIONS,
                    "owner": ram.owner, "generation": ram.generation,
                    "colors": personal.COLORS, "execution": False}
        if operation == "create":
            return {"digest": ram.put(args["card"])}
        if operation == "get":
            return ram.get(key)
        if operation == "find":
            return ram.find(args["query"])
        if operation in ("edit", "note", "merge"):
            schema.need(type(args["revision"]) is int, "revision must be an integer")
            with ram._lock:
                current = ram.get(key)
                schema.need(current["revision"] == args["revision"], "card revision changed")
                if operation == "merge":
                    return ram.merge(key, args["base"], args["incoming"], expected=args["digest"])
                kwargs = {"expected": args["digest"], "revision": args["revision"]}
                result = (ram.edit(key, args["card"], **kwargs) if operation == "edit"
                          else ram.note(key, args["action"], args["text"], **kwargs))
                return {"digest": result, "revision": ram.get(key)["revision"]}
        if operation in ("save", "export"):
            return {"filename": ram.save(key, self.folder).name}
        if operation == "load":
            filename = args["filename"]
            schema.need(isinstance(filename, str) and Path(filename).name == filename,
                        "snapshot must be in the personal folder")
            return {"digest": ram.load(self.folder / filename)}
        if operation == "import":
            raw = base64.b64decode(args["package_base64"], validate=True)
            return {"digest": ram.import_package(raw, expected_sha256=args["sha256"])}
        if operation == "describe":
            return ram.describe(key, args["action"], args["host"])
        if operation == "routes":
            return ram.routes(key, args["action"], args["host"])
        return ram.workflow(args["steps"], args["host"])


def serve(owner, folder, source, output):
    session = Session(owner, folder)
    for line in source:
        ident = None
        try:
            request = json.loads(line)
            schema.need(isinstance(request, dict) and set(request) == {"id", "operation", "args"},
                        "expected id, operation and args")
            ident = request["id"]
            schema.need(isinstance(ident, (str, int)) and not isinstance(ident, bool), "invalid id")
            value = session.call(request["operation"], request["args"])
            reply = {"id": ident, "success": True, "value": value,
                     "generation": session.workspace.generation}
        except (ValueError, KeyError, TypeError, OSError, StopIteration, AttributeError) as exc:
            reply = {"id": ident, "success": False, "error": type(exc).__name__}
        output.write(json.dumps(reply, ensure_ascii=False) + "\n")
        output.flush()
