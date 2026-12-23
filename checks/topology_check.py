"""Triangle use per material and level.   python -I topology_check.py model_LOD0.glb [LOD1 ...] [--json out.json]

wasted   : triangles that could go without moving the surface. Vertices are welded by position, then a vertex counts
           as removable when it lies inside a flat patch, or on a straight run of a crease or border, within `--tol`
           (a share of the model's size). Each removable vertex frees two triangles inside, one on a border.
slivers  : triangles whose smallest angle is under 4 degrees and whose longest side is over 2 % of the model.
poles    : vertices with more than 16 triangles that are not the centre of a small round cap.

Give the levels of ONE model in order. It fails (exit code 1) when
 - flat-waste is over 3 % at the first level or over 6 % at a later one (models or levels under 400 triangles: over 24 triangles)
 - a later level has a pole, or the first level more than 20 (plates full of holes)
 - a level keeps more than 55 % of the triangles of the level before it (levels under 400 triangles are free)
 - one flat material holds triangles it cannot use: over 25 % flat-waste in a material with over 60 triangles
 - a level is over the ceiling of the model's class. The class comes from --class NAME, or "class" in model.json next to the
   model or one or two folders up. Without one, a model thinner than 6 % of its width counts as a sheet."""
import json,struct,sys
from pathlib import Path
import numpy as np
def load(p):
 with open(p,'rb') as f:
  f.read(12);n,_=struct.unpack('<II',f.read(8));d=json.loads(f.read(n));f.read(8);b=f.read()
 T={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}
 def arr(i):
  a=d['accessors'][i];v=d['bufferViews'][a['bufferView']];k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];t=np.dtype(T[a['componentType']]);o=v.get('byteOffset',0)+a.get('byteOffset',0);s=v.get('byteStride',0)
  if s and s!=t.itemsize*k:return np.stack([np.frombuffer(b,t,k,o+j*s) for j in range(a['count'])])
  return np.frombuffer(b,t,a['count']*k,o).reshape(-1,k)
 V=[];F=[];M=[];names=[];o=0;W={}
 def walk(i,m):
  q=d['nodes'][i];l=np.eye(4)
  if 'matrix' in q:l=np.array(q['matrix'],float).reshape(4,4).T
  else:
   if 'rotation' in q:
    x,y,z,w=q['rotation'];l[:3,:3]=[[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]
   l[:3,:3]=l[:3,:3]*q.get('scale',[1,1,1]);l[:3,3]=q.get('translation',[0,0,0])
  W[i]=m@l
  for c in q.get('children',[]):walk(c,W[i])
 for r in d['scenes'][d.get('scene',0)]['nodes']:walk(r,np.eye(4))
 for i,m in W.items():
  if 'mesh' not in d['nodes'][i]:continue
  for p_ in d['meshes'][d['nodes'][i]['mesh']]['primitives']:
   v=arr(p_['attributes']['POSITION']).astype(float)@m[:3,:3].T+m[:3,3];f=(arr(p_['indices']).astype(int) if 'indices' in p_ else np.arange(len(v))).reshape(-1,3)+o;nm=d['materials'][p_['material']]['name'].split('_LOD')[0] if 'material' in p_ else '-'
   if nm not in names:names.append(nm)
   V.append(v);F.append(f);M.append(np.full(len(f),names.index(nm)));o+=len(v)
 return np.vstack(V),np.vstack(F),np.concatenate(M),names
def study(p,tol):
 V,F,M,names=load(p);size=np.ptp(V,0).max();key=np.round(V/(size*2e-6)).astype(np.int64);_,first,inv=np.unique(key,axis=0,return_index=True,return_inverse=True);P=V[first];F=inv.reshape(-1)[F];ok=(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,2]!=F[:,0]);F,M=F[ok],M[ok]
 a,b,c=P[F[:,0]],P[F[:,1]],P[F[:,2]];N=np.cross(b-a,c-a);A=np.linalg.norm(N,axis=1);N=N/np.maximum(A,1e-30)[:,None];e=np.stack([np.linalg.norm(c-b,axis=1),np.linalg.norm(a-c,axis=1),np.linalg.norm(b-a,axis=1)],1);L=e.max(1);S=e.min(1);ang=np.degrees(np.arcsin(np.clip(A/np.maximum(np.sort(e,1)[:,1]*L,1e-30),0,1)));sl=(ang<4)&(L>.02*size)
 at=[[] for _ in P]
 for i,f in enumerate(F.tolist()):
  for v in f:at[v].append(i)
 t=tol*size;free=np.zeros(len(P));kind=np.zeros(len(P),int);deg=np.array([len(q) for q in at])
 for v,q in enumerate(at):
  if len(q)<2:continue
  g=[]
  for i in q:
   for k in g:
    if N[i]@N[k[0]]>.99995 and M[i]==M[k[0]]:k.append(i);break
   else:g.append([i])
  if len(g)>2:continue
  # neighbours that lie on a border of a group (one side only) or between two groups
  use={}
  for j,k in enumerate(g):
   for i in k:
    for u in F[i]:
     if u!=v:use.setdefault(int(u),[]).append(j)
  rim=[u for u,w in use.items() if len(w)==1 or len(set(w))>1]
  if len(g)==1 and not rim:kind[v]=1;free[v]=2;continue
  if len(rim)==2:
   p0,p1=P[rim[0]],P[rim[1]];d=p1-p0;l=np.linalg.norm(d)
   if l>0 and np.linalg.norm(np.cross(P[v]-p0,d))/l<t and 0<(P[v]-p0)@d<l*l:kind[v]=2;free[v]=2 if len(g)==2 else 1
 # neighbouring removable vertices cannot always go together, but on flat patches they can: count all, share per triangle
 owner=np.zeros(len(names));n=np.bincount(M,minlength=len(names))
 for v in np.flatnonzero(free):
  for i in at[v]:owner[M[i]]+=free[v]/len(at[v])
 pole=0
 for v in np.flatnonzero(deg>16):
  r=max(L[i] for i in at[v]);pole+=r>.05*size
 rows={k:dict(tris=int(n[i]),wasted=int(min(n[i],owner[i])),slivers=int(sl[M==i].sum())) for i,k in enumerate(names)}
 return dict(file=str(p),tris=int(len(F)),wasted=int(min(len(F),free.sum())),slivers=int(sl.sum()),poles=int(pole),parts=rows)
