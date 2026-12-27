"""Versioned device facts, independent of listing lifetime and marketplace."""

import json
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

from .store import amount, norm, text

DATA = Path(__file__).with_name("data")


def lines(path):
    with path.open(encoding="utf-8") as file:
        for line in file:
            yield json.loads(line)


def add(radar, records):
    db = radar.db
    added = 0
    with db:
        db.execute("BEGIN IMMEDIATE")
        for r in records:
            brand, model = norm(text(r["brand"])), text(r["device_id"])
            version = amount(r["revision"], 1)
            stamp = date.fromisoformat(r["as_of"])
            urls = list(r["sources"]) + r.get("repair", {}).get("sources", [])
            for field in ("release", "benchmark"):
                if field in r:
                    urls.append(r[field]["url"])
            if (
                not r["sources"]
                or not brand
                or any(urlsplit(u).scheme != "https" or not urlsplit(u).hostname for u in urls)
            ):
                raise ValueError("Technische Quelle fehlt")
            body = json.dumps(r, sort_keys=True, ensure_ascii=False, allow_nan=False)
            old = db.execute(
                "SELECT revision,body FROM device WHERE brand=? AND model=? ORDER BY revision DESC LIMIT 1",
                (brand, model),
            ).fetchone()
            if old and version <= old[0]:
                if db.execute(
                    "SELECT 1 FROM device WHERE brand=? AND model=? AND revision=? AND body=?",
                    (brand, model, version, body),
                ).fetchone():
                    continue
                raise ValueError("Widerspruch zur Modellversion")
            if (
                version != (old[0] + 1 if old else 1)
                or old
                and stamp < date.fromisoformat(json.loads(old[1])["as_of"])
            ):
                raise ValueError("Revisionsfolge prüfen")
            terms = norm(
                " ".join(
                    [
                        brand,
                        model,
                        text(r["name"]),
                        str(r["year"]),
                        str(r.get("cpu", "")),
                        *r.get("numbers", []),
                        *r.get("identifiers", []),
                        *map(str, r.get("storage_gb", [])),
                    ]
                )
            )
            db.execute("INSERT INTO device VALUES(?,?,?,?,?)", (brand, model, version, terms, body))
            added += 1
    return added


def seed(radar):
    return {
        "models": add(radar, lines(DATA / "apple.jsonl")),
        "offers": radar.ingest(lines(DATA / "offers.jsonl")),
    }


def lookup(radar, specs):
    row = radar.db.execute(
        "SELECT body FROM device WHERE brand=? AND model=? ORDER BY revision DESC LIMIT 1",
        (norm(specs.get("brand", "")), specs["model"]),
    ).fetchone()
    return json.loads(row[0]) if row else None


def devices(radar, q="", offset=0, limit=20):
    words = norm(q).split()
    if "," in q:
        words = [q.strip().casefold()]
    if amount(limit, 1) > 100 or amount(offset) > 1000000 or len(words) > 16:
        raise ValueError("Suchbereich prüfen")
    where = (
        "WHERE revision=(SELECT max(x.revision) FROM device x WHERE x.brand=d.brand AND x.model=d.model)"
        + " AND instr(terms,?)" * len(words)
    )
    if "," in q:
        where = where.replace("instr(terms,?)", "lower(model)=?")
    sql = " FROM device d " + where
    count = radar.db.execute("SELECT count(*)" + sql, words).fetchone()[0]
    rows = radar.db.execute(
        "SELECT body"
        + sql
        + " ORDER BY json_extract(body,'$.repair') IS NULL,json_extract(body,'$.year') DESC,brand,model LIMIT ? OFFSET ?",
        (*words, limit, offset),
    )
    return {"total": count, "devices": [json.loads(x[0]) for x in rows]}


def compare(radar, ids):
    if not isinstance(ids, list) or not 1 <= len(ids) <= 20:
        raise ValueError("1 bis 20 Angebote wählen")
    results = []
    for i in ids:
        found = radar.search(observation=i)
        if not found:
            raise ValueError("Angebot überholt oder nicht vergleichbar")
        row = found[0]
        device = lookup(radar, row["specs"]) or {}
        bench = device.get("benchmark")
        if not bench or not row["total"] or row.get("blocked"):
            continue
        results.append(
            {k: row[k] for k in ("id", "specs", "source", "seller", "grade", "total", "seen")}
            | {
                "benchmark": bench,
                "multi_per_100_eur": round(bench["multi"] * 10000 / row["total"], 1),
            }
        )
    if len({r["benchmark"]["suite"] for r in results}) > 1:
        raise ValueError("Unterschiedliche Benchmarkreihen")
    return results
