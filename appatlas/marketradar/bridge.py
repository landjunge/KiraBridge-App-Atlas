"""Read-only assessment and explicit local import of KiraBridge offer answers.

No browser calls, network fallback, or credentials. A search result is evidence
of an asking price only, not a sale or a confirmation of the buyer's requirements.
"""

import hashlib
import json
import re
from decimal import Decimal, InvalidOperation

from . import catalog
from .sources import link
from .store import CONDITIONS, amount, norm, parse_config, text

# Exact alias observed in LapStore's Series field. No substring matching.
PHONE_ALIASES = {
    "iphone se 2020 gen 2": "iPhone12,8",
}
MAX_OFFERS = 100


def _euro_cents(value):
    if type(value) not in (int, float):
        raise ValueError("Eurobetrag fehlt")
    try:
        cents = Decimal(str(value)) * 100
        if not cents.is_finite() or cents != cents.to_integral_value():
            raise ValueError("Eurobetrag nicht in ganzen Cent")
        return amount(int(cents))
    except (InvalidOperation, OverflowError) as exc:
        raise ValueError("Eurobetrag ungültig") from exc


def _apple_phone(radar, specs):
    if specs.get("category") not in ("smartphone", "phone"):
        raise ValueError("Modell, Baujahr, CPU, RAM und SSD einzeln belegen")
    model = norm(text(specs.get("model")))
    if model.startswith("apple "):
        model = model[6:]
    if not model.startswith("iphone"):
        raise ValueError("Gerätemodell nicht eindeutig im Apple-Katalog")
    storage = re.fullmatch(r"(\d+)\s*(GB|TB)", text(specs.get("variant")), re.I)
    if not storage:
        raise ValueError("Speichervariante nicht eindeutig")
    size = int(storage[1]) * (1024 if storage[2].upper() == "TB" else 1)
    target = PHONE_ALIASES.get(model)
    matches = []
    for record in radar.db.execute(
        """SELECT body FROM device d WHERE brand='apple' AND
        revision=(SELECT max(x.revision) FROM device x WHERE x.brand=d.brand AND x.model=d.model)"""
    ):
        d = json.loads(record[0])
        if d.get("kind") != "iPhone":
            continue
        if target:
            matched = d["device_id"] == target
        else:
            matched = model in {norm(d["name"]), norm(d["device_id"])}
        if matched:
            matches.append(d)
    if len(matches) != 1:
        raise ValueError("Gerätemodell nicht eindeutig im Apple-Katalog")
    d = matches[0]
    if size not in d.get("storage_gb", []) or len(d.get("ram_gb", [])) != 1 or not d.get("cpu"):
        raise ValueError("Speicher/CPU/RAM dieser Variante nicht eindeutig belegt")
    return {
        "brand": d["brand"],
        "model": d["device_id"],
        "year": d["year"],
        "cpu": d["cpu"],
        "ram": d["ram_gb"][0],
        "ssd": size,
        "category": "phone",
        "variant": f"{size} GB",
    }


def _row(radar, offer):
    if offer.get("quelle") != "LapStore":
        raise ValueError("Keine freigegebene strukturierte LapStore-Antwort")
    bridge = offer.get("marktradar")
    if not isinstance(bridge, dict) or not isinstance(bridge.get("zeile"), dict):
        raise ValueError("Strukturierte Importzeile fehlt (marktradar=ja)")
    raw = bridge["zeile"]
    if bridge.get("fehlt"):
        raise ValueError("Importdaten offen: " + ", ".join(map(str, bridge["fehlt"]))[:300])
    if (
        raw.get("source") != "lapstore"
        or raw.get("status") != "offer"
        or raw.get("seller") != "händler"
        or raw.get("currency") != "EUR"
        or raw.get("country") != "DE"
        or raw.get("fees") != 0
        or "proof" in raw
        or "same_item" in raw
    ):
        raise ValueError("Nur Händlerangebote (keine Verkaufsbelege) aus LapStore")
    listing = text(raw.get("listing"))
    price = amount(raw.get("price"), 1)
    shipping = amount(raw.get("shipping"))
    seen = amount(raw.get("seen"), 1)
    if (
        listing != offer.get("nummer")
        or link(raw["url"], "lapstore") != link(offer["link"], "lapstore")
        or text(raw.get("title")) != offer.get("titel")
        or price != _euro_cents(offer.get("preis_eur"))
        or shipping != _euro_cents(offer.get("versand_eur"))
        or price + shipping != _euro_cents(offer.get("gesamt_eur"))
        or seen > int(radar.clock())
    ):
        raise ValueError("Angebotsdaten und Importzeile widersprechen sich")
    if offer.get("lieferbar") is False:
        raise ValueError("Nicht lieferbar; kein aktuelles Angebot")
    grade = raw.get("grade")
    if grade not in CONDITIONS or not offer.get("zustand"):
        raise ValueError("Zustand nicht belegt")
    open_details = offer.get("offen")
    faults = offer.get("maengel")
    if not isinstance(open_details, list) or not isinstance(faults, list):
        raise ValueError("Offene Angaben und Mängel fehlen")
    open_details = [text(x) for x in open_details]
    clean_faults = []
    for fault in faults:
        if fault.get("art") not in ("technisch", "optisch", "unklar"):
            raise ValueError("Mangelart unbekannt")
        clean_faults.append({"art": fault["art"], "text": text(fault.get("text"))})
    technical = [f["text"] for f in clean_faults if f["art"] == "technisch"]
    condition = norm(text(offer["zustand"]))
    expected_grade = (
        "defekt" if technical else "b-ware" if condition.startswith("storedeal")
        else "neu" if condition in ("neu", "neuware") else "gebraucht"
    )
    if grade != expected_grade:
        raise ValueError("Mängel/Zustandsangabe und Importzeile widersprechen sich")
    if not isinstance(raw.get("specs"), dict):
        raise ValueError("Konfiguration fehlt")
    specs = _apple_phone(radar, raw["specs"])
    # The source provides neither individual camera/functional tests nor battery health.
    for field in ("Kamerafunktion nicht einzeln bestätigt", "Akkuzustand", "Grundfunktionen nicht einzeln bestätigt"):
        if field not in open_details:
            open_details.append(field)
    if offer.get("lieferbar") is not True and "Verfügbarkeit" not in open_details:
        open_details.append("Verfügbarkeit")
    row = {
        "source": "lapstore",
        "listing": listing,
        "url": link(raw["url"], "lapstore"),
        "title": text(raw["title"]),
        "seen": seen,
        "price": price,
        "shipping": shipping,
        "fees": 0,
        "currency": "EUR",
        "country": "DE",
        "status": "offer",
        "seller": "händler",
        "grade": grade,
        "specs": specs,
        "open_details": open_details,
        "fault_details": clean_faults,
        "availability_confirmed": offer.get("lieferbar") is True,
        "requirements_verified": False,
        "bridge_model": text(raw["specs"]["model"]),
    }
    warranty = offer.get("verkaeufer", {}).get("garantie")
    if isinstance(warranty, str) and warranty.strip():
        row["warranty"] = text(warranty)
    if technical:
        row["defect"] = "; ".join(technical)[:500]
    if any(f["art"] == "unklar" for f in clean_faults) or (grade == "b-ware" and not clean_faults):
        row["cost_incomplete"] = True
    return row


