"""python detail_check.py MODEL_FOLDER ...     python detail_check.py --plan MODEL_FOLDER     python detail_check.py --test
Small parts are built as carefully as big ones. Everything a hand touches or an eye goes to (handles, switches, buttons, knobs, speakers, locks, latches, lamps, gauges, plugs, vents, pedals, mirrors ...) is made of its real sub-parts.
Each such part in drawings.json carries the close-up photo and at least three things that photo shows, each with the place where the model has it:
{"part": "window switch", "pieces": ["switch*"], "close_up": "driversmasteractual1.jpg, page address", "features": [{"what": "pill-shaped rocker with a dished top", "on": "switchrocker*"}, {"what": "white arrow at both ends", "on": "paint: switchrocker"}, {"what": "sunk well round the rocker", "on": "switchwell*"}]}
Fails when a list is missing or short, when a named piece is not on the model, or when the whole part is one plain lump: a block, disc or blob without a single recess, step or second piece.
Really that plain on the real one: "plain": "why, and the photo that shows it". --plan looks at the lists only, before anything is shaped."""
import sys,json,re,fnmatch,tempfile
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from drawings_check import load,pieces
SMALL=re.compile(r'\b(door ?handle|handle|switch|button|knob|lever|key|keypad|keyhole|lock|latch|speaker|grille|vent|gauge|dial|meter|pedal|plug|socket|outlet|jack|port|lamp|light|lens|mirror|buckle|tap|faucet|valve|crank|remote|joystick|visor|hinge|caster|clasp|zipper|badge|nozzle|control|cigarette lighter|microphone|camera|horn)s?\b',re.I)
def dents(t):
 "How deep the deepest recess of a piece is, as a share of its middle side: near 0 for a block, disc or blob, whichever way its faces are turned."
 v=np.unique(t.reshape(-1,3).round(2),axis=0);s=np.sort(np.ptp(v,axis=0))[1];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);l=np.linalg.norm(n,axis=1);k=l>1e-6
 if not k.any() or s<1e-6:return 0.
 n=n[k]/l[k,None];h=(v@n.T)-(t[k,0]*n).sum(1);return float(np.minimum(h.max(0),-h.min(0)).max()/s)
def judge(J,names=None,shape=None):
 "names: pieces of the model, None while planning. shape: triangles by piece."
 out=[];n=0
 for q in (J or {}).get('parts',[]):
  w=q.get('part','?')
  if not q.get('pieces') or not SMALL.search(w):continue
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
 G=named(d);return judge(J,pieces(d),{k:G[0][G[1]==k] for k in set(G[1])-{''}} if G else None)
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
 print(f'detail: {len(good)+1} good parts pass, {len(bad)+1} bad ones fail')
if __name__=='__main__':
 sys.stdout.reconfigure(encoding='utf8')
 if sys.argv[1:]==['--test']:test()
 elif not sys.argv[1:]:print(__doc__)
 else:
  bad=0;plan='--plan' in sys.argv
  for a in [a for a in sys.argv[1:] if a!='--plan']:b,n=run(a,plan);bad+=bool(b);print('\n'.join('DETAIL '+q for q in b) or f'ok   {n} small parts carry what their close-ups show')
  sys.exit(bad>0)
