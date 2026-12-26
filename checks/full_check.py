"""python full_check.py MODEL_FOLDER [--fast]      python full_check.py --test
The strict look, part by part: is every part, and every piece of it that can be seen, like the real item, and does it make sense where it sits?
It runs light_check.py and every other check there is (photos, sizes, outlines, own texture run, screws, parts list ...), and then goes through the parts list:
 seen        a piece you can see on the finished model belongs to no part of drawings.json, or its part says it is hidden
 compared    a piece you can see was never compared with the photo of its part: it stands in no outline, size, gap, level, feature or paint line
 real photo  a part you can see has no photo of the real one
 sense       a part does not say what it is for ("does"), touches nothing, or does not touch what holds it ("held_by")
In drawings.json each part says:
 "does": "lets oil out when the case is emptied"      what the real one is for, in a few words
 "held_by": ["gearbox case"]                          the parts it is fixed to, by their names in the list; "world" for the ground, a wall or a part of another model
 "hangs": "why"                                       only for a part that really touches nothing
Writes checks/full.txt and checks/full.html: every part with its photo, the model beside it and all that was found on it. The page shows other people's photos: keep it to yourself, do not publish it.
python full_check.py MODEL_FOLDER --shape F.npz   while shaping: only seen, compared, real photo and sense, on the grey shape (T in metres, N piece names)
--fast sorts the reports of the last run again instead of measuring everything anew."""
import sys,json,re,base64,html,time,fnmatch
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import run_checks
lst=lambda z:[z] if isinstance(z,str) else list(z or [])
bare=lambda k:str(k).split('~')[0]
fits=lambda k,z:any(fnmatch.fnmatchcase(k,q) or fnmatch.fnmatchcase(bare(k),q) for q in lst(z))
LEAST=12 # pixels of about 1/900 of the model: smaller than that nobody sees it
def visible(T,N,px=900):
 "{piece: most pixels it shows from any of 14 sides}"
 from fit_check import pixels
 step=max(np.ptp(T.reshape(-1,3),axis=0))/px;U,C=np.unique(N,return_inverse=True);M=np.zeros(len(U),int)
 D=[(a,b,c) for a in(-1,0,1) for b in(-1,0,1) for c in(-1,0,1) if abs(a)+abs(b)+abs(c) in(1,3)]
 for d in D:p,h,f,up,_,_=pixels(T,np.array(d,float)/np.linalg.norm(d),step);i=np.r_[True,p[1:]!=p[:-1]];M=np.maximum(M,np.bincount(C[f[i]],minlength=len(U)))
 return dict(zip(U.tolist(),M.tolist()))
def cloud(T,step,most=60000):
 "Corners and evenly spread points of these triangles."
 a=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1)/2;n=int(min(most,max(200,a.sum()/step**2*3)));r=np.random.default_rng(1)
 if a.sum()<=0:return T.reshape(-1,3)
 i=r.choice(len(T),n,p=a/a.sum());u,v=r.random((2,n,1));k=u+v>1;u,v=np.where(k,1-u,u),np.where(k,1-v,v);return np.r_[T.reshape(-1,3),T[i,0]*(1-u-v)+T[i,1]*u+T[i,2]*v]
def touching(T,N,P,near=1.):
 "Which parts touch: {part: {other part: gap in mm}}, for gaps under about a millimetre."
 from scipy.spatial import cKDTree
 size=np.ptp(T.reshape(-1,3),axis=0).max();step=max(.4,size/900);C={}
 for q in P:
  m=np.array([fits(k,q['pieces']) for k in np.unique(N)])[np.unique(N,return_inverse=True)[1]]
  if m.any():X=cloud(T[m],step);C[q['part']]=(X,cKDTree(X),X.min(0),X.max(0))
 out={k:{} for k in C};K=list(C);r=near+step
 for i,a in enumerate(K):
  for b in K[i+1:]:
   A,B=C[a],C[b]
   if ((A[2]-r>B[3])|(B[2]-r>A[3])).any():continue
   s,t=(A,B) if len(A[0])<len(B[0]) else (B,A);X=s[0][((s[0]>=t[2]-r)&(s[0]<=t[3]+r)).all(1)]
   if len(X):
    g=float(t[1].query(X,distance_upper_bound=r)[0].min())
    if np.isfinite(g):out[a][b]=out[b][a]=max(0.,g-step)
 return out
