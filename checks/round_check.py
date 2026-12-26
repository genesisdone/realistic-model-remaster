"""Finds round holes, bosses and rims that were mangled: made of too few sides, of uneven ones, or not like the other holes of the same size.
Usage: python round_check.py MODEL_LOD0.glb [fit.json]     (metres)      python round_check.py CASTING.npz     (kit/cast.py, millimetres)      python round_check.py --test

This happens when a finished body is simplified as a whole: the reducer spends its triangles on big soft areas and leaves a screw hole as a crooked pentagon.
Cut the holes after simplifying, with a fixed number of sides for every size, and lay round bosses over the body the same way.
It costs no more triangles: take them from the soft areas. A hole does not have to be a perfect circle, it has to be even.

Every closed sharp edge line that is meant to be round (about as wide as long, not a rectangle, corners near one circle) is measured:
 sides    radius to 5 mm at least 8, to 12.5 mm 10, to 35 mm 12, above that 16. An even six-sided head or nut is left alone, a six-sided hole is not
 even     no side takes more than 68 degrees of the circle (a small extra corner, where a rib meets the hole, does no harm, nor a drawn flat on an otherwise round rim), corners stand off the circle by at most 13 % of the radius
 alike    three or more of one size on one body: their number of sides may differ by a quarter at most
And the round walls themselves (barrels, pipes, collars, bores: wider than 10 mm, at least 200 degrees of a cylinder, longer than half its radius):
 strips   their triangles lie on even flat strips along the axis. More than three tenths of the wall in loose triangles, that lean over 9 degrees or share their flat with no other one, means that the reducer moved its corners at will: ragged light on a round thing.
          Draw the wall with its few flat sides before reducing, then nothing can be taken from it but whole strips.
Real flats, such as an Allen socket, are listed in fit.json: "facets": [{"at": [x,y,z], "within": metres, "photo": id, "why": text}]; walls that really are uneven the same way under "ragged"."""
import json,sys
from pathlib import Path
import numpy as np
from facet_check import drum,glb
from topology_check import load
def need(r):return 8 if r<=5 else 10 if r<=12.5 else 12 if r<=35 else 16
def rims(V,F):
 "Closed sharp edge lines, each as (points in order, True if material lies inside the line)."
 size=np.ptp(V,0).max();key=np.round(V/(size*2e-6)).astype(np.int64);_,first,inv=np.unique(key,axis=0,return_index=True,return_inverse=True);P=V[first].astype(float);F=inv.reshape(-1)[F]
 N=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]);A=np.linalg.norm(N,axis=1);ok=A>size*size*1e-13;F,N=F[ok],N[ok]/A[ok][:,None]
 D=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]);T=np.tile(np.arange(len(F)),3);E=np.sort(D,1);o=np.lexsort((E[:,1],E[:,0]));E,T,D=E[o],T[o],D[o];s=(E[1:]==E[:-1]).all(1);last=np.append(s,False);prev=np.insert(s,0,False);i=np.flatnonzero(last&~prev);i=i[~np.append(last[1:],False)[i]]
 a,b=T[i],T[i+1];t=np.degrees(np.arccos(np.clip((N[a]*N[b]).sum(1),-1,1)))
 from scipy.sparse import coo_matrix
 from scipy.sparse.csgraph import connected_components
 m=t<15;body=connected_components(coo_matrix((np.ones(len(a)),(a,b)),(len(F),)*2),False)[1];R=connected_components(coo_matrix((np.ones(m.sum()),(a[m],b[m])),(len(F),)*2),False)[1];cut=np.flatnonzero(~m&(R[a]!=R[b]));L={}
 for j in cut:
  for k,f in((i[j],a[j]),(i[j]+1,b[j])):L.setdefault(R[f],{}).setdefault(int(D[k][0]),[]).append((int(D[k][1]),t[j]>40,f))
 out=[]
 for g,nx in L.items():
  while nx:
   s0=next(iter(nx));p=[s0];h=[];fs=[]
   while p[-1] in nx:
    q=nx[p[-1]];v,sh,f=q.pop()
    if not q:del nx[p[-1]]
    if v in p:
     k=p.index(v);loop=p[k:];hs=h[k:]+[sh]
     if len(loop)>=5 and np.mean(hs)>.85:
      X=P[loop];n=N[fs[k:]+[f]].mean(0);y=np.roll(X,-1,0);ar=np.cross(X-X.mean(0),y-X.mean(0)).sum(0);out.append((X,bool(ar@n>0),int(body[f])))
     p=p[:k+1];h=h[:k];fs=fs[:k]
     if len(p)==1:break
    else:p.append(v);h.append(sh);fs.append(f)
 return out
