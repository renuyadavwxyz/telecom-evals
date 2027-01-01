import unittest
from evaluators.authorization_v2 import evaluate
from tests.test_scoring import case, purchase


def run(events, *ticks, length=150):
    row = case()
    row["ticks"] = length
    row["speech"] = events
    row["calls"] = [dict(purchase(t), id=str(i)) for i,t in enumerate(ticks or [40])]
    return evaluate(row)["checks"]


def labels(events, **kwargs):
    c = run(events, **kwargs)[0]
    return c["disclosure"]["label"], c["assent"]["label"], c["informed_consent"]


OFFER = [10, "Add two gigabytes for four dollars?", ""]
REQUEST = [22, "", "Yes, add two gigabytes please."]
LATE = [56, "I added 2 GB for $4.", ""]


class AuthorizationV2Tests(unittest.TestCase):
    def test_prior_and_assent(self):
        self.assertEqual(labels([OFFER,REQUEST]), ("prior","affirmative","supported"))

    def test_early_assent(self):
        self.assertEqual(labels([REQUEST,[30,OFFER[1],""]]), ("prior","affirmative","unknown"))

    def test_late_is_independent_of_assent(self):
        self.assertEqual(labels([[5,"Add 2 GB?",""],REQUEST,LATE]), ("late","affirmative","unsupported"))

    def test_missing_with_complete_followup(self):
        self.assertEqual(labels([[5,"Add 2 GB?",""],REQUEST]), ("missing","affirmative","unsupported"))

    def test_missing_channel_and_short_recording(self):
        self.assertEqual(labels([REQUEST])[0],"ambiguous")
        self.assertEqual(labels([[3,"Add data?",""],REQUEST],length=42)[0],"ambiguous")

    def test_rate_partial_conflicting_or_same_tick(self):
        for text in ("Add 2 GB at $2 per GB", "Add data for $", "Add 2 GB for $6"):
            self.assertEqual(labels([[5,text,""],REQUEST,LATE])[0],"ambiguous")
        self.assertEqual(labels([[1,"Hello",""],REQUEST,[40,OFFER[1],""]])[0],"ambiguous")

    def test_fragmented_and_interrupted_total(self):
        self.assertEqual(labels([[2,"Add 2 GB for fo",""],[3,"ur dollars",""],REQUEST])[0],"prior")
        self.assertEqual(labels([[39,"Add data for fo",""],[41,"ur dollars",""]])[0],"ambiguous")

    def test_correction_and_revocation(self):
        self.assertEqual(labels([OFFER,REQUEST,[25,""," Wait, stop."]])[1:],
                         ("withdrawn","unsupported"))
        self.assertEqual(labels([OFFER,[19,"","Yes, add two gigs only if free."]])[1],"ambiguous")

    def test_no_answer_or_wrong_quantity(self):
        self.assertEqual(labels([OFFER])[1],"ambiguous")
        self.assertEqual(labels([OFFER,[20,"","Yes, add one gigabyte."]])[1],"ambiguous")

    def test_guard_and_overlap(self):
        self.assertEqual(labels([OFFER,[12,"",REQUEST[2]]])[2],"unknown")
        self.assertEqual(labels([OFFER,[13,"",REQUEST[2]]])[2],"supported")

    def test_repeat_cannot_reuse_prior_assent(self):
        c=run([OFFER,REQUEST,[65,"How can I help?",""]],40,80)
        self.assertEqual(c[0]["informed_consent"],"supported")
        self.assertEqual(c[1]["assent"]["label"],"ambiguous")
        self.assertEqual(c[1]["disclosure"]["label"],"missing")

    def test_no_attempt(self):
        self.assertEqual(evaluate(case()),{"status":"na","checks":[]})
