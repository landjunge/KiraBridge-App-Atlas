import copy
import unittest

from appatlas.schema import CardError
from appatlas.surface import validate

CARD = {
    "format": "kb-surface/1", "id": "p-anzeige-aufgeben", "version": 1,
    "flaeche": {"art": "website", "id": "www.example.org", "name": "Beispiel"},
    "zustand": "p-anzeige-aufgeben", "erfasst": "2026-12-26T00:00:00+0100",
    "darstellung": {"breite": 1200, "hoehe": 800, "dpr": 2, "zoom": 1, "bildschirm": "1"},
    "elemente": [{"id": "feld.titel", "art": "feld", "name": "Titel", "funktion": "Anzeige: titel",
                  "wirkung": "bedienen", "relativ": [0.1, 0.2, 0.3, 0.05], "html": "t"}],
}


class Surface(unittest.TestCase):
    def test_valid(self):
        self.assertIs(validate(CARD), CARD)
        validate({**CARD, "flaeche": {**CARD["flaeche"], "id": "127.0.0.1:8123"}})
        validate({**CARD, "darstellung": {**CARD["darstellung"], "bildschirm": None}})

    def test_refused(self):
        def entry(**more):
            card = copy.deepcopy(CARD)
            card["elemente"][0].update(more)
            return card
        double = copy.deepcopy(CARD)
        double["elemente"] *= 2
        for card in (entry(wert="geheim"), entry(name="mia@example.org"), entry(name="Nr 1234567"),
                     entry(relativ=[1, 2]), entry(wirkung="kaufen"), entry(art="bild"), double,
                     *({**CARD, "flaeche": {**CARD["flaeche"], "id": bad}} for bad in (
                         "https://example.org/users/12?email=mia", "example.org/users", "a b",
                         "mia@example.org")),
                     *({**CARD, "darstellung": {**CARD["darstellung"], **bad}} for bad in (
                         {"zoom": None}, {"zoom": 0}, {"zoom": True}, {"bildschirm": {"x": 1}})),
                     {**CARD, "version": 0}, {**CARD, "elemente": []}, {**CARD, "extra": 1}):
            with self.assertRaises(CardError):
                validate(card)


if __name__ == "__main__":
    unittest.main()
