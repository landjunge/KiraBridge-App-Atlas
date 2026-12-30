import contextlib
import copy
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from appatlas import site, webbot
from appatlas.schema import CardError

REFERENCE = "kleinanzeigen"


class Fake:
    """Answers like KiraBridge, from the stored maps."""

    def __init__(self, loaded, **changed):
        self.loaded, self.changed, self.asked, self.at = loaded, changed, [], None

    def version(self):
        return "kirabridge test"

    def call(self, card, params=None):
        params = params or {}
        self.asked.append((card, params))
        if card in self.changed:
            return self.changed[card]
        states = {json.dumps(s["erreichen"]["angaben"]): s
                  for s in self.loaded["site"]["zustaende"]}
        if card == "schablone.stand":
            return {"ok": True, "bedienbar": True}
        if card == "browser.oeffnen":
            if self.at and self.at["erreichen"].get("vorher") and not params.get("verwerfen"):
                return {"ok": False, "fehler": "chrome_antwortet_nicht"}
            self.at = states[json.dumps({"seite": params["seite"]})]
            return {"ok": True}
        if card == "anzeige.ausfuellen":
            self.at = next(s for s in states.values() if s["erreichen"].get("vorher"))
            return {"ok": True, "offen": []}
        if card == "schablone.karte":
            shown = self.loaded["karten"][self.at["karte"]]
            rows = [{"id": e["id"], "rechteck": e["relativ"]} for e in shown["elemente"]]
            word = params.get("suche", "")
            return {"ok": True, "karte": shown["id"], "passt": True, "uebereinstimmung": 1.0,
                    "darstellung_anders": [],
                    "elemente": [r for r in rows if word in r["id"]][:20]}
        if card == "anzeigen.liste":
            return {"ok": True, "anzeigen": [{"nummer": "1"}]}
        if card == "anfragen.liste":
            return {"ok": True, "anfragen": [{"anfrage": "u1"}] * 54}
        raise AssertionError(card)


@contextlib.contextmanager
def workspace():
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder) / "sites"
        shutil.copytree(site.ROOT, root)
        shutil.rmtree(root / REFERENCE / "belege", ignore_errors=True)
        yield root


class Profile(unittest.TestCase):
    def test_reference_is_valid_and_its_states_are_clear(self):
        result = site.report(site.load(REFERENCE))
        self.assertEqual(result["fehler"], [])
        self.assertEqual(len(result["zustaende"]), 6)

    def test_refused_profiles(self):
        good = site.load(REFERENCE)["site"]

        def changed(change):
            bad = copy.deepcopy(good)
            change(bad)
            return bad
        release = next(i for i, f in enumerate(good["funktionen"]) if f["wirkung"] == "freigabe")
        for change in (
                lambda s: s.update(regeln=[]),
                lambda s: s["zugang"][0].update(ergebnis="gewaehlt"),
                lambda s: s["funktionen"][release]["ablauf"].pop(),
                lambda s: s["funktionen"][release]["probe"].update(
                    lesen={"karte": "anzeigen.liste", "angaben": {}, "felder": []}),
                lambda s: s["funktionen"][0].update(zustaende=["gibt-es-nicht"]),
                lambda s: s["zustaende"][0].update(anker={"nur": "eins"}),
                lambda s: s["zustaende"][0]["bereiche"].update(leer=["unbekannt"]),
                lambda s: s["funktionen"].append(s["funktionen"][0])):
            with self.assertRaises(CardError):
                site.validate(changed(change))

    def test_anchor_faults_are_named(self):
        state = {"anker": {"a": "knopf.a*", "b": "knopf.b"}, "bereiche": {"x": ["a"], "y": ["b"]}}

        def faults(*rows):
            return site.inspect(state, [{"id": i, "relativ": r} for i, r in rows])["fehler"]
        a, b = ("knopf.a", [0.1, 0.1, 0.2, 0.1]), ("knopf.b", [0.5, 0.1, 0.2, 0.1])
        self.assertEqual(faults(a, b), [])
        self.assertIn("b: fehlt", faults(a))
        self.assertIn("a: 2-mal vorhanden", faults(a, b, ("knopf.a-2", [0, 0, 0.1, 0.1])))
        self.assertIn("b: ohne Fläche", faults(a, ("knopf.b", [0.5, 0.1, 0, 0.1])))
        self.assertIn("b: außerhalb der Seite", faults(a, ("knopf.b", [0.9, 0.1, 0.3, 0.1])))
        self.assertIn("Bereiche x und y überschneiden sich",
                      faults(a, ("knopf.b", [0.2, 0.1, 0.2, 0.1])))

    def test_places_follow_the_page(self):
        """The same state in half the width: other rectangles, same anchors, same answer."""
        loaded = site.load(REFERENCE)
        for state in loaded["site"]["zustaende"]:
            rows = loaded["karten"][state["karte"]]["elemente"]
            narrow = [{"id": e["id"], "relativ": [e["relativ"][0] * 0.5, e["relativ"][1] * 2,
                                                  e["relativ"][2] * 0.5, e["relativ"][3] * 2]}
                      for e in rows]
            seen = site.inspect(state, narrow)
            self.assertEqual(seen["fehler"], [])
            self.assertNotEqual(seen["bereiche"], site.inspect(state, rows)["bereiche"])


