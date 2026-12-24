"""python detail_check.py MODEL_FOLDER ...     python detail_check.py --plan MODEL_FOLDER     python detail_check.py --test
Small parts are built as carefully as big ones. Everything a hand touches or an eye goes to (handles, switches, buttons, knobs, speakers, locks, latches, lamps, gauges, plugs, vents, pedals, mirrors ...) is made of its real sub-parts.
Each such part in drawings.json carries the close-up photo and at least three things that photo shows, each with the place where the model has it:
{"part": "window switch", "pieces": ["switch*"], "close_up": "driversmasteractual1.jpg, page address", "features": [{"what": "pill-shaped rocker with a dished top", "on": "switchrocker*"}, {"what": "white arrow at both ends", "on": "paint: switchrocker"}, {"what": "sunk well round the rocker", "on": "switchwell*"}]}
Fails when a list is missing or short, when a named piece is not on the model, or when the whole part is one plain lump: a block, disc or blob without a single recess, step or second piece.
A keyhole, or any slot a key, coin, card or disc goes into, is a real opening, measured from the front: "slot": {"shape": "level slot with a crescent beside it", "mm": [length, width], "depth": how far one sees in}. A strip laid on top, a painted line or a dent too shallow fails.
Really that plain on the real one: "plain": "why, and the photo that shows it". --plan looks at the lists only, before anything is shaped."""
import sys,json,re,fnmatch,tempfile
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from drawings_check import load,pieces
SMALL=re.compile(r'\b(door ?handle|handle|switch|button|knob|lever|key|keypad|keyhole|lock|latch|speaker|grille|vent|gauge|dial|meter|pedal|plug|socket|outlet|jack|port|lamp|light|lens|mirror|buckle|tap|faucet|valve|crank|remote|joystick|visor|hinge|caster|clasp|zipper|badge|nozzle|control|cigarette lighter|microphone|camera|horn)s?\b',re.I)
KEYED=re.compile(r'key ?hole|key ?slot|key ?way|key ?cylinder|key switch|lock cylinder|ignition (lock|switch)|padlock|lock with (its )?key|(coin|card|bill|disc|ticket|mail) slot',re.I)
KEYPIECE=re.compile(r'key(hole|slot|way|cyl|lock)|padlock|ignitionlock|(coin|card|bill|disc|ticket)slot',re.I)
def opening(T,own):
 "Sizes (length, width, depth in mm) of every opening seen from the front in a piece, from whichever of its six sides shows the deepest. Everything of the model that lies before it counts, so a covered hole is no hole."
 from scipy import ndimage
 A=T[own];v=A.reshape(-1,3);c=v.mean(0);R=np.linalg.norm(v-c,axis=1).max();near=T[(np.linalg.norm(T.mean(1)-c,axis=1)<R+20)|own];best=[]
 n=np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]);a=np.linalg.norm(n,axis=1);n=n[a>1e-9]/a[a>1e-9,None];_,X=np.linalg.eigh((n*a[a>1e-9,None]).T@n)
 for w in (*X.T,*-X.T):
  u=np.cross(w,(1,0,0) if abs(w[0])<.8 else (0,1,0));u/=np.linalg.norm(u);B=np.stack([u,np.cross(w,u),w],1);Q=(near-c)@B;q=(v-c)@B;lo,hi=q.min(0),q.max(0);h=max(.12,(hi-lo)[:2].max()/160);W=int((hi[0]-lo[0])/h)+3;H=int((hi[1]-lo[1])/h)+3;Z=np.full((H,W),-1e9)
  for t in Q:
   i0,j0=np.maximum(np.floor((t[:,:2].min(0)-lo[:2])/h).astype(int),-1)+1;i1,j1=np.minimum(np.ceil((t[:,:2].max(0)-lo[:2])/h).astype(int)+1,(W-2,H-2))+1
   if i0>=i1 or j0>=j1 or t[:,2].min()>hi[2]+15:continue
   x,y=np.meshgrid(lo[0]+(np.arange(i0,i1)-1)*h,lo[1]+(np.arange(j0,j1)-1)*h);a_,b_,c_=t;d=(b_[1]-c_[1])*(a_[0]-c_[0])+(c_[0]-b_[0])*(a_[1]-c_[1])
   if abs(d)<1e-9:continue
   k=((b_[1]-c_[1])*(x-c_[0])+(c_[0]-b_[0])*(y-c_[1]))/d;l=((c_[1]-a_[1])*(x-c_[0])+(a_[0]-c_[0])*(y-c_[1]))/d;s=(k>=-1e-6)&(l>=-1e-6)&(k+l<=1+1e-6);z=k*a_[2]+l*b_[2]+(1-k-l)*c_[2];S=Z[j0:j1,i0:i1];S[s]=np.maximum(S[s],z[s])
  seen=Z>-1e8
  if not seen.any():continue
  top=np.percentile(Z[seen&(Z>hi[2]-.6*(hi[2]-lo[2]))],50) if (seen&(Z>hi[2]-.6*(hi[2]-lo[2]))).any() else hi[2]
  for deep in (.6,1.5,3.,5.,8.):
   L,m=ndimage.label(Z<top-deep)
   for i in range(1,m+1):
    y,x=np.nonzero(L==i)
    if min(y.min(),x.min())<1 or y.max()>H-2 or x.max()>W-2 or len(y)<6:continue
    P=np.stack([x,y],1)*h;P=P-P.mean(0);e=np.linalg.eigh(np.cov(P.T)+1e-9*np.eye(2))[1];s=np.ptp(P@e,axis=0)+h;f=Z[L==i];best.append((float(s.max()),float(len(y)*h*h/s.max()),float(top-np.median(f[f>-1e8])) if (f>-1e8).any() else 99.))
 return best