def screws(d):
 "Names of the screws, bolts and nuts that fastener_check.py holds against the real ones."
 for n in('fasteners.json','plan.json'):
  p=Path(d)/n
  if p.is_file():
   q=json.loads(p.read_text(encoding='utf8'));q=q.get('fasteners') if isinstance(q,dict) else q
   if q:return [k for z in q for k in lst(z.get('pieces'))]
 return []
def judge(J,T,N,V=None,G=None,bolts=()):
 "-> ({part: [(FAIL or LOOK, sentence)]}, [the same for the whole model], pieces per part, neighbours)"
 from fastener_check import fits as known
 J=J or {};P=[q for q in J.get('parts',[]) if q.get('pieces')];U=sorted(set(N.tolist())-{''});V=V or visible(T,N);G=G if G is not None else touching(T,N,P);F={q['part']:[] for q in P};W=[];mine={q['part']:[k for k in U if fits(k,q['pieces'])] for q in P};seen=[k for k in U if V.get(k,0)>=LEAST]
 stray=sorted({bare(k) for k in seen if not any(fits(k,q['pieces']) for q in P)})
 if stray:W.append(('FAIL',f"{len(stray)} pieces can be seen, but belong to no part of the parts list, so nothing about them was compared with a real one: "+', '.join(stray[:25])+(' ...' if len(stray)>25 else '')))
 if V.get('',0)>=LEAST:W.append(('LOOK','some of the surface has no piece name, nothing can be said about it'))
 for q in P:
  n=q['part'];o=F[n];m=q.get('match') or {};s=[k for k in mine[n] if k in seen]
  if not mine[n]:o.append(('FAIL','none of its pieces is on the model'));continue
  if s and 'hidden' in m and not (q.get('own_photo') or {}).get('file'):o.append(('FAIL','it says nobody can see it, but '+', '.join(sorted({bare(k) for k in s})[:6])+' can be seen'))
  if s and 'same_as' not in m:
   if not q.get('own_photo') and not q.get('only_photo'):o.append(('FAIL','it can be seen, but has no photo of the real one'))
   lines=[]
   def collect(z):
    if isinstance(z,dict):
     for k,v in z.items():
      if k in('on','a','b','pieces','piece','button','panel') and isinstance(v,(str,list)):lines.extend(t for t in lst(v) if isinstance(t,str) and t.strip('*'))
      else:collect(v)
    elif isinstance(z,list):[collect(v) for v in z]
   for k in('match','features','sizes','curves','paint'):collect(q.get(k))
   if isinstance(q.get('match'),dict) and q['match'].get('outline') is True:lines+=lst(q['pieces'])
   lone=sorted({bare(k) for k in s if not fits(k,lines) and not any(known(b,bare(k)) for b in bolts)})
   if lone:o.append(('FAIL','can be seen, but was never compared with the photo: '+', '.join(lone[:12])+(' ...' if len(lone)>12 else '')))
  if len(re.sub(r'\W','',str(q.get('does',''))))<12:o.append(('FAIL','what is the real one for? Write it as "does". If you cannot, it may not belong here'))
  if not G.get(n) and len(str(q.get('hangs','')))<12 and 'world' not in lst(q.get('held_by')):o.append(('FAIL','touches no other part: nothing holds it. Write "hangs" with the reason if that is true of the real one'))
  for b in lst(q.get('held_by')):
   if b=='world':continue
   if b not in F:o.append(('FAIL',f'should be held by "{b}", which is no part of the list'))
   elif b not in G.get(n,{}):o.append(('FAIL',f'should be held by {b}, but does not touch it'))
  if not q.get('held_by') and G.get(n):o.append(('LOOK','what holds it? It touches '+', '.join(sorted(G[n],key=G[n].get)[:6])+'. Write the right ones as "held_by"'))
 return F,W,mine,G
