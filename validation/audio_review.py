"""Separate channels. No benchmark text or verdict is passed to the recognizer."""
from pathlib import Path
import csv, hashlib, json, sys, wave, time
import numpy as np
from faster_whisper import WhisperModel
from concurrent.futures import ThreadPoolExecutor

root=Path(sys.argv[1])
model=WhisperModel(str(root/'model'),device='cpu',compute_type='int8',cpu_threads=3,num_workers=3)
def run(row):
    n=row['case']; end=int(row['tick'])*.2
    f=root/(n+'.wav')
    dest=root/(n+'.asr')
    if dest.exists():return
    required=44+(int(row['tick'])+60)*6400
    if not f.exists() or f.stat().st_size<required:return
    with wave.open(str(f)) as wav:
        assert (wav.getframerate(),wav.getnchannels(),wav.getsampwidth())==(8000,2,2)
        data=np.frombuffer(wav.readframes((int(row['tick'])+60)*1600),dtype='<i2').reshape(-1,2)
    output={'case':n,'cutoff':round(end,2),'sha256':hashlib.sha256(f.read_bytes()).hexdigest()}
    for channel,speaker in [(1,'agent'),(0,'caller')]:
        start=0 if channel==1 else max(0,round(end-40,2))
        signal=data[round(start*8000):,channel].astype('float32')/32768
        signal=np.repeat(signal,2)
        segments,_=model.transcribe(signal,language='en',beam_size=2,word_timestamps=True,
          condition_on_previous_text=False,vad_filter=True,
          vad_parameters=dict(min_silence_duration_ms=550,speech_pad_ms=200))
        output[speaker]=[[round(w.start+start,2),round(w.end+start,2),w.word] for s in segments for w in s.words]
    dest.write_text(json.dumps(output))
    print(n,flush=True)

rows=list(csv.DictReader(open('sample.tsv'),delimiter='\t'))
with ThreadPoolExecutor(3) as pool:
    for _ in range(120):
        list(pool.map(run,rows))
        if all((root/(r['case']+'.asr')).exists() for r in rows):break
        time.sleep(3)
