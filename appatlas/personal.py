"""Personal in-memory cards. Edits are drafts, exports are immutable local snapshots."""

import copy
import json
import os
import re
import threading
import tempfile
import unicodedata
from pathlib import Path

from . import package, schema, status

COLORS = {"approved": "#16803c", "native_verified": "#16803c", "tested_once": "#b7791f",
          "reported": "#b7791f", "unverified": "#64748b", "recheck": "#b7791f",
          "blocked": "#b91c1c", "incompatible": "#b91c1c", "carried": "#b7791f"}
PRIORITY = {"cli": 0, "apple_event": 0, "adapter": 0, "shortcut": 1,
            "url": 1, "menu": 1, "hotkey": 1, "accessibility": 2, "midi": 0, "visual": 3}


def tokens(text):
    text = unicodedata.normalize("NFKD", text.casefold())
    return set(re.findall(r"[a-z0-9]+", "".join(c for c in text if not unicodedata.combining(c))))


def merge(base, local, incoming):
    """Three-way JSON merge, with explicit conflicts. Never select a conflicting value."""
    missing = object()
    conflicts = []

    def walk(b, left, r, path):
        if left == r or r == b:
            return missing if left is missing else copy.deepcopy(left)
        if left == b:
            return missing if r is missing else copy.deepcopy(r)
        if all(isinstance(v, dict) for v in (b, left, r)):
            result = {}
            for k in sorted(b.keys() | left.keys() | r.keys()):
                value = walk(b.get(k, missing), left.get(k, missing), r.get(k, missing), path + [k])
                if value is not missing:
                    result[k] = value
            return result
        if path and path[-1] in ("actions", "routes") and all(isinstance(v, list) for v in (b, left, r)):
            maps = [{x["id"]: x for x in v} for v in (b, left, r)]
            value = walk(*maps, path)
            return list(value.values())
        conflicts.append("/" + "/".join(path))
        return copy.deepcopy(left) if left is not missing else missing

    result = walk(base, local, incoming, [])
    return {"card": result, "conflicts": conflicts}


