import math
from PIL import Image, ImageDraw
import brody_dance as BD, cal_rig as CR
tiles=[]
for t in [0, 1.5, 3.4]:
    tiles.append(CR.cal(t)[0])
tiles.append(CR.cal(3.4, mood=CR.Mood("flat",0.5,-1))[0])
tiles.append(CR.cal(3.4, mood=CR.Mood("flat",1.0,-1), shake=2)[0])
tiles.append(CR.cal(3.4, look=-3, mood=CR.Mood("flat",0,1))[0])
for ph in (0,0.25,0.5,0.75): tiles.append(CR.cal(2.0, walk=ph)[0])
for f in range(0, 100, 7): tiles.append(BD.dance_frame(f/60)[0])
W=sum(t.width for t in tiles)
s=Image.new('RGBA',(W, max(t.height for t in tiles)),(60,70,80,255)); x=0
for t in tiles: s.alpha_composite(t,(x,s.height-t.height)); x+=t.width
s.save('/tmp/e2/rig2_full.png')
w=s.width//2
a=s.crop((0,0,w,s.height)); b=s.crop((w,0,s.width,s.height))
a.resize((a.width*2,a.height*2),Image.NEAREST).save('/tmp/e2/rig2a.png'); b.resize((b.width*2,b.height*2),Image.NEAREST).save('/tmp/e2/rig2b.png')
print(s.size)
