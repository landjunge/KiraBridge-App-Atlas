"""Bind to Atlas functions, never run browser operations or infer access from a profile."""

from datetime import datetime
from functools import lru_cache
from urllib.parse import urlsplit

from appatlas import site

# Import labels and link boundaries, not permissions. Priority within each channel.
HOSTS = {
    "ebay": "ebay.de",
    "kleinanzeigen": "kleinanzeigen.de",
    "quoka": "quoka.de",
    "refurbed": "refurbed.de",
    "backmarket": "backmarket.de",
    "rebuy": "rebuy.de",
    "amazon": "amazon.de",
    "lapstore": "lapstore.de",
    "buyzoxs": "buyzoxs.de",
    "aliexpress": "aliexpress.com",
    "alibaba": "alibaba.com",
    "apple": "apple.com",
    "reverb": "reverb.com",
}
FUNCTIONS = {s: s + ".suchen" for s in HOSTS if s != "apple"}
FUNCTIONS["kleinanzeigen"] = "suche.treffer"


def link(value, source=None):
    u = urlsplit(value)
    host = u.hostname or ""
    if (
        u.scheme != "https"
        or not host
        or u.username is not None
        or u.password is not None
        or u.port is not None
        or (
            u.query
            and not (
                source == "refurbed"
                and u.query.startswith("offer=")
                and u.query[6:].isascii()
                and u.query[6:].isdigit()
            )
        )
        or u.fragment
        or "\\" in value
        or any(ord(c) < 33 for c in value)
        or (source and host != HOSTS[source] and not host.endswith("." + HOSTS[source]))
    ):
        raise ValueError("Bereinigter HTTPS-Link der Quelle erforderlich")
    return "https://" + host + u.path.rstrip("/") + ("?" + u.query if u.query else "")


@lru_cache(maxsize=24)
def contract(source, function):
    loaded = site.load(source)
    profile = loaded["site"]
    item = next(f for f in profile["funktionen"] if f["id"] == function)
    return dict(
        function=function,
        steps=item["ablauf"],
        digest=site.function_digest(profile, item),
        **site.standing(profile, item, loaded["belege"]),
    )


def sources(query=""):
    for source in HOSTS:
        row = {
            "source": source,
            "mode": "Import",
            "automatic": False,
            "live_results": "unsupported",
        }
        if source in FUNCTIONS:
            c = contract(source, FUNCTIONS[source])
            row.update(c)
            if source == "lapstore":
                # The existing Atlas proof is for opening a search only, not for
                # the new structured KiraBridge card or its import adapter.
                row.update(
                    mode="Strukturierte Angebotsantwort",
                    function="angebote.suchen",
                    steps=["angebote.suchen"],
                    opening_contract=c,
                    digest=None,
                    stufe="entwurf",
                    gescheitert=[],
                    ms=None,
                    live_results="source_contract_not_live",
                    evaluation="evaluate_bridge",
                )
                if query.strip() and len(query) <= 120:
                    row["draft"] = {
                        "card": "angebote.suchen",
                        "params": {"suche": query, "quellen": "lapstore", "marktradar": "ja"},
                    }
            elif source != "kleinanzeigen":
                row["mode"] = "Suche öffnen"
                if query.strip() and len(query) <= 300:
                    row["draft"] = {"card": c["function"], "params": {"suche": query}}
            else:
                row["mode"] = "Bereitgestellte Treffer"
        yield row


def euros(cents):
    return f"{cents // 100},{cents % 100:02d}"


def handoff(row, approved, practice=True):
    """Prepare a preview after exact human confirmation. No timer or bid is submitted."""
    maximum = row["max_bid"]
    if (
        row["source"] != "ebay"
        or not row.get("ends")
        or type(approved) is not int
        or not maximum
        or not 100 <= approved <= min(maximum, 1_000_000)
        or row["price"] > approved
    ):
        raise ValueError("Kein zulässiger bestätigter Betrag")
    fn = "ebay.uebung" if practice else "ebay.gebot"
    action = fn if practice else "ebay.gebot_planen"
    c = contract("ebay", fn)
    if action not in c["steps"] or c["stufe"] != "chatgpt":
        raise ValueError("Kartenvertrag fehlt")
    args = {"hoechstgebot": euros(approved)}
    if not practice:
        if not (
            row["listing"].isascii() and row["listing"].isdigit() and 9 <= len(row["listing"]) <= 14
        ):
            raise ValueError("Artikelnummer prüfen")

        args.update(
            artikel=row["listing"],
            versand=euros(row["shipping"]),
            ende=datetime.fromtimestamp(row["ends"]).strftime("%Y-%m-%d %H:%M:%S"),
        )
    return {"card": action, "params": args, "submitted": False, "digest": c["digest"]}
