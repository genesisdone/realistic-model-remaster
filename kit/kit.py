"""Shared shape toolkit, in millimetres. Used by every model folder that holds model.json and shape.py. Every surface is sampled once, finely. A detail level only keeps
fewer of those samples (as many as its tolerance needs), so all four levels share one texture sheet."""
import numpy as np,json,os
from math import sin,cos,pi,radians
from contextlib import contextmanager
from pathlib import Path
from mathutils.geometry import tessellate_polygon
D=Path('.').resolve();CFG=json.loads((D/'model.json').read_text(encoding='utf8'));SCALE=float(os.environ.get('REMASTER_SCALE',1));SHEETS={k:int(v*SCALE) for k,v in CFG['sheets'].items()};M0=next(iter(SHEETS));TOL=tuple(CFG.get('tolerance',(.3,1.1,3.2,8.)))
A=lambda *q:np.array(q,float);unit=lambda a:a/max(1e-9,np.linalg.norm(a))
STAMPS=[] # small fasteners: painted flat on what they sit on, for the farthest level that no longer builds them
LATER={} # parts that reuse the texture place of an earlier one
NEAR_LO={} # where the flat pieces of the closest level begin
def start(l):
 global lod,V,F,U,S,isl,parts,cur
 LATER.clear();STAMPS.clear()
 lod=l;V=[];F=[];U=[];S=[];isl={};parts=[];cur=None
@contextmanager
def part(name,upto=3,orient=True,share=None,face=None):
 """One closed piece. Its corners are joined and its faces turned outward when it ends (flat pieces turn toward `face`). upto is the last level that keeps it, but every piece stays at least until the second far level: only simpler, never gone."""
 global cur
 if share is None and CFG.get('share'):share=next((q for q in CFG['share'] if name.startswith(q)),None)
 cur=dict(name=name,on=lod<=max(upto,CFG.get('keep',2)),v=[],f=[],share=share or name,face=face);yield
 if (cur['on'] or seen_far(cur['v'])) and cur['f']:close_part(orient)
 cur=None
def seen_far(v):
 """model.json "farthest": mm. A piece whose two longest sides make a patch this big stays in the farthest level as well."""
 if not CFG.get('farthest') or not v:return False
 e=np.sort(np.ptp(np.array(v,float),axis=0));return float(np.sqrt(e[1]*e[2]))>=CFG['farthest']
def close_part(orient):
 P=np.array(cur['v']);k,first,inv=np.unique(np.round(P,2),axis=0,return_index=True,return_inverse=True);inv=inv.ravel();P=P[first];faces=[]
 for ids,uv,i in cur['f']:
  q=[int(inv[a]) for a in ids];keep=[j for j in range(len(q)) if q[j]!=q[j-1]];q=[q[j] for j in keep];uv=[uv[j] for j in keep]
  if len(set(q))==len(q)>=3 and np.linalg.norm(np.cross(P[q[1]]-P[q[0]],P[q[2]]-P[q[0]]))+np.linalg.norm(np.cross(P[q[-1]]-P[q[0]],P[q[-2]]-P[q[0]]))>1e-5:faces.append([q,uv,i])
 if orient:
  edge={}
  for n,(q,_,_) in enumerate(faces):
   for a,b in zip(q,q[1:]+q[:1]):edge.setdefault((min(a,b),max(a,b)),[]).append((n,a<b))
  seen=[None]*len(faces)
  for s in range(len(faces)):
   if seen[s] is not None:continue
   seen[s]=False;todo=[s];grp=[s]
   while todo:
    n=todo.pop();q=faces[n][0]
    for a,b in zip(q,q[1:]+q[:1]):
     e=edge[min(a,b),max(a,b)]
     if len(e)!=2:continue
     (o,d),=[x for x in e if x[0]!=n] or [(n,None)]
     if d is None or seen[o] is not None:continue
     seen[o]=seen[n]^(d==(a<b));todo.append(o);grp.append(o)
   vol=0;c=P[[a for n in grp for a in faces[n][0]]].mean(0)
   for n in grp:
    q=faces[n][0]
    for j in range(1,len(q)-1):vol+=(-1 if seen[n] else 1)*np.dot(P[q[0]]-c,np.cross(P[q[j]]-c,P[q[j+1]]-c))
   if cur['face'] is not None:
    nn=sum((-1 if seen[n] else 1)*np.cross(P[faces[n][0][j]]-P[faces[n][0][0]],P[faces[n][0][j+1]]-P[faces[n][0][0]]) for n in grp for j in range(1,len(faces[n][0])-1));vol=float(np.dot(nn,cur['face']))
   for n in grp:
    if seen[n]^(vol<0):faces[n][0]=faces[n][0][::-1];faces[n][1]=faces[n][1][::-1]
 b=len(V);V.extend(P.tolist());parts.append((cur['name'],b,len(V)))
 for q,uv,i in faces:F.append([b+a for a in q]);U.append(uv);S.append(i)
