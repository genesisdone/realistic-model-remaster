"""travel_check.py MODEL [--shape F.npz: grey triangles T (metres, z up) and names N] | --test
Moves every moving part of a gun or other mechanism through its whole travel, not only at rest: what cuts into something on the way, what then hangs in the air, and what opens to an empty inside.
fit.json "travel": [{"name":"slide", "on":["slide*","rear_sight"], "slide":[0,-38,0] mm   or   "turn":{"at":[x,y,z] mm,"axis":[x,y,z],"deg":-22},
  "touch":{"pattern":"reason"}: pieces it may press into at rest and on the way (a pin in its hole), "leaves":"reason" when it comes off the gun (magazine),
  "source":"where the direction and the length of the travel were read"}]
"fixed": {"pattern":"reason"} for a part with a moving part's name that does not move.
Outward show only: pieces are moved as the game or a viewer would move them."""
import fnmatch,json,re,sys
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fit_check import crossing,gap,looks
MOVES=re.compile(r'(^|_)(slide|trigger|hammer|lever|safety|selector|release|catch|magazine|mag|bolt_?handle|cocking|charging|stock_?slide|bipod|dial|focus|knob|cover_?plate_?hinge)([_\d]|$)')
STEP,HELD,EASE,LEAST=2.,.6,.02,12. # mm a point moves between two looks; mm a held part may be from its neighbour; mm two faces may graze; mm2 of open inside
hits=lambda n,pats:any(fnmatch.fnmatchcase(n,p) for p in pats)
def gun(d):
 "A gun is marked in model.json (gun: true), or it is known by its parts: a trigger and one more part only guns have. Marking it false does not help then."
 try:
  if json.loads((d/'model.json').read_text(encoding='utf8')).get('gun'):return True
  N=' '.join(json.loads((d/'art/pieces.json').read_text(encoding='utf8')).get('0',[]))
 except (OSError,ValueError):return False
 return bool(re.search(r'(^|[ _])trigger',N) and re.search(r'(^|[ _])(barrel|muzzle|hammer|magazine|mag|handguard|front_sight)([_ \d]|$)',N))
def moved(P,row,t):
 "Points (metres) after the share t of the travel."
 if 'slide' in row:return P+np.asarray(row['slide'],float)*t/1000
 q=row['turn'];o=np.asarray(q['at'],float)/1000;k=np.asarray(q['axis'],float);k=k/np.linalg.norm(k);a=np.radians(float(q['deg'])*t);v=P-o
 return o+v*np.cos(a)+np.cross(k,v)*np.sin(a)+(v@k)[...,None]*k*(1-np.cos(a))
