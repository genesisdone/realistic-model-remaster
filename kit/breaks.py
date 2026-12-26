"""breaks.py : broken edges and cracks as they really look. A chip is never a straight cut with a few corners: it is made of several shells that overlap, its outline is ragged, stones stand out of concrete, and fine cracks run from it.
The same numbers make the shape (with kit/cast.py) and the fine relief (in paint.py), so the picture and the body agree.
  cast script:  from breaks import *;  B=[Break((670,-59,900),(0,0,1),(1,0,0),(0,1,0),half=140,reach=44,seed=3)]
                for b in B:C.cut(b.tool(),0)
  paint.py:     w=broken(p,B)      w.on where the surface is broken (0-1), w.mm its true height in millimetres, w.stone, w.rim, w.deep;   slope=relief(p,w.mm)
                c=crack(p,Crack(...))   c.on, c.mm, c.lip
Millimetres, the model's own axes."""
import numpy as np
from scipy.ndimage import map_coordinates,gaussian_filter
from scipy.spatial import cKDTree
unit=lambda a:np.asarray(a,float)/max(1e-9,np.linalg.norm(a))
def noise2(shape,mm,seed,step=1.):
 "Soft noise of about mm size on a grid, spread 1."
 g=np.random.default_rng(seed);k=max(mm/step/2.2,.5);n=[int(np.ceil(a/k))+6 for a in shape];a=gaussian_filter(g.standard_normal(n),.8);a/=a.std();y,x=np.mgrid[:shape[0],:shape[1]];return map_coordinates(a,[y/k+2,x/k+2],order=3)
class Break:
 """A piece broken off. o: middle of it on the edge, t: along the edge, a and b: into the body from the two faces that meet there (b=None: a flake out of one flat face, a into the body).
 half: half its length, reach: how far it goes into both faces (for a flake: its half width), deep: for a flake. kind: 'concrete' (stones, sand), 'plaster' (fine and flat), 'stone', 'wood', 'glass' (smooth shells)."""
 def __init__(s,o,t,a,b=None,half=80,reach=30,seed=0,kind='concrete',deep=None,shells=None,step=1.,thin=1.):
  s.o=np.array(o,float);s.t=unit(t);s.a=unit(a);s.flake=b is None;s.b=np.cross(s.t,s.a) if s.flake else unit(b);s.half,s.reach,s.kind,s.step=half,reach,kind,step;s.deep=deep or (reach*.32 if s.flake else reach*.72)
  s.q=s.a if s.flake else unit(s.a+s.b);s.w=s.b if s.flake else unit(s.a-s.b);g=np.random.default_rng(seed);W=reach*(1.25 if s.flake else .95);s.S,s.W=half*1.12+4,W+4
  ns,nw=int(2*s.S/step)+1,int(2*s.W/step)+1;S,Q=np.meshgrid(np.arange(ns)*step-s.S,np.arange(nw)*step-s.W,indexing='ij');T=np.full(S.shape,-9.);ownr=np.zeros(S.shape,int);n=shells or max(3,int(half/reach*2.6)+2)
  j1,j2=noise2(S.shape,max(9,reach*.45),seed+11,step),noise2(S.shape,max(9,reach*.45),seed+12,step);S1,Q1=S+j1*reach*.07,Q+j2*reach*.07
  for k in range(n): # shells: shallow curved scoops, each with its own middle, tilt and depth; where two meet a ridge stays
   f=(k+.5)/n*2-1;c=f*half*.86+g.normal(0,half*.07);e=np.sqrt(max(.12,1-abs(f)**3.2));ra=max(half*g.uniform(.24,.46),reach*.55)*(.62+.38*e);ra=min(ra,half*1.03-abs(c)) if half*1.03-abs(c)>reach*.22 else reach*.22;rb=reach*g.uniform(.8,1.15)*(.55+.45*e)*(1 if s.flake else 1.3);d=s.deep*g.uniform(.66,1.)*(.4+.6*e);cw=g.normal(0,reach*.13);tl=g.normal(0,.10,2)
   r=((S1-c)/ra)**2+((Q1-cw)/rb)**2;z=d*np.where(r<1,1-.42*r-.58*np.clip(r,0,1)**5,-9)+tl[0]*(S-c)+tl[1]*(Q-cw);z=np.where(r<1,z,-9.);u=z>T;T=np.where(u,z,T);ownr[u]=k+1
  cut=T>-5;soft=np.minimum(1,reach/26);fine={'concrete':1.,'plaster':.35,'stone':.7,'wood':.5,'glass':.06}[kind]*soft
  T=np.where(cut,T+fine*(2.3*noise2(S.shape,30,seed+1,step)+1.25*noise2(S.shape,11,seed+2,step)+.55*noise2(S.shape,4.5,seed+3,step)),T);s.st=np.zeros(S.shape,'f')
  if kind in('concrete','stone') and reach>9: # stones of the mix: round ones that stand out, and the empty beds of others
   area=4*s.S*s.W;m=max(4,int(area/150));xy=np.c_[g.uniform(-s.S,s.S,m),g.uniform(-s.W,s.W,m)];R=np.clip(g.lognormal(np.log(6.2),.38,m),3.2,12.5)*thin;kt=cKDTree(xy);dd,ii=kt.query(np.c_[S.ravel(),Q.ravel()],k=3);el=g.uniform(.72,1.,m);an=g.uniform(0,3.1,m);bump=np.zeros(S.size);lab=np.zeros(S.size)
   for c in range(3):
    i=ii[:,c];x,y=S.ravel()-xy[i,0],Q.ravel()-xy[i,1];X=x*np.cos(an[i])+y*np.sin(an[i]);Y=(-x*np.sin(an[i])+y*np.cos(an[i]))/el[i];rr=(X*X+Y*Y)/R[i]**2;h=np.where(rr<1,np.sqrt(np.clip(1-rr,0,1)),0);kindof=i%5;h=h*R[i]*np.where(kindof<3,.52,np.where(kindof==3,-.36,.0));t=np.abs(h)>np.abs(bump);bump=np.where(t,h,bump);lab=np.where(t,(i%97+1)*(kindof<3),lab)
   T=np.where(cut,T-bump.reshape(S.shape)*soft,T);s.st=(lab.reshape(S.shape)*cut).astype('f')
  s.T=T.astype('f');s.cut=cut
 def _uv(s,X,Y,Z):
  dot=lambda d:sum((c-o)*np.float32(k) for c,o,k in zip((X,Y,Z),s.o,d));return dot(s.t),dot(s.w),dot(s.q)
 def look(s,X,Y,Z,order=1,img=None,cval=-9.):
  a,w,q=_=s._uv(X,Y,Z);a,w,q=np.broadcast_arrays(a,w,q);c=np.stack([(a+s.S).ravel()/s.step,(w+s.W).ravel()/s.step]);return map_coordinates(s.T if img is None else img,c,order=order,mode='constant',cval=cval).reshape(q.shape),q
 def tool(s):
  "For Cast.cut."
  r=s.S+2;R=s.W*(1.6)+s.deep+8;lo=s.o-np.abs(s.t)*r-(1-np.abs(s.t))*R;hi=s.o+np.abs(s.t)*r+(1-np.abs(s.t))*R
  def f(P):T,q=s.look(*P);return ((q-T)*.72).astype(np.float32)
  return f,(lo,hi)
