"""Strict validation of `kb-appcard/1` manifests. Cards are data, never code."""

import hashlib
import json
import re

from . import tools as _tools  # noqa: F401  (registers later switches)
from .flags import FLAGS, REQUIRED

FORMAT = "kb-appcard/1"
PLATFORMS = ("macos", "windows", "linux")
ARCHS = ("x86_64", "arm64")
# Route kinds and the only fields each may carry. No script, shell or path-to-program field.
ROUTES = {
    "cli": {"tool", "args"},
    "apple_event": {"command", "class"},
    "adapter": {"adapter", "operation", "params"},
    "shortcut": {"name"},
    "url": {"url"},
    "hotkey": {"keys"},
    "menu": {"path"},
    "accessibility": {"role", "identifier", "action"},
    "midi": {"message", "channel", "number"},
    "visual": {"anchor", "action"},
}
# Optional fields per kind. Apple events are limited to these verbs; no script text anywhere.
# cli "stdout": output_file parameter that receives what the tool prints.
OPTIONAL = {"apple_event": {"property"}, "cli": {"stdout"}}
APPLE_EFFECTS = {"get": "read", "exists": "read", "set": "write", "make": "write",
                 "duplicate": "write", "move": "write", "delete": "destructive",
                 # Group membership, and files into or out of an app's library.
                 "add": "write", "remove": "write", "import": "write", "export": "write"}
TERM = re.compile(r"[a-zA-Z][a-zA-Z0-9 ]{0,60}")  # "band 1"
# Operations of shared library adapters a card may name, with their effect. Asking for a
# permission is never a card action.
ADAPTER_OPS = {
    # Notes by name (appatlas/notes_adapter.py). Appending rewrites the whole note.
    "macos.notes": {"folders": "read", "list": "read", "find": "read", "read": "read", "create": "write",
                    "create_folder": "write",
                    "rename_folder": "destructive",
                    "delete_empty_folder": "destructive",
                    "list_folder": "read",
                    "attachments": "read",
                    "accounts": "read",
                    "create_in": "write", "append": "destructive", "rename": "destructive", "move": "write",
                    "replace": "destructive", "edit": "destructive",
                    "delete": "destructive"},
    # Safari tabs (appatlas/safari_adapter.py).
    "macos.safari": {"tabs": "read", "find": "read", "read": "read", "open": "write",
                     "navigate": "write", "select": "write", "close": "destructive"},
    "macos.photos": {
    "status": "read", "album_assets": "read", "asset": "read",
    "export": "write", "album_create": "write", "album_add": "write", "import": "write",
    "set_favorite": "write", "edit": "write",
    "revert": "destructive", "delete_assets": "destructive", "delete_album": "destructive"},
    # Project files only (appatlas/logic.py).
    # The open project through Accessibility (appatlas/logic_adapter.py).
    "macos.logic.live": {"tracks": "read", "mixer": "read", "transport": "read",
                         "parameters": "read", "set_parameter": "write", "set_strip": "write",
                         "set_bypass": "write", "insert_effect": "write",
                         "remove_effect": "destructive",
                         "regions": "read", "split_region": "write", "move_region": "write",
                         "delete_region": "destructive", "markers": "read",
                         "create_marker": "write", "delete_marker": "destructive",
                         "set_playhead": "write", "set_cycle": "write",
                         "set_playback": "write",
                         "dialogs": "read", "answer_dialog": "destructive",
                         "export_midi": "write", "export_track": "write",
                         "bounce_project": "write", "bounce_track": "write",
                         "insert_effect_at": "write", "replace_effect": "destructive",
                         "move_effect": "destructive", "open_effect_window": "write",
                         "presets": "read", "load_preset": "write",
                         "add_send": "write", "remove_send": "destructive",
                         "set_send_level": "write", "set_send_bypass": "write",
                         "set_send_mode": "write", "set_output": "write",
                         "set_input": "write",
                         "open_window": "write", "save_project": "write",
                         "save_project_as": "write", "close_project": "write",
                         "open_project": "write", "add_track": "write", "rename_track": "write",
                         "delete_track": "destructive", "automation_points": "read",
                         "create_automation": "write", "set_automation_value": "write",
                         "move_automation_point": "write", "clear_automation": "destructive"},
    # Logic's own key commands by name (appatlas/logic_keys.py). Deleting, recording,
    # replacing, undoing and closing commands only run through the destructive operation.
    "macos.logic.keys": {"search_commands": "read", "run_command": "write",
                         "run_risky_command": "destructive"},
    "macos.logic": {"tempo": "read", "key": "read", "time_signature": "read",
                    "track_count": "read", "sample_rate": "read", "missing_files": "read", "track_list": "read"},
    # Fixed UI Automation scripts (appatlas/winapps). The calculator overwrites its display.
    "windows.calculator": {op: "write" for op in ("add", "subtract", "multiply", "divide",
                                                  "square_root", "square", "reciprocal")},
    "windows.notepad": {"read_text": "read", "write_text": "write"},
    "windows.explorer": {"create_folder": "write", "copy": "write", "move": "write",
                         "rename": "write", "recycle": "destructive", "list": "read",
                         "open_folder": "write", "reveal": "write"},
    "windows.paint": {**{op: "write" for op in ("rotate_right", "flip_horizontal", "resize",
                                               "crop", "convert")}, "open": "write"}}