def _value(radar, row):
    now = int(radar.clock())
    ref = radar.db.execute(
        """SELECT n,low,mid,high FROM reference r JOIN product p ON p.id=r.sku
        WHERE p.config=? AND r.seller=? AND r.segment=? AND r.expires>?""",
        (parse_config(row["specs"]), row["seller"], row["grade"], now),
    ).fetchone()
    market = None
    if ref and ref["n"] >= 3 and not row.get("cost_incomplete") and row["grade"] != "defekt":
        market = dict(ref) | {"advantage": ref["mid"] - row["price"] - row["shipping"] - row["fees"]}
    return {
        "row": row,
        "listed_total": row["price"] + row["shipping"] + row["fees"],
        "market": market,
        "market_basis": "Belegte Vergleichsverkäufe" if market else "Keine hinreichenden passenden Verkaufsbelege",
        "requirements_verified": False,
        "open_details": row["open_details"],
        "device": catalog.lookup(radar, row["specs"]),
    }


def evaluate(radar, response):
    """Assess one or more exact offer results without mutating the database."""
    if not isinstance(response, dict) or not isinstance(response.get("angebote"), list):
        raise ValueError("Strukturierte angebote.suchen-Antwort erforderlich")
    offers, sources = response["angebote"], response.get("quellen")
    if not isinstance(sources, list) or len(offers) > MAX_OFFERS or response.get("anzahl") != len(offers):
        raise ValueError("Antwortumfang oder Quellenstatus ungültig")
    read = [s for s in sources if isinstance(s, dict) and s.get("quelle") == "LapStore"]
    allowed = len(read) == 1 and read[0].get("stand") == "gelesen"
    accepted, skipped = [], []
    for offer in offers:
        try:
            if not isinstance(offer, dict) or not allowed:
                raise ValueError("Quelle nicht als gelesen bestätigt")
            accepted.append(_value(radar, _row(radar, offer)))
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            skipped.append({
                "listing": offer.get("nummer") if isinstance(offer, dict) else None,
                "reason": str(exc),
            })
    return {
        "format": "marketradar/bridge-offers/1",
        "state": "evaluated",
        "complete": False,
        "sources": sources,
        "accepted": accepted,
        "skipped": skipped,
        "requirements_verified": False,
    }


def ingest(radar, response):
    """Accept an explicitly supplied local response; no source execution or retries."""
    result = evaluate(radar, response)
    rows = [e["row"] for e in result["accepted"]]
    if not rows:
        return result | {"state": "no_importable_rows", "count": 0}
    # Hash only rows that actually enter the immutable store. A repeated
    # identical result does not advance the feed. A failed/interrupted search
    # supplies no evidence that earlier offers closed, so never close them.
    rows.sort(key=lambda r: (r["listing"], r["seen"]))
    payload = json.dumps(rows, sort_keys=True, ensure_ascii=False, allow_nan=False)
    cursor = "bridge:" + hashlib.sha256(payload.encode()).hexdigest()
    old = radar.db.execute("SELECT cursor FROM feed WHERE source='lapstore'").fetchone()
    previous = old["cursor"] if old else None
    count = 0 if previous == cursor else radar.ingest(
        rows, source="lapstore", cursor=cursor, expected=previous
    )
    return result | {"state": "imported", "count": count, "cursor": cursor}
