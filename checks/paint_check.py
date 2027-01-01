"""python paint_check.py --plan MODEL_FOLDER   before painting: has every part a spot on its own photo for each of its materials?
python paint_check.py --list MODEL_FOLDER [part ...]   writes what partshot.py has to take pictures of
python paint_check.py MODEL_FOLDER [part ...]          lays every painted part beside its own photo (proof/paint/PART.jpg) and measures its materials against it
python paint_check.py --test
Every part gets its own texture run: its own finish, written from its own photo, tried and looked at alone. A finish that serves a whole group makes every casting the same casting.
Measured on one engine, six parts painted both ways: color off by 18.8 as a group and by 11.8 part by part, and the group wore lumps like leather on metal that is as smooth as an egg shell. Nobody had seen it on pictures of the whole.
In drawings.json, on every part that has its own photo:
 "paint": [{"on": ["arm*"], "px": [x0, y0, x1, y1], "what": "pressure-cast aluminium, even mid grey, fine matt skin", "tol": 16}]
   px = a spot in the photo that shows only this material: no edge, no print, no hard highlight. One entry for each material one can see. tol = how far the color may be off (Lab), 16 if not given.
   "light": "why this photo is much brighter, darker or tinted than the part really is" allows 30.
   "color": {"photo": "original.png", "px": [x0, y0, x1, y1], "why": "the remake keeps the red of the game's own pad"} reads the color off another picture, when a remake keeps the color of its original on purpose. Skin, shine and wear still come from the real photo.
 Every spot lies on the part's OWN photo (own_photo). A picture of the whole thing, even a sharp one of a worn example, is refused unless the person the model is for agreed to it for this part (own_photo: agreed, see match_check.py).
 After each part picture open proof/paint/PART.jpg, photo and part side by side, and write in looks.json {"part": {"key": as printed, "same": [three or more things compared], "differs": [{"what", "why"}]}}. No part passes without it, a new picture asks for a new look, and no two parts get the same words.
 "paint": {"same_as": "other part"} for a mirrored twin, {"hidden": "why no photo can show it"} for the rest.
color: middle color of the material on the photo and on the part, distance in Lab.   skin: how busy the surface is, everything finer than a sixtieth of the picture. The color is read under an even white sky, the skin under lamps. Lumpier or flatter than the photo by far fails."""
import sys,json,re,hashlib
from pathlib import Path
import numpy as np
from photo import shot
sys.path.insert(0,str(Path(__file__).resolve().parent))
from match_check import fits,lst,agreed
from drawings_check import load
TOL,WASHED=16.,30.
def pane(q,T,N):
 "The direction a shiny, nearly flat face looks (a pane, a plate), else None. Such a face mirrors one single spot of the room, so from the two usual sides it can miss every lamp: it gets a third picture, turned until the edge of a lamp lies across it. A smooth face shows that edge, a dull one does not."
 f=np.asarray((q.get('match') or {}).get('front') or [0,-1,.3],float);f/=np.linalg.norm(f)
 for e in lst(q.get('paint') or []):
  if not isinstance(e,dict) or e.get('shine') not in('mirror metal','bright metal','gloss'):continue
  t=T[np.array([fits(k,lst(e.get('on') or [])) for k in N],bool)]
  if not len(t):continue
  n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);n=n[n@f>.1*np.linalg.norm(n,axis=1)];s=n.sum(0);l=np.linalg.norm(s)
  if l>0 and l>.97*np.linalg.norm(n,axis=1).sum():return [round(float(v),5) for v in s/l]
 return None
slug=lambda s:re.sub(r'[^a-z0-9]+','_',s.lower()).strip('_')
def photo(q,root):
 m=q.get('match') if isinstance(q.get('match'),dict) else {};o=q.get('own_photo') or {}
 for f,b in((m.get('photo'),m.get('box')),(o.get('file'),o.get('box'))):
  for p in(Path(str(f)),Path(root)/str(f)) if f else ():
   if p.is_file():return p,b
 return None,None
def alone(q,root):
 "The part's own photo and its box: what the finish is made from and laid beside."
 o=q.get('own_photo') or {}
 for f in(o.get('crop_of'),o.get('file')):
  for p in(Path(str(f)),Path(root)/str(f)) if f else ():
   if p.is_file():return p,o.get('box')
 return photo(q,root)
def foreign(e,q,root):
 "Name of the picture a spot is read on, when that is not the part's own photo and nobody agreed to it."
 o=q.get('own_photo') or {};own={Path(str(v)).name for v in(o.get('crop_of'),o.get('file')) if v};f=Path(str(e['photo'])) if e.get('photo') else photo(q,root)[0]
 return f.name if f is not None and own and f.name not in own and agreed(q['part'],o) else ''
