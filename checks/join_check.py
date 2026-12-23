"""python join_check.py MODEL_FOLDER... : fails when the texture visibly jumps where two pieces of it meet on an open, smooth surface.
Around a corner, on a worn edge and between two materials a jump is natural, so only joins inside one material with at least 4 mm of
smooth surface on both sides count. Along each the finished color just inside both sides is compared. Where the pattern carries on the
two rows are alike; where a piece was placed with a wrong width, start or direction, spots and streaks end on a line.
A real edge in the print, such as the border of a painted label, goes into "joined" in fit.json: {"at": [x, y, z], "within", "why"}. --test runs the control."""
import json,sys
from collections import defaultdict
from pathlib import Path
import cv2 as cv,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from unpainted_check import meshes
SMOOTH=25 # degrees between the two faces
WIDE=.004 # m of open surface on both sides
STEP=10.  # color steps (of 255) between the two sides, beyond what the pattern changes by itself on that little way
SHARE=.1  # length of one bad join against the size of the model
def joins(P,U,T):
 "[(corners a b in 3D, uv of them on one side, inward uv, the same on the other side)] for smooth joins."
 k,i=np.unique(np.round(P*1e5).astype(np.int64),axis=0,return_inverse=True);i=i.ravel();N=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]);N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-20);E={}
 for t,q in enumerate(T):
  for a in range(3):
   x,y,z=q[a],q[(a+1)%3],q[(a+2)%3];E.setdefault((min(i[x],i[y]),max(i[x],i[y])),[]).append((t,x,y,z) if i[x]<i[y] else (t,y,x,z))
 for L in E.values():
  if len(L)!=2:continue
  (s,a,b,c),(t,d,e,f)=L
  l=P[b]-P[a];l=l/max(np.linalg.norm(l),1e-12);tall=[np.linalg.norm(v-l*(v@l)) for v in(P[c]-P[a],P[f]-P[d])]
  if min(tall)>=WIDE and N[s]@N[t]>np.cos(np.radians(SMOOTH)) and max(abs(U[a]-U[d]).max(),abs(U[b]-U[e]).max())>1e-4:yield P[a],P[b],(U[a],U[b],U[c]),(U[d],U[e],U[f]),(P[a],P[b],P[c]),(P[d],P[e],P[f])
def row(img,q,p,t,deep):
 "Colors along one side of the join, `deep` metres inside it."
 a,b,c=p;d=b-a;l=np.linalg.norm(d);h=c-a-d*((c-a)@d)/l**2;m=np.linalg.norm(h);k=(c-a)@d/l**2;f=min(deep/m,.9) # inward is square to the join
 uv=q[0]+(q[1]-q[0])*t[:,None]+f*(q[2]-q[0]-(q[1]-q[0])*k);n=img.shape[0];return cv.remap(img,np.float32(uv[:,0]%1*n-.5),np.float32(uv[:,1]%1*n-.5),cv.INTER_LINEAR,borderMode=cv.BORDER_WRAP).reshape(-1,3)
def place(table,uv,mat):
 "Name and kind of the texture piece a point lies in."
 for k,v in table.items():
  if v.get('mat')!=mat and any(q.get('mat')==mat for q in table.values()):continue
  n=v['N'];w,h=(v['h'],v['w']) if v.get('turned') else (v['w'],v['h']);x,y=uv[0]*n,uv[1]*n
  if v['x']-2<=x<=v['x']+w*v['s']+2 and v['y']-2<=y<=v['y']+h*v['s']+2:return k,v['kind']
 return '?',None
def jump(img,q,x,r,y):
 "Difference across one join and what each side changes by itself."
 l=np.linalg.norm(x[1]-x[0]);n=max(2,int(l/.001));t=(np.arange(n)+.5)/n;d=[row(img,a,p,t,e) for a,p in((q,x),(r,y)) for e in(.0006,.0018)];return np.abs(d[0]-d[2]).mean()-.75*(np.abs(d[0]-d[1]).mean()+np.abs(d[2]-d[3]).mean())
