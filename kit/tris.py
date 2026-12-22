"""blender -b --python tris.py -- MODEL_FOLDER... : triangles per kind of part at each level, and how many sides its rounds have for their size.
Writes nothing. 'dev' is how far (mm) a straight side sits from the true round at that number of sides: under about a third of the level's tolerance the part is finer than it needs."""
import bpy,sys,os,json,numpy as np
from pathlib import Path
from collections import Counter
K=Path(sys.argv[sys.argv.index('--python')+1]).resolve().parent;src=(K/'kit.py').read_text(encoding='utf8')
for a in sys.argv[sys.argv.index('--')+1:]:
 os.chdir(a);D=Path('.').resolve();g={'__name__':'tris','__file__':str(K/'kit.py'),'bpy':bpy,'D':D,'K':K,'Path':Path,'sys':sys};R=[]
 exec(compile(src,'kit.py','exec'),g);g['D']=D;exec(compile((D/'shape.py').read_text(encoding='utf8'),'shape.py','exec'),g)
 for l in range(4):
  g['start'](l);g['model']();n=Counter();c={};box={}
  V=np.array(g['V'])
  for q,k in zip(g['F'],g['S']):
   h=k.split('/')[0];b=h.rstrip('0123456789-').rstrip('LR').rstrip('0123456789-');n[b]+=len(q)-2;c.setdefault(b,set()).add(h)
   lo,hi=box.get(h,(np.full(3,1e9),np.full(3,-1e9)));P=V[list(q)];box[h]=(np.minimum(lo,P.min(0)),np.maximum(hi,P.max(0)))
  R.append((n,{b:(len(s),max(np.linalg.norm(box[h][1]-box[h][0]) for h in s)) for b,s in c.items()}))
 T=[sum(r[0].values()) for r in R];print('TRIS',Path(a).parent.name,T)
 for b,q in R[0][0].most_common(16):print(f"TRIS   {b:16} {q:6} {100*q/T[0]:4.0f}%  x{R[0][1][b][0]:<3} each {q//R[0][1][b][0]:5}  size {R[0][1][b][1]:6.0f} mm   then",[r[0].get(b,0) for r in R[1:]])
