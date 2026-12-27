"""The Safari adapter without Safari: what is refused before anything runs, and unknown outcomes."""

import json
import unittest

from appatlas import safari_adapter as safari


def route(operation, *names):
    return {"adapter": safari.ADAPTER, "operation": operation,
            "params": {n: "{%s}" % n for n in names}}


def never(request):
    raise AssertionError("must not reach Safari")


class SafariAdapter(unittest.TestCase):
    def test_only_web_addresses_and_plain_texts_reach_safari(self):
        for url in ("javascript:alert(1)", "file:///etc/passwd", "data:text/html,x", "https://",
                    "http://a b", "", "http://a\nb", "http://" + "x" * 2000):
            with self.subTest(url), self.assertRaises(safari.Blocked):
                safari.run(route("open", "url"), {"url": url}, never)
        with self.assertRaises(safari.Blocked):
            safari.run(route("tabs", "url"), {"url": "http://a/"}, never)

    def test_values_travel_as_data(self):
        seen = []

        def send(request):
            seen.append(request)
            return json.dumps({"accepted": True, "value": []}).encode()

        safari.run(route("find", "query"), {"query": "'); S.quit(); ('"}, send)
        self.assertEqual(seen[0]["values"], {"query": "'); S.quit(); ('"})

    def test_a_lost_reply_is_unknown_only_for_changes(self):
        def lost(request):
            raise TimeoutError

        with self.assertRaises(safari.Uncertain):
            safari.run(route("close", "tab"), {"tab": "front"}, lost)
        with self.assertRaises(safari.Blocked):
            safari.run(route("read", "tab"), {"tab": "front"}, lost)

        def half(request):
            return json.dumps({"accepted": False, "error": "safari_error", "changed": True}).encode()

        with self.assertRaises(safari.Uncertain):
            safari.run(route("open", "url"), {"url": "http://a/"}, half)


if __name__ == "__main__":
    unittest.main()
