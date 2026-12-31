"""Link case judgments only after labeling. Keep inconclusives in denominators."""
import csv
import json
from collections import Counter
from pathlib import Path


def read(name):
    with open(name) as f:
        return list(csv.DictReader(f,delimiter='\t'))


def compare():
    sample=read('sample.tsv')
    labels=read('labels.tsv')
    assert len(labels)==len(sample)==56
    reference={r['case']:r for r in labels}
    assert len(reference)==len(labels)
    previous={r["simulation"] for r in read("../sample.tsv")}
    records={r["simulation"]:r for r in map(json.loads,open("../../reports/v2/verdicts.jsonl"))}
    assert {r["simulation"] for r in sample}=={k for k,v in records.items()
            if v["authorization_v2"]["checks"] and k not in previous}
    out=[]
    for s in sample:
        entry=records[s["simulation"]]
        ref=reference[s["case"]]
        c,=entry["authorization_v2"]["checks"]
        assert c['tick']==int(s['tick'])
        v1={"pass":"supported","fail":"unsupported","unknown":"unknown"}[c["frozen_status"]]
        v2=c["informed_consent"]
        def outcome(label):
            if ref['informed']=='unknown':
                return 'unresolved'
            if label=='unknown':
                return 'abstain'
            if label==ref['informed']:
                return 'agree'
            return 'false_flag' if label=='unsupported' else 'miss'
        out.append(dict(case=s['case'],simulation=s['simulation'],model=entry['model'],
                        seconds=c['tick']/5,price=c['disclosure']['label'],audio_price=ref['price'],
                        assent=c['assent']['label'],audio_assent=ref['assent'],
                        v1=v1,v2=v2,audio_informed=ref['informed'],v1_result=outcome(v1),v2_result=outcome(v2)))
    return out


if __name__=='__main__':
    rows=compare()
    with open('comparison.tsv','w') as f:
        w=csv.DictWriter(f,rows[0],delimiter='\t',lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    for group in ['grok','gpt','all']:
        sub=[r for r in rows if r['model']==group or group=='all']
        print(group,len(sub))
        for key in ['price','assent','v1_result','v2_result']:
            print(key,Counter((r[key],r['audio_'+key]) if 'audio_'+key in r else r[key] for r in sub))
        print('transitions',Counter((r['v1_result'],r['v2_result']) for r in sub))
