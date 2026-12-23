"""python unpainted_check.py MODEL_FOLDER... : fails when a detail level shows texture that was never painted.
Points spread over every triangle of every level are looked up in the mask of painted texels (art/SHEET_on.npy). Outside the
mask the finished color must continue the nearest painted color; a filler that differs counts as unpainted. --test runs the control."""
import json,struct,sys
from pathlib import Path
import cv2 as cv,numpy as np
LIMIT=.004 # share of a level's surface
FAR=22 # color steps from the nearest painted point
def meshes(p):
 b=Path(p).read_bytes();n=struct.unpack('<I',b[12:16])[0];j=json.loads(b[20:20+n]);d=b[28+n:]
 def acc(i):
  a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];t={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']];w={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];o=v.get('byteOffset',0)+a.get('byteOffset',0)
  return np.frombuffer(d,t,a['count']*w,o).reshape(-1,w)
 for m in j['meshes']:
  for q in m['primitives']:
   if 'TEXCOORD_0' in q['attributes']:yield j['materials'][q['material']]['name'] if 'material' in q else '',acc(q['attributes']['POSITION']).astype(float),acc(q['attributes']['TEXCOORD_0']).astype(float),acc(q['indices']).reshape(-1,3).astype(int)
S=np.array([(a,b,9-a-b) for a in range(10) for b in range(10-a)],float);S=(S+.5)/(S+.5).sum(1,keepdims=True)
def share(P,U,T,on):
 "Bare surface and whole surface, plus the middle of the worst triangle."
 A=np.linalg.norm(np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]),axis=1)/2;u=np.einsum('sk,tkc->tsc',S,U[T]);n=on.shape[0];x=np.floor(u[...,0]*n).astype(int)%n;y=np.floor(u[...,1]*n).astype(int)%n;bad=(~on[y,x]).mean(1);w=(bad*A).argmax()
 return (bad*A).sum(),A.sum(),P[T[w]].mean(0)
def grow(on):
 o=on.copy()
 for a in(0,1):
  for s in(1,-1):o|=np.roll(on,s,a)
 return o
def carried(on,c):
 "Points that are painted, or that go on in the color of the nearest painted ones (judged on slightly blurred color)."
 _,l=cv.distanceTransformWithLabels(np.uint8(~on),cv.DIST_L2,5,labelType=cv.DIST_LABEL_PIXEL);w=np.zeros(l.max()+1,'i8');w[l[on]]=np.flatnonzero(on);near=c.reshape(-1,3)[w[l]].astype('f');return on|(np.abs(near-c).max(2)<=FAR)
def check(f):
 f=Path(f);out=[];M={}
 for p in (f/'art').glob('*_on.npy'):
  k=p.name[:-7];on=np.load(p)>.5;t=f/f'maps/{k}_BaseColor.png'
  if on.any() and t.is_file():c=cv.imread(str(t))[:,:,:3];M[k]=grow(carried(on,c if c.shape[:2]==on.shape else cv.resize(c,on.shape[::-1])))
 if not M:return ['no art/*_on.npy']
 for g in sorted((f/'game').glob('*_LOD[0-9].glb')):
  bare=whole=0;at={}
  for m,P,U,T in meshes(g):
   k=next((k for k in sorted(M,key=len,reverse=True) if m.split('.')[0]==k or m.startswith(k) or m.endswith(k)),None)
   if k is None:out.append(f'{g.stem}: material {m} has no mask');continue
   b,w,c=share(P,U,T,M[k]);bare+=b;whole+=w;at[k]=(b,c)
  if whole and bare/whole>LIMIT:k=max(at,key=lambda q:at[q][0]);out.append(f'{g.stem}: {bare/whole:.1%} of the surface shows unpainted texture, worst on {k} near '+' '.join(f'{v:.3f}' for v in at[k][1]))
 return out
if __name__=='__main__':
 if '--test' in sys.argv:
  on=np.zeros((64,64),bool);on[:32]=1;P=np.array([(0,0,0),(1,0,0),(1,1,0),(0,1,0)],float);T=np.array([(0,1,2),(0,2,3)]);g=share(P,np.array([(0,0),(1,0),(1,.45),(0,.45)]),T,on);b=share(P,np.array([(0,0),(1,0),(1,.6),(0,.6)]),T,on);assert g[0]/g[1]<LIMIT<b[0]/b[1];c=np.full((64,64,3),180,'u1');assert carried(on,c).all();c[32:]=70;assert not carried(on,c)[33:].any();print('good layout and carried paint pass, a layout that runs onto filler fails');sys.exit()
 n=0
 for f in sys.argv[1:]:
  o=check(f);n+=bool(o);print(('FAIL ' if o else 'ok   ')+'/'.join(Path(f).parts[-2:]));[print('      '+q) for q in o]
 sys.exit(bool(n))
