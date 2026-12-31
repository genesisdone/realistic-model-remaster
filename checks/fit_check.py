"""How the pieces of a delivered model fit together. Measured on the GLB, in metres, Z up.
Usage: python fit_check.py MODEL_LOD0.glb [fit.json]
Always checked, no list needed:
 floating   pieces that touch nothing
 open       places where you see the inside of a face, so the surface is missing or turned round
 flicker    two faces lying in the same plane, which fight in the game
 stretch    visible texture pulled long one way, or far coarser or finer than the rest of its material
 crumbs     triangles without any size, left over from rounding an edge that has no room for it
 lods       lower detail files whose outline or size has moved (MODEL_LOD1.glb and on, beside MODEL_LOD0.glb)
fit.json adds what the file alone cannot tell:
 loose   [{at:[x,y,z], within: metres, why}]           pieces that really do hang free
 hollow  [{at:[x,y,z], within: metres, why}]           thin mouldings the real one leaves open, such as the ribbed underside of a stand
 flat    [{name, normal, points:[[on the mark, beside it], ...], most: mm}]   stickers and prints, never a raised block
 moving  [{name, at:[x,y,z] on the part, gap: mm, rests:[{at, within: metres, why}]}]   every wheel, button, key, knob or lever that moves on the real one.
         It may not cut into or touch anything beside it. rests names a hidden axle or stem it really sits on, with the reason
 cushions [{name, at:[x,y,z] on the padded face, normal}]   every seat, back, arm pad, mattress or pillow. It must bulge, sag and crease, never lie flat
 lit     [{name, at:[x,y,z]}]   everything that glows on the original
 joints  [{name, plug: glb, plug_pose, socket: glb, socket_pose, centre, normal, up, scale, standard, screws}]   a plug in its port. pose = {p, yaw}.
         centre, normal and up are the socket's own numbers from sockets.json; screws are where its posts stand, in real mm
"""
import json,os,struct,sys,tempfile,hashlib
from pathlib import Path
import numpy as np,cv2 as cv
from seat_check import tops
TOUCH=1.2e-3   # metres. Panels and buttons have clearances up to 1 mm. A wider gap all round means the piece hangs in the air
SAME=2e-5      # metres. Faces closer than this fight for the same pixels
LONG=2.5       # texture pulled this much longer one way than the other reads as stretched
DENSITY=3.     # times coarser or finer than the material's usual scale
PATCH=60.      # mm2. A smaller bad patch is not seen in play
LOD_DRIFT={1:.010,2:.020,3:.040} # share of the model's diagonal the outline may move
FINE=700       # pixels across the model in each view
VIEWS=[(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]+[(x,y,z) for x in(-1,1) for y in(-1,1) for z in(-.7,.7)]
def load(path):
 """dict T (n,3,3) metres Z up, uv (n,3,2) or None, mat (n,), names, texels (w,h) per material."""
 with open(path,'rb') as f:
  h=f.read(20)
  if len(h)<20 or h[:4]!=b'glTF':raise ValueError('not a GLB')
  doc=json.loads(f.read(struct.unpack_from('<I',h,12)[0]));f.read(8);blob=f.read()
 def read(i):
  a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']];n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];t={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
  s=v.get('byteStride') or n*np.dtype(t).itemsize;return np.ndarray((a['count'],n),t,blob,v.get('byteOffset',0)+a.get('byteOffset',0),(s,np.dtype(t).itemsize)).copy()
 T=[];U=[];M=[]
 def walk(i,W):
  n=doc['nodes'][i]
  if 'matrix' in n:L=np.array(n['matrix'],float).reshape(4,4).T
  else:
   x,y,z,w=n.get('rotation',(0,0,0,1));L=np.eye(4);L[:3,:3]=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])*np.array(n.get('scale',(1,1,1)));L[:3,3]=n.get('translation',(0,0,0))
  W=W@L
  for p in doc['meshes'][n['mesh']]['primitives'] if 'mesh' in n else []:
   P=read(p['attributes']['POSITION']).astype(float)@W[:3,:3].T+W[:3,3];I=read(p['indices'])[:,0].astype(int) if 'indices' in p else np.arange(len(P))
   T.append(P[I].reshape(-1,3,3));U.append(read(p['attributes']['TEXCOORD_0']).astype(float)[I].reshape(-1,3,2) if 'TEXCOORD_0' in p['attributes'] else np.full((len(I)//3,3,2),np.nan));M.append(np.full(len(I)//3,p.get('material',-1)))
  for c in n.get('children',[]):walk(c,W)
 for i in doc['scenes'][doc.get('scene',0)]['nodes']:walk(i,np.eye(4))
 T=np.concatenate(T);names=[m.get('name','material '+str(i)) for i,m in enumerate(doc.get('materials',[]))]+['no material'];size=[]
 for m in doc.get('materials',[]):
  try:
   v=doc['bufferViews'][doc['images'][doc['textures'][m['pbrMetallicRoughness']['baseColorTexture']['index']]['source']]['bufferView']];size.append(struct.unpack_from('>II',blob,v.get('byteOffset',0)+16))
  except KeyError:size.append((1024,1024))
 return dict(T=np.stack([T[...,0],-T[...,2],T[...,1]],-1),uv=np.concatenate(U),mat=np.concatenate(M),names=names,texels=size+[(1024,1024)])
def pose(T,q):
 if not q:return T
 a=np.radians(q.get('yaw',0));R=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]]);return T@R.T+np.asarray(q.get('p',(0,0,0)),float)
def axes(d):
 n=np.asarray(d,float);n/=np.linalg.norm(n);u=np.cross((0,0,1) if abs(n[2])<.9 else (0,1,0),n);u/=np.linalg.norm(u);return u,np.cross(n,u),n
