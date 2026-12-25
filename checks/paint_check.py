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
 "paint": {"same_as": "other part"} for a mirrored twin, {"hidden": "why no photo can show it"} for the rest.
color: middle color of the material on the photo and on the part, distance in Lab.   skin: how busy the surface is, everything finer than a sixtieth of the picture. The color is read under an even white sky, the skin under lamps. Lumpier or flatter than the photo by far fails."""
import sys,json,re
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from match_check import fits,lst
from drawings_check import load
TOL,WASHED=16.,30.
slug=lambda s:re.sub(r'[^a-z0-9]+','_',s.lower()).strip('_')
def photo(q,root):
 m=q.get('match') if isinstance(q.get('match'),dict) else {};o=q.get('own_photo') or {}
 for f,b in((m.get('photo'),m.get('box')),(o.get('file'),o.get('box'))):
  for p in(Path(str(f)),Path(root)/str(f)) if f else ():
   if p.is_file():return p,b
 return None,None
def shown(q):return bool(q.get('pieces')) and not (isinstance(q.get('match'),dict) and ('hidden' in q['match'] or 'same_as' in q['match']))
def read(p):
 import cv2 as cv
 return cv.imdecode(np.fromfile(str(p),np.uint8),cv.IMREAD_COLOR)
def look(a,m=None,big=900.):
 "Middle color (Lab) and skin of a picture, or of the part of it under a mask. big = how many pixels the whole part is wide there."
 import cv2 as cv
 a=np.asarray(a);m=np.ones(a.shape[:2],bool) if m is None else m;L=cv.cvtColor(np.float32(a)/255,cv.COLOR_BGR2LAB);g=L[...,0];s=max(1.,big/130);w=cv.GaussianBlur(m.astype('f'),(0,0),s)+1e-6;d=(g-cv.GaussianBlur(np.where(m,g,0).astype('f'),(0,0),s)/w)[m];c=np.median(L[m],0)
 return c,float(100*np.sqrt(np.mean(np.clip(d,*np.percentile(d,(2,98)))**2))/(c[0]+12))
def edge(a):
 "Does a spot lie across two materials? Its color then falls into two clearly separate groups."
 import cv2 as cv
 v=np.float32(cv.cvtColor(np.float32(a)/255,cv.COLOR_BGR2LAB)).reshape(-1,3)
 if len(v)<16:return False
 _,l,c=cv.kmeans(v,2,None,(3,30,.1),3,cv.KMEANS_PP_CENTERS);n=np.bincount(l.ravel(),minlength=2).min()/len(v);within=np.sqrt(((v-c[l.ravel()])**2).sum(1).mean());return n>.12 and np.linalg.norm(c[0]-c[1])>max(24,3.2*within)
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
  f,_=photo(q,root);i=read(f) if f else None
  for e in P:
   if not e.get('on') or len(e.get('px',[]))!=4:out.append(f'{w}: paint needs on (its pieces) and px (a spot on the photo)');continue
   if len(str(e.get('what','')))<20:out.append(f'{w}: say what {lst(e["on"])[0]} is made of and how it looks (what)')
   if i is None:continue
   a=spot(i,e['px'])
   if a.shape[0]<4 or a.shape[1]<4 or e['px'][2]>i.shape[1] or e['px'][3]>i.shape[0]:out.append(f'{w}: the spot for {lst(e["on"])[0]} is not in the photo, or smaller than 4 pixels')
   elif edge(a):out.append(f'{w}: the spot for {lst(e["on"])[0]} lies across an edge or a print: choose one that shows only this material')
 return out,n
def owner(J,N):
 P=[q for q in J['parts'] if q.get('pieces')];U=sorted(set(N));at={u:next((i for i,q in enumerate(P) if fits(u,q['pieces'])),-1) for u in U};return P,np.array([at[k] for k in N])
def listing(d,want=(),shape=None):
 J=load(d);T,N=model(d,shape);P,o=owner(J,N);O=d/'proof/paint';O.mkdir(parents=True,exist_ok=True);w=[s.lower() for s in want]
 L=[dict(n=i,part=q['part'],slug=slug(q['part']),front=(q.get('match') or {}).get('front') or [0,-1,.3]) for i,q in enumerate(P) if (o==i).any() and (not w or q['part'].lower() in w)]
 (O/'list.json').write_text(json.dumps(L),encoding='utf8');np.savez(O/'list.npz',c=T.mean(1)/1000,own=o,T=T/1000,N=N.astype(str));return L
def model(d,shape=None):
 if shape:z=np.load(shape,allow_pickle=True);return z['T'].astype(float)*1000,z['N'].astype(str)
 from assembly_check import named
 G=named(d)
 if not G:raise SystemExit('no finished model to look at: build it first')
 return G[0],np.array([str(k).split('/')[0] for k in G[1]])
def mask(T,N,mine,on,C,res=900):
 "Which pixels of a part's picture show these pieces, looked at fairly straight, a little inside their borders."
 import cv2 as cv
 k=np.flatnonzero(mine);t=T[k]-np.array(C['at']);x,y,z=[t@np.array(C[a]) for a in 'xyz'];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-30;f=np.abs(n@np.array(C['z']));s=res/C['wide'];U=np.stack([res/2+x*s,res/2-y*s],2);good=np.array([fits(q,on) for q in N[k]])&(f>.55);m=np.zeros((res,res),np.uint8)
 for i in np.argsort(z.mean(1)):cv.fillPoly(m,[np.int32(np.round(U[i]*16))],int(good[i]),shift=4)
 return m,cv.erode(m,np.ones((9,9),np.uint8),borderValue=0)>0
def judge(name,e,a,b):
 "a, b = color and skin on the photo and on the part."
 d=float(np.linalg.norm(a[0]-b[0]));t=WASHED if len(str(e.get('light','')))>24 else float(e.get('tol',TOL));w=lst(e['on'])[0];out=[]
 if d>min(t,WASHED):
  l,c=b[0][0]-a[0][0],np.linalg.norm(b[0][1:]-a[0][1:]);out.append(f'{name}: {w} is '+', '.join(q for q in(('too light' if l>0 else 'too dark') if abs(l)>.5*c else '','another tint' if c>.5*abs(l) else '') if q)+f' (color off by {d:.0f}, {t:.0f} allowed; lightness {a[0][0]:.0f} on the photo, {b[0][0]:.0f} on the part)')
 if b[1]>2.2*a[1]+2.5:out.append(f'{name}: {w} is much lumpier or busier than on the photo (skin {b[1]:.1f}, photo {a[1]:.1f})')
 if a[1]>4 and b[1]<a[1]/5:out.append(f'{name}: {w} is flat, the photo shows a skin (skin {b[1]:.1f}, photo {a[1]:.1f})')
 return out
def sheet(d,q):
 "Photo | the part from the same side | the part turned."
 import cv2 as cv
 f,b=photo(q,d);s=slug(q['part']);I=[read(p) if p and Path(p).is_file() else np.zeros((900,900,3),np.uint8) for p in(f,d/f'proof/paint/{s}_0.png',d/f'proof/paint/{s}_1.png')];I[0]=spot(I[0],b) if b and I[0].any() else I[0];o=np.full((900,2720,3),41,np.uint8)
 for k,i in enumerate(I):
  r=900/max(i.shape[:2]);i=cv.resize(i,None,fx=r,fy=r,interpolation=cv.INTER_AREA if r<1 else cv.INTER_CUBIC)[:900,:900];y,x=(900-i.shape[0])//2,(900-i.shape[1])//2+k*910;o[y:y+i.shape[0],x:x+i.shape[1]]=i
 cv.imencode('.jpg',o,[cv.IMWRITE_JPEG_QUALITY,90])[1].tofile(str(d/f'proof/paint/{s}.jpg'))
def run(d,want=()):
 d=Path(d).resolve();J=load(d)
 if not J:return ['no drawings.json: the parts and their photos come first'],0
 out,n=plan(J,d);O=d/'proof/paint';w=[s.lower() for s in want];out=[] if w else out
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
  sheet(d,q);f,b=photo(q,d)
  if not f:continue
  ph=read(f);big=max((b[2]-b[0],b[3]-b[1]) if b else ph.shape[:2]);C=json.loads(s.read_text())
  for e in q['paint']:
   if len(e.get('px',[]))!=4:continue
   best=None
   for v in(0,1):
    _,m=mask(T,N,o==i,lst(e['on']),C[v])
    if m.sum()>150 and (best is None or m.sum()>2.5*best[1].sum()):best=read(O/f'{s.stem}_{v}.png'),m,read(O/f'{s.stem}_{v}c.png')
   if best is None:out.append(f'{q["part"]}: {lst(e["on"])[0]} cannot be seen on the picture of the part, although the photo shows it');continue
   A=look(spot(ph,e['px']),None,big);B=(look(best[2],best[1])[0],look(*best[:2])[1]) # color without glare, skin with the lamps on
   r=judge(q['part'],e,A,B);out+=r
   print(f'   {q["part"]}: {lst(e["on"])[0]}  color off {np.linalg.norm(A[0]-B[0]):.0f}, skin {A[1]:.1f} on the photo, {B[1]:.1f} on the part{"" if not r else "   <-- "}')
 return out,n
def test():
 import cv2 as cv,tempfile
 g=np.random.default_rng(3);tile=lambda c,s,n=200:np.uint8(np.clip(np.array(c)+cv.GaussianBlur(g.standard_normal((n,n)).astype('f'),(0,0),2.)[...,None]*s,0,255));grey,black=(150,150,150),(30,30,30);e=dict(on=['arm*'])
 a=look(tile(grey,20));assert not judge('x',e,a,look(tile(grey,25))),'the same metal passes'
 assert 'lumpier' in ' '.join(judge('x',e,a,look(tile(grey,330)))),'leather on smooth metal'
 assert 'too light' in ' '.join(judge('x',e,look(tile(black,10)),look(tile(grey,10)))),'grey where the photo is black'
 assert 'flat' in ' '.join(judge('x',e,look(tile(grey,330)),look(tile(grey,0)))),'a flat color where the photo has a skin'
 assert 'tint' in ' '.join(judge('x',e,a,look(tile((90,140,200),20)))),'brown for grey'
 assert not judge('x',{**e,'light':'the flash of this photo burns everything to white'},a,look(tile((95,95,95),20))) and judge('x',e,a,look(tile((95,95,95),20))),'a washed out photo needs its reason'
 two=tile(grey,5);two[:,100:]=30;assert edge(two) and not edge(tile(grey,60)),'a spot across an edge'
 with tempfile.TemporaryDirectory() as t:
  cv.imwrite(t+'/a.png',two);J=lambda **k:dict(parts=[dict(part='arm',pieces=['arm*'],own_photo=dict(file='a.png'),**k)]);on=dict(on=['arm*'],what='pressure-cast aluminium, fine matt skin')
  assert not plan(J(paint=[dict(on,px=[5,5,90,90])]),t)[0] and plan(J(),t)[0] and plan(J(paint=[dict(on,px=[60,5,140,90])]),t)[0] and plan(J(paint=[dict(on,px=[5,5,900,90])]),t)[0] and plan(J(paint=[dict(on,what='metal',px=[5,5,90,90])]),t)[0]
 q=lambda x,y,z,s:[[[x,y,z],[x+s,y,z],[x+s,y,z+s]],[[x,y,z],[x+s,y,z+s],[x,y,z+s]]];T=np.array(q(-50,0,-50,100)+q(-20,-10,-20,40),float);N=np.array(['back']*2+['knob']*2);C=dict(at=[0,0,0],x=[1,0,0],y=[0,0,1],z=[0,-1,0],wide=110.)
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