def stale(T,N,uv):
 "Do the piece names (art/islands.json) and the game file come from the same build? Neighbouring triangles of one texture piece must have one name."
 i=np.unique(np.round(np.concatenate([T,uv*1e5],-1),1).reshape(-1,5),axis=0,return_inverse=True)[1].reshape(-1,3);E=np.sort(np.r_[i[:,[0,1]],i[:,[1,2]],i[:,[2,0]]],1);t=np.tile(np.arange(len(T)),3);o=np.lexsort(E.T);E,t=E[o],t[o];s=(E[1:]==E[:-1]).all(1)
 a=float((N[t[1:][s]]!=N[t[:-1][s]]).mean()) if s.any() else 0.;b=float((N=='').mean());return a>.01 or b>.06
SPOT=re.compile(r'[\[(]\s*(-?[\d.]+),\s*(-?[\d.]+),\s*(-?[\d.]+)\s*[\])](\s*mm)?')
def place_of(l,X,own,tree):
 "The part at the place a complaint names. Places in mm have Z up, places in metres are written as in the game file, Y up."
 m=SPOT.search(l)
 if not m or tree is None:return None
 v=np.array([float(q) for q in m.groups()[:3]]);v=v if m[4] else np.array([v[0],-v[2],v[1]])*1000;g,i=tree.query(v);return own[i] if g<max(8,np.ptp(X,axis=0).max()/80) else None
def sort(R,F,W,mine,T=None,N=None,most=8):
 "Puts every complaint of the other checks on the part it is about."
 names=sorted(F,key=len,reverse=True);who={}
 for n,k in mine.items():
  for p in k:who.setdefault(bare(p),n)
 X=own=tree=None
 if T is not None:
  from scipy.spatial import cKDTree
  k=np.array([bare(n) in who for n in N]);X=[];own=[]
  for n in F:
   m=k&np.array([who.get(bare(q))==n for q in N])
   if m.any():c_=cloud(T[m],max(.4,np.ptp(T.reshape(-1,3),axis=0).max()/900));X.append(c_);own+=[n]*len(c_)
  if X:X=np.concatenate(X);tree=cKDTree(X)
 for c,(bad,t,_) in R.items():
  if not bad:continue
  L=[l.strip() for l in t.splitlines() if l.strip()]
  if c=='triangles':L=[l for l in L if l.startswith('TOPOLOGY')] or L
  for l in L:
   if re.match(r'(ok\b|OK\b|class |[\w ]+ FAILED$|FAIL [^\s:]+/[^\s:]+$)',l) or l.startswith(('Traceback','File "')):continue
   low=l.lower();n=next((n for n in names if re.search(r'(?<!\w)'+re.escape(n.lower())+r'(?!\w)',low)),None) or next((who[w] for w in re.findall(r'[\w-]+',l) if w in who),None) or place_of(l,X,own,tree)
   o=F[n] if n else W;k=sum(t.startswith(c+': ') for _,t in o)
   if k<most:o.append(('FAIL',f'{c}: {l[:260]}'))
   elif k==most:o.append(('FAIL',f"{c}: and more of the same, all in checks/{c.replace(' ','_')}.txt"))
def small(p,h=230):
 import cv2 as cv
 i=cv.imdecode(np.fromfile(str(p),np.uint8),cv.IMREAD_COLOR) if Path(p).is_file() else None
 if i is None:return ''
 k=min(1,h/i.shape[0],760/i.shape[1]);i=cv.resize(i,None,fx=k,fy=k,interpolation=cv.INTER_AREA) if k<1 else i;return 'data:image/jpeg;base64,'+base64.b64encode(cv.imencode('.jpg',i,[cv.IMWRITE_JPEG_QUALITY,82])[1]).decode()
