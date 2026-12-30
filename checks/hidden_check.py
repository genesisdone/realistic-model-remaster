"""python hidden_check.py --plan MODEL_FOLDER         before shaping: is anything on the parts list that nobody can see?
python hidden_check.py MODEL_FOLDER [--shape F.npz]   while shaping and at the end: is anything built that nobody can see? (--shape: grey triangles, T in metres and N piece names)
python hidden_check.py --test
Only what can be seen is modelled. Where a piece goes into another one it ends just inside the surface: no shank in its hole, no nut inside a wall, no floor under a cover, no thread under a cap.
A part that is wholly inside stays on the parts list, not built: "left_out": "why nobody can see it", without "pieces".
What the game itself lays open counts as seen: pieces that travel (fit.json "travel": a slide, a trunk lid) and pieces that come off (model.json "comes_off": a magazine) are taken away as well, and what they leave open is looked at again.
Anything else that opens needs "seen_when" in fit.json: {"piece*": "how it comes into view in the game"}. There is no other excuse.
How it is measured: the model is looked at from 206 sides. A triangle no side can see at all is hidden. Clear pieces (glass, lens, or fit.json "clear") hide nothing.
It fails when a whole piece is hidden, when more than a third of a piece's triangles are hidden (from 12 triangles on), or more than 4 % of the model's."""
import fnmatch,json,re,sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
CLEAR=re.compile(r'(glass|lens|glaz|window|clear)',re.I)
PIECE,MODEL,FEW=1/3,.04,12 # shares of a piece and of the model, and the fewest triangles worth a word (twice that for the whole model)
FINE=500 # the model's longest side in pixels
SPLIT=6 # processes that share the views of a big model
load=lambda f:json.loads(f.read_text(encoding='utf8')) if f.is_file() else {}
hits=lambda n,q:any(fnmatch.fnmatchcase(n,p) for p in q)
def sides(n=200):
 i=np.arange(n)+.5;z=1-2*i/n;a=np.pi*(1+5**.5)*i;r=np.sqrt(1-z*z)
 return np.concatenate([np.stack([r*np.cos(a),r*np.sin(a),z],1),np.eye(3),-np.eye(3)])
def dots(T,step,rim=False):
 "Points spread evenly over every triangle, none farther than step from the next. rim: up to its very edges, so that two triangles that meet leave no slit; otherwise a little inside them."
 O=np.arange(len(T));T=np.asarray(T,float)
 while True: # long triangles are halved first: thin ones would otherwise get far too many points
  L=np.linalg.norm(T[:,[1,2,0]]-T,axis=2);big=L.max(1)>step*24
  if not big.any():break
  g=T[big];r=np.arange(len(g));i=L[big].argmax(1);A,B,C=g[r,i],g[r,(i+1)%3],g[r,(i+2)%3];m=(A+B)/2;T=np.concatenate([T[~big],np.stack([A,m,C],1),np.stack([m,B,C],1)]);O=np.concatenate([O[~big],O[big],O[big]])
 k=np.maximum(np.ceil(L.max(1)/step).astype(int),1);P=[];I=[]
 for n in np.unique(k):
  t=np.flatnonzero(k==n);a,b=[v.ravel() for v in np.meshgrid(np.arange(n+1),np.arange(n+1),indexing='ij')];m=a+b<n+rim;u=(a[m]+(0 if rim else 1/3))/n;v=(b[m]+(0 if rim else 1/3))/n
  P.append((T[t,0][:,None]+(T[t,1]-T[t,0])[:,None]*u[None,:,None]+(T[t,2]-T[t,0])[:,None]*v[None,:,None]).reshape(-1,3));I.append(np.repeat(O[t],len(u)))
 return np.concatenate(P).astype('f4'),np.concatenate(I)
