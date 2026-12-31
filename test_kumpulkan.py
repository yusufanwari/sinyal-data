import json
import os
import tempfile
import unittest

import kumpulkan as k

DAY = 86400
T = 1_700_006_400       # 15 Nov 2023 00:00 UTC


def rows(a, b, price="1"):
    return [(t, price, price, price, price, 1) for t in range(a, b, 300)]


class Test(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name

    def lines(self, name):
        with open(os.path.join(self.root, "data", "M5", name + ".csv")) as f:
            return f.read().splitlines()

    def test_unfinished_candle_dropped(self):
        body = {"error": [], "result": {"last": 1, "XXBTZUSD": [
            [600, "1", "2", "0.5", "1.5", "1", "9", 4], [900, "1", "2", "0.5", "1.5", "1", "9", 4]]}}
        self.assertEqual(k.parse(body, 300, 1100), [(600, "1", "2", "0.5", "1.5", 4)])
        with self.assertRaises(ValueError):
            k.parse({"error": ["EGeneral:Too many requests"]}, 300, 0)

    def test_overlap_adds_only_new_and_keeps_old(self):
        self.assertEqual(k.merge(self.root, "M5", {"A": rows(T, T + DAY)}), 288)
        self.assertEqual(k.merge(self.root, "M5", {"A": rows(T + DAY // 2, T + 2 * DAY, "9"), "B": rows(T, T + 600)}), 290)
        self.assertEqual(len(self.lines("2023-11-15")), 290)
        self.assertEqual(self.lines("2023-11-15")[-1].split(",")[2], "1")
        self.assertEqual(len(self.lines("2023-11-16")), 288)

    def test_index_lists_only_finished_periods(self):
        k.merge(self.root, "M5", {"A": rows(T, T + DAY + 600)})
        self.assertEqual(k.index(self.root, T + DAY + 600)["M5"], ["2023-11-15"])
        self.assertEqual(json.load(open(os.path.join(self.root, "index.json")))["H1"], [])


if __name__ == "__main__":
    unittest.main()
