"""Archive word timings from both decoding passes for audit, without bundling full calls."""
import gzip,json,sys
from pathlib import Path
root=Path(sys.argv[1])
out=[]
for case in range(1,37):
    n=f'{case:02}'
    a=json.loads((root/(n+'.asr')).read_text())
    a['short_agent']=json.loads((root/(n+'1.check')).read_text())
    a['short_caller']=json.loads((root/(n+'0.check')).read_text())
    out.append(a)
Path('asr.gz').write_bytes(gzip.compress(json.dumps(out,sort_keys=True).encode(),mtime=0))
