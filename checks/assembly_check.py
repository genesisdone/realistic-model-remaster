"""python assembly_check.py MODEL_FOLDER   (python assembly_check.py --test)
Is it put together like the real thing? Looks at the shape of the near level, piece by piece.
 seats    every bolt, nut and screw rests on its surface all the way round, cuts into nothing beside it, and a wrench or driver can reach it
 ends     no hose, cable or bent pipe stops in the air with a cut end: it goes into something, or it has a plug or nipple on it
 panes    nothing passes through glass or a mirror
 photos   every piece has a photo of the real one: plan.json (its parts), or pieces.json {"hose*": {"photo": file or id, "source": page, "shows": "what was taken from it"}}
Where the real thing does differ, say so in fit.json, with the photo that shows it:
 "seated": {"stubnut#": "photo x: the pipe stands over these nuts, a wrench goes in from the side"}      "open_ends": [{"at": [x,y,z], "within": .02, "why": "photo x: open tail pipe"}]
 "through": [{"at": [x,y,z], "within": .02, "why": "photo x: aerial lead through the pane"}]      metres, Z up"""
import sys,json,re,fnmatch,tempfile
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
OVER,UNDER=2.4,-2.2 # mm a seat may lie above or below the fastener's own zero
def shape(d):
 from scipy.sparse import coo_matrix
 from scipy.sparse.csgraph import connected_components
 z=np.load(d/'art/clay0.npz');v,n,i=z['v'],z['n'],z['i'];s=np.concatenate([[0],np.cumsum(n)]);_,w=np.unique(np.round(v,2),axis=0,return_inverse=True);w=w.ravel();e=np.repeat(s[:-1],n)
 _,c=connected_components(coo_matrix((np.ones(len(i)),(w[i[e]],w[i])),shape=(w.max()+1,)*2),directed=False);T=[];C=[]
 for a in range(1,int(n.max())-1):k=n>a+1;b=s[:-1][k];T.append(np.stack([v[i[b]],v[i[b+a]],v[i[b+a+1]]],1));C.append(c[w[i[b]]])
 return np.concatenate(T),np.concatenate(C),v,n,i,s,c[w]
class Rays:
 def __init__(s,T,C):s.T,s.C=T,C;s.a,s.b=T[:,1]-T[:,0],T[:,2]-T[:,0];s.lo,s.hi=T.min(1),T.max(1);s.out=1
 def near(s,o,r):return ((s.lo<=o+r)&(s.hi>=o-r)).all(1)
 def __call__(s,P,z,m):
  "For every point the distances along z to the triangles m."
  a,b,o=s.a[m],s.b[m],s.T[m,0];h=np.cross(z,b);q=(a*h).sum(1);g=np.abs(q)>1e-9;a,b,o,h,q=a[g],b[g],o[g],h[g],q[g];R=[]
  for p in P:e=p-o;u=(e*h).sum(1)/q;c=np.cross(e,a);v=(c@z)/q;R.append(((b*c).sum(1)/q)[(u>=-1e-4)&(v>=-1e-4)&(u+v<=1.0001)])
  return R
 def inside(s,P,z,m):
  "Is each point within a solid of m? The first face met on the way out then looks the same way."
  N=np.cross(s.a[m],s.b[m])@z;o=[]
  for p in P:
   a,b,q=s.a[m],s.b[m],p-s.T[m,0];h=np.cross(z,b);w=(a*h).sum(1);ok=np.abs(w)>1e-9;w=np.where(ok,w,1);u=(q*h).sum(1)/w;c=np.cross(q,a);v=(c@z)/w;t=(b*c).sum(1)/w;k=ok&(u>=-1e-4)&(v>=-1e-4)&(u+v<=1.0001)&(t>0);o.append(bool(k.any() and N[k][t[k].argmin()]*s.out>0))
  return np.array(o)
