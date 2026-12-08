import sys, time
import empty_spot as E
from PIL import Image
Ts=[float(x) for x in sys.argv[1:]]
ims=[]
for T in Ts:
    t0=time.time(); ims.append(E.frame(T).convert('RGB').resize((540,960))); print(T, round(time.time()-t0,1), flush=True)
s=Image.new('RGB',(540*len(ims),960))
for i,im in enumerate(ims): s.paste(im,(540*i,0))
s.save('/tmp/e2/es_stills.png')
