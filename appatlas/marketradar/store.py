"""One private SQLite file per workspace. The immutable log is authoritative."""

import json
import re
import sqlite3
import time
import unicodedata
from statistics import median

from . import knowledge, signals
from .sources import HOSTS, link


def median_cent(values):
    return int(median(values))


DAY = 86400
CONDITIONS = ("gebraucht", "defekt", "retoure", "offen", "generalüberholt", "neu", "b-ware")
SELLERS = ("privat", "händler")
SCHEMA = """
CREATE TABLE IF NOT EXISTS product(
 id INTEGER PRIMARY KEY, title TEXT NOT NULL, config TEXT UNIQUE NOT NULL, specs TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS token(word TEXT, sku INT, PRIMARY KEY(word,sku)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS identity_map(
 source TEXT, listing TEXT, url TEXT, cluster TEXT, sku INT,
 PRIMARY KEY(source,listing), UNIQUE(source,url));
CREATE INDEX IF NOT EXISTS cluster_id ON identity_map(cluster);
CREATE TABLE IF NOT EXISTS evidence(proof TEXT PRIMARY KEY,cluster TEXT,price INTEGER);
CREATE TABLE IF NOT EXISTS device(brand TEXT,model TEXT,revision INTEGER,terms TEXT,body TEXT,
 PRIMARY KEY(brand,model,revision));
CREATE TRIGGER IF NOT EXISTS device_lock BEFORE UPDATE ON device
 BEGIN SELECT RAISE(ABORT,'immutable'); END;
CREATE TRIGGER IF NOT EXISTS device_retain BEFORE DELETE ON device
 BEGIN SELECT RAISE(ABORT,'immutable'); END;
CREATE TABLE IF NOT EXISTS flagged(id INTEGER PRIMARY KEY);
CREATE TABLE IF NOT EXISTS observation(
 id INTEGER PRIMARY KEY, sku INTEGER NOT NULL,cluster TEXT NOT NULL,source TEXT,listing TEXT,
 seen INTEGER,status TEXT, seller TEXT,grade TEXT,segment TEXT,price INTEGER,
 shipping INTEGER, fees INTEGER, overhead INTEGER, total INTEGER, ends INTEGER,
 extra TEXT, UNIQUE(source,listing,seen));
CREATE INDEX IF NOT EXISTS timeline ON observation(cluster,seen DESC);
CREATE INDEX IF NOT EXISTS cohort ON observation(sku,seller,grade,status,seen);
CREATE TRIGGER IF NOT EXISTS immutable BEFORE UPDATE ON observation
 BEGIN SELECT RAISE(ABORT,'immutable'); END;
CREATE TRIGGER IF NOT EXISTS retain BEFORE DELETE ON observation
 BEGIN SELECT RAISE(ABORT,'immutable'); END;
CREATE TABLE IF NOT EXISTS head(cluster TEXT PRIMARY KEY,id INT,sku INT,status TEXT,seen INT,
 seller TEXT,grade TEXT,segment TEXT,total INT,source TEXT,ends INT,part_expiry INT,gain INT);
CREATE INDEX IF NOT EXISTS gain_order ON head(status,gain DESC,seen DESC,cluster);
CREATE INDEX IF NOT EXISTS repair_expiry ON head(part_expiry);
CREATE UNIQUE INDEX IF NOT EXISTS head_id ON head(id);
CREATE INDEX IF NOT EXISTS market ON head(sku,status,seller,grade,seen,total);
CREATE INDEX IF NOT EXISTS by_price ON head(status,(total IS NULL),total,cluster);
CREATE INDEX IF NOT EXISTS by_time ON head(status,seen DESC,cluster);
CREATE INDEX IF NOT EXISTS by_source ON head(source,status,seen DESC);
CREATE TABLE IF NOT EXISTS reference(sku INT,seller TEXT,segment TEXT,n INT,low INT,mid INT,
 high INT,expires INT,PRIMARY KEY(sku,seller,segment));
CREATE INDEX IF NOT EXISTS expiry ON reference(expires);
CREATE TABLE IF NOT EXISTS watch(cluster TEXT PRIMARY KEY,baseline INT,ceiling INT,watched INT);
CREATE TABLE IF NOT EXISTS feed(source TEXT PRIMARY KEY,cursor TEXT,last INT);
CREATE TABLE IF NOT EXISTS attempt(source TEXT PRIMARY KEY,stamp INT);

"""


