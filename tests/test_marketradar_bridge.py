"""Offline regression fixtures in PR598's exact structured offer contract."""

import copy
import json
import subprocess
import sys
import time
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from appatlas.marketradar import bridge, catalog, sources
from appatlas.marketradar.service import service
from appatlas.marketradar.store import Radar

NOW = 1800000000
MODEL = {
    "brand": "Apple",
    "device_id": "iPhone12,8",
    "revision": 1,
    "as_of": "2026-12-27",
    "name": "iPhone SE (2nd generation)",
    "kind": "iPhone",
    "year": 2020,
    "cpu": "A13",
    "ram_gb": [3],
    "storage_gb": [64, 128, 256],
    "sources": ["https://support.apple.com/de-de/108044"],
}
EXPECTED = {
    "brand": "Apple", "model": "iPhone12,8", "year": 2020, "cpu": "A13",
    "ram": 3, "ssd": 64, "category": "phone", "variant": "64 GB",
}


def answer():
    url = "https://www.lapstore.de/a.php/shop/lapstore/lang/de/a/42/kw/iPhone-SE/"
    title = "iPhone SE 2020 Gen 2 - 64 GB"
    offer = {
        "quelle": "LapStore", "nummer": "42", "titel": title,
        "ausstattung": {"modell": "iPhone SE 2020 Gen 2", "speicher": "64 GB"},
        "preis_eur": 80.0, "versand_eur": 4.9, "gesamt_eur": 84.9,
        "zustand": "Gut", "maengel": [],
        "verkaeufer": {"name": "LapStore", "art": "Händler", "garantie": None},
        "lieferbar": True, "offen": ["Akkuzustand", "Kamerafunktion nicht einzeln bestätigt"],
        "link": url, "gelesen": "2026-12-27T00:00:00Z",
        "marktradar": {"zeile": {
            "source": "lapstore", "listing": "42", "url": url.rstrip("/"),
            "title": title, "seen": NOW - 1, "price": 8000, "shipping": 490,
            "fees": 0, "currency": "EUR", "country": "DE", "status": "offer",
            "seller": "händler", "grade": "gebraucht",
            "specs": {"category": "smartphone", "model": "iPhone SE 2020 Gen 2", "variant": "64 GB"},
        }},
    }
    return {
        "gesucht": "iphone", "hoechstpreis_eur": 100.0,
        "maengel_erlaubt": "optisch", "anzahl": 1, "angebote": [offer],
        "quellen": [
            {"quelle": "LapStore", "stand": "gelesen", "treffer": 1},
            {"quelle": "eBay", "stand": "nicht unterstützt"},
        ],
        "vollstaendig": False,
    }