def _views(a):
 H_,P,I,n,out,px,W,S=a;out=out.copy()
 for w in S:
  s=n@w;j=np.flatnonzero(((~out)&(s>.04))[I]) # only what no side has shown yet
  if not len(j):continue
  u=np.cross((0,0,1) if abs(w[2])<.9 else (0,1,0),w);u/=np.linalg.norm(u);v=np.cross(w,u);B=np.stack([u/px,v/px,w],1).astype('f4')
  def eye(X):Q=X@B;Q[:,:2]+=W/2+.5;return Q[:,1].astype(np.int32)*W+Q[:,0].astype(np.int32),Q[:,2]
  c,z=eye(P[j]);C,Z=eye(H_);spot=np.zeros(W*W,bool);spot[c]=True;m=np.flatnonzero(spot[C]);D=np.full(W*W,-1e9,'f4');np.maximum.at(D,C[m],Z[m]) # the surface nearest to the eye, where it is asked for
  t=I[j];slope=np.sqrt(np.maximum(0,1-s[t]**2))/s[t];out[t[z>=D[c]-px*(.9+1.1*np.minimum(slope,2.5))]]=True
 return out
def seen(T,clear=None,pick=None):
 "-> for every triangle: can it be seen from anywhere at all? clear = triangles that hide nothing. pick = only these need an answer."
 T=np.asarray(T,'f8');n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);l=np.linalg.norm(n,axis=1);n=(n/np.maximum(l,1e-20)[:,None]).astype('f4');lo=T.reshape(-1,3).min(0);long_=float(np.ptp(T.reshape(-1,3),axis=0).max());px=long_/FINE
 T_=T-lo-np.ptp(T.reshape(-1,3),axis=0)/2;wall=np.ones(len(T),bool) if clear is None else ~clear;out=l<1e-18
 if pick is not None:out=out|~pick
 W=int(FINE*1.9)+4;H_=dots(T_[wall],px*.62,True)[0];P,I=dots(T_,px*2.2)
 S=sides().astype('f4')
 if len(H_)<4e5:out=_views((H_,P,I,n,out,px,W,S))
 else: # every process takes its share of the views; what any one of them sees is seen
  with ProcessPoolExecutor(SPLIT) as pool:out=np.logical_or.reduce(list(pool.map(_views,[(H_,P,I,n,out,px,W,S[q::SPLIT]) for q in range(SPLIT)])))
 return out if pick is None else out&pick
def look(T,N,groups=(),free=(),clear=()):
 "groups = names of pieces that move or come off together; free = pieces the game shows in some other way"
 N=np.asarray(N).astype(str);u,k=np.unique(N,return_inverse=True);mask=lambda q:np.array([hits(n,q) for n in u],bool)[k];glass=np.array([bool(CLEAR.search(n)) or hits(n,clear) for n in u],bool)[k];ok=seen(T,glass)|mask(free)
 for g in groups:
  m=mask(g)
  if not m.any() or m.all() or ok.all():continue
  for part in(~m,m): # what it leaves open, and the piece itself in the hand
   left=part&~ok
   if left.any():ok[np.flatnonzero(part)[seen(T[part],glass[part],left[part])]]=True
 return ok
def judge(T,N,**k):
 T=np.asarray(T,float);N=np.asarray(N).astype(str);ok=look(T,N,**k);bad=[];tell=[];tot=len(T);gone=int((~ok).sum())
 for n in np.unique(N):
  m=N==n;h=int((~ok[m]).sum());c=int(m.sum())
  if h==c:bad.append((h,f'{n}: nobody can see any of it ({c} triangles): take it out, and name the part under left_out'))
  elif h>PIECE*c and h>=FEW:
   p=T[m][~ok[m]].mean((0,1))*1000;bad.append((h,f'{n}: {h} of its {c} triangles can be seen from nowhere, round {p.round(0).astype(int).tolist()} mm: end it just inside the piece that covers it'))
  elif h:tell.append((h,n))
 out=[t for _,t in sorted(bad,reverse=True)]
 if gone>max(MODEL*tot,2*FEW):out.append(f"{gone} of {tot} triangles ({gone/tot:.0%}) can be seen from nowhere, {MODEL:.0%} at most. Besides those above: "+(', '.join(f'{n} {h}' for h,n in sorted(tell,reverse=True)[:12]) or 'none'))
 return out,gone,tot
def plan(J,seen_when=()):
 out=[];n=0
 for q in J.get('parts',[]):
  if not q.get('pieces'):continue
  n+=1;m=q.get('match') if isinstance(q.get('match'),dict) else {}
  if m.get('hidden') and not all(hits(p,seen_when) for p in q['pieces']):out.append(f"{q.get('part','?')}: nobody can see it ({str(m['hidden'])[:60]}), so it is not modelled: leave it on the list with left_out and no pieces, or say in fit.json how the game shows it (seen_when)")
 return out,n
