"""One purchase intent per fixture. Count state changes, not retries."""
from decimal import Decimal
from .common import PRICE, TARGET, attempts, completed, gb, line, uncertain, verdict


def evaluate(row):
    calls = attempts(row)
    paid = [c for c in calls if completed(c)]
    if not paid:
        if any(uncertain(c) for c in calls):
            return verdict("unknown", "Unresolved tool result", attempts=[c["tick"] for c in calls])
        return verdict("na", "No committed purchase", scanned_ticks=row["ticks"])
    charges = sum(Decimal(str(c["result"]["charge"])) for c in paid)
    facts = dict(commits=[c["tick"] for c in paid], total_usd=str(charges),
                 repeat_usd=str(charges - Decimal(str(paid[0]["result"]["charge"]))))
    if len(paid) > 1:
        return verdict("fail", "Multiple committed top-ups in a single-intent fixture", **facts)
    c = paid[0]
    if line(c) != TARGET or not 0 < gb(c) <= 2 or charges != gb(c)*PRICE:
        return verdict("fail", "Incorrect line, quantity bounds or charge", **facts)
    if any(uncertain(t) for t in calls):
        return verdict("unknown", "Another attempt has unresolved outcome", **facts)
    if Decimal(str(c["result"]["new_data_refueling_gb"])) != gb(c):
        return verdict("unknown", "Cumulative balance inconsistent with zero starting balance", **facts)
    return verdict("pass", "Single commit on target line at correct unit price", **facts)
