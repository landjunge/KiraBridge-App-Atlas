"""Contract, accounting and persistence checks and offline catalog checks."""

import sqlite3
import tempfile
from pathlib import Path
from unittest import TestCase

from appatlas.marketradar import catalog, knowledge
from appatlas.marketradar.demo import SPECS, examples, guide, item
from appatlas.marketradar.service import service
from appatlas.marketradar.store import DAY, Radar

NOW = 1800000000


class RadarTest(TestCase):
    def setUp(self):
        self.now = NOW
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "offers.sqlite"
        self.r = self.open()
        self.a = item("ebay", "123456789012", NOW - DAY, 10000, ends=NOW + DAY)
        self.sales = [
            item("quoka", str(i), NOW - 3 * DAY, v, status="sold", proof=f"sale-{i}")
            for i, v in enumerate((22000, 27000, 29000, 31000))
        ]

    def open(self):
        radar = Radar(self.path, clock=lambda: self.now)
        self.addCleanup(radar.close)
        return radar

    def test_retention_and_cursor(self):
        self.assertEqual(self.r.ingest([self.a], source="ebay", cursor="one"), 1)
        self.assertEqual(self.r.ingest([self.a]), 0)
        with self.assertRaises(ValueError):
            self.r.ingest([self.a], source="ebay", cursor="two")
        self.r.ingest(
            [self.a | {"seen": NOW, "price": 9000}], source="ebay", expected="one", cursor="two"
        )
        self.r.ingest([self.a | {"seen": NOW - 5 * DAY, "price": 11000}])
        other = self.open()
        self.assertEqual(other.search()[0]["price"], 9000)
        self.assertEqual(
            [x["price"] for x in other.history("ebay:123456789012")], [11000, 10000, 9000]
        )
        for sql in ("UPDATE observation SET price=0", "DELETE FROM observation"):
            with self.assertRaises(sqlite3.IntegrityError), other.db:
                other.db.execute(sql)

    def test_conflicts_rollback(self):
        for bad in [
            {"price": True},
            {"currency": "USD"},
            {"country": "FR"},
            {"source": "other"},
            {"price": -1},
            {"seen": NOW + 1},
            {"url": "https://ebay.de.bad.invalid/"},
            {"url": "https://ebay.de/path?key=fake"},
            {"price": 9990},
            {"status": "sold", "proof": ""},
            {"listing": "different"},
            {"specs": SPECS | {"ram": 8}},
            {"grade": "unknown"},
        ]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.r.ingest([self.a, self.a | bad])
            self.assertEqual(self.r.search(), [])

    def test_duplicate_proof_and_crosspost(self):
        a = self.a | {"same_item": "same"}
        b = item("quoka", "copy", NOW, 8000, same_item="same")
        self.r.ingest([a, b])
        self.assertEqual(len(self.r.search()), 1)
        self.assertEqual(len(self.r.history("match:same")), 2)
        with self.assertRaises(ValueError):
            self.r.ingest([self.sales[0], self.sales[1] | {"proof": "sale-0"}])

    def test_market_boundaries_and_staleness(self):
        self.r.ingest([self.a] + self.sales)
        for i, patch in enumerate(
            [
                {"seller": "händler"},
                {"grade": "neu"},
                {"status": "reported"},
                {"seen": NOW - 91 * DAY},
                {"specs": SPECS | {"ram": 8}},
                {"status": "offer"},
            ]
        ):
            n = str(40 + i)
            self.r.ingest([item("quoka", n, NOW - 5 * DAY, 500000, status="sold", proof=n) | patch])
        found = self.r.search(q="MacBook A2337 16 512", source="ebay")[0]
        self.assertEqual((found["n"], found["mid"], found["advantage"]), (4, 29000, 18000))
        self.assertEqual(len(self.r.sales(found)), 4)
        self.now += DAY
        self.assertFalse(self.r.search(source="ebay"))
        self.now += 88 * DAY
        self.assertIsNone(self.r.search(age=100)[0]["advantage"])

    def test_changed_sale_updates_only_derived_market(self):
        self.r.ingest([self.a] + self.sales)
        self.r.ingest([self.sales[0] | {"seen": NOW, "status": "closed"}])
        self.assertEqual(self.r.search()[0]["n"], 3)
        self.assertEqual(len(self.r.history("quoka:0")), 2)

    def test_repair_and_filters(self):
        self.r.ingest(examples(NOW))
        self.assertFalse(any(x["grade"] == "defekt" for x in self.r.search()))
        rows = self.r.search(defects=True)
        self.assertEqual(rows[0]["total"], 36250)
        self.assertEqual(rows[0]["repair"], 21050)
        self.assertEqual(rows[0]["part"]["source"], "aliexpress")
        self.assertIsNone(rows[-1]["total"])
        self.assertEqual(len(self.r.search(defects=True, ceiling=37000)), 1)
        self.assertEqual(len(self.r.search(seller="händler", source="amazon")), 6)
        self.assertEqual(self.r.search(grade="offen")[0]["total"], 63800)
        self.assertEqual(self.r.search(sort="price", limit=1)[0]["total"], 44800)
        self.assertEqual(self.r.search(q="unknown"), [])

    def test_unreliable_part_not_free(self):
        raw = next(x for x in examples(NOW) if x.get("parts"))
        for patch in (
            {"compatible": False},
            {"seen": NOW - 32 * DAY},
            {"specs": SPECS | {"year": 2021}},
            {"defect": "Tastatur"},
            {"risk": 0},
        ):
            radar = Radar(clock=lambda: NOW)
            self.addCleanup(radar.close)
            radar.ingest([raw | {"parts": [raw["parts"][0] | patch]}])
            self.assertIsNone(radar.search(defects=True)[0]["total"])
            self.assertFalse(radar.search(defects=True, ceiling=999999))

    def test_bid_and_contract(self):
        self.r.ingest(examples(NOW))
        first = self.r.search(defects=True)[0]
        args = {"id": first["id"], "risk": 2000, "discount": 5000, "limit": 50000}
        a = service(self.r, "bid", **args)
        self.assertEqual(a["market_cap"], 27250)
        self.assertEqual(a["max_bid"], 25950)
        for limit in range(1, 80000, 791):
            v = service(self.r, "bid", **(args | {"limit": limit}))
            if v["max_bid"]:
                self.assertLessEqual(v["max_bid"] + v["overhead"] + v["risk"], limit)
                self.assertLessEqual(v["max_bid"], v["market_cap"])
        for practice, card in [(True, "ebay.uebung"), (False, "ebay.gebot_planen")]:
            result = service(self.r, "draft", **args, approved=25001, practice=practice)
            self.assertFalse(result["submitted"])
            self.assertEqual(result["card"], card)
            self.assertEqual(result["params"]["hoechstgebot"], "250,01")
        with self.assertRaises(ValueError):
            service(self.r, "draft", **args, approved=25951, practice=True)
        self.assertFalse(service(self.r, "question", id=first["id"])["submitted"])

    def test_no_bid_on_sparse_or_expired_market(self):
        self.r.ingest([self.a] + self.sales[:2])
        params = {"id": 1, "limit": 50000, "risk": 0, "discount": 0}
        with self.assertRaises(ValueError):
            service(self.r, "bid", **params)
        self.now += DAY
        with self.assertRaises(ValueError):
            service(self.r, "bid", **params)

    def test_trends(self):
        self.r.ingest(examples(NOW))
        data = self.r.trends(1)
        sold = next(x for x in data if x["status"] == "sold")
        self.assertLess(sold["change_pct"], 0)
        self.assertTrue(sold["seasonal"])
        self.assertTrue(all(x["n"] >= 5 for x in sold["months"]))
        self.assertTrue(any(x["grade"] == "retoure" for x in data))

    def test_watch_does_not_reset(self):
        self.r.ingest([self.a])
        service(self.r, "watch", id=1, ceiling=10000)
        self.r.ingest([self.a | {"seen": NOW, "price": 8500}])
        self.r.watch(2, 9800)
        item = self.open().changes()[0]
        self.assertEqual(item["delta"], -1500)
        self.assertTrue(item["reached"])
        self.now += 2 * DAY
        self.assertFalse(self.r.changes()[0]["reached"])
        service(self.r, "unwatch", cluster=item["cluster"])
        self.assertEqual(self.r.changes(), [])

    def test_refresh_and_provenance(self):
        calls = []

        def local(source, cursor):
            calls.append(cursor)
            return {"source": source, "cursor": "v1", "rows": [self.a], "state": "authorized"}

        self.assertEqual(self.r.refresh("ebay", local)["count"], 1)
        self.assertEqual(self.r.refresh("ebay", local)["state"], "not_due")
        self.assertEqual(calls, [None])
        status = service(self.r, "sources", q="MacBook")
        self.assertEqual(status[0]["draft"]["card"], "ebay.suchen")
        self.assertEqual(status[0]["stufe"], "chatgpt")
        self.assertTrue(all(not x["automatic"] for x in status))
        self.assertEqual(self.r.refresh("quoka", lambda *_: {"state": "login"})["state"], "blocked")

    def test_extension(self):
        self.r.ingest(
            [
                item(
                    "reverb",
                    "amp",
                    NOW,
                    1000,
                    title="Synth",
                    specs={"category": "instrument", "model": "X", "variant": "mk2"},
                )
            ]
        )
        self.assertEqual(self.r.search("Synth mk2")[0]["source"], "reverb")

    def test_external_database_untouched(self):
        other = self.path.with_name("another.db")
        db = sqlite3.connect(other)
        db.execute("CREATE TABLE unrelated(n)")
        db.close()
        before = other.read_bytes()
        with self.assertRaises(ValueError):
            Radar(other)
        self.assertEqual(other.read_bytes(), before)

    def test_alias_and_refresh_stop(self):
        self.r.ingest([self.a | {"title": "Notebook"}, *self.sales])
        self.assertEqual(len(self.r.search("notebook")), 1)
        self.assertEqual(len(self.r.search("macbook")), 1)
        self.assertEqual(self.r.refresh("ebay", lambda *_: {"state": "login"})["state"], "blocked")
        source = service(self.r, "sources")[0]
        self.assertIsNone(source["last"])
        self.assertFalse(source["review_due"])
        self.assertEqual(self.r.refresh("ebay", lambda *_: self.fail("retry"))["state"], "not_due")

    def test_price_index_and_broad_query(self):
        self.r.ingest(
            [
                item("quoka", str(i), NOW, 1000 + i, specs=SPECS | {"model": f"a{i}"})
                for i in range(80)
            ]
        )
        query = []
        self.r.db.set_trace_callback(query.append)
        found = self.r.search("MacBook", sort="price", limit=10, offset=10)
        self.assertEqual(found[0]["price"], 1010)
        self.r.db.set_trace_callback(None)
        plan = self.r.db.execute("EXPLAIN QUERY PLAN " + query[-1]).fetchall()
        self.assertTrue(any("by_price" in r[-1] for r in plan))
        self.assertFalse(any("TEMP B-TREE FOR ORDER BY" in r[-1] for r in plan))


