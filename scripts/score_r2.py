"""Original procedural 22-second score; no samples or third-party music."""
from pathlib import Path
import subprocess, wave
import numpy as np
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'assets';sr=48000;t=np.arange(sr*22)/sr;audio=np.zeros_like(t)
for i in range(44):
    u=t-i*.5;mask=(u>=0)&(u<.48);v=u[mask];freq=[110,130.81,164.81,146.83][(i//8)%4]
    audio[mask]+=.10*np.sin(2*np.pi*freq*v)*np.exp(-7*v)*np.minimum(v/.012,1)
    audio[mask]+=.035*np.sin(2*np.pi*freq*2*v)*np.exp(-11*v)*np.minimum(v/.015,1)
for i,root in enumerate([110,130.81,164.81,146.83,110]):
    u=t-i*4.5;mask=(u>=0)&(u<4.5);v=u[mask];env=np.minimum(v/.5,1)*np.minimum((4.5-v)/.7,1)
    audio[mask]+=.045*env*(np.sin(2*np.pi*root*2*v)+.45*np.sin(2*np.pi*root*3*v))
audio*=np.minimum(t/.35,1)*np.minimum((22-t)/1.25,1)
path=OUT/'R2_original_score.wav'
with wave.open(str(path),'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes(np.int16(np.clip(audio,-1,1)*32767).tobytes())
for label in ['LinkedIn','Vertical']:
    subprocess.run(['ffmpeg','-y','-v','error','-i',str(OUT/f'R2_{label}_Silent.mp4'),'-i',str(path),'-c:v','copy','-c:a','aac','-b:a','192k','-t','22','-movflags','+faststart',str(OUT/f'R2_{label}_Music.mp4')],check=True)
