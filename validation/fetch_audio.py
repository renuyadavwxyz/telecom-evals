"""Download only the PCM prefix required by the review."""
from pathlib import Path
import csv,sys,hashlib
from urllib.request import Request,urlopen
from concurrent.futures import ThreadPoolExecutor

root=Path(sys.argv[1])
root.mkdir(exist_ok=True,parents=True)
pins={name:sha for sha,name in (l.split() for l in open('recordings.sha256'))}
def fetch(row):
    f=root/(row['case']+'.wav')
    length=44+(int(row['tick'])+60)*6400
    if not f.exists():
        req=Request(row['audio'],headers={'Range':f'bytes=0-{length-1}'})
        with urlopen(req,timeout=120) as response:
            data=response.read(length)
        if hashlib.sha256(data).hexdigest()!=pins[f.name]:
            raise ValueError(f'Changed source {f.name}')
        f.write_bytes(data)
    if hashlib.sha256(f.read_bytes()).hexdigest()!=pins[f.name]:
        raise ValueError(f'Wrong bytes in {f.name}')
with ThreadPoolExecutor(5) as pool:
    list(pool.map(fetch,csv.DictReader(open('sample.tsv'),delimiter='\t')))