def page(d,name,J,F,W,mine,G,R,old):
 e=lambda s:html.escape(str(s));slug=lambda n:re.sub(r'_+','_',''.join(c if c.isalnum() else ' ' for c in n.lower()).strip().replace(' ','_'));bad=lambda o:sum(a=='FAIL' for a,_ in o)
 def lines(o):return '<ul>'+''.join(f'<li class={a}>{e(t)}</li>' for a,t in o)+'</ul>' if o else '<p class=ok>Nothing found.</p>'
 L=d/'checks/light.jpg';h=[f'<!doctype html><meta charset=utf8><title>{e(name)}: every part</title><style>body{{font:15px/1.45 system-ui,sans-serif;margin:24px auto;max-width:1240px;padding:0 16px;background:#f6f6f4;color:#222}}section{{background:#fff;border:1px solid #ddd;border-radius:8px;padding:14px 18px;margin:14px 0}}h2{{font-size:18px;margin:0 0 4px}}figure{{display:inline-block;margin:6px 12px 6px 0;vertical-align:top}}figure img{{display:block;max-width:100%}}figcaption{{color:#666;font-size:12px}}.FAIL{{color:#b01818}}.LOOK{{color:#8a5a00}}.ok{{color:#2c7a35}}p{{margin:4px 0}}small{{color:#666}}</style><h1>{e(name)}</h1><p>{len(F)} parts, {sum(bad(o)>0 for o in F.values())} with faults. {bad(W)} faults about the whole model.{" The reports of an earlier run were used." if old else ""} Photos of the real parts belong to their owners: do not publish this page.</p>']
 h.append('<section><h2>Whole model</h2>'+lines(W)+'<p>'+', '.join(f'<span class={"FAIL" if b else "ok"}>{e(n)}</span>' for n,(b,_,_) in R.items())+'</p>'+(f'<figure><img src="light.jpg"><figcaption>From the light check</figcaption></figure>' if L.is_file() else '')+'</section>')
 for q in sorted([q for q in J.get('parts',[]) if q.get('pieces')],key=lambda q:-bad(F[q['part']])):
  n=q['part'];s=slug(n);k=q.get('own_photo') or {};m=q.get('match') or {};I=[]
  for f,c in((k.get('file') or m.get('photo'),'the real one'),(d/f'proof/match/{s}.png','photo and model, same view'),(d/f'proof/pose/{s}_0.jpg','outline through the photo\'s camera'),(d/f'proof/paint/{s}.jpg','photo, model, model turned')):
   v=small(d/f if not Path(str(f)).is_absolute() else f) if f else ''
   if v:I.append(f'<figure><img src="{v}"><figcaption>{e(c)}</figcaption></figure>')
  h.append(f'<section><h2 class={"FAIL" if bad(F[n]) else "ok"}>{e(n)}</h2><p>{e(q.get("does","What it is for: not written down."))} <small>{e(q.get("joins",""))}</small></p>'+''.join(I or ['<p class=FAIL>No picture of the real one.</p>'])+f'<p><small>Touches: {e(", ".join(sorted(G.get(n,{}))) or "nothing")}. Pieces: {e(", ".join(sorted({bare(p) for p in mine[n]})[:30]))}</small></p>'+lines(F[n])+'</section>')
 (d/'checks/full.html').write_text('\n'.join(h),encoding='utf8')
