import csv
import hashlib
import json
import unittest
from evaluate_v2 import ROOT, generate, summarize


class LockedReviewTests(unittest.TestCase):
    def test_evidence_and_reports(self):
        rows = list(generate())
        self.assertEqual(len(rows), 228)
        self.assertEqual(sum(len(r["authorization_v2"]["checks"]) for r in rows), 95)
        self.assertEqual(summarize(rows), (ROOT/"reports/v2/summary.md").read_text())
        with (ROOT/"reports/v2/verdicts.jsonl").open() as f:
            self.assertEqual(rows, list(map(json.loads, f)))

    def test_recordings_disjoint_and_complete(self):
        folder = ROOT/"validation"
        def ids(path):
            with (folder/path).open() as f:
                return {r["simulation"] for r in csv.DictReader(f,delimiter="\t")}
        old, new = ids("sample.tsv"), ids("v2/sample.tsv")
        self.assertFalse(old & new)
        self.assertEqual(len(new),56)
        self.assertEqual(new, ids("v2/comparison.tsv"))
        self.assertEqual(old|new, {r["simulation"] for r in generate() if r["authorization_v2"]["checks"]})
        for line in (folder/"v2/reviewed.sha256").read_text().splitlines():
            expected, path = line.split()
            self.assertEqual(hashlib.sha256((folder/"v2"/path).read_bytes()).hexdigest(), expected)
