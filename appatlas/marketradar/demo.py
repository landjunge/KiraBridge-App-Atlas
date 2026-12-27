"""Invented examples only. All dates relative to the import time."""

from .sources import HOSTS
from .store import DAY

SPECS = {"model": "A2337", "year": 2020, "cpu": "M1", "ram": 16, "ssd": 512}


def item(source, listing, seen, price, **extra):
    return {
        "source": source,
        "listing": listing,
        "seen": seen,
        "price": price,
        "url": f"https://www.{HOSTS[source]}/fixture/{listing}",
        "title": "MacBook Air",
        "specs": SPECS.copy(),
        "currency": "EUR",
        "country": "DE",
        "seller": "privat",
        "grade": "gebraucht",
        "status": "offer",
        "shipping": 790,
        "fees": 210,
    } | extra


def examples(now):
    for i, days in enumerate((758, 727, 700, 400, 365, 333, 148, 121, 88, 58, 27, 6)):
        for j in range(5):
            yield item(
                ("ebay", "kleinanzeigen", "quoka")[j % 3],
                f"s{i}-{j}",
                now - days * DAY,
                68000 - 1600 * i + j * 1250,
                status="sold",
                proof=f"demo:sale:{i}/{j}",
            )
    for i, source in enumerate(
        ("refurbed", "backmarket", "rebuy", "lapstore", "buyzoxs", "amazon")
    ):
        yield item(
            source,
            "shop",
            now - 3 * DAY,
            61500 + i * 470,
            seller="händler",
            grade="generalüberholt",
            warranty="12 Monate (Beispiel)",
            returns="30 Tage (Beispiel)",
        )
    for i, grade in enumerate(("retoure", "offen", "neu", "b-ware", "gebraucht")):
        yield item(
            "amazon",
            f"stock{i}",
            now - 2 * DAY,
            56800 + 2100 * i,
            seller="händler",
            grade=grade,
            missing="Netzteil" if i == 1 else "",
            accessory_cost=3900,
            warranty="unbekannt",
            returns="14 Tage (Beispiel)",
        )
    parts = [
        {
            "source": s,
            "url": f"https://www.{HOSTS[s]}/fixture/display",
            "specs": SPECS.copy(),
            "seen": now - DAY,
            "compatible": True,
            "part_number": "DEMO-DISPLAY",
            "available": True,
            "min_qty": 1 if not i else 5,
            "import_cost": 0 if not i else 3200,
            "minutes": 110,
            "service_total": 29000,
            "defect": "Display",
            "price": 11900 + i * 2000,
            "shipping": 1000,
            "fees": 450,
            "tools_cost": 1200,
            "labour": 3500,
            "risk": 3000,
            "risk_note": "Möglicher weiterer Schaden am Gehäuse",
            "tools": "Pentalobe, Torx",
            "difficulty": "hoch",
            "guide": "https://example.org/fixture/guide",
        }
        for i, s in enumerate(("aliexpress", "alibaba"))
    ]
    yield item("kleinanzeigen", "k1", now - 8 * DAY, 49000)
    yield item("kleinanzeigen", "k1", now - DAY, 43800)
    yield item("quoka", "q1", now - 2 * DAY, 47900)
    yield item(
        "ebay",
        "123456789012",
        now - 900,
        14200,
        ends=now + 2 * DAY,
        grade="defekt",
        defect="Display",
        parts=parts,
    )
    yield item("kleinanzeigen", "k2", now - 4 * DAY, 7900, grade="defekt", defect="Unklar")


def guide(now):
    return {
        "specs": SPECS,
        "recorded": now,
        "version": 1,
        "sources": ["https://example.org/fixture/guide"],
        "facts": ["Simulierter Befund beim Testgerät: Display beschädigt."],
        "checks": [
            "Aktivierungssperre und Eigentum klären",
            "Flüssigkeitsschaden, Anschlüsse und gekoppelte Komponenten prüfen",
            "Teilenummer vor Bestellung abgleichen",
        ],
        "estimates": [
            "Beispiel für Zusatzrisiken: Gehäuse oder Scharnier beschädigt. Keine Häufigkeitsaussage."
        ],
    }
