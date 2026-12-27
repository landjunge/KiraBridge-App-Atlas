"""Append-only model knowledge. Source references and estimates travel separately."""

import itertools
import json
from datetime import UTC, datetime
from statistics import median

from .sources import link

SCHEMA = """
CREATE TABLE IF NOT EXISTS knowledge(
 config TEXT, version INTEGER, recorded INTEGER, body TEXT,
 PRIMARY KEY(config,version));
CREATE TRIGGER IF NOT EXISTS knowledge_lock BEFORE UPDATE ON knowledge
 BEGIN SELECT RAISE(ABORT,'immutable'); END;
CREATE TRIGGER IF NOT EXISTS knowledge_retain BEFORE DELETE ON knowledge
 BEGIN SELECT RAISE(ABORT,'immutable'); END;
"""


def add(radar, documents):
    from .store import amount, parse_config, text

    db = radar.db
    added = 0
    with db:
        db.execute("BEGIN IMMEDIATE")
        for document in documents:
            config = parse_config(document["specs"])
            version = amount(document["version"], 1)
            recorded = amount(document["recorded"], 1)
            if recorded > radar.clock() or not document["sources"]:
                raise ValueError("Stand und Belege prüfen")
            for ref in document["sources"]:
                link(ref)
            for key in ("facts", "estimates", "checks"):
                if not isinstance(document[key], list):
                    raise TypeError("Listen erforderlich")
                for value in document[key]:
                    text(value)
            body = json.dumps(document, sort_keys=True, allow_nan=False)
            last = db.execute(
                "SELECT version,recorded,body FROM knowledge WHERE config=? ORDER BY version DESC LIMIT 1",
                (config,),
            ).fetchone()
            if last and body == last["body"]:
                continue
            if version != (last["version"] + 1 if last else 1) or (
                last and last["recorded"] > recorded
            ):
                raise ValueError("Veraltete oder fehlende Wissensversion")
            db.execute("INSERT INTO knowledge VALUES(?,?,?,?)", (config, version, recorded, body))
            added += 1
    return added


def read(radar, specs):
    from .store import parse_config

    return [
        json.loads(row[0])
        for row in radar.db.execute(
            "SELECT body FROM knowledge WHERE config=? ORDER BY version DESC",
            (parse_config(specs),),
        )
    ]


def forecast(series, now):
    """Robust one-month baseline. Require six completed, consecutive, recent months."""
    date = datetime.fromtimestamp(now, UTC)
    months = [
        f"{(date.year * 12 + date.month - 1 - i) // 12:04}-{(date.month - 1 - i) % 12 + 1:02}"
        for i in range(6, 0, -1)
    ]
    values = [row["median"] for row in series if row["month"] in months and row["n"] >= 5]
    if len(values) != 6:
        return None
    changes = [b - a for a, b in itertools.pairwise(values)]
    shift = median(changes)
    error = median(abs(x - shift) for x in changes)
    if abs(shift) + error > 0.25 * values[-1]:
        return None
    return {
        "month": date.strftime("%Y-%m"),
        "estimate": int(values[-1] + shift),
        "median_deviation": int(error),
        "months": 6,
        "periods": months,
    }