class Workspace:
    """One caller-owned RAM workspace. No implicit network, execution or publication."""

    def __init__(self, owner):
        schema.text(owner, "owner")
        self.owner = owner
        self._cards = {}
        self._index = {}
        self._postings = {}
        self._lock = threading.RLock()
        self.generation = 0

    def put(self, card, *, receipts=(), notes=None, expected=None):
        card = copy.deepcopy(schema.validate(copy.deepcopy(card)))
        key = card["id"]
        with self._lock:
            current = self._cards.get(key)
            schema.need(current is None and expected is None
                        or current is not None and current["digest"] == expected,
                        "card changed")
            entry = {"card": card, "receipts": copy.deepcopy(list(receipts)),
                     "notes": copy.deepcopy(notes or {}), "digest": schema.digest(card),
                     "revision": 1 if current is None else current["revision"] + 1}
            # Index the JSON contract and advisory robot notes. They never become instructions.
            entries = {}
            for action in card["actions"]:
                aid = action["id"]
                note = entry["notes"].get(aid, "")
                schema.need(isinstance(note, str), "note must be text")
                entries[aid] = tokens(json.dumps([card["app"], action, note], ensure_ascii=False))
            for aid, old_words in self._index.get(key, {}).items():
                for word in old_words:
                    self._postings[word].discard((key, aid))
                    if not self._postings[word]:
                        del self._postings[word]
            for aid, words in entries.items():
                for word in words:
                    self._postings.setdefault(word, set()).add((key, aid))
            self._cards[key] = entry
            self._index[key] = entries
            self.generation += 1
            return entry["digest"]

    def get(self, key):
        with self._lock:
            return copy.deepcopy(self._cards[key])

    def edit(self, key, card, *, expected, revision=None):
        schema.need(key == card["id"], "edit cannot change identity")
        with self._lock:
            old = self.get(key)
            schema.need(revision is None or old["revision"] == revision, "card revision changed")
            return self.put(card, receipts=old["receipts"], notes=old["notes"], expected=expected)

    def note(self, key, action, text, *, expected, revision=None):
        with self._lock:
            old = self.get(key)
            schema.need(revision is None or old["revision"] == revision, "card revision changed")
            schema.need(action in self._index[key], "unknown action")
            notes = {**old["notes"], action: text}
            return self.put(old["card"], receipts=old["receipts"], notes=notes, expected=expected)

    def find(self, query, *, limit=10):
        schema.need(isinstance(query, str) and type(limit) is int and limit > 0,
                    "expected query text and positive limit")
        wanted = tokens(query)
        if not wanted:
            return []
        with self._lock:
            groups = sorted((self._postings.get(word, set()) for word in wanted), key=len)
            matches = set(groups[0]).intersection(*groups[1:])
            found = []
            for key, aid in sorted(matches)[:limit]:
                entry = self._cards[key]
                action = next(a for a in entry["card"]["actions"] if a["id"] == aid)
                found.append({"card": key, "action": aid, "digest": entry["digest"],
                              "title": action["title"], "effect": action["effect"],
                              "capability": action["capability"],
                              "note": entry["notes"].get(aid, ""),
                              "generation": self.generation, "revision": entry["revision"]})
            return found

    def routes(self, key, aid, host):
        item = self.get(key)
        card = item["card"]
        action = next(a for a in card["actions"] if a["id"] == aid)
        rows = status.rank(card, action, item["receipts"], host)
        for row in rows:
            row["color"] = COLORS[row["status"]]
            row["priority"] = PRIORITY[row["kind"]]
            row["usable_evidence"] = row["status"] in (
                "tested_once", "reported", "native_verified", "approved")
        return sorted(rows, key=lambda x: (not x["usable_evidence"], x["priority"],
                                          not x["ack_reliable"], x.get("p95_ms", float("inf"))))

    def describe(self, key, aid, host):
        with self._lock:
            item = self.get(key)
            action = next(a for a in item["card"]["actions"] if a["id"] == aid)
            rows = self.routes(key, aid, host)
            return {"card": key, "version": item["card"]["version"],
                    "revision": item["revision"], "generation": self.generation,
                    "action": action, "routes": rows, "note": item["notes"].get(aid, ""),
                    "contract_digest": schema.action_digest(item["card"], action,
                                                            action["routes"][0]),
                    "execution_authorized": False}

    def import_package(self, raw, *, expected_sha256):
        schema.need(schema.digest(raw) == expected_sha256, "package hash mismatch")
        item = package.load(raw)
        key = item["card"]["id"]
        with self._lock:
            schema.need(key not in self._cards, "existing personal card requires explicit merge")
            return self.put(item["card"], receipts=item["receipts"])

    def merge(self, key, base, incoming, *, expected):
        local = self.get(key)
        schema.need(base["id"] == incoming["id"] == key, "wrong merge identity")
        schema.validate(base)
        schema.validate(incoming)
        result = merge(base, local["card"], incoming)
        if not result["conflicts"]:
            self.edit(key, result["card"], expected=expected)
        return result

    def save(self, key, folder):
        """Allocate monotonically numbered snapshots with O_EXCL, including across processes."""
        item = self.get(key)
        folder = Path(folder)
        schema.need(not folder.is_symlink() and not any(p.is_symlink() for p in folder.parents),
                    "linked personal folder")
        folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        prefix = item["card"]["id"] + "."
        numbers = [int(p.name[len(prefix):-5]) for p in folder.iterdir()
                   if p.name.startswith(prefix) and p.name[len(prefix):-5].isdigit()
                   and p.name.endswith(".json")]
        number = max(numbers, default=0) + 1
        # Publish only fully written bytes. A process crash cannot expose a partial snapshot.
        fd, temporary = tempfile.mkstemp(prefix=".snapshot-", dir=folder)
        try:
            with os.fdopen(fd, "wb") as stream:
                body = {**item, "format": "kb-personal-card/1", "owner": self.owner}
                stream.write(schema.canonical(body))
                stream.flush()
                os.fsync(stream.fileno())
            while True:
                path = folder / f"{prefix}{number:06d}.json"
                try:
                    os.link(temporary, path)
                    break
                except FileExistsError:
                    number += 1
            return path
        finally:
            os.unlink(temporary)

    export = save

    def load(self, path, *, expected=None):
        """Restore only this owner's snapshot. Schema and digest precede RAM mutation."""
        body = json.loads(Path(path).read_bytes())
        schema.need(body['format'] == 'kb-personal-card/1' and body['owner'] == self.owner,
                    'snapshot belongs to another owner')
        schema.need(schema.digest(body['card']) == body['digest'], 'snapshot changed')
        return self.put(body['card'], receipts=body['receipts'], notes=body['notes'], expected=expected)

    def workflow(self, steps, host):
        """Resolve an ordered declarative recipe against current cards and evidence."""
        seen = set()
        plan = []
        for step in steps:
            schema.need(set(step) == {'id', 'card', 'action', 'digest', 'after', 'params'},
                        'invalid workflow step')
            schema.ident(step['id'], 'step')
            schema.need(step['id'] not in seen and set(step['after']) <= seen,
                        'duplicate step or forward dependency')
            item = self.get(step['card'])
            action = next(a for a in item['card']['actions'] if a['id'] == step['action'])
            matching = {r['id'] for r in action['routes']
                        if step['digest'] == schema.action_digest(item['card'], action, r)}
            schema.need(matching, 'workflow contract changed')
            schema.need(set(step['params']) == set(action['params']), 'missing workflow inputs')
            rows = [r for r in self.routes(step['card'], step['action'], host)
                    if r['route'] in matching]
            schema.need(rows and rows[0]['usable_evidence'], 'workflow requires native trial')
            plan.append({**copy.deepcopy(step), 'routes': rows,
                         'selected_route': rows[0]['route'],
                         'effect': action['effect'], 'requires_current_target_check': True})
            seen.add(step['id'])
        return {'format': 'kb-personal-workflow/1', 'steps': plan, 'executable': False,
                'generation': self.generation}