def island(name,w,h,kind,grain,dens,mat):
 key=cur['share']+'/'+name
 if key in isl:
  assert cur['share']!=cur['name'] and isl[key]['part']!=cur['name'],key;LATER[cur['name']]=cur['share'];return key
 dens*={'dark':.62,**CFG.get('density',{})}.get(kind,1)
 isl[key]=dict(w=float(w),h=float(h),kind=kind,grain=grain,dens=dens,mat=mat,part=cur['name']);return key
def add(P,faces,uv,key):
 b=len(cur['v']);cur['v'].extend(np.asarray(P).tolist())
 for q in faces:cur['f'].append(([b+a for a in q],[tuple(uv[a]) for a in q],key))
def thin(P,tol):
 """Which rows of P (rows, columns, 3) must stay so the rest lie within tol of straight lines."""
 n=len(P);keep={0,n-1};stack=[(0,n-1)]
 while stack:
  i,j=stack.pop()
  if j-i<2:continue
  a,b=P[i],P[j];d=b-a;l=(d*d).sum(-1);q=P[i+1:j]-a;t=np.clip((q*d).sum(-1)/np.maximum(l,1e-9),0,1);e=np.linalg.norm(q-t[...,None]*d,axis=-1).max(1);k=int(e.argmax())
  if e[k]>tol:keep.add(i+1+k);stack+=[(i,i+1+k),(i+1+k,j)]
 return np.array(sorted(keep))
def sheet(name,kind,P,mat=M0,tol=1.,grain='v',dens=1.,least=(2,2),flat=None,rows=None,cols=None,split=(),even=False):
 """P is (rows, columns, 3). Texture follows real lengths. flat gives planar texture places instead.
 even gives every row the same places along it, so soft corners do not lean the texture over."""
 P=np.asarray(P,float);du=np.linalg.norm(np.diff(P,axis=1),axis=2);cu=np.concatenate([np.zeros((len(P),1)),du.cumsum(1)],1);full=cu[:,-1].max();x=cu-cu[:,-1:]/2+full/2
 y=np.concatenate([[0],np.linalg.norm(np.diff(P,axis=0),axis=2).mean(1).cumsum()]);y=np.repeat(y[:,None],P.shape[1],1);yc=np.concatenate([np.zeros((1,P.shape[1])),np.linalg.norm(np.diff(P,axis=0),axis=2).cumsum(0)])
 if even:x=np.repeat(x.mean(0)[None],len(P),0);yc=y
 if flat is not None:x,y=flat[...,0]-flat[...,0].min(),flat[...,1]-flat[...,1].min()
 key=cur['share']+'/'+name;old=key in isl;r=thin(P,TOL[lod]*tol);c=thin(P.transpose(1,0,2),TOL[lod]*tol)
 if rows is not None:r=np.array(rows)
 if cols is not None:c=np.array(cols)
 for n,k in((least[0],'r'),(least[1],'c')):
  q=r if k=='r' else c;m=len(P) if k=='r' else P.shape[1]
  if len(q)<n:q=np.unique(np.rint(np.linspace(0,m-1,n)).astype(int))
  if k=='r':r=q
  else:c=q
 if not old:isl.pop(key,None)
 # long strips are cut into shorter islands so one of them never sets the scale of the whole sheet
 def cuts(k,at,Q,split=()):
  m=max(1,int(np.ceil(at[-1]*dens/globals().get('PIECE',430)))) # a shape may set PIECE (mm): longer pieces, fewer rings on long straight tubes
  if (m<2 and not len(split)) or flat is not None:return k,[(0,len(k)-1)]
  far=thin(Q,TOL[3]);far=far if len(far)>2*m else np.arange(len(at));e=sorted({int(far[np.abs(at[far]-at[-1]*i/m).argmin()]) for i in range(1,m)});e=[v for i,v in enumerate(e) if at[v]-at[e[i-1] if i else 0]>.1*at[-1]/m];e=sorted({*e,*map(int,split)}-{0,len(at)-1});z=len(at)-1;k=np.unique([v for v in map(int,k) if v in(0,z) or lod<1 or all(abs(at[v]-at[u])>2.2*TOL[lod] for u in[0,*e,z])]+[0,z]+list(e)).astype(int);q=[0]+[int(np.searchsorted(k,v)) for v in e]+[len(k)-1];return k,list(zip(q,q[1:]))
 r,cr=cuts(r,y[:,0],P);c,cc=cuts(c,x[np.ptp(x,1).argmax()]-x[np.ptp(x,1).argmax()].min(),P.transpose(1,0,2),split)
 for a,(r0,r1) in enumerate(cr):
  for b,(c0,c1) in enumerate(cc):
   rr,kk=r[r0:r1+1],c[c0:c1+1];w=len(kk);f=np.s_[rr[0] if len(cr)>1 else 0:rr[-1]+1 if len(cr)>1 else len(P),kk[0] if len(cc)>1 else 0:kk[-1]+1 if len(cc)>1 else P.shape[1]];xb=x[f];xb=xb-(xb[:,:1]+xb[:,-1:])/2 if len(cc)>1 else xb;yb=yc[f]-(yc[f][:1]+yc[f][-1:])/2 if len(cr)>1 and flat is None and np.ptp(yc[f][-1]-yc[f][0])<.15*np.ptp(y[f]) else y[f];r_=rr-(rr[0] if len(cr)>1 else 0);k_=kk-(kk[0] if len(cc)>1 else 0);X,Y=xb[np.ix_(r_,k_)],yb[np.ix_(r_,k_)];o=(xb.min(),yb.min());k2=island(f'{name}.{a}.{b}' if len(cr)+len(cc)>2 else name,np.ptp(xb),np.ptp(yb),kind,grain,dens,mat)
   if len(cr)+len(cc)>2 and 'root' not in isl[k2]:isl[k2].update(root=key,at=(float(x[f][0,0]),float(yc[f][0,0])),span=(float(np.ptp(x)),float(np.ptp(y)))) # where this piece sits on the whole panel, so its scans carry on across the cut
   add(P[np.ix_(rr,kk)].reshape(-1,3),[(i*w+j,i*w+j+1,i*w+w+j+1,i*w+w+j) for i in range(len(rr)-1) for j in range(w-1)],np.stack([X-o[0],Y-o[1]],-1).reshape(-1,2),k2)
 return r,c