def keyed(q,T,N):
 "Is the slot of a keyed part really there, in the size the plan gives?"
 s=q.get('slot') or {};w=q.get('part','?')
 try:L,B=sorted(map(float,s['mm']),reverse=True);D=float(s['depth']);assert L>0<B and D>=1 and len(str(s.get('shape','')))>7
 except Exception:return [f'{w}: something goes into it, so give the opening of the real one, "slot": {{"shape", "mm": [length, width], "depth"}} (at least 1 mm deep)']
 if T is None:return []
 out=[]
 for k in sorted({k for k in set(N) if k and KEYPIECE.search(k) and any(fnmatch.fnmatchcase(k,z) for z in q['pieces'])} or {k for k in set(N) if k and any(fnmatch.fnmatchcase(k,z) for z in q['pieces'])}):
  O=opening(T,N==k)
  if any(.6*L<=l<=1.5*L and .5*B<=b<=2.*B and d>=.6*D for l,b,d in O):continue
  o=max(O,key=lambda o:o[2],default=None);out.append(f"{w}: {k} has no open slot of {L:g} x {B:g} mm, {D:g} mm deep ("+(f'deepest found {o[0]:.1f} x {o[1]:.1f}, {o[2]:.1f} deep' if o else 'its face is closed')+')')
 return out
def dents(t):
 "How deep the deepest recess of a piece is, as a share of its middle side: near 0 for a block, disc or blob, whichever way its faces are turned."
 v=np.unique(t.reshape(-1,3).round(2),axis=0);s=np.sort(np.ptp(v,axis=0))[1];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);l=np.linalg.norm(n,axis=1);k=l>1e-6
 if not k.any() or s<1e-6:return 0.
 n=n[k]/l[k,None];h=(v@n.T)-(t[k,0]*n).sum(1);return float(np.minimum(h.max(0),-h.min(0)).max()/s)
def judge(J,names=None,shape=None,near=None):
 "names: pieces of the model, None while planning. shape: triangles by piece."
 out=[];n=0;has=[z for q in (J or {}).get('parts',[]) if q.get('pieces') and KEYED.search(q.get('part','')) for z in q['pieces']]
 lone=sorted(k for k in names or () if KEYPIECE.search(k) and not any(fnmatch.fnmatchcase(k,z) for z in has))
 if lone:out.append(f"{', '.join(lone[:6])}: a keyhole or slot needs its own line in the parts list (key cylinder, coin slot ...) with the size of its opening")
 for q in (J or {}).get('parts',[]):
  w=q.get('part','?')
  if not q.get('pieces') or not (SMALL.search(w) or KEYED.search(w)):continue
  if KEYED.search(w):out+=keyed(q,*(near or (None,None)))
  n+=1;F=q.get('features',[]);ok=[f for f in F if len(str(f.get('what','')))>7 and len(str(f.get('on','')))>2]
  if q.get('plain'):
   if len(str(q['plain']))<20:out.append(f'{w}: say why it is really that plain, and which photo shows it')
   continue
  if len(str(q.get('close_up','')))<5:out.append(f'{w}: which close-up photo was it built from? (close_up)')
  if len(ok)<3:out.append(f'{w}: only {len(ok)} features of the real one are listed, look closer and list at least 3 (what, on)')
  if names is None:continue
  lost=[f['on'] for f in ok if not f['on'].startswith('paint') and not fnmatch.filter(names,f['on'])]
  if lost:out.append(f"{w}: the model has no piece {', '.join(lost)}")
  if shape is not None:
   P={k for k in shape if any(fnmatch.fnmatchcase(k,z) for z in q['pieces'])};kinds={re.sub(r'\d+','',re.sub(r'(_hex|_pt12)$','',k)) for k in P}
   if P and len(kinds)<2 and max(dents(shape[k]) for k in P)<.03:out.append(f'{w}: one plain lump ({sorted(P)[0]}), the real one has its own parts, recesses and steps')
 return out,n
