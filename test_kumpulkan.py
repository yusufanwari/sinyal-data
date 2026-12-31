import json
import os
import tempfile
import unittest

import isi_emas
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

    def test_trades_become_candles_like_kraken(self):
        c = isi_emas.candles([("10", 600.1), ("12.5", 700), ("9", 800), ("11", 899.9), ("8", 1500)])
        self.assertEqual(c[600], ["10", "12.5", "9", "11", 4])
        self.assertEqual(c[900], ["11", "11", "11", "11", 0])
        self.assertEqual(c[1500], ["8", "8", "8", "8", 1])
        self.assertEqual(sorted(c), [600, 900, 1200, 1500])

    def test_gold_months(self):
        dec = 1_701_388_800     # 1 Des 2023
        self.assertEqual(k.gold(self.root, rows(dec - 600, dec + 600)), 4)
        self.assertEqual(k.gold(self.root, rows(dec - 600, dec + 900, "9")), 1)
        with open(os.path.join(self.root, "emas", "2023-12.csv")) as f:
            self.assertEqual([x.split(",")[2] for x in f], ["1", "1", "9"])
        self.assertEqual(k.index(self.root, dec + 900)["EMAS"], ["2023-11"])


if __name__ == "__main__":
    unittest.main()
