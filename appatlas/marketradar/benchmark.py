"""Reproducible offline load and read benchmark. Always uses a disposable database."""

import argparse
import json
import platform
import sqlite3
import tempfile
from pathlib import Path
from statistics import median
from time import perf_counter

from .demo import SPECS, item
from .store import DAY, Radar

NOW = 1800000000


def rows(count):
    for i in range(count):
        sku = i % 1000
        source = ("ebay", "kleinanzeigen", "quoka")[i % 3]
        sale = i // 1000 < 10
        yield item(
            source,
            str(i),
            NOW - (i % 28 + 1) * DAY,
            40000 + i % 19999,
            specs=SPECS | {"model": f"X{sku:04}"},
            status="sold" if sale else "offer",
            proof=f"fixture-{i}" if sale else "",
        )


def run(count=100000):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "benchmark.db"
        radar = Radar(path, clock=lambda: NOW)
        try:
            start = perf_counter()
            added = radar.ingest(rows(count))
            seconds = perf_counter() - start
            start = perf_counter()
            delta = radar.ingest(r | {"seen": NOW, "price": 30000} for r in sample(count))
            delta_ms = (perf_counter() - start) * 1000
            radar.db.execute("ANALYZE")
            radar.db.commit()
            queries = {}
            for name, params in [
                ("model", {"q": "MacBook X0042 16 512"}),
                (
                    "filtered",
                    {"q": "X0042", "seller": "privat", "ceiling": 52000, "source": "ebay"},
                ),
                ("broad", {"q": "MacBook"}),
                ("advantage", {}),
                ("recent", {"sort": "recent"}),
                ("price", {"sort": "price"}),
            ]:
                times = []
                for attempt in range(31):
                    start = perf_counter()
                    found = radar.search(**params)
                    took = 1000 * (perf_counter() - start)
                    if not found:
                        raise AssertionError(name)
                    if attempt:
                        times.append(took)
                queries[name] = {
                    "hits_returned": len(found),
                    "p50_ms": round(median(times), 2),
                    "p95_ms": round(sorted(times)[28], 2),
                }
            radar.db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            return {
                "database_bytes": path.stat().st_size,
                "python": platform.python_version(),
                "sqlite": sqlite3.sqlite_version,
                "platform": platform.system(),
                "machine": platform.machine(),
                "initial": added,
                "import_seconds": round(seconds, 2),
                "incremental": delta,
                "delta_ms": round(delta_ms, 2),
                "warm_runs": 30,
                "queries": queries,
            }
        finally:
            radar.close()


def sample(count):
    for i in range(count - 100, count):
        yield item(
            ("ebay", "kleinanzeigen", "quoka")[i % 3],
            str(i),
            NOW,
            30000,
            specs=SPECS | {"model": f"X{i % 1000:04}"},
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=100000)
    print(json.dumps(run(parser.parse_args().count), indent=2))
