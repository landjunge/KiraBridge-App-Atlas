"""One local service for the CLI and the German browser view."""

from . import bridge, catalog, knowledge
from .sources import contract, handoff, sources
from .store import DAY, amount

CARD = {
    "format": "marketradar/1",
    "scope": "local",
    "currency": "EUR",
    "unit": "cent",
    "handoff": "preview_only",
    "parameters": {
        "evaluate_bridge": ["response"],
        "devices": ["q", "offset", "limit"],
        "compare": ["ids"],
        "search": [
            "q",
            "source",
            "seller",
            "grade",
            "defects",
            "age",
            "ceiling",
            "sort",
            "limit",
            "offset",
            "watch",
            "warnings",
            "sku",
        ],
        "detail": ["id"],
        "watch": ["id", "ceiling"],
        "unwatch": ["cluster"],
        "bid": ["id", "limit", "risk", "discount"],
        "draft": ["id", "limit", "risk", "discount", "approved", "practice"],
        "question": ["id"],
        "changes": [],
        "sources": ["q"],
    },
    "actions": {
        "evaluate_bridge": "KiraBridge-Angebote ohne Import bewerten",
        "devices": "Gerätekatalog",
        "compare": "Preis und CPU-Leistung",
        "search": "Suche & Filter",
        "detail": "Verlauf, Reparatur und Vergleich",
        "sources": "Karten und Aktualität",
        "watch": "Lokal beobachten",
        "unwatch": "Beobachtung beenden",
        "changes": "Preisänderungen",
        "bid": "Bietgrenze berechnen",
        "draft": "Erinnerung oder Übung vorbereiten",
        "question": "Rückfrage entwerfen",
    },
}


def quote(row, *, limit, risk, discount):
    """The limit caps both the article and the entire purchase incl. reserves."""
    limit, risk, discount = amount(limit, 1), amount(risk), amount(discount)
    if row["source"] != "ebay" or not row.get("ends"):
        raise ValueError("Keine eBay-Auktion")
    if row.get("blocked") or row["age_days"] > 7 or (row["n"] or 0) < 3 or row["total"] is None:
        raise ValueError("Aktualität, Verkaufspreise oder Reparaturbelege reichen nicht aus")
    overhead = row["overhead"]
    value = row["mid"]
    if row["high"] - row["low"] > value:
        raise ValueError("Verkaufsspanne zu groß")
    market = value - overhead - risk - discount
    budget = limit - overhead - risk
    maximum = min(market, budget, 1_000_000)
    return {
        "max_bid": maximum if maximum >= max(row["price"], 100) else None,
        "value": value,
        "low": row["low"],
        "high": row["high"],
        "n": row["n"],
        "confidence": row["confidence"],
        "overhead": overhead,
        "repair": row["repair"],
        "shipping": row["shipping"],
        "fees": row["fees"],
        "accessories": overhead - row["repair"] - row["shipping"] - row["fees"],
        "risk": risk,
        "discount": discount,
        "market_cap": market,
        "budget_cap": budget,
        "limit": limit,
        "contract_cap": 1_000_000,
        "reason": "Unter aktuellem Preis oder Mindestlimit"
        if maximum < max(row["price"], 100)
        else "",
    }


def service(radar, action, **params):
    if action == "evaluate_bridge":
        return bridge.evaluate(radar, **params)
    if action == "devices":
        return catalog.devices(radar, **params)
    if action == "compare":
        return catalog.compare(radar, **params)
    if action == "card":
        return CARD
    if action == "sources":
        states = {r["source"]: r["last"] for r in radar.db.execute("SELECT * FROM feed")}
        attempts = {r["source"]: r["stamp"] for r in radar.db.execute("SELECT * FROM attempt")}
        now = int(radar.clock())
        return [
            s
            | {
                "last": states.get(s["source"]),
                "attempt": attempts.get(s["source"]),
                "review_due": max(states.get(s["source"], 0), attempts.get(s["source"], 0))
                <= now - DAY,
            }
            for s in sources(params.get("q", ""))
        ]
    if action == "search":
        return radar.search(**params)
    if action == "changes":
        return radar.changes()
    if action == "unwatch":
        return radar.unwatch(params["cluster"])
    obs = params.pop("id")
    found = radar.search(observation=obs, defects=True, age=3650)
    if not found:
        raise ValueError("Angebot überholt oder abgelaufen")
    row = found[0]
    if action == "watch":
        radar.watch(obs, params.get("ceiling"))
        return radar.changes()
    if action == "detail":
        return {
            "item": row,
            "device": catalog.lookup(radar, row["specs"]),
            "knowledge": knowledge.read(radar, row["specs"]),
            "history": radar.history(row["cluster"]),
            "trends": radar.trends(row["sku"]),
            "sales": radar.sales(row),
        }
    if action == "question":
        message = f"Ist {row['title']} ({row['specs']['model']}) noch verfügbar? "
        message += (
            "Sind neben dem genannten Defekt weitere Schäden bekannt?"
            if row.get("defect")
            else "Welches Zubehör ist enthalten?"
        )
        result = {"text": message, "submitted": False, "url": row["url"]}
        if row["source"] == "ebay" and "ebay.text" in contract("ebay", "ebay.text")["steps"]:
            result.update(card="ebay.text", params={"art": "nachricht", "text": message})
        return result
    if action == "bid":
        return quote(row, **params)
    if action == "draft":
        approved = params.pop("approved")
        practice = params.pop("practice")
        if type(practice) is not bool:
            raise ValueError("Übung oder Erinnerung wählen")
        return handoff(row | quote(row, **params), approved, practice)
    raise ValueError("Aktion nicht verfügbar")
