"""blender -b --python clay.py -- [levels] : builds, counts triangles, plain grey pictures."""
import bpy,sys,time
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
 me=bpy.data.meshes.new(f'C{l}');me.from_pydata((v/1000).tolist(),[],F);me.update();np.savez(D/f'art/clay{l}.npz',v=v,n=np.array([len(q) for q in F]),i=np.concatenate(F))
