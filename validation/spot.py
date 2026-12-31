"""Decode short, isolated agent windows in ambiguous cases. Do not supply transcript prompts."""
import sys,numpy as np
from pathlib import Path
from faster_whisper import WhisperModel
root=Path(sys.argv[1])
model=WhisperModel(str(root/'model'),device='cpu',compute_type='int8',cpu_threads=3)
for n,start,end in [(16,184,191),(26,450,461),(15,60,70),(32,65,81),(7,73,91),(19,378,384)]:
    data=np.fromfile(root/f'{n:02}.wav',offset=44,dtype='<i2').reshape(-1,2)
    audio=np.repeat(data[start*8000:end*8000,1].astype('float32')/32768,2)
    segments,_=model.transcribe(audio,language='en',beam_size=5,temperature=0,vad_filter=False)
    print(n,start,end,''.join(s.text for s in segments),flush=True)
