"""python through_check.py MODEL_FOLDER [--shape F.npz [--level N]]   can one look right through the model anywhere, at any of its levels? (--shape: grey triangles, T in metres and N piece names, one level)
python through_check.py --test
A game draws only the front of a triangle. Where an end, a back or an underside is missing, one looks into the shell and out through its far side: a slit of sky between a ring and its tube, a magazine without a floor under its follower.
Preview pictures do not show it: they draw both sides. So nobody notices until it is in the game. The hidden check takes away what nobody sees; this one makes sure that nothing was taken away that somebody does see.
How it is measured: the model is drawn from 66 sides, once with the fronts and backs of its triangles and once with the fronts only, at about the size the level has on the screen. What the first covers and the second leaves empty is a hole.
Specks of a single point, as thin joints leave them, do not count: a hole is at least two points wide, or a line of LINE points.
It finds holes that show sky. A missing face with another piece right behind it, and a whole piece turned inside out, it does not see: the fit check looks for the latter.
What stands against a wall or on a floor shows nothing from there: "against" in fit.json, {"back": "screwed to the wall in the game"}, sides front back left right top below (front = -y, right = +x). There is no other excuse."""
import json,sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import cv2,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
SIZE=(1100,700,450,300) # longest side of the model on the screen, in points, where each level is shown
LINE=40 # a line only one point wide counts from this length on
SIDES={'front':(0,-1,0),'back':(0,1,0),'left':(-1,0,0),'right':(1,0,0),'top':(0,0,1),'below':(0,0,-1)}
def views(against=()):
 n=60;i=np.arange(n)+.5;z=1-2*i/n;a=np.pi*(1+5**.5)*i;r=np.sqrt(1-z*z);V=np.concatenate([np.stack([r*np.cos(a),r*np.sin(a),z],1),np.eye(3),-np.eye(3)])
 for s in against:V=V[V@np.array(SIDES[s],float)<1e-6]
 return V
def one(T,n,w,size,span):
 "-> [(points, place in metres, triangle whose back one looks at)]"
 w=w/np.linalg.norm(w);u=np.cross((0,0,1.) if abs(w[2])<.9 else (0,1.,0),w);u/=np.linalg.norm(u);v=np.cross(w,u);q=T@np.stack([u,v],1);lo=q.reshape(-1,2).min(0);k=size/span;q=(q-lo)*k+4;W,H=np.ceil(q.reshape(-1,2).max(0)).astype(int)+6
 F=np.round(q*16).astype(np.int32);A=np.zeros((H,W),np.uint8);B=A.copy();s=n@w;f=cv2.fillConvexPoly
 for t in F[s>0]:f(B,t,255,shift=4)
 for t in F[s<=0]:f(A,t,255,shift=4)
 h=((A>0)&(B==0)).astype(np.uint8)
 if not h.any():return []
 c,lab,st,_=cv2.connectedComponentsWithStats(h,connectivity=8);thick=cv2.erode(h,np.ones((2,2),np.uint8),borderValue=0);out=[]
 for i in range(1,c):
  x,y,a,b,m=st[i];L=lab[y:y+b,x:x+a]==i
  if m<LINE and not (thick[y:y+b,x:x+a]*L).any():continue
  D=cv2.distanceTransform(np.pad(L,1).astype(np.uint8),cv2.DIST_L2,3)[1:-1,1:-1];r,g=np.unravel_index(D.argmax(),D.shape);p=np.array([x+g,y+r],float);e=(np.roll(q,-1,1)-q);z=(p-q);C=e[...,0]*z[...,1]-e[...,1]*z[...,0];j=np.flatnonzero((s<=0)&(((C>=-1e-6).all(1))|((C<=1e-6).all(1))))
  if not len(j):j=np.flatnonzero(s<=0);j=j[np.argsort(np.abs(q[j].mean(1)-p).sum(1))[:1]]
  t=j[(T[j].mean(1)@w).argmax()];o=((p-4)/k+lo);d=T[t].mean(0)@w;out.append((int(m),u*o[0]+v*o[1]+w*d,int(t)))
 return out
def holes(T,size,against=()):
 T=np.asarray(T,float);n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);g=np.linalg.norm(n,axis=1)>1e-16;T,n=T[g],n[g];back=np.flatnonzero(g);span=float(np.ptp(T.reshape(-1,3),axis=0).max());V=views(against)
 with ThreadPoolExecutor(4) as p:R=list(p.map(lambda w:one(T,n,w,size,span),V))
 return [(m,c,int(back[t]),w) for w,r in zip(V,R) for m,c,t in r]
