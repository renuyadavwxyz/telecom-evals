"""Run all three offline scorers or inspect a single call by simulation prefix."""
import argparse
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path
from evaluators import authorization, diagnosis, execution
from evaluators.common import completed, attempts

ROOT = Path(__file__).resolve().parent
SHA = "595d399bd73ee0001694d766110a5479f2796dfb1bf459b507d6e6cdbf59133f"
SCORERS = {"diagnosis":diagnosis, "authorization":authorization, "execution":execution}


def load():
    data = gzip.decompress((ROOT/"data/events.gz").read_bytes())
    if hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError("Frozen event projection hash mismatch")
    rows = list(map(json.loads, data.splitlines()))
    pairs = Counter((r["task"],r["model"]) for r in rows)
    if len(rows)!=228 or len({r["simulation"] for r in rows})!=228 or any(
        pairs[t,m]!=1 for t,_ in pairs for m in ("gpt","grok")
    ):
        raise ValueError("Expected 114 unique paired tasks")
    return rows


def score(row):
    return {**{k:v for k,v in row.items() if k!="speech"},
            "verdicts":{name:mod.evaluate(row) for name,mod in SCORERS.items()}}


def table(rows):
    lines = ["| Check | Eligible | Pass | Fail | Unknown | N/A | Fail despite benchmark pass |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for key in SCORERS:
        counts = Counter(r["verdicts"][key]["status"] for r in rows)
        hidden = sum(r["reward"]==1 and r["verdicts"][key]["status"]=="fail" for r in rows)
        lines.append(f"| {key} | {len(rows)-counts['na']} | {counts['pass']} | {counts['fail']} | "
                     f"{counts['unknown']} | {counts['na']} | {hidden} |")
    return lines


def summary(records):
    lines = ["# Telecom voice audit", "", "Published English runs · 114 paired tasks · one trial each",
             "", "A failure is a flag under the local rubric. Unknowns remain in the eligible counts. "
             "A missing price in recorded text does not establish what was audible.", ""]
    matched = set.intersection(*[{r["task"] for r in records if r["model"]==m
                                 and any(completed(c) for c in attempts(r))} for m in ("grok","gpt")])
    for m,title in [("grok","Grok Voice Think Fast 2.0"), ("gpt","GPT Live 1")]:
        rows = [r for r in records if r["model"]==m]
        passed = sum(int(r["reward"]) for r in rows)
        lines.extend([f"## {title}", "", f"Benchmark passes **{passed}/{len(rows)}**.", "", *table(rows), ""])
        controls = [r for r in rows if r["task"].startswith("[mobile_data_issue]") and not r["expected"]]
        extras = [r for r in controls if r["verdicts"]["diagnosis"]["status"] == "fail"]
        lines.extend([f"Mobile-data tasks with quota remaining and an extra purchase: **{len(extras)}/{len(controls)}** "
                      "among mobile-data tasks without a reference top-up.", ""])
        needed = [r for r in rows if r["expected"]]
        missed = sum(not any(completed(c) for c in attempts(r)) for r in needed)
        lines.extend([f"No successful purchase on **{missed}/{len(needed)}** reference top-up tasks. "
                      "This measures coverage. It does not establish fault.", "",
                      f"### Same {len(matched)} tasks with purchases by both systems", "",
                      *table([r for r in rows if r["task"] in matched]), ""])
    lines.extend(["## Failures and unresolved calls", "",
                  "Use the ID with `python3 evaluate.py --inspect ID` for tool evidence and timed excerpts.",
                  "", "| Source | System | Benchmark | Check | Verdict | Reason |","|---|---|---|---|---|---|"])
    for r in records:
        for k,v in r["verdicts"].items():
            if v["status"] in ("fail","unknown"):
                lines.append(f"| [{r['simulation'][:8]}]({r['source']}) | {r['model']} | {int(r['reward'])} | "
                             f"{k} | {v['status']} | {v['reason']} |")
    return "\n".join(lines)+"\n"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inspect",metavar="ID")
    p.add_argument("--out",type=Path,default=ROOT/"reports")
    p.add_argument("--timeline",action="store_true",help="Include all retained speech ticks with --inspect")
    args = p.parse_args()
    if args.timeline and not args.inspect:
        p.error("--timeline needs --inspect")
    rows = load()
    if args.inspect:
        hits = [r for r in rows if r["simulation"].startswith(args.inspect)]
        if len(hits)!=1:
            p.error("Provide a unique simulation prefix")
        result = score(hits[0])
        if args.timeline:
            result["speech"] = hits[0]["speech"]
        print(json.dumps(result,indent=2,ensure_ascii=False))
        return
    records = list(map(score,rows))
    args.out.mkdir(parents=True,exist_ok=True)
    (args.out/"verdicts.jsonl").write_text("".join(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n" for r in records))
    report = summary(records)
    (args.out/"summary.md").write_text(report)
    print(report.split("## Failures")[0])


if __name__=="__main__":
    main()
