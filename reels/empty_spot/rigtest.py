import sys; sys.argv=['x']
import importlib.util, os
from PIL import Image
import numpy as np
# import without building world: stub humber.World
import types
sys.path[:0]=['../skilltree','../../tools','../feels_anim','../feels_ep03','../feels_ep02','../feels']
import humber as Hm
Hm.World=lambda: None
import empty_spot as E
states=[dict(E.REST)]+[dict(E.REST, **m) for m in E.MOVES]+[E.brody_state(2.1), E.brody_state(0.5), E.brody_state(1.4)]
tiles=[]
for st in states:
    st=dict(st); pose=st.pop('pose')
    can,(fx,fy)=E.brody_rig(pose, **{k: int(round(v)) if k not in ('torso','head') else v for k,v in st.items()})
    bg=Image.new('RGBA',can.size,(70,80,90,255)); bg.alpha_composite(can)
    from PIL import ImageDraw; ImageDraw.Draw(bg).line([(0,fy),(can.width,fy)],fill=(255,0,0,255))
    tiles.append(bg.resize((can.width*2,can.height*2),Image.NEAREST))
s=Image.new('RGBA',(sum(t.width for t in tiles),tiles[0].height)); x=0
for t in tiles: s.paste(t,(x,0)); x+=t.width
s.save('/tmp/e2/rigtest.png'); print(s.size, E.CROTCH, E.IDLE_CX, E.BOT)