def excused(F,k,o):return any(np.linalg.norm(np.array(q['at'],float)*1000-o)<=q['within']*1000 and len(str(q.get('why','')))>7 for q in F.get(k,[]))
def seats(R,S,fit):
 out=[];mid=None
 for s in S:
  o,z,x=(np.array(s[k],float) for k in 'ozx');z/=np.linalg.norm(z);y=np.cross(z,x);r=s['r'];near=np.flatnonzero(R.near(o,70));own=set()
  for c in np.unique(R.C[near]): # its own pieces turn round its axis and are no wider than a flange
   q=R.T[R.C==c].reshape(-1,3)-o;h=np.hypot(q@x,q@y);m=np.unique(np.round(q,2),axis=0).mean(0)
   if h.max()<2.3*r and np.hypot(m@x,m@y)<.35*r and (q@z).min()>-21 and 1.5<(q@z).max()<6*r:own.add(c)
  v=np.concatenate([R.T[R.C==c].reshape(-1,3) for c in own]) if own else np.zeros((0,3))
  if not len(v):continue
  l=v-o;up=l@z;H=max(up.max(),1);W=np.hypot(l@x,l@y)[up>-1].max(initial=r);k=near[~np.isin(R.C[near],list(own))];a=np.linspace(0,2*np.pi,25)[:-1]+.05
  ring=lambda f:R([o+f*(np.cos(q)*x+np.sin(q)*y) for q in a],z,k);hexa=not s.get('cross');bad=[]
  seat,head=ring(W*.95),ring(r*1.1);n=sum(not((h<=OVER)&(h>=UNDER)).any() for h in seat)
  if n>1:bad.append(f'hangs over the edge or in the air on {n*100//24} % of its rim')
  n=sum(np.array([((h>OVER)&(h<H-.3)).any() for h in head])|R.inside([o+(OVER+H)/2*z+r*1.1*(np.cos(q)*x+np.sin(q)*y) for q in a],z,k))
  if n>1:bad.append(f'another piece cuts into {n*100//24} % of it')
  n=sum(((h>H)&(h<H+18)).any() for h in (ring(r*1.35) if hexa else ring(r*.5)))
  if n>8:bad.append(f'no room for a {"wrench" if hexa else "driver"} above {n*100//24} % of it')
  why=next((w for p,w in fit.get('seated',{}).items() if fnmatch.fnmatchcase(s['name'],p.replace('#','*')) and len(str(w))>7),None)
  if bad and not why:out.append(f"{s['name']} at {np.round(o).astype(int).tolist()} mm "+', '.join(bad))
 return out
def ends(R,v,n,i,s,cv,fit):
 out=[]
 for f in np.flatnonzero(n>=6):
  P=v[i[s[f]:s[f+1]]];c=cv[i[s[f]]];u=np.unique(np.round(P,2),axis=0)
  if len(u)<6:continue
  m=u.mean(0);w=np.linalg.norm(u-m,axis=1);r=w.max();z=np.linalg.svd(u-m)[2][2]
  if np.abs((u-m)@z).max()>.02*r+.05 or w.min()<.8*r:continue # only round, flat ends
  q=np.unique(np.round(v[cv==c],2),axis=0)-m;t=q@z
  if t.max()>.05*r and t.min()<-.05*r:continue # not an end: the piece goes on both ways
  z=z if t.max()<=.05*r else -z
  if np.linalg.norm(q,axis=1).max()<7*r:continue # a knob or a stub, not a hose
  back=q[(q@z)<-.5*r];d=back-(back@z)[:,None]*z
  if len(back)<6 or np.linalg.norm(d,axis=1).max()<2.2*r:continue # straight: a post or a pin
  k=np.flatnonzero(R.near(m,3*r+20)&(R.C!=c));front=R([m+.9*(p-m) for p in u],z,k);free=sum(not((h>-.6)&(h<max(4.,.5*r))).any() for h in front)
  if free<.75*len(front):continue
  x=u[0]-m;x/=np.linalg.norm(x);y=np.cross(z,x);side=0 # inside something? walls all round it
  for a in np.linspace(0,2*np.pi,12,endpoint=False):
   h=R([m-z*.3*r],np.cos(a)*x+np.sin(a)*y,k)[0];side+=bool(((h>0)&(h<1.8*r)).any())
  if side<9 and not R.inside([m-z*.05*r],z,k)[0] and not R.inside([m-z*.05*r],x,k)[0] and not excused(fit,'open_ends',m):out.append(f'a pipe or hose {2*r:.0f} mm thick ends in the air at {np.round(m).astype(int).tolist()} mm')
 return out