class BridgeTest(TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "offers.sqlite"
        self.r = self.open()
        catalog.add(self.r, [MODEL])

    def open(self):
        r = Radar(self.path, clock=lambda: NOW)
        self.addCleanup(r.close)
        return r

    def test_evaluation_import_persistence_and_price_history(self):
        payload = answer()
        preview = service(self.r, "evaluate_bridge", response=payload)
        assert preview["state"] == "evaluated"
        assert not preview["complete"]
        assert preview["accepted"][0]["row"]["specs"] == EXPECTED
        assert preview["accepted"][0]["market"] is None
        assert not preview["accepted"][0]["requirements_verified"]
        assert not self.r.search()
        assert self.r.db.execute("SELECT COUNT(*) FROM feed").fetchone()[0] == 0
        imported = bridge.ingest(self.r, payload)
        assert imported["count"] == 1
        assert bridge.ingest(self.r, payload)["count"] == 0
        second = copy.deepcopy(payload)
        offer = second["angebote"][0]
        offer.update(preis_eur=70.0, gesamt_eur=74.9)
        offer["marktradar"]["zeile"].update(price=7000, seen=NOW)
        assert bridge.ingest(self.r, second)["count"] == 1
        r = self.open()
        actual = r.search()[0]
        assert actual["status"] == "offer" and actual["price"] == 7000
        assert not actual["requirements_verified"]
        assert "Kamerafunktion nicht einzeln bestätigt" in actual["open_details"]
        assert "Akkuzustand" in actual["open_details"]
        assert [
            x["price"] for x in r.history("lapstore:42")
        ] == [8000, 7000]
        assert r.db.execute("SELECT COUNT(*) FROM evidence").fetchone()[0] == 0
        assert not r.sales(actual)

    def test_open_or_unsupported_rows_never_advance_the_feed(self):
        for mutator in (
            lambda p: p["quellen"][0].update(stand="nicht erreichbar"),
            lambda p: p["angebote"][0].pop("marktradar"),
            lambda p: p["angebote"][0].update(lieferbar=False),
            lambda p: p["angebote"][0].update(gesamt_eur=80.0),
            lambda p: p["angebote"][0]["marktradar"].update(fehlt=["shipping"]),
            lambda p: p["angebote"][0]["marktradar"]["zeile"].update(shipping=None),
            lambda p: p["angebote"][0]["marktradar"]["zeile"].update(status="sold"),
            lambda p: p["angebote"][0]["marktradar"]["zeile"].update(specs={"category": "computer"}),
            lambda p: p["angebote"][0]["marktradar"]["zeile"]["specs"].update(model="iPhone SE"),
            lambda p: p["angebote"][0]["marktradar"]["zeile"]["specs"].update(variant="32 GB"),
        ):
            with self.subTest(mutator=mutator):
                p = answer()
                mutator(p)
                result = bridge.ingest(self.r, p)
                assert result["count"] == 0 and result["skipped"]
                assert not self.r.search()
                assert self.r.db.execute("SELECT COUNT(*) FROM feed").fetchone()[0] == 0

    def test_only_confirmed_sales_set_market_reference(self):
        p = answer()
        row = service(self.r, "evaluate_bridge", response=p)["accepted"][0]["row"]
        sales = [
            row | {
                "source": "ebay", "listing": str(i), "url": f"https://www.ebay.de/itm/{i}",
                "status": "sold", "proof": f"fixture:sale:{i}", "price": v,
            }
            for i, v in enumerate([10000, 11000, 12000])
        ]
        self.r.ingest(sales)
        market = bridge.evaluate(self.r, p)["accepted"][0]["market"]
        assert market == {"n": 3, "low": 10490, "mid": 11490, "high": 12490, "advantage": 3000}
        assert bridge.ingest(self.r, p)["count"] == 1
        assert len(self.r.sales(self.r.search()[0])) == 3

    def test_unknown_faults_not_a_confident_savings_claim(self):
        p = answer()
        p["angebote"][0]["maengel"].append({"art": "unklar", "text": "nicht genauer benannt"})
        p["angebote"][0]["offen"].append("Art eines genannten Mangels")
        result = bridge.ingest(self.r, p)
        assert result["count"] == 1
        assert result["accepted"][0]["market"] is None
        assert self.r.search()[0]["total"] is None

    def test_lapstore_draft_uses_structured_search_and_not_opening_proof(self):
        with patch.dict(sources.HOSTS, {"lapstore": "lapstore.de"}, clear=True):
            entries = service(self.r, "sources", q="iPhone")
        assert len(entries) == 1
        field = entries[0]
        assert field["draft"] == {
            "card": "angebote.suchen",
            "params": {"suche": "iPhone", "quellen": "lapstore", "marktradar": "ja"},
        }
        assert field["stufe"] == "entwurf"
        assert field["automatic"] is False
        assert field["opening_contract"]["function"] == "lapstore.suchen"

    def test_explicit_local_cli_import(self):
        payload = answer()
        payload["angebote"][0]["marktradar"]["zeile"]["seen"] = int(time.time()) - 1
        path = self.path.with_name("answer.json")
        path.write_text(json.dumps(payload), encoding="utf-8")
        cli = [sys.executable, "-m", "appatlas.marketradar", "--db", str(self.path)]
        preview = json.loads(subprocess.check_output(cli + ["--evaluate-bridge", str(path)]))
        assert preview["state"] == "evaluated"
        assert not self.r.search()
        actual = json.loads(subprocess.check_output(cli + ["--import-bridge", str(path)]))
        assert actual["count"] == 1
        assert self.r.db.execute("SELECT COUNT(*) FROM observation").fetchone()[0] == 1

    def test_ui_keeps_unconfirmed_requirements_visible(self):
        ui = (Path(bridge.__file__).with_name("ui.html")).read_text(encoding="utf-8")
        assert "Funktionsprüfung offen" in ui
        assert "Suchkriterien nicht vollständig bestätigt" in ui
        assert "r.open_details" in ui
