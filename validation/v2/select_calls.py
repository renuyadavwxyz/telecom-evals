"""All remaining first purchases. Do not stratify on either scorer's predictions."""
import csv
import hashlib
import json
from pathlib import Path
from urllib.parse import quote

prior = {r['simulation'] for r in csv.DictReader(open('../sample.tsv'), delimiter='\t')}
calls = []
for r in map(json.loads, open('../../reports/verdicts.jsonl')):
    if r['simulation'] in prior:
        continue
    ticks = [c['tick'] for c in r['calls'] if c['name']=='refuel_data']
    if not ticks:
        continue
    assert len(ticks)==1
    base = r['source'].split('simulations/')[0]
    audio = base + 'artifacts/task_' + quote(r['task'], safe='') + '/sim_' + r['simulation'] + '/audio/both.wav'
    calls.append((r['simulation'],ticks[0],audio))
assert len(calls)==56
calls.sort(key=lambda x:hashlib.sha256(('audio-v2'+x[0]).encode()).digest())
with open('sample.tsv','w') as f:
    w=csv.writer(f,delimiter='\t',lineterminator='\n')
    w.writerow(['case','simulation','tick','audio'])
    for n, call in enumerate(calls,1):
        w.writerow([f'{n:02}',*call])
