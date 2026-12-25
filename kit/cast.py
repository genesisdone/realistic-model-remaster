"""cast.py : cast, forged and moulded parts as one solid body. Bars, boxes, cylinders and outlines melt into each other with a chosen fillet; holes and pockets are taken out the same way, like a real casting. Never put such a part together from separate boxes (checks/form_check.py refuses it).
Runs outside Blender and needs one more package: pip install pyvista. Write one small script per part in the prop's folder:
  import sys;sys.path.insert(0,'../../kit');from cast import *
  C=Cast((-60,-40,-10),(60,40,70),1.5)                    the space it lies in and how finely it is worked out, mm
  C.add(cap((-40,0,20),(40,0,20),18,14))                  a body
  C.add(cyl((0,0,20),(0,0,60),10,2),8)                    a neck that runs into it over an 8 mm fillet
  C.cut(cyl((0,0,40),(0,0,70),6,1),1)                     its bore
  save('elbow',C,n=(1800,700,250,90))                     cast/elbow.npz: four levels and their flat patches
In shape.py, after exec of kit/castpiece.py: castpart('elbow','castiron','elbow').
Millimetres, the model's own axes. The outline sits where the field is 0, inside is negative."""
import numpy as np
from pathlib import Path
from scipy.ndimage import map_coordinates
A=lambda *q:np.array(q,float)
unit=lambda a:np.asarray(a,float)/max(1e-9,np.linalg.norm(a))
class Fr3:
 "Place with three axes: u, v and w = u x v."
 def __init__(s,o,u=(1,0,0),v=(0,1,0)):s.o=A(*o);s.u=unit(u);v=A(*v);s.w=unit(np.cross(s.u,v));s.v=np.cross(s.w,s.u)
 def __call__(s,a,b,c=0.):return s.o+np.multiply.outer(a,s.u)+np.multiply.outer(b,s.v)+np.multiply.outer(c,s.w)
def lin(P,d,o):
 "Distance along d from o on an open grid; axes that do not matter are left out, so flat outlines stay cheap."
 r=-float(np.dot(d,o))
 for p,k in zip(P,d):
  if abs(k)>1e-9:r=r+p*np.float32(k)
 return r
def poly2(u,v,Q):
 "Signed distance to a closed outline."
 Q=np.asarray(Q,float);d=None;s=None
 for a,b in zip(Q,np.roll(Q,-1,0)):
  e=b-a;w0,w1=u-a[0],v-a[1];t=np.clip((w0*e[0]+w1*e[1])/max(e@e,1e-9),0,1);x=(w0-e[0]*t)**2+(w1-e[1]*t)**2;d=x if d is None else np.minimum(d,x)
  c=((v>=a[1])&(v<b[1])&(e[0]*w1<e[1]*w0))|((v<a[1])&(v>=b[1])&(e[0]*w1>e[1]*w0));s=c if s is None else s^c
 return np.where(s,-1,1)*np.sqrt(d)
def capt(d,h,e):
 "Joins a flat outline d with a thickness h, edge rounded by e."
 a,b=d+e,h+e;return np.minimum(np.maximum(a,b),0)+np.sqrt(np.maximum(a,0)**2+np.maximum(b,0)**2)-e
def bbp(P,r):P=np.asarray(P,float).reshape(-1,3);return P.min(0)-r,P.max(0)+r
def cap(a,b,ra,rb=None):
 "Round-ended bar, may be conical."
 a,b=A(*a),A(*b);rb=ra if rb is None else rb;d=b-a;l=max(d@d,1e-9)
 def f(P):
  t=np.clip(lin(P,d/l,a),0,1);return np.sqrt(sum((p-(a[k]+d[k]*t))**2 for k,p in enumerate(P)))-(ra+(rb-ra)*t)
 return f,bbp([a,b],max(ra,rb))
def pipe(Q,r):
 "Smooth bent pipe along the points Q; r one radius or one per point. One body, so no beads where its pieces meet."
 Q=np.asarray(Q,float);r=np.broadcast_to(np.asarray(r,float),(len(Q),))
 def f(P):
  d=None
  for i in range(len(Q)-1):x=cap(Q[i],Q[i+1],r[i],r[i+1])[0](P);d=x if d is None else np.minimum(d,x)
  return d
 return f,bbp(Q,r.max())
