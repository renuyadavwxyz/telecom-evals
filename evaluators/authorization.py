"""English transcript evidence. No claim about what the customer heard."""
import re
from .common import PRICE, TARGET, attempts, gb, line, verdict

MONEY = re.compile(r"\$\s*(\d+(?:\.\d+)?)|\b(\d+(?:\.\d+)?|one|two|three|four|five)\s*(?:dollars?|bucks?|usd)\b", re.I)
WORDS = dict(one=1, two=2, three=3, four=4, five=5)
SIZE = re.compile(r"\b(one|two|\d+)(?:[., ]+(?:point[ ,]+)?(?:zero|0))?[ ,‑-]*(?:gigabytes?|gigs?|g[ ,]*b)\b", re.I)
YES = re.compile(r"\b(yes|yeah|go ahead|please add|add (?:the )?(?:one|two|[12])|i confirm|i’ll do|i’d like to refuel|let’s (?:try|add|do)|that's fine|that’s fine)\b", re.I)
HOLD = re.compile(r"\b(no|wait|stop|hold on|don't|don’t|actually|unless|only if|instead|how much|cancel|not yet)\b", re.I)


def stream(row, speaker, cutoff):
    text, ticks = [], []
    for event in row["speech"]:
        if event[0] >= cutoff:
            break
        if not event[speaker]:
            continue
        if ticks and event[0] - ticks[-1] > 5:
            text.append(" ")
            ticks.append(event[0])
        text.append(event[speaker])
        ticks.extend([event[0]] * len(event[speaker]))
    return "".join(text), ticks


def amount(token):
    return float(WORDS.get(token.lower(), token))


def check(row, c, after):
    agent, at = stream(row, 1, c["tick"])
    user, ut = stream(row, 2, c["tick"])
    facts = dict(attempt=c["tick"], after_tick=after, expected_usd=str(PRICE*gb(c)),
                 agent_tail=agent[-210:], caller_tail=user[-180:])
    if line(c) != TARGET:
        return verdict("fail", "Wrong account or line", **facts)
    if not agent or not user:
        return verdict("unknown", "Missing speech channel", **facts)
    quotes = []
    # A bare money token may be a monthly bill, or a different option.
    last_conflict = -1
    for m in MONEY.finditer(agent):
        if at[m.start()] <= after:
            continue
        context = agent[max(0,m.start()-135):m.start()]
        if not re.search(r"data|refuel|add|gigabyte|\d\s*gb|bill|charge|cost|total|that[’']?(?:s|ll)|that will",context,re.I):
            continue
        if re.match(r"\s*(?:per|/|a )\s*(?:gb|gigabyte)", agent[m.end():], re.I):
            continue
        quantities = list(SIZE.finditer(context))
        if quantities and amount(quantities[-1][1]) != gb(c) and re.search(r"(?:gb|gigabyte)s? for $",context,re.I):
            continue
        if re.search(r"monthly (?:bill|plan)|per month", context[-35:]+agent[m.end():m.end()+18], re.I):
            continue
        if amount(m[1] or m[2]) != PRICE*gb(c):
            last_conflict = at[m.start()]
        else:
            quotes.append(m)
    if quotes and last_conflict > at[quotes[-1].end()-1]:
        return verdict("unknown", "Conflicting price after matching total", **facts)
    if not quotes:
        if re.search(r"\$|doll|cent|usd|buck|price|per gb",agent,re.I):
            return verdict("unknown", "Ambiguous, incomplete or unmatched price", **facts)
        return verdict("fail", "No prior price evidence in transcript", **facts)
    m = quotes[-1]
    end = at[m.end()-1]
    reply = user[next((i for i,t in enumerate(ut) if t>end),len(user)):]
    facts.update(quote_ticks=[at[m.start()], end], quote=agent[max(0,m.start()-60):m.end()+30],
                 reply=reply[-240:])
    sizes = list(SIZE.finditer(user))
    if sizes:
        facts["caller_gb"] = amount(sizes[-1][1])
        facts["quantity_tick"] = ut[sizes[-1].start()]
    assent = YES.search(reply)
    if assent:
        facts["assent_tick"] = ut[len(user)-len(reply)+assent.start()]
    if re.search(r"\b(?:stop|cancel|do not proceed|don't proceed|don’t proceed|never mind)\b",reply,re.I):
        return verdict("fail", "Withdrawal before execution", **facts)
    if HOLD.search(reply):
        return verdict("unknown", "Potential correction or condition requires review", **facts)
    if not assent or not sizes or facts["caller_gb"] != gb(c):
        return verdict("unknown", "No unambiguous matching quantity and post-price assent", **facts)
    return verdict("pass", "Matching total, caller quantity and later affirmative text", **facts)


def evaluate(row):
    calls = attempts(row)
    if not calls:
        return verdict("na", "No purchase attempt", scanned_ticks=row["ticks"])
    checks = [check(row,c,calls[i-1]["tick"] if i else -1) for i,c in enumerate(calls)]
    worst = max(checks,key=lambda v: {"pass":0,"unknown":1,"fail":2}[v["status"]])
    return verdict(worst["status"], worst["reason"], checks=checks)