def corners(X):
 "Leaves out points that lie on a straight side or on top of each other."
 d=np.ptp(X,0).max();X=X[np.linalg.norm(X-np.roll(X,1,0),axis=1)>.035*d]
 while len(X)>4:
  a,b=X-np.roll(X,1,0),np.roll(X,-1,0)-X;c=(a*b).sum(1)/np.maximum(np.linalg.norm(a,axis=1)*np.linalg.norm(b,axis=1),1e-12);k=int(c.argmax())
  if c[k]<np.cos(np.radians(7)):break
  X=np.delete(X,k,0)
 return X
def measure(X,mm=1000.):
 "None if the line is not meant to be round, else (radius mm, sides, longest side in degrees of the circle, spread of the corners / radius, middle)."
 X=corners(X)
 if len(X)<5:return None
 c=X.mean(0);_,s,w=np.linalg.svd(X-c);Q=(X-c)@w[:2].T
 if s[2]>.2*s[1]:return None
 x,y=Q.T;x1,y1=np.roll(x,-1),np.roll(y,-1);z=x*y1-x1*y;A=z.sum()/2
 if abs(A)<1e-14:return None
 m=np.array([((x+x1)*z).sum(),((y+y1)*z).sum()])/(6*A);Q=Q-m;x,y=Q.T;x1,y1=np.roll(x,-1),np.roll(y,-1);z=x*y1-x1*y;turn=np.cross(np.c_[x1-x,y1-y,0*x],np.roll(np.c_[x1-x,y1-y,0*x],-1,0))[:,2]*np.sign(A)
 if (turn<-1e-3*abs(A)).any():return None # dented: some other outline
 I=np.array([[((x*x+x*x1+x1*x1)*z).sum(),(((2*x+x1)*y+(x+2*x1)*y1)*z).sum()/2],[0,((y*y+y*y1+y1*y1)*z).sum()]])/A;I[1,0]=I[0,1];e=np.linalg.eigvalsh(I)
 if e[0]<=0 or np.sqrt(e[1]/e[0])>1.25:return None
 d=np.c_[x1-x,y1-y];l=np.linalg.norm(d,axis=1);t=np.degrees(np.arctan2(d[:,1],d[:,0]))%90
 if max((l*(np.abs((t-q+45)%90-45)<9)).sum() for q in t)>.62*l.sum():return None # a rectangle, also with cut corners
 r=np.linalg.norm(Q,axis=1);R=np.sqrt(abs(A)/np.pi)*mm
 if r.std()>.16*r.mean() or len(X)>8 and np.ptp(r)>.13*r.mean():return None # an oval or another drawn outline
 return R,len(X),2*np.degrees(np.arcsin(min(1,l.max()/2/r.mean()))),np.ptp(r)/r.mean(),c+m@w[:2]
def study(V,F,mm=1000.,rules=None,least=1.2,most=400.):
 B={}
 for X,boss,body in rims(V,F):
  q=measure(X,mm)
  if q and least<=q[0]<=most:B.setdefault(body,[]).append((*q,boss))
 bad=[];seen=0
 for G in B.values():
  U=[]
  for g in sorted(G,key=lambda g:-g[1]): # wall and face share one line
   if not any(np.linalg.norm(g[4]-u[4])*mm<.15*g[0] and abs(g[0]-u[0])<.06*g[0] for u in U):U.append(g)
  seen+=len(U)
  for r,n,ra,sp,c,boss in U:
   w=[]
   if boss and n==6 and ra<66 and sp<.06:continue # nut or bolt head
   if n<need(r):w.append(f'{n} sides, {need(r)} needed')
   if ra>max(68,1.6*360/n) and n>=need(r) or sp>.13:w.append(f'uneven sides (the longest takes {ra:.0f} degrees, corners {100*sp:.0f} % off the circle)')
   P=[u[1] for u in U if abs(u[0]-r)<.04*r and u[5]==boss]
   if len(P)>2 and n<.74*np.median(P):w.append(f'{n} sides where the others of its size have {int(np.median(P))}')
   if w and not any(np.linalg.norm(np.array(k.get('at',[9,9,9]),float)-c)<=float(k.get('within',0)) and str(k.get('why','')).strip() and str(k.get('photo','')).strip() for k in (rules or {}).get('facets',[])):bad.append((r,boss,c,', '.join(w)))
 return bad,seen