GLASS=re.compile(r'glass|mirror(?!shell|arm|base|neck|foot)|windshield|pane(?!l)',re.I);NOTGLASS=re.compile('eyeglass|fiber|glass_?fibre',re.I)
def named(d):
 "Triangles of the finished near level in mm, each with the name of its piece, from the place its texture has on the sheet."
 import fit_check as f
 n=json.loads((d/'model.json').read_text(encoding='utf8'))['name'];g=d/f'game/{n}_LOD0.glb';s=d/'art/islands.json'
 if not(g.is_file() and s.is_file()):return None
 G=f.load(str(g));T=G['T']*1000;I=json.loads(s.read_text(encoding='utf8'));c=G['uv'].mean(1)
 if not I or 'x' not in next(iter(I.values())):return None
 N=np.full(len(T),'',dtype=object);K=np.full(len(T),'',dtype=object)
 for flip in(0,1):
  A,B=N.copy(),K.copy()
  for k,q in I.items():
   w,h=(q['h'],q['w']) if q.get('turned') else (q['w'],q['h']);z=q['N'];y=1-c[:,1] if flip else c[:,1];m=np.array([a.split('_LOD')[0]==q['mat'] for a in G['names']])[G['mat']]&(c[:,0]*z>=q['x']-1)&(c[:,0]*z<=q['x']+w*q['s']+1)&(y*z>=q['y']-1)&(y*z<=q['y']+h*q['s']+1);A[m]=q['part'];B[m]=q['kind']
  if flip==0 or (A!='').sum()>(best[0]!='').sum():best=(A,B)
 N=true_names(d,T,best[0]);return T,best[0] if N is None else N,best[1]
def true_names(d,T,N):
 "Pieces that share a place on the sheet all carry the name of the first one. art/names0.npz, written with the shape, tells the copies apart; None when it is missing or belongs to another shape."
 f=d/'art/names0.npz'
 if not f.is_file():return None
 from scipy.spatial import cKDTree
 z=np.load(f);c,own=z['T'].mean(1),z['N'].astype(object);x=T.mean(1);best=None;q=d/'art/pieces.json'
 if q.is_file():
  q=set(json.loads(q.read_text(encoding='utf8')).get('0',[]))
  if q and q!=set(own):return None # a piece was added, split or renamed since: same triangles, other names
 for y in(x,np.c_[x[:,0],-x[:,2],x[:,1]]): # y up in the finished file, z up while shaping
  r,i=cKDTree(c).query(y)
  if best is None or np.median(r)<np.median(best[0]):best=(r,i)
 r,i=best;same=(r<.6).mean()
 if .9<same<=.97: # an even four-sided face may be cut along its other diagonal in the finished file: then the corners still are the same
  q=T.reshape(-1,3);k=cKDTree(z['T'].reshape(-1,3));same=max((k.query(v)[0]<.05).mean() for v in(q,np.c_[q[:,0],-q[:,2],q[:,1]]))-.02
 return np.where(N=='',N,own[i]) if len(c)==len(T) and same>.97 else None
def copies(d):
 "Shared pieces whose copies nobody can tell apart, because the list of true names is missing."
 a=d/'art/islands.json';p=d/'art/pieces.json'
 if not a.is_file() or not p.is_file() or (d/'art/names0.npz').is_file():return []
 have=json.loads(p.read_text()).get('0',[]);o=set()
 for k,q in json.loads(a.read_text(encoding='utf8')).items():
  b=k.split('/')[0]
  if b!=q.get('part') and sum(h.startswith(b) and not h[len(b):len(b)+1].islower() and h[len(b):len(b)+1]!='_' for h in have)>1:o.add(b)
 return sorted(o)