BUDGET=dict(sheet=(500,160,50,12),simple=(1500,800,350,120),furniture=(8000,4000,1600,500),device=(12000,5000,2200,700),complex=(35000,15000,6000,2000))
def config(path):
 for d in list(Path(path).resolve().parents)[:3]:
  if (d/'model.json').is_file():
   try:return json.loads((d/'model.json').read_text(encoding='utf8'))
   except ValueError:return {}
 return {}
def klass(path,given=None):
 "(class, why) from the command, model.json or the shape itself."
 c=config(path);k=given or c.get('class')
 if k:
  if k not in BUDGET:return None,f'unknown class {k}: '+', '.join(BUDGET)
  if k=='complex' and not given and not str(c.get('budget_why','')).strip():return k,'class complex needs budget_why in model.json'
  return k,''
 s=np.sort(np.ptp(load(path)[0],0));return ('sheet' if s[0]<.06*s[1] else None),''
def over(k,i,t):return f'{t} triangles, {BUDGET[k][min(i,3)]} is the ceiling for a {k} at this level' if k and t>BUDGET[k][min(i,3)] else ''
def test():
 for k,i,t,bad in(('sheet',0,7000,1),('sheet',0,777,1),('sheet',0,376,0),('sheet',3,28,1),('simple',0,1103,0),('device',0,29529,1),('device',0,5536,0),('furniture',0,40088,1),(None,0,9999,0)):assert bool(over(k,i,t))==bool(bad),(k,i,t)
 print('class ceilings: 4 good counts pass, 5 heavy ones fail')
if __name__=='__main__':
 A=sys.argv[1:];out=None;tol=2e-5;given=None
 if A==['--test']:test();sys.exit()
 if '--class' in A:i=A.index('--class');given=A[i+1];del A[i:i+2]
 if '--json' in A:i=A.index('--json');out=A[i+1];del A[i:i+2]
 if '--tol' in A:i=A.index('--tol');tol=float(A[i+1]);del A[i:i+2]
 R=[]
 for p in A:
  q=study(p,tol);R.append(q);print(f"{p.replace(chr(92),'/').split('/')[-1]:28} {q['tris']:7} triangles  {q['wasted']:6} flat-waste ({100*q['wasted']/q['tris']:.0f}%)  {q['slivers']:6} slivers ({100*q['slivers']/q['tris']:.0f}%)  {q['poles']:3} poles")
  for k,w in sorted(q['parts'].items(),key=lambda k:-k[1]['tris'])[:6]:print(f"    {k:14}{w['tris']:7}{w['wasted']:7}{w['slivers']:7}")
 bad=[];k0,why=klass(A[0],given)
 if why:bad.append(why)
 print('class',k0 or 'not given, ceiling not checked')
 for i,q in enumerate(R):
  n=Path(q['file']).name;t=q['tris'];w=q['wasted'];heavy=over(k0,i,t)
  if heavy:bad.append(n+': '+heavy)
  if w>(max(24,.03*t) if i<1 else max(24,.06*t)):bad.append(f"{n}: {w} of {t} triangles do nothing on flat faces or straight edges ({100*w/t:.0f}%, {3 if i<1 else 6}% allowed)")
  if q['poles']>(20 if i<1 else 0):bad.append(f"{n}: {q['poles']} corners with more than 16 triangles")
  if i and t>400 and t>.55*R[i-1]['tris']:bad.append(f"{n}: keeps {100*t/R[i-1]['tris']:.0f}% of the level before, 55% allowed")
  for k,v in q['parts'].items():
   if v['tris']>60 and v['wasted']>.25*v['tris'] and v['wasted']>24:bad.append(f"{n}: material {k} wastes {v['wasted']} of its {v['tris']} triangles")
 for b in bad:print('TOPOLOGY',b)
 print('topology',('FAILED' if bad else 'ok'))
 if out:json.dump(R,open(out,'w'),indent=1)
 sys.exit(bool(bad))