def looked(name,key,g,said):
 "What is missing in the written comparison of one part with its photo."
 f=f'{name}: look at proof/paint/{slug(name)}.jpg'
 if (g or {}).get('key')!=key:return [f'{f}, photo and part side by side, and write down what you compared (looks.json, key {key})']
 S=[str(x).strip().lower() for x in g.get('same',[]) if len(str(x))>11]
 if len(S)<3 or any(len(str(x.get('why','')))<15 or len(str(x.get('what','')))<8 for x in g.get('differs',[])):return [f'{name}: looks.json needs three things compared, and a reason for every difference left']
 k=tuple(sorted(S))
 return [f'{name}: the same words as for {said[k]} stand in looks.json: look at every part by itself'] if said.setdefault(k,name)!=name else []
def shown(q):return bool(q.get('pieces')) and not (isinstance(q.get('match'),dict) and ('hidden' in q['match'] or 'same_as' in q['match']))
def read(p):
 import cv2 as cv
 return shot(p)
def look(a,m=None,big=900.):
 "Middle color (Lab) and skin of a picture, or of the part of it under a mask. big = how many pixels the whole part is wide there."
 import cv2 as cv
 a=np.asarray(a);m=np.ones(a.shape[:2],bool) if m is None else m;L=cv.cvtColor(np.float32(a)/255,cv.COLOR_BGR2LAB);g=L[...,0];s=max(1.,big/130);w=cv.GaussianBlur(m.astype('f'),(0,0),s)+1e-6;d=(g-cv.GaussianBlur(np.where(m,g,0).astype('f'),(0,0),s)/w)[m];c=np.median(L[m],0)
 return c,float(100*np.sqrt(np.mean(np.clip(d,*np.percentile(d,(2,98)))**2))/(max(c[0],DARK)+12))