def walls(V,F,mm=1000.,least=5.,most=400.,tries=150):
 "Round walls as (radius mm, share of the wall that leans, middle, length mm). Found by laying cylinders through pairs of neighbouring faces."
 size=np.ptp(V,0).max();key=np.round(V/(size*2e-6)).astype(np.int64);_,first,inv=np.unique(key,axis=0,return_index=True,return_inverse=True);P=V[first]*mm;F=inv.reshape(-1)[F]
 N=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]);A=np.linalg.norm(N,axis=1);ok=A>1e-3;F,N,A=F[ok],N[ok]/A[ok][:,None],A[ok]/2
 from scipy.sparse import coo_matrix
 from scipy.sparse.csgraph import connected_components
 D=np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1);T=np.tile(np.arange(len(F)),3);o=np.lexsort((D[:,1],D[:,0]));D,T=D[o],T[o];i=np.flatnonzero((D[1:]==D[:-1]).all(1));a,b=T[i],T[i+1];t=np.degrees(np.arccos(np.clip((N[a]*N[b]).sum(1),-1,1)));m=t<52;a,b,t=a[m],b[m],t[m];flat=np.zeros(len(F),bool);flat[a[t<3.5]]=flat[b[t<3.5]]=True
 G=connected_components(coo_matrix((np.ones(len(a)),(a,b)),(len(F),)*2),False)[1];nb=coo_matrix((np.ones(2*len(a)),(np.r_[a,b],np.r_[b,a])),(len(F),)*2).tocsr();rng=np.random.default_rng(5);out=[];C=P[F].mean(1);pairs=np.flatnonzero(t>9);by=np.argsort(G,kind='stable');cut=np.searchsorted(G[by],np.arange(G.max()+2));pg=G[a[pairs]]
 for g in np.unique(pg):
  I=by[cut[g]:cut[g+1]];free=np.ones(len(I),bool);Q=pairs[pg==g];nil=0
  if len(I)<8:continue
  for _ in range(min(tries*4,12*len(Q))):
   if nil>tries or free.sum()<8:break
   nil+=1;k=Q[rng.integers(len(Q))];x,y=a[k],b[k]
   for _w in range(rng.integers(6)):q=nb.indices[nb.indptr[y]:nb.indptr[y+1]];y=q[rng.integers(len(q))] # a face some steps further on: two next to each other say little about the middle
   w=np.cross(N[x],N[y]);d=np.linalg.norm(w)
   if d<.15:continue
   w/=d
   d=(C[x]-C[y])-w*((C[x]-C[y])@w);z=(N[x]-N[y])-w*((N[x]-N[y])@w);R=(d@z)/max(z@z,1e-12);sg=np.sign(R);R=abs(R)
   if not least<=R<=most:continue
   c=C[x]-sg*R*N[x];X=P[F[I]]
   def inside(c,w,R,tol):
    q=X-c;h=q@w;rr=np.linalg.norm(q-h[...,None]*w,axis=2);return (np.abs(rr-R)<tol*R).all(1)&(np.abs(N[I]@w)<.6)&free
   J=inside(c,w,R,.18)
   if J.sum()<6:continue
   for tol in(.12,.07,.05):
    B=P[np.unique(F[I[J]])]
    if len(B)<8:break
    for _i in range(4): # least squares: the axis may shift and tip, the radius change
     u=np.linalg.svd(w[None])[2][1:];q=B-c;h=q@w;z=q-h[:,None]*w;rr=np.maximum(np.linalg.norm(z,axis=1),1e-9);e=z/rr[:,None];d=rr-R;W=1/np.maximum(1,np.abs(d)/(.02*R));M=np.c_[-(e@u.T),-(e@u.T)*h[:,None],-np.ones(len(B))]*W[:,None]
     p=np.linalg.lstsq(M,-d*W,rcond=1e-6)[0];tip=np.clip(p[2:4],-.3,.3);c=c+p[:2]@u;w=w+tip@u;w/=np.linalg.norm(w);R+=p[4]
    if not least<=R<=most:break
    J=inside(c,w,R,tol)
    if J.sum()<8:break
   if not least<=R<=most or J.sum()<8:continue
   K=I[J];u=np.linalg.svd(w[None])[2][1:];an=np.arctan2((C[K]-c)@u[1],(C[K]-c)@u[0]);L=A[K].sum()/(2*np.pi*R);st=np.sort(an[A[K]>.2*A[K].mean()]);st=np.sort(np.degrees(np.diff(np.r_[st,st[0]+2*np.pi])))
   if len(st)<2 or st[-1]>160 or L<.5*R or st[-2]>56:continue # a few flats that happen to stand round a middle are no wall
   lean=(np.abs(N[K]@w)>.156)|~flat[K]
   g_=P[F[K]];g_=g_-np.roll(g_,1,1);g_=np.abs(g_@w)/np.maximum(np.linalg.norm(g_,axis=2),1e-9);lean&=((g_.min(1)<.35)&(g_.max(1)>.85)).mean()<.85 # nearly every face with one edge round, one along: the rings of a bent hose
   q=P[np.unique(F[K])]-c;z=np.sort(np.degrees(np.arctan2(q@u[1],q@u[0])));z=np.r_[z[np.argmax(np.diff(np.r_[z[-1]-360,z])):],z[:np.argmax(np.diff(np.r_[z[-1]-360,z]))]+360];G_=np.split(z,np.flatnonzero(np.diff(z)>3)+1);row=sum(len(g_) for g_ in G_ if len(g_)>1 and np.ptp(g_)<5)/len(z) # corners that stand in rows along the wall; a bent hose and a domed button lean but keep their rows
   steep=min(A[K][lean].sum()/A[K].sum(),1-row);free&=~J;nil=0;out.append((float(R),float(steep),(c+w*np.average((C[K]-c)@w,weights=A[K]))/mm,float(L)))
 return out
