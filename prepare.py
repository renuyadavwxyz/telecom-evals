"""Rebuild the offline event projection from byte-pinned public simulations."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
BASE = "https://sierra-tau-bench-public.s3.amazonaws.com/submissions/"
RUNS = {
    "grok": "grok-voice-think-fast-2-0_xai_2026-08-06/trajectories/telecom_regular_xai",
    "gpt": "gpt-live-1-diamond-alpha_openai_2026-09-09/trajectories/telecom_regular_openai_live__medium",
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checked_file(path, url, pins):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urlopen(url, timeout=120) as source:
            data = source.read()
    else:
        data = path.read_bytes()
    if digest(data) != pins[url]:
        raise ValueError(f"Source hash mismatch: {url}")
    if not path.exists():
        path.write_bytes(data)
    return json.loads(data)


def project(raw, task, entry, model, url):
    if (raw["task_id"], raw["id"], raw["trial"], raw["reward_info"]["reward"]) != (
        task["id"], entry["id"], 0, entry["reward"]
    ):
        raise ValueError(url)
    actions = task["evaluation_criteria"]["actions"]
    expected = [c["arguments"] for c in actions if c["name"] == "refuel_data"]
    if len(expected) > 1:
        raise ValueError("Only single-refuel tasks supported")
    calls, results, speech = [], {}, []
    for n, tick in enumerate(raw["ticks"]):
        if tick["tick_id"] != n or tick["tick_duration_seconds"] != 0.2:
            raise ValueError(f"Unexpected tick {n} at {url}")
        for c in tick["agent_tool_calls"] or []:
            if c["name"] in ("get_data_usage", "refuel_data"):
                calls.append(dict(tick=n, id=c["id"], name=c["name"], args=c["arguments"]))
        for r in tick["agent_tool_results"] or []:
            if r["id"] in results:
                raise ValueError(f"Repeated result ID {url}")
            results[r["id"]] = (n, r["content"], r["error"])
        chunks = [(tick[k+"_chunk"] or {}).get("content") or "" for k in ("agent","user")]
        if any(chunks):
            speech.append([n, *chunks])
    for c in calls:
        t, body, error = results.get(c["id"], (None, None, None))
        if body:
            try:
                body = json.loads(body)
            except json.JSONDecodeError:
                pass
        c.update(result_tick=t, result=body, error=error)
    return dict(model=model, task=task["id"], simulation=raw["id"], source=url,
                reward=entry["reward"], expected=expected, ticks=len(raw["ticks"]),
                calls=calls, speech=speech if any(c["name"]=="refuel_data" for c in calls) else [])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cache", type=Path, default=ROOT/"raw")
    args = p.parse_args()
    pins = dict(line.split()[::-1] for line in (ROOT/"data/sources.sha256").read_text().splitlines())
    records, criteria = [], {}
    for model, path in RUNS.items():
        base = BASE+path
        cache = args.cache/model
        idx = checked_file(cache/"results.json", base+"/results.json", pins)
        tasks = {t["id"]: t for t in idx["tasks"]}
        for entry in sorted(idx["simulation_index"], key=lambda x:x["task_id"]):
            task = tasks[entry["task_id"]]
            if criteria.setdefault(task["id"], task["evaluation_criteria"]) != task["evaluation_criteria"]:
                raise ValueError("Task criteria differ")
            name = entry["id"]+".json"
            url = base+"/simulations/"+name
            raw = checked_file(cache/name, url, pins)
            records.append(project(raw, task, entry, model, url))
    body = b"".join((json.dumps(r,sort_keys=True,separators=(",",":"))+"\n").encode() for r in records)
    target = ROOT/"data/events.gz"
    if target.exists() and gzip.decompress(target.read_bytes()) != body:
        raise ValueError("Projection changed. Inspect before replacing the frozen dataset.")
    target.write_bytes(gzip.compress(body,mtime=0))
    print(len(records), "records. Uncompressed SHA-256", digest(body))


if __name__ == "__main__":
    main()
