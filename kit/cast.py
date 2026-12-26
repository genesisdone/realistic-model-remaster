"""cast.py : cast, forged and moulded parts as one solid body. Bars, boxes, cylinders and outlines melt into each other with a chosen fillet; holes and pockets are taken out the same way, like a real casting. Never put such a part together from separate boxes (checks/form_check.py refuses it).
Runs outside Blender and needs one more package: pip install pyvista. Write one small script per part in the prop's folder:
  import sys;sys.path.insert(0,'../../kit');from cast import *
  C=Cast((-60,-40,-10),(60,40,70),1.5)                    the space it lies in and how finely it is worked out, mm
  C.add(cap((-40,0,20),(40,0,20),18,14))                  a body
  C.add(cyl((0,0,20),(0,0,60),10,2),8)                    a neck that runs into it over an 8 mm fillet
  C.cut(cyl((0,0,40),(0,0,70),6,1),1)                     its bore
  save('elbow',C,n=(1800,700,250,90))                     cast/elbow.npz: four levels and their flat patches
Round holes and bosses made with cyl() come out with even sides (checks/round_check.py refuses crooked ones): they are cut in Blender after simplifying, within the number of triangles you give.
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
import contextvars
LEVEL=contextvars.ContextVar('level',default=None) # None: the true round body. 0-3: the same body with every round thing given its even number of flat sides, see Cast.sided
SIDES=((5.,(8,6,4,4)),(7.6,(10,6,6,4)),(12.5,(10,8,6,4)),(20.,(12,8,6,6)),(32.,(14,10,8,6)),(60.,(18,12,10,6)),(1e9,(26,18,12,8))) # up to this radius in mm: sides on each level; always even, so that both ends of an axis agree
PLAINER=contextvars.ContextVar('plainer',default=0) # how plain a level is drawn so that it fits its number of triangles: (bevels from, fillets from, two flats in a fillet from, share of the sides)
PLAIN_=((.9,2.4,9,1.),(1.8,4.,14,1.),(3.,7.,99,1.),(99,12.,99,1.),(99,99,99,1.),(99,99,99,.85),(99,99,99,.7),(99,99,99,.58))
def sides(r,l):
 n=next(n[l] for m,n in SIDES if r<=m);f=PLAIN_[PLAINER.get()][3];return n if f==1 else max(4 if n<6 or l>2 else 6,2*int(round(n*f/2)))
def rad(u,v,r):
 "Distance from an axis; on a level, the one of an even many-sided bar of the same area, r its radius (it only chooses how many sides)."
 l=LEVEL.get();q=np.sqrt(u*u+v*v)
 if l is None:return q
 n=sides(r,l);s=2*np.pi/n;return q*np.cos(np.mod(np.arctan2(v,u),s)-s/2)/np.sqrt(np.pi/n/np.tan(np.pi/n))
def across(w):
 "Two directions square to an axis, the same for everything that turns about it."
 u=unit(np.cross(w,(1,0,0) if abs(w[0])<.8 else (0,1,0)));return u,np.cross(w,u)
def radius(P,o,w,r):
 "Distance of the places P from the axis through o along w, sided on a level (r: radius that chooses the sides)."
 u,v=across(unit(A(*w)));o=A(*o);return rad(lin(P,u,o),lin(P,v,o),r)
def turned(o,w,Q,e=1.):
 "Turned body round the axis through o along w; outline (radius, length along w)."
 Q=np.asarray(Q,float);o=A(*o);w=unit(A(*w));m=Q[:,0].max();q=shrink(Q,e) if e else Q;a,b=o+w*Q[:,1].min(),o+w*Q[:,1].max()
 def f(P):return poly2(radius(P,o,w,m),lin(P,w,o),q if LEVEL.get() is None else Q)-(e if LEVEL.get() is None else 0)
 return f,(np.minimum(a,b)-m,np.maximum(a,b)+m)
def flat2(a,b,e):
 "Two faces of a level meet: in one flat bevel where the round edge is worth it."
 m=np.maximum(a,b);return m if e<max((.9,2.5,6,99)[LEVEL.get()],PLAIN_[PLAINER.get()][0]) else np.maximum(m,(a+b+.8*e)*.70711)
def capt(d,h,e):
 "Joins a flat outline d with a thickness h, edge rounded by e."
 if LEVEL.get() is not None:return flat2(d,h,e)
 a,b=d+e,h+e;return np.minimum(np.maximum(a,b),0)+np.sqrt(np.maximum(a,0)**2+np.maximum(b,0)**2)-e
def bbp(P,r):P=np.asarray(P,float).reshape(-1,3);return P.min(0)-r,P.max(0)+r
def cap(a,b,ra,rb=None):
 "Round-ended bar, may be conical."
 a,b=A(*a),A(*b);rb=ra if rb is None else rb;d=b-a;l=max(d@d,1e-9)
 def f(P):
  if LEVEL.get() is not None and l>1e-4:
   L=np.sqrt(l);w=d/L;u,v=across(w);h=lin(P,w,a);q=rad(lin(P,u,a),lin(P,v,a),max(ra,rb))-(ra+(rb-ra)*np.clip(h/L,0,1));m=np.maximum
   def end(z,r):return m(m(z-r,(q+z)*.70711-r*.29289),q)                    # a round end in flats: side, slope, face
   return m(end(-h,ra),end(h-L,rb))
  t=np.clip(lin(P,d/l,a),0,1);return np.sqrt(sum((p-(a[k]+d[k]*t))**2 for k,p in enumerate(P)))-(ra+(rb-ra)*t)
 return f,bbp([a,b],max(ra,rb))
def pipe(Q,r,like=None):
 "Smooth bent pipe along the points Q; r one radius or one per point. like: the radii of the pipe this one is hollowed out of, so that both bend at the same places. One body, so no beads where its pieces meet."
 Q=np.asarray(Q,float);r=np.broadcast_to(np.asarray(r,float),(len(Q),))
 def f(P):
  if LEVEL.get() is not None:return bent(P,Q,r,r if like is None else np.broadcast_to(np.asarray(like,float),(len(Q),)))
  d=None
  for i in range(len(Q)-1):x=cap(Q[i],Q[i+1],r[i],r[i+1])[0](P);d=x if d is None else np.minimum(d,x)
  return d
 return f,bbp(Q,r.max())
def bent(P,Q,r,like=None):
 "A bent pipe of a level: straight many-sided stretches mitred into each other, their edges running on from one to the next; fewer stretches the smaller the turn."
 l=LEVEL.get();most=np.deg2rad((26,40,60,90)[l]);k=np.r_[True,np.linalg.norm(np.diff(Q,axis=0),axis=1)>1e-6];Q,r=Q[k],r[k];r0=r;r=r if like is None else like[k]
 D=[unit(b-a) for a,b in zip(Q,Q[1:])];keep=[0];run=0.
 for i in range(1,len(Q)-1): # a corner is kept when the way since the last one has turned enough, or the thickness breaks there
  t=np.arccos(np.clip(D[i-1]@D[i],-1,1));run+=t;j=keep[-1];s=np.linalg.norm(Q[i]-Q[j]);g=np.linalg.norm(Q[-1]-Q[i])
  thick=abs(r[i]-(r[i-1]+r[i+1])/2)>.04*r[i]
  if (run>=most*.75 or thick) and s>.5*r[i] and g>.3*r[i]:keep.append(i);run=0.
 keep.append(len(Q)-1);x=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]
 for _ in range(12): # and where the thickness swells or narrows between them
  e=np.abs(r-np.interp(x,x[keep],r[keep]));i=int(e.argmax())
  if e[i]<(.035,.07,.12,.25)[l]*r.max() or min(abs(i-j) for j in keep)==0 or min(abs(x[i]-x[j]) for j in keep)<.3*r[i]:break
  keep=sorted(keep+[i])
 Q,r=Q[keep],r0[keep];D=[unit(b-a) for a,b in zip(Q,Q[1:])];R=r.max();u,_=across(D[0]);o=None
 for i,w in enumerate(D):
  if i:n_=unit(D[i-1]+w);u=u-n_*2*(u@n_);u=u-w*(u@w)*1.;u=-unit(u) if (u@uo)<0 else unit(u)   # the outline carried over the mitre
  uo=u;v=np.cross(w,u);L=np.linalg.norm(Q[i+1]-Q[i]);h=lin(P,w,Q[i]);x=rad(lin(P,u,Q[i]),lin(P,v,Q[i]),R)-(r[i]+(r[i+1]-r[i])*np.clip(h/L,0,1))
  dome=lambda x,a,r:np.maximum(np.maximum(x,a-(.7 if l>1 or r<7 else .95)*r),(x+a-.45*r)*.70711 if l<2 and r>=7 else x) # round end: one sloping ring and a flat
  x=dome(x,-h,r[0]) if not i else np.maximum(x,-lin(P,unit(D[i-1]+w),Q[i])-.01)
  x=dome(x,h-L,r[-1]) if i==len(D)-1 else np.maximum(x,lin(P,unit(w+D[i+1]),Q[i+1])-.01)
  for j,d,e in((i,D[i-1] if i else w,w),(i+1,w,D[i+1] if i<len(D)-1 else w)): # a sharp bend is flattened outside instead of running out into a point
   if d@e<.77:x=np.maximum(x,lin(P,unit(d-e),Q[j])-1.05*r[j])
  o=x if o is None else np.minimum(o,x)
 return o
def skin(G,t):
 "Bent sheet through a grid of points (rows, columns, 3), half as thick as t says twice over: t to each side. A level takes a few flat plates of it."
 G=np.asarray(G,float)
 def f(P):
  l=LEVEL.get();o=None
  if l is None:
   for R in G:
    for p,q in zip(R,R[1:]):x=cap(p,q,t)[0](P);o=x if o is None else np.minimum(o,x)
   return o
  H=G[np.linspace(0,len(G)-1,min(len(G),(5,4,3,2)[l])).round().astype(int)][:,np.linspace(0,G.shape[1]-1,min(G.shape[1],(4,3,2,2)[l])).round().astype(int)]
  for i in range(len(H)-1):
   for j in range(H.shape[1]-1):
    a,b,c,d=H[i,j],H[i+1,j],H[i+1,j+1],H[i,j+1]
    for T in((a,b,c),(a,c,d)):
     n=np.cross(T[1]-T[0],T[2]-T[0])
     if np.linalg.norm(n)<1e-6:continue
     n=unit(n);x=np.abs(lin(P,n,T[0]))-t
     for k in range(3):w=unit(np.cross(T[(k+1)%3]-T[k],n));x=np.maximum(x,lin(P,w,T[k])-.35*t)
     o=x if o is None else np.minimum(o,x)
  return o
 return f,bbp(G.reshape(-1,3),t)
def cyl(a,b,r,e=1.,r2=None):
 "Flat-ended round bar or cone from a to b, edges rounded by e."
 a,b=A(*a),A(*b);w=unit(b-a);L=np.linalg.norm(b-a);r2=r if r2 is None else r2;m=max(r,r2)
 def f(P):
  if LEVEL.get() is not None:u,v=across(w);h=lin(P,w,a);t=np.clip(h/L,0,1);return capt(rad(lin(P,u,a),lin(P,v,a),m)-(r+(r2-r)*t),np.abs(h-L/2)-L/2,e)
  h=lin(P,w,a);q=sum((p-a[k]-w[k]*h)**2 for k,p in enumerate(P));t=np.clip(h/L,0,1);return capt(np.sqrt(np.maximum(q,0))-(r+(r2-r)*t),np.abs(h-L/2)-L/2,e)
 return Round((f,bbp([a,b],m)),(a,b,r,r2,e))
class Round(tuple):
 "A round body that remembers its own measures, so that save() can give it even sides (see even())."
 def __new__(c,p,bar):s=tuple.__new__(c,p);s.bar=bar;return s
def box(c,half,e=2.,u=(1,0,0),v=(0,1,0)):
 g=Fr3(c,u,v);h=A(*half)-e
 def f(P):
  q=[np.abs(lin(P,d,g.o))-k for d,k in zip((g.u,g.v,g.w),h)]
  if LEVEL.get() is not None:q=[x-e for x in q];return flat2(flat2(q[0],q[1],e),q[2],e)
  return np.minimum(np.maximum(np.maximum(q[0],q[1]),q[2]),0)+np.sqrt(sum(np.maximum(x,0)**2 for x in q))-e
 C=[g(a*half[0],b*half[1],c_*half[2]) for a in(-1,1) for b in(-1,1) for c_ in(-1,1)];return f,bbp(C,0)
def prism(Q,g,w0,w1,e=1.,round=0.):
 "Outline Q in the plane u, v of g, from w0 to w1 along w. round: radius of the outline's corners."
 Q=np.asarray(Q,float)
 def f(P):
  l=LEVEL.get();d=poly2(lin(P,g.u,g.o),lin(P,g.v,g.o),coarse(Q,l) if l is not None and not round else corners(coarse(Q,l),round,l) if l is not None else shrink(Q,round) if round else Q)-(round if l is None else 0);h=lin(P,g.w,g.o);return capt(d,np.abs(h-(w0+w1)/2)-(w1-w0)/2,e)
 return f,bbp([g(a,b,c) for a,b in Q for c in(w0,w1)],0)
def coarse(Q,l):
 "Outline whose drawn curves (many short sides that keep turning the same way) get the few even sides of the level."
 Q=Q[np.linalg.norm(Q-np.roll(Q,1,0),axis=1)>1e-3];n=len(Q)
 if n<6:return Q
 e=np.roll(Q,-1,0)-Q;p=np.roll(e,1,0);t=np.arctan2(p[:,0]*e[:,1]-p[:,1]*e[:,0],(p*e).sum(1));L=np.linalg.norm(e,axis=1);c=(np.abs(t)<.62)&(np.abs(t)>.01)
 if c.all() and (t>0).all()|(t<0).all():
  m=Q.mean(0);R=np.linalg.norm(Q-m,axis=1)
  if np.ptp(R)<.04*R.mean():
   k=sides(R.mean(),l)
   if k>=n:return Q
   a=np.arange(k)/k*2*np.pi*np.sign(t[0]);R=R.mean()*np.sqrt(np.pi/k/np.sin(np.pi/k)/np.cos(np.pi/k));return m+R*np.stack([np.cos(a),np.sin(a)],1)
 if c.all():c[np.argmax(np.linalg.norm(Q-Q.mean(0),axis=1))]=False
 s=np.flatnonzero(~c)[0];o=[];i=0
 while i<n:
  a=(s+i)%n
  if not c[a]:o.append(Q[a]);i+=1;continue
  g=np.sign(t[a]);j=i
  while j<n and c[(s+j)%n] and np.sign(t[(s+j)%n])==g:j+=1
  I=[(s+k)%n for k in range(i-1,j+1)];T=np.abs(t[I[1:-1]]).sum();W=Q[I];h=np.r_[0,np.cumsum(np.linalg.norm(np.diff(W,axis=0),axis=1))];R=h[-1]/max(T,.05)
  m=max(1,int(np.round(sides(R,l)*T/2/np.pi)))
  if j-i>1 and m<j-i+1:
   x=np.linspace(0,h[-1],m+1)[1:-1];o+=list(np.stack([np.interp(x,h,W[:,q]) for q in(0,1)],1))
   if j<n and c[(s+j)%n]:o.append(Q[(s+j)%n])                                      # where a curve swings over into the next one
  else:o+=[Q[k] for k in I[1:-1]]
  i=j
 o=np.array(o);return o[np.linalg.norm(o-np.roll(o,1,0),axis=1)>1e-3] if len(o)>2 else Q
def corners(Q,r,l):
 "Outline with its outer corners cut into even flats of radius r."
 s=np.sign(np.sum(Q[:,0]*np.roll(Q[:,1],-1)-np.roll(Q[:,0],-1)*Q[:,1]));o=[]
 for a,b,c in zip(np.roll(Q,1,0),Q,np.roll(Q,-1,0)):
  d,f=unit(b-a),unit(c-b);t=np.arctan2((d[0]*f[1]-d[1]*f[0])*s,d@f)
  if t<.62:o.append(b);continue
  g=min(r*np.tan(t/2),.49*np.linalg.norm(b-a),.49*np.linalg.norm(c-b));m=max(1,int(np.round(sides(r,l)*t/2/np.pi)));p0,p1=b-d*g,b+f*g
  if l>1 and g<2.5:o.append(b);continue
  R=g/np.tan(t/2);z=p0+np.array([-d[1],d[0]])*s*R;v=p0-z;k=np.arange(m+1)/m*t*s;o+=[z+np.array([v[0]*np.cos(x)-v[1]*np.sin(x),v[0]*np.sin(x)+v[1]*np.cos(x)]) for x in k]
 return np.array(o)
def polar(o,w,Y,R,e=1.):
 """Body around the axis from o along w (w is an axis letter: 'y'), its outline given at the lengths Y as one radius per direction R[k][j], evenly round the circle from +x towards +z. Open at both ends (cut it where it should stop)."""
 Y=np.asarray(Y,float);R=np.asarray(R,float);n=R.shape[1];yy=np.linspace(Y[0],Y[-1],160);T=np.stack([np.interp(yy,Y,R[:,j]) for j in range(n)],1);sy=(yy[1]-yy[0])
 k=np.hanning(9)[1:-1];k/=k.sum();T=np.stack([np.convolve(np.pad(T[:,j],3,mode='edge'),k,'valid') for j in range(n)],1);T=np.concatenate([T,T[:,:1]],1);gy=np.gradient(T,sy,axis=0);gt=np.gradient(T,2*np.pi/n,axis=1)/T;S=np.sqrt(1+gy**2+gt**2)
 def f(P):
  x,y,z=np.broadcast_arrays(P[0]-o[0],P[1]-o[1],P[2]-o[2]);t=(np.arctan2(z,x)%(2*np.pi))/(2*np.pi)*n;c=np.stack([np.clip((y-yy[0])/sy,0,159).ravel(),t.ravel()]);r=map_coordinates(T,c,order=1,mode='nearest').reshape(x.shape);s=map_coordinates(S,c,order=1,mode='nearest').reshape(x.shape)
  return capt((np.hypot(x,z)-r)/s,np.abs(y-(Y[0]+Y[-1])/2)-(Y[-1]-Y[0])/2,e)
 f0=f
 def f(P):
  l=LEVEL.get()
  if l is None:return f0(P)
  k=sides(R.max()*.8,l);x,y,z=np.broadcast_arrays(P[0]-o[0],P[1]-o[1],P[2]-o[2]);a=np.arange(k)/k*2*np.pi;W=np.concatenate([R,R[:,:1]],1);X=np.stack([np.interp(a,np.arange(n+1)/n*2*np.pi,q) for q in W]) # one corner in each direction, straight between
  j=np.floor((np.arctan2(z,x)%(2*np.pi))/(2*np.pi)*k).astype(int)%k;X=np.concatenate([X,X[:,:1]],1);h=np.interp(y,Y,np.arange(len(Y)));i=np.clip(h.astype(int),0,len(Y)-2);h=h-i;r0=X[i,j]*(1-h)+X[i+1,j]*h;r1=X[i,j+1]*(1-h)+X[i+1,j+1]*h
  ax,az=r0*np.cos(a[j]),r0*np.sin(a[j]);b=a[j]+2*np.pi/k;ex,ez=r1*np.cos(b)-ax,r1*np.sin(b)-az;return capt(((x-ax)*ez-(z-az)*ex)/np.hypot(ex,ez),np.abs(y-(Y[0]+Y[-1])/2)-(Y[-1]-Y[0])/2,e)
 m=R.max();return f,(A(o[0]-m,o[1]+Y[0],o[2]-m),A(o[0]+m,o[1]+Y[-1],o[2]+m))
def shrink(Q,r):
 "Outline moved inwards by r, so that rounding by r gives the old size back."
 s=np.sign(np.sum(Q[:,0]*np.roll(Q[:,1],-1)-np.roll(Q[:,0],-1)*Q[:,1]));o=[]
 for a,b,c in zip(np.roll(Q,1,0),Q,np.roll(Q,-1,0)):
  d,f=unit(b-a),unit(c-b);n,m=np.array([-d[1],d[0]])*s,np.array([-f[1],f[0]])*s;k=n+m;o.append(b+k*r/max(.35,k@n))
 return np.array(o)

def meet(d,x,k,sign,h):
 "One shape joins the body of a level (x already turned round when it is taken out): plainly, or over one or two flats in place of the fillet, as its size deserves."
 l=LEVEL.get();m=np.minimum if sign>0 else np.maximum;o=m(d,x);c=-k*sign
 _,k0,k1,_=PLAIN_[PLAINER.get()]
 if k<max(2.2*h,(2.4,5,9,99)[l],k0):return o
 if k<max((9,16,99,99)[l],k1):return m(o,(d+x)*.70711+c*.35355)
 return m(m(o,.454*d+.891*x+c*.363),.891*d+.454*x+c*.363)
from concurrent.futures import ThreadPoolExecutor as _T
POOL=_T(10)
def _sheets():
 "For each of the 256 ways a cell's corners can lie in or out: which of its 12 edges belong to the same sheet of surface. Two sheets in one cell get a point each, or the body would hang together in single points and edges."
 T=np.zeros((256,12),int);eid=lambda a,b,c:a*4+b*2+c
 for code in range(256):
  S=lambda q:code>>(q[0]*4+q[1]*2+q[2])&1;p=list(range(12))
  def root(i):
   while p[i]!=i:i=p[i]
   return i
  for f in range(3):
   b,c=(f+1)%3,(f+2)%3
   for side in(0,1):
    q=[]
    for x,y in((0,0),(1,0),(1,1),(0,1)):z=[0,0,0];z[f]=side;z[b]=x;z[c]=y;q.append(z)
    ed=[]
    for i in range(4):
     u,v=q[i],q[(i+1)%4];a=[k for k in range(3) if u[k]!=v[k]][0];ed.append((eid(a,u[(a+1)%3],u[(a+2)%3]),S(u)!=S(v)))
    x=[i for i in range(4) if ed[i][1]]
    if len(x)==2:p[root(ed[x[0]][0])]=root(ed[x[1]][0])
    elif len(x)==4:
     for i in range(4):
      if S(q[i]):p[root(ed[i][0])]=root(ed[i-1][0])                     # round each corner that lies inside
  R=[root(i) for i in range(12)];on=[S(z)!=S([z[k]+(k==a) for k in range(3)]) for a in range(3) for b in(0,1) for c in(0,1) for z in[[0 if k==a else b if k==(a+1)%3 else c for k in range(3)]]]
  m={}
  for i in range(12):T[code,i]=m.setdefault(R[i],len(m)) if on[i] else 0
 return T
SHEETS=_sheets()
class Cast:
 def __init__(s,lo,hi,h=2.):
  s.ops=[];s.early=None;s.lo=A(*lo);s.h=h;s.n=np.ceil((A(*hi)-s.lo)/h).astype(int)+1;s.D=np.full(s.n,1e3,np.float32);s.ax=[(s.lo[k]+h*np.arange(s.n[k])).astype(np.float32) for k in range(3)]
 def _at(s,bb,m):
  a=np.clip(np.floor((bb[0]-m-s.lo)/s.h).astype(int),0,s.n);b=np.clip(np.ceil((bb[1]+m-s.lo)/s.h).astype(int)+1,0,s.n);q=tuple(slice(i,j) for i,j in zip(a,b))
  return q,[s.ax[k][q[k]].reshape([-1 if i==k else 1 for i in range(3)]) for k in range(3)]
 def _do(s,p,k,sign):
  f,bb=p;q,P=s._at(bb,k+3*s.h+2);D=s.D[q];lv=LEVEL.get();pl=PLAINER.get()
  if not D.size:return s
  def one(a,b): # a slab of the body; big ones are shared out over the cores
   LEVEL.set(lv);PLAINER.set(pl);d=D[a:b];x=sign*np.broadcast_to(f([P[0][a:b],P[1],P[2]]),d.shape)
   if lv is not None:D[a:b]=meet(d,x,k,sign,s.h);return
   t=np.maximum(k-np.abs(d-x),0)/max(k,1e-6);D[a:b]=np.minimum(d,x)-t*t*k/4 if sign>0 else np.maximum(d,x)+t*t*k/4
  n=len(D);m=min(10,n//6) if D.size>3e5 else 1
  if m<2:one(0,n)
  else:c=np.linspace(0,n,m+1).astype(int);list(POOL.map(one,c[:-1],c[1:]))
  return s
 def add(s,p,k=4.):s.ops.append((1,p,k));return s._do(p,k,1.)
 def cut(s,p,k=1.5):
  if hasattr(p,'bar') and s.early is None:s.early=(len(s.ops),s.D.copy()) # the body before its first round hole, see even()
  s.ops.append((0,p,k));return s._do(p,k,-1.)
 def at(s,X):
  X=np.asarray(X,float)-getattr(s,'shift',0.);return map_coordinates(s.D,((X-s.lo)/s.h).reshape(-1,3).T,order=1,mode='nearest').reshape(X.shape[:-1])
 def grad(s,X):
  X=np.asarray(X,float);e=s.h*.75;g=np.stack([s.at(X+d)-s.at(X-d) for d in np.eye(3)*e],-1);return g/np.maximum(np.linalg.norm(g,axis=-1,keepdims=True),1e-9)
 def hit(s,o,d,far=2500.):
  "First point of the body on the line from o along d (None if it misses)."
  o=A(*o);d=unit(d);t=np.arange(0,far,s.h*.5);x=s.at(o+t[:,None]*d);i=np.flatnonzero(x<0);return None if not len(i) else o+d*(t[max(i[0]-1,0)]+s.h*.5*np.clip(x[max(i[0]-1,0)]/max(x[max(i[0]-1,0)]-x[i[0]],1e-6),0,1))
 def mesh(s):
  import pyvista as pv;b=np.pad(s.D,1,constant_values=s.h) # a body that touches the edge of its box is closed there, not left open
  g=pv.ImageData(dimensions=b.shape,spacing=(s.h,)*3,origin=s.lo-s.h);g['d']=b.ravel(order='F');m=g.contour([0.],scalars='d',method='flying_edges').triangulate().clean();c=m.connectivity('largest') if 0 else m;V=np.array(c.points,float)
  for _ in range(2):V-=s.grad(V)*np.clip(s.at(V),-s.h,s.h)[:,None]*.9
  return V,c.faces.reshape(-1,4)[:,1:]
 def sided(s,l,h=None,plain=0):
  "The same body for one level, round things with even flat sides; only its grid is new."
  import copy;B=copy.copy(s);B.off=B.shift=getattr(s,'off',A(0,0,0));lo=s.lo-B.off;h=h or s.h;hi=lo+s.h*(s.n-1);B.lo=lo;B.h=h;B.n=np.ceil((hi-lo)/h).astype(int)+1;B.D=np.full(B.n,1e3,np.float32);B.ax=[(lo[k]+h*np.arange(B.n[k])).astype(np.float32) for k in range(3)];B.ops=[];B.early=(0,None);B.l=l;B.plain=plain;t=LEVEL.set(l);t_=PLAINER.set(plain)
  for add,p,k in getattr(s,'full',s.ops):
   if add and l and B.ops and np.sort(p[1][1]-p[1][0])[1]<(0,4,8,14)[l]*min(1,s.size/90):continue # ribs, latches and seams thinner than this do not show from there
   if not add and hasattr(p,'bar') and max(p.bar[2:4])<(0,0,4,8)[l]:continue # far off, small holes are only painted
   B._do(p,k,1. if add else -1.);B.ops.append((add,p,k))
  LEVEL.reset(t);PLAINER.reset(t_);return B
 def true(s,X):
  "The field of a level's body right at the places X, not off the grid (places must lie near its surface)."
  t=LEVEL.set(s.l);t_=PLAINER.set(s.plain);d=np.full(len(X),1e3)
  for add,p,k in s.ops:
   m=k+3*s.h+2;i=np.flatnonzero(((X>p[1][0]-m)&(X<p[1][1]+m)).all(1))
   if not len(i):continue
   x=np.broadcast_to(p[0]([X[i,j][:,None,None] for j in range(3)]),(len(i),1,1)).ravel()*(1. if add else -1.);d[i]=meet(d[i],x,k,1. if add else -1.,s.h)
  LEVEL.reset(t);PLAINER.reset(t_);return d
 def crisp(s):
  "Surface of a level's body with its edges and corners in their true places: one point in every cell the surface goes through, where the planes of its faces meet."
  D=np.pad(s.D,1,constant_values=s.h).astype(np.float64);n=np.array(D.shape);lo=s.lo-s.h;S=D<0;E=[];st=np.array([n[1]*n[2],n[2],1]);h=s.h
  for a in range(3):
   q0=[slice(None)]*3;q1=list(q0);q0[a]=slice(0,-1);q1[a]=slice(1,None);x=S[tuple(q0)]!=S[tuple(q1)];I=np.argwhere(x);o=[i for i in range(3) if i!=a];I=I[((I[:,o]>0)&(I[:,o]<n[o]-1)).all(1)];E.append((a,I,S[tuple(I.T)]))
  X0=np.concatenate([I for _,I,_ in E])*h+lo;ax=np.concatenate([np.full(len(I),a) for a,I,_ in E]);e=np.eye(3)[ax]*h;ins=np.concatenate([x for *_,x in E]);cut=np.array_split(np.arange(len(X0)),max(1,len(X0)//30000));P=np.zeros_like(X0);N=np.zeros_like(X0)
  def one(i):
   a=np.zeros(len(i));b=np.ones(len(i));fa=s.true(X0[i]);fb=s.true(X0[i]+e[i]);good=(fa<0)!=(fb<0)
   for _ in range(4): # false position with halving
    t=np.where(good,a+(b-a)*np.clip(fa/np.where(np.abs(fa-fb)>1e-12,fa-fb,1),.05,.95),.5);f=s.true(X0[i]+e[i]*t[:,None]);g=(f<0)==(fa<0);a=np.where(g,t,a);fa=np.where(g,f,fa);b=np.where(g,b,t);fb=np.where(g,fb,f)
   t=np.where(good,a+(b-a)*np.clip(fa/np.where(np.abs(fa-fb)>1e-12,fa-fb,1),0,1),.5);p=X0[i]+e[i]*t[:,None];P[i]=p;d=1e-3;G=np.stack([s.true(p+v*d)-s.true(p-v*d) for v in np.eye(3)],1);N[i]=G/np.maximum(np.linalg.norm(G,axis=1,keepdims=True),1e-12)
  list(POOL.map(one,cut))
  C=[];o=[]
  for a,I,_ in E:
   b,c=(a+1)%3,(a+2)%3;i=I@st;C.append(np.stack([i-st[b]-st[c],i-st[c],i,i-st[b]],1));o+=[np.tile([a*4+3,a*4+1,a*4,a*4+2],(len(i),1))] # the four cells round the edge, and which of its edges it is to each
  C=np.concatenate(C);o=np.concatenate(o);code=0;flat=S.ravel()
  for x in range(8):code=code+(flat[C+(x>>2&1)*st[0]+(x>>1&1)*st[1]+(x&1)]).astype(int)*(1<<x)
  u,inv=np.unique(C*8+SHEETS[code,o],return_inverse=True);inv=inv.reshape(-1,4);j=inv.ravel();P4=np.repeat(P,4,0);N4=np.repeat(N,4,0);cnt=np.bincount(j).astype(float);mean=np.stack([np.bincount(j,P4[:,i])/cnt for i in range(3)],1)
  Q=P4-mean[j];dn=(N4*Q).sum(1);M=np.zeros((len(u),3,3));b_=np.zeros((len(u),3))
  for i in range(3):
   b_[:,i]=np.bincount(j,N4[:,i]*dn,minlength=len(u))
   for i2 in range(3):M[:,i,i2]=np.bincount(j,N4[:,i]*N4[:,i2],minlength=len(u))
  w,U=np.linalg.eigh(M);iw=np.where(w>.003*w[:,-1:],1/np.maximum(w,1e-9),0);x=np.einsum('nij,nj,nkj,nk->ni',U,iw,U,b_);u=u//8;c0=np.stack([u//st[0],u//st[1]%n[1],u%n[2]],1)*h+lo;V=np.clip(mean+x,c0-.02*h,c0+1.02*h)
  T=np.where(ins[:,None],inv,inv[:,::-1]);d1=np.linalg.norm(V[T[:,0]]-V[T[:,2]],axis=1);d2=np.linalg.norm(V[T[:,1]]-V[T[:,3]],axis=1);F=np.where((d1<=d2)[:,None],np.c_[T[:,[0,1,2]],T[:,[0,2,3]]],np.c_[T[:,[1,2,3]],T[:,[1,3,0]]]).reshape(-1,3);return V+s.off,F
def whole(V,F):
 "Closes what simplifying tore: points that fell together are joined, folded flaps taken out, every open loop filled."
 V,i=np.unique(np.round(V,3),axis=0,return_inverse=True);F=i.reshape(-1)[F]
 for _ in range(6):
  F=F[(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,2]!=F[:,0])];k=np.sort(F,1);u,a,c=np.unique(k,axis=0,return_index=True,return_counts=True);F=F[np.sort(a[c%2==1])] # a flap is the same three points twice
  E=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]);h={}
  for a,b in E.tolist():h[a,b]=h.get((a,b),0)+1
  nx={}
  for (a,b),n in h.items():
   for _q in range(n-h.get((b,a),0)):nx.setdefault(b,[]).append(a)
  new=[]
  while nx:
   s=next(iter(nx));p=[s]
   while True:
    a=p[-1]
    if a not in nx:break
    b=nx[a].pop()
    if not nx[a]:del nx[a]
    if b in p:
     L=p[p.index(b):];p=p[:p.index(b)+1]
     if len(L)>2:new+=[(L[0],L[j],L[j+1]) for j in range(1,len(L)-1)]
     if len(p)==1:break
    else:p.append(b)
  if not new:break
  F=np.concatenate([F,np.array(new)])
 u,i=np.unique(F,return_inverse=True);return V[u],i.reshape(-1,3)
def lower(C,V,F,n):
 import pyvista as pv
 m=pv.PolyData(V,np.c_[np.full(len(F),3),F].ravel()).decimate(1-n/len(F),volume_preservation=True).clean();return whole(np.array(m.points,float),m.faces.reshape(-1,4)[:,1:])
def folds(F):
 "Edges that do not join exactly two faces: 0 on a sound body. Cutting goes wrong next to every one."
 return int((np.unique(np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1),axis=0,return_counts=True)[1]!=2).sum())
def sound(C,V,F,n,tries=12):
 "The simple body of about n faces that folds over itself the least: a face more or less gives another one."
 b=None
 for k in range(tries):
  t=lower(C,V,F,int(n*(1+.012*k)));q=folds(t[1])
  if b is None or q<b[0]:b=(q,t)
  if not q:break
 return b[1]
def error(C,V,F,part=.99):
 "How far the simple mesh stands off the true body: 99 % of places on its faces."
 T=V[F];P=np.concatenate([T.mean(1),(T[:,0]+T[:,1])/2,(T[:,1]+T[:,2])/2,(T[:,2]+T[:,0])/2]);w=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1);w=np.tile(w,4);e=np.abs(C.at(P));o=np.argsort(e);c=np.cumsum(w[o]);return float(e[o][np.searchsorted(c,part*c[-1])])
def skew(K,V,F):
 "Share of the surface whose triangles run across the flat sides instead of lying on them (more than 9 degrees off): what makes round things look ragged."
 n,a=normals(V,F);T=V[F]-K.off;big=a>1e-3
 if big.sum()>5000:i=np.random.default_rng(2).choice(len(a),5000,p=np.where(big,a,0)/a[big].sum());n,T,a,big=n[i],T[i],np.ones(5000),np.ones(5000,bool) # drawn by size of face
 T,n,a=T[big],n[big],a[big];P=np.concatenate([np.einsum('i,nij->nj',q,T) for q in((.34,.33,.33),(.7,.15,.15),(.15,.7,.15),(.15,.15,.7))]);d=.02
 G=np.stack([K.true(P+v*d)-K.true(P-v*d) for v in np.eye(3)],1);G/=np.maximum(np.linalg.norm(G,axis=1,keepdims=True),1e-9);return float(((G*np.tile(n,(4,1))).sum(1)<.9877)@np.tile(a,4)/a.sum()/4)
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
PLAIN=() # castings that go without
def bored(r,l):return 0 if l and r<=5 else sides(r,l) # sides of a hole that is cut in, or of a boss laid on: the smallest only on the nearest level
def even(C,most=60.,lay=False):
 """Round holes and round bosses with even sides. Simplifying turns a round hole into a random five- or six-sided one; so holes are left out of the body that is simplified (second return value) and cut in afterwards with a fixed number of sides, bosses are laid over their simplified selves the same way.
 A hole counts if its wall is really open in the finished body and nothing was put into it later; a boss if a good part of its wall and its end are to be seen."""
 import copy;holes,bosses,skip,stump,after=[],[],set(),{},[];off=C.lo-A(*[x[0] for x in C.ax]) # the body may have been moved to its place after shaping
 def solid(z,o,r,r2): # nothing but the listed holes is missing from it in the finished body: a seat turned into its side would be filled up again
  w=unit(o-z);L=np.linalg.norm(o-z);u=unit(np.cross(w,(1,0,0) if abs(w[0])<.8 else (0,1,0)));v=np.cross(w,u);t=np.linspace(0,2*np.pi,16,endpoint=False);x=np.linspace(0,max(L-C.h*.8,L*.5),8);rr=np.maximum(r+(r2-r)*x/max(L,1e-6)-.6*C.h,.3);q=((z+np.outer(x,w))[:,None,None]+np.multiply.outer(np.multiply.outer(rr,(.35,.7,1.)),np.cos(t))[...,None]*u+np.multiply.outer(np.multiply.outer(rr,(.35,.7,1.)),np.sin(t))[...,None]*v).reshape(-1,3);m=C.at(q)>.35*C.h
  own=[(p.bar[0]+off,p.bar[1]+off)+p.bar[2:4] for add,p,_ in C.ops if not add and hasattr(p,'bar') and max(p.bar[2:4])<.8*max(r,r2) and np.linalg.norm(np.cross(p.bar[0]+off-z,w))<.4*max(r,r2) and abs(unit(p.bar[1]-p.bar[0])@w)>.99] # its own bore
  for a,b,s,s2 in holes+own:
   if not m.any():break
   e=unit(b-a);k=(q-a)@e;m&=~((k>-C.h)&(k<np.linalg.norm(b-a)+C.h)&(np.linalg.norm(q-a-np.outer(k,e),axis=1)<max(s,s2)+C.h))
  return m.mean()<.03
 for i,(add,p,k) in enumerate(C.ops):
  if not hasattr(p,'bar') or i in skip:continue
  a,b,r,r2,e=p.bar;a,b=a+off,b+off;L=np.linalg.norm(b-a);w=unit(b-a);R=max(r,r2)
  if R>most or R<1.2 or L<.8:continue
  u=unit(np.cross(w,(1,0,0) if abs(w[0])<.8 else (0,1,0)));v=np.cross(w,u);t=np.linspace(0,2*np.pi,24,endpoint=False);ring=np.cos(t)[:,None]*u+np.sin(t)[:,None]*v;h=np.linspace(0,1,max(6,int(L/C.h*1.5))+1);rr=r+(r2-r)*h
  X=(a+np.outer(h,b-a))[:,None]+rr[:,None,None]*ring;d=C.at(X);out=C.at(X+ring*max(1.2*C.h,.8));inn=C.at(X-ring*np.minimum(rr*.6,max(1.6*C.h,1.))[:,None,None]);tol=.55*C.h
  if add and R>2.2*C.h and not lay:continue # its even sides are drawn already, see sided(); only the smallest are laid on afterwards, all of them (lay) where the body has to be squeezed
  if not add:
   wall=(np.abs(d)<tol)&(out<0)&(inn>0);ax=C.at(a+np.outer(h[1:-1],b-a));lv=wall.mean(1)
   if lv.max()<.6 or (inn<-tol).mean()>.25*(lv>.5).mean()+.35:continue
   inside=lambda q:0<(q-a)@w<L and np.linalg.norm(q-a-w*((q-a)@w))<max(r,r2)*.8
   late=[j for j in range(i+1,len(C.ops)) if C.ops[j][0] and hasattr(C.ops[j][1],'bar') and any(inside(x+off) for x in C.ops[j][1].bar[:2]) and solid(C.ops[j][1].bar[0]+off,C.ops[j][1].bar[1]+off,*C.ops[j][1].bar[2:4])] # posts put into the hole afterwards
   core=C.at(a+np.outer(h[1:-1],b-a)[:,None]+ring*r*.45)
   if not late and (core<-tol).mean()>.12: # something else fills part of it: only the stretches that are really open, a screw hole through two walls for one
    op=(core>-tol).all(1);op=np.r_[op[0],op,op[-1]];st=0;got=[]
    for m in range(len(h)+1):
     if m<len(h) and op[m]:continue
     if m-st>1 and lv[st:m].max()>=.6 and (inn[st:m]<-tol).mean()<.3:
      p0,p1=(a+(b-a)*h[q_] for q_ in(st,m-1));got.append((p0,p1,rr[st],rr[m-1]))
     st=m+1
    if got:holes.extend(got);skip.add(i)
    continue
   for j in late:skip.add(j);after.append((C.ops[j][1].bar[0]+off,C.ops[j][1].bar[1]+off)+C.ops[j][1].bar[2:4])
   holes.append((a,b,r,r2));skip.add(i)
  else:
   wall=(np.abs(d)<tol)&(out>0)&(inn<0);lv=wall.mean(1);cut=((d>1.5*tol)|(inn>tol)).any(1);j=np.flatnonzero((lv>=.45)&~cut)
   if not len(j):continue
   for end in(0,-1): # only a boss whose flat end stands free, from there down to where it sinks into the body
    s=np.arange(len(h)) if end==0 else np.arange(len(h))[::-1]
    ax_=C.at(a+np.outer(h[s],b-a));k0=0
    while k0<len(s)-3 and lv[s[k0]]<.3 and ax_[k0]>0:k0+=1 # its end was cut off later: it starts where the body does
    if k0:
     if s[k0] not in j and s[k0+1] not in j:continue
     x_=np.linspace(h[s[k0-1]],h[s[k0]],40);y_=C.at(a+np.outer(x_,b-a));h=h.copy();h[s[k0-1]]=x_[np.argmin(np.abs(y_))];rr=r+(r2-r)*h;s=s[k0-1:]
    if s[1] not in j:continue
    o=a+(b-a)*h[s[0]];ww=-w if end==0 else w;rim=C.at(o+ww*max(.8,C.h)+ring*rr[s[0]]*.7);face=C.at(o-ww*max(1.2,1.2*C.h)+ring*(rr[s[0]]-max(1.,C.h*.9)))
    if (rim>0).mean()<.8 or (face<0).mean()<.8:continue
    n=1
    while n+1<len(s) and lv[s[n+1]]>=.3 and not cut[s[n+1]]:n+=1
    if n*L/(len(h)-1)<1.6:continue # a mere rim
    hq=h[np.sort(s[:n+1])];Q=((a-off+np.outer(hq,b-a))[:,None,None]+ring[::3]*np.multiply.outer(r+(r2-r)*hq,(.3,.6,.85))[:,:,None,None]).reshape(-1,3)
    if any((q[0]([Q[:,0].reshape(-1,1,1),Q[:,1].reshape(-1,1,1),Q[:,2].reshape(-1,1,1)])<-.3).any() for add_,q,_ in C.ops[i+1:] if not add_ and not hasattr(q,'bar') and (q[1][0]<=Q.max(0)).all() and (q[1][1]>=Q.min(0)).all()):continue # something other than a round hole was taken out of it: it stays in the body
    q=h[s[min(n,len(s)-1)]];z=a+(b-a)*q;f=a if end else b;bosses.append((z-ww*min(1.5+k*.3,np.linalg.norm(z-f)),o,r+(r2-r)*q,rr[s[0]]));top=z+ww*min(max(.7*k,1.),np.linalg.norm(o-z)*.7);stump[i]=cyl(f-off,top-off,(r2 if end==0 else r)-.35,min(e,.6),r+(r2-r)*q-.35) # what stays of it in the body is a slimmer stump with the fillet round its root
    break
 ok=[solid(*q) for q in bosses];stump={i:s for (i,s),k in zip(stump.items(),ok) if k};bosses=[q for q,k in zip(bosses,ok) if k]
 B=copy.copy(C);n0=min(stump,default=10**9);n0=(n0,None) if n0<(C.early or (10**9,))[0] else C.early or (len(C.ops),C.D);n0,B.D=(0,np.full(C.n,1e3,np.float32)) if n0[1] is None else (n0[0],n0[1].copy());B.ops=[];B.lo=C.lo-off
 for i,(add,p,k) in enumerate(C.ops):
  if i>=n0 and i not in skip:(B.add if add else B.cut)(stump.get(i,p),k)
 B.lo=C.lo;C.off=B.off=off;B.full=[(add,stump.get(i,p),k) for i,(add,p,k) in enumerate(C.ops) if i not in skip]
 # holes that go into such a late post are cut last of all
 last=[q for q in holes if any(np.linalg.norm(np.cross(q[0]-p[0],unit(p[1]-p[0])))<p[2]*.5 and q[2]<p[2] for p in after)]
 return ([q for q in holes if not any(q is x for x in last)],after,last),bosses,B
def bars(rows,l,grow,least=0):
 "The round bars as closed meshes, their flats turned so that the area stays that of the circle."
 V,F=[],[];
 for a,b,r,r2 in rows:
  n=max(least,bored(max(r,r2),l))
  if not n:continue
  w=unit(b-a);u=unit(np.cross(w,(1,0,0) if abs(w[0])<.8 else (0,1,0)));v=np.cross(w,u);t=np.arange(n)/n*2*np.pi;g=np.sqrt(2*np.pi/n/np.sin(2*np.pi/n));c=np.cos(t)[:,None]*u+np.sin(t)[:,None]*v
  V.append((np.r_[a+c*(r+grow)*g,b+c*(r2+grow)*g],[[i,(i+1)%n,n+(i+1)%n,n+i] for i in range(n)]+[list(range(n))[::-1],list(range(n,2*n))]))
 return V
REFUSED=[] # cuts each level would not take, in the last run
def recut(name,L,holes,bosses):
 "Lays the bosses over the simplified levels and cuts the holes, in Blender (exact solid cutting)."
 import subprocess,pickle,sys,tempfile;sys.path.insert(0,str(Path(__file__).parent));import settings
 if not settings.blender():return None
 d=Path(tempfile.mkdtemp());X=[]
 for l,(v,f) in enumerate(L):X.append((v,f,bars(bosses,l,0.,6),*(bars(q,l,0.) for q in holes)) if l<2 else (v,f,[],[],[],[]))
 pickle.dump(X,open(d/'in.pkl','wb'));q=subprocess.run([settings.blender(),'-b','--factory-startup','-P',str(Path(__file__).with_name('castcut.py')),'--',str(d)],capture_output=True,text=True)
 if not (d/'out.pkl').exists():raise SystemExit('cutting failed: '+q.stdout[-1500:]+q.stderr[-1500:])
 REFUSED[:]=[int(x.split('refused')[1].split()[0]) for x in q.stdout.splitlines() if x.startswith('cut level')]
 print('\n'.join(x for x in q.stdout.splitlines() if x.startswith('cut ')));return [whole(v,f) for v,f in pickle.load(open(d/'out.pkl','rb'))]
def truth(C,V,F):
 "How far a level lies off the true body in mm (mean, 99 of 100 places), and by how many degrees its light is turned: compare two ways of making one part with it, never by eye alone."
 from scipy.spatial import cKDTree
 v,f=C.mesh();g=np.random.default_rng(0)
 def spread(v,f,n):
  T=v[f];c=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);a=np.linalg.norm(c,axis=1);i=g.choice(len(f),n,p=a/a.sum());u=g.random((n,2));t=u.sum(1)>1;u[t]=1-u[t];return (T[i]*np.c_[1-u.sum(1),u][...,None]).sum(1),c[i]/np.maximum(a[i],1e-12)[:,None]
 p,n=spread(np.asarray(v,float),f,15000);q,m=spread(np.asarray(V,float),np.asarray(F),200000);d,i=cKDTree(q).query(p,k=6);return round(float(d[:,0].mean()),2),round(float(np.percentile(d[:,0],99)),2),round(float(np.degrees(np.arccos(np.clip((m[i]*n[:,None]).sum(2).max(1),-1,1))).mean()),1)
def save(name,C,n=(9000,3600,1400,420),tol=(.35,1.,2.6,6.),report=True,small=60.,way='smooth'):
 """way 'smooth': the true round body is simplified, then its holes and bosses are laid on with even sides. Right for nearly every casting, above all where forms flow into each other.
 way 'sided': every round thing is drawn in a few flats first. Straighter strips on small turned pieces, but it kinks bends and flattens soft shapes: keep it only where truth() says that it lies as close to the real body as 'smooth'."""
 if way=='sided':return save_sided(name,C,n,tol,report,small)
 import time;t0=time.time();holes,bosses,C0=even(C,lay=True) if name not in PLAIN else (([],[],[]),[],C);L=[];o={};from concurrent.futures import ThreadPoolExecutor
 def start(K):V,F=K.mesh();return len(F),lower(K,V,F,min(len(F)-1,90000))
 (nf,m),(_,m1)=(lambda q:(q[0],q[-1]))(list(ThreadPoolExecutor(2).map(start,[C0]+[C]*(C0 is not C)))) # one big step first: the levels are then cut from a body of a workable size
 if report:print(name,nf,'raw faces, true to',round(error(C0,*m),3),'mm at',len(m[1]),round(time.time()-t0,1),'s')
 cost=[sum(3.4*max(k,sides(max(q[2:4]),l)) for k,R in((0,sum(holes,[])),(6,bosses)) for q in R)+(0 if l else 8*len(bosses)) for l in(0,1)] # what the cuts will add
 def level(l):
  top=n[l] if l>1 else int(max(n[l]*.55,n[l]-cost[l]));lo,hi=top//4,top # fewest faces that stay true to the body
  K,q=(C0,m) if l<2 else (C,m1);best=lower(K,*q,hi)
  for _ in range(4):
   k=(lo+hi)//2;t=lower(K,*q,k)
   if error(K,*t)<=tol[l]:hi=k;best=t
   else:lo=k
  return best
 L=list(ThreadPoolExecutor(4).map(level,range(4)))
 if holes[0] or bosses:
  print(name,len(holes[0])+len(holes[2]),'round holes,',len(bosses),'round bosses');L0=L;L=recut(name,L0,holes,bosses)
  if L is None:raise SystemExit('Casting needs Blender for its round holes: python remaster.py setup --blender PATH')
  for _ in range(2): # over the limit: the soft areas give up as much as the round ones took, down to six tenths of the whole
   over=[len(L[l][1])-n[l] for l in(0,1)]
   if max(over[l]/n[l] for l in(0,1))<.015:break
   L0=[lower(C0,*m,int(max(.6*n[l] if l==0 else .45*n[l],len(L0[l][1])-1.1*over[l]))) if l<2 and over[l]>0 else q for l,q in enumerate(L0)];L=recut(name,L0,holes,bosses)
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
def save_sided(name,C,n=(9000,3600,1400,420),tol=(.35,1.,2.6,6.),report=True,small=60.):
 import time;t0=time.time();L=[];o={};from concurrent.futures import ThreadPoolExecutor
 def plan(lay):
  holes,bosses,C0=even(C,lay=lay) if name not in PLAIN else (([],[],[]),[],C)
  C.off=getattr(C,'off',C.lo-A(*[x[0] for x in C.ax]));C0.off=C.off;C.size=C0.size=float(np.max(C.h*(C.n-1)))
  return holes,bosses,C0,[sum(3.4*max(k,bored(max(q[2:4]),l)) for k,R in((0,sum(holes,[])),(6,bosses)) for q in R)+(0 if l else 8*len(bosses)) if l<2 else 0 for l in range(4)] # what the cuts will add
 holes,bosses,C0,cost=plan(False);tight=[False]*4
 def start(l):
  "The finest drawing of this level whose clean shape, every flat side and corner in its place, fits the triangles it may have. Never a finer one squeezed: that is what makes round things ragged."
  top=int(max(n[l]*.5,n[l]-cost[l]))*1.12;a,b=0,(4,6,7,7)[l];got={}
  def draw(k):
   K=(C0 if l<2 else C).sided(l,C.h*(1,1,1.2,1.4)[l],k);V,F=K.crisp();m=lower(K,V,F,min(len(F)-1,max(6000,min(90000,int(9*top)))));e=error(K,*m,.997)+(.2,.5,1.,1.8)[l];b0=skew(K,*m)+(.05,.09,.13,.2)[l];lo,hi=min(top,len(m[1]))/4,min(len(m[1]),6*top);best=None
   for _ in range(7):
    t=lower(K,*m,int((lo*hi)**.5))
    if error(K,*t,.997)<=e and skew(K,*t)<=b0:best=t;hi=(lo*hi)**.5
    else:lo=(lo*hi)**.5
    if best is not None and hi<top*.9 or lo>top:break
   got[k]=(K,len(F),m,best if best is not None else lower(K,*m,int(hi)));return len(got[k][3][1])<=top
  while a<b:
   k=(a+b)//2
   if draw(k):b=k
   else:a=k+1
  if a not in got:draw(a)
  tight[l]=len(got[a][3][1])>top
  K,k,m,t=got[a];return (K,k,m,t if len(t[1])<=top else sound(K,*m,int(top/1.12)))
 G=list(ThreadPoolExecutor(4).map(start,range(4)))
 if tight[0] and len(plan(True)[1])>len(bosses)+2: # squeezed after all: then its round bosses are left out of the squeezing and laid on afterwards
  holes,bosses,C0,cost=plan(True);print(name,'is tight: bosses laid on afterwards');G=list(ThreadPoolExecutor(2).map(start,(0,1)))+G[2:]
 K_=[g[0] for g in G];M_=[g[2] for g in G]
 for l in(2,3): # walls too thin for the coarse grid leave shreds that cannot be thinned: then from the level before
  if len(G[l][3][1])>1.25*n[l]:K_[l],M_[l]=K_[l-1],M_[l-1];G[l]=(K_[l],G[l][1],M_[l],sound(K_[l],*M_[l],n[l]))
 nf,m=G[0][1:3]
 if report:print(name,'drawn how plain, level by level:',[K.plain for K in K_],'clean at',[len(g[3][1]) for g in G])
 if report:print(name,nf,'raw faces, true to',round(error(K_[0],*m),3),'mm at',len(m[1]),'folds',folds(m[1]),round(time.time()-t0,1),'s')
 L=[g[3] for g in G]
 if 1:
  L=[sound(K_[l],*M_[l],len(q[1])) if folds(q[1]) else q for l,q in enumerate(L)]
  print(name,len(holes[0])+len(holes[2]),'round holes,',len(bosses),'round bosses');L0=L;L=recut(name,L0,holes,bosses)
  if L is None:raise SystemExit('Casting needs Blender for its round holes: python remaster.py setup --blender PATH')
  for _ in range(2): # over the limit: the soft areas give up as much as the round ones took, down to four tenths of the whole
   over=[len(L[l][1])-n[l] for l in(0,1)]
   if max(over[l]/n[l] for l in(0,1))<.015:break
   L0=[sound(K_[l],*M_[l],int(max(.42*n[l] if l==0 else .38*n[l],len(L0[l][1])-1.1*over[l]))) if l<2 and over[l]>0 else q for l,q in enumerate(L0)];L=recut(name,L0,holes,bosses)
  B0=[len(q[1]) for q in L0]
  for k in range(6): # a simplified body that folds over itself refuses holes: another one, a little coarser or finer by turns, so that the count stays near what was asked
   if not any(REFUSED):break
   L0=[sound(K_[l],*M_[l],int(B0[l]*(.96,1.04,.92,1.08,1.14,1.22)[k])) if l<2 and REFUSED[l] else q for l,q in enumerate(L0)];L=recut(name,L0,holes,bosses)
  if any(REFUSED):print(name,'STILL WITHOUT',REFUSED,'of its holes and bosses')
 for l,best in enumerate(L):
  if report:print(name,'level',l,len(best[1]),'triangles, off by',round(error(C.sided(l,None,K_[l].plain),*best),2),'mm')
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
def rehome(name,slack=6.):
 """Every farther triangle has to find its paint on the closest level. One that hangs out of its patch, or whose patch lies elsewhere, moves to the patch whose surface runs nearest along it and faces the same way."""
 from scipy.spatial import cKDTree
 z=dict(np.load(f'cast/{name}.npz'));R,lo,hi=z['R'],z['lo'],z['hi'];g=np.random.default_rng(1);T0=z['V0'].astype(float)[z['F0']];C0=z['C0'];N0=normals(z['V0'].astype(float),z['F0'])[0]
 a=np.linalg.norm(np.cross(T0[:,1]-T0[:,0],T0[:,2]-T0[:,0]),axis=1)/2;k=np.repeat(np.arange(len(a)),np.maximum(1,np.minimum(a/40,4000)).astype(int));u=np.sort(g.random((len(k),2)),1);P=T0[k,0]*u[:,:1]+T0[k,1]*(u[:,1:]-u[:,:1])+T0[k,2]*(1-u[:,1:]);P=np.r_[P,T0.reshape(-1,3)];k=np.r_[k,np.repeat(np.arange(len(a)),3)]
 pc=C0[k];tree={c:cKDTree(P[pc==c]) for c in np.unique(pc)};whole=cKDTree(P);B=np.array([(1,0,0),(0,1,0),(0,0,1),(.5,.5,0),(0,.5,.5),(.5,0,.5),(1/3,1/3,1/3)]);B=np.r_[B,B[:6]*.9+B[6]*.1]
 for l in(1,2,3):
  V=z[f'V{l}'].astype(float);F=z[f'F{l}'];C=z[f'C{l}'].copy();n=normals(V,F)[0];moved=0
  for i,f in enumerate(F):
   Q=B@V[f];c=C[i]
   def cost(c):q=Q@R[c].T;return max(0,float(np.maximum(lo[c]-q,q-hi[c]).max()))*2+float(tree[c].query(Q)[0].mean())+40*max(0,.6-float(np.cross(*R[c])@n[i]))
   e=cost(c)
   if e<slack*(1,2,4)[l-1]:continue
   j=whole.query(Q,k=60)[1].ravel();near=np.unique(pc[j]);b=min(((cost(x),x) for x in near),default=(e,c))
   if b[0]<e*.8:C[i]=b[1];moved+=1
  z[f'C{l}']=C.astype(np.int32);print(f'{name} level {l}: {moved} of {len(F)} triangles moved to nearer paint')
 np.savez_compressed(f'cast/{name}.npz',**z)
def divide(name,cuts):
 """Cuts the flat patches of a finished casting along planes, so that long or U-shaped ones lie closer together on the sheet. The body stays one piece: both neighbours get the same new corners.
 cuts: [((nx,ny,nz), distance), ...], for a door frame its two inner corners and the middle of the posts."""
 z=dict(np.load(f'cast/{name}.npz'));out={};R=z['R'];ids={};M=[]
 for l in range(4):
  V=z[f'V{l}'].astype(float);F=z[f'F{l}'];C=z[f'C{l}']
  for n,d in cuts:
   h=V@unit(n)-d;h=np.where(np.abs(h)<.02,0,h);V=list(V);mid={};G=[];K=[]
   def at(a,b):
    k=(min(a,b),max(a,b))
    if k not in mid:t=h[a]/(h[a]-h[b]);mid[k]=len(V);V.append(V[a]+(V[b]-V[a])*t)
    return mid[k]
   for f,c in zip(F,C):
    q=h[f]
    if (q>=0).all() or (q<=0).all():G.append(f);K.append(c);continue
    up,dn=[],[]
    for i in range(3):
     a,b=int(f[i]),int(f[(i+1)%3])
     if h[a]>=0:up.append(a)
     if h[a]<=0:dn.append(a)
     if h[a]*h[b]<0:m=at(a,b);up.append(m);dn.append(m)
    for P in(up,dn):
     for i in range(1,len(P)-1):G.append((P[0],P[i],P[i+1]));K.append(c)
   V=np.array(V);F=np.array(G);C=np.array(K)
  side=np.zeros(len(F),int);m=V[F].mean(1)
  for i,(n,d) in enumerate(cuts):side+=(m@unit(n)>d)*(1<<i)
  key=C.astype(np.int64)*(1<<len(cuts))+side
  if l==0:M=np.unique(key)
  bad=~np.isin(key,M) if l else np.zeros(len(key),bool)
  if l==0:near=(side.copy(),key.copy(),m.copy(),normals(V,F)[0])
  if bad.any(): # a patch the closest level does not have there: the nearest one on the same side of the cuts that faces the same way
   nn=normals(V,F)[0]
   for i in np.flatnonzero(bad):
    e=np.linalg.norm(near[2]-m[i],axis=1)+400*(1-near[3]@nn[i])+1e6*(near[0]!=side[i]);key[i]=near[1][e.argmin()]
  out[f'V{l}'],out[f'F{l}'],out[f'C{l}']=V.astype(np.float32),F.astype(np.int32),np.searchsorted(M,key).astype(np.int32)
 V,F,C=out['V0'].astype(float),out['F0'],out['C0'];R2=np.array([R[k>>len(cuts)] for k in M]);uv=[V[np.unique(F[C==i])]@R2[i].T for i in range(len(M))];out.update(R=R2,lo=np.array([u.min(0) for u in uv]),hi=np.array([u.max(0) for u in uv]));np.savez_compressed(f'cast/{name}.npz',**out);print(name,'divided:',len(M),'patches,',[len(out[f'F{l}']) for l in range(4)],'triangles')
def shot(meshes,out,cam,focus,f,size,bg='white',up=(0,0,1)):
 "Picture through a pinhole camera. meshes: [(V,F,color)]; f = pixels per unit of distance."
 import pyvista as pv
 p=pv.Plotter(off_screen=True,window_size=size);p.set_background(bg)
 for V,F,c in meshes:p.add_mesh(pv.PolyData(np.asarray(V,float),np.c_[np.full(len(F),3),F].ravel()),color=c,smooth_shading=True,split_sharp_edges=True,feature_angle=35,specular=.5,specular_power=18)
 p.remove_all_lights();[p.add_light(pv.Light(position=q,intensity=i,light_type='camera light')) for q,i in(((-1.2,1.6,.6),.75),((1.5,.4,.8),.35),((0,-1.4,.7),.25))]
 p.camera.position=cam;p.camera.focal_point=focus;p.camera.up=up;p.camera.view_angle=float(np.degrees(2*np.arctan(size[1]/2/f)));p.camera.clipping_range=(10,6000);p.screenshot(out);p.close()
def test():
 "A soft lump with screw holes: simplified whole its holes come out crooked, made by save() they are even."
 import sys,tempfile,os;sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'checks'));import round_check
 C=Cast((-62,-42,-14),(62,42,46),1.2);C.add(cap((-36,0,6),(36,6,10),17,13),0);C.add(box((0,0,-4),(56,36,6),3),8)
 P=[(x,y) for x in(-46,0,46) for y in(-28,28)]
 for x,y in P:C.add(cyl((x,y,-8),(x,y,12),8,.8),3)
 for x,y in P:C.cut(cyl((x,y,-20),(x,y,20),4.2,.2),.3)
 here=os.getcwd()
 with tempfile.TemporaryDirectory() as t:
  os.chdir(t)
  try:
   V,F=lower(C,*C.mesh(),1000);np.savez('whole.npz',V0=V,F0=F);bad,_=round_check.check('whole.npz');assert bad,'holes simplified with the body should come out crooked'
   L=save('lump',C,(2000,900,300,100),report=False);bad,n=round_check.check('cast/lump.npz');assert not bad and n>=12,(bad,n);assert len(L[0][1])<=2100,len(L[0][1])
  finally:os.chdir(here)
 print(f'castings: {n} round edges even at {len(L[0][1])} triangles')
if __name__=='__main__':
 import sys
 if '--test' in sys.argv:
  try:import pyvista
  except ImportError:print('castings: not tested, pyvista is not installed');sys.exit()
  sys.path.insert(0,str(Path(__file__).parent));import settings
  if settings.blender():test()
  else:print('castings: not tested, Blender not found')
