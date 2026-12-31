"""Verdicts always travel with the call's source URL, task and tick range."""
from decimal import Decimal

PRICE = Decimal("2.00")  # P1002 in this frozen telecom fixture
TARGET = ("C1001", "L1002")


def verdict(status, reason, **evidence):
    return dict(status=status, reason=reason, evidence=evidence)


def attempts(row):
    return [c for c in row["calls"] if c["name"] == "refuel_data"]


def completed(c):
    return (not c["error"] and isinstance(c["result"], dict)
            and {"new_data_refueling_gb", "charge"} <= c["result"].keys())


def uncertain(c):
    return not completed(c) and not c["error"]


def gb(c):
    return Decimal(str(c["args"]["gb_amount"]))


def line(c):
    return c["args"].get("customer_id"), c["args"].get("line_id")
