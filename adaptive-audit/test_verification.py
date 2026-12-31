import copy
import csv
import json
import tempfile
import unittest
from pathlib import Path

from verify import PROTOCOL, ROOT
from verify_summary import compare, reconstruct, verify_receipts


class IndependentSummary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = ROOT / "evidence"
        with (folder / "episodes.csv").open(newline="") as f:
            cls.rows = list(csv.DictReader(f))
        cls.maps = json.loads((folder / "maps.json").read_text())
        cls.original = json.loads((folder / "summary.json").read_text())
        cls.expected = reconstruct(cls.rows, cls.maps, PROTOCOL["policies"])

    def test_matches_frozen_summary(self):
        compare(self.expected, self.original)

    def test_rejects_corruption_even_after_rehashing(self):
        for key in ("paired_difference", "exact_difference", "decision", "episodes",
                    "map_differences", "cluster_bootstrap_95", "metrics"):
            changed = copy.deepcopy(self.original)
            if key == "metrics":
                changed[key]["adaptive"]["failed_queries"] += 1
            elif isinstance(changed[key], list):
                changed[key][0] += .01
            else:
                changed[key] = False
            with self.subTest(key=key), self.assertRaises(ValueError):
                compare(self.expected, changed)

    def test_unpaired_data_rejected(self):
        for bad in (self.rows[:-1], self.rows + self.rows[:1]):
            with self.assertRaises(ValueError):
                reconstruct(bad, self.maps, PROTOCOL["policies"])

    def test_empty_receipt_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "SHA256SUMS").touch()
            with self.assertRaises(ValueError):
                verify_receipts(Path(tmp))