def calm(a,m,size,big=900.):
 "Skin of the calmer places of a part, in windows as large as the spot on the photo: a spot is laid on an even place, so grooves, ribs and edges of the part must not count against it."
 import cv2 as cv
 a=np.asarray(a);n=int(max(14,min(size)));V=[];M=m.astype('f');ys,xs=np.where(m)
 for y in range(ys.min(),ys.max()-n+2,max(4,n//2)):
  for x in range(xs.min(),xs.max()-n+2,max(4,n//2)):
   if M[y:y+n,x:x+n].mean()>.97:V.append(look(a[y:y+n,x:x+n],None,big)[1])
 return float(np.percentile(V,25)) if len(V)>=6 else look(a,m,big)[1]
def edge(a):
 "Does a spot lie across two materials? Its color then falls into two clearly separate groups."
 import cv2 as cv
 v=np.float32(cv.cvtColor(np.float32(a)/255,cv.COLOR_BGR2LAB)).reshape(-1,3)
 if len(v)<16:return False
 _,l,c=cv.kmeans(v,2,None,(3,30,.1),3,cv.KMEANS_PP_CENTERS);n=np.bincount(l.ravel(),minlength=2).min()/len(v);within=np.sqrt(((v-c[l.ravel()])**2).sum(1).mean());return n>.12 and np.linalg.norm(c[0]-c[1])>max(24,3.2*within)
def seen_on(e,q,root):
 "The picture a spot is read on: the part's own photo, or a better lit one of the same part named in the spot (photo)."
 p=[p for p in(Path(str(e.get('photo'))),Path(root)/str(e.get('photo'))) if e.get('photo') and p.is_file()];f,b=(p[0],None) if p else (None,None) if e.get('photo') else photo(q,root);f_,b_=photo(q,root)
 if p and f_ is not None and Path(f_).resolve()==Path(p[0]).resolve():b=b_ # the part's own photo named once more: the box round the part still says how wide the part is there
 if p and b is None and isinstance(e.get('box'),(list,tuple)) and len(e['box'])==4:b=e['box']
 return (read(f) if f else None),b
def hue(e,root):
 "The spot a remake takes its color from (color), or None. Only the color: skin and shine stay with the photo."
 k=e.get('color')
 if not isinstance(k,dict) or len(k.get('px',[]))!=4:return None
 f=next((p for p in(Path(str(k.get('photo'))),Path(root)/str(k.get('photo'))) if k.get('photo') and p.is_file()),None);a=spot(read(f),k['px']) if f else None
 return a if a is not None and min(a.shape[:2])>=4 else None
MIRROR=38. # black gloss paint and resin off a photo lie between 0 and 35; lighter is the sky, a wall or the flash in them
def mirrors(e,a):return bool(re.search(r'\bblack\b',str(e.get('what','')).lower())) and e.get('shine') in('gloss','half gloss') and len(str(e.get('light','')))<25 and look(a)[0][0]>MIRROR
def spot(i,b):x0,y0,x1,y1=[int(round(v)) for v in b];return i[max(0,y0):y1,max(0,x0):x1]
def plan(J,root='.'):
 out=[];n=0;all_={q.get('part') for q in J.get('parts',[])}
 for q in J.get('parts',[]):
  if not shown(q):continue
  n+=1;w=q['part'];P=q.get('paint')
  if not P:out.append(f'{w}: no texture run of its own yet (paint: a spot of each material on its own photo, and what it is)');continue
  if isinstance(P,dict):
   if 'same_as' in P and P['same_as'] in all_-{w} or len(str(P.get('hidden','')))>24:continue
   out.append(f'{w}: paint: same_as names another part of the list, hidden says why no photo can show it');continue
  for e in P:
   i,_=seen_on(e,q,root);z=foreign(e,q,root)
   if z:out.append(f'{w}: the finish of {lst(e.get("on") or ["?"])[0]} is read off {z}, not off the photo of this part by itself')
   if e.get('shine') not in SHINE:out.append(f'{w}: say how {lst(e.get("on") or ["?"])[0]} shines on the photo (shine: {", ".join(SHINE)})')
   if e.get('photo') and i is None:out.append(f'{w}: the photo {Path(str(e["photo"])).name} named for {lst(e.get("on") or ["?"])[0]} is not there');continue
   if not e.get('on') or len(e.get('px',[]))!=4:out.append(f'{w}: paint needs on (its pieces) and px (a spot on the photo)');continue
   if len(str(e.get('what','')))<20:out.append(f'{w}: say what {lst(e["on"])[0]} is made of and how it looks (what)')
   if e.get('color') is not None:
    k=hue(e,root)
    if k is None:out.append(f'{w}: the color of {lst(e["on"])[0]} names no picture that is there, or no spot of 4 pixels in it')
    elif edge(k):out.append(f'{w}: the color spot for {lst(e["on"])[0]} lies across an edge or a print: choose one that shows only this color')
    if len(str((e['color'] if isinstance(e['color'],dict) else {}).get('why','')))<25:out.append(f'{w}: say why {lst(e["on"])[0]} does not keep the color of its photo (color: why)')
   if i is None:continue
   a=spot(i,e['px'])
   if a.shape[0]<4 or a.shape[1]<4 or e['px'][2]>i.shape[1] or e['px'][3]>i.shape[0]:out.append(f'{w}: the spot for {lst(e["on"])[0]} is not in the photo, or smaller than 4 pixels')
   elif edge(a):out.append(f'{w}: the spot for {lst(e["on"])[0]} lies across an edge or a print: choose one that shows only this material')
   elif mirrors(e,a):out.append(f'{w}: the spot for {lst(e["on"])[0]} is a reflection: this is black and shiny, but the spot has lightness {look(a)[0][0]:.0f}. Choose one that mirrors nothing bright, {MIRROR:.0f} at most, or say in light why there is none')
 return out,n
def owner(J,N):
 P=[q for q in J['parts'] if q.get('pieces')];U=sorted(set(N));at={u:next((i for i,q in enumerate(P) if fits(u,q['pieces'])),-1) for u in U};return P,np.array([at[k] for k in N])
def listing(d,want=(),shape=None):
 J=load(d);T,N=model(d,shape);P,o=owner(J,N);O=d/'proof/paint';O.mkdir(parents=True,exist_ok=True);w=[s.lower() for s in want]
 L=[dict(n=i,part=q['part'],slug=slug(q['part']),front=(q.get('match') or {}).get('front') or [0,-1,.3],aim=sorted({u for e in lst(q.get('paint') or []) if isinstance(e,dict) for u in set(N[o==i]) if fits(u,lst(e.get('on') or []))}),flat=pane(q,T[o==i],N[o==i])) for i,q in enumerate(P) if (o==i).any() and (not w or q['part'].lower() in w)]
 X=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0])
 for q in L: # a print or sheet turned away from the camera would be photographed, and measured, from behind
  v=X@np.array(q['front'],float);k=[u for u in q['aim'] if (v[N==u]>0).any()];q['aim']=k or q['aim']
 (O/'list.json').write_text(json.dumps(L),encoding='utf8');np.savez(O/'list.npz',c=T.mean(1)/1000,own=o,T=T/1000,N=N.astype(str));return L
def model(d,shape=None):
 if shape:z=np.load(shape,allow_pickle=True);return z['T'].astype(float)*1000,z['N'].astype(str)
 from assembly_check import named
 G=named(d)
 if not G:raise SystemExit('no finished model to look at: build it first')
 return G[0],np.array([str(k).split('/')[0] for k in G[1]])
def mask(T,N,mine,on,C,res=900,face=.55):
 "Which pixels of a part's picture show these pieces, looked at fairly straight, a little inside their borders."
 import cv2 as cv
 k=np.flatnonzero(mine);t=T[k]-np.array(C['at']);x,y,z=[t@np.array(C[a]) for a in 'xyz'];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-30;f=n@np.array(C['z']);s=res/C['wide'];U=np.stack([res/2+x*s,res/2-y*s],2);good=np.array([fits(q,on) for q in N[k]])&(f>face);m=np.zeros((res,res),np.uint8)
 for i in np.argsort(z.mean(1)):cv.fillPoly(m,[np.int32(np.round(U[i]*16))],int(good[i]),shift=4)
 e=cv.erode(m,np.ones((9,9),np.uint8),borderValue=0)>0
 return m,e if e.sum()>150 or m.sum()<150 else cv.erode(m,np.ones((3,3),np.uint8),borderValue=0)>0 # a strip only a few pixels wide on a long part
DARK,PALE=20.,80. # lightness under an even sky of black plastic or paint, and of clean cast aluminium. Photos show the first as pitch black and the second as burnt white; no real material goes there.
def real(c,white=False,shine=None,own=None,tinted=False):
 "The color a photo shows, brought into the range real materials have. Bare metal shows the color of the room and the flash, not its own: its own paint is a fact of the metal (steel, zinc, aluminium), so it only has to lie in the range such metals have; shine and dirt carry the rest. tinted: a metal with a color of its own (brass, yellow zinc, copper)."
 if own is not None and str(shine).endswith('metal') and shine!='dull metal' and not tinted:return np.array([float(np.clip(own[0],50 if shine=='satin metal' else 58,92)),own[1],own[2]])
 l=float(np.clip(c[0],DARK,99. if white else PALE));k=min(1.,max(c[0],1.)/l) if l>c[0] else 1.;return np.array([l,c[1]*k,c[2]*k])
def judge(name,e,a,b):
 "a, b = color and skin on the photo and on the part."
 a=real(a[0],e.get('white'),e.get('shine'),b[0],e.get('tinted')),a[1];d=float(np.linalg.norm(a[0]-b[0]));t=WASHED if len(str(e.get('light','')))>24 else float(e.get('tol',TOL));w=lst(e['on'])[0];out=[]
 if d>min(t,WASHED):
  l,c=b[0][0]-a[0][0],np.linalg.norm(b[0][1:]-a[0][1:]);out.append(f'{name}: {w} is '+', '.join(q for q in(('too light' if l>0 else 'too dark') if abs(l)>.5*c else '','another tint' if c>.5*abs(l) else '') if q)+f' (color off by {d:.0f}, {t:.0f} allowed; lightness {a[0][0]:.0f} on the photo, {b[0][0]:.0f} on the part)')
 if a[1] is None:return out # too few pixels on the photo to tell its skin
 if b[1]>2.2*a[1]+2.5:out.append(f'{name}: {w} is much lumpier or busier than on the photo (skin {b[1]:.1f}, photo {a[1]:.1f})')
 if a[1]>4 and b[-1]<a[1]/5:out.append(f'{name}: {w} is flat, the photo shows a skin (skin {b[1]:.1f}, photo {a[1]:.1f})')
 return out
def gain(a,b,light=False):
 "How many times lighter each of red, green and blue of the paint must be (in linear light) for the part to have the color of the photo. Half the way, and grey, where the photo itself is washed out."
 import cv2 as cv
 g=lambda c:np.maximum(cv.cvtColor(np.float32([[c]]),cv.COLOR_LAB2LRGB)[0,0],.002);r=g(a)/g(b)
 if light or a[0]>94:r=np.full(3,np.sqrt(r@np.array((.2126,.7152,.0722))))
 return [round(float(v),3) for v in np.clip(r,.2,5)]
def sheet(d,q):
 "Photo | the part from the same side | the part turned."
 import cv2 as cv
 f,b=alone(q,d);s=slug(q['part']);I=[read(p) if p and Path(p).is_file() else np.zeros((900,900,3),np.uint8) for p in(f,d/f'proof/paint/{s}_0.png',d/f'proof/paint/{s}_1.png')];I[0]=spot(I[0],b) if b and I[0].any() else I[0];o=np.full((900,2720,3),41,np.uint8)
 for k,i in enumerate(I):
  r=900/max(i.shape[:2]);i=cv.resize(i,None,fx=r,fy=r,interpolation=cv.INTER_AREA if r<1 else cv.INTER_CUBIC)[:900,:900];y,x=(900-i.shape[0])//2,(900-i.shape[1])//2+k*910;o[y:y+i.shape[0],x:x+i.shape[1]]=i
 cv.imencode('.jpg',o,[cv.IMWRITE_JPEG_QUALITY,90])[1].tofile(str(d/f'proof/paint/{s}.jpg'))
SHINE={ # what the photo shows: roughness from, to, least metal, most metal, how much lighter its lights are than its middle tone under the lamps
 'mirror metal':(.0,.18,.85,1.,22.),'bright metal':(.12,.34,.85,1.,16.),'satin metal':(.26,.52,.7,1.,9.),'dull metal':(.4,.9,.0,1.,0.),
 'gloss':(.0,.32,0.,.35,8.),'half gloss':(.25,.6,0.,.4,0.),'matt':(.45,1.,0.,.4,0.)}
def shiny(name,e,raw,lamps,m):
 "Does a piece shine as its photo does? raw: green = roughness, blue = metal; lamps: the picture in the photographer's tent."
 import cv2 as cv
 k=e.get('shine')
 if k not in SHINE or raw is None or not m.any():return []
 r0,r1,m0,m1,lift=SHINE[k];w=lst(e['on'])[0];r,t=float(np.median(raw[...,1][m]))/255,float(np.median(raw[...,0][m]))/255;L=cv.cvtColor(np.float32(lamps)/255,cv.COLOR_BGR2LAB)[...,0][m];h=float(np.percentile(L,97)-np.percentile(L,40));out=[]
 if r>r1+.02:out.append(f'{name}: {w} is {k} on the photo but too rough to shine (roughness {r:.2f}, {r1:.2f} at most)')
 if r<r0-.02:out.append(f'{name}: {w} is {k} on the photo but shines too much (roughness {r:.2f}, {r0:.2f} at least)')
 if t<m0-.02:out.append(f'{name}: {w} is {k} on the photo but does not read as metal (metal {t:.2f}, {m0:.2f} at least): dust, oil or a dark base hides it')
 if t>m1+.02:out.append(f'{name}: {w} is {k} on the photo, yet painted as metal ({t:.2f})')
 if h<lift:out.append(f'{name}: {w} is {k} on the photo but shows no light and dark under the lamps (its lights are {h:.0f} lighter than its middle tone, {lift:.0f} wanted): grooves, crowned edges or less roughness')
 return out
def lit(m,w):
 "Leaves out what lies in the shade of the part itself (the inside of a bore, the gaps between fins): w is the part in white chalk under an even sky. Keeps all when nothing lies open."
 if w is None:return m
 k=m&(np.asarray(w).mean(2)>=222);return k if k.sum()>max(150,.04*m.sum()) else m
def load_looks(d):
 try:return json.loads((Path(d)/'looks.json').read_text(encoding='utf8'))
 except (OSError,ValueError):return {}
def run(d,want=()):
 d=Path(d).resolve();J=load(d)
 if not J:return ['no drawings.json: the parts and their photos come first'],0
 out,n=plan(J,d);O=d/'proof/paint';seen_by=load_looks(d);said={};w=[s.lower() for s in want];out=[] if w else out;tone=[]
 if not(O/'list.npz').is_file():return out+['no pictures of the single parts yet: python remaster.py part NAME all'],n
 g=[*d.glob('game/*_LOD0.glb')]
 z=np.load(O/'list.npz',allow_pickle=True);T,N,o=z['T'],z['N'].astype(str),z['own'];P=[q for q in J['parts'] if q.get('pieces')]
 for i,q in enumerate(P):
  s=O/(slug(q['part'])+'.json')
  if w and q['part'].lower() not in w or not shown(q) or not isinstance(q.get('paint'),list):
   if s.is_file() and (not w or q['part'].lower() in w):sheet(d,q)
   continue
  if not s.is_file():out.append(f'{q["part"]}: no picture of it by itself');continue
  if not w and g and (O/f'{s.stem}_0.png').stat().st_mtime<g[0].stat().st_mtime-1:out.append(f'{q["part"]}: its picture is older than the model');continue
  sheet(d,q);C=json.loads(s.read_text());h=hashlib.sha256((O/f'{s.stem}_0.png').read_bytes()+(alone(q,d)[0] or s).read_bytes()).hexdigest()[:12];l_=looked(q['part'],h,seen_by.get(q['part']),said)
  if w:print(f'   {q["part"]}: compare proof/paint/{s.stem}.jpg and write looks.json, key {h}') if l_ else None
  else:out+=l_
  for e in q['paint']:
   seen=[]
   ph,b=seen_on(e,q,d)
   if len(e.get('px',[]))!=4 or ph is None:out.append(f'{q["part"]}: {lst(e.get("on") or ["?"])[0]} was not measured: its photo or its spot is missing');continue
   big=max((b[2]-b[0],b[3]-b[1]) if b else ph.shape[:2]);best=None
   for v in range(len(C)):
    _,m=mask(T,N,o==i,lst(e['on']),C[v]);w_=O/f'{s.stem}_{v}w.png';m=lit(m,read(w_) if w_.is_file() else None);z_=lit(mask(T,N,o==i,lst(e['on']),C[v],face=.15)[1],read(w_) if w_.is_file() else None);r_=O/f'{s.stem}_{v}r.png'
    seen+=[(v,z_)] if m.sum()>150 else []
    if v<2 and m.sum()>150 and (best is None or m.sum()>2.5*best[1].sum()):best=read(O/f'{s.stem}_{v}.png'),m,read(O/f'{s.stem}_{v}c.png'),read(r_) if r_.is_file() else None
   if best is None:out.append(f'{q["part"]}: {lst(e["on"])[0]} cannot be seen on the picture of the part, although the photo shows it');continue
   A=look(spot(ph,e['px']),None,big);A=(A[0],A[1] if min(spot(ph,e['px']).shape[:2])>=8 else None);k_=hue(e,d);A=(look(k_)[0] if k_ is not None else A[0],A[1]);mirrors=e.get('shine') in('mirror metal','bright metal','gloss');F=best[2] if mirrors else best[0];t_=900./big;B=(look(best[2],best[1])[0],calm(F,best[1],((e['px'][2]-e['px'][0])*t_,(e['px'][3]-e['px'][1])*t_)),look(F,best[1])[1]);Z=min((shiny(q['part'],e,read(O/f'{s.stem}_{v}r.png') if (O/f'{s.stem}_{v}r.png').is_file() else None,read(O/f'{s.stem}_{v}.png'),m) for v,m in seen),key=len) # a mirror shows a lamp only from some sides: it must on one of the two pictures. Looked at over its whole visible width: along the crest of a round bar the mirror image is even, its lights and darks lie side by side across it # color without glare, skin with the lamps on
   r=judge(q['part'],e,A,B);A=real(A[0],e.get('white'),e.get('shine'),B[0],e.get('tinted')),A[1];G=gain(A[0],B[0],len(str(e.get('light','')))>24);tone.append(dict(part=q['part'],on=lst(e['on']),gain=G,dark=bool(A[0][0]<38),off=round(float(np.linalg.norm(A[0]-B[0])),1)));out+=[m+(f'; its paint times {G[0]:.2f} {G[1]:.2f} {G[2]:.2f} (red, green, blue in linear light) would meet the photo' if ' lightness ' in m else '') for m in r]+Z;r=r+Z
   print(f'   {q["part"]}: {lst(e["on"])[0]}  color off {np.linalg.norm(A[0]-B[0]):.0f}, skin {"too few pixels" if A[1] is None else f"{A[1]:.1f}"} on the photo, {B[1]:.1f} on the part{"" if not r else "   <-- "}')
 (O/'tone.json').write_text(json.dumps(tone),encoding='utf8') # what a painter needs to bring every color onto its photo
 return out,n
def test():
 import cv2 as cv,tempfile
 g=np.random.default_rng(3);tile=lambda c,s,n=200:np.uint8(np.clip(np.array(c)+cv.GaussianBlur(g.standard_normal((n,n)).astype('f'),(0,0),2.)[...,None]*s,0,255));grey,black=(150,150,150),(30,30,30);e=dict(on=['arm*'])
 a=look(tile(grey,20));assert not judge('x',e,a,look(tile(grey,25))),'the same metal passes'
 assert 'lumpier' in ' '.join(judge('x',e,a,look(tile(grey,330)))),'leather on smooth metal'
 assert not judge('x',{**e,'shine':'bright metal'},look(tile((190,170,140),1)),look(tile((165,165,165),1))) and judge('x',{**e,'shine':'matt'},look(tile((210,170,120),1)),look(tile((165,165,165),1))),'the tint of a flash on polished steel is not its color'
 assert judge('x',{**e,'shine':'bright metal','tinted':True},look(tile((120,190,220),1)),look(tile((165,165,165),1))),'grey zinc for yellow zinc'
 assert not judge('x',e,(a[0],None),look(tile(grey,330))),'a spot of a few pixels has a color but no skin'
 assert not judge('x',e,look(tile((3,3,3),1)),look(tile((52,52,52),1))),'black plastic is never as black as a photo shows it'
 assert not judge('x',e,look(tile((250,250,250),1)),look(tile((190,190,190),1))) and judge('x',{**e,'white':True},look(tile((250,250,250),1)),look(tile((190,190,190),1))),'burnt metal against real white'
 assert 'too light' in ' '.join(judge('x',e,look(tile(black,10)),look(tile(grey,10)))),'grey where the photo is black'
 assert 'flat' in ' '.join(judge('x',e,look(tile(grey,330)),look(tile(grey,0)))),'a flat color where the photo has a skin'
 assert 'tint' in ' '.join(judge('x',e,a,look(tile((90,140,200),20)))),'brown for grey'
 assert not judge('x',{**e,'light':'the flash of this photo burns everything to white'},a,look(tile((95,95,95),20))) and judge('x',e,a,look(tile((95,95,95),20))),'a washed out photo needs its reason'
 R_=np.full((300,300),True);G_=tile(grey,10,300);G_[:,::40]=20;G_[:,1::40]=20;assert calm(G_,R_,(20,20))<.5*look(G_,R_)[1] and 'lumpier' in ' '.join(judge('x',e,a,(look(G_)[0],calm(tile(grey,330,300),R_,(30,30))))),'grooves of the part do not count, leather does'
 s=lambda v:np.float32(np.where(np.array(v)<=.0031308,12.92*np.array(v),1.055*np.maximum(np.array(v),1e-9)**(1/2.4)-.055)*255);l=np.array((.2,.3,.1));k=np.array((1.8,.6,1.4));c=lambda v:look(np.tile(s(v),(60,60,1)))[0];x=gain(c(l*k),c(l));assert np.allclose(x,k[::-1],atol=.03),x;assert len(set(gain(c(l*4),c(l),True)))==1,'a washed out photo gives brightness only'
 W=np.full((200,200,3),250,np.uint8);W[:,120:]=90;m=np.ones((200,200),bool);assert lit(m,W).sum()==200*120 and lit(m,W*0).sum()==40000 and lit(m,None) is m,'shaded places do not count'
 two=tile(grey,5);two[:,100:]=30;assert edge(two) and not edge(tile(grey,60)),'a spot across an edge'
 with tempfile.TemporaryDirectory() as t:
  cv.imwrite(t+'/a.png',two);J=lambda **k:dict(parts=[dict(part='arm',pieces=['arm*'],own_photo=dict(file='a.png'),**k)]);on=dict(on=['arm*'],what='pressure-cast aluminium, fine matt skin',shine='satin metal')
  assert not plan(J(paint=[dict(on,px=[5,5,90,90])]),t)[0] and plan(J(),t)[0] and plan(J(paint=[dict(on,px=[60,5,140,90])]),t)[0] and plan(J(paint=[dict(on,px=[5,5,900,90])]),t)[0] and plan(J(paint=[dict(on,what='metal',px=[5,5,90,90])]),t)[0]
  assert plan(J(paint=[dict(on,shine='nice',px=[5,5,90,90])]),t)[0],'how it shines must be read off the photo'
  k=dict(on,what='smooth black paint on pressed steel',shine='gloss');assert plan(J(paint=[dict(k,px=[5,5,90,90])]),t)[0] and not plan(J(paint=[dict(k,px=[110,5,190,90])]),t)[0] and not plan(J(paint=[dict(k,light='the whole photo is taken against the sun',px=[5,5,90,90])]),t)[0],'a reflection is not the color of black paint'
  col=lambda **k:plan(J(paint=[dict(on,px=[5,5,90,90],color=dict(dict(photo='b.png',px=[5,5,60,60],why="the remake keeps the red of the game's own pad"),**k))]),t)[0];cv.imwrite(t+'/b.png',tile((40,30,130),5));assert not col() and col(why='red') and col(photo='none.png') and col(px=[5,5,6,6]),'a color taken from the original needs a picture, a spot and a reason'
  h=hue(dict(color=dict(photo='b.png',px=[5,5,60,60])),t);assert np.linalg.norm(look(h)[0]-look(tile((40,30,130),5))[0])<2 and judge('x',dict(on,shine='half gloss'),(look(h)[0],1.),(a[0],1.)),'grey paint fails where the original is red'
  assert not plan(J(paint=[dict(on,photo='a.png',px=[5,5,90,90])]),t)[0] and plan(J(paint=[dict(on,photo='none.png',px=[5,5,90,90])]),t)[0],'a spot may be read on another photo of the part, if that is there'
 L=dict(key='k',same=['edge wear along the top','fine matt skin','brown dust in the cuts'],differs=[dict(what='pale rim',why='the real one is newer there')]);assert not looked('arm','k',L,{}) and looked('arm','new',L,{}) and looked('arm','k',None,{}) and looked('arm','k',dict(L,same=['ok','good','fine']),{}) and looked('arm','k',dict(L,differs=[dict(what='pale rim',why='')]),{}) and looked('leg','k',L,{tuple(sorted(x.lower() for x in L['same'])):'arm'}),'a part nobody compared with its photo'
 with tempfile.TemporaryDirectory() as t:
  for n in('arm.png','whole.png'):cv.imwrite(f'{t}/{n}',tile(grey,5))
  F=lambda e={},**o:plan(dict(parts=[dict(part='arm',pieces=['arm*'],own_photo=dict(dict(crop_of='arm.png'),**o),match=dict(photo='arm.png'),paint=[dict(dict(on=['arm*'],what='pressure-cast aluminium, fine matt skin',shine='satin metal',px=[5,5,90,90]),**e)])]),t)[0];yes=dict(agreed=dict(asked='May I paint the arm from the whole picture?',words='yes',when='2026-12-31'))
  assert not F() and F(dict(photo='whole.png')) and not F(dict(photo='whole.png'),**yes) and F(crop_of='whole.png'),'a finish read off a picture of the whole thing'
 sq=np.array([[[0,0,0],[1,0,0],[1,1,0]],[[0,0,0],[1,1,0],[0,1,0]]],float);w2=lambda k,T_:pane(dict(match=dict(front=[.2,.7,1]),paint=[dict(on=['p'],shine=k)]),T_,np.array(['p']*len(T_)));assert w2('gloss',sq)==[0,0,1] and w2('matt',sq) is None and w2('gloss',np.concatenate([sq,sq[:,:,[0,2,1]][:,::-1]])) is None,'a flat shiny face gets a third picture'
 R=lambda r,m:np.uint8(np.full((99,99,3),(m*255,r*255,0)));K=np.ones((99,99),bool);ramp=np.uint8(np.repeat(np.linspace(40,250,99)[:,None],99,1)[...,None]*np.ones(3));flat=np.full((99,99,3),120,np.uint8);s=lambda k,r,m,p:shiny('x',dict(e,shine=k),R(r,m),p,K);assert not s('bright metal',.2,1.,ramp) and s('bright metal',.5,1.,ramp) and s('bright metal',.2,.4,ramp) and s('bright metal',.2,1.,flat) and not s('matt',.7,0.,flat) and s('matt',.2,0.,flat),'polished steel must shine, chalk and black caps on it fail'
 q=lambda x,y,z,s:[[[x,y,z],[x+s,y,z],[x+s,y,z+s]],[[x,y,z],[x+s,y,z+s],[x,y,z+s]]];T=np.array(q(-50,0,-50,100)+q(-20,-10,-20,40),float);N=np.array(['back']*2+['knob']*2);C=dict(at=[0,0,0],x=[1,0,0],y=[0,0,1],z=[0,-1,0],wide=110.)
 a=np.linspace(0,np.pi,41);v=lambda i,z:[40*np.cos(a[i]),-40*np.sin(a[i]),z];B=np.array([t for i in range(40) for t in([v(i,-50),v(i+1,50),v(i+1,-50)],[v(i,-50),v(i,50),v(i+1,50)])],float);nb=np.array(['bar']*80);x_=np.tile(np.linspace(-55,55,900),(900,1));band=np.uint8(np.where((np.abs(x_)>27)&(np.abs(x_)<36),235,60)[...,None]*np.ones(3));cr,wd=[mask(B,nb,np.ones(80,bool),['bar'],C,face=q)[1] for q in(.75,.15)];rw=np.uint8(np.full((900,900,3),(255,51,0)));assert shiny('x',dict(e,shine='bright metal'),rw,band,cr) and not shiny('x',dict(e,shine='bright metal'),rw,band,wd) and shiny('x',dict(e,shine='bright metal'),rw,np.full((900,900,3),60,np.uint8),wd),'a round bar shines across its width, a dull one nowhere'
 m,_=mask(T,N,np.ones(4,bool),['back'],C);k,_=mask(T,N,np.ones(4,bool),['knob'],C);r=(900/110)**2;assert abs(m.sum()/r-(10000-1600))<200 and abs(k.sum()/r-1600)<60,'the nearer piece covers the one behind'
 print('Every part beside its own photo: right finish passes; leather skin, wrong tone, wrong tint, flat color, spots across an edge and missing runs fail')
if __name__=='__main__':
 a=sys.argv[1:]
 if '--test' in a:test();sys.exit()
 shape=a.pop(a.index('--shape')+1) if '--shape' in a else None;a=[q for q in a if q!='--shape'];d=Path([q for q in a if q[:2]!='--'][0]).resolve();rest=[q for q in a if q[:2]!='--'][1:]
 if '--list' in a:print('\n'.join(q['part'] for q in listing(d,rest,shape)));sys.exit()
 out,n=plan(load(d) or {},d) if '--plan' in a else run(d,rest)
 for o in out:print('PAINT',o)
 if not out:print(f'All {n} parts have their own texture run and look like their photos' if '--plan' not in a else f'All {n} parts have a spot on their photo for every material')
 sys.exit(bool(out))