def poly(name,kind,P,uv,holes=(),mat=M0,grain='u',dens=1.):
 """A flat face with holes. P is a loop of points (already thinned), uv their flat places in millimetres."""
 L=[np.asarray(P,float)]+[np.asarray(h,float) for h,_ in holes];T=[np.asarray(uv,float)]+[np.asarray(t,float) for _,t in holes];lo=T[0].min(0);hi=T[0].max(0);_k=cur['share']+'/'+name;T0=T
 if not lod:NEAR_LO.setdefault(_k,(lo,hi))
 elif _k in NEAR_LO and (lo>=NEAR_LO[_k][0]*1.1-NEAR_LO[_k][1]*.1-1).all() and (hi<=NEAR_LO[_k][1]*1.1-NEAR_LO[_k][0]*.1+1).all():lo,hi=NEAR_LO[_k];T=[np.clip(t,lo,hi) for t in T] if len(T)<2 else T # a far outline with fewer corners is smaller: its picture stays where the closest level has it
 key=island(name,*(hi-lo),kind,grain,dens,mat);from mathutils import Vector
 if len(T)>1 and 'holes' not in isl[key]:isl[key]['holes']=[(t-lo).round(3).tolist() for t in T[1:]] # far levels close them: the painter shows them as dark openings
 tri=tessellate_polygon([[Vector((*t,0)) for t in q] for q in T0]);W_=np.concatenate(T0);cr=lambda t:(W_[t[1]]-W_[t[0]])[0]*(W_[t[2]]-W_[t[0]])[1]-(W_[t[1]]-W_[t[0]])[1]*(W_[t[2]]-W_[t[0]])[0];tri=[t if cr(t)>=0 else t[::-1] for t in map(tuple,tri)];add(np.concatenate(L),tri,np.concatenate(T)-lo,key)
def ring(w,h,r,n=8):
 """Rounded rectangle, closed (last point repeats the first), starting at its first corner."""
 r=min(r,w/2-1e-3,h/2-1e-3);p=[(0,-h/2)]
 for k,(i,j) in enumerate(((1,-1),(1,1),(-1,1),(-1,-1))):p+=[(i*(w/2-r)+r*sin(t),j*(h/2-r)-r*cos(t)) for t in np.linspace(k*pi/2,(k+1)*pi/2,n+1)] if r>.01 else [(i*w/2,j*h/2)]
 return np.array(p[1:]+p[:2])
def rounded(pts,rad,n=10):
 """Polygon with its corners rounded. Closed, starting at the SECOND corner given: a plain box for the far levels starts there too (square(pts))."""
 pts=[A(*p) for p in pts];o=[(pts[0]+pts[1])/2]
 for i in range(1,len(pts)+1):
  p=pts[i%len(pts)];a=unit(pts[i-1]-p);b=unit(pts[(i+1)%len(pts)]-p);r=rad[i%len(pts)];h=np.arccos(np.clip(a@b,-1,1))/2;d=r/np.tan(h);c=p+unit(a+b)*r/sin(h);s=p+a*d-c;e=p+b*d-c;w=np.arccos(np.clip(s@e/(r*r),-1,1))
  o+=[c+(s*sin((1-t)*w)+e*sin(t*w))/sin(w) for t in np.linspace(0,1,n+1)]
 return np.array(o[1:]+o[:2])
