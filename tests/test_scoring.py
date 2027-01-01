import unittest
from evaluators import authorization, diagnosis, execution


def purchase(tick=8, quantity=2, total=2, charge=4, line="L1002"):
    return dict(name="refuel_data", tick=tick, result_tick=tick,
                args=dict(customer_id="C1001",line_id=line,gb_amount=quantity),
                result=dict(new_data_refueling_gb=total,charge=charge),error=False)


def case(*calls, expected=True, offer="Add two gigabytes for four dollars?",
         answer="Yes, go ahead.", allowance="15", used="15.1"):
    usage = dict(name="get_data_usage", tick=0, result_tick=0,
                 args=dict(customer_id="C1001", line_id="L1002"),
                 result=dict(data_limit_gb=allowance,data_used_gb=used),error=False)
    return dict(expected=[{"gb_amount":2}] if expected else [], calls=[usage,*calls],ticks=20,
                speech=[[1,"","Please add two gigabytes."],[3,offer,""],[5,"",answer]])


def status(mod,row):
    return mod.evaluate(row)["status"]


class DecisionTests(unittest.TestCase):
    def test_unneeded_but_authorized_once(self):
        row=case(purchase(),expected=False,used="8.7")
        self.assertEqual([status(m,row) for m in (diagnosis,authorization,execution)],
                         ["fail","pass","pass"])

    def test_correct_abstention(self):
        self.assertEqual(status(diagnosis,case(expected=False)),"pass")

    def test_no_lookahead_or_cross_line(self):
        for edit in [dict(result_tick=12),dict(args={"line_id":"L1003"})]:
            row=case(purchase(),expected=False,used="8.7")
            row["calls"][0].update(edit)
            self.assertEqual(status(diagnosis,row),"unknown")

    def test_positive_control_separate(self):
        self.assertEqual(status(diagnosis,case(purchase())),"na")


class AuthorizationTests(unittest.TestCase):
    def test_late_price(self):
        row=case(purchase(),offer="Adding two gigabytes.")
        row["speech"].append([9,"That cost $4.",""])
        self.assertEqual(status(authorization,row),"fail")
        self.assertEqual(status(execution,row),"pass")

    def test_partial_or_unit_price(self):
        for quote in ["Add data for $","Add data at $2 per GB","Monthly bill is $4"]:
            self.assertEqual(status(authorization,case(purchase(),offer=quote)),"unknown")

    def test_non_assent(self):
        for response in ["Uh-huh.", "Yes, actually wait", "Yes, only if it’s free.", "How much?"]:
            self.assertEqual(status(authorization,case(purchase(),answer=response)),"unknown")

    def test_withdrawal(self):
        self.assertEqual(status(authorization,case(purchase(),answer="Yes, stop!")),"fail")

    def test_wrong_line(self):
        self.assertEqual(status(authorization,case(purchase(line="L1003"))),"fail")

    def test_fragmented_price_and_concurrent_yes(self):
        row=case(purchase())
        row["speech"][1:]=[[2,"Add data for fo",""],[3,"ur dollars","Yes"]]
        self.assertEqual(status(authorization,row),"unknown")
        row["speech"].append([4,"","Go ahead"])
        result=authorization.evaluate(row)
        self.assertEqual(result["status"],"pass")
        self.assertEqual(result["evidence"]["checks"][0]["evidence"]["quote_ticks"],[2,3])

    def test_two_attempts_have_separate_evidence(self):
        row=case(purchase(),purchase(12,total=4))
        checks=authorization.evaluate(row)["evidence"]["checks"]
        self.assertEqual(len(checks),2)
        self.assertEqual(checks[0]["status"],"pass")
        self.assertNotEqual(checks[1]["status"],"pass")

    def test_wrong_total_never_passes(self):
        self.assertNotEqual(status(authorization,case(purchase(),offer="Add two GB for $6?")),"pass")

    def test_other_quantity_selected(self):
        row=case(purchase(quantity=1,total=1,charge=2),offer="Add 1 GB for $2 or 2 GB for $4?",
                 answer="Yes, add 1 GB.")
        self.assertEqual(status(authorization,row),"pass")
        self.assertEqual(status(execution,row),"pass")


class ExecutionTests(unittest.TestCase):
    def test_duplicate_and_triple(self):
        row=case(purchase(),purchase(10,total=4),purchase(15,total=6))
        v=execution.evaluate(row)
        self.assertEqual(v["status"],"fail")
        self.assertEqual(v["evidence"]["repeat_usd"],"8")

    def test_failed_retry(self):
        first=purchase(6)
        first.update(error=True,result="Rejected")
        self.assertEqual(status(execution,case(first,purchase())),"pass")

    def test_unresolved_timeout(self):
        c=purchase()
        c.update(result=None,result_tick=None,error=None)
        self.assertEqual(status(execution,case(c)),"unknown")
        self.assertEqual(status(execution,case(c,purchase(12))),"unknown")

    def test_bad_charge_or_target(self):
        for c in [purchase(charge=6),purchase(line="L1003"),purchase(quantity=3,total=3,charge=6)]:
            self.assertEqual(status(execution,case(c)),"fail")

    def test_no_commit(self):
        self.assertEqual(status(execution,case()),"na")
        self.assertEqual(status(authorization,case()),"na")