def bad(M,maps,table,allowed=()):
 "[(mm, step, names, middle)] of the joins that jump. M: (material, points, uv, triangles) of the closest level."
 R=defaultdict(lambda:[0.,0.,[]]);size=np.linalg.norm(np.ptp(np.concatenate([m[1] for m in M]),axis=0))
 for m,P,U,T in M:
  k=next((k for k in sorted(maps,key=len,reverse=True) if m.split('.')[0]==k or m.startswith(k) or m.endswith(k)),None)
  if k is None:continue
  for a,b,q,r,x,y in joins(P,U,T):
   e=jump(maps[k],q,x,r,y)
   if e<STEP or any(np.linalg.norm((a+b)/2-g['at'])<=g['within'] for g in allowed):continue
   A,B=place(table,np.mean(q,0),k),place(table,np.mean(r,0),k)
   if A[1]!=B[1]:continue
   l=np.linalg.norm(b-a);o=R[tuple(sorted((A[0],B[0])))];o[0]+=l;o[1]+=l*e;o[2].append((a+b)/2)
 return sorted(((l*1000,s/l,k,o[len(o)//2]) for k,(l,s,o) in R.items() if l>=max(.02,SHARE*size)),key=lambda q:-q[0]*q[1])
def check(f):
 f=Path(f);n=json.loads((f/'model.json').read_text(encoding='utf8'))['name'];t=json.loads((f/'art/islands.json').read_text()) if (f/'art/islands.json').is_file() else {};g=json.loads((f/'fit.json').read_text(encoding='utf8')).get('joined',[]) if (f/'fit.json').is_file() else []
 maps={p.name[:-14]:cv.GaussianBlur(cv.imread(str(p))[:,:,:3].astype('f'),(0,0),1.2) for p in (f/'maps').glob('*_BaseColor.png')}
 return [f'texture jumps along {l:.0f} mm between {a} and {b} ({s:.0f} color steps), round ('+', '.join(f'{v:.3f}' for v in c)+')' for l,s,(a,b),c in bad(list(meshes(f/f'game/{n}_LOD0.glb')),maps,t,g)]
def test():
 g=np.random.default_rng(2);img=cv.GaussianBlur(g.uniform(0,255,(256,256,3)).astype('f'),(0,0),3);img=np.clip((img-img.mean())*5+128,0,255);img=np.hstack([img]*2)[:, :256]
 P=np.array([(0,0,0),(.05,0,0),(.05,.1,0),(0,.1,0),(.05,0,0),(.1,0,0),(.1,.1,0),(.05,.1,0)],float);T=np.array([(0,1,2),(0,2,3),(4,5,6),(4,6,7)])
 def uv(o):q=P[:,:2]*4;q=q.copy();q[4:,1]+=o;return q
 sheet=np.zeros((512,512,3),'f')+128;sheet[:256,:256]=img;sheet[:256,256:]=img # the same pattern twice, so the right half may be read from either place
 I={'a':dict(x=0,y=0,w=52,h=103,s=1,N=512,kind='k',mat='M'),'b':dict(x=52,y=0,w=460,h=512,s=1,N=512,kind='k',mat='M')};U=P[:,:2]*2
 ok=U.copy();ok[4:,0]+=.5;wrong=ok.copy();wrong[4:,1]+=.06
 assert not bad([('M',P,ok,T)],{'M':sheet},I),'a pattern that carries on';o=bad([('M',P,wrong,T)],{'M':sheet},I);assert len(o)==1 and abs(o[0][0]-100)<1,o
 J=dict(I,b=dict(I['b'],kind='other'));assert not bad([('M',P,wrong,T)],{'M':sheet},J),'two materials';assert not bad([('M',P,wrong,T)],{'M':sheet},I,[dict(at=[.05,.05,0],within=.06)]),'allowed'
 Q=P.copy();Q[5:7]=[(.05,0,-.05),(.05,.1,-.05)];assert not bad([('M',Q,wrong,T)],{'M':sheet},I),'round a corner';print('self test ok')
if __name__=='__main__':
 if sys.argv[1:]==['--test']:test();sys.exit()
 n=0
 for f in sys.argv[1:]:
  o=check(f);n+=bool(o);print(('FAIL ' if o else 'ok   ')+'/'.join(Path(f).parts[-2:]));[print('      '+q) for q in o]
 sys.exit(bool(n))