def judge(T,N,size,what='',against=()):
 N=np.asarray(N).astype(str);by={}
 for m,c,t,w in holes(T,size,against):by.setdefault(N[t],[]).append((m,c,w))
 out=[]
 for n,q in sorted(by.items(),key=lambda x:-sum(a[0] for a in x[1])):m,c,w=max(q,key=lambda a:a[0]);out.append(f'{what}{n}: one looks through it from {len(q)} sides, largest hole {m} points at {(c*1000).round(0).astype(int).tolist()} mm, seen from {w.round(2).tolist()}: close it, or let the piece reach in under its neighbour')
 return out
def test():
 def box(a,b,no=()):
  a,b=np.array(a,float),np.array(b,float);C=np.array([[x,y,z] for x in(0,1) for y in(0,1) for z in(0,1)])*(b-a)+a;Q=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)];return np.array([C[[i,j,k]] for m,q in enumerate(Q) if m not in no for i,j,k in(q[:3],(q[0],q[2],q[3]))])/1000
 def tube(R,a,b,n=24,ends=(1,1)):
  t=np.arange(n+1)*2*np.pi/n;c=np.stack([np.cos(t),np.sin(t)],1)*R;o=[]
  for i in range(n):
   A,B=[[a,*c[k]] for k in(i,i+1)];C,D=[[b,*c[k]] for k in(i,i+1)];o+=[[A,B,D],[A,D,C]]
   if ends[0]:o.append([[a,0,0],B,A])
   if ends[1]:o.append([[b,0,0],C,D])
  return np.array(o,float)/1000
 M=lambda **P:(np.concatenate(list(P.values())),np.concatenate([np.full(len(v),k) for k,v in P.items()]));z=300
 whole=tube(8,0,60);n=np.cross(whole[:,1]-whole[:,0],whole[:,2]-whole[:,0]);assert ((n*(whole.mean(1)-whole.mean((0,1)))).sum(1)>0).all(),'test shape is inside out'
 assert not judge(*M(tube=whole),z) and not judge(*M(box=box((0,0,0),(60,40,20))),z),'closed pieces must pass'
 assert not judge(*M(tube=tube(8,0,60,ends=(1,0)),cap=tube(9,59,70)),z),'an end left out inside its neighbour must pass'
 slit=judge(*M(tube=tube(8,0,60),ring=tube(9.5,60.3,70,ends=(0,1)),end=tube(8,66,90)),z);assert any(x.startswith('ring') for x in slit),'a ring without its back must fail'
 assert judge(*M(box=box((0,0,0),(60,40,20),no=(4,))),z),'a missing floor must fail';assert not judge(*M(box=box((0,0,0),(60,40,20),no=(4,))),z,'',['below']),'a missing floor on the ground must pass'
 assert judge(*M(box=box((0,0,0),(60,40,20),no=(4,))),z,'',['back']),'the wrong side as an excuse must fail'
 print('see-through: closed pieces, an end inside its neighbour and a floor on the ground pass; a ring without a back, a missing floor and a wrong excuse fail')
if __name__=='__main__':
 sys.stdout.reconfigure(encoding='utf8');a=sys.argv[1:]
 if a==['--test']:test();sys.exit()
 if not a:sys.exit(__doc__)
 shape=a[a.index('--shape')+1] if '--shape' in a else None;level=a[a.index('--level')+1] if '--level' in a else '0';d=Path([q for i,q in enumerate(a) if not q.startswith('--') and a[i-1] not in('--shape','--level')][0]).resolve();f=json.loads((d/'fit.json').read_text(encoding='utf8')) if (d/'fit.json').is_file() else {};A=f.get('against') or {};bad=[f'against {k}: name one of {", ".join(SIDES)} and say what covers that side in the game' for k,v in A.items() if k not in SIDES or len(str(v))<20];A=[k for k in A if k in SIDES and len(str(A[k]))>=20]
 from travel_check import model
 T,N=model(d,shape)[:2];T=np.asarray(T,float);N=np.asarray(N).astype(str);c=T.mean(1);J=[(T,N,SIZE[int(level)],'' if shape else 'LOD0 ')]
 if not shape:
  from scipy.spatial import cKDTree
  from light_check import Glb
  K=cKDTree(c);G=sorted((d/'game').glob('*_LOD[1-9].glb'))
  if not G:bad.append('no far levels in game/')
  for g in G:t=np.asarray(Glb(g).G['T'],float);l=int(g.stem[-1]);J.append((t,N[K.query(t.mean(1))[1]],SIZE[min(l,3)],f'LOD{l} '))
 for j in J:bad+=judge(*j,A)
 print('\n'.join('THROUGH '+x for x in bad) or f'ok   nobody can look through it, {len(J)} levels from {len(views(A))} sides');sys.exit(bool(bad))
