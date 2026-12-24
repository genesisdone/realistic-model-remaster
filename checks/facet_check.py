"""Finds curves that ran out of polygons: flat strips that turn step by step the same way, like a six-sided knob or a bowed case made of four plates.
Usage: python facet_check.py MODEL.glb [fit.json]     (metres)      python facet_check.py --test

A strip is a flat patch. Neighbouring strips that share a straight edge, turn 9 to 62 degrees the same way about the same axis and are
about equally wide form a chain. Three or more turns in a row are read as one curve. Its error is how far a true arc through the
edges stands off the strip: width/2 * tan(turn/4). Over LIMIT mm it fails.
Real flats are listed in fit.json: "facets": [{"at": [x,y,z], "within": metres, "photo": id, "why": text}]."""
import json,sys
from pathlib import Path
import numpy as np
from topology_check import load
LIMIT=.5
def patches(V,F):
 size=np.ptp(V,0).max();key=np.round(V/(size*2e-6)).astype(np.int64);_,first,inv=np.unique(key,axis=0,return_index=True,return_inverse=True);P=V[first].astype(float);F=inv.reshape(-1)[F]
 N=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]);A=np.linalg.norm(N,axis=1);ok=A>size*size*1e-12;F,N,A=F[ok],N[ok]/A[ok][:,None],A[ok]/2
 E=np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1);T=np.tile(np.arange(len(F)),3);o=np.lexsort((E[:,1],E[:,0]));E,T=E[o],T[o];s=(E[1:]==E[:-1]).all(1);last=np.append(s,False);prev=np.insert(s,0,False)
 i=np.flatnonzero(last&~prev);i=i[~(np.append(last[1:],False)[i])];a,b,e=T[i],T[i+1],E[i];flat=(N[a]*N[b]).sum(1)>.99985
 up=np.arange(len(F))
 def root(x):
  while up[x]!=x:up[x]=up[up[x]];x=up[x]
  return x
 for x,y in zip(a[flat],b[flat]):
  x,y=root(x),root(y)
  if x!=y:up[y]=x
 R=np.array([root(x) for x in range(len(F))]);return P,F,N,A,R,a[~flat],b[~flat],e[~flat]
def curves(path,limit=LIMIT):
 "[(error mm, turns, middle point, total angle)] of every chain that is too coarse."
 V,F,_,_=load(path);P,F,N,A,R,a,b,e=patches(V,F);J={}
 for x,y,(p,q) in zip(R[a],R[b],e):
  if x!=y:J.setdefault((min(x,y),max(x,y)),[]).append((p,q))
 area=np.bincount(R,A,len(F));near={};L={}
 mid=np.stack([np.bincount(R,A*P[F].mean(1)[:,k],len(F)) for k in range(3)],1)/np.maximum(area,1e-30)[:,None]
 own=np.argsort(R,kind='stable');first=np.searchsorted(R[own],np.arange(len(F)));count=np.bincount(R,minlength=len(F))
 def span(q,d):return float(np.ptp(P[F[own[first[q]:first[q]+count[q]]].ravel()]@d))
 for (x,y),E in J.items():
  t=np.degrees(np.arccos(np.clip(N[x]@N[y],-1,1)))
  if not .8<=t<=62:continue
  pts=P[np.unique(np.array(E))];c=pts.mean(0);d=np.linalg.svd(pts-c,full_matrices=False)[2][0];s=(pts-c)@d;l=np.ptp(s)
  if np.abs((pts-c)-np.outer(s,d)).max()>1e-4*l+1e-6:continue
  ax=np.cross(N[x],N[y]);ax/=np.linalg.norm(ax)
  if abs(ax@d)<.97:continue
  k=np.sign((mid[y]-c)@N[x])
  # a strip is as wide as its area over its own length: the shared edge can be only a piece of that length
  wide=lambda q:area[q]/max(l,span(q,d))
  for u,v in((x,y),(y,x)):near.setdefault(u,[]).append((v,t,d,wide(u),wide(v),k,c,l))
 for x in near:
  for y,t,d,w,wy,k,c,l in near[x]: # a small bend radius between two flats is crossed strip by strip
   back=x;n=0
   while y is not None and wy<.25*w and t<62 and n<24:
    q=[e for e in near[y] if e[0]!=back and abs(e[2]@d)>.985 and e[5]==k];n+=1
    if len(q)!=1:y=None;break
    back,(y,dt,_,_,wy,_,_,_)=y,q[0];t+=dt
   if y is None or y==x or not 9<=t<=62 or max(w,wy)>3.2*min(w,wy) or l<.35*min(w,wy):continue
   L.setdefault(x,[]).append((y,t,d,(w,wy),k,c))
 seen=set();out=[]
 for s in L:
  if s in seen:continue
  grp=[];stack=[s];seen.add(s);d0=L[s][0][2];k0=L[s][0][4]
  while stack:
   x=stack.pop();M=[q for q in L[x] if abs(q[2]@d0)>=.985 and q[4]==k0]
   if len(M)>2:continue # a strip has two neighbours in its curve; more means a whole ring or plate, not a strip
   for y,t,d,w,k,c in M:
    grp.append((min(x,y),max(x,y),t,min(w),c))
    if y not in seen and y in L:seen.add(y);stack.append(y)
  u={(g[0],g[1]):g for g in grp}.values()
  if len(u)<3:continue
  worst=max(1000*g[3]/2*np.tan(np.radians(g[2])/4) for g in u)
  if worst>limit:out.append((round(float(worst),2),len(u),np.mean([g[4] for g in u],0).round(4).tolist(),round(float(sum(g[2] for g in u)))))
 return sorted(out,reverse=True)
