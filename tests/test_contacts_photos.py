import unittest

from appatlas.apps import PROVIDERS, TRANSLATORS
from appatlas.apps.contacts import Contacts, translate
from appatlas.apps.photos import Photos


class FakeContacts(Contacts):
    """Keeps entries in memory; `stubborn` ones survive delete."""

    def __init__(self, stubborn=()):
        super().__init__()
        self.alive, self.sent, self.stubborn = set(), [], stubborn

    def send(self, operation, params):
        self.sent.append(operation)
        value = None
        if operation == "exists":
            value = params["object"][-1]["id"] in self.alive
        elif operation == "delete" and params["object"][-1]["id"] not in self.stubborn:
            self.alive.discard(params["object"][-1]["id"])
        elif operation == "list":
            value = []
        return {"ok": True, "value": value, "error": None}


class Guards(unittest.TestCase):
    def test_registered(self):
        self.assertIs(PROVIDERS["com.apple.AddressBook"], Contacts)
        self.assertIs(PROVIDERS["com.apple.Photos"], Photos)
        self.assertIs(TRANSLATORS["com.apple.AddressBook"], translate)

    def test_foreign_objects_are_refused_before_any_call(self):
        provider = FakeContacts()
        for values in ({"object": "x:ABPerson"}, {"container": "x:ABGroup"}, {"item": "x"}):
            with self.assertRaises(RuntimeError):
                provider.call("delete", "person", **values)
        self.assertEqual(provider.sent, [])
        provider.guard({"object": provider.missing("person")})
        photos = Photos()
        with self.assertRaises(RuntimeError):
            photos.chain("album", "user-album/L0/040")

    def test_only_own_containers_and_no_import(self):
        self.assertEqual(Photos.classes, ("album", "folder"))
        for name in ("import", "add", "duplicate", "export", "search"):
            self.assertIn(name, Photos.excluded)
        for cls in ("application", "entry"):
            self.assertNotIn(cls, Contacts.classes)

    def test_cleanup_deletes_own_entries_and_reports_what_stays(self):
        provider = FakeContacts()
        for ref in ("p1:ABPerson", "g1:ABGroup"):
            provider.register("person" if "Person" in ref else "group", ref)
            provider.alive.add(ref)
        provider.cleanup()
        self.assertEqual(provider.alive, set())
        self.assertEqual(provider.sent[-3:], ["command.save", "exists", "exists"])
        stuck = FakeContacts(stubborn=("p2:ABPerson",))
        stuck.register("person", "p2:ABPerson")
        stuck.alive.add("p2:ABPerson")
        with self.assertRaises(RuntimeError):
            stuck.cleanup()


class FakePhotos(Photos):
    """A folder takes its contents with it; nested folders cannot be deleted directly."""

    def __init__(self, keeps_children=False):
        super().__init__()
        self.parents, self.deleted, self.keeps_children = {}, [], keeps_children

    def send(self, operation, params):
        ref = params["object"][-1]["id"]
        if operation == "delete":
            self.deleted.append(ref)
            gone = [ref] if self.keeps_children else [
                ref, *(k for k, v in self.parents.items() if v == ref)]
            for key in gone:
                self.parents.pop(key, None)
        return {"ok": ref in self.parents or operation == "delete", "value": ref, "error": None}


class PhotosCleanup(unittest.TestCase):
    def test_nested_folders_go_with_their_parent_and_are_checked(self):
        for keeps_children in (False, True):
            provider = FakePhotos(keeps_children)
            top = provider.register("folder", "a/L0/020")
            child = provider.register("folder", "b/L0/020", top)
            provider.parents = {top: None, child: top}
            if keeps_children:
                with self.assertRaises(RuntimeError):
                    provider.cleanup()
            else:
                provider.cleanup()
            self.assertEqual(provider.deleted, [top])


class Translation(unittest.TestCase):
    def operation(self, command, cls, values, prop=None):
        route = {"command": command, "class": cls}
        if prop:
            route["property"] = prop
        return translate(route, values)

    def test_details_are_addressed_below_their_person(self):
        _, params = self.operation("get", "email", {"object": "p", "item": "e"}, "value")
        self.assertEqual(params["object"], [{"class": "person", "id": "p"},
                                            {"class": "email", "id": "e"}])
        _, params = self.operation("make", "custom date",
                                   {"container": "p", "label": "a", "value": "2001-02-03"})
        self.assertEqual(params["at"], [{"class": "person", "id": "p"}])
        self.assertEqual(params["properties"]["value"], {"$date": "2001-02-03"})

    def test_membership_and_dates(self):
        operation, params = self.operation("remove", "person", {"object": "p", "container": "g"})
        self.assertEqual(operation, "command.remove")
        self.assertEqual(params["arguments"],
                         {"from": {"$object": [{"class": "group", "id": "g"}]}})
        _, params = self.operation("set", "person", {"object": "p", "value": "1990-04-07"},
                                   "birth date")
        self.assertEqual(params["value"], {"$date": "1990-04-07"})
        _, params = self.operation("make", "person", {"container": "g", "first name": "a"})
        self.assertEqual(params["at"], [{"class": "group", "id": "g"}])


if __name__ == "__main__":
    unittest.main()
