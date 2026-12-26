"""blender -b --python clay.py -- [levels] : builds, counts triangles, plain grey pictures."""
import bpy,sys,os,time,json
from pathlib import Path
D=Path('.').resolve();(D/'art').mkdir(exist_ok=True)
K=Path(__file__).resolve().parent if '__file__' in globals() else Path(sys.argv[sys.argv.index('--python')+1]).resolve().parent
for f in('kit','spots','shape'):exec(compile(((K if f!='shape' else D)/f'{f}.py').read_text(encoding='utf8'),f+'.py','exec'))
from collections import Counter
arg=sys.argv[sys.argv.index('--')+1:]
for l in [int(a) for a in arg if a.isdigit()] or [0,1,2,3]:
 t=time.time();start(l);model();n=Counter()
 for q,k in zip(F,S):n[k.split('/')[0].rstrip('0123456789').rstrip('LR')]+=len(q)-2
 print('LOD',l,sum(n.values()),'triangles',len(V),'corners',round(time.time()-t,1),'s',n.most_common(int(os.environ.get('TOP',40 if l<1 else 9))));v=np.array(V);print('  box',v.min(0).round(1),v.max(0).round(1),flush=True)
 if not l:TABLE=pack()
 elif 'TABLE' not in globals():TABLE=json.loads((D/'art/islands.json').read_text())
 if l:
  lost=sorted({k for k in S if k not in TABLE and not any(q.split('/')[0]==k.split('/')[0] and v['kind']==isl[k]['kind'] for q,v in TABLE.items())});print('  BORROWED PLACE',lost[:30]) if lost else None # a far face named as nothing the near level has wears another part's paint
  off=sorted({k for k in S if k in TABLE for a,b in [(isl[k],TABLE[k])] if (a['grain']=='round')!=(b['grain']=='round') or any(abs(a[q]-b[q])>6 and max(a[q],b[q])>1.5*min(a[q],b[q]) for q in 'wh')});print('  WRONG SIZE',off[:30]) if off else None # a far face much larger or smaller than the near one of that name wears its picture stretched
  import re
  def cuts_(Q):
   o={}
   for k in Q:m=re.match(r'(.*?)((?:\.\d+\.\d+)?)$',k);o.setdefault(m[1],set()).add(m[2])
   return o
  near=cuts_(TABLE);odd=sorted(k for k,v in cuts_(set(S)).items() if k in near and not v<=near[k] or k in near and len(near[k])>1 and len(v)==1);print('  OTHER CUTS',odd[:30]) if odd else None # a far strip cut in other places than the near one wears the paint of the wrong side: give both the same corners
 if not l:NEAR=spots_of(places(TABLE))
 elif 'NEAR' in globals():
  alike=lambda k:''.join('#' if c.isdigit() else c for c in k) # copies of one part are named once
  bad=misplaced(NEAR,spots_of(places(TABLE)),max(10,4*TOL[l]));print('  WRONG PAINT',[f'{k} {r} mm' for i,(_,k,r) in enumerate(bad) if alike(k) not in {alike(q[1]) for q in bad[:i]}][:16]) if bad else None # these far faces show paint that belongs elsewhere on the part
 f=D/'art/pieces.json';have=json.loads(f.read_text()) if f.exists() else {};have[str(l)]=sorted({q[0] for q in parts});f.write_text(json.dumps(have)) # checks/pieces_check.py names what a farther level leaves out
 import numpy as _np_ # how wide every piece is, measured along its own axes: pieces_check names what became a thread far away
 def _piece_width(b,e):q=_np_.array(V[b:e]);q=q-q.mean(0);return float(sorted(_np_.ptp(q@_np_.linalg.svd(q,full_matrices=False)[2].T,axis=0))[1]) if len(q)>3 else 0.
 _piece_widths={};[_piece_widths.__setitem__(q[0],max(_piece_widths.get(q[0],0.),_piece_width(q[1],q[2]))) for q in parts];f=D/'art/widths.json';have=json.loads(f.read_text()) if f.exists() else {};have[str(l)]={k:round(x,2) for k,x in _piece_widths.items()};f.write_text(json.dumps(have))
 if not l: # the true name of every triangle: pieces that share a place on the sheet cannot be told apart in the finished file, checks/match_check.py needs them apart
  own=np.empty(len(V),object)
  for nm,b,e in parts:own[b:e]=nm
  np.savez(D/'art/names0.npz',T=np.array([[v[q[0]],v[q[m]],v[q[m+1]]] for q in F for m in range(1,len(q)-1)]),N=np.array([str(own[q[0]]) for q in F for m in range(1,len(q)-1)]))
 me=bpy.data.meshes.new(f'C{l}');me.from_pydata((v/1000).tolist(),[],F);me.update();np.savez(D/f'art/clay{l}.npz',v=v,n=np.array([len(q) for q in F]),i=np.concatenate(F))