def check(path,rules=None,limit=LIMIT):
 bad=[]
 for m,n,at,ang in curves(path,limit):
  ok=[r for r in (rules or {}).get('facets',[]) if np.linalg.norm(np.array(r.get('at',[9,9,9]),float)-at)<=float(r.get('within',0)) and str(r.get('why','')).strip() and str(r.get('photo','')).strip()]
  if not ok:bad.append(f'Curve built from {n+1} flat strips near {at}: {m} mm off a true curve, {limit} allowed. Round it, or list the real flats with a photo in facets')
 return bad
def glb(path,V,F):
 import struct
 V=np.asarray(V,'<f4');F=np.asarray(F,'<u4');b=V.tobytes()+F.tobytes();d=dict(asset=dict(version='2.0'),scenes=[dict(nodes=[0])],scene=0,nodes=[dict(mesh=0)],materials=[dict(name='m')],meshes=[dict(primitives=[dict(attributes=dict(POSITION=0),indices=1,material=0)])],accessors=[dict(bufferView=0,componentType=5126,count=len(V),type='VEC3',min=V.min(0).tolist(),max=V.max(0).tolist()),dict(bufferView=1,componentType=5125,count=F.size,type='SCALAR')],bufferViews=[dict(buffer=0,byteOffset=0,byteLength=V.nbytes),dict(buffer=0,byteOffset=V.nbytes,byteLength=F.nbytes)],buffers=[dict(byteLength=len(b))])
 j=json.dumps(d).encode();j+=b' '*(-len(j)%4);Path(path).write_bytes(struct.pack('<4sII',b'glTF',2,28+len(j)+len(b))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(b),b'BIN\0')+b)
def drum(n,r,h,start=0,span=360):
 a=np.radians(start+span*np.arange(n+(span<360))/n);k=len(a);V=np.vstack([np.c_[r*np.cos(a),r*np.sin(a),0*a],np.c_[r*np.cos(a),r*np.sin(a),0*a+h]]);m=n;F=[]
 for i in range(m):j=(i+1)%k;F+=[(i,j,j+k),(i,j+k,i+k)]
 F+=[(k,k+i,k+i+1) for i in range(1,k-1)]+[(0,i+1,i) for i in range(1,k-1)];return V,F
def test():
 import tempfile
 with tempfile.TemporaryDirectory() as t:
  p=Path(t)/'m.glb'
  def run(V,F,r=None):glb(p,V,F);return check(p,r)
  assert run(*drum(6,.0155,.009)),'a six-sided knob must fail'
  assert run(*drum(4,.6,.33,60,60)),'a bowed front of four plates must fail'
  assert not run(*drum(48,.0155,.009)),'a round knob must pass'
  assert not run(*drum(4,.05,.03)),'a square box must pass'
  assert not run(*drum(6,.0155,.009),dict(facets=[dict(at=[0,0,.0045],within=.01,photo='nut1',why='M16 hex nut')])),'a real hex nut with a photo must pass'
  assert run(*drum(6,.0155,.009),dict(facets=[dict(at=[0,0,.0045],within=.01,why='as in the original')])),'flats without a photo must fail'
  def soft(n,r,h,e): # the same flats with a small rounded bend between them
   a=2*np.pi*(np.arange(n)+.5)/n;q=[];f=np.pi/n
   for c in a:q+=[[r*np.cos(c)-e*np.cos(c)/np.cos(f)+e*np.cos(c+b),r*np.sin(c)-e*np.sin(c)/np.cos(f)+e*np.sin(c+b)] for b in(-f,-f/2,0,f/2,f)]
   q=np.array(q);k=len(q);V=np.vstack([np.c_[q,0*q[:,0]],np.c_[q,0*q[:,0]+h]]);F=[]
   for i in range(k):j=(i+1)%k;F+=[(i,j,j+k),(i,j+k,i+k)]
   return V,F+[(k,k+i,k+i+1) for i in range(1,k-1)]+[(0,i+1,i) for i in range(1,k-1)]
  assert run(*soft(6,.0155,.009,.001)),'a six-sided knob with softened corners must fail'
  assert not run(*soft(4,.05,.03,.004)),'a box with rounded corners must pass'
  def lathe(prof,n): # a round part from (radius, height) pairs
   a=2*np.pi*np.arange(n)/n;V=np.vstack([np.c_[r*np.cos(a),r*np.sin(a),0*a+z] for r,z in prof]);F=[]
   for k in range(len(prof)-1):
    for i in range(n):j=(i+1)%n;F+=[(k*n+i,k*n+j,k*n+n+j),(k*n+i,k*n+n+j,k*n+n+i)]
   return V,F
  assert not run(*lathe([(.092,.004),(.072,.006),(.062,.007),(.042,.017),(.036,.0184),(.012,.0154)],48)),'a dished wheel with a nearly flat ring must pass'
 print('facet rule: 5 good shapes pass, 4 bad ones fail')
if __name__=='__main__':
 A=sys.argv[1:]
 if A==['--test']:test();sys.exit()
 r=json.loads(Path(A[1]).read_text(encoding='utf8')) if len(A)>1 else None;bad=check(A[0],r)
 for b in bad:print('FACETS',b)
 print('curves',('FAILED' if bad else 'ok'));sys.exit(bool(bad))