def cyl(a,b,r,e=1.,r2=None):
 "Flat-ended round bar or cone from a to b, edges rounded by e."
 a,b=A(*a),A(*b);w=unit(b-a);L=np.linalg.norm(b-a);r2=r if r2 is None else r2;m=max(r,r2)
 def f(P):
  h=lin(P,w,a);q=sum((p-a[k]-w[k]*h)**2 for k,p in enumerate(P));t=np.clip(h/L,0,1);return capt(np.sqrt(np.maximum(q,0))-(r+(r2-r)*t),np.abs(h-L/2)-L/2,e)
 return f,bbp([a,b],m)
def box(c,half,e=2.,u=(1,0,0),v=(0,1,0)):
 g=Fr3(c,u,v);h=A(*half)-e
 def f(P):
  q=[np.abs(lin(P,d,g.o))-k for d,k in zip((g.u,g.v,g.w),h)];return np.minimum(np.maximum(np.maximum(q[0],q[1]),q[2]),0)+np.sqrt(sum(np.maximum(x,0)**2 for x in q))-e
 C=[g(a*half[0],b*half[1],c_*half[2]) for a in(-1,1) for b in(-1,1) for c_ in(-1,1)];return f,bbp(C,0)
def prism(Q,g,w0,w1,e=1.,round=0.):
 "Outline Q in the plane u, v of g, from w0 to w1 along w. round: radius of the outline's corners."
 Q=np.asarray(Q,float)
 def f(P):
  d=poly2(lin(P,g.u,g.o),lin(P,g.v,g.o),Q if not round else shrink(Q,round))-round;h=lin(P,g.w,g.o);return capt(d,np.abs(h-(w0+w1)/2)-(w1-w0)/2,e)
 return f,bbp([g(a,b,c) for a,b in Q for c in(w0,w1)],0)
def polar(o,w,Y,R,e=1.):
 """Body around the axis from o along w (w is an axis letter: 'y'), its outline given at the lengths Y as one radius per direction R[k][j], evenly round the circle from +x towards +z. Open at both ends (cut it where it should stop)."""
 Y=np.asarray(Y,float);R=np.asarray(R,float);n=R.shape[1];yy=np.linspace(Y[0],Y[-1],160);T=np.stack([np.interp(yy,Y,R[:,j]) for j in range(n)],1);sy=(yy[1]-yy[0])
 k=np.hanning(9)[1:-1];k/=k.sum();T=np.stack([np.convolve(np.pad(T[:,j],3,mode='edge'),k,'valid') for j in range(n)],1);T=np.concatenate([T,T[:,:1]],1);gy=np.gradient(T,sy,axis=0);gt=np.gradient(T,2*np.pi/n,axis=1)/T;S=np.sqrt(1+gy**2+gt**2)
 def f(P):
  x,y,z=np.broadcast_arrays(P[0]-o[0],P[1]-o[1],P[2]-o[2]);t=(np.arctan2(z,x)%(2*np.pi))/(2*np.pi)*n;c=np.stack([np.clip((y-yy[0])/sy,0,159).ravel(),t.ravel()]);r=map_coordinates(T,c,order=1,mode='nearest').reshape(x.shape);s=map_coordinates(S,c,order=1,mode='nearest').reshape(x.shape)
  return capt((np.hypot(x,z)-r)/s,np.abs(y-(Y[0]+Y[-1])/2)-(Y[-1]-Y[0])/2,e)
 m=R.max();return f,(A(o[0]-m,o[1]+Y[0],o[2]-m),A(o[0]+m,o[1]+Y[-1],o[2]+m))
def shrink(Q,r):
 "Outline moved inwards by r, so that rounding by r gives the old size back."
 s=np.sign(np.sum(Q[:,0]*np.roll(Q[:,1],-1)-np.roll(Q[:,0],-1)*Q[:,1]));o=[]
 for a,b,c in zip(np.roll(Q,1,0),Q,np.roll(Q,-1,0)):
  d,f=unit(b-a),unit(c-b);n,m=np.array([-d[1],d[0]])*s,np.array([-f[1],f[0]])*s;k=n+m;o.append(b+k*r/max(.35,k@n))
 return np.array(o)

