"""Freeze strata before reviewing evidence. No evaluator imports."""
import json, hashlib, urllib.parse
from pathlib import Path
rows=list(map(json.loads,open('../reports/verdicts.jsonl')))
def key(r):
    return hashlib.sha256(('telecom-validation-v1/'+r['simulation']).encode()).hexdigest()
def group(r):
    v=r['verdicts']
    if v['diagnosis']['status']=='fail':return 'diagnosis'
    if v['execution']['status']=='fail':return 'repeated'
    return v['authorization']['status']
sample=[]
for model in ['gpt','grok']:
    for g in ['diagnosis','repeated','unknown','fail','pass']:
        a=sorted([r for r in rows if r['model']==model and group(r)==g],key=key)
        for r in a[:10]:
            sample.append(r)
sample.sort(key=lambda r:hashlib.sha256(r['simulation'].encode()).digest())
with open('sample.tsv','w') as out:
    print('case','model','simulation','stratum','tick','audio',sep='\t',file=out)
    for n,r in enumerate(sample,1):
        url=r['source'].split('simulations/')[0]+'artifacts/task_'+urllib.parse.quote(r['task'],safe='')+'/sim_'+r['simulation']+'/audio/both.wav'
        tick=min(c['tick'] for c in r['calls'] if c['name']=='refuel_data')
        print(f'{n:02}',r['model'],r['simulation'],group(r),tick,url,sep='\t',file=out)