def run(d,plan=False):
 d=Path(d).resolve();J=load(d)
 if not J:return ['no drawings.json: list the parts and what their close-ups show'],0
 if plan:return judge(J)
 from assembly_check import named
 G=named(d);return judge(J,pieces(d),{k:G[0][G[1]==k] for k in set(G[1])-{''}} if G else None,G[:2] if G else None)
def test():
 a=np.linspace(0,2*np.pi,17)
 def loft(R):
  R=np.array(R,float);t=[]
  for i in range(len(R)-1):
   for j in range(16):A,B,C,D=R[i,j],R[i,j+1],R[i+1,j+1],R[i+1,j];t+=[(A,B,C),(A,C,D)]
  return np.array(t)
 ring=lambda r,z:np.stack([r*np.cos(a),r*np.sin(a),0*a+z],1)
 disc=loft([ring(0,0),ring(20,0),ring(20,8),ring(0,8)]);dish=loft([ring(0,0),ring(20,0),ring(20,8),ring(15,8),ring(0,3)])
 assert dents(disc)<.01 and dents(dish)>.05 and dents(dish[:,::-1])>.05
 f=[dict(what='pill-shaped rocker',on='rocker*'),dict(what='white arrows at the ends',on='paint: rocker'),dict(what='dished top face',on='rocker*')];p=dict(part='window switch',pieces=['rocker*'],close_up='switch1.jpg',features=f);N=['rocker0','plate'];S=dict(rocker0=dish,plate=disc);j=lambda **k:dict(parts=[dict(p,**k)])
 good=[(j(),S),(j(pieces=['rocker*','plate']),dict(rocker0=disc,plate=disc)),(j(features=[],plain='a bare steel ball, photo knob3.jpg',part='knob'),S),(dict(parts=[dict(part='side panel',pieces=['plate'])]),S),(dict(parts=[dict(part='lock rod',left_out='inside the door')]),S)]
 bad=[(j(),dict(rocker0=disc)),(j(features=f[:2]),S),(j(close_up=''),S),(j(features=[]),S),(j(features=f+[dict(what='metal clip below',on='clip*')]),S),(j(plain='yes'),S),(j(part='Door handles',features=[]),S)]
 for J,s in good:assert not judge(J,N,s)[0],judge(J,N,s)
 for J,s in bad:assert judge(J,N,s)[0],J
 assert not judge(j())[0] and judge(j(features=f[:1]))[0]
 # a lock face 17 mm wide: one with a real slot, one with a strip laid on it, one with a slot too shallow, one whose slot is covered
 def quad(x0,x1,y0,y1,z0,z1=None):
  z1=z0 if z1 is None else z1;A,B,C,D=[np.array(p,float) for p in((x0,y0,z0),(x1,y0,z0 if x0!=x1 else z1),(x1,y1,z1),(x0,y1,z1 if x0!=x1 else z0))];return [(A,B,C),(A,C,D)]
 def lock(deep):return np.array(quad(-8,8,1.2,8,0)+quad(-8,8,-8,-1.2,0)+quad(-8,-4.6,-1.2,1.2,0)+quad(4.6,8,-1.2,1.2,0)+quad(-4.6,4.6,-1.2,1.2,-deep)+quad(-8,8,-8,8,-9))
 k=dict(part='key cylinder',pieces=['keycyl*'],close_up='lock.jpg',features=[dict(what='dished steel cap',on='keycyl*')]*3,slot=dict(shape='level slot',mm=[9.2,2.4],depth=5));K=dict(parts=[k]);cap=np.array(quad(-8,8,-8,8,0)+quad(-8,8,-8,8,-9)+quad(-4.6,4.6,-1.2,1.2,.4));lid=np.array(quad(-9,9,-9,9,1.))
 go=lambda *P:judge(K,[n_ for n_,_ in P],{n_:t for n_,t in P},(np.concatenate([t for _,t in P]),np.concatenate([np.full(len(t),n_,dtype=object) for n_,t in P])))[0]
 assert not go(('keycylL',lock(5.))),go(('keycylL',lock(5.)))
 for P in([('keycylL',cap)],[('keycylL',lock(.8))],[('keycylL',lock(5.)),('lid',lid)],[('keycylL',lock(5.)),('keycylR',cap)]):assert go(*P),P[0][0]
 assert judge(dict(parts=[{a:b for a,b in k.items() if a!='slot'}]))[0] and judge(j(),N+['keyholeL'],S)[0]
 print(f'detail: {len(good)+2} good parts pass, {len(bad)+7} bad ones fail')
if __name__=='__main__':
 sys.stdout.reconfigure(encoding='utf8')
 if sys.argv[1:]==['--test']:test()
 elif not sys.argv[1:]:print(__doc__)
 else:
  bad=0;plan='--plan' in sys.argv
  for a in [a for a in sys.argv[1:] if a!='--plan']:b,n=run(a,plan);bad+=bool(b);print('\n'.join('DETAIL '+q for q in b) or f'ok   {n} small parts carry what their close-ups show')
  sys.exit(bad>0)