def pairs(A,B,r=0.):
 "Which faces of A and B have boxes that meet."
 a0,a1,b0,b1=A.min(1)-r,A.max(1)+r,B.min(1),B.max(1);x=[];y=[]
 near=np.flatnonzero((b1>=a0.min(0)).all(1)&(b0<=a1.max(0)).all(1));own=np.flatnonzero((a1>=b0.min(0)).all(1)&(a0<=b1.max(0)).all(1))
 if not len(near) or not len(own):return np.zeros(0,int),np.zeros(0,int)
 for c in np.array_split(own,max(1,len(own)*len(near)//3000000)):
  i,j=np.nonzero(((a0[c][:,None]<=b1[near][None])&(a1[c][:,None]>=b0[near][None])).all(2));x.append(c[i]);y.append(near[j])
 return np.concatenate(x),np.concatenate(y)
def shrink(A):
 "Each face pulled in by a hair, so that faces that only touch do not count as cutting."
 c=A.mean(1,keepdims=True);d=A-c;l=np.linalg.norm(d,axis=2,keepdims=True);return c+d*np.maximum(1-EASE/1000/np.maximum(l,1e-9),.5)
def cuts(A,B):
 i,j=pairs(A,B)
 if not len(i):return np.zeros(0,int),np.zeros(0,int)
 a,b=shrink(A)[i],shrink(B)[j];h=crossing(a,b)|crossing(b,a);return i[h],j[h]
def apart(A,B,reach):
 "Least distance in mm between two sets of faces, up to reach."
 low=reach
 for P,Q in((A,B),(B,A)):
  p=np.concatenate([P.reshape(-1,3),P.mean(1),((P+np.roll(P,-1,1))/2).reshape(-1,3)]);p=np.unique(np.round(p,6),axis=0);i,j=pairs(p[:,None],Q,reach/1000)
  for s in range(0,len(i),400000):low=min(low,float(gap(p[i[s:s+400000]],Q[j[s:s+400000]]).min())*1000)
 return low
def spots(T):return looks(dict(T=T,mat=np.zeros(len(T),int),names=['']))[0]['open']
def far(row,P):return max(float(np.linalg.norm(moved(P.reshape(-1,3),row,t)-P.reshape(-1,3),axis=1).max())*1000 for t in(.5,1.))
def judge(T,N,S,inside=True,workers=4):
 "Everything that is wrong, one line each."
 N=np.asarray(N).astype(str);names=sorted(set(N));rows=S.get('travel') or [];fixed=S.get('fixed') or {};out=[];sel={};shown=[];mm=lambda p:'('+', '.join(f'{x*1000:.0f}' for x in p)+') mm'
 for n in names:
  if MOVES.search(n) and not any(hits(n,r.get('on',[])) for r in rows) and not any(fnmatch.fnmatchcase(n,p) and len(str(w))>=15 for p,w in fixed.items()):out.append(f'{n}: has the name of a moving part but no travel is given: list it under "travel" or say under "fixed" why it stands still')
 for r in rows:
  w=r.get('name','?');m=np.array([hits(n,r.get('on',[])) for n in N],bool)
  bad=[p for p in r.get('on',[]) if not fnmatch.filter(names,p)]
  if bad or not m.any():out.append(f'{w}: no piece called {", ".join(bad) or "anything"}');continue
  if ('slide' in r)==('turn' in r):out.append(f'{w}: give either slide or turn');continue
  if len(str(r.get('source','')))<15:out.append(f'{w}: no source for the direction and length of its travel')
  way=far(r,T[m])
  if way<.3:out.append(f'{w}: moves only {way:.2f} mm, that tests nothing');continue
  weak=[p for p,y in (r.get('touch') or {}).items() if len(str(y))<15 or p=='*']
  if weak:out.append(f'{w}: touch {", ".join(weak)} needs a piece and a reason')
  sel[w]=m;ok=np.array([hits(n,[p for p in r.get('touch') or {} if p not in weak]) for n in N],bool);B=T[~m&~ok];Bn=N[~m&~ok];k=int(np.clip(np.ceil(way/STEP),4,40));seen={}
  for t in np.linspace(0,1,k+1):
   i,j=cuts(moved(T[m],r,t),B)
   for n in set(Bn[j]):
    if n not in seen:seen[n]=(t,moved(T[m],r,t)[i[Bn[j]==n]].reshape(-1,3).mean(0),len(set(i[Bn[j]==n])))
  for n,(t,p,c) in seen.items():out.append(f'{w}: cuts into {n} '+('at rest' if t==0 else f'after {100*t:.0f} % of its way')+f' at {mm(p)}, {c} faces')
  M=T.copy();M[m]=moved(T[m],r,1.)
  if not r.get('leaves'):
   d=apart(M[m],T[~m],HELD*3)
   if d>HELD:out.append(f'{w}: hangs in the air at the end of its way, nothing nearer than {HELD:g} mm')
  elif len(str(r['leaves']))<15:out.append(f'{w}: say why it comes off')
  shown.append((w,M))
 R={r.get('name','?'):r for r in rows}
 for a,b in combinations(sel,2): # two parts moved together
  if (sel[a]&sel[b]).any():continue
  A,B=T[sel[a]],T[sel[b]];free=lambda r,o:hits_all(N[sel[o]],r.get('touch') or {})
  if free(R[a],b) or free(R[b],a):continue
  for s,t in((.5,.5),(1,.5),(.5,1),(1,1)):
   i,j=cuts(moved(A,R[a],s),moved(B,R[b],t))
   if len(i):out.append(f'{a} and {b}: cut into each other when both move ({100*s:.0f} % and {100*t:.0f} %) at {mm(moved(A,R[a],s)[i].reshape(-1,3).mean(0))}');break
 if inside and shown: # the slow look, a few at a time
  L=[T,*(M for _,M in shown)]
  if len(T)<2000 or workers<2:Q=list(map(spots,L))
  else:
   with ProcessPoolExecutor(min(workers,len(L))) as pool:Q=list(pool.map(spots,L))
  for (w,_),after in zip(shown,Q[1:]):
   for q in after:
    if q[1]>=LEAST and not any(np.linalg.norm(np.asarray(q[0])-np.asarray(z[0]))<.004 and q[1]<z[1]*1.5 for z in Q[0]):out.append(f'{w}: at the end of its way an empty inside shows at {mm(q[0])}, {q[1]:.0f} mm2')
 return out
def hits_all(names,touch):return bool(touch) and all(hits(n,touch) for n in set(names))
def model(d,shape=None):
 d=Path(d)
 if shape:z=np.load(shape,allow_pickle=True);return z['T'].astype(float),z['N'].astype(str)
 from assembly_check import true_names
 from fit_check import load
 g=sorted((d/'game').glob('*_LOD0.glb'));G=load(g[0]);N=true_names(d,G['T']*1000,np.full(len(G['T']),'?',object)) # the list of names is in millimetres, the file in metres
 if N is None:sys.exit('NOT CHECKED: art/names0.npz is missing or belongs to another shape')
 return G['T'],N
def test():
 def box(a,b,open_=''):
  a,b=np.array(a,float),np.array(b,float);v=np.array([[x,y,z] for x in(a[0],b[0]) for y in(a[1],b[1]) for z in(a[2],b[2])]);F=dict(l=(0,1,3,2),r=(4,6,7,5),f=(0,4,5,1),k=(2,3,7,6),d=(0,2,6,4),u=(1,5,7,3))
  return np.array([[v[q[0]],v[q[i]],v[q[i+1]]] for k,q in F.items() if k not in open_ for i in(1,2)])/1000
 def toy(post=60,hollow=False,drop=False,trig=(0,0,0)):
  P=dict(frame=box((-10,-50,0),(10,50,20),'u' if hollow else ''),slide=box((-9,-50,20.02),(9,40,35)),stop=box((-6,post,20.02),(6,post+4,32)),trigger=box((-3,-5,-12),(3,0,-.05)),guard=box((-3,-13,-16),(3,-11,-.05)))
  P['stop']=box((-6,post,0),(6,post+4,32))
  T=np.concatenate(list(P.values()));N=np.concatenate([[k]*len(v) for k,v in P.items()]);return T,N
 S=lambda mm=15,ang=-20,**k:dict(travel=[dict(name='slide',on=['slide'],slide=[0,mm,0],source='test drawing, page one',**k),dict(name='trigger',on=['trigger'],turn=dict(at=[0,-2.5,0],axis=[1,0,0],deg=ang),touch=dict(frame='its pin sits in the frame, not shown'),source='test drawing, page one')])
 T,N=toy();r=judge(T,N,S());assert r==[],r
 r=judge(T,N,S(30),False);assert any('cuts into stop after' in x for x in r),r             # runs into the post on the way
 r=judge(T,N,S(5),False);assert r==[],r
 T2,N2=toy(hollow=True);r=judge(T2,N2,S(15));assert any('empty inside' in x for x in r),r # frame without a top under the slide
 q=S();q['travel'][0]['slide']=[0,0,25];r=judge(T,N,q,False);assert any('hangs in the air' in x for x in r),r
 q['travel'][0]['leaves']='comes off for cleaning, test';assert judge(T,N,q,False)==[]
 q=S();q['travel'].pop();r=judge(T,N,q,False);assert any(x.startswith('trigger: has the name') for x in r),r
 q['fixed']={'trigger':'cast in one piece with the frame, test'};assert judge(T,N,q,False)==[]
 q=S();del q['travel'][0]['source'];assert any('no source' in x for x in judge(T,N,q,False))
 q=S(ang=-75);r=judge(T,N,q,False);assert any('guard' in x for x in r),r                        # turned the whole way into the guard, clear at rest
 r=judge(T,N,S(.1),False);assert any('tests nothing' in x for x in r),r
 q=S();q['travel']=[dict(name='a',on=['trigger'],slide=[0,-5,0],touch=dict(frame='slides along the frame, test'),source='test drawing, page one'),dict(name='b',on=['guard'],slide=[0,5,0],touch=dict(frame='slides along the frame, test'),source='test drawing, page one'),q['travel'][0]];r=judge(T,N,q,False);assert len(r)==1 and 'a and b: cut into each other' in r[0],r # each alone is clear
 import tempfile
 with tempfile.TemporaryDirectory() as q:
  q=Path(q);(q/'art').mkdir();P=lambda m,*n:((q/'model.json').write_text(json.dumps(m)),(q/'art/pieces.json').write_text(json.dumps({'0':n})),gun(q))[2]
  assert P({},'trigger','barrel') and P({'gun':False},'trigger_1','hammer') and P({'gun':True},'body') and not P({},'trigger','bottle') and not P({},'barrel','lid'),'a gun must be known as one, a spray bottle not'
 with tempfile.TemporaryDirectory() as q: # the finished file itself, y up and in metres, with the names beside it in millimetres
  from light_check import write_glb
  q=Path(q);[(q/x).mkdir() for x in('art','game')];T,N=toy();np.savez(q/'art/names0.npz',T=T*1000,N=N);write_glb(q/'game/M_LOD0.glb',T,np.zeros((len(T),3,2)),{})
  A,B=model(q);assert list(B)==list(N) and abs(A-T).max()<1e-6 and judge(A,B,S())==[] and judge(A,B,S(30),False),'the finished file must be read like the unpainted one'
 print('ok   the travel check refuses what it must')
if __name__=='__main__':
 if '--test' in sys.argv:test();sys.exit()
 d=Path(sys.argv[1]);S=json.loads((d/'fit.json').read_text(encoding='utf8'));r=judge(*model(d,sys.argv[sys.argv.index('--shape')+1] if '--shape' in sys.argv else None),S)
 print('\n'.join('TRAVEL '+x for x in r) or f"ok   {len(S.get('travel') or [])} moving parts clear everything on their whole way");sys.exit(bool(r))
