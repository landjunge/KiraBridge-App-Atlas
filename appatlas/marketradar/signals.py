"""Only explicit, public observations. Never infer absence or classify a person."""

FIELDS = {
    "account_days": "Kontodauer unter 30 Tagen",
    "reviews": "Weniger als fünf Bewertungen",
    "text_conflict": "Angaben widersprüchlich",
    "image_conflict": "Bilder widersprüchlich",
    "payment": "Ungewöhnlicher Zahlungswunsch",
    "delivery": "Ungewöhnlicher Versandwunsch",
    "origin": "Herkunft unklar",
}


def inspect(row):
    public = row.get("public", {})
    if not isinstance(public, dict) or public.keys() - FIELDS.keys():
        raise ValueError("Nur öffentliche Angebotsmerkmale")
    notes = []
    for key, label in FIELDS.items():
        value = public.get(key)
        if value is None:
            continue
        if key in ("account_days", "reviews"):
            if type(value) is not int or value < 0:
                raise ValueError("Anzahl prüfen")
            if value < (30 if key == "account_days" else 5):
                notes.append(f"{label} ({value})")
        elif type(value) is not bool:
            raise ValueError("Merkmal prüfen")
        elif value:
            notes.append(label)
    return notes