class CatalogTest(TestCase):
    def setUp(self):
        self.r = Radar(clock=lambda: NOW)
        self.addCleanup(self.r.close)
        self.assertEqual(catalog.seed(self.r), {"models": 425, "offers": 14})

    def test_seed(self):
        self.assertEqual(catalog.seed(self.r), {"models": 0, "offers": 0})
        self.assertEqual(service(self.r, "devices")["total"], 425)
        for row in self.r.search():
            self.assertEqual(row["status"], "offer")
            self.assertFalse(row["n"])
            s = row["specs"]
            device = service(self.r, "detail", id=row["id"])["device"]
            self.assertEqual(device["cpu"], s["cpu"])
            self.assertIn(s["ssd"], device["storage_gb"])
            self.assertIn(s["ram"], device["ram_gb"])
            if "boards" in device:
                self.assertIn([s["gpu"], s["ram"], s["ssd"]], device["boards"])
        ref = self.r.search(source="refurbed")[0]
        self.assertEqual([x["price"] for x in self.r.history(ref["cluster"])], [55499, 54899])
        incomplete = self.r.search(source="backmarket")[0]
        self.assertIsNone(incomplete["total"])
        self.assertEqual(service(self.r, "compare", ids=[incomplete["id"]]), [])
        ids = [r["id"] for r in self.r.search()]
        compared = service(self.r, "compare", ids=ids)
        phone = next(r for r in compared if r["total"] == 81900)
        self.assertEqual(phone["multi_per_100_eur"], 930.5)
        self.assertEqual(len(compared), 11)

    def test_matrix(self):
        for r in catalog.lines(catalog.DATA / "apple.jsonl"):
            for gpu, ram, storage in r.get("boards", []):
                self.assertTrue(gpu and ram and storage)
                self.assertIn(storage, r["storage_gb"])
                self.assertIn(ram, r["ram_gb"])
            self.assertTrue(r.get("release"))
            if r.get("release"):
                self.assertLessEqual(r["release"]["date"], r["as_of"])
        phone = service(self.r, "devices", q="A3287")["devices"][0]
        self.assertEqual(service(self.r, "devices", q="iPhone17,3")["devices"], [phone])
        self.assertIn("661-44796", phone["repair"]["parts"])
        self.assertEqual(phone["storage_gb"], [128, 256, 512])
        self.assertEqual(
            catalog.lookup(self.r, {"model": "iPad8,2", "brand": "Apple"})["storage_gb"], [1024]
        )
        self.assertEqual(
            catalog.lookup(self.r, {"model": "iPad13,5", "brand": "Apple"})["ram_gb"], [16]
        )

    def test_version_and_brand(self):
        r = {
            "brand": "Fixture",
            "name": "Phone",
            "year": 2024,
            "device_id": "iPhone17,3",
            "revision": 1,
            "as_of": "2026-01-03",
            "sources": ["https://example.org/a"],
        }
        self.assertEqual(catalog.add(self.r, [r, r | {"revision": 2, "name": "Phone B"}]), 2)
        self.assertEqual(service(self.r, "devices", q="Fixture")["total"], 1)
        self.assertEqual(
            catalog.lookup(self.r, {"model": "iPhone17,3", "brand": "Fixture"})["name"], "Phone B"
        )
        for bad in [{"name": "conflict"}, {"revision": 4}, {"sources": ["javascript:x"]}]:
            with self.assertRaises(ValueError):
                catalog.add(self.r, [r | bad])

    def test_signal_is_not_discount(self):
        a = item("ebay", "a", NOW, 12000, public={"account_days": 3, "payment": None})
        self.r.ingest([a, item("ebay", "b", NOW, 12000)])
        hits = self.r.search(warnings=True)
        self.assertEqual(len(hits), 1)
        self.assertEqual(len(hits[0]["signals"]), 1)
        self.assertEqual(hits[0]["total"], 13000)
        with self.assertRaises(ValueError):
            self.r.ingest(
                [a | {"listing": "c", "url": "https://ebay.de/c", "public": {"reviews": -1}}]
            )

    def test_repairs_and_knowledge(self):
        auction = next(r for r in examples(NOW) if r.get("parts"))
        part = auction["parts"][1]
        auction["parts"] = [part]
        self.r.ingest([auction])
        row = self.r.search(source="ebay", defects=True)[0]
        self.assertEqual(row["part"]["landed"], 74150)
        self.assertEqual(row["part"]["unit_landed"], 14830)
        d = guide(NOW)
        self.assertEqual(knowledge.add(self.r, [d, d]), 1)
        with self.assertRaises(ValueError):
            knowledge.add(self.r, [d | {"facts": ["Widerspruch"]}])
        self.assertEqual(service(self.r, "detail", id=row["id"])["knowledge"], [d])

    def test_forecast(self):
        series = [
            {"month": f"2026-{i:02}", "median": 20000 - i * 500, "n": 5} for i in range(7, 13)
        ]
        self.assertEqual(knowledge.forecast(series, NOW)["estimate"], 13500)
        series[0]["n"] = 4
        self.assertIsNone(knowledge.forecast(series, NOW))
