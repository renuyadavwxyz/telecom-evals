"""Preserve the original stereo frames for two discrepancies and a late receipt."""
from pathlib import Path
import sys,wave
from faster_whisper import WhisperModel
import numpy as np
root=Path(sys.argv[1])
Path('clips').mkdir(exist_ok=True)
for n,start,end in [(18,341,364),(45,409,427),(50,269,286)]:
    with wave.open(str(root/f"{n}.wav")) as f:
        f.setpos(start*8000)
        data=f.readframes((end-start)*8000)
    with wave.open(f'clips/{n}.wav','wb') as dest:
        dest.setparams((2,2,8000,0,'NONE','not compressed'))
        dest.writeframes(data)
    if n==45:
        audio=np.repeat(np.frombuffer(data,dtype='<i2').reshape(-1,2)[:,1].astype('float32')/32768,2)
        model=WhisperModel(str(root/'model'),device='cpu',compute_type='int8',cpu_threads=3)
        segments,_=model.transcribe(audio,language='en',beam_size=5,temperature=0,vad_filter=False)
        print(''.join(s.text for s in segments))
