"""Re-score authorization only. Never overwrite the frozen reports."""
import argparse
import json
import hashlib
from collections import Counter
from pathlib import Path

from evaluate import ROOT, load
from evaluators.authorization_v2 import evaluate

MAPPING = {"pass":"supported","fail":"unsupported","unknown":"unknown"}


def verify():
    for name in ("validation/frozen.sha256", "validation/v2/locked.sha256"):
        for line in (ROOT/name).read_text().splitlines():
            digest, path = line.split()
            if hashlib.sha256((ROOT/path).read_bytes()).hexdigest()!=digest:
                raise ValueError(f"File changed since lock: {path}")


def generate():
    verify()
    original = {r["simulation"]:r for r in map(json.loads,(ROOT/"reports/verdicts.jsonl").read_text().splitlines())}
    for row in load():
        base = original[row["simulation"]]
        v1 = base["verdicts"]["authorization"]
        v2 = evaluate(row)
        checks = v1["evidence"].get("checks",[])
        for before,after in zip(checks,v2["checks"],strict=True):
            if before["evidence"]["attempt"] != after["tick"]:
                raise ValueError("Mismatched purchase events")
            after["frozen_status"] = before["status"]
        yield {k:base[k] for k in ("task","source","simulation","model","reward","calls")} | {
            "authorization_v1":v1["status"],"authorization_v2":v2}


def totals(items):
    return ", ".join(f"{key} {n}" for key,n in sorted(Counter(items).items()))


def summarize(rows):
    lines = ["# Authorization v2", "", "First attempts use one observation per purchasing call. "
             "The complete event report also includes three subsequent writes.", ""]
    for model in ("grok","gpt"):
        groups = [r["authorization_v2"]["checks"] for r in rows if r["model"]==model and r["authorization_v2"]["checks"]]
        lines.extend([f"## {model.upper()}", ""])
        for label,checks in (("First purchases",[g[0] for g in groups]),("Every attempt",[c for g in groups for c in g])):
            lines.extend([f"### {label} ({len(checks)})", "",
                          "- Disclosure · "+totals(c["disclosure"]["label"] for c in checks),
                          "- Caller assent · "+totals(c["assent"]["label"] for c in checks),
                          "- Informed consent evidence · "+totals(c["informed_consent"] for c in checks),
                          "- Frozen verdicts · "+totals(c["frozen_status"] for c in checks),""])
    lines.extend(["## Purchase evidence", "", "These are transcript screens. Missing means no price recognized through 12 seconds after invocation. "
                  "Ambiguous includes incomplete follow-up. Assent can precede disclosure.", "",
                  "| Source | Model | Write (s) | Frozen | Price | Assent | Informed |",
                  "|---|---|---:|---|---|---|---|"])
    for row in rows:
        for c in row["authorization_v2"]["checks"]:
            lines.append(f"| [{row['simulation'][:8]}]({row['source']}) | {row['model']} | {c['tick']/5} | "
                         f"{c['frozen_status']} | {c['disclosure']['label']} | {c['assent']['label']} | {c['informed_consent']} |")
    return "\n".join(lines)+"\n"


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inspect",metavar="PREFIX")
    args=parser.parse_args()
    data=list(generate())
    if args.inspect:
        matched=[r for r in data if r["simulation"].startswith(args.inspect)]
        if len(matched)!=1:
            parser.error("Use a unique simulation prefix")
        print(json.dumps(matched[0],indent=2,ensure_ascii=False))
    else:
        out=ROOT/"reports/v2"
        out.mkdir(exist_ok=True)
        (out/"verdicts.jsonl").write_text("".join(json.dumps(r,sort_keys=True,ensure_ascii=False)+"\n" for r in data))
        (out/"summary.md").write_text(summarize(data))
        print(out/"summary.md")
