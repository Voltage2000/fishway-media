import os, sys, subprocess, numpy as np
sys.argv=['x']; sys.path.insert(0,'reels/feels_ep02')
import ep02_v3 as V3
sys.path.insert(0,'reels/feels'); import feels as F1
D='/tmp/e2/v31'; os.makedirs(D, exist_ok=True)
seq=[f'/tmp/e2/v3frames/f{k:04d}.png' for k in range(858)]+[f'/tmp/e2/dronefr/f{k:04d}.png' for k in range(150)]+[f'/tmp/e2/v3frames/f{k:04d}.png' for k in range(858,1110)]
for i,p in enumerate(seq):
    dst=f'{D}/f{i:04d}.png'
    if os.path.lexists(dst): os.remove(dst)
    os.symlink(p,dst)
sr=F1.SR
a=V3.sound(int(37*sr),sr); cut=int(28.6*sr); n=int(5*sr)
ins=(F1.river(n,951,0.3)*0.05+F1.wind(n,952,0.35)*0.06+F1.crickets(n,953,0.4)*0.03)[:n].astype(np.float32)
ins+=F1.pad([F1.hz(m) for m in (62,66,69)],5.0,0.012)[:n] if len(F1.pad([F1.hz(62)],5.0,0.01))>=n else 0
fade=np.minimum(1,np.minimum(np.arange(n)/(0.4*sr),(n-np.arange(n))/(0.6*sr))).astype(np.float32)
x=a[cut-int(0.5*sr):cut].copy()
out=np.concatenate([a[:cut],ins*fade,a[cut:]])
F1.write_wav('/tmp/e2/_a31.wav',out)
subprocess.run(['ffmpeg','-y','-loglevel','error','-framerate','30','-i',f'{D}/f%04d.png','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','/tmp/e2/_v31.mp4'],check=True)
F1.loud_mux('/tmp/e2/_v31.mp4','/tmp/e2/_a31.wav','library/reels/feels_ep02/FISHWAY_WHAT_FISHING_FEELS_LIKE_EP02_V3_1.mp4',-16)
print('ok')