class got:pass
def broken(p,B,edge=.9):
 "What the breaks do at every point of a painted piece."
 o=got();o.on=np.zeros(p.shape,'f');o.mm=np.zeros(p.shape,'f');o.stone=np.zeros(p.shape,'f');o.rim=np.zeros(p.shape,'f');o.deep=np.zeros(p.shape,'f')
 for b in B:
  d=np.abs(p.x-b.o[0])+np.abs(p.y-b.o[1])+np.abs(p.z-b.o[2]);m=d<1.8*(b.S+b.W+b.deep)+20
  if not m.any():continue
  T,q=b.look(p.x[m],p.y[m],p.z[m]);h=q-T;on=np.clip((edge+1.2-h)/1.2,0,1)*(T>-5);k=on>o.on[m];put=lambda a,v:a.__setitem__(m,np.where(k,v,a[m]))
  put(o.mm,np.clip(h,-9,6)*on);put(o.stone,b.look(p.x[m],p.y[m],p.z[m],0,b.st,0)[0]*(on>.5));put(o.deep,np.clip(q/max(b.deep,1),0,1));o.rim[m]=np.maximum(o.rim[m],np.exp(-(np.maximum(h-edge,0)/5.)**2)*(T>-8.9)*(1-on));put(o.on,on)
 return o
def relief(p,mm):
 "Slopes for the normal map from a true height in millimetres."
 import cv2 as cv
 h=cv.GaussianBlur(np.asarray(mm,'f'),(0,0),.55);dy,dx=np.gradient(h);k=p.s;return np.clip(np.dstack([-dx*k,dy*k]),-2.2,2.2)
class Crack:
 """A crack right through a bar or a wall: it lies on a ragged surface across the direction t, so it runs on round the corners. o: a point of it, t: along the bar, u and v: across. wide: mm at its widest, start and end along u where it begins and dies out. lean: how much it slants."""
 def __init__(s,o,t,u,v,wide=1.4,start=-60,end=70,seed=0,rough=9.,lean=.15,arms=2):
  s.o,s.t,s.u,s.v=np.array(o,float),unit(t),unit(u),unit(v);s.wide,s.st,s.en=wide,start,end;g=np.random.default_rng(seed);s.L=abs(end-start)+80;n=int(s.L*2);s.m=(start+end)/2;y,x=np.mgrid[:161,:n];z=sum(a*noise2((161,n),k,seed+i,.5 if i>-1 else 1) for i,(k,a) in enumerate(((60,rough),(20,rough*.36),(7,rough*.15),(2.6,rough*.05))));s.Z=(z+lean*(x/2-s.L/2)).astype('f')
  s.arms=[(g.uniform(.25,.75),g.choice((-1,1))*g.uniform(.45,1.1),g.uniform(.25,.5),seed+50+i) for i in range(arms)]
  s.A=[]
  for f,k,l,sd in s.arms:
   x0=int(f*n);e=np.clip(np.arange(n)-x0,0,None)/2.;w=noise2((3,n),14,sd,.5)[1]*2.2+noise2((3,n),4,sd+1,.5)[1]*.7;s.A.append((x0/2-s.L/2,(s.Z+(k*e+w*np.minimum(1,e/8))[None]).astype('f'),l*s.L))
