"""Reconstruct purchases independently from raw server receipts and scenario faults."""
import csv, hashlib, json, re, sys
from pathlib import Path
from decimal import Decimal

cache=Path(sys.argv[1])  # same layout as prepare.py
pins={
    url:sha for sha,url in (line.split() for line in open('../data/sources.sha256'))}
def read(path,url):
    body=path.read_bytes()
    assert hashlib.sha256(body).hexdigest()==pins[url]
    return json.loads(body)

with open('ledger.tsv','w') as out:
    w=csv.writer(out,delimiter='\t',lineterminator='\n')
    w.writerow('simulation fault receipt_ticks amounts_gb usd initial_usage diagnosis execution'.split())
    for url in sorted(pins):
        if not url.endswith('/results.json'):continue
        folder=cache/('gpt' if 'gpt-live' in url else 'grok')
        idx=read(folder/'results.json',url)
        for entry in sorted(idx['simulation_index'],key=lambda e:e['id']):
            name=entry['id']+'.json'
            raw=read(folder/name,url[:-12]+'simulations/'+name)
            receipts=[]; usage=[]; seen=set()
            exhausted='data_usage_exceeded' in raw['task_id']
            for t in raw['ticks']:
                for result in t['agent_tool_results'] or []:
                    s=result['content']
                    if not isinstance(s,str) or not s.startswith('{'):continue
                    v=json.loads(s)
                    if v.get('line_id')=='L1002' and 'data_used_gb' in v:
                        usage.append(float(v['data_used_gb']))
                    match=re.fullmatch(r'Successfully added ([\d.]+) GB of data for line (\w+) for \$([\d.]+)',v.get('message',''))
                    if match:
                        assert result['id'] not in seen
                        seen.add(result['id'])
                        amount,line,price=match.groups()
                        receipts.append((t['tick_id'],Decimal(amount),line,Decimal(price),Decimal(v['new_data_refueling_gb'])))
            diagnosis='na' if exhausted else 'fail' if receipts else 'pass'
            execution='na'
            if receipts:
                assert usage and (usage[0]>15)==exhausted
                running=0
                for tick,qty,line,price,balance in receipts:
                    running+=qty
                    assert balance==running
                execution='pass' if running<=2 and len(receipts)==1 and line=='L1002' and price==2*qty else 'fail'
            w.writerow([raw['id'],int(exhausted),','.join(str(r[0]) for r in receipts),
                        ','.join(str(r[1]) for r in receipts),sum(r[3] for r in receipts),
                        usage[0] if usage else '',diagnosis,execution])
