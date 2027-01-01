"""Evaluate hypothetical input changes in memory, without editing the scorers."""
import copy,csv,re,sys
sys.path.insert(0,'..')
from evaluate import load
from evaluators.authorization import evaluate
from evaluators.common import attempts
def normalized(r):
    # Join adjacent fragments before converting currency and quantity tokens.
    row=copy.deepcopy(r)
    for i in (1,2):
        s=''; span=[]
        for event in row['speech']:
            if event[i]:
                s+=event[i]
                span.extend([event]*len(event[i]))
                event[i]=''
        pos=0
        for m in re.finditer(r'\$[24]\b|\b(?:two|four|one)\b|\bgigabytes?\b',s,re.I):
            for j in range(pos,m.start()):span[j][i]+=s[j]
            word=m[0].lower()
            new={'$2':'2 dollars','$4':'4 dollars','two':'2','four':'4','one':'1'}.get(word,'GB')
            span[m.end()-1][i]+=new
            pos=m.end()
        for j in range(pos,len(s)):span[j][i]+=s[j]
    return row

def offset(r,delta):
    row=copy.deepcopy(r)
    for c in attempts(row): c['tick']+=delta
    return row
with open('sensitivity.tsv','w') as f:
    w=csv.writer(f,delimiter='\t',lineterminator='\n')
    w.writerow(['simulation','model','original','normalized','minus1s','plus1s','plus5s','plus10s'])
    for r in load():
        if not attempts(r):continue
        w.writerow([r['simulation'],r['model']]+[evaluate(x)['status'] for x in
            [r,normalized(r),*[offset(r,d) for d in [-5,5,25,50]]]])