def crack(p,C):
 "C: one Crack or a list."
 o=got();o.on=np.zeros(p.shape,'f');o.mm=np.zeros(p.shape,'f');o.lip=np.zeros(p.shape,'f')
 for c in(C if isinstance(C,(list,tuple)) else [C]):
  X=[p.x-c.o[0],p.y-c.o[1],p.z-c.o[2]];dot=lambda d:X[0]*d[0]+X[1]*d[1]+X[2]*d[2];a=dot(c.t);m=np.abs(a)<c.L*.9+40
  if not m.any():continue
  u,v=dot(c.u)[m]-c.m,dot(c.v)[m];a=a[m];xy=[np.clip(v/2+80,0,160),np.clip((u+c.L/2)*2,0,c.Z.shape[1]-1)];lo,hi=sorted((c.st-c.m,c.en-c.m));sg=1 if c.en>c.st else -1
  def one(Z,a0,a1,wide):
   z=map_coordinates(Z,xy,order=1);gx=np.gradient(Z,.5,axis=1);sl=map_coordinates(gx,xy,order=1);d=np.abs(a-z)/np.sqrt(1+sl**2);f=np.clip((u-a0)/(a1-a0),0,1);w=wide*np.clip(1-f,0,1)**.7*(f<1)*(f>0)*(.78+.14*np.sin(u*.11+a0)+.08*np.sin(u*.27+2.1*a0));w=np.maximum(w,0);px=.5/max(p.s,.2);cov=np.clip((w/2+px-d)/(2*px),0,1)*np.minimum(1,w/(2*px)+.0);return cov,-np.minimum(4*w,3.5)*np.exp(-(d/np.maximum(w*.8,px))**2)*(w>.05),np.exp(-(d/np.maximum(2.6*w,.01))**2)*(w>.15)
  R=[one(c.Z,c.st-c.m,c.en-c.m,c.wide)]+[one(Z,x0,x0+sg*l,c.wide*.55) for x0,Z,l in c.A]
  for on,mm,lip in R:o.on[m]=np.maximum(o.on[m],on);o.mm[m]=np.minimum(o.mm[m],mm);o.lip[m]=np.maximum(o.lip[m],lip)
 return o

def test():
 "The painted break has to lie where the shape is cut, with stones and depth; a crack has to thin out and end."
 y,x=np.mgrid[:320,:320]/4.-40;p=got();p.shape=x.shape;p.x,p.z=x.astype('f'),y.astype('f');p.y=np.zeros(x.shape,'f');p.s=4.
 c=crack(p,Crack((0,0,0),(1,0,0),(0,0,1),(0,1,0),wide=2.,start=-34,end=20,seed=2,arms=0));w=(c.on>.5).sum(1)
 assert w[30:60].mean()>w[200:225].mean() and not w[270:].any(),'a crack gets thinner and ends'
 d=crack(p,Crack((0,0,0),(.7071,0,-.7071),(.7071,0,.7071),(0,1,0),wide=1.2,start=-40,end=40,seed=5,arms=0)).on;q_=np.array([np.diagonal(d,k)[::-1].max() if 0 else np.diagonal(d[:,::-1],k).max() for k in range(-90,40)]);k_=np.array([np.diagonal(d,k).max() for k in range(-90,40)]);z=max((q_,k_),key=lambda v:(v>.1).mean());assert z[z>.1].min()>.3*np.median(z) and np.abs(np.diff(z)).max()<.45,'a slanting crack is one line, not a row of stitches'
 assert len(set(c.on.argmax(1)[30:190].tolist()))>10,'a crack is no straight line'
 b=Break((0,0,0),(0,0,1),(0,1,0),half=24,reach=14,seed=3,deep=6);assert callable(b.tool()[0] if isinstance(b.tool(),tuple) else b.tool())
 p.y=np.full(x.shape,2.5,'f');q=broken(p,[b]);m=q.on>.5;far=np.hypot(x,y)>39
 assert .02<m.mean()<.6 and not m[far].any(),'the break stays where it was put'
 e=[np.where(r)[0].min() for r in m if r.sum()>8];assert np.std(np.diff(e))>.4,'its outline is ragged'
 assert np.abs(relief(p,q.mm+c.mm)).max()>.3,'the light has nothing to catch'
 print(f'breaks: {m.sum()} px laid bare, ragged; a crack wanders, thins out and ends')
if __name__=='__main__':test()