def settings(d):
 f,c=load(d/'fit.json'),load(d/'model.json');w=f.get('seen_when') or {};poor=[p for p,t in w.items() if len(str(t))<20]
 return dict(groups=[r.get('on',[]) for r in f.get('travel') or []]+list((c.get('comes_off') or {}).values()),free=[p for p in w if p not in poor],clear=list(f.get('clear') or [])),[f'seen_when {p}: say how the game brings it into view' for p in poor]
def test():
 global FINE;FINE=220 # toys are plain boxes
 def box(a,b):
  a,b=np.array(a,float),np.array(b,float);C=np.array([[x,y,z] for x in(0,1) for y in(0,1) for z in(0,1)])*(b-a)+a;return np.array([C[[i,j,k]] for q in((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)) for i,j,k in(q[:3],(q[0],q[2],q[3]))])/1000
 def M(**P):return np.concatenate(list(P.values())),np.concatenate([np.full(len(v),k) for k,v in P.items()])
 many=lambda a,b,n:np.concatenate([box([a[0],a[1],a[2]+(b[2]-a[2])*i/n],[b[0],b[1],a[2]+(b[2]-a[2])*(i+.6)/n]) for i in range(n)])
 case=box((0,0,0),(60,40,20));well=np.concatenate([box((0,0,0),(60,40,1)),box((0,0,1),(1,40,20)),box((59,0,1),(60,40,20)),box((1,0,1),(59,1,20)),box((1,39,1),(59,40,20))]);lid=box((0,0,20),(60,40,22))
 good=judge(*M(case=case,knob=box((20,10,19.5),(30,20,26))))[0];assert not good,good
 assert any('works: nobody' in x for x in judge(*M(case=case,works=box((20,10,5),(30,20,15))))[0]),'a block inside a case'
 assert any(x.startswith('shank') for x in judge(*M(case=case,shank=many((28,18,3),(32,22,26),12)))[0]),'a long shank in its hole'
 assert not judge(*M(well=well,works=box((20,10,1),(30,20,15))))[0],'an open tray shows what lies in it'
 shut=M(well=well,lid=lid,works=box((20,10,1),(30,20,15)));assert any('works: nobody' in x for x in judge(*shut)[0]);assert not [x for x in judge(*shut,groups=[['lid']])[0] if 'works' in x],'a lid that opens';assert not [x for x in judge(*shut,free=['works'])[0] if 'works' in x]
 pane=M(well=well,glass=lid,works=box((20,10,1),(30,20,15)));assert not [x for x in judge(*pane)[0] if 'works' in x],'behind glass'
 P=lambda **k:dict(parts=[dict(part='gears',pieces=['gears'],match=k)]);assert plan(P(hidden='inside the closed case'))[0] and not plan(P(hidden='inside the closed case'),['gears'])[0] and not plan(P(photo='x'))[0] and not plan(dict(parts=[dict(part='gears',left_out='inside the closed case')]))[0]
 print('hidden: a block inside a case, a long shank in its hole and works under a shut lid are refused; an open tray, a lid that opens and things behind glass pass')
if __name__=='__main__':
 sys.stdout.reconfigure(encoding='utf8');a=sys.argv[1:]
 if a==['--test']:test();sys.exit()
 if not a:sys.exit(__doc__)
 shape=a[a.index('--shape')+1] if '--shape' in a else None;d=Path([q for q in a if not q.startswith('--') and q!=shape][0]).resolve();S,bad=settings(d)
 if '--plan' in a:
  o,n=plan(load(d/'drawings.json'),S['free']);bad+=o;print('\n'.join('HIDDEN '+x for x in bad) or f'ok   {n} parts to build, and every one of them can be seen');sys.exit(bool(bad) or not n)
 from travel_check import model
 T,N=model(d,shape)[:2];o,h,n=judge(T,N,**S);bad+=o;print('\n'.join('HIDDEN '+x for x in bad) or f'ok   {h} of {n} triangles are out of sight ({h/n:.1%})');sys.exit(bool(bad))
