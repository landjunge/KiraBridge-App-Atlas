"""Website export uses the stored reference maps, never a browser or local profile."""

import copy
import unittest

from appatlas import site
from appatlas.schema import CardError, digest


class SiteBindings(unittest.TestCase):
    def test_only_declared_states_bind_in_order_without_changing_proofs(self):
        loaded = site.load("kleinanzeigen")
        before = copy.deepcopy(loaded)
        exported = site.export(loaded)
        self.assertEqual(loaded, before)
        states = {s["id"]: s for s in loaded["site"]["zustaende"]}
        seen = set()
        for function, entry in zip(loaded["site"]["funktionen"], exported["funktionen"], strict=True):
            self.assertEqual(function["id"], entry["id"])
            self.assertEqual(function["ablauf"], entry["ablauf"])
            self.assertEqual(function["wirkung"], entry["wirkung"])
            status = site.standing(loaded["site"], function, loaded["belege"])
            self.assertEqual(entry["geprueft"], status["stufe"])
            refs = entry.get("masken", [])
            self.assertEqual([r["zustand"] for r in refs], function["zustaende"])
            for ref in refs:
                state = states[ref["zustand"]]
                card = loaded["karten"][state["karte"]]
                seen.add(state["id"])
                self.assertEqual(ref, {"zustand": state["id"], "karte": card["id"],
                                       "host": card["flaeche"]["id"], "version": card["version"],
                                       "anker": sorted(state["anker"]), "sha256": digest(card)})
        self.assertEqual(seen, set(states))
        discord = site.export(site.load("discord"))
        self.assertFalse(any("masken" in f for f in discord["funktionen"]))

    def test_a_map_change_changes_only_its_reference(self):
        loaded = site.load("kleinanzeigen")
        before = site.export(loaded)
        loaded["karten"]["m-nachrichten"]["version"] += 1
        after = site.export(loaded)
        for old, new in zip(before["funktionen"], after["funktionen"], strict=True):
            if old["id"] in {"nachrichten.lesen", "nachrichten.antworten"}:
                first, second = old.pop("masken")[0], new.pop("masken")[0]
                self.assertEqual(second["version"], first["version"] + 1)
                self.assertNotEqual(first["sha256"], second["sha256"])
            self.assertEqual(old, new)

    def test_export_refuses_missing_foreign_or_ambiguous_surfaces(self):
        for change in (
            lambda maps, state: maps.pop("start"),
            lambda maps, state: maps["start"]["flaeche"].update(id="other.invalid"),
            lambda maps, state: maps["start"]["flaeche"].update(art="fenster"),
            lambda maps, state: state["anker"].update(logo="link.*"),
            lambda maps, state: state["anker"].update(logo="missing"),
            lambda maps, state: state["anker"].update(private123456="link.logo-kleinanzeigen"),
        ):
            loaded = site.load("kleinanzeigen")
            state = next(s for s in loaded["site"]["zustaende"] if s["id"] == "start")
            change(loaded["karten"], state)
            with self.assertRaises(CardError):
                site.export(loaded)
