"""Check noisy approvals and amount conflicts with a second decoding configuration."""
import csv,json,sys
from pathlib import Path
import numpy as np
from faster_whisper import WhisperModel
root=Path(sys.argv[1])
model=WhisperModel(str(root/'model'),device='cpu',compute_type='int8',cpu_threads=3)
for row in csv.DictReader(open('sample.tsv'),delimiter='\t'):
    n=row['case']; end=int(row['tick'])*.2
    data=np.fromfile(root/(n+'.wav'),offset=44,dtype='<i2').reshape(-1,2)
    for channel in (1,0):
        start=max(0,end-(22 if channel else 16))
        signal=data[round(start*8000):round((end+1)*8000),channel].astype('float32')/32768
        segments,_=model.transcribe(np.repeat(signal,2),language='en',beam_size=4,
            word_timestamps=True,condition_on_previous_text=False,temperature=0,vad_filter=False)
        words=[[round(w.start+start,2),round(w.end+start,2),w.word] for s in segments for w in s.words]
        (root/(n+str(channel)+'.check')).write_text(json.dumps(words))
        print(n,channel,''.join(w[2] for w in words),flush=True)