PARAM_TYPES = ("input_file", "output_file", "text", "integer", "boolean", "choice", "app_object")
ID = re.compile(r"[a-z0-9](?:[a-z0-9_-]|\.(?!\.)){0,126}[a-z0-9]|[a-z0-9]", re.I)
PLACEHOLDER = re.compile(r"\{([a-z_]+)\}")


class CardError(ValueError):
    pass


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def digest(value):
    return hashlib.sha256(value if isinstance(value, bytes) else canonical(value)).hexdigest()


FORMAT_2 = "kb-appcard/2"


def action_digest(card, action, route):
    """Binds a receipt to app, parameters and one route. Any change voids the receipt."""
    bound = {"app": card["app"]["id"], "platform": card["platform"], "action": action["id"],
             "params": action["params"], "route": route}
    if card.get("format") == FORMAT_2:
        bound.update(capability=action["capability"], on_existing=action.get("on_existing"))
    return digest(bound)


def need(condition, message):
    if not condition:
        raise CardError(message)


def keys(obj, required, optional=(), where="card"):
    need(isinstance(obj, dict), f"{where}: object expected")
    missing = set(required) - set(obj)
    extra = set(obj) - set(required) - set(optional)
    need(not missing, f"{where}: missing {sorted(missing)}")
    need(not extra, f"{where}: unknown fields {sorted(extra)}")


def ident(value, where):
    need(isinstance(value, str) and ID.fullmatch(value), f"{where}: invalid identifier")
    return value


def text(value, where, limit=500):
    need(isinstance(value, str) and 0 < len(value) <= limit, f"{where}: text expected")
    need(all(c >= " " for c in value), f"{where}: control characters")
    return value


def strings(value, where, allowed=None):
    need(isinstance(value, list) and value, f"{where}: non-empty list expected")
    for item in value:
        text(item, where)
        need(allowed is None or item in allowed, f"{where}: unsupported value {item!r}")
    return value


def unique(items, where):
    ids = [ident(i.get("id") if isinstance(i, dict) else None, where) for i in items]
    need(len(ids) == len(set(ids)), f"{where}: duplicate id")
    return set(ids)