def pixels(T,d,step):
 """Every face under every pixel seen from d: pixel, height along d, face, is it facing us. Sorted front first."""
 u,w,n=axes(d);A=np.stack([T@u,T@w],-1)/step;lo=A.reshape(-1,2).min(0)-2;A=A-lo;H=T@n;W,Hh=(np.ceil(A.reshape(-1,2).max(0))+3).astype(int)
 a,b,c=A[:,0],A[:,1],A[:,2];area=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0]);x0=np.ceil(A[...,0].min(1)).astype(int);x1=np.floor(A[...,0].max(1)).astype(int);y0=np.ceil(A[...,1].min(1)).astype(int);y1=np.floor(A[...,1].max(1)).astype(int)
 nx,ny=np.maximum(x1-x0+1,0),np.maximum(y1-y0+1,0);cnt=nx*ny*(abs(area)>1e-4);out=[];ids=np.flatnonzero(cnt);cut=np.searchsorted(np.cumsum(cnt[ids]),np.arange(4e6,cnt.sum()+4e6,4e6)) if len(ids) else []
 s=0
 for e in list(cut):
  e=min(e+1,len(ids));k=ids[s:e];s=e
  if not len(k):continue
  r=np.repeat(k,cnt[k]);j=np.arange(len(r))-np.repeat(np.cumsum(cnt[k])-cnt[k],cnt[k]);x=x0[r]+j%nx[r];y=y0[r]+j//nx[r];D=area[r]
  v=((x-a[r,0])*(c[r,1]-a[r,1])-(y-a[r,1])*(c[r,0]-a[r,0]))/D;q=((b[r,0]-a[r,0])*(y-a[r,1])-(b[r,1]-a[r,1])*(x-a[r,0]))/D;g=(v>=0)&(q>=0)&(v+q<=1);r=r[g]
  out.append((y[g]*W+x[g],H[r,0]+v[g]*(H[r,1]-H[r,0])+q[g]*(H[r,2]-H[r,0]),r,area[r]>0))
 p,h,f,up=[np.concatenate(z) for z in zip(*out)];o=np.lexsort((-h,p));back=lambda p_,h_:((p_%W+lo[0])*step)[:,None]*u+((p_//W+lo[1])*step)[:,None]*w+h_[:,None]*n
 return p[o],h[o],f[o],up[o],(Hh,W),back
def blobs(p,shape,least):
 m=np.zeros(shape,np.uint8);m.ravel()[p]=1;m=cv.morphologyEx(m,cv.MORPH_OPEN,np.ones((3,3),np.uint8));n,lab,st,_=cv.connectedComponentsWithStats(m,connectivity=8);ok=[i for i in range(1,n) if st[i,4]>=least and min(st[i,2:4])>=3];l=lab.ravel()[p];return [np.flatnonzero(l==i) for i in ok]
def place(p):return '('+', '.join(f'{x*1000:.0f}' for x in p)+') mm'
def looks(G,step=None):
 """Look at the model from fourteen sides. Returns the open and flickering patches, and how many pixels show each face."""
 T=G['T'];size=np.ptp(T.reshape(-1,3),axis=0).max();step=step or max(size/FINE,2e-4);seen=np.zeros(len(T));bad={'open':[],'flicker':[]};least=max(9,PATCH*1e-6/step**2)
 for d in VIEWS:
  p,h,f,up,shape,back=pixels(T,d,step);first=np.r_[True,p[1:]!=p[:-1]];i=np.flatnonzero(first);seen+=np.bincount(f[i],minlength=len(T))
  nxt=np.minimum(i+1,len(p)-1);two=(p[nxt]==p[i])&(nxt!=i)
  # an inside face counts only when no outside face lies on it
  cover=two&up[nxt]&(h[i]-h[nxt]<5e-5);k=i[~up[i]&~cover]
  for b in blobs(p[k],shape,least):q=k[b];bad['open'].append((back(p[q],h[q]).mean(0),len(q)*step**2*1e6,G['names'][np.bincount(G['mat'][f[q]]).argmax()] if G['mat'].min()>=0 else 'no material'))
  k=i[two&up[i]&up[nxt]&(h[i]-h[nxt]<SAME)&(f[i]!=f[nxt])]
  for b in blobs(p[k],shape,least):q=k[b];bad['flicker'].append((back(p[q],h[q]).mean(0),len(q)*step**2*1e6,G['names'][G['mat'][f[q[0]]]]+' and '+G['names'][G['mat'][f[min(q[0]+1,len(f)-1)]]]))
 for k,v in bad.items():
  v.sort(key=lambda r:-r[1]);keep=[]
  for r in v:
   if all(np.linalg.norm(r[0]-q[0])>size/40 for q in keep):keep.append(r)
  bad[k]=keep
 return bad,seen
def stretch(G,seen):
 """[(material, why, place)] from the visible faces only."""
 T,U=G['T'],G['uv'];out=[];e1,e2=T[:,1]-T[:,0],T[:,2]-T[:,0];n=np.cross(e1,e2);A=np.linalg.norm(n,axis=1)/2;x=e1/np.maximum(np.linalg.norm(e1,axis=1),1e-12)[:,None];y=np.cross(n/np.maximum(2*A,1e-18)[:,None],x)
 for m in np.unique(G['mat']):
  k=np.flatnonzero((G['mat']==m)&(A>1e-10)&(seen>0));w=np.minimum(A[k]*1e6,1e9)
  if not len(k):continue
  if np.isnan(U[k]).any():out.append((G['names'][m],'has no texture layout',T[k[0]].mean(0)));continue
  t=U[k]*np.array(G['texels'][m]);du,dv=t[:,1]-t[:,0],t[:,2]-t[:,0]
  a=np.stack([np.linalg.norm(e1[k],axis=1),np.zeros(len(k)),(e2[k]*x[k]).sum(1),(e2[k]*y[k]).sum(1)],-1).reshape(-1,2,2).transpose(0,2,1)*1000
  # a rows are edge 1 and edge 2 in the face's own plane; J maps mm to texture pixels
  E=np.stack([np.stack([np.linalg.norm(e1[k],axis=1),np.zeros(len(k))],-1),np.stack([(e2[k]*x[k]).sum(1),(e2[k]*y[k]).sum(1)],-1)],1)*1000;J=np.linalg.solve(E,np.stack([du,dv],1));s=np.linalg.svd(J,compute_uv=False)
  den=np.sqrt(s[:,0]*s[:,1]);o=np.argsort(den);mid=den[o][np.searchsorted(np.cumsum(w[o]),w.sum()/2)]
  def worst(bad,what):
   if not bad.any():return
   # join neighbouring bad faces into patches by a coarse grid
   c=T[k[bad]].mean(1);g=np.unique(np.round(c/.02).astype(int),axis=0,return_inverse=True)[1].ravel();ar=np.bincount(g,w[bad]);j=ar.argmax()
   if ar[j]>=PATCH*3 or w[bad].sum()>max(PATCH*6,.03*w.sum()):
    q=np.flatnonzero(bad)[g==j];v=what(q);out.append((G['names'][m],f'{v} over {w[bad].sum():.0f} mm2 ({100*w[bad].sum()/w.sum():.1f}% of it)',np.average(c[g==j],axis=0,weights=w[bad][g==j])))
  worst(s[:,0]>LONG*np.maximum(s[:,1],1e-9),lambda q:f'texture stretched {np.average(np.minimum(s[q,0]/np.maximum(s[q,1],1e-9),99),weights=w[q]):.1f} times')
  worst(den<mid/DENSITY,lambda q:f'texture {mid/max(np.average(den[q],weights=w[q]),1e-6):.1f} times coarser than the rest');worst(den>mid*DENSITY,lambda q:f'texture {np.average(den[q],weights=w[q])/mid:.1f} times finer than the rest')
 return out
def pieces(T):
 """Label of the connected piece each face belongs to."""
 from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components
 V=np.unique(np.round(T.reshape(-1,3)/2e-6).astype(np.int64),axis=0,return_inverse=True)[1].reshape(-1,3);n=V.max()+1;r=np.r_[V[:,0],V[:,1]];c=np.r_[V[:,1],V[:,2]]
 return connected_components(coo_matrix((np.ones(len(r),np.int8),(r,c)),(n,n)),False)[1][V[:,0]]
def gap(P,T):
 """Distance from each point to its own triangle, row by row."""
 a,b,c=T[:,0],T[:,1],T[:,2];ab,ac,ap=b-a,c-a,P-a;n=np.cross(ab,ac);nn=np.maximum((n*n).sum(1),1e-30);v=(np.cross(ap,ac)*n).sum(1)/nn;w=(np.cross(ab,ap)*n).sum(1)/nn;inside=((n*n).sum(1)>1e-26)&(v>=0)&(w>=0)&(v+w<=1);d=abs((ap*n).sum(1))/np.sqrt(nn)
 def seg(p,q):e=q-p;t=np.clip(((P-p)*e).sum(1)/np.maximum((e*e).sum(1),1e-30),0,1);return np.linalg.norm(P-p-t[:,None]*e,axis=1)
 return np.where(inside,d,np.minimum(np.minimum(seg(a,b),seg(b,c)),seg(c,a)))
CLEAR=.15      # mm a moving part must keep from its casing when fit.json gives no gap of its own
def crossing(A,B):
 """Which rows have an edge of triangle A going through triangle B."""
 hit=np.zeros(len(A),bool);a,b,c=B[:,0],B[:,1],B[:,2];vol=lambda p,q,r,s:(np.cross(q-p,r-p)*(s-p)).sum(1)
 for i in range(3):
  p,q=A[:,i],A[:,(i+1)%3];u,v=vol(a,b,c,p),vol(a,b,c,q);x,y,z=vol(p,q,a,b),vol(p,q,b,c),vol(p,q,c,a);hit|=(u*v<0)&(((x>0)&(y>0)&(z>0))|((x<0)&(y<0)&(z<0)))
 return hit
def moves(T,rows,where=''):
 """Moving parts that touch or cut into what is round them."""
 out=[]
 if not rows:return out
 lab=pieces(T);lo,hi=T.min(1),T.max(1);area=np.bincount(lab,np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1))
 def dots(t,s=4e-4):
  """Points along the edges and in the middle of each face, and the face each belongs to."""
  m=np.clip(np.ceil(np.linalg.norm(t-np.roll(t,-1,1),axis=2).max(1)/s),1,40).astype(int);P=[t.mean(1)];F=[np.arange(len(t))]
  for k in np.unique(m):
   i=np.flatnonzero(m==k);q=(np.arange(k)/k)[None,:,None]
   for j in range(3):P.append((t[i,j,None]*(1-q)+t[i,(j+1)%3,None]*q).reshape(-1,3));F.append(np.repeat(i,k))
  return np.concatenate(P),np.concatenate(F)
 def pairs(l1,h1,l2,h2,r):
  a=[];b=[]
  for c in np.array_split(np.arange(len(l1)),max(1,len(l1)*len(l2)//4000000)):
   if len(c):x,y=np.nonzero(((l1[c][:,None]<=h2[None]+r)&(h1[c][:,None]>=l2[None]-r)).all(2));a.append(c[x]);b.append(y)
  return (np.concatenate(a),np.concatenate(b)) if a else (np.zeros(0,int),)*2
 for r in rows:
  at=np.asarray(r['at'],float);d=gap(np.repeat(at[None],len(T),0),T);k=d.argmin();need=float(r.get('gap',CLEAR))/1000
  if d[k]>.003:out.append(f"{r['name']}{where}: no part at the place given, nearest is {d[k]*1000:.1f} mm away");continue
  mine=lab==lab[k]
  if lab[k]==area.argmax():
   if not where:out.append(f"{r['name']} is one piece with the body, so it cannot move")
   continue
  A=T[mine];l,h=A.reshape(-1,3).min(0)-need,A.reshape(-1,3).max(0)+need;near=np.flatnonzero(~mine&(hi>=l).all(1)&(lo<=h).all(1))
  for x in r.get('rests',[]):
   if not str(x.get('why','')).strip():out.append(f"{r['name']}{where}: says it rests on something but gives no reason");continue
   near=near[np.linalg.norm(T[near].mean(1)-np.asarray(x['at'],float),axis=1)>x['within']]
  if not len(near):continue
  B=T[near];a,b=pairs(A.min(1),A.max(1),B.min(1),B.max(1),0.)
  x=np.r_[np.flatnonzero(crossing(A[a],B[b])),np.flatnonzero(crossing(B[b],A[a]))]
  if len(x):x=np.unique(x);out.append(f"{r['name']}{where} cuts into the part beside it at {place(A[a[x]].reshape(-1,3).mean(0))}, {len(x)} faces cross");continue
  low=9;spot=at
  for P,Q in((A,B),(B,A)):
   p,f=dots(P);i=np.flatnonzero(((p>=l)&(p<=h)).all(1));p=p[i];u,v=pairs(p,p,Q.min(1),Q.max(1),need)
   if len(u):g=gap(p[u],Q[v]);j=g.argmin();low,spot=(g[j],p[u[j]]) if g[j]<low else (low,spot)
  if low<need:out.append(f"{r['name']}{where} clears the part beside it by only {low*1000:.2f} mm at {place(spot)}, {need*1000:g} mm needed")
 return out
CROWN,CREASE,FLATTEST=.018,.0012,.12 # share of the short side: how far padding rises, how much it creases, and the largest dead flat patch as a share of its area
def padding(T,rows):
 """Cushions that are flat, or a smooth dome with no sag or creases."""
 out=[]
 if not rows:return out
 lab=pieces(T)
 for r in rows:
  at=np.asarray(r['at'],float);d=gap(np.repeat(at[None],len(T),0),T);k=d.argmin()
  if d[k]>.01:out.append(f"{r['name']}: no cushion at the place given, nearest part is {d[k]*1000:.0f} mm away");continue
  A=T[lab==lab[k]];u,w,n=axes(r['normal']);w_=np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]);l=np.linalg.norm(w_,axis=1);A=A[(w_@n>.35*l)&(l>0)]
  if not len(A):out.append(f"{r['name']}: nothing faces the way given");continue
  P=A.reshape(-1,3);q=np.stack([P@u,P@w],-1);lo,hi=q.min(0),q.max(0);side=(hi-lo).min();step=side/60;W,H=(np.ceil((hi-lo)/step)+1).astype(int)
  X,Y=np.meshgrid(lo[0]+np.arange(W)*step,lo[1]+np.arange(H)*step);z=np.full(X.size,np.nan);pts=np.c_[X.ravel(),Y.ravel()];t2=np.stack([A@u,A@w],-1);hz=A@n
  for t,h in zip(t2,hz):
   a,b=t.min(0)-1e-9,t.max(0)+1e-9;i0,j0=np.maximum(0,np.ceil((a-lo)/step)).astype(int);i1,j1=np.minimum((W-1,H-1),np.floor((b-lo)/step)).astype(int)
   if i1<i0 or j1<j0:continue
   g=(np.arange(j0,j1+1)[:,None]*W+np.arange(i0,i1+1)[None]).ravel();M=np.array([t[1]-t[0],t[2]-t[0]]).T;D=np.linalg.det(M)
   if abs(D)<1e-16:continue
   v=np.linalg.solve(M,(pts[g]-t[0]).T);ok=(v>=-1e-6).all(0)&(v.sum(0)<=1+1e-6);g=g[ok];z[g]=np.fmax(z[g],h[0]+v[0,ok]*(h[1]-h[0])+v[1,ok]*(h[2]-h[0]))
  z=z.reshape(H,W);on=np.isfinite(z);inn=cv.distanceTransform(np.pad(on,1).astype(np.uint8),cv.DIST_L2,5)[1:-1,1:-1]>5 # leave the rolled edge out
  if inn.sum()<200:out.append(f"{r['name']}: too small a face to judge");continue
  x,y,h=(X[inn]-X[inn].mean())/side,(Y[inn]-Y[inn].mean())/side,z[inn]/side;fit=lambda C:h-C@np.linalg.lstsq(C,h,rcond=None)[0];o=np.ones_like(x)
  rise=np.ptp(np.percentile(fit(np.c_[o,x,y]),(2,98)));dome=np.c_[o,x,y,x*x,y*y,x*y,x**3,y**3,x*x*y,x*y*y,x**4,y**4,x*x*y*y];crease=np.ptp(np.percentile(fit(dome),(2,98)))
  gy,gx=np.gradient(np.where(on,z,0),step);ok=inn[:-1,:-1]&inn[1:,1:];bend=np.hypot(np.hypot(gx[1:,1:]-gx[:-1,1:],gx[1:,1:]-gx[1:,:-1]),np.hypot(gy[1:,1:]-gy[:-1,1:],gy[1:,1:]-gy[1:,:-1]));dead=(ok&(bend<4e-4)).astype(np.uint8);c,_,st,_=cv.connectedComponentsWithStats(dead,connectivity=4);flat=st[1:,4].max()/inn.sum() if c>1 else 0
  mm=side*1000
  if rise<CROWN:out.append(f"{r['name']} is flat: it rises only {rise*mm:.1f} mm over {mm:.0f} mm, {CROWN*mm:.1f} needed")
  elif crease<CREASE:out.append(f"{r['name']} is a smooth dome with no sag or creases: {crease*mm:.2f} mm, {CREASE*mm:.2f} needed")
  if flat>FLATTEST:out.append(f"{r['name']} has a dead flat patch over {flat:.0%} of its face, {FLATTEST:.0%} allowed")
 return out
def lights(path,rows):
 """Lamps, lenses and screens that should glow but have no light in their material."""
 if not rows:return []
 with open(path,'rb') as f:h=f.read(20);doc=json.loads(f.read(struct.unpack_from('<I',h,12)[0]));f.read(8);blob=f.read()
 G=load(path);out=[]
 for r in rows:
  at=np.asarray(r['at'],float);d=gap(np.repeat(at[None],len(G['T']),0),G['T']);k=d.argmin();i=int(G['mat'][k]);m=doc.get('materials',[{}])[i] if i>=0 else {}
  if d[k]>.004:out.append(f"{r['name']}: nothing at the place given, nearest is {d[k]*1000:.1f} mm away");continue
  power=max(m.get('emissiveFactor',[0]))*m.get('extensions',{}).get('KHR_materials_emissive_strength',{}).get('emissiveStrength',1);t=m.get('emissiveTexture')
  if t and power>0:
   v=doc['bufferViews'][doc['images'][doc['textures'][t['index']]['source']]['bufferView']];a=v.get('byteOffset',0);im=cv.imdecode(np.frombuffer(blob[a:a+v['byteLength']],np.uint8),cv.IMREAD_COLOR);H,W=im.shape[:2];c=np.clip((G['uv'][k].mean(0)%1)*(W,H),0,(W-1,H-1)).astype(int);power*=im[c[1],c[0]].max()/255
  if power<.25:out.append(f"{r['name']} does not glow, and it should")
  q=m.get('pbrMetallicRoughness',{}) # with no texture the plain color is what an unlit lamp shows
  if power>=.25 and 'baseColorTexture' not in q and max(q.get('baseColorFactor',[1,1,1])[:3])>.35:out.append(f"{r['name']} would still look lit when it is off: its own color is too bright, an unlit colored lamp is dark and murky")
  have,want=m.get('extras',{}).get('light'),r.get('animate')
  if want and not(str(r.get('why','')).strip() and str(r.get('source','')).strip()):out.append(f"{r['name']} is animated without saying why the real one behaves so in that spot, and a source")
  if (want or {}).get('pattern')!=(have or {}).get('pattern'):out.append(f"{r['name']} should {'animate as '+want['pattern'] if want else 'be steady'}, but its material says {have['pattern'] if have else 'steady'}")
 return out
def excused(c,rows):return any(np.linalg.norm(np.asarray(c)-np.asarray(l['at'],float))<=l['within'] and str(l.get('why','')).strip() for l in rows)
WIDE=.2 # an excuse may cover this share of the model's longest side; more would switch the test off
def wide(S,size):
 "Excuses that reach over so much of the model that the test behind them can no longer fail."
 return [f"{k}: the excuse at {q.get('at')} reaches {q['within']*1000:.0f} mm round, over {WIDE*100:.0f}% of the model; name the spot itself, one entry each" for k in('loose','hollow','clear','tucked','facets','far') for q in S.get(k) or [] if isinstance(q,dict) and q.get('within') and q['within']>WIDE*size]
def floating(T,mat=None,names=None,loose=(),reach=.006,seen=None,span=None):
 """[(centre, size, nearest gap or None, material)] of every group of pieces that does not touch the main body. span is how close counts as touching; far levels are cut coarser and get more."""
 far=span is not None;span_=span if far else TOUCH;reach=max(reach,span_*1.5)
 lab=pieces(T);n=lab.max()+1;lo=np.full((n,3),9e9);hi=-lo;np.minimum.at(lo,lab,T.min(1));np.maximum.at(hi,lab,T.max(1));tl,th=T.min(1),T.max(1);par=np.arange(n);near={}
 def root(i):
  while par[i]!=i:par[i]=par[par[i]];i=par[i]
  return i
 area=np.bincount(lab,np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1));rank=np.empty(n,int);rank[np.argsort(area)]=np.arange(n)
 order=np.argsort(lab,kind='stable');start=np.searchsorted(lab[order],np.arange(n+1))
 def touch(i,span):
  """Labels of larger pieces within span of piece i, with the gap to each."""
  t=T[order[start[i]:start[i+1]]];k=np.flatnonzero(((tl<=hi[i]+span)&(th>=lo[i]-span)).all(1)&(rank[lab]>rank[i]))
  if not len(k):return {}
  s=max(np.ptp(t.reshape(-1,3),axis=0).max()/80,1e-4) if not far else span_;L=np.linalg.norm(t-np.roll(t,-1,1),axis=2).max();m=int(np.clip(L/s,1,300 if far else 24));q=np.arange(m)/m # a coarse piece has long edges: they need closer points
  P=np.concatenate([(t[:,j,None]*(1-q[None,:,None])+t[:,(j+1)%3,None]*q[None,:,None]).reshape(-1,3) for j in range(3)]+[t.mean(1)]);P=np.unique(np.round(P/2e-5).astype(np.int64),axis=0)*2e-5;res={}
  if len(P)>4000:P=P[np.random.default_rng(1).permutation(len(P))[:4000]]
  for c in np.array_split(k,max(1,len(k)*len(P)//3000000)):
   h=((P[:,None]>=tl[c]-span)&(P[:,None]<=th[c]+span)).all(2);a,b=np.nonzero(h)
   if len(a):
    d=gap(P[a],T[c[b]]);l=lab[c[b]];o=np.argsort(d)
    for j,e in zip(*(lambda u:(u[0],d[o][u[1]]))(np.unique(l[o],return_index=True))):res[j]=min(res.get(j,9),e)
  return res
 for i in np.argsort(area):
  for j,d in touch(i,span_).items():
   if d<=span_:par[root(i)]=root(j)
 groups={}
 for i in range(n):groups.setdefault(root(i),[]).append(i)
 main=max(groups,key=lambda g:sum(area[i] for i in groups[g]));out=[]
 for g,ids in groups.items():
  if g==main:continue
  a,b=lo[ids].min(0),hi[ids].max(0);c=(a+b)/2
  if excused(c,loose) or seen is not None and not any(seen[order[start[i]:start[i+1]]].sum()>=4 for i in ids):continue # nobody can see it
  d=[e for i in ids for j,e in touch(i,reach).items() if root(j)!=g];f=order[start[ids[0]]];out.append((c,np.ptp([a,b],axis=0),min(d) if d else None,names[mat[f]] if names else ''))
 return sorted(out,key=lambda r:-r[1].max())
def shoot(P,Q,B,N,most):
 """From every point P along Q: distance to the first of the triangles B (9 if none within most), and whether it is seen from behind."""
 best=np.full(len(P),9.);back=np.zeros(len(P),bool);lo,hi=B.min(1),B.max(1);a_,b_=np.minimum(P,P+Q*most).min(0),np.maximum(P,P+Q*most).max(0);c=np.flatnonzero((lo<=b_).all(1)&(hi>=a_).all(1))
 for j in np.array_split(c,max(1,len(c)*len(P)//3000000)):
  if not len(j):continue
  d=Q@N[j].T;h=(B[j,0]*N[j]).sum(1)-P@N[j].T;r=h/np.where(abs(d)>.05,d,1);x,y=np.nonzero((abs(d)>.05)&(r>1e-6)&(r<most));v=r[x,y];X=P[x]+Q[x]*v[:,None];K=B[j[y]];e=np.ones(len(x),bool)
  for z in range(3):e&=(np.cross(K[:,(z+1)%3]-K[:,z],X-K[:,z])*N[j[y]]).sum(1)>=-1e-12
  o=np.flatnonzero(e);o=o[np.argsort(-v[o])];f=v[o]<best[x[o]];o=o[f];best[x[o]]=v[o];back[x[o]]=d[x[o],y[o]]>0
 return best,back
def sunk(T,lod=0,tucked=()):
 """[(centre, depth, share of its length)] of every strap, belt or web that goes below the surface it lies on.
 A strap is a piece under 4 mm thick through its broad sides and over 80 mm long. It is under where the first other face seen straight out from it is seen from behind.
 The last tenth at either end may be tucked in: ends go into slots, loops and caps."""
 lab=pieces(T);cr=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);ar=np.linalg.norm(cr,axis=1);N=cr/np.maximum(ar,1e-15)[:,None];k=lab.max()+1;A=np.bincount(lab,ar/2,k)
 lo=np.full((k,3),9e9);hi=-lo;np.minimum.at(lo,lab,T.min(1));np.maximum.at(hi,lab,T.max(1));long=(hi-lo).max(1);wide=A/2/np.maximum(long,1e-9);out=[];least=(.0005,.001,.002,.004)[lod]
 for i in np.flatnonzero((long>.08)&(wide>.012)&(wide<.14)&(long>2*wide)):
  own=lab==i;t,n,a=T[own],N[own],ar[own]/2;P,Q,W=[],[],[]
  for tri,nn,aa in zip(t,n,a):
   if aa<1e-7:continue
   m=int(np.clip(np.sqrt(aa)/.006,1,14));u,v=np.meshgrid((np.arange(m)+.5)/m,(np.arange(m)+.5)/m);u,v=u.ravel(),v.ravel();f=u+v>1;u[f],v[f]=1-u[f],1-v[f];P.append(tri[0]+u[:,None]*(tri[1]-tri[0])+v[:,None]*(tri[2]-tri[0]));Q.append(np.repeat(nn[None],m*m,0));W.append(np.full(m*m,aa/m/m))
  if not P:continue
  P,Q,W=np.concatenate(P),np.concatenate(Q),np.concatenate(W)
  if W.sum()<.002:continue
  q=np.random.default_rng(1).permutation(len(P))[:300];w,_=shoot(P[q],-Q[q],t,n,.02)
  if W[q][w<.004].sum()<.85*W[q].sum():continue # not a strap: a bar, a tube or a case
  other=~own;near=(T[other].min(1)<=hi[i]+.03).all(1)&(T[other].max(1)>=lo[i]-.03).all(1)
  if not near.any():continue
  best,back=shoot(P,Q,T[other][near],N[other][near],.03);x=int((hi[i]-lo[i]).argmax());u=(P[:,x]-lo[i][x])/long[i];bad=back&(best>least)&(u>.1)&(u<.9)
  if len(tucked) and bad.any():bad&=~np.array([excused(q,tucked) for q in P])
  g=W[bad].sum()/W.sum()*2 # only one side of a strap looks outward
  if g>(.035,.04,.06,.08)[lod] and W[bad].sum()>5e-5:w=int(np.where(bad,best,0).argmax());out.append((P[w],best[w],min(1,g)))
 return sorted(out,key=lambda r:-r[2])
def outline(T,d,step,lo,shape):
 u,w,n=axes(d);A=((np.stack([T@u,T@w],-1)-lo)/step*16).round().astype(np.int32);m=np.zeros(shape,np.uint8)
 for t in A:cv.fillConvexPoly(m,t,1,shift=4)
 return m
def drift(A,B):
 """Furthest the outline of B strays from A, as a share of A's diagonal, and the side it shows from."""
 diag=np.linalg.norm(np.ptp(A.reshape(-1,3),axis=0));step=diag/400;worst=(0,None);P=np.concatenate([A.reshape(-1,3),B.reshape(-1,3)])
 for d in VIEWS[:6]+[(1,-1,.6),(-1,1,.6)]:
  u,w,n=axes(d);q=np.stack([P@u,P@w],-1);lo=q.min(0)-6*step;W,H=(np.ceil((q.max(0)-lo)/step)+6).astype(int);a,b=[outline(T,d,step,lo,(H,W)) for T in(A,B)]
  for x,y in((a,b),(b,a)):
   g=cv.distanceTransform(1-y,cv.DIST_L2,5)*(x>0);e=np.sort(g.ravel())[-6]*step/diag # a stray pixel or two is rounding
   if e>worst[0]:worst=(float(e),d)
 return worst
SIDE={(1,0,0):'right',(-1,0,0):'left',(0,1,0):'back',(0,-1,0):'front',(0,0,1):'top',(0,0,-1):'underside'}
def raised(T,marks):
 """Flat marks that stand proud of, or sink below, the surface beside them."""
 out=[]
 for m in marks:
  Q=np.asarray(m['points'],float)
  if len(Q)<8:out.append(f"{m['name']} has only {len(Q)} test points, 8 needed");continue
  a,b=tops(T,Q[:,0],m['normal']),tops(T,Q[:,1],m['normal']);most=float(m.get('most',.25))
  if np.isnan(a).any() or np.isnan(b).any():out.append(m['name']+' has nothing under some test points');continue
  n=np.asarray(m['normal'],float);n/=np.linalg.norm(n);r=(a-b+(Q[:,0]-Q[:,1])@n)*1000 # heights over one shared plane, so points on a slope need no exact height
  if abs(r).max()>most:out.append(f"{m['name']} does not lie flat, {abs(r).max():.2f} mm off the surface, {most:g} allowed")
 return out
def seated(J,root):
 """A plug must go into its port to working depth, fit its opening, and point straight in. '' is a pass."""
 import socket_check as sk
 s=sk.standards().get(J.get('standard'))
 if not s:return J['name']+' has no real outline in the library: '+str(J.get('standard'))
 P=pose(load(root/J['plug'])['T'],J.get('plug_pose'));S=pose(load(root/J['socket'])['T'],J.get('socket_pose'));m=float(J['scale'])
 # port frame in real millimetres: across, up, out of the port. Zero is the panel round the opening
 a=np.radians((J.get('socket_pose') or {}).get('yaw',0));M=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]]);c=M@np.asarray(J['centre'],float)+np.asarray((J.get('socket_pose') or {}).get('p',(0,0,0)),float)
 n=M@np.asarray(J['normal'],float);n/=np.linalg.norm(n);up=M@np.asarray(J['up'],float);up-=n*(up@n);up/=np.linalg.norm(up);F=np.stack([np.cross(up,n),up,n]);O=np.asarray(s['outline'],float);I,E=sk.border(O)
 at=lambda q:c+(np.c_[q,np.zeros(len(q))]@F)*m;rim=tops(S,at(E),n,.03*m/.001)/m;hole=tops(S,at(I),n,.03*m/.001)/m
 if np.isnan(rim).all():return J['name']+' has no port at the place given'
 R=np.nanmedian(rim);q=(P-c)@F.T/m;q[...,2]-=R;span=abs(O).max(0)+12;q=q[(abs(q[...,:2]).max(1)<=span).all(1)&(q[...,2].min(1)<20)&(q[...,2].max(1)>-60)]
 if not len(q):return J['name']+' has no plug near its port'
 v=q.reshape(-1,3);why=[];hull=O.astype('f').reshape(-1,1,2);w=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);A=np.linalg.norm(w,axis=1);g=w[:,2]<-.8*A
 if s.get('raised'):
  shell=np.nanmedian(hole)-R;low=v[:,2].min();front=v[v[:,2]<low+3]
  if low>shell-s['depth']*.4:why.append(f'only covers {max(0,shell-low):.1f} mm of the {shell:.1f} mm shell')
  if low<-.5:why.append(f'is pushed {-low:.1f} mm into the case')
 else:
  floor=np.nanmedian(R-hole);d=np.array([cv.pointPolygonTest(hull,(float(x),float(y)),True) for x,y in v[:,:2]]);deep=v[:,2]<-.5;u=tops(np.stack([q[...,0],-q[...,1],-q[...,2]],-1),np.c_[(O*.5)*[1,-1],np.zeros(len(O))],(0,0,1),60.);reach=0 if np.isnan(u).all() else np.nanmax(u);front=v[deep] if deep.any() else v
  if reach<s['depth']*.6:why.append(f"goes only {max(0,reach):.1f} mm into the port, the real one {s['depth']:g}")
  if not np.isnan(floor) and reach>floor+.3:why.append(f'comes {reach-floor:.1f} mm through the back of the port')
  if deep.any() and d[deep].min()<-.6:why.append(f'cuts {-d[deep].min():.1f} mm into the wall of the port')
 off=(front[:,:2].min(0)+front[:,:2].max(0))/2-(O.min(0)+O.max(0))/2
 if np.linalg.norm(off)>1.2:why.append(f'sits {np.linalg.norm(off):.1f} mm off centre')
 if g.any():
  z=w[g].sum(0);t=np.degrees(np.arccos(np.clip(-z[2]/np.linalg.norm(z),-1,1)))
  if t>2:why.append(f'points {t:.0f} degrees off')
 else:why.append('has no face toward the port')
 if J.get('screws'):
  lab=pieces(q/1000);box=[(v_[:,:2].min(0),v_[:,:2].max(0),v_[:,2].min()) for v_ in (q[lab==i].reshape(-1,3) for i in range(lab.max()+1))];tips=[(a+b)/2 for a,b,z in box if (b-a).max()<8 and z<12]
  for x in J['screws']:
   e=min((np.linalg.norm(t-x) for t in tips),default=99)
   if e>1:why.append(f'has no screw at the post {x[0]:g}, {x[1]:g} mm'+(f', nearest is {e:.1f} mm away' if e<99 else ''))
 return J['name']+' '+'; '.join(why) if why else ''