class Line(unittest.TestCase):
    def test_every_letter_reaches_kirabridge_and_comes_back(self):
        with tempfile.TemporaryDirectory() as folder:
            answer = Path(folder) / "echo.py"
            answer.write_text(
                "import json, sys\nsaid = json.loads(sys.stdin.buffer.read().decode('utf-8'))\n"
                "out = json.dumps({'ok': True, 'karte': sys.argv[2], 'zurueck': said},"
                " ensure_ascii=False)\nsys.stdout.buffer.write(out.encode('utf-8'))\n", "utf-8")
            if sys.platform == "win32":
                program = Path(folder) / "kira bridge.cmd"
                program.write_text(f'@"{sys.executable}" "{answer}" %*\r\n', "utf-8")
            else:
                program = Path(folder) / "kira bridge"
                program.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{answer}" "$@"\n', "utf-8")
                program.chmod(0o755)
            words = {"titel": 'Größe 38 % & "neu" – Łódź 😀'}
            back = webbot.Bridge(program).call("entwurf.anlegen", words)
            self.assertEqual((back["karte"], back["zurueck"]), ("entwurf.anlegen", words))


class Bot(unittest.TestCase):
    def test_pass_reads_only_and_keeps_proofs(self):
        with workspace() as root:
            loaded = site.load(REFERENCE, root)
            bridge = Fake(loaded)
            result = webbot.check(loaded, bridge)
            unchecked = [s["zustand"] for s in result["zustaende"] if s["fehler"]]
            self.assertEqual(unchecked, ["anzeige-formular"])  # no draft was given
            self.assertLessEqual({c for c, _ in bridge.asked}, {
                "schablone.stand", "schablone.karte", "browser.oeffnen", "anzeigen.liste",
                "anfragen.liste"})
            opened = [p["seite"] for c, p in bridge.asked if c == "browser.oeffnen"]
            self.assertEqual(len(opened), len(set(opened)))
            again = site.report(site.load(REFERENCE, root))
            levels = {f["funktion"]: f["stufe"] for f in again["funktionen"]}
            self.assertFalse(result["funktionsnachweis"])
            self.assertEqual(result["basis"], "simulated")
            self.assertEqual(levels["anzeigen.liste"], "entwurf")
            self.assertEqual(levels["anzeige.neu"], "entwurf")
            self.assertFalse(again["abgenommen"])

    def test_form_with_a_draft(self):
        with workspace() as root:
            loaded = site.load(REFERENCE, root)
            self.assertTrue(webbot.check(loaded, Fake(loaded), "e1")["bestanden"])
            missing = Fake(loaded, **{"anzeige.ausfuellen": {"ok": False, "hinweis": "weg"}})
            self.assertFalse(webbot.check(loaded, missing, "e1")["bestanden"])
            rows = {f["funktion"]: f for f in site.report(loaded)["funktionen"]}
            self.assertEqual(rows["anzeige.ausfuellen"]["gescheitert"], [])
            observed = [b for b in loaded["belege"] if b["funktion"] == "anzeige.ausfuellen"]
            self.assertEqual([b["bestanden"] for b in observed], [True, False])
            self.assertTrue(all(b["basis"] == "simulated" for b in observed))

    def test_an_empty_list_proves_nothing(self):
        with workspace() as root:
            loaded = site.load(REFERENCE, root)
            bridge = Fake(loaded, **{"anzeigen.liste": {"ok": True, "anzeigen": []}})
            webbot.check(loaded, bridge, only=("meine-anzeigen", "nachrichten"))
            proofs = {b["funktion"]: b for b in loaded["belege"]}
            self.assertNotIn("anzeigen.liste", proofs)
            self.assertNotIn("54", proofs["nachrichten.lesen"]["beobachtet"])
            with self.assertRaises(CardError):
                webbot.check(loaded, bridge, only=("gibt-es-nicht",))

    def test_login_ends_the_pass(self):
        with workspace() as root:
            loaded = site.load(REFERENCE, root)
            for answer in ({"ok": True, "wartet_auf": "anmeldung_noetig"},
                           {"ok": False, "fehler": "seite_sperrt"}):
                bridge = Fake(loaded, **{"browser.oeffnen": answer})
                with self.assertRaises(webbot.Stopped):
                    webbot.check(loaded, bridge)
                self.assertEqual(sum(c == "browser.oeffnen" for c, _ in bridge.asked), 1)

    def test_a_run_stays_in_one_tab(self):
        def tabs(*states):
            return {"ok": True, "bedienbar": True, "tabs": [
                {"tab": n, "seite": "Start", "schablone": s} for n, s in enumerate(states, 1)]}

        with workspace() as root:
            loaded = site.load(REFERENCE, root)
            # Two are on: none is guessed, no page is opened.
            fake = Fake(loaded, **{"schablone.stand": tabs("an", "an")})
            with self.assertRaisesRegex(webbot.Stopped, "--tab"):
                webbot.check(loaded, fake)
            self.assertEqual([c for c, _ in fake.asked], ["schablone.stand"])
            with self.assertRaisesRegex(webbot.Stopped, "Reiter 3"):
                webbot.check(loaded, fake, tab=3)
            fake = Fake(loaded, **{"schablone.stand": tabs("aus", "an", "an"),
                                   "browser.reiter": {"ok": True}})
            self.assertTrue(webbot.check(loaded, fake, tab=3)["zustaende"])
            self.assertIn(("browser.reiter", {"reiter": 3}), fake.asked)
            # An answer from elsewhere and a closed tab both end the run at once.
            for answer in ({"ok": True, "im_reiter": 2}, {"ok": False, "fehler": "reiter_weg"}):
                fake = Fake(loaded, **{"schablone.stand": tabs("an"), "browser.oeffnen": answer})
                with self.assertRaisesRegex(webbot.Stopped, "reiter"):
                    webbot.check(loaded, fake)
                self.assertEqual(len(fake.asked), 2)

    def test_a_changed_flow_voids_its_proof(self):
        with workspace() as root:
            loaded = site.load(REFERENCE, root)
            function = loaded["site"]["funktionen"][0]
            webbot.record(loaded, function["id"], "chatgpt", True, "Anzeige war danach online", "x")
            self.assertEqual(site.standing(loaded["site"], function, loaded["belege"])["stufe"],
                             "chatgpt")
            function["worte"]["de"].append("anderes Wort")
            self.assertEqual(site.standing(loaded["site"], function, loaded["belege"])["stufe"],
                             "chatgpt")
            function["ablauf"].insert(0, "schablone.stand")
            self.assertEqual(site.standing(loaded["site"], function, loaded["belege"])["stufe"],
                             "entwurf")

    def test_next_website_waits_for_acceptance(self):
        with workspace() as root:
            (root / "reihenfolge.json").write_text(f'["{REFERENCE}", "ebay", "quoka"]', "utf-8")
            shutil.rmtree(root / "ebay")  # as before its profile was begun
            with self.assertRaises(CardError):
                webbot.begin("ebay", root)
            loaded = site.load(REFERENCE, root)
            for f in loaded["site"]["funktionen"]:
                if f["pflicht"]:
                    webbot.record(loaded, f["id"], "chatgpt", True, "Ergebnis auf der Seite", "x")
            with self.assertRaises(CardError):
                webbot.begin("quoka", root)
            webbot.begin("ebay", root)
            self.assertEqual(site.upcoming(root)["website"], "ebay")
            # A later failure takes the acceptance back.
            webbot.record(loaded, "anzeigen.liste", "chatgpt", False, "Anzahl stimmte nicht", "x")
            self.assertEqual(site.upcoming(root)["website"], REFERENCE)

    def test_a_tested_source_lets_the_next_website_begin_without_being_accepted(self):
        with workspace() as root:
            (root / "reihenfolge.json").write_text(f'["{REFERENCE}", "ebay"]', "utf-8")
            shutil.rmtree(root / "ebay")
            loaded = site.load(REFERENCE, root)
            needed = [f["id"] for f in loaded["site"]["funktionen"] if f["pflicht"]]
            for name in needed:
                webbot.record(loaded, name, "uebungsseite", True, "Ergebnis auf der Seite", "x")
            webbot.record(loaded, needed[0], "chatgpt", False, "Anzahl stimmte nicht", "x")
            with self.assertRaises(CardError):  # a known fault holds the next one back
                webbot.begin("ebay", root)
            webbot.record(loaded, needed[0], "chatgpt", True, "Ergebnis auf der Seite", "x")
            webbot.begin("ebay", root)
            self.assertFalse(site.report(site.load(REFERENCE, root))["abgenommen"])
            self.assertEqual(site.upcoming(root)["website"], REFERENCE)

    def test_discord_comes_first_and_holds_back_the_others(self):
        self.assertEqual(site.order()[:14], [
            "discord", "ebay", "quoka", "reverb", "suno", "openrouter", "youtube", "telegram",
            "facebook", "tiktok", "instagram", "github", "reddit", "linkedin"])
        self.assertTrue(all(site.section(n) for n in site.order()[:15]))
        self.assertEqual(site.export(site.load("discord"))["rubrik"], "Kommunikation")
        with workspace() as root:
            shutil.rmtree(root / "ebay")
            for proof in (root / "discord" / "belege").glob("*.json"):
                proof.unlink()
            with self.assertRaisesRegex(CardError, "zuerst discord"):
                webbot.begin("ebay", root)

    def test_ebay_never_offers_a_real_bid_or_purchase(self):
        profile = site.load("ebay")["site"]
        self.assertEqual(site.export(site.load("ebay"))["rubrik"], "Marktplätze")
        self.assertNotIn("freigabe", {f["wirkung"] for f in profile["funktionen"]})
        self.assertEqual(profile["zustaende"], [])

    def test_a_website_without_page_states_is_checked_without_a_tab(self):
        with workspace() as root:
            loaded = site.load("discord", root)
            fake = Fake(loaded, **{
                "discord.stand": {"ok": True, "zustand": "läuft"},
                "discord.grenzen": {"ok": True, "nicht_moeglich": ["lesen"], "grund": "Regeln"}})
            result = webbot.check(loaded, fake)
            self.assertTrue(result["bestanden"], result)
            self.assertEqual([c for c, _ in fake.asked], ["discord.stand", "discord.grenzen"])
            down = Fake(loaded, **{**fake.changed, "discord.stand": {
                "ok": False, "fehler": "status_unbekannt", "hinweis": "antwortet nicht"}})
            self.assertFalse(webbot.check(loaded, down)["bestanden"])
            self.assertNotIn("Schablone an", webbot.tasks(loaded))

    def test_a_filtered_answer_can_stop_the_run_and_show_a_twin(self):
        with workspace() as root:
            loaded = site.load(REFERENCE, root)
            state = next(s for s in loaded["site"]["zustaende"] if s["id"] == "anzeige-formular")

            class Later(Fake):
                extra = None

                def call(self, card, params=None):
                    answer = super().call(card, params)
                    word = (params or {}).get("suche", "")
                    return self.extra(answer) if card == "schablone.karte" and word else answer

            fake = Later(loaded)
            fake.at = state
            fake.extra = lambda answer: {"ok": False, "fehler": "anmeldung_noetig"}
            with self.assertRaises(webbot.Stopped):
                webbot.see(fake, state)
            self.assertEqual(sum(c == "schablone.karte" for c, _ in fake.asked), 2)
            fake.extra = lambda answer: {**answer, "elemente": answer["elemente"] + [
                {"id": "feld.titel-zwei", "rechteck": [0.1, 0.1, 0.1, 0.01]}]}
            self.assertIn("titel: 2-mal vorhanden", webbot.see(fake, state)["fehler"])
            fake.extra = lambda answer: {"ok": False, "hinweis": "gerade nicht"}
            self.assertIn("gerade nicht", webbot.see(fake, state)["fehler"][0])

    def test_no_map_is_kept_of_a_page_that_was_not_reached(self):
        with workspace() as root:
            loaded = site.load(REFERENCE, root)
            fake = Fake(loaded, **{"browser.oeffnen": {"ok": False, "hinweis": "lädt nicht"}})
            with self.assertRaisesRegex(CardError, "not reached"):
                webbot.learn(loaded, fake)
            self.assertNotIn("schablone.erfassen", [c for c, _ in fake.asked])

    def test_proofs_hold_nothing_personal(self):
        with workspace() as root:
            loaded = site.load(REFERENCE, root)
            for seen in ("ok", "Nachricht von mia@example.org gelesen", "Anzeige 3141592653 ist da"):
                with self.assertRaises(CardError):
                    webbot.record(loaded, "anzeigen.liste", "chatgpt", True, seen, "x")

    def test_sheet_names_no_cards_in_the_requests(self):
        loaded = site.load(REFERENCE)
        for f in loaded["site"]["funktionen"]:
            for words in f["probe"]["auftraege"]:
                self.assertFalse(any(card in words for card in f["ablauf"]))
        self.assertIn("Freigabefenster", webbot.tasks(loaded))


if __name__ == "__main__":
    unittest.main()