def through(T,N,K,fit):
 "Edges of other pieces that cross a pane more than 4 mm inside its border."
 out=[];R=Rays(T,np.zeros(len(T),int))
 for g in sorted({n for n,k in zip(N,K) if n and GLASS.search(n+' '+k) and not NOTGLASS.search(n+' '+k)}):
  k=np.flatnonzero(N==g);X=np.cross(R.a[k],R.b[k]);n=X[np.argmax(np.linalg.norm(X,axis=1))];n=n/np.linalg.norm(n);k=k[np.abs(X@n)>.7*np.linalg.norm(X,axis=1)];lo,hi=R.lo[k].min(0)-1,R.hi[k].max(0)+1;m=np.flatnonzero((R.lo<=hi).all(1)&(R.hi>=lo).all(1)&(N!=g)&(N!=''));x=np.cross(n,(0,0,1) if abs(n[2])<.8 else (1,0,0));x/=np.linalg.norm(x);y=np.cross(n,x);done=set()
  for t in m:
   if N[t] in done or GLASS.search(N[t]+' '+K[t]):continue
   for a,b in((0,1),(1,2),(2,0)):
    p=T[t,a];e=T[t,b]-p;L=np.linalg.norm(e)
    if L<.5 or abs(e@n)<1:continue
    h=R([p],e/L,k)[0];h=h[(h>.5)&(h<L-.5)]
    if len(h):
     c=p+e/L*h[0]
     if all((np.abs(q)<4).any() for q in R([c+q for q in(4*x,-4*x,4*y,-4*y)],n,k)) and not excused(fit,'through',c):out.append(f'{N[t]} goes through {g} at {np.round(c).astype(int).tolist()} mm');done.add(N[t]);break
 return out
def photos(d):
 J=json.loads((d/'model.json').read_text(encoding='utf8'));p=d/str(J.get('plan') or 'plan.json');q=d/'pieces.json'
 if p.is_file():return [] # plan_check.py asks for a photo of every part there
 if not q.is_file():return ['no list of photos: write pieces.json, or name the plan in model.json ("plan": path)']
 L=json.loads(q.read_text(encoding='utf8'));I=json.loads((d/'art/pieces.json').read_text())['0'] if (d/'art/pieces.json').is_file() else [];good={k for k,r in L.items() if r.get('photo') and r.get('source') and len(str(r.get('shows','')))>7}
 miss=sorted({re.sub(r'\d+(_\w+)?$','',n) for n in I if not any(fnmatch.fnmatchcase(n,k) or fnmatch.fnmatchcase(re.sub(r'(_hex|_pt12)$','',n),k) for k in good)})
 return [f'{len(miss)} kinds of piece without a photo of the real one: '+', '.join(miss[:30])+(' ...' if len(miss)>30 else '')] if miss else []
def run(d,photo=True):
 d=Path(d).resolve();fit=json.loads((d/'fit.json').read_text(encoding='utf8')) if (d/'fit.json').is_file() else {}
 if not (d/'art/clay0.npz').is_file():return ['No shape to look at (art/clay0.npz). Build the shape again first.']
 T,C,v,n,i,s,cv=shape(d);R=Rays(T,C);st=d/'art/stamps.json';S=json.loads(st.read_text(encoding='utf8')) if st.is_file() else []
 return seats(R,S,fit)+ends(R,v,n,i,s,cv,fit)+(through(*G,fit) if (G:=named(d) if photo else None) else [])+(photos(d) if photo else [])