def room(most):
 """How many parts may run at once: one for each 3.5 GB still free."""
 import ctypes
 try:
  class M(ctypes.Structure):_fields_=[('l',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(k,ctypes.c_ulonglong) for k in 'abcdefg']
  m=M();m.l=ctypes.sizeof(M);ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m));return int(max(1,min(most,min(m.b,m.d)/2**30//3.5)))
 except Exception:return min(2,most)
def crumbs(T):
 "Middle and number of the triangles that cover nothing (under a thousandth of a square millimetre)."
 k=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1)<2e-9;return (T[k].mean((0,1)) if k.any() else None),int(k.sum())
def section(job):
 """One independent part of the check, so several can run at once."""
 glb,spec,what,arg=job;glb=Path(glb);root=Path(spec).parent if spec else glb.parent;S=json.loads(Path(spec).read_text(encoding='utf8')) if spec else {};hollow=S.get('hollow',[]);G=load(glb);out=[]
 if what=='main':
  out+=wide(S,np.ptp(G['T'].reshape(-1,3),axis=0).max())
  c,n=crumbs(G['T']);out+=[f'{n} triangles without any size, round {place(c)}: merge their corners'] if n else []
  bad,seen=looks(G);bad['open']=[b for b in bad['open'] if not excused(b[0],hollow)]
  out+=[f'Strap at {place(c)} is up to {d*1000:.1f} mm below the surface it lies on, over {100*g:.0f}% of its length' for c,d,g in sunk(G['T'],0,S.get('tucked',[]))]
  for c,s,g,m in floating(G['T'],G['mat'],G['names'],S.get('loose',[]),seen=seen):out.append(f"Floating piece at {place(c)}, {' x '.join(f'{x*1000:.1f}' for x in s)} mm, {m}, "+(f'{g*1000:.2f} mm from the nearest part' if g is not None else 'nothing within 6 mm'))
  out+=[f'Open surface at {place(c)}, {a:.0f} mm2 of {m} shows its inside' for c,a,m in bad['open']]+[f'Two faces in the same plane at {place(c)}, {a:.0f} mm2, {m}, will flicker' for c,a,m in bad['flicker']]
  out+=[f'{m}: {why}, worst at {place(c)}' for m,why,c in stretch(G,seen)]
 elif what=='lod':
  L=load(glb.with_name(glb.name.replace('LOD0',f'LOD{arg}')));e,d=drift(G['T'],L['T']);most=LOD_DRIFT[arg];size=np.ptp(L['T'].reshape(-1,3),axis=0).max();bad_,seen_=looks(L)
  c,n=crumbs(L['T']);out+=[f'LOD{arg}: {n} triangles without any size, round {place(c)}: merge their corners'] if n else []
  out+=[f'LOD{arg}: strap at {place(c)} is up to {d_*1000:.1f} mm below the surface it lies on, over {100*g:.0f}% of its length' for c,d_,g in sunk(L['T'],arg,S.get('tucked',[]))]
  out+=[f"LOD{arg}: floating piece at {place(c)}, {' x '.join(f'{x*1000:.0f}' for x in s)} mm, {m}: what held it is gone at this level" for c,s,g,m in floating(L['T'],L['mat'],L['names'],S.get('loose',[]),seen=seen_,span=max(TOUCH,size*(0,.001,.002,.004)[arg]))]
  out+=[f'LOD{arg} open surface at {place(c)}, {a:.0f} mm2 of {m} shows its inside' for c,a,m in bad_['open'] if not excused(c,hollow)]+[f'LOD{arg}: two faces in the same plane at {place(c)}, {a:.0f} mm2, {m}, will flicker' for c,a,m in bad_['flicker']]
  if e>most:out.append(f"LOD{arg} outline moves {100*e:.1f}% of the model's size seen from {SIDE.get(d,'a corner')}, {100*most:g}% allowed")
 elif what=='moves':
  l,a,b=arg;out+=moves(G['T'] if not l else load(glb.with_name(glb.name.replace('LOD0','LOD1')))['T'],S['moving'][a:b],' at LOD1' if l else '')
 else:out+=padding(G['T'],S.get('cushions',[]))+lights(glb,S.get('lit',[]))+raised(G['T'],S.get('flat',[]))+[w for w in (seated(j,root) for j in S.get('joints',[])) if w]
 return out
def faults(glb,spec=None,lods=True,workers=4):
 """Every fault as one plain sentence. [] is a pass. Independent parts run at the same time."""
 from concurrent.futures import ProcessPoolExecutor;from concurrent.futures.process import BrokenProcessPool
 glb=Path(glb);S=json.loads(Path(spec).read_text(encoding='utf8')) if spec else {};first=lods and 'LOD0' in glb.name;has=lambda i:first and glb.with_name(glb.name.replace('LOD0',f'LOD{i}')).is_file()
 n=len(S.get('moving',[]));step=max(4,-(-n//6));J=[('main',0)]+[('lod',i) for i in LOD_DRIFT if has(i)]+[('moves',(l,a,min(n,a+step))) for l in(0,1) if not l or has(1) for a in range(0,n,step)]+[('rest',0)]
 J=[(str(glb),str(spec) if spec else None,*j) for j in J]
 n=min(room(workers),len(J)) if glb.stat().st_size>2e6 else 1 # small models are quicker without helpers
 if n>1:
  try:
   with ProcessPoolExecutor(n) as pool:return sum(pool.map(section,J),[])
  except (BrokenProcessPool,MemoryError,OSError):pass # a helper died or ran out of memory: do every part again, one at a time
 return sum((section(j) for j in J),[])
def cached(glb,spec=None):
 """Same answer without measuring an unchanged file again."""
 glb=Path(glb);h=hashlib.sha256(Path(__file__).read_bytes());fs=[glb]+[glb.with_name(glb.name.replace('LOD0',f'LOD{i}')) for i in LOD_DRIFT if 'LOD0' in glb.name]
 if spec:
  fs.append(Path(spec));J=json.loads(Path(spec).read_text(encoding='utf8')).get('joints',[]);fs+=[Path(spec).parent/j[k] for j in J for k in('plug','socket')]
 for f in fs:
  if f.is_file():
   with f.open('rb') as s:h.update(hashlib.file_digest(s,'sha256').digest())
 d=Path(tempfile.gettempdir())/'prop_fit';d.mkdir(exist_ok=True);p=d/(h.hexdigest()+'.json')
 if p.is_file():return json.loads(p.read_text(encoding='utf8'))
 r=faults(glb,spec);p.write_text(json.dumps(r),encoding='utf8');return r
if __name__=='__main__':
 r=faults(*sys.argv[1:3])
 print('\n'.join(r) if r else 'Fits: nothing floating, open, flickering, stretched, rubbing or out of place');sys.exit(bool(r))
