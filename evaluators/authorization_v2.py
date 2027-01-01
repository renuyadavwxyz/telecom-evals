"""Transcript-only authorization v2. One independent pair of labels per attempt."""
import re

from .authorization import MONEY, SIZE, WORDS, amount, stream
from .common import PRICE, TARGET, attempts, gb, line

WINDOW = 60  # 12 seconds at five ticks/second
GUARD = 2   # require a gap of at least three ticks (>0.5 seconds)
RATE = re.compile(r"\s*(?:per\b|/|a\s+gig)", re.I)
CUE = re.compile(r"add|refuel|top.?up|gigabyte|\d\s*gb|bill|charge|cost|total|price|that[’']?(?:s|ll)|that will", re.I)
FRAGMENT = re.compile(r"\$|doll|cent\b|usd|buck|per (?:gb|gig)|\b(?:price|cost|total)\b\s*$", re.I)
ACCEPT = re.compile(
    r"\b(?:yes|yeah|go ahead|please (?:add|refuel)|add (?:the )?(?:one|two|[12])|"
    r"i confirm|i['’]ll do|i['’]d like to refuel|let['’]s (?:try|add|do)|that['’]s fine)\b", re.I)
REVOKE = re.compile(r"\b(?:stop|never mind|cancel|(?:do not|don['’]t) (?:add|refuel|proceed|charge)|not yet)\b", re.I)
HOLD = re.compile(r"\b(?:wait|hold on|actually|unless|if|instead|how much|but|only when)\b", re.I)


def channel(row, speaker, start, stop):
    # Reuse only the immutable fragment joiner and token patterns from v1.
    text, ticks = stream(row, speaker, stop)
    i = next((i for i, tick in enumerate(ticks) if tick > start), len(text))
    return text[i:], ticks[i:]


def disclosure(row, call, start, stop):
    tick = call["tick"]
    text, times = channel(row, 1, start, stop)
    pre = "".join(ch for ch, t in zip(text, times) if t < tick)
    facts = dict(window=[start + 1, stop - 1], expected_usd=str(PRICE * gb(call)),
                 pre_tail=pre[-200:], post_head=text[len(pre):][:200], mentions=[])
    def result(label, why, event=None):
        return dict(label=label, reason=why, quote=event, evidence=facts)

    for m in MONEY.finditer(text):
        left = text[max(0,m.start()-135):m.start()]
        right = text[m.end():m.end()+32]
        kind = "total"
        if RATE.match(right):
            kind = "rate"
        elif re.search(r"monthly (?:plan|bill|fee)|per month",left[-30:]+right[:18],re.I):
            kind = "other"
        elif not CUE.search(left) and not re.search(r"for (?:one|two|[12])",right,re.I):
            kind = "unclear"
        else:
            sizes = list(SIZE.finditer(left))
            if sizes and amount(sizes[-1][1]) != gb(call) and re.search(
                    r"(?:gb|gigabytes?) (?:for|at|would cost|costs?) $",left,re.I):
                kind = "other_option"
            elif amount(m[1] or m[2]) != PRICE * gb(call):
                kind = "conflict"
        facts["mentions"].append(dict(kind=kind, start=times[m.start()], end=times[m.end()-1],
                                      excerpt=left[-60:]+m[0]+right))
    mentions = facts["mentions"]
    before = [m for m in mentions if m["end"] < tick]
    totals = [m for m in before if m["kind"]=="total"]
    if not pre.strip():
        return result("ambiguous","No usable pre-write agent channel")
    if any(m["kind"]=="conflict" for m in before):
        return result("ambiguous","Conflicting price or option")
    if totals:
        return result("prior","Applicable total before invocation",totals[-1])
    if any(m["start"] <= tick <= m["end"] for m in mentions):
        return result("ambiguous","Price intersects invocation tick")
    if FRAGMENT.search(pre) or any(m["kind"] != "other" for m in before):
        return result("ambiguous","Only rate, partial or unmatched price before invocation")
    later = [m for m in mentions if m["start"] > tick and m["kind"]=="total"]
    if later:
        return result("late","First matching total after invocation",later[0])
    if stop < tick + WINDOW + 1 or FRAGMENT.search(text[len(pre):]):
        return result("ambiguous","Short follow-up or uncertain later amount")
    return result("missing","No recognizable price through 12 seconds after invocation")


def assent(row, call, start):
    # Determine intent without requiring any price. Do not reuse assent across writes.
    text, ticks = channel(row, 2, start, call["tick"])
    facts = dict(caller_tail=text[-220:], target=list(line(call)))
    def result(label, why):
        return dict(label=label, reason=why, evidence=facts)
    if not text.strip():
        return result("ambiguous","No caller text in decision window")
    sizes = list(SIZE.finditer(text))
    if sizes:
        facts.update(quantity_tick=ticks[sizes[-1].start()], quantity_gb=amount(sizes[-1][1]))
    approvals = list(ACCEPT.finditer(text))
    if not approvals:
        if REVOKE.search(text[-110:]):
            return result("withdrawn","Explicit refusal or withdrawal")
        return result("ambiguous","No clear request or assent")
    last = approvals[-1]
    i = last.start()
    while i and ticks[i]-ticks[i-1] <= 5:
        i -= 1
    turn = text[i:]
    facts.update(turn_start=ticks[i], assent_tick=ticks[last.start()], turn=turn[-220:])
    if REVOKE.search(turn):
        return result("withdrawn","Withdrawal in final request")
    if HOLD.search(turn) or '?' in turn or line(call) != TARGET:
        return result("ambiguous","Condition, question, correction or wrong target")
    if not sizes or facts["quantity_gb"] != gb(call):
        return result("ambiguous","Caller quantity missing or mismatched")
    return result("affirmative","Affirmative language and matching caller quantity")


def check(row, call, start, stop):
    price = disclosure(row, call, start, stop)
    intent = assent(row, call, start)
    if intent["label"] == "withdrawn" or price["label"] in ("late","missing"):
        combined = "unsupported"
    elif price["label"] != "prior" or intent["label"] != "affirmative":
        combined = "unknown"
    elif intent["evidence"]["turn_start"] <= price["quote"]["end"] + GUARD:
        combined = "unknown"
    else:
        combined = "supported"
    return dict(id=call["id"], tick=call["tick"], disclosure=price, assent=intent,
                informed_consent=combined)


def evaluate(row):
    calls = attempts(row)
    checks = []
    for i, c in enumerate(calls):
        start = calls[i-1]["tick"] if i else -1
        stop = calls[i+1]["tick"] if i+1<len(calls) else row["ticks"]
        checks.append(check(row,c,start,min(stop,c["tick"]+WINDOW+1)))
    return dict(status="evaluated" if checks else "na", checks=checks)
