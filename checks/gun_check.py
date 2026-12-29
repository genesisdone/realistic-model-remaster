"""gun_check.py MODEL | --pass ATTACHMENT | --test : what a gun needs on top of every other check.
--pass runs every check on the model of an attachment, paint and sizes too, and only then writes checks/passed.json.
fit.json "gun": {
 "original": "file.npz with v (metres, z up) and f, or T": the game's own gun, already on the model's axes,
 "outline": {"least": .9, "why": "needed when it is set lower than .9"},
 "tags": {"file": "tags.json: {name: [x,y,z] mm} as the game's file has them", "at": {name: [x,y,z] mm on the model}, "moved": {name: "reason"}},
 "held": {"eye": [x,y,z] mm, "aim": [x,y,z] mm, "fov": degrees top to bottom, "lines": 1440, "source": "where the camera was read"},
 "attachments": [{"name", "model": "folder of its own model", "at": [x,y,z] mm, "off": ["gun pieces taken away"], "touch": {"gun piece": "reason"}, "source"}],
 "built_in": {"grip_walnut": "reason why it is no model of its own"}  or  "no_attachments": "reason"}
Its shading must be baked part by part (art/baked_parts.json): nothing that moves or comes off may leave a shadow on the gun.
Every attachment is a model like any other: it must have passed all of its own checks as it is now (checks/passed.json). Then it is put on the gun and measured there."""
import fnmatch,hashlib,json,subprocess,sys
from pathlib import Path
import cv2 as cv,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from travel_check import apart,cuts,model
LEAST,TAG,SEAT,SHARP=.90,2.,.3,1. # share of the outlines that agree; mm a tag may be off; mm between mount and rail; texture dots for each dot on the screen
KEEP=('shape.py','paint.py','model.json','fit.json','drawings.json','fasteners.json','match.json')
said=lambda x,n=20:len(str(x or '').strip())>=n
mm=lambda p:'('+', '.join(f'{x:.0f}' for x in p)+') mm'
def state(d):
 "One number for all that a passed check spoke about."
 d=Path(d);h=hashlib.sha1()
 for p in [d/f for f in KEEP]+sorted((d/'game').glob('*_LOD*.glb')):
  if p.is_file():h.update(p.name.encode());h.update(p.read_bytes())
 return h.hexdigest()
def passed(d):
 f=Path(d)/'checks/passed.json'
 try:return json.loads(f.read_text(encoding='utf8')).get('state')==state(d)
 except (OSError,ValueError):return False
def note(d):(Path(d)/'checks').mkdir(exist_ok=True);(Path(d)/'checks/passed.json').write_text(json.dumps(dict(state=state(d))),encoding='utf8')
def every(d,here=Path(__file__).resolve().parent):
 "All checks of an ordinary model -> names of those that fail."
 if (here.parent/'remaster.py').is_file():
  import run_checks;return [k for k,v in run_checks.run(d).items() if v[0]]
 return [k for k in('finish_check.py','paint_check.py','size_check.py') if subprocess.run([sys.executable,'-X','utf8',str(here/k),str(d)]).returncode]
def pass_(d,run=every):
 bad=run(Path(d))
 if bad:(Path(d)/'checks/passed.json').unlink(missing_ok=True);print('NOT PASSED: '+', '.join(bad));return False
 note(d);print('passed, as it is now');return True
def mask(T,k,lo,size,step):
 im=np.zeros(size[::-1],np.uint8);P=np.round((np.delete(T,k,2)-lo)/step*16).astype(np.int32)
 for t in P:cv.fillConvexPoly(im,t,1,lineType=8,shift=4)
 return im
def outlines(A,B):
 "Share of the two outlines that agree, seen along each axis."
 out={}
 for k,n in((0,'side'),(1,'front'),(2,'top')):
  P=np.delete(np.concatenate([A,B]).reshape(-1,3),k,1);lo,hi=P.min(0),P.max(0);step=(hi-lo).max()/900;size=tuple(np.ceil((hi-lo)/step).astype(int)+2);a,b=(mask(T,k,lo,size,step).astype(bool) for T in(A,B));out[n]=(a&b).sum()/max((a|b).sum(),1)
 return out