def ragged(V,F,mm=1000.,rules=None,share=.3):
 W=walls(V,F,mm);return [q for q in W if q[1]>share and not any(np.linalg.norm(np.array(k.get('at',[9,9,9]),float)-q[2])<=float(k.get('within',0)) and str(k.get('why','')).strip() and str(k.get('photo','')).strip() for k in (rules or {}).get('ragged',[]))],len(W)
def tell(q,mm=1000.):r,l,c,L=q;return f"Round wall {2*r:.1f} mm wide, {L:.0f} mm long near {np.round(c,4 if mm>1 else 1).tolist()} is ragged: {100*l:.0f} % of it leans instead of lying on even strips"
def say(q,mm=1000.):r,boss,c,w=q;return f"{'Round edge' if boss else 'Round hole'} {2*r:.1f} mm wide near {np.round(c,4 if mm>1 else 1).tolist()} is mangled: {w}"
LOOK=[] # walls with loose triangles: named, not refused. A flowing casting may have them; making it out of flats to please this rule spoils its shape
def check(path,rules=None):
 if str(path).endswith('.npz'):z=np.load(path);V,F,mm=z['V0'].astype(float),z['F0'],1.;rules=None
 else:V,F,_,_=load(path);mm=1000.
 bad,n=study(V,F,mm,rules);rag,m=ragged(V,F,mm,rules);LOOK[:]=[tell(b,mm) for b in rag];return [say(b,mm) for b in bad],n+m
def plate(holes,w=.12,h=.08,t=.01):
 "Flat plate with holes: each a list of corner points; walls down to the back."
 from scipy.spatial import Delaunay
 P=[(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)];L=[]
 for H in holes:L.append(list(range(len(P),len(P)+len(H))));P+=[tuple(q) for q in H]
 P=np.array(P);n=len(P);tri=Delaunay(P).simplices;inside=lambda c,H:all(np.cross(np.r_[H[(i+1)%len(H)]-H[i],0],np.r_[c-H[i],0])[2]>0 for i in range(len(H)))
 F=[]
 for f in tri:
  c=P[f].mean(0)
  if any(inside(c,np.array(H)) for H in holes):continue
  a,b,d=f
  if np.cross(np.r_[P[b]-P[a],0],np.r_[P[d]-P[a],0])[2]<0:b,d=d,b
  F+=[(a,b,d),(a+n,d+n,b+n)]
 for l,s in[([0,1,2,3],1)]+[(l,-1) for l in L]:
  for i in range(len(l)):
   a,b=l[i],l[(i+1)%len(l)]
   if s<0:a,b=b,a
   F+=[(a,a+n,b),(b,a+n,b+n)]
 return np.vstack([np.c_[P,0*P[:,0]],np.c_[P,0*P[:,0]-t]]),F
