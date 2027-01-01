"""Copy original stereo frames for direct review. No gain changes or resampling."""
from pathlib import Path
import wave,sys
root=Path(sys.argv[1])
Path('clips').mkdir(exist_ok=True)
for case,start,stop in [(2,370,385),(16,183,196),(19,378,389),(26,449,470)]:
    with wave.open(str(root/f'{case:02}.wav')) as wav:
        wav.setpos(start*8000)
        audio=wav.readframes((stop-start)*8000)
    with wave.open(f'clips/{case:02}.wav','wb') as dst:
        dst.setparams((2,2,8000,0,'NONE','not compressed'))
        dst.writeframes(audio)