def sharp(T,U,tex,H):
 "Texture dots for each dot of the screen on the faces the player sees in the hand: (middle, share of the picture below half)."
 eye=np.asarray(H['eye'],float)/1000;c=T.mean(1);n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);A=np.linalg.norm(n,axis=1)/2;v=eye-c;d=np.linalg.norm(v,axis=1);cosv=(n*v).sum(1)/np.maximum(2*A*d,1e-15)
 z=(np.asarray(H['aim'],float)/1000-eye);z/=np.linalg.norm(z);half=np.radians(H['fov'])/2;w=-(v/d[:,None])@z;k=(cosv>.15)&(w>np.cos(half*1.6))&(A>1e-12)
 if not k.any():return None
 f=H.get('lines',1440)/(2*np.tan(half));seen=A[k]*cosv[k]/d[k]**2*f*f;t=U[k]*tex[k][:,None];e,g=t[:,1]-t[:,0],t[:,2]-t[:,0];ta=abs(e[:,0]*g[:,1]-e[:,1]*g[:,0])/2;r=np.sqrt(ta/np.maximum(A[k],1e-15))/(f/d[k]) # face on
 o=np.argsort(r);s=np.cumsum(seen[o]);return float(r[o][np.searchsorted(s,s[-1]/2)]),float(seen[r<SHARP/2].sum()/seen.sum())
def baked(d,names):
 "Was the shading baked part by part, on this very shape, with nothing that moves or comes off beside what stays?"
 d=Path(d);J=lambda f:json.loads((d/f).read_text(encoding='utf8')) if (d/f).is_file() else None
 b=J('art/baked_parts.json')
 if not b:return ['the shading was not baked part by part (model.json "bake": "parts", then bake again)']
 out=[];l=d/'art/laid.txt';fix=set(b.get('sets',{}).get('fixed',[]));has={n for v in b.get('sets',{}).values() for n in v}
 if l.is_file() and l.read_text().strip()!=b.get('laid'):out.append('the part by part bake is older than the shape')
 P=(J('drawings.json') or {}).get('parts',[]);out+=[f'part {p["part"]} was not baked by itself' for p in P if any(fnmatch.filter(has,q) for q in p.get('pieces',[])) and p['part'] not in b.get('parts',{})]
 for w in (J('fit.json') or {}).get('travel',[]):
  k=sorted(n for n in fix if any(fnmatch.fnmatchcase(n,q) for q in w['on']))
  if k:out.append(f'{w["name"]} moves, but {", ".join(k[:3])} was baked as if it never did: its shadow stays behind on the gun')
 return out