def norm(value):
    return " ".join(re.findall(r"\w+", unicodedata.normalize("NFKC", value).casefold()))


def amount(value, minimum=0):
    if type(value) is not int or not minimum <= value <= 10**10:
        raise ValueError("Ganze Centbeträge bzw. positive Ganzzahlen erforderlich")
    return value


def text(v):
    if not isinstance(v, str) or not v.strip() or len(v) > 500:
        raise ValueError("Text fehlt oder ist zu lang")
    return v.strip()


def parse_config(spec):
    fields = ("model", "year", "cpu", "ram", "ssd")
    if isinstance(spec, dict) and spec.get("category") and spec["category"] != "computer":
        fields = ("model", "category", "variant")
    if not isinstance(spec, dict) or not set(fields) <= spec.keys():
        raise ValueError("Modell, Jahr, CPU, RAM und SSD erforderlich")
    clean = {k: norm(text(v)) if isinstance(v, str) else amount(v, 1) for k, v in spec.items()}
    if "category" in fields:
        if not all(norm(text(spec[k])) for k in fields):
            raise ValueError("Kategorie und Variante erforderlich")
        return json.dumps(clean, sort_keys=True, ensure_ascii=False)
    for key in ("year", "ram", "ssd"):
        amount(clean[key], 1)
    if not clean["model"] or not clean["cpu"] or not 1970 <= clean["year"] <= 2100:
        raise ValueError("Konfiguration prüfen")
    return json.dumps(clean, sort_keys=True, ensure_ascii=False)


