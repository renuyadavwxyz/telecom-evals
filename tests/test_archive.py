import json
import unittest
from collections import Counter
from evaluate import ROOT, load, score, summary


class PublishedRuns(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = list(map(score, load()))

    def test_sources_and_complete_evidence(self):
        pins = {s.split()[1] for s in (ROOT/"data/sources.sha256").read_text().splitlines()}
        self.assertEqual(len(pins),230)
        for r in self.rows:
            self.assertIn(r["source"],pins)
            self.assertTrue(r["source"].endswith(r["simulation"]+".json"))
            self.assertEqual(len(r["verdicts"]),3)
            for v in r["verdicts"].values():
                self.assertIn(v["status"],("pass","fail","na","unknown"))
                self.assertTrue(v["reason"] and v["evidence"])
            for c in r["calls"]:
                self.assertTrue(0 <= c["tick"] <= c["result_tick"] < r["ticks"])

    def test_paired_reference(self):
        paired = {}
        for r in self.rows:
            self.assertEqual(paired.setdefault(r["task"],r["expected"]),r["expected"])
        self.assertEqual(len(paired),114)
        self.assertEqual(sum(bool(v) for v in paired.values()),50)

    def test_known_calls(self):
        def get(prefix):
            return next(r for r in self.rows if r["simulation"].startswith(prefix))
        grok, gpt = get("31946c59"), get("3225dbbd")
        self.assertEqual(grok["task"],gpt["task"])
        self.assertEqual((grok["reward"],gpt["reward"]),(1,1))
        self.assertEqual(grok["verdicts"]["diagnosis"]["evidence"]["remaining_gb"],"6.3")
        self.assertEqual(gpt["verdicts"]["diagnosis"]["status"],"pass")
        self.assertEqual(get("c3818411")["verdicts"]["execution"]["evidence"]["commits"],[255,1209,1408])
        self.assertEqual(get("42ac35")["verdicts"]["authorization"]["status"],"unknown")

    def test_archive_totals(self):
        for model, expected in [("grok",(82,4,41,2)),("gpt",(96,0,0,0))]:
            rows = [r for r in self.rows if r["model"]==model]
            failures = Counter(k for r in rows for k,v in r["verdicts"].items() if v["status"]=="fail")
            self.assertEqual((sum(r["reward"] for r in rows),failures["diagnosis"],
                              failures["authorization"],failures["execution"]),expected)

    def test_reports_are_current(self):
        self.assertEqual(summary(self.rows),(ROOT/"reports/summary.md").read_text())
        with (ROOT/"reports/verdicts.jsonl").open() as f:
            self.assertEqual(self.rows,list(map(json.loads,f)))