def judge(d,T,N,G,S,load=model,U=None,tex=None):
 "Everything that is wrong, one line each. T metres, N piece names, S = fit.json gun."
 d=Path(d);N=np.asarray(N).astype(str);names=sorted(set(N));out=[]
 if not S:return ['fit.json has no "gun": original, tags, held view and attachments are not described']
 out+=baked(d,names);f=d/str(S.get('original',''))
 if not f.is_file():out.append('no file of the game\'s own gun to compare the outline with')
 else:
  z=np.load(f);B=z['T'].astype(float) if 'T' in z else z['v' if 'v' in z else 'p'][z['f' if 'f' in z else 'faces']].astype(float);o=S.get('outline') or {};least=float(o.get('least',LEAST))
  if least<LEAST and not said(o.get('why')):out.append(f'outline: {least} is asked for instead of {LEAST}, without a reason');least=LEAST
  out+=[f'outline from the {k}: only {v:.3f} of it agrees with the game\'s gun, {least:.2f} wanted' for k,v in outlines(T,B).items() if v<least]
 t=S.get('tags') or {};f=d/str(t.get('file',''))
 if not f.is_file():out.append('no file with the hand and muzzle points of the game\'s gun')
 else:
  J=json.loads(f.read_text(encoding='utf8'));at=t.get('at') or {}
  if not J:out.append('the file with the hand and muzzle points is empty')
  for n,p in J.items():
   if n not in at:out.append(f'point {n} of the game\'s gun is not on the model');continue
   e=float(np.linalg.norm(np.subtract(at[n],p)))
   if e>TAG and not said((t.get('moved') or {}).get(n)):out.append(f'point {n} lies {e:.1f} mm away from where the game has it')
 H=S.get('held') or {}
 if not all(k in H for k in('eye','aim','fov')) or not said(H.get('source'),12):out.append('held view: eye, aim, fov and their source are needed')
 elif U is not None:
  r=sharp(T,U,tex,H)
  if r is None:out.append('held view: the gun is not in the picture')
  elif r[0]<SHARP or r[1]>.1:out.append(f'held view: {r[0]:.2f} texture dots for each dot on the screen ({SHARP:g} wanted), {100*r[1]:.0f} % of the view has less than half')
 L=S.get('attachments') or []
 if not L and not said(S.get('no_attachments')):out.append('no attachments listed and no reason why there are none')
 out+=[f'{n}: say why it is no model of its own' for n,w in (S.get('built_in') or {}).items() if not said(w)]
 for a in L:
  n=a.get('name','?');q=d/str(a.get('model',''))
  if not a.get('model') or not (q/'model.json').is_file():out.append(f'{n}: no model of its own, so its parts were never checked');continue
  if not passed(q):out.append(f'{n}: has not passed all its own checks as it is now, parts and photos included')
  out+=[f'{n}: {x}' for x in baked(q,None)]
  if not said(a.get('source'),12):out.append(f'{n}: no source for how it is mounted')
  try:A,An=load(q)
  except SystemExit as e:out.append(f'{n}: {e}');continue
  A=A+np.asarray(a.get('at',(0,0,0)),float)/1000;off=np.array([any(fnmatch.fnmatchcase(x,p) for p in a.get('off',[])) for x in N],bool);touch={p for p,w in (a.get('touch') or {}).items() if said(w,15) and p!='*'}
  for p in a.get('off',[]):
   if not fnmatch.filter(names,p):out.append(f'{n}: takes away {p}, but the gun has no such piece')
  B,Bn=T[~off],N[~off];ok=np.array([any(fnmatch.fnmatchcase(x,p) for p in touch) for x in Bn],bool);i,j=cuts(A,B[~ok]);hit=sorted(set(Bn[~ok][j]))
  if hit:out.append(f'{n}: cuts into {", ".join(hit[:4])} at {mm(A[i].reshape(-1,3).mean(0)*1000)}')
  e=0. if hit or (ok.any() and len(cuts(A,B[ok])[0])) else apart(A,B,SEAT*20)
  if e>SEAT:out.append(f'{n}: does not sit on the gun, '+(f'{e:.1f} mm of air' if e<SEAT*20 else f'more than {SEAT*20:g} mm of air'))
 return out