def check(d,fast=False,say=print):
 t0=time.time();d=Path(d).resolve();C=run_checks.config(d);c=d/'checks';c.mkdir(exist_ok=True)
 import light_check,assembly_check,drawings_check
 if not (d/f"game/{C['name']}_LOD0.glb").is_file():say('Nothing to check yet: the model is not built');return False
 q=assembly_check.named(d)
 if q is not None:
  from fit_check import load
  if stale(*q[:2],load(str(d/f"game/{C['name']}_LOD0.glb"))['uv']):say('NOT OK: the shape was built again after the game file was made (art/islands.json and game/ do not belong together), so no part can be told from another. Bake and export first, then run this again.');return False
 if fast:
  p=c/'full.json'
  if not p.is_file():say('No earlier run to use: leave out --fast');return False
  R={k:tuple(v) for k,v in json.loads(p.read_text(encoding='utf8')).items()}
 else:
  R=run_checks.run(d,'all',4);o=light_check.check(d,say=lambda *a:None,others=False);R['light']=(any(q[0]=='FAIL' for q in o),'\n'.join(f'{b}: {t}' for a,b,t in o if a=='FAIL'),'text, labels, maps and places are right');(c/'full.json').write_text(json.dumps(R),encoding='utf8')
 J=drawings_check.load(d) or {};F,W,mine,G={},[],{},{}
 if not J.get('parts'):W.append(('FAIL','there is no parts list (drawings.json), so no part can be held against its real one by name. Write it first: guide/plan.md, step 1'))
 if q is None:W.append(('FAIL','the pieces have no names (art/islands.json is missing), so the parts cannot be told apart'))
 elif J.get('parts'):F,W2,mine,G=judge(J,*q[:2],bolts=screws(d));W+=W2
 sort(R,F,W,mine,*(q[:2] if q else (None,None)));W=list(dict.fromkeys(W));F={k:list(dict.fromkeys(v)) for k,v in F.items()};page(d,C['name'],J,F,W,mine,G,R,fast)
 for n,(b,_,w) in R.items():say(f"   {'FAIL' if b else 'ok  '} {n}: {w}")
 T=['Whole model:']+[f'  {a} {t}' for a,t in W]
 for n,o in F.items():T+=[f"{'NOT OK' if any(a=='FAIL' for a,_ in o) else 'ok'}  {n}"]+[f'  {a} {t}' for a,t in o]
 k=sum(any(a=='FAIL' for a,_ in o) for o in F.values());good=not k and not any(a=='FAIL' for a,_ in W);T.append(f"{'OK' if good else 'NOT OK'}: {len(F)-k} of {len(F)} parts hold up beside the real one, {sum(a=='FAIL' for a,_ in W)} faults about the whole model, {time.time()-t0:.0f} s")
 (c/'full.txt').write_text('\n'.join(T)+'\n',encoding='utf8');say('\n'.join(l[:240] for l in T));say(f"Now open {c/'full.html'} and compare every part with its photo yourself. A part that passes the numbers can still look wrong.");return good
def shaping(d,z,say=print):
 import drawings_check
 z=np.load(z,allow_pickle=True);F,W,_,_=judge(drawings_check.load(Path(d)) or {},z['T']*1000.,z['N'].astype(object),bolts=screws(d));bad=0
 for n,o in [('whole model',W),*F.items()]:
  for a,t in o:bad+=a=='FAIL';say(f'FULL {a} {n}: {t}')
 say(f'{bad} faults in {len(F)} parts');return not bad