def test():
 import tempfile
 with tempfile.TemporaryDirectory() as t: # two feet share one place on the sheet: unknown until the shape says which is which
  p=Path(t);(p/'art').mkdir();(p/'art/islands.json').write_text(json.dumps({'foot0/a':dict(part='foot0'),'foot/a':dict(part='foot0')}));(p/'art/pieces.json').write_text(json.dumps({'0':['foot0','foot1']}));assert copies(p)==['foot']
  T_=np.array([[[x,0,0],[x+5,0,0],[x,5,3]] for x in(0,40,80)],float);named_=np.array(['foot0','foot0','top'],object);np.savez(p/'art/names0.npz',T=T_,N=np.array(['foot0','foot1','top']))
  assert true_names(p,T_,named_) is None,'a piece of the list that is not among the pieces: the names are of an older shape'
  (p/'art/pieces.json').write_text(json.dumps({'0':['foot0','foot1','top']}))
  assert copies(p)==[] and list(true_names(p,T_,named_))==['foot0','foot1','top'] and true_names(p,T_+20,named_) is None
 V,F=[],[]
 def add(rows,cap=True):
  b=len(V);k=len(rows[0])
  for r in rows:V.extend(np.asarray(r,float).tolist())
  for a in range(len(rows)-1):F.extend([(b+a*k+j,b+a*k+j+1,b+a*k+k+j+1,b+a*k+k+j) for j in range(k-1)])
  if cap:F.extend([tuple(b+j for j in reversed(range(k-1))),tuple(b+(len(rows)-1)*k+j for j in range(k-1))])
 def hexa(o,r,h,n=6):t=np.linspace(0,2*np.pi,n+1);return [np.stack([o[0]+r*np.cos(t),o[1]+r*np.sin(t),0*t+o[2]+z],1) for z in(-2,h)]
 def box(lo,hi):x,y,z=zip(lo,hi);add([[(x[0],y[0],q),(x[1],y[0],q),(x[1],y[1],q),(x[0],y[1],q),(x[0],y[0],q)] for q in z])
 def hose(P,r=5):
  P=np.array(P,float);t=np.linspace(0,2*np.pi,13);R=[]
  for a,p in enumerate(P):e=P[min(a+1,len(P)-1)]-P[max(a-1,0)];e/=np.linalg.norm(e);x=np.cross(e,(0,1,0));y=np.cross(e,x);R.append(p+r*(np.cos(t)[:,None]*x+np.sin(t)[:,None]*y))
  add(R)
 with tempfile.TemporaryDirectory() as t:
  d=Path(t);(d/'art').mkdir()
  def go(*make,fit={}):
   V.clear();F.clear();box((-100,-100,-10),(100,100,0));S=[]
   for m in make:m(S)
   np.savez(d/'art/clay0.npz',v=np.array(V),n=np.array([len(f) for f in F]),i=np.concatenate(F));(d/'art/stamps.json').write_text(json.dumps(S));(d/'fit.json').write_text(json.dumps(fit));return run(d,False)
  def bolt(x,y,z=0):
   def f(S):add(hexa((x,y,z),7.5,8));S.append(dict(name='nut0',o=[x,y,z],z=[0,0,1],x=[1,0,0],r=6.5,cross=False))
   return f
  B=lambda lo,hi:lambda S:box(lo,hi);H=lambda *P:lambda S:hose(P);arc=[(0,0,-5),(0,0,20),(5,0,40),(20,0,55),(40,0,60)]
  assert not go(bolt(0,0)),go(bolt(0,0));assert go(bolt(97,0)),'over the edge must fail';assert go(bolt(0,0,5)),'in the air must fail';assert go(bolt(0,0,-5)),'sunk must fail'
  assert go(bolt(0,0),B((5,-20,-1),(20,20,30))),'a neighbour through the head must fail';assert go(bolt(0,0),B((-20,-20,12),(20,20,30))),'no room for the wrench must fail'
  assert not go(bolt(0,0),B((14,-20,-1),(30,20,30)));assert not go(bolt(0,0),B((-20,-20,12),(20,20,30)),fit={'seated':{'nut#':'photo x: reached from the side'}})
  assert go(H(*arc)),'a hose cut off in the air must fail';assert not go(H(*arc),B((36,-20,40),(60,20,80))),go(H(*arc),B((36,-20,40),(60,20,80)));assert not go(H(*arc),fit={'open_ends':[dict(at=[.04,0,.06],within=.01,why='photo x: open pipe')]})
  assert not go(H((0,0,-5),(0,0,60),(0,0,90))),'a straight post may end'
 q=lambda x,z0,z1:np.array([[(x,-2,z0),(x,2,z0),(x,0,z1)]],float);P=np.array([[(-50,-50,0),(50,-50,0),(50,50,0)],[(-50,-50,0),(50,50,0),(-50,50,0)]],float);w=lambda *a:through(np.concatenate([P,*a]),np.array(['glassF']*2+['arm']*len(a),object),np.array(['glass']*2+['plastic']*len(a),object),{})
 assert w(q(0,-9,9)) and not w(q(0,1,9)) and not w(q(49,-9,9)),'an arm through the pane must fail, one before it or at its rim not'
 print('assembly: 8 good cases pass, 7 bad ones fail')
if __name__=='__main__':
 sys.stdout.reconfigure(encoding='utf8')
 if sys.argv[1:]==['--test']:test()
 elif not sys.argv[1:]:print(__doc__)
 else:b=run(sys.argv[1],'--shape' not in sys.argv);print('\n'.join('ASSEMBLY '+q for q in b) or 'ok   put together like the real thing');sys.exit(bool(b))