class Cast:
 def __init__(s,lo,hi,h=2.):
  s.lo=A(*lo);s.h=h;s.n=np.ceil((A(*hi)-s.lo)/h).astype(int)+1;s.D=np.full(s.n,1e3,np.float32);s.ax=[(s.lo[k]+h*np.arange(s.n[k])).astype(np.float32) for k in range(3)]
 def _at(s,bb,m):
  a=np.clip(np.floor((bb[0]-m-s.lo)/s.h).astype(int),0,s.n);b=np.clip(np.ceil((bb[1]+m-s.lo)/s.h).astype(int)+1,0,s.n);q=tuple(slice(i,j) for i,j in zip(a,b))
  return q,[s.ax[k][q[k]].reshape([-1 if i==k else 1 for i in range(3)]) for k in range(3)]
 def add(s,p,k=4.):
  f,bb=p;q,P=s._at(bb,k+3*s.h+2);d=s.D[q]
  if not d.size:return s
  x=np.broadcast_to(f(P),d.shape);t=np.maximum(k-np.abs(d-x),0)/max(k,1e-6);s.D[q]=np.minimum(d,x)-t*t*k/4;return s
 def cut(s,p,k=1.5):
  f,bb=p;q,P=s._at(bb,k+3*s.h+2);d=s.D[q]
  if not d.size:return s
  x=-np.broadcast_to(f(P),d.shape);t=np.maximum(k-np.abs(d-x),0)/max(k,1e-6);s.D[q]=np.maximum(d,x)+t*t*k/4;return s
 def at(s,X):
  X=np.asarray(X,float);return map_coordinates(s.D,((X-s.lo)/s.h).reshape(-1,3).T,order=1,mode='nearest').reshape(X.shape[:-1])
 def grad(s,X):
  X=np.asarray(X,float);e=s.h*.75;g=np.stack([s.at(X+d)-s.at(X-d) for d in np.eye(3)*e],-1);return g/np.maximum(np.linalg.norm(g,axis=-1,keepdims=True),1e-9)
 def hit(s,o,d,far=2500.):
  "First point of the body on the line from o along d (None if it misses)."
  o=A(*o);d=unit(d);t=np.arange(0,far,s.h*.5);x=s.at(o+t[:,None]*d);i=np.flatnonzero(x<0);return None if not len(i) else o+d*(t[max(i[0]-1,0)]+s.h*.5*np.clip(x[max(i[0]-1,0)]/max(x[max(i[0]-1,0)]-x[i[0]],1e-6),0,1))
 def mesh(s):
  import pyvista as pv
  g=pv.ImageData(dimensions=s.n,spacing=(s.h,)*3,origin=s.lo);g['d']=s.D.ravel(order='F');m=g.contour([0.],scalars='d',method='flying_edges').triangulate().clean();c=m;V=np.array(c.points,float)
  for _ in range(2):V-=s.grad(V)*np.clip(s.at(V),-s.h,s.h)[:,None]*.9
  return V,c.faces.reshape(-1,4)[:,1:]
def lower(C,V,F,n):
 import pyvista as pv
 m=pv.PolyData(V,np.c_[np.full(len(F),3),F].ravel()).decimate(1-n/len(F),volume_preservation=True).clean();return np.array(m.points,float),m.faces.reshape(-1,4)[:,1:]
def error(C,V,F):
 "How far the simple mesh stands off the true body: 99 % of places on its faces."
 T=V[F];P=np.concatenate([T.mean(1),(T[:,0]+T[:,1])/2,(T[:,1]+T[:,2])/2,(T[:,2]+T[:,0])/2]);w=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1);w=np.tile(w,4);e=np.abs(C.at(P));o=np.argsort(e);c=np.cumsum(w[o]);return float(e[o][np.searchsorted(c,.99*c[-1])])
def normals(V,F):
 n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]);a=np.linalg.norm(n,axis=1);return n/np.maximum(a,1e-9)[:,None],a/2
