"""Strict validation of `kb-surface/1`: what can be operated on one state of a surface.

A surface card is the layout a card layer may refer to. It holds names, meanings and relative
places, never values, addresses with numbers or a place that may be clicked unseen."""

import math
import re

from .schema import ident, keys, need, text

FORMAT = "kb-surface/1"
KINDS = ("feld", "auswahl", "knopf", "link", "datei")
SURFACES = ("website", "fenster")
PRIVATE = re.compile(r"@|\d{5,}")
LABEL = r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?"
HOST = re.compile(rf"{LABEL}(?:\.{LABEL})*(?::\d{{1,5}})?")


def number(value, where, low=None):
    need(type(value) in (int, float) and math.isfinite(value)
         and (low is None or value >= low), f"{where}: number")


def validate(card):
    keys(card, ("format", "id", "version", "flaeche", "zustand", "darstellung", "erfasst",
                "elemente"), where="surface")
    need(card["format"] == FORMAT, "unsupported format")
    ident(card["id"], "id")
    ident(card["zustand"], "zustand")
    need(type(card["version"]) is int and card["version"] >= 1, "version: integer >= 1")
    keys(card["flaeche"], ("art", "id", "name"), where="flaeche")
    need(card["flaeche"]["art"] in SURFACES, "flaeche.art: unsupported")
    text(card["flaeche"]["id"], "flaeche.id")
    if card["flaeche"]["art"] == "website":  # an address would carry the person's own numbers
        need(HOST.fullmatch(card["flaeche"]["id"]), "flaeche.id: the host of the website only")
    text(card["flaeche"]["name"], "flaeche.name")
    text(card["erfasst"], "erfasst")
    shown = card["darstellung"]
    keys(shown, ("breite", "hoehe", "dpr", "zoom", "bildschirm"), where="darstellung")
    for field in ("breite", "hoehe", "dpr", "zoom"):
        number(shown[field], f"darstellung.{field}", 0.1)
    if shown["bildschirm"] is not None:  # None: left out on purpose
        text(shown["bildschirm"], "darstellung.bildschirm")
    need(isinstance(card["elemente"], list) and card["elemente"], "elemente: required")
    seen = set()
    for entry in card["elemente"]:
        where = f"element {entry.get('id') if isinstance(entry, dict) else entry!r}"
        keys(entry, ("id", "art", "name", "funktion", "wirkung", "relativ"),
             ("html", "fest", "in_jeder_zeile", "benannt"), where)
        ident(entry["id"], where)
        need(entry["id"] not in seen, f"{where}: duplicate id")
        seen.add(entry["id"])
        need(entry["art"] in KINDS, f"{where}: art")
        need(entry["wirkung"] in ("bedienen", "freigabe"), f"{where}: wirkung")
        for field in ("name", "funktion"):
            need(isinstance(entry[field], str) and len(entry[field]) <= 200, f"{where}: {field}")
        need(not PRIVATE.search(entry["name"]), f"{where}: name looks personal")
        need(isinstance(entry["relativ"], list) and len(entry["relativ"]) == 4,
             f"{where}: relativ needs x, y, width, height")
        for value in entry["relativ"]:
            number(value, f"{where}.relativ")
    return card