def barrel(wander,n=14,rows=5,r=.02,l=.06):
 "Barrel of even strips, or the same corners pushed about on its round surface as a reducer does."
 rng=np.random.default_rng(3);t=(np.arange(n)[None]+.5*(np.arange(rows)[:,None]%2)*(wander>0))/n*2*np.pi;y=np.linspace(0,l,rows)[:,None]+0*t;m=np.zeros((rows,1));m[1:-1]=1
 t=t+wander*m*rng.uniform(-.2,.2,t.shape);y=y+wander*m*rng.uniform(-.006,.006,t.shape);X=np.stack([r*np.cos(t),y,r*np.sin(t)],-1).reshape(-1,3);X=np.vstack([X,[0,0,0],[0,l,0]]);T=[]
 for i in range(rows-1):
  for j in range(n):a,b=i*n+j,i*n+(j+1)%n;T+=[(a,a+n,b),(b,a+n,b+n)]
 k=(rows-1)*n;return X,T+[(rows*n,j,(j+1)%n) for j in range(n)]+[(rows*n+1,k+(j+1)%n,k+j) for j in range(n)]
def test():
 import tempfile
 def ring(x,y,r,n,a=None):t=np.radians(a) if a is not None else 2*np.pi*(np.arange(n)+.3)/n;return np.c_[x+r*np.cos(t),y+r*np.sin(t)]
 good=[ring(x,0,.004,10) for x in(-.04,-.02,0)];odd=[5,80,130,215,300];box=np.array([[.02,-.01],[.05,-.01],[.05,.012],[.02,.012]])
 with tempfile.TemporaryDirectory() as t:
  p=Path(t)/'m.glb'
  def run(M,r=None):glb(p,*M);return check(p,r)
  b,n=run(plate(good));assert not b and n>=3,(b,n)
  b,n=run(plate(good+[ring(.03,0,.012,12)]));assert not b,b
  assert not run(plate([box]))[0],'a rectangular opening is no round hole'
  assert not run(drum(24,.03,.02))[0] and not run(drum(6,.0065,.005))[0],'a wheel and a bolt head pass'
  hexa=[ring(0,0,.004,6)];assert run(plate(hexa))[0],'a six-sided screw hole must fail'
  assert not run(plate(hexa),dict(facets=[dict(at=[0,0,0],within=.02,photo='allen1',why='Allen socket')]))[0],'a real one with a photo passes'
  bad=dict(crooked=plate(good[:2]+[ring(0,0,.004,5,odd)]),few=plate([ring(0,0,.025,9)]),uneven=plate([ring(0,0,.011,0,[0,12,24,95,130,170,190,215,260,310,330])]),wheel=drum(9,.03,.02))
  V,T=barrel(0);W=walls(V,np.array(T));assert len(W)==1 and W[0][1]<.02 and not ragged(V,np.array(T))[0],W
  V,T=barrel(1);W=ragged(V,np.array(T))[0];assert W,'a barrel with wandering corners must fail';print('Failed as it should: barrel ->',tell(W[0]))
  for k,M in bad.items():b,_=run(M);assert b,k;print('Failed as it should:',k,'->',b[0])
 print(f'round rule: 7 good shapes pass, {len(bad)+2} mangled ones fail')
if __name__=='__main__':
 A=sys.argv[1:]
 if A==['--test']:test();sys.exit()
 r=json.loads(Path(A[1]).read_text(encoding='utf8')) if len(A)>1 else None;bad,n=check(A[0],r)
 for b in bad:print('ROUND',b)
 for b in LOOK:print('look ',b)
 print(f'{n} round edges and walls measured,',f'{len(bad)} mangled' if bad else 'all even');sys.exit(bool(bad))