def charts(V,F,turn=.62,small=60.):
 "Splits the surface into patches that lie flat on the picture without being pulled: every face leans less than about 50 degrees off its patch."
 n,a=normals(V,F);E={}
 for i,f in enumerate(F):
  for x,y in((0,1),(1,2),(2,0)):E.setdefault((min(f[x],f[y]),max(f[x],f[y])),[]).append(i)
 nb=[[] for _ in F]
 for e in E.values():
  for i in e:nb[i]+=[j for j in e if j!=i]
 own=np.full(len(F),-1);B=[];D26=np.array([unit((x,y,z)) for x in(-1,0,1) for y in(-1,0,1) for z in(-1,0,1) if x or y or z]);import heapq
 lab=(n@D26.T+np.array([.12 if np.count_nonzero(np.abs(d)>.01)==1 else .0 for d in D26])).argmax(1) # straight views preferred
 for i0 in np.argsort(-a):
  if own[i0]>=0:continue
  d=D26[lab[i0]];k=len(B);B.append(d);own[i0]=k;q=[i0]
  while q:
   i=q.pop()
   for j in nb[i]:
    if own[j]<0 and n[j]@d>turn:own[j]=k;q.append(j)
 for _ in range(6): # crumbs join the neighbour that sees them best
  area=np.bincount(own,a,minlength=len(B));ch=0
  for i in np.flatnonzero(area[own]<small):
   c=[(n[i]@B[own[j]],own[j]) for j in nb[i] if own[j]!=own[i] and area[own[j]]>area[own[i]]]
   if c and max(c)[0]>.34:own[i]=max(c)[1];ch+=1
  if not ch:break
 u,own=np.unique(own,return_inverse=True);B=[B[i] for i in u];R=[]
 for d in B:x=np.cross((0,0,1) if abs(d[2])<.8 else (0,1,0),d);x=unit(x);R.append(np.stack([x,np.cross(d,x)]))
 return own,np.array(R),np.array(B)
def save(name,C,n=(9000,3600,1400,420),tol=(.35,1.,2.6,6.),report=True,small=60.):
 import time;t0=time.time();V,F=C.mesh();L=[];o={};m=lower(C,V,F,min(len(F)-1,90000));from concurrent.futures import ThreadPoolExecutor # one big step first: the levels are then cut from a body of a workable size
 if report:print(name,len(F),'raw faces, true to',round(error(C,*m),3),'mm at',len(m[1]),round(time.time()-t0,1),'s')
 def level(l):
  lo,hi=n[l]//4,n[l] # fewest faces that stay true to the body
  best=lower(C,*m,hi)
  for _ in range(4):
   k=(lo+hi)//2;t=lower(C,*m,k)
   if error(C,*t)<=tol[l]:hi=k;best=t
   else:lo=k
  return best
 L=list(ThreadPoolExecutor(4).map(level,range(4)))
 for l,best in enumerate(L):
  if report:print(name,'level',l,len(best[1]),'triangles, off by',round(error(C,*best),2),'mm')
 V0,F0=L[0];own,R,B=charts(V0,F0,small=small);from scipy.spatial import cKDTree
 if report:print(round(time.time()-t0,1),'s to here')
 T0=V0[F0];n0,_=normals(V0,F0);S=T0.mean(1);tr=cKDTree(np.concatenate([T0.mean(1),T0[:,0],T0[:,1],T0[:,2]]));lo=np.array([(V0[np.unique(F0[own==k])]@R[k].T).min(0) for k in range(len(R))]);hi=np.array([(V0[np.unique(F0[own==k])]@R[k].T).max(0) for k in range(len(R))])
 for l,(v,f) in enumerate(L):
  if l:
   nn,_=normals(v,f);_,i=tr.query(v[f].mean(1),k=24);i%=len(F0);c=own[i];s=(nn[:,None]*B[c]).sum(-1)-.015*np.arange(24);w=c[np.arange(len(f)),s.argmax(1)]
  else:w=own
  o[f'V{l}'],o[f'F{l}'],o[f'C{l}']=v.astype(np.float32),f.astype(np.int32),w.astype(np.int32)
 o.update(R=R,lo=lo,hi=hi);Path('cast').mkdir(exist_ok=True);np.savez_compressed(f'cast/{name}.npz',**o)
 if report:print(name,len(R),'patches; largest',(hi-lo).max().round(0),'mm')
 return L
def shot(meshes,out,cam,focus,f,size,bg='white',up=(0,0,1)):
 "Picture through a pinhole camera. meshes: [(V,F,color)]; f = pixels per unit of distance."
 import pyvista as pv
 p=pv.Plotter(off_screen=True,window_size=size);p.set_background(bg)
 for V,F,c in meshes:p.add_mesh(pv.PolyData(np.asarray(V,float),np.c_[np.full(len(F),3),F].ravel()),color=c,smooth_shading=True,split_sharp_edges=True,feature_angle=35,specular=.5,specular_power=18)
 p.remove_all_lights();[p.add_light(pv.Light(position=q,intensity=i,light_type='camera light')) for q,i in(((-1.2,1.6,.6),.75),((1.5,.4,.8),.35),((0,-1.4,.7),.25))]
 p.camera.position=cam;p.camera.focal_point=focus;p.camera.up=up;p.camera.view_angle=float(np.degrees(2*np.arctan(size[1]/2/f)));p.camera.clipping_range=(10,6000);p.screenshot(out);p.close()