def validate(card):
    keys(card,
         ("format", "id", "version", "platform", "app", "compat", "layers", "actions", "origin"))
    need(card["format"] in (FORMAT, FORMAT_2), "unsupported format")
    ident(card["id"], "id")
    need(type(card["version"]) is int and card["version"] >= 1, "version: integer >= 1")
    need(card["platform"] in PLATFORMS, "platform: unsupported")
    keys(card["app"], ("id", "name"), where="app")
    # Only the listed macOS card and bundle pairs may contain spaces in the bundle ID.
    spaced = {
        "macos.com.wavesaudio.cr8-sampler": "com.WavesAudio.CR8 Sampler",
        "macos.com.wavesaudio.electric-grand-80": "com.WavesAudio.Electric Grand 80",
        "macos.com.wavesaudio.gtr-3.5": "com.WavesAudio.GTR 3.5",
        "macos.com.wavesaudio.gtrsolo-3.5": "com.WavesAudio.GTRSolo 3.5",
        "macos.com.wavesaudio.prs-dallas": "com.WavesAudio.PRS Dallas",
        "macos.com.wavesaudio.prs-v9": "com.WavesAudio.PRS V9",
        "macos.com.wavesaudio.prs-archon": "com.WavesAudio.PRS Archon",
        "macos.com.wavesaudio.studioverse-instruments": "com.WavesAudio.StudioVerse Instruments",
        "macos.com.wavesaudio.grand-rhapsody": "com.WavesAudio.Grand Rhapsody",
        "macos.com.wavesaudio.flow-motion": "com.WavesAudio.Flow Motion",
    }
    if card["platform"] != "macos" or card["id"] not in spaced or card["app"]["id"] != spaced[card["id"]]:
        ident(card["app"]["id"], "app.id")
    text(card["app"]["name"], "app.name")

    compat = card["compat"]
    keys(compat, ("builds", "archs", "locales"), where="compat")
    need(isinstance(compat["builds"], list) and compat["builds"], "compat.builds: required")
    for build in compat["builds"]:
        keys(build, ("version", "build"), where="compat.builds")
        text(build["version"], "version")
        text(build["build"], "build")
    strings(compat["archs"], "compat.archs", ARCHS)
    strings(compat["locales"], "compat.locales")

    need(isinstance(card["layers"], list), "layers: list expected")
    layers = unique(card["layers"], "layers")
    for layer in card["layers"]:
        keys(layer, ("id", "window"), ("layout",), "layer")
        text(layer["window"], "layer.window")

    keys(card["origin"], ("author", "sources"), where="origin")
    text(card["origin"]["author"], "origin.author")
    strings(card["origin"]["sources"], "origin.sources")

    need(isinstance(card["actions"], list) and card["actions"], "actions: required")
    unique(card["actions"], "actions")
    for action in card["actions"]:
        validate_action(action, layers, card["format"] == FORMAT_2, card=card)
    return card


def validate_param(spec, where, second):
    extra = ("choices", "kind", "min", "max", "unit") if second else ("choices",)
    keys(spec, ("type",), extra, where)
    need(spec["type"] in PARAM_TYPES, f"{where}: type")
    if spec["type"] == "choice":
        strings(spec.get("choices"), f"{where}.choices")
    if not second:
        return
    is_file = spec["type"] in ("input_file", "output_file")
    need(("kind" in spec) == is_file and spec.get("kind", "file") in ("file", "directory"),
         f"{where}: files need a kind of file or directory")
    bounds = [spec[k] for k in ("min", "max") if k in spec]
    need(spec["type"] == "integer" or not (bounds or "unit" in spec), f"{where}: integers only")
    need(all(type(b) is int for b in bounds) and bounds == sorted(bounds), f"{where}: bounds")
    if "unit" in spec:
        text(spec["unit"], f"{where}.unit", 20)


def validate_adapter_route(action, route, where):
    operations = ADAPTER_OPS.get(route["adapter"])
    need(operations is not None and route["operation"] in operations,
         f"{where}: adapter operation is not allowed")
    need(action.get("effect") == operations[route["operation"]],
         f"{where}: effect for {route['operation']}")
    need(isinstance(route["params"], dict), f"{where}: params must be an object")
    # Every value comes from a parameter: a card names no file, asset or album of its own.
    for name, value in route["params"].items():
        for item in value if isinstance(value, list) else [value]:
            found = PLACEHOLDER.fullmatch(item) if isinstance(item, str) else None
            need(found and found[1] in action["params"],
                 f"{where}: {name} must be a parameter placeholder")