def square(pts):pts=[A(*p) for p in pts];return np.array(pts[1:]+pts[:2]) # the same outline as rounded(), with sharp corners
def inset(L,d):
 """Closed loop moved inward by d (outward if negative)."""
 q=L[:-1];a=np.roll(q,1,0);b=np.roll(q,-1,0);e=lambda v:v/np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-9);n=lambda v:np.stack([-v[:,1],v[:,0]],1);s=1 if (q[:,0]*b[:,1]-b[:,0]*q[:,1]).sum()>0 else -1
 n1,n2=n(e(q-a)),n(e(b-q));m=n1+n2;m/=np.maximum((m*m).sum(1,keepdims=True)/2,.2);o=q+s*d*m;return np.vstack([o,o[:1]])
class Fr:
 """A place to build in: origin and three directions."""
 def __init__(s,o=(0,0,0),x=(1,0,0),y=(0,1,0)):s.o=A(*o);s.x=unit(A(*x));y=A(*y);s.z=unit(np.cross(s.x,y));s.y=np.cross(s.z,s.x)
 def __call__(s,a,b,c=0.):a,b,c=np.broadcast_arrays(np.asarray(a,float),b,c);return s.o+a[...,None]*s.x+b[...,None]*s.y+c[...,None]*s.z
 def at(s,a=0,b=0,c=0,turn=0):t=radians(turn);return Fr(s(a,b,c),s.x*cos(t)+s.y*sin(t),-s.x*sin(t)+s.y*cos(t))
W=Fr()
def along(name,kind,sec,path,right,caps=True,scale=None,grain='v',tol=1.,least=(2,3),dens=1.,mat=M0):
 """Closed section carried along a path. right is the section's first direction (one, or one per point). Corners are mitred."""
 path=np.asarray(path,float);n=len(path);R=np.broadcast_to(np.asarray(right,float),(n,3));rows=[]
 for i in range(n):
  a=unit(path[i]-path[i-1]) if i else unit(path[1]-path[0]);b=unit(path[i+1]-path[i]) if i<n-1 else a;t=unit(a+b);x=unit(R[i]-a*(R[i]@a));y=np.cross(a,x);k=np.array(sec if scale is None else scale(i,sec));q=k[:,:1]*x+k[:,1:2]*y
  q=q-(q@t)[:,None]*a/max(.2,a@t);rows.append(path[i]+q)
 rows=np.array(rows);r,c=sheet(name,kind,rows,mat,tol,grain,dens,least,even=True)
 for i,m in((0,'a'),(n-1,'b')):
  if caps:k=np.array(sec if scale is None else scale(i,sec))[c[:-1]];poly(name+'_'+m,kind,rows[i][c[:-1]],k,mat=mat,dens=dens*.8)