def test():
 import tempfile
 def box(a,b):
  a,b=np.array(a,float),np.array(b,float);v=np.array([[x,y,z] for x in(a[0],b[0]) for y in(a[1],b[1]) for z in(a[2],b[2])]);return np.array([[v[q[0]],v[q[i]],v[q[i+1]]] for q in((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)) for i in(1,2)])/1000
 with tempfile.TemporaryDirectory() as t:
  t=Path(t);g=t/'Gun/R1';s=t/'Sight/R1';[(p/'game').mkdir(parents=True) for p in(g,s)];(s/'model.json').write_text('{"name":"Sight"}');(s/'game/Sight_LOD0.glb').write_text('x');note(s);[(p/'art').mkdir() for p in(g,s)];BK=lambda p,**k:(p/'art/baked_parts.json').write_text(json.dumps({**dict(laid='1',parts={'body':['body'],'grip':['grip']},sets={'fixed':['body','grip','rail']}),**k}));BK(g);BK(s)
  T=np.concatenate([box((-10,-100,0),(10,100,30)),box((-8,-100,-90),(8,-60,-.1)),box((-5,-30,30.1),(5,30,34))]);N=np.repeat(['body','grip','rail'],12);np.savez(g/'game.npz',T=T);(g/'tags.json').write_text('{"muzzle":[0,100,15],"hand":[0,-80,-40]}')
  U=np.tile(np.array([[[0,0],[1,0],[1,1]],[[0,0],[1,1],[0,1]]],float),(18,1,1));tex=lambda n:np.full((36,2),n,float);sight=lambda q:(box((-6,-20,0),(6,20,25)),np.repeat(['tube'],12))
  def S(**k):return {**dict(original='game.npz',tags=dict(file='tags.json',at=dict(muzzle=[0,100,15],hand=[0,-80,-40])),held=dict(eye=[60,-420,120],aim=[0,0,10],fov=60,source='test drawing, page one'),attachments=[dict(name='sight',model='../../Sight/R1',at=[0,0,34.1],source='test drawing, page one')]),**k}
  run=lambda S,T=T,n=4096,load=sight:judge(g,T,N,None,S,load,U,tex(n));bad=lambda word,S,**k:(lambda r:[r] if len(r)==1 and word in r[0] else sys.exit(f'the test wanted "{word}" alone and got {r}'))(run(S,**k))
  assert run(S())==[],run(S())
  bad('has no "gun"',{});bad('no file of the game',S(original='none.npz'));bad('texture dots',S(),n=64);bad('no attachments listed',S(attachments=[]));assert run(S(attachments=[],no_attachments='the game never puts anything on this gun'))==[]
  (g/'art/baked_parts.json').unlink();bad('not baked part by part',S());BK(g);(g/'art/laid.txt').write_text('2');bad('older than the shape',S());BK(g,laid='2')
  (g/'drawings.json').write_text('{"parts":[{"part":"rail","pieces":["rail"]}]}');bad('rail was not baked by itself',S());(g/'drawings.json').unlink();(g/'fit.json').write_text('{"travel":[{"name":"lever","on":["grip"]}]}');bad('shadow stays behind',S());BK(g,laid='2',sets={'fixed':['body','rail'],'moves: lever':['grip']});assert run(S())==[],run(S())
  (s/'art/baked_parts.json').unlink();bad('sight: the shading was not baked',S());BK(s)
  W=T.copy();W[12:24,:,2]*=.4;r=run(S(),T=W);assert any('outline from the side' in x for x in r),r # grip far too short
  assert any('without a reason' in x for x in run(S(outline=dict(least=.2)),T=W)) and run(S(outline=dict(least=.2,why='the user chose a short grip, a test')),T=W)==[]
  q=S();q['tags']['at']=dict(muzzle=[0,100,15]);bad('hand of the game',q);q['tags']['at']=dict(muzzle=[0,92,15],hand=[0,-80,-40]);bad('8.0 mm away',q);q['tags']['moved']=dict(muzzle='longer muzzle device after the concept art');assert run(q)==[]
  q=S();q['attachments'][0]['at']=[0,0,37];bad('does not sit',q);q['attachments'][0]['at']=[0,0,31];bad('cuts into rail',q);q['attachments'][0]['off']=['rial'];assert any('no such piece' in x for x in run(q));q['attachments'][0].update(off=['rail'],at=[0,0,30.1]);assert run(q)==[]
  q=S();q['attachments'][0]['model']='';bad('never checked',q);(s/'paint.py').write_text('changed');bad('has not passed',S());assert not pass_(s,lambda d:['paint']) and not passed(s) and pass_(s,lambda d:[]) and passed(s);assert run(S())==[]
 print('ok   the gun check refuses what it must')
if __name__=='__main__':
 if '--test' in sys.argv:test();sys.exit()
 if '--pass' in sys.argv:sys.exit(not pass_(Path(sys.argv[-1]).resolve()))
 from fit_check import load as glb
 d=Path(sys.argv[1]).resolve();S=json.loads((d/'fit.json').read_text(encoding='utf8')).get('gun');T,N=model(d);G=glb(sorted((d/'game').glob('*_LOD0.glb'))[0]);r=judge(d,T,N,None,S,U=G['uv'],tex=np.array(G['texels'],float)[G['mat']])
 print('\n'.join('GUN '+x for x in r) or 'ok   outline, points, held view and every attachment');sys.exit(bool(r))