def validate_action(action, layers, second=False, *, card=None):
    where = f"action {action.get('id')}"
    required = ("id", "title", "params", "routes") + (("capability", "effect") if second else ())
    keys(action, required, ("layer", "effect") + (("intents", "on_existing") if second else ()),
         where)
    text(action["title"], where)
    need(action.get("effect", "read") in ("read", "write", "destructive"), f"{where}: effect")
    need("layer" not in action or action["layer"] in layers, f"{where}: unknown layer")
    need(isinstance(action["params"], dict), f"{where}: params")
    for name, spec in action["params"].items():
        need(re.fullmatch(r"[a-z_]+", name), f"{where}: param name {name!r}")
        validate_param(spec, f"{where}.{name}", second)
    if second:
        ident(action["capability"], f"{where}.capability")
        writes = any(s["type"] == "output_file" for s in action["params"].values())
        need(("on_existing" in action) == writes
             and action.get("on_existing", "fail") in ("fail", "replace"),
             f"{where}: actions with an output need on_existing fail or replace")
        if "intents" in action:
            keys(action["intents"], (), ("de", "en"), f"{where}.intents")
            for language, phrases in action["intents"].items():
                strings(phrases, f"{where}.intents.{language}")
    need(isinstance(action["routes"], list) and action["routes"], f"{where}: routes required")
    unique(action["routes"], f"{where}.routes")
    for route in action["routes"]:
        kind = route.get("kind")
        need(isinstance(kind, str) and kind in ROUTES, f"{where}: unknown route kind {kind!r}")
        keys(route, {"id", "kind"} | ROUTES[kind], OPTIONAL.get(kind, ()), f"{where}.{route['id']}")
        if kind == "adapter":
            validate_adapter_route(action, route, where)
            continue
        for field in set(route) - {"id", "kind"}:
            value = route[field]
            for item in value if isinstance(value, list) else [value]:
                if type(item) is int:
                    continue
                text(item, f"{where}.{field}")
                for name in PLACEHOLDER.findall(item):
                    need(name in action["params"], f"{where}: unknown placeholder {name}")
        if kind == "url":  # only Apple's documented map links
            need(route["url"].startswith("https://maps.apple.com/"),
                 f"{where}: url must be a maps.apple.com link")
        if kind == "apple_event":
            command = route["command"]
            need(command in APPLE_EFFECTS, f"{where}: command")
            for field in ("class", "property"):
                value = route.get(field)
                need(value is None or (isinstance(value, str) and TERM.fullmatch(value)),
                     f"{where}: {field}")
            # Neither the declared effect nor the name may hide what the verb does.
            need(action.get("effect") == APPLE_EFFECTS[command], f"{where}: effect for {command}")
            verb = action["id"].split(".")[0]
            need(verb == "script" and action["id"].split(".")[1:2] == [command]
                 or verb == command, f"{where}: id must name the command {command}")
        if kind == "cli":
            ident(route["tool"], f"{where}.tool")
            strings(route["args"], f"{where}.args")
            for arg in route["args"]:
                # Paths come only from parameters. A card must not name a place of its own,
                # nor extend a given path to somewhere else.
                literal = PLACEHOLDER.sub("", arg)
                need(not any(mark in literal for mark in ("/", "\\", "..", "~")),
                     f"{where}: literal path in argument {arg!r}")
            tool = route["tool"]
            if tool in FLAGS:
                for arg in route["args"]:
                    need(not arg.startswith("-") or arg in FLAGS[tool],
                         f"{where}: {tool} switch {arg!r} is not reviewed")
                when, switch = REQUIRED.get(tool, (set(), None))
                if switch and (when is None or when & set(route["args"])):
                    need(switch in route["args"], f"{where}: {tool} requires {switch}")
            if tool in ("linux-copy", "linux-cat"):
                output = tool == "linux-cat"
                need(card and card["platform"] == "linux" and card["app"]["id"] == tool
                     and second and action["capability"] == "file.copy"
                     and route["args"] == (["{source}"] if output else ["{source}", "{target}"])
                     and (route.get("stdout") == "{target}" if output else "stdout" not in route)
                     and action["params"] == {"source": {"type": "input_file", "kind": "file"},
                                             "target": {"type": "output_file", "kind": "file"}}
                     and action.get("effect") == "write" and action.get("on_existing") == "fail",
                     f"{where}: only a single file copy to a new target is reviewed")
            if tool == "anytrans-wav":
                mode = ("-nostdin -n -v error -protocol_whitelist file -f wav -i {source} -map "
                        "0:a:0 -map_metadata -1 -ac 1 -ar 16000 -c:a pcm_s16le -f wav {target}")
                need(route["args"] == mode.split() and "stdout" not in route
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action["params"].get("target") == {"type": "output_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local PCM file is reviewed")
            if tool == "audacity-check":
                need(route["args"] in (["version"], ["nyquist"]) and route.get("stdout") == "{target}"
                     and action["params"] == {"target": {"type": "output_file", "kind": "file"}}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new Audacity diagnostic report is reviewed")
            if tool == "fusion-report":
                need(route["args"] == ["summary", "{source}"] and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new Fusion archive report is reviewed")
            if tool == "automator-filter":
                need(route["args"] in [[m, "{source}", "{term}"] for m in ("prefix", "contains", "exclude")]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action["params"].get("term") == {"type": "text"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new Automator text report is reviewed")
            if tool == "beatunes-report":
                need(route["args"] == ["header", "{source}"] and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new beaTunes header report is reviewed")
            if tool == "blender-solid":
                modes = [["box", "{width}", "{depth}", "{height}"], ["cylinder", "{radius}", "{height}"]]
                need(route["args"] in modes and route.get("stdout") == "{target}"
                     and all(action["params"][v[1:-1]] == {"type": "integer", "min": 1, "max": 1000}
                             for v in route["args"][1:])
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new Blender solid is reviewed")
            if tool == "books-epub":
                need(route["args"] == ["create", "{source}", "{book_title}"] and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action["params"].get("book_title") == {"type": "text"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local EPUB is reviewed")
            if tool == "boop-text":
                names = ("Upcase", "Downcase", "Trim", "ReverseLines", "MarkdownQuote",
                         "RemoveDuplicates", "FormatJSON", "MinifyJSON", "URLEncode", "URLDecode")
                need(route["args"] in [[m, "{source}"] for m in names] and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new Boop text file is reviewed")
            if tool == "codex-parameter":
                need(route["args"] == ["lookup", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local CODEX file is reviewed")
            if tool == "waves-scale":
                need(route["args"] in [[k, "{source}"] for k in ("grand80", "flow", "electric88", "electric200",)]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local Waves file is reviewed")
            if tool == "cr8-parameter":
                need(route["args"] == ["lookup", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local CR8 Sampler file is reviewed")
            if tool == "crossover-cab":
                need(route["args"] == ["list", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local CrossOver file is reviewed")
            if tool == "cuemix-layout":
                need(route["args"] == ["lookup", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local CueMix FX file is reviewed")
            if tool == "resolve-lut":
                need(route["args"] == ["check", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local DaVinci Resolve file is reviewed")
            if tool == "disk-image-info":
                need(route["args"] == ["report", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local Disk Utility file is reviewed")
            if tool == "djay-mapping":
                need(route["args"] == ["search", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local djay Pro file is reviewed")
            if tool == "element-scale":
                need(route["args"] == ["lookup", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local Element file is reviewed")
            if tool == "eos-default":
                need(route["args"] == ["lookup", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local Eos file is reviewed")
            if tool == "ezmix-check":
                need(route["args"] == ["check", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local EZmix file is reviewed")
            if tool == "flp-header":
                need(route["args"] == ["header", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local FL Studio file is reviewed")
            if tool == "band-info":
                need(route["args"] == ["info", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local GarageBand file is reviewed")
            if tool == "desktop-patch":
                need(route["args"] == ["stats", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local GitHub Desktop file is reviewed")
            if tool == "gtr-scale":
                need(route["args"] == ["lookup", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local GTR 3.5 file is reviewed")
            if tool == "gtrsolo-scale":
                need(route["args"] == ["lookup", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local GTRSolo 3.5 file is reviewed")
            if tool == "ovox-scale":
                need(route["args"] == ["lookup", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local OVox file is reviewed")
            if tool == "prssupermodels-scale":
                need(route["args"] == ["lookup", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local PRS Supermodels file is reviewed")
            if tool == "studioverse-scale":
                need(route["args"] == ["lookup", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local StudioVerse Instruments file is reviewed")
            if tool == "rhapsody-scale":
                need(route["args"] == ["lookup", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local Grand Rhapsody file is reviewed")
            if tool == "grapher-form":
                need(route["args"] == ["lookup", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local Grapher file is reviewed")
            if tool == "heatup-check":
                need(route["args"] == ["check", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local Heat Up 3 file is reviewed")
            if tool == "guide-time":
                need(route["args"] == ["duration", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local HTML5 Guide file is reviewed")
            if tool == "videoeraser-info":
                need(route["args"] == ["lookup", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local VideoEraser file is reviewed")
            if tool == "velvet-info":
                need(route["args"] == ["lookup", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local Velvet file is reviewed")
            if tool == "hybrid-info":
                need(route["args"] == ["lookup", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local Hybrid file is reviewed")
            if tool == "hype-index":
                need(route["args"] == ["inspect", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local Hype file is reviewed")
            if tool == "icontrols-index":
                need(route["args"] == ["inspect", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local iControls file is reviewed")
            if tool == "idle-index":
                need(route["args"] == ["inspect", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local IDLE file is reviewed")
            if tool == "imazing-index":
                need(route["args"] == ["inspect", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local iMazing file is reviewed")
            if tool == "imovie-index":
                need(route["args"] == ["inspect", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local iMovie file is reviewed")
            if tool == "intromate-index":
                need(route["args"] == ["inspect", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local IntroMate file is reviewed")
            if tool == "iterm-index":
                need(route["args"] == ["inspect", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local iTerm file is reviewed")
            if tool == "rx12-index":
                need(route["args"] == ["inspect", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local iZotope RX 12 Audio Editor file is reviewed")
            if tool == "keka-xz":
                need(route["args"] == ["unpack", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local Keka file is reviewed")
            if tool == "kiesel-graph":
                need(route["args"] == ["export", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local KieselWesen file is reviewed")
            if tool == "lyricsx-index":
                need(route["args"] == ["inspect", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local LyricsX file is reviewed")
            if tool == "mamp-index":
                need(route["args"] == ["inspect", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local MAMP file is reviewed")
            if tool == "motiondesigner-index":
                need(route["args"] == ["inspect", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local Motion Designer file is reviewed")
            if tool == "moviemator-index":
                need(route["args"] == ["inspect", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local MovieMator Video Editor file is reviewed")
            if tool == "mpcbeats-index":
                need(route["args"] == ["inspect", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local MPC Beats file is reviewed")
            if tool == "mpcexpansion-index":
                need(route["args"] == ["inspect", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local MPC Expansion Builder file is reviewed")
            if tool == "mylio-index":
                need(route["args"] == ["inspect", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local Mylio file is reviewed")
            if tool == "notability-index":
                need(route["args"] == ["inspect", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local Notability file is reviewed")
            if tool == "orbstack-index":
                need(route["args"] == ["inspect", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local OrbStack file is reviewed")
            if tool == "qlmarkdown-render":
                need(route["args"] == ["render", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local QLMarkdown file is reviewed")
            if tool == "shapr3d-index":
                need(route["args"] == ["inspect", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local Shapr3D file is reviewed")
            if tool == "spkg-index":
                need(route["args"] == ["inspect", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local Suspicious Package file is reviewed")
            if tool == "tabify-index":
                need(route["args"] in [[m, "{source}"] for m in
                     ("tabs-2", "tabs-4", "tabs-8", "spaces-2", "spaces-4", "spaces-8")]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local TabifyIndents file is reviewed")
            if tool == "timemachine-index":
                need(route["args"] == ["inspect", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local Time Machine file is reviewed")
            if tool == "vlc-index":
                need(route["args"] == ["inspect", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local VLC file is reviewed")
            if tool == "vmware-index":
                need(route["args"] == ["inspect", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local VMware Fusion file is reviewed")
            if tool == "unityhub-index":
                need(route["args"] == ["inspect", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local Unity Hub file is reviewed")
            if tool == "codecows-find":
                need(route["args"] == ["find", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local CodeCows file is reviewed")
            if tool == "chess-board":
                need(route["args"] == ["position", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local Chess file is reviewed")
            if tool == "ccc-details":
                need(route["args"] == ["sizes", "{source}"]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local CCC file is reviewed")
            if tool == "capcut-crop":
                need(route["args"] in [[m, "{source}"] for m in ("portrait", "landscape", "square")]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local CapCut file is reviewed")
            if tool == "boss-wave":
                need(route["args"] in [[m, "{source}"] for m in ("check", "convert")]
                     and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new local BOSS file is reviewed")
            if tool in ("ide-search", "cursor-search", "vscode-search"):
                patterns = (("TODO", "FIXME"), ("<<<<<<<", ">>>>>>>"))
                modes = [["--no-config", "-n", "-F", "-e", a, "-e", b, "{source}"] for a, b in patterns]
                need(route["args"] in modes and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new IDE search report is reviewed")
            if tool in ("studio-jar", "studio-javap"):
                mode = "tf" if tool == "studio-jar" else "-public"
                need(route["args"] == [mode, "{source}"] and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "file"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a new Android Studio report is reviewed")
            if tool == "vrc-get":
                need(route["args"] == ["info", "project", "--project", "{source}",
                                       "--json-format", "1"] and route.get("stdout") == "{target}"
                     and action["params"].get("source") == {"type": "input_file", "kind": "directory"}
                     and action.get("on_existing") == "fail" and action.get("effect") == "write",
                     f"{where}: only a project report to a new file is reviewed")
            if tool == "uniq":  # a second file operand is where uniq writes
                files = [n for arg in route["args"] for n in PLACEHOLDER.findall(arg)
                         if action["params"].get(n, {}).get("type") in ("input_file",
                                                                        "output_file")]
                need(len(files) <= 1, f"{where}: uniq takes only one file operand")
            if "stdout" in route:
                found = PLACEHOLDER.fullmatch(str(route["stdout"]))
                need(found and action["params"][found[1]]["type"] == "output_file",
                     f"{where}: stdout must be an output_file placeholder")
