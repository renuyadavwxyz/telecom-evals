"""Save ASR evidence without distributing the complete call recordings."""
from pathlib import Path
import csv, json, gzip, sys, hashlib
root=Path(sys.argv[1])
pins={name:sha for sha,name in (s.split() for s in Path('recordings.sha256').read_text().splitlines())}
records=[]
for r in csv.DictReader(open('sample.tsv'),delimiter='\t'):
    n=r['case']
    record=json.loads((root/(n+'.asr')).read_text())
    assert pins[n+'.wav']==record['sha256'] and record['cutoff']==int(r['tick'])/5
    for i,role in enumerate(('caller','agent')):
        record['short_'+role]=json.loads((root/(n+str(i)+'.check')).read_text())
    records.append(record)
Path('asr.gz').write_bytes(gzip.compress(json.dumps(records,sort_keys=True).encode(),mtime=0))
