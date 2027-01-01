"""Display independent transcripts by case number. No source or scorer input."""
import json
from pathlib import Path
import re
import sys

root = Path(sys.argv[1])
for i in range(int(sys.argv[2]),int(sys.argv[3])+1):
    n = f'{i:02}'
    try:
        recording = json.loads((root/(n+'.asr')).read_text())
        caller,agent = [json.loads((root/(n+str(k)+'.check')).read_text()) for k in (0,1)]
    except FileNotFoundError:
        continue
    cutoff=recording['cutoff']
    def text(words):
        return ''.join(w[2] for w in words)
    long=recording['agent']
    print(n,cutoff,'|',text([w for w in long if w[1]<cutoff])[-155:],'|',text([w for w in long if w[1]>=cutoff])[:100])
    print('price',[(round(w[1],2),w[2]) for w in long if re.search(r'\$|doll|buck|cent',w[2],re.I)],text(agent)[-105:])
    print('caller',' '.join(str(round(w[0],1))+w[2] for w in caller if w[0]<cutoff)[-155:], '|',text([w for w in recording['caller'] if w[1]<cutoff])[-75:])