def test():
 def box(x0,x1,y0,y1,z0,z1):
  v=np.array([(x,y,z) for x in(x0,x1) for y in(y0,y1) for z in(z0,z1)],float);return v[np.array([(0,1,3),(0,3,2),(4,6,7),(4,7,5),(0,4,5),(0,5,1),(2,3,7),(2,7,6),(0,2,6),(0,6,4),(1,5,7),(1,7,3)])]
 def M(**P):return np.concatenate(list(P.values())),np.concatenate([np.full(len(v),k,dtype=object) for k,v in P.items()])
 case,lid,knob=box(0,100,0,60,0,50),box(0,100,0,60,50,54),box(45,55,-8,0,20,30);ph=dict(own_photo=dict(file='x.png'))
 def L(**k):
  P=[dict(part='case',pieces=['case'],does='keeps the works dry and safe',held_by='world',match=dict(outline=True),**ph),dict(part='lid',pieces=['lid'],does='closes the top of the case',held_by=['case'],match=dict(size=[dict(on=['lid'],mm=[100,None])]),**ph),dict(part='volume knob',pieces=['knob*'],does='turns the sound up and down',held_by=['case'],features=[dict(what='pointer line',on='knob*')],**ph)]
  for n,v in k.items():
   q=next(p for p in P if p['part'].split()[-1]==n)
   for a,b in v.items():q.pop(a,None) if b is None else q.update({a:b})
  return dict(parts=P)
 good=M(case=case,lid=lid,knob=knob)
 def faults(J,m):F,W,_,_=judge(J,*m,V=visible(*m,px=220));return [t for o in [W,*F.values()] for a,t in o if a=='FAIL']
 assert not faults(L(),good),faults(L(),good)
 for n,want,J,m in(('a piece on no list','belong to no part',L(),M(case=case,lid=lid,knob=knob,badge=box(10,30,-2,0,10,20))),('a knob in the air','touches no other part',L(knob=dict(held_by=None)),M(case=case,lid=lid,knob=knob-(0,15,0))),('a lid that hovers','does not touch it',L(),M(case=case,lid=lid+(0,0,9),knob=knob)),
  ('no reason to be there','what is the real one for',L(knob=dict(does=None)),good),('hidden, yet seen','can be seen',L(knob=dict(match=dict(hidden='inside the case, read from the drawing'),own_photo=None)),good),('no photo','no photo of the real one',L(lid=dict(own_photo=None)),good),('a piece nobody compared','never compared',L(knob=dict(pieces=['knob*','cap'])),M(case=case,lid=lid,knob=knob,cap=box(48,52,-11,-8,23,27))),('a part that is not there','none of its pieces',L(),M(case=case,lid=lid))):
  o=faults(J,m);assert any(want in t for t in o),(n,o)
 inside=M(case=case,lid=lid,knob=knob,works=box(20,60,20,40,1,30));J=L();J['parts'].append(dict(part='works',pieces=['works'],does='makes the thing run at all',held_by=['case'],match=dict(hidden='inside the closed case, from the drawing')));o=faults(J,inside);assert not o,o
 F,W,mine,_=judge(L(),*good,V=visible(*good,px=220));sort(dict(match=(True,'MATCH volume knob: 12 mm too wide\nMATCH thing: no',''),fit=(True,'lid floats','')),F,W,mine)
 sort(dict(curves=(True,'curve near [0.05, 0.025, 0.007]\nhole at (50, 30, 54) mm','')),F,W,mine,*good);assert any('curve near' in t for _,t in F['volume knob']) and any('hole at' in t for _,t in F['lid']),(F,W)
 T,N=good;uv=np.random.default_rng(0).random((len(T),3,2));uv[:]=np.stack([T[...,0]+T[...,1]*.37,T[...,2]+T[...,1]*.11],-1)/1000+np.unique(N,return_inverse=True)[1][:,None,None];B=N.copy();B[::2]='lid';assert not stale(T,N,uv) and stale(T,B,uv);assert any('12 mm' in t for _,t in F['volume knob']) and any('floats' in t for _,t in F['lid']) and any('thing' in t for _,t in W)
 print('full: 2 honest models pass, 8 broken ones fail, every complaint lands on its part')
if __name__=='__main__':
 sys.stdout.reconfigure(encoding='utf8');A=[a for a in sys.argv[1:] if a!='--fast']
 if A==['--test']:test()
 elif len(A)==3 and A[1]=='--shape':sys.exit(not shaping(A[0],A[2]))
 elif len(A)==1:sys.exit(not check(A[0],'--fast' in sys.argv))
 else:print(__doc__)
