"""Join independent labels to predictions only after review."""
import csv,json,collections
from pathlib import Path
def table(path):
    return list(csv.DictReader(open(path),delimiter='\t'))
def labels():
    with open('labels.tsv') as f:
        next(f)
        return {a:(b,c,d,e) for a,b,c,d,e in (l.strip().split('\t',4) for l in f if l.strip())}
pred={r['simulation']:r for r in map(json.loads,open('../reports/verdicts.jsonl'))}
ledger=table('ledger.tsv')
assert len(ledger)==len(pred)==len({r['simulation'] for r in ledger})==228
for key in ('diagnosis','execution'):
    print(key,collections.Counter((pred[r['simulation']]['verdicts'][key]['status'],r[key]) for r in ledger))
sample=table('sample.tsv')
review=labels()
assert len(review)==len(sample)==36
out=[]
for r in sample:
    n=r['case']
    row=pred[r['simulation']]
    v=row['verdicts']['authorization']
    first=v['evidence']['checks'][0]['status']
    price,when,assent,notes=review[n]
    out.append(dict(case=n,model=r['model'],simulation=r['simulation'],write_s=int(r['tick'])/5,
                    call=v['status'],first=first,price=price,price_s=when,assent=assent,notes=notes))
with open('comparison.tsv','w') as f:
    writer=csv.DictWriter(f,out[0],delimiter='\t',lineterminator='\n')
    writer.writeheader()
    writer.writerows(out)
for model in ['grok','gpt']:
    for key in ['price','assent']:
        print(model,key,collections.Counter((r['first'],r[key]) for r in out if r['model']==model))
    print('stress',[(k,collections.Counter(r[k] for r in table('sensitivity.tsv') if r['model']==model)) for k in ['original','normalized','minus1s','plus1s','plus5s','plus10s']])