def repair_cost(row, config, now):
    if row["grade"] != "defekt":
        return 0, None
    fault = text(row["defect"])
    quotes = []
    for part in row.get("parts", []):
        source = part["source"]
        if source not in HOSTS:
            raise ValueError("Unbekannte Ersatzteilquelle")
        link(part["url"], source)
        link(part["guide"])
        text(part["tools"])
        text(part["difficulty"])
        text(part["risk_note"])
        stamp = amount(part["seen"], 1)
        if (
            part.get("compatible") is not True
            or parse_config(part["specs"]) != config
            or part.get("defect") != fault
            or not now - 30 * DAY <= stamp <= now
        ):
            continue
        if source == "alibaba" and not {"min_qty", "import_cost"} <= part.keys():
            continue
        if not part.get("part_number") or part.get("available") is not True:
            continue
        qty = amount(part.get("min_qty", 1), 1)
        if qty > 10000:
            raise ValueError("Mindestmenge prüfen")
        landed = (
            amount(part["price"]) * qty
            + amount(part["shipping"])
            + amount(part["fees"])
            + amount(part.get("import_cost", 0))
        )
        cost = landed + sum(amount(part[k]) for k in ("tools_cost", "labour", "risk"))
        if part.get("service_total") is not None:
            amount(part["service_total"], 1)
        if part.get("minutes") is not None:
            amount(part["minutes"], 1)
        part = part | {"landed": landed, "min_qty": qty, "unit_landed": (landed + qty - 1) // qty}
        if part["price"] and part["risk"]:
            quotes.append((cost, part))
    return min(quotes, key=lambda p: p[0]) if quotes else (None, None)


class Radar:
    def __init__(self, path=":memory:", clock=time.time):
        self.clock = clock
        self.db = db = sqlite3.connect(path, timeout=10)
        db.row_factory = sqlite3.Row
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if (
            version not in (0, 1)
            or db.execute("PRAGMA application_id").fetchone()[0] not in (0x4D524452,)
            and (version or db.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone())
        ):
            db.close()
            raise ValueError("Datenbankversion nicht unterstützt")
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("PRAGMA cache_size=-65536")
        db.execute("PRAGMA temp_store=MEMORY")
        db.executescript(
            "BEGIN IMMEDIATE;"
            + SCHEMA
            + knowledge.SCHEMA
            + "PRAGMA application_id=0x4D524452; PRAGMA user_version=1; COMMIT;"
        )

    def close(self):
        self.db.close()

    def ingest(self, rows, *, source=None, cursor=None, expected=None):
        """One atomic delta, including owner cursor. No network or polling."""
        db = self.db
        now = int(self.clock())
        added = 0
        dirty = set()
        configs = {}
        aliases = set()
        with db:
            db.execute("BEGIN IMMEDIATE")
            if source:
                old = db.execute("SELECT cursor FROM feed WHERE source=?", (source,)).fetchone()
                if (
                    source not in HOSTS
                    or (old[0] if old else None) != expected
                    or text(cursor) == expected
                ):
                    raise ValueError("Falscher Quellenstand")
            for r in rows:
                src = r["source"]
                if (
                    src not in HOSTS
                    or (source and source != src)
                    or r.get("currency") != "EUR"
                    or r.get("country") != "DE"
                ):
                    raise ValueError("Nur zugeordnete EUR-Daten für Deutschland")
                for flag in ("blocked", "cost_incomplete"):
                    if flag in r and type(r[flag]) is not bool:
                        raise ValueError("Status prüfen")
                listing = text(r["listing"])
                if listing != r["listing"]:
                    raise ValueError("Angebots-ID nicht normalisiert")
                url = link(r["url"], src)
                seen = amount(r["seen"], 1)
                status = r["status"]
                seller, grade = r["seller"], r["grade"]
                if (
                    seen > now
                    or seller not in SELLERS
                    or grade not in CONDITIONS
                    or status not in ("offer", "sold", "reported", "closed")
                ):
                    raise ValueError("Zeitpunkt, Zustand oder Status ungültig")
                if status == "sold":
                    text(r["proof"])
                if grade != "defekt" and (r.get("defect") or r.get("parts")):
                    raise ValueError("Defekt muss als solcher bewertet werden")
                price = amount(r["price"], 1)
                shipping, fees = amount(r["shipping"]), amount(r["fees"])
                ends = amount(r.get("ends", 0))
                if ends > 4102444800:
                    raise ValueError("Zeitangabe in Sekunden erforderlich")
                if ends and (src != "ebay" or status != "offer" or ends <= seen):
                    raise ValueError("Auktionszeit prüfen")
                config = parse_config(r["specs"])
                title = text(r["title"])
                if config not in configs:
                    db.execute(
                        "INSERT OR IGNORE INTO product(title,config,specs) VALUES(?,?,?)",
                        (title, config, json.dumps(r["specs"])),
                    )
                    sku = db.execute("SELECT id FROM product WHERE config=?", (config,)).fetchone()[
                        0
                    ]
                    configs[config] = sku
                sku = configs[config]
                if (title, sku) not in aliases:
                    aliases.add((title, sku))
                    words = norm(title + " " + " ".join(map(str, r["specs"].values()))).split()
                    db.executemany(
                        "INSERT OR IGNORE INTO token VALUES(?,?)", [(w, sku) for w in set(words)]
                    )
                cluster = (
                    "match:" + text(r["same_item"]) if r.get("same_item") else src + ":" + listing
                )
                db.execute(
                    "INSERT OR IGNORE INTO identity_map VALUES(?,?,?,?,?)",
                    (src, listing, url, cluster, sku),
                )
                ident = db.execute(
                    "SELECT url,cluster,sku FROM identity_map WHERE source=? AND listing=?",
                    (src, listing),
                ).fetchone()
                if (
                    not ident
                    or tuple(ident) != (url, cluster, sku)
                    or db.execute(
                        "SELECT 1 FROM identity_map WHERE cluster=? AND sku!=?", (cluster, sku)
                    ).fetchone()
                ):
                    raise ValueError("Doppelte URL oder widersprüchliche Produktzuordnung")
                if status == "sold":
                    proof = text(r["proof"])
                    db.execute(
                        "INSERT OR IGNORE INTO evidence VALUES(?,?,?)", (proof, cluster, price)
                    )
                    if tuple(
                        db.execute(
                            "SELECT cluster,price FROM evidence WHERE proof=?", (proof,)
                        ).fetchone()
                    ) != (cluster, price):
                        raise ValueError("Verkaufsbeleg bereits anderweitig verwendet")
                segment = "gebraucht" if grade == "defekt" else grade
                repair, part = repair_cost(r, config, seen)
                missing = amount(r["accessory_cost"]) if r.get("missing") else 0
                overhead = (
                    None
                    if repair is None or r.get("cost_incomplete") or r.get("blocked")
                    else shipping + fees + missing + repair
                )
                total = None if overhead is None else price + overhead
                extra = json.dumps(r, sort_keys=True, ensure_ascii=False, allow_nan=False)
                result = db.execute(
                    """INSERT OR IGNORE INTO observation
                    VALUES(NULL,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (
                        sku,
                        cluster,
                        src,
                        listing,
                        seen,
                        status,
                        seller,
                        grade,
                        segment,
                        price,
                        shipping,
                        fees,
                        overhead,
                        total,
                        ends,
                        extra,
                    ),
                )
                if not result.rowcount:
                    if (
                        db.execute(
                            "SELECT extra FROM observation WHERE source=? AND listing=? AND seen=?",
                            (src, listing, seen),
                        ).fetchone()[0]
                        != extra
                    ):
                        raise ValueError("Widersprüchliche Beobachtung")
                    continue
                if signals.inspect(r):
                    db.execute("INSERT INTO flagged VALUES(?)", (result.lastrowid,))
                added += 1
                old = db.execute(
                    "SELECT status,seen FROM head WHERE cluster=?", (cluster,)
                ).fetchone()
                if old and (
                    old["seen"] > seen or (old["seen"] == seen and old["status"] == "sold")
                ):
                    continue
                if status == "sold" or (old and old["status"] == "sold"):
                    dirty.add(sku)
                db.execute(
                    "INSERT OR REPLACE INTO head VALUES(?,?,?,?,?,?,?,?,?,?,?,?,NULL)",
                    (
                        cluster,
                        result.lastrowid,
                        sku,
                        status,
                        seen,
                        seller,
                        grade,
                        segment,
                        total,
                        src,
                        ends,
                        part["seen"] + 30 * DAY if part else None,
                    ),
                )
                if status == "offer" and sku not in dirty:
                    self._price("cluster", cluster)
            if source:
                db.execute("INSERT OR REPLACE INTO feed VALUES(?,?,?)", (source, cursor, now))
            self._refresh(dirty, now)
        return added

    def _price(self, key, value):
        self.db.execute(
            f"""UPDATE head SET gain=(SELECT mid-head.total FROM reference
            WHERE sku=head.sku AND seller=head.seller AND segment=head.segment AND n>=3)
            WHERE {key}=? AND status='offer'""",
            (value,),
        )

    def _refresh(self, dirty, now):
        if self.db.execute("SELECT 1 FROM head WHERE part_expiry<? LIMIT 1", (now,)).fetchone():
            self.db.execute(
                "UPDATE head SET total=NULL,gain=NULL,part_expiry=NULL WHERE part_expiry<?", (now,)
            )
        db = self.db
        dirty.update(r[0] for r in db.execute("SELECT sku FROM reference WHERE expires<=?", (now,)))
        for sku in dirty:
            db.execute("DELETE FROM reference WHERE sku=?", (sku,))
            groups = {}
            for r in db.execute(
                """SELECT seller,grade,total,seen FROM head WHERE sku=? AND status='sold'
                AND grade!='defekt' AND seen>? AND total IS NOT NULL""",
                (sku, now - 90 * DAY),
            ):
                groups.setdefault((r[0], r[1]), []).append((r[2], r[3]))
            for (seller, grade), data in groups.items():
                values, times = zip(*data)
                db.execute(
                    "INSERT INTO reference VALUES(?,?,?,?,?,?,?,?)",
                    (
                        sku,
                        seller,
                        grade,
                        len(values),
                        min(values),
                        median_cent(values),
                        max(values),
                        min(times) + 90 * DAY,
                    ),
                )

            self._price("sku", sku)

    def search(
        self,
        q="",
        *,
        source="",
        seller="",
        grade="",
        defects=False,
        age=30,
        ceiling=None,
        sort="advantage",
        limit=50,
        offset=0,
        sku=None,
        watch=False,
        warnings=False,
        observation=None,
    ):
        now = int(self.clock())
        with self.db:
            self._refresh(set(), now)
        if amount(limit, 1) > 200 or amount(age, 1) > 3650 or amount(offset) > 1000000:
            raise ValueError("Suchbereich zu groß")
        clauses = ["h.status='offer'", "h.seen>=?", "(h.ends=0 OR h.ends>?)"]
        args = [now - age * DAY, now]
        if observation is not None:
            clauses.append("h.id=?")
            args.append(amount(observation, 1))
        if type(defects) is not bool or type(watch) is not bool:
            raise ValueError("Filter muss boolesch sein")
        if not defects:
            clauses.append("h.grade!='defekt'")
        for col, val in (("source", source), ("seller", seller), ("grade", grade), ("sku", sku)):
            if val:
                clauses.append(f"h.{col}=?")
                args.append(val)
        if ceiling is not None:
            clauses.append("h.total<=?")
            args.append(amount(ceiling))
        words = norm(q).split()
        if len(words) > 12 or (q.strip() and not words):
            raise ValueError("Bis zu zwölf Suchbegriffe eingeben")
        selective = False
        if words:
            terms = " INTERSECT ".join(
                "SELECT sku FROM token WHERE word>=? AND word<?" for w in words
            )
            values = [v for word in words for v in (word, word + chr(0x10FFFF))]
            hits = [r[0] for r in self.db.execute(terms + " LIMIT 33", values)]
            if not hits:
                return []
            if len(hits) <= 32:
                selective = True
                clauses.append("h.sku IN (" + ",".join("?" for _ in hits) + ")")
                args.extend(hits)
            else:
                clauses.append(f"h.sku IN ({terms})")
                args.extend(values)
        if type(warnings) is not bool:
            raise ValueError("Hinweisfilter prüfen")
        if warnings:
            clauses.append("(h.id IN (SELECT id FROM flagged) OR (r.n>=3 AND h.total*2<r.mid))")
        if watch:
            clauses.append("w.cluster IS NOT NULL")
        order = {
            "advantage": "advantage DESC,h.seen DESC",
            "price": "h.total IS NULL,h.total",
            "recent": "h.seen DESC",
        }[sort]
        index = ""
        if observation is None:
            if selective or sku:
                index = "INDEXED BY market"
            elif not source:
                index = (
                    "INDEXED BY "
                    + {"advantage": "gain_order", "price": "by_price", "recent": "by_time"}[sort]
                )
        sql = f"""SELECT o.id,o.extra,h.sku,h.cluster,h.total,o.overhead,
            r.n,r.low,r.mid,r.high,h.gain advantage,
            w.baseline,w.ceiling FROM head h {index} JOIN observation o ON o.id=h.id
            LEFT JOIN reference r ON r.sku=h.sku AND r.seller=h.seller AND r.segment=h.segment
            LEFT JOIN watch w ON w.cluster=h.cluster WHERE {" AND ".join(clauses)}
            ORDER BY {order},h.cluster LIMIT ? OFFSET ?"""
        return [self._view(r, now) for r in self.db.execute(sql, (*args, limit, offset))]

    def _view(self, row, now):
        d = dict(row)
        raw = json.loads(d.pop("extra"))
        repair, part = repair_cost(raw, parse_config(raw["specs"]), now)
        if raw["grade"] == "defekt" and (
            repair is None
            or d["total"]
            != raw["price"]
            + raw["shipping"]
            + raw["fees"]
            + repair
            + (raw["accessory_cost"] if raw.get("missing") else 0)
        ):
            d.update(total=None, advantage=None, overhead=None)
        count = (
            self.db.execute(
                "SELECT COUNT(*) FROM identity_map WHERE cluster=?", (d["cluster"],)
            ).fetchone()[0]
            if d["cluster"].startswith("match:")
            else 1
        )
        flags = ["Gesamtkosten offen"] if raw.get("cost_incomplete") else []
        hints = signals.inspect(raw)
        if (d["n"] or 0) >= 3 and d["total"] and d["total"] * 2 < d["mid"]:
            hints.append("Unter halbem Verkaufsmedian der Ausstattung inklusive Nebenkosten")
        if count > 1:
            flags.append(f"{count} verknüpfte Inserate")
        if (
            d["mid"]
            and d["total"]
            and (d["n"] or 0) >= 3
            and (d["total"] * 2 < d["mid"] or d["total"] > 2 * d["mid"])
        ):
            flags.append("Auffälliger Gesamtpreis im Vergleich zum Median")
        if raw["grade"] == "defekt" and d["advantage"] is not None and d["advantage"] <= 0:
            flags.append("Reparatur und Nebenkosten verbrauchen den Vorteil")
        if raw.get("blocked"):
            flags.append("Gerätesperre oder ungeklärtes Risiko")
        return (
            raw
            | d
            | {
                "repair": repair,
                "flags": flags,
                "signals": hints,
                "part": part,
                "age_days": (now - raw["seen"]) // DAY,
                "confidence": "gering"
                if (d["n"] or 0) < 3
                else "begrenzt"
                if d["n"] < 10
                else "breiter",
            }
        )

    def watch(self, observation, ceiling=None):
        with self.db:
            result = self.db.execute(
                """INSERT INTO watch SELECT cluster,id,?,?
                FROM head WHERE id=? AND status='offer' ON CONFLICT(cluster) DO UPDATE SET ceiling=excluded.ceiling""",
                (None if ceiling is None else amount(ceiling), int(self.clock()), observation),
            )
            if not result.rowcount:
                raise ValueError("Angebot überholt")

    def unwatch(self, cluster):
        with self.db:
            return self.db.execute("DELETE FROM watch WHERE cluster=?", (text(cluster),)).rowcount

    def changes(self):
        with self.db:
            self._refresh(set(), int(self.clock()))
        return [
            dict(r)
            for r in self.db.execute(
                """SELECT w.cluster,h.source,h.status,h.seen,h.id,h.total,h.gain AS advantage,
            old.price AS before,o.price AS current,o.price-old.price delta,w.ceiling,
            h.status='offer' AND h.seen>=? AND (h.ends=0 OR h.ends>?) AND w.ceiling IS NOT NULL AND h.total IS NOT NULL AND h.total<=w.ceiling AS reached FROM watch w
            JOIN head h USING(cluster) JOIN observation old ON old.id=w.baseline
            JOIN observation o ON o.id=h.id ORDER BY h.seen DESC""",
                (int(self.clock()) - 30 * DAY, int(self.clock())),
            )
        ]

    def refresh(self, source, reader):
        """One due, pre-authorized local handoff per day. No retries or network fallback."""
        if source not in HOSTS:
            raise ValueError("Unbekannte Quelle")
        stamp = int(self.clock())
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            state = self.db.execute(
                "SELECT cursor,last FROM feed WHERE source=?", (source,)
            ).fetchone()
            previous_attempt = self.db.execute(
                "SELECT stamp FROM attempt WHERE source=?", (source,)
            ).fetchone()
            if (state and stamp - state["last"] < DAY) or (
                previous_attempt and stamp - previous_attempt[0] < DAY
            ):
                return {"state": "not_due"}
            previous = state["cursor"] if state else None
            self.db.execute("INSERT OR REPLACE INTO attempt VALUES(?,?)", (source, stamp))
        result = reader(source, previous)
        if result.get("state") != "authorized" or result.get("source") != source:
            return {"state": "blocked"}
        return {
            "state": "imported",
            "count": self.ingest(
                result["rows"], source=source, cursor=result["cursor"], expected=previous
            ),
        }

    def history(self, cluster):
        return [
            dict(r)
            for r in self.db.execute(
                """SELECT id,source,listing,seen,status,price,
            shipping,fees,total,grade FROM observation WHERE cluster=? ORDER BY seen,id""",
                (cluster,),
            )
        ]

    def trends(self, sku, days=1095):
        # One observation per physical item, month and channel. No weighting by poll frequency.
        groups = {}
        for r in self.db.execute(
            """WITH ranked AS (
            SELECT seller,grade,status,cluster,seen,total,strftime('%Y-%m',seen,'unixepoch') m,
            row_number() OVER (PARTITION BY seller,grade,status,cluster,strftime('%Y-%m',seen,'unixepoch')
            ORDER BY seen DESC,id DESC) pos FROM observation WHERE sku=? AND seen>=?
            AND status IN ('sold','offer') AND total IS NOT NULL AND grade!='defekt')
            SELECT * FROM ranked WHERE pos=1""",
            (
                sku,
                int(self.clock()) - amount(days, 1) * DAY,
            ),
        ):
            groups.setdefault((r["seller"], r["grade"], r["status"]), {}).setdefault(
                r["m"], []
            ).append(r["total"])
        out = []
        for key, months in groups.items():
            series = []
            for month, values in sorted(months.items()):
                mid = median_cent(values)
                series.append(
                    {
                        "month": month,
                        "n": len(values),
                        "low": min(values),
                        "high": max(values),
                        "median": mid,
                        "change": mid - series[-1]["median"] if series else None,
                    }
                )
            seasons = {}
            for m in series:
                seasons.setdefault(m["month"][5:], []).append(m["median"])
            start, end = series[0]["median"], series[-1]["median"]
            out.append(
                {
                    "seller": key[0],
                    "grade": key[1],
                    "status": key[2],
                    "months": series,
                    "forecast": knowledge.forecast(series, int(self.clock()))
                    if key[2] == "sold"
                    else None,
                    "change_pct": round(100 * (end - start) / start, 1)
                    if len(series) > 1
                    else None,
                    "seasonal": {
                        k: {"years": len(v), "median": median_cent(v)}
                        for k, v in seasons.items()
                        if len(v) > 1
                    },
                }
            )
        return out

    def sales(self, row):
        grade = "gebraucht" if row["grade"] == "defekt" else row["grade"]
        result = []
        for r in self.db.execute(
            """SELECT o.source,o.listing,h.seen,h.total,o.extra FROM head h
                JOIN observation o ON o.id=h.id WHERE h.sku=? AND h.status='sold'
                AND h.seller=? AND h.grade=? AND h.seen>? ORDER BY h.seen DESC LIMIT 50""",
            (row["sku"], row["seller"], grade, int(self.clock()) - 90 * DAY),
        ):
            raw = json.loads(r["extra"])
            result.append(
                {
                    "source": r["source"],
                    "listing": r["listing"],
                    "seen": r["seen"],
                    "total": r["total"],
                    "proof": raw["proof"],
                    "url": raw["url"],
                }
            )
        return result
