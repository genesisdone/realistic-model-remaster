"""blender -b --python clay.py -- [levels] : builds, counts triangles, plain grey pictures."""
import bpy,sys,time,json
from pathlib import Path
D=Path('.').resolve();(D/'art').mkdir(exist_ok=True)
K=Path(__file__).resolve().parent if '__file__' in globals() else Path(sys.argv[sys.argv.index('--python')+1]).resolve().parent
for f in('kit','shape'):exec(compile(((K if f!='shape' else D)/f'{f}.py').read_text(encoding='utf8'),f+'.py','exec'))
from collections import Counter
arg=sys.argv[sys.argv.index('--')+1:]
for l in [int(a) for a in arg if a.isdigit()] or [0,1,2,3]:
 t=time.time();start(l);model();n=Counter()
 for q,k in zip(F,S):n[k.split('/')[0].rstrip('0123456789').rstrip('LR')]+=len(q)-2
 print('LOD',l,sum(n.values()),'triangles',len(V),'corners',round(time.time()-t,1),'s',n.most_common(40 if l<1 else 9));v=np.array(V);print('  box',v.min(0).round(1),v.max(0).round(1),flush=True)
 if not l:TABLE=pack()
 elif 'TABLE' not in globals():TABLE=json.loads((D/'art/islands.json').read_text())
 if l:
  lost=sorted({k for k in S if k not in TABLE and not any(q.split('/')[0]==k.split('/')[0] and v['kind']==isl[k]['kind'] for q,v in TABLE.items())});print('  BORROWED PLACE',lost[:30]) if lost else None # a far face named as nothing the near level has wears another part's paint
  import re
  def cuts_(Q):
   o={}
   for k in Q:m=re.match(r'(.*?)((?:\.\d+\.\d+)?)$',k);o.setdefault(m[1],set()).add(m[2])
   return o
  near=cuts_(TABLE);odd=sorted(k for k,v in cuts_(set(S)).items() if k in near and not v<=near[k] or k in near and len(near[k])>1 and len(v)==1);print('  OTHER CUTS',odd[:30]) if odd else None # a far strip cut in other places than the near one wears the paint of the wrong side: give both the same corners
 f=D/'art/pieces.json';have=json.loads(f.read_text()) if f.exists() else {};have[str(l)]=sorted({q[0] for q in parts});f.write_text(json.dumps(have)) # checks/pieces_check.py names what a farther level leaves out
 me=bpy.data.meshes.new(f'C{l}');me.from_pydata((v/1000).tolist(),[],F);me.update();np.savez(D/f'art/clay{l}.npz',v=v,n=np.array([len(q) for q in F]),i=np.concatenate(F))
