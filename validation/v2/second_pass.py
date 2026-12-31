"""A short independent crop without VAD, using the same model as the original review."""
from pathlib import Path
import sys, csv, json, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from faster_whisper import WhisperModel

root = Path(sys.argv[1])
model = WhisperModel(str(root/'model'),device='cpu',compute_type='int8',cpu_threads=2,num_workers=2)

def review(row):
    n=row['case']
    f=root/(n+'.wav')
    tick=int(row['tick'])
    if not f.exists() or f.stat().st_size<44+(tick+60)*6400:
        return
    data=np.fromfile(f,offset=44,dtype='<i2').reshape(-1,2)
    for channel in (1,0):
        dest=root/(n+str(channel)+'.check')
        if dest.exists():
            continue
        start=max(0,tick/5-(22 if channel else 16))
        signal=data[round(start*8000):(tick+5)*1600,channel].astype('float32')/32768
        segments,_=model.transcribe(np.repeat(signal,2),language='en',beam_size=4,
             word_timestamps=True,condition_on_previous_text=False,temperature=0,vad_filter=False)
        words=[[round(w.start+start,2),round(w.end+start,2),w.word] for s in segments for w in s.words]
        dest.write_text(json.dumps(words))

rows=list(csv.DictReader(open('sample.tsv'),delimiter='\t'))
with ThreadPoolExecutor(2) as pool:
    for _ in range(120):
        list(pool.map(review,rows))
        if all((root/(r["case"]+"0.check")).exists() for r in rows):
            break
        time.sleep(3)