def turn(name,kind,prof,fr=W,n=48,grain='u',tol=1.,least=8,start=0.,shape=None,dens=1.,cap=False):
 """Turned part: prof is (radius, height) pairs. Flat stretches get round texture islands, walls get strips."""
 pr=np.array(prof,float)
 if not shape:n=next(k_ for k_ in (12,16,24,32,48,64) if pr[:,0].max()*(1-cos(pi/k_))<=TOL[0]*max(tol,.8) or k_==64) # as few sides as the size needs; every count halves cleanly farther away
 th=np.linspace(0,2*pi,n+1)+start;d=np.diff(pr,axis=0);disc=np.abs(d[:,0])>np.abs(d[:,1])*1.2;i=0;k=0;big=pr[:,0].max()
 # every level keeps an even share of the same sides: as few as its size error allows
 low=(10,8 if big>6 else 6,6 if big>4 else 4,5)[lod] # pins and lamps a few millimetres wide need fewer
 if shape:step=max(k_ for k_ in range(1,(1,2,4,8)[lod]+1) if n%k_==0)
 else:step=max([k_ for k_ in range(1,n//low+1) if n%k_==0 and big*(1-cos(pi*k_/n))<=TOL[lod]*tol] or [1])
 keep=np.arange(0,n+1,step)
 if lod: # farther away: the whole outline is thinned at once, and what is left wears the paint of the stretch it stands for. Pass the same outline at every level.
  runs=[]
  while i<len(d):
   j=i
   while j<len(d) and disc[j]==disc[i]:j+=1
   runs.append((i,j));i=j
  L=np.concatenate([[0],np.hypot(*d.T).cumsum()]);R=thin(np.dstack([pr[:,:1],pr[:,1:]]),TOL[lod]*tol).tolist();R=sorted(set(R)|{q for q,e_,m_,g in((runs[0][1],0,R[1],0),(runs[-1][0],-1,R[-2],-1)) if disc[runs[g][0]] and pr[e_,0]<1e-6 and pr[q,0]>.3*big and abs(pr[m_,1]-pr[e_,1])>.35*big});seg=[] # a blunt end stays blunt, never a cone
  for u,v in zip(R,R[1:]):
   g=max(range(len(runs)),key=lambda q:min(L[v],L[runs[q][1]])-max(L[u],L[runs[q][0]]))
   if seg and seg[-1][0]==g:seg[-1][1].append(v)
   else:seg.append((g,[u,v]))
  for e_,(g,R_) in enumerate(seg):
   i,j=runs[g];q=pr[i:j+1];f_=lambda r:np.array([r*(shape(t,r) if shape else 1) for t in th[keep]]);a=np.array([f_(pr[u,0]) for u in R_]);T_=th[keep];P=fr(a*np.cos(T_),a*np.sin(T_),pr[R_,1:2]);w=len(keep)
   if disc[i]:
    b=np.array([f_(np.clip(pr[u,0],q[:,0].min(),q[:,0].max())) for u in R_]);F_=np.array([r*(shape(t,r) if shape else 1) for r in(q[:,0].max(),) for t in th]);x0,y0=(F_*np.cos(th)).min(),(F_*np.sin(th)).min();W_,H_=np.ptp(F_*np.cos(th)),np.ptp(F_*np.sin(th));T=np.stack([b*np.cos(T_)-x0,b*np.sin(T_)-y0],-1)
   else:W_,H_=(th[-1]-th[0])*q[:,0].mean(),L[j]-L[i];T=np.stack([np.repeat(((T_-th[0])*q[:,0].mean())[None],len(R_),0),np.repeat(np.clip(L[R_]-L[i],0,H_)[:,None],w,1)],-1)
   T=T.reshape(-1,2);key=island(f'{name}{g}',W_,H_,kind,'round' if disc[i] else grain,dens,M0);m_=len(R_);U0,U1=0,m_-1;fl=[] # an end that is nearly flat closes with one face instead of a fan round its middle
   if m_>2 and pr[R_[-1],0]<1e-6 and abs(pr[R_[-1],1]-pr[R_[-2],1])<=1.5*TOL[lod]*max(tol,.8) or m_==2 and e_>0 and pr[R_[-1],0]<1e-6 and abs(pr[R_[-1],1]-pr[R_[-2],1])<=1.5*TOL[lod]*max(tol,.8):U1=m_-2;fl.append(tuple(U1*w+v for v in range(w-1)))
   add(P.reshape(-1,3),[(u*w+v,u*w+v+1,u*w+w+v+1,u*w+w+v) for u in range(U0,U1) for v in range(w-1)]+fl,T,key)
   if cap and lod>1:
    for row,end in((0,e_==0),(len(R_)-1,e_==len(seg)-1)):
     if end and pr[R_[row],0]>.1:add(P[row,:-1],[tuple(range(w-1))],T.reshape(len(R_),w,2)[row,:-1],key)
  return
 while i<len(d):
  j=i
  while j<len(d) and disc[j]==disc[i]:j+=1
  q=pr[i:j+1];a=np.array([[(r*(shape(t,r) if shape else 1)) for t in th] for r,_ in q]);x,y=a*np.cos(th),a*np.sin(th);P=fr(x,y,q[:,1:2]);r=thin(P,TOL[lod]*tol)
  if disc[i]:X,Y=x-x.min(),y-y.min()
  else:X=np.repeat(((th-th[0])*q[:,0].mean())[None],len(q),0);Y=np.repeat(np.concatenate([[0],np.hypot(*np.diff(q,axis=0).T).cumsum()])[:,None],n+1,1)
  key=island(f'{name}{k}',X.max(),Y.max(),kind,'round' if disc[i] else grain,dens,M0);G=P[np.ix_(r,keep)];T=np.stack([X[np.ix_(r,keep)],Y[np.ix_(r,keep)]],-1).reshape(-1,2);w=len(keep)
  add(G.reshape(-1,3),[(u*w+v,u*w+v+1,u*w+w+v+1,u*w+w+v) for u in range(len(r)-1) for v in range(w-1)],T,key)
  if cap and lod>1: # the part that filled this end is gone at this distance
   for row,end in((0,i==0),(len(r)-1,j==len(d))):
    if end and pr[0 if row==0 else -1,0]>.1:add(G[row,:-1],[tuple(range(w-1))],T.reshape(len(r),w,2)[row,:-1],key)
  i=j;k+=1
def plate(name,kind,L,t,fr,b=.6,holes=(),grain='u',tol=1.,dens=1.,mat=M0,under=None):
 """Flat stock t thick between c=0 and c=t with softened edges. holes are closed loops cut right through."""
 L=np.asarray(L,float);b=min(b,t*.45) if lod<1 else 0;I=inset(L,b) if b else L;rows=[fr(I[:,0],I[:,1],0)]+([fr(L[:,0],L[:,1],b),fr(L[:,0],L[:,1],t-b)] if b else [])+[fr(I[:,0],I[:,1],t)]
 _,c=sheet(name+'_edge',kind,np.array(rows),mat,tol,'u',dens,(len(rows),4),even=True);H=[]
 for i,h in enumerate(holes if lod<2 else ()):
  h=np.asarray(h,float);_,k=sheet(f'{name}_h{i}',kind,np.array([fr(h[:,0],h[:,1],0),fr(h[:,0],h[:,1],t)]),mat,tol,'u',dens,(2,5));H.append((h,k))
 for m,z in(('low',0),('top',t)):poly(f'{name}_{m}',under if under and m=='low' else kind,fr(I[c[:-1],0],I[c[:-1],1],z),I[c[:-1]],[(fr(h[k[:-1],0],h[k[:-1],1],z),h[k[:-1]]) for h,k in H],mat,grain,dens)
def circle(r,x=0,y=0,n=24):t=np.linspace(0,2*pi,n+1);return np.stack([x+r*np.cos(t),y+r*np.sin(t)],1)
def stamp_(name,fr,r,kind,cross=False):
 if not lod:STAMPS.append(dict(name=name,o=fr(0,0,0).tolist(),z=unit(fr(0,0,1)-fr(0,0,0)).tolist(),x=unit(fr(1,0,0)-fr(0,0,0)).tolist(),r=float(r),kind=kind,cross=cross))
def screw(name,fr,r,h,kind='zinc',drive=True):
 """Pan head, twelve sides near by, six and four farther away. The cross recess is painted with depth: at this size it costs more triangles than the whole head."""
 stamp_(name,fr,r,kind,drive) # drive 'hex' paints a socket for a hexagon key
 if lod>1:
  with part(name,2,face=fr.z):o=circle(r*.95,n=6)[:-1];poly('top',kind,fr(o[:,0],o[:,1],min(h*.8,.5)),o*.84,dens=1.5)
  return
 with part(name,2):
  t=np.linspace(0,2*pi,13);k=(1,2,3)[min(lod,2)];P=np.array([fr(a*np.cos(t),a*np.sin(t),z) for a,z in((r,-.3),(r*.8,h))]);sheet('head',kind,P[:,::k],grain='u',tol=.001,least=(2,13//k+(k<2)*0),even=True)
  o=np.stack([r*.8*np.cos(t[:-1:k]),r*.8*np.sin(t[:-1:k])],1);poly('top',kind,fr(o[:,0],o[:,1],h),o,dens=1.5)
def bolt(name,fr,af=13.,h=5.5,washer=True,kind='zinc',upto=1):
 stamp_(name,fr,af/2,kind)
 R=af/2/cos(pi/6);w=1.6 if washer else 0
 if lod<2: # from the third level on the washer is part of the painted base
  with part(name,upto):
   if washer:turn('w',kind,[(af*.72,-.4),(af*.72,w-.3),(af*.68,w),(0,w)],fr,24,tol=1.4)
 with part(name+'_hex',upto):
  if lod>1: # farther away: six flats and a plain top
   t=np.linspace(0,2*pi,7);sheet('side',kind,np.array([fr(R*np.cos(t),R*np.sin(t),z) for z in(w-.2,w+h)]),grain='u',tol=.01);t=t[:-1];poly('crown',kind,fr(R*np.cos(t),R*np.sin(t),w+h),af*.46*np.stack([np.cos(t),np.sin(t)],1));return
  t=np.linspace(0,2*pi,7);q=[(R,w-.2),(R,w+h*.82)];sheet('side',kind,np.array([fr(a*np.cos(t),a*np.sin(t),z) for a,z in q]),grain='u',tol=.01);t=np.linspace(0,2*pi,13);i=lambda a:np.minimum(a,af/2/np.maximum(.5,np.cos((t+pi/6)%(pi/3)-pi/6)))
  rr=[R/np.maximum(1,1)*cos(pi/6)/np.cos((t)%(pi/3)-pi/6),np.full(13,af*.46)];sheet('cham',kind,np.array([fr(a*np.cos(t),a*np.sin(t),z) for a,z in zip(rr,(w+h*.82,w+h))]),grain='u',tol=.01,even=True);t=t[:-1];poly('crown',kind,fr(af*.46*np.cos(t),af*.46*np.sin(t),w+h),af*.46*np.stack([np.cos(t),np.sin(t)],1))
def rivet(name,fr,r,h,kind='enamel',upto=0):
 stamp_(name,fr,r,kind)
 if lod>1:
  with part(name,upto,face=fr.z):q=circle(r,n=4)[:-1];poly('r_flat',kind,fr(q[:,0],q[:,1],min(h*.8,.5)),q)
  return
 with part(name,upto):t=np.linspace(0,pi/2,(4,3)[lod]);turn('r',kind,[(r,-.3)]+[(r*cos(a),h*sin(a)) for a in t],fr,16,tol=1)
def corners(L,least=40.):
 "Columns in the middle of every real corner of a closed loop: where a strip around it is best cut."
 q=np.asarray(L)[:-1];a=q-np.roll(q,1,0);b=np.roll(q,-1,0)-q;t=np.degrees(np.arctan2(a[:,0]*b[:,1]-a[:,1]*b[:,0],(a*b).sum(1)));w=np.linalg.norm(b,axis=1);o=[];i=0
 while i<len(t):
  j=i;s=0.
  while j<len(t) and abs(t[j])>3 and not(j>i and abs(s)>=least and w[j-1]>4*np.median(w[i:max(j-1,i+1)])):s+=t[j];j+=1 # a long straight run ends the corner even with no point on it
  if abs(s)>=least:o.append((i+j-1)//2)
  i=max(j,i+1)
 return o
def tray(name,L,fr,z0,z1,kind='pan',floor=None,lip=2.,r=6.,holes=(),deep=None,rimgrain='u'):
 """Pressed tray, open on the c = z1 side: folded lip, wall, rounded lower edge and a flat floor at z0. deep is the inner bottom; give it
 when something fills the tray to there, and the far levels are closed at that height instead of level with the rim."""
 filled=deep is not None;deep=z0+max(1.5,r-np.sqrt(max(0,r*r-(r-lip)**2))+.8) if deep is None else deep;t=np.linspace(0,pi/2,7);q=[(lip,deep),(lip,z1-lip*.5)]+[(lip/2+lip/2*cos(a),z1-lip*.5+lip*.5*sin(a)) for a in np.linspace(0,pi,7)[1:]]+[(r-r*cos(a),z0+r-r*sin(a)) for a in t]
 K=[(inset(L,i) if abs(i)>1e-6 else L,z) for i,z in q]
 with part(name):
  _,c=sheet('wall',kind,np.array([fr(l[:,0],l[:,1],z) for l,z in K]),grain=rimgrain,tol=1.7,least=(3,5),rows=(None,None,(4,7,8,14),(4,8,14))[lod] if lod<2 or not filled else ((0,4,7,8,14) if lod<3 else (0,4,8,14)),split=corners(L) if lod<3 else ());l=K[-1][0][c[:-1]];H=[]
  for i,h in enumerate(holes if lod<2 else ()):h=np.asarray(h);_,k=sheet(f'h{i}',kind,np.array([fr(h[:,0],h[:,1],z0),fr(h[:,0],h[:,1],z0+1.2)]),tol=1,least=(2,6));H.append((h,k));poly(f'h{i}_end','dark',fr(h[k[:-1],0],h[k[:-1],1],z0+1.2),h[k[:-1]]) # closed dark cup, so nothing behind it is needed
  poly('floor',floor or kind,fr(l[:,0],l[:,1],z0),l,[(fr(h[k[:-1],0],h[k[:-1],1],z0),h[k[:-1]]) for h,k in H]);i=K[0][0][c[:-1]]
  if lod>1 and not filled:e=K[4][0][c[:-1]];poly('inside','dark',fr(e[:,0],e[:,1],K[4][1]),i) # a dark lid level with the rim
  else:poly('inside','dark',fr(i[:,0],i[:,1],deep),i)
def chords(L,y):
 q=[]
 for yy in y:
  a,b=L[:-1],L[1:];m=(a[:,1]-yy)*(b[:,1]-yy)<=0;a,b=a[m],b[m];d=b[:,1]-a[:,1];t=np.where(np.abs(d)<1e-9,0,(yy-a[:,1])/np.where(np.abs(d)<1e-9,1,d));x=np.concatenate([a[:,0]+t*(b[:,0]-a[:,0]),b[np.abs(d)<1e-9,0]]);q.append((x.min(),x.max()))
 return np.array(q)
def edge_gap(L,p,way=False):
 a,b=L[:-1],L[1:];d=b-a;l=np.maximum((d*d).sum(1),1e-9);o=np.empty(p.shape[:-1]);w=np.empty(p.shape);nn=np.stack([d[:,1],-d[:,0]],1)/np.sqrt(l)[:,None];nn*=1 if (L[:-1,0]*L[1:,1]-L[1:,0]*L[:-1,1]).sum()>0 else -1
 for i in range(len(p)):
  q=p[i][:,None]-a;t=np.clip((q*d).sum(-1)/l,0,1);e=np.linalg.norm(q-t[...,None]*d,axis=-1);j=e.argmin(1);o[i]=e.min(1);w[i]=nn[j]
 return (o,w) if way else o
def cushion(name,L,fr,z0,rise,roll,shape,nu=64,nv=56,tol=1.,dens=1.,kind='vinyl',mat='Vinyl',back=True):
 """Padded skin over an outline: rolls up from the edge at z0 over `roll` mm to `rise`, then shape(x,y,gap) adds crown, hollows and creases."""
 ends=lambda n:.5-.5*np.cos(np.linspace(0,pi,n+1));lo,hi=L[:,1].min(),L[:,1].max();y=lo+(hi-lo)*(.72*ends(nv)+.28*np.linspace(0,1,nv+1));y[0]+=1e-4;y[-1]-=1e-4;ch=chords(L,y);u=.8*ends(nu)+.2*np.linspace(0,1,nu+1);x=ch[:,:1]+(ch[:,1:]-ch[:,:1])*u;p=np.stack([x,np.repeat(y[:,None],nu+1,1)],-1)
 g,out=edge_gap(L,p,True);k=np.clip(g/roll,0,1);a=np.linspace(0,1,80);zz=np.hypot(np.diff(a)*roll,rise*np.diff(np.sqrt(1-(1-a)**2)));more=np.concatenate([(zz-np.diff(a)*roll)[::-1].cumsum()[::-1],[0]]);uv=p+out*np.interp(k,a,more)[...,None];z=z0+rise*np.sqrt(1-(1-k)**2)+shape(x,p[...,1],g)*np.clip(g/(roll*.8),0,1)
 with part(name):
  P=fr(x,p[...,1],z);r,c=sheet('skin',kind,P,mat,tol,'u',dens,(5,5),flat=uv);B=[(0,j) for j in c]+[(i,nu) for i in r[1:]]+[(nv,j) for j in c[::-1][1:]]+[(i,0) for i in r[::-1][1:-1]];q=np.array([p[b] for b in B]);w=np.array([P[b] for b in B]);back and (poly('back','dark',w,q) if lod>1 else island('back',*np.ptp(q,0),'dark','u',1.,M0)) # only the coarse levels can show the underside
 return p,z
def pack(size=SHEETS,gap=7):
 """Place every island on its sheet at the largest common scale. Saved, and read back by the lower levels."""
 out={}
 for mat,N in size.items():
  I={k:v for k,v in isl.items() if v['mat']==mat};lo,hi=.2,12.
  def lay(s):
   R=[];q=[]
   for k,v in I.items():
    w,h=v['w']*s*v['dens'],v['h']*s*v['dens'];t=h>w;w,h=(h,w) if t else (w,h);q.append((h,w,k,t))
   q.sort(key=lambda a:(-a[0],-a[1]));sky=[(0,0,N)]
   for h,w,k,t in q: # skyline packing: lowest place that holds the island
    W_,H_=int(np.ceil(w))+2*gap,int(np.ceil(h))+2*gap;best=None
    for i,(x,y,l) in enumerate(sky):
     if x+W_>N:continue
     top=0;left=W_;j=i
     while left>0 and j<len(sky):top=max(top,sky[j][1]);left-=sky[j][2];j+=1
     if left<=0 and top+H_<=N and (best is None or (top,x)<best[:2]):best=(top,x)
    if best is None:return None
    top,x=best;new=[]
    for a,b,l in sky:
     for c0,c1 in((a,min(a+l,x)),(max(a,x+W_),a+l)):
      if c1>c0:new.append((c0,b,c1-c0))
    new.append((x,top+H_,W_));sky=sorted(new);R.append((k,x+gap,top+gap,t))
   return R
  for _ in range(16):
   m=(lo+hi)/2;r=lay(m)
   if r:lo=m;good=r
   else:hi=m
  for k,x,y,t in good:out[k]=dict(isl[k],x=x,y=y,turned=bool(t),s=lo*isl[k]['dens'],N=N)
  print('SHEET',mat,'%.2f pixels per mm'%lo,len(good),'islands')
 (D/'art/islands.json').write_text(json.dumps(out,indent=0));(D/'art/stamps.json').write_text(json.dumps(STAMPS));return out
def stand_in(k,table):
 "A piece only the far levels have wears a patch of its own part in its own finish, else the shape's named stand-in, else the largest piece of that finish."
 me=isl.get(k,{});ok=[(q,v) for q,v in table.items() if v['mat']==me.get('mat',v['mat'])];size=lambda e:min(e[1]['w'],e[1]['h']);one=lambda l:max(l,key=size)[1]
 part_=k.split('/')[0];same=[e for e in ok if e[1]['kind']==me.get('kind')]
 for l in([e for e in same if e[0].split('/')[0]==part_],[e for e in ok if CFG.get('stand_in') and e[0].startswith(CFG['stand_in'])],[e for e in same if e[0].rstrip('0123456789').startswith(part_.rstrip('0123456789LR-'))],same,ok,list(table.items())):
  if l:return one(l)
def places(table):
 """Final texture coordinates for every corner, v up."""
 o=[]
 for uv,k in zip(U,S):
  t=table.get(k)
  if t is None:t=stand_in(k,table);uv=[(t['w']*.1+min(a,t['w']*.8),t['h']*.1+min(b,t['h']*.8)) for a,b in uv]
  elif lod and (isl[k]['w']>t['w'] or isl[k]['h']>t['h']):fx,fy=min(1.,t['w']/isl[k]['w']),min(1.,t['h']/isl[k]['h']);uv=[(a*fx,b*fy) for a,b in uv] # a far piece larger than the near one is fitted into its place, never onto the neighbour's
  for a,b in uv:
   if t['turned']:a,b=b,a
   o.append(((t['x']+a*t['s'])/t['N'],1-(t['y']+b*t['s'])/t['N']))
 return o
