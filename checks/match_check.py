"""python match_check.py --plan MODEL_FOLDER          before shaping: is every part measured off its photo?
python match_check.py MODEL_FOLDER [--shape F.npz]    while shaping and at the end: does the model measure the same? (--shape: grey triangles, T in metres and N piece names)
python match_check.py --test
Every part has its OWN photo: one that shows this part alone (a parts shop, a teardown, a repair page, looked up by the part number from the parts drawing), never one picture of the whole thing for all of them.
 "own_photo": {"source": "page it is on", "shows": "part number or name, which side", "file": "local copy, if there is one"}
 It must be GOOD: at least 250 pixels of real detail across the part (an enlarged thumbnail has none), and not dark. Go by the part number to the shop's product page, take its large pictures from every side it shows, and open the full-size file on repair pages, not the preview. A worse one only with
 "only_photo": {"why": "why nothing better exists"} together with the pages searched (own_photo: searched, below)
 And it must SHOW the part: whole, not behind other parts, no letters or lines drawn over it. Look at it and write down what you see:
 "own_photo": {..., "shown": {"share": 0.95, "covered": "nothing", "marks": "none"}}   share of the part's visible side that is really seen. Under 0.8, cut off by the picture's edge, or with marks on it, it is refused. The tool looks for cut edges and drawn lines itself.
 One side is not enough for a cast, forged or moulded body: two more photos from other sides ("sides": [{"file", "source", "shows"}], or "pose_photos" in match).
 Every own_photo says "alone": true (this part by itself, off the machine; "laid_out": true when it lies loose beside other loose parts on one picture) or false (a crop of the thing put together).
 Only when nobody shows it alone, a close crop of the built-in part: {"alone": false, "crop_of": "photo", "box": [x0, y0, x1, y1], "source": "page",
  "searched": [{"where": "address of the shop, parts or repair page opened", "words": "part number or name looked for there", "found": "what it showed instead"}, ...]}: three or more pages of three different sites, one of them under the part's own number.
 Searching is not enough: a crop is refused until the person the model is for has agreed to it for this very part. Show them what was searched and ask. Then write down the question and their own words, never yours:
  "agreed": {"asked": "May I use the crop of the whole gun for the slide?", "words": "what they answered", "when": "2026-12-31"}   The gate prints every such part each time it runs.
 This holds for every kind of model: furniture, cars, guns, trees. No two parts may share a picture or a crop.
A list of features says that a part is there, not that it is right: a grip that stands proud of its frame passes it although the photo shows the two level. So every part is measured off its close-up BEFORE it is shaped, and the finished shape is measured the same way and laid beside the photo.
In drawings.json, on every part that has pieces:
 "match": {"photo": "file or page address", "box": [x0, y0, x1, y1] of the part in it, "front": [x, y, z] the side the photo looks at, "side": "*L" to measure one of two mirrored copies,
  "level":   [{"a": "grip*", "b": "frame*", "mm": 0, "tol": 0.7, "seen": "one smooth face, only a gap line between them"}],   a stands out from b by mm, minus = sunk
  "gap":     [{"a": "grip*", "b": "frame*", "mm": 1.6, "tol": 0.7}],
  "size":    [{"on": "keyhole*", "of": ["frame*", "grip*"], "wide": 0.08, "high": 0.33}],   share of the other's width and height, or "mm": [w, h] from a drawing
  "place":   [{"on": "hole0", "in": ["ring*"], "at": [0.84, 0.27], "tol": 0.05}],   where its middle lies in the other's box on the photo: share from the left, share from the top. A piece can have the right size and depth and still sit on the wrong side. Asked for as soon as a piece compared with another one stands off its middle on the model ("front" if read off another photo)
  "outline": [{"on": ["frame*", "grip*"], "px": [[x, y], ...]}]}   traced on the photo, any scale
Every button, key and switch moves, so there is an open slot round it that goes down into the panel - never a painted line, a ridge or a button standing on a closed face:
  "buttons": [{"on": "key*", "in": "plate*", "mm": 0.8, "deep": 2}]   slot width read off its photo, and how far down one sees at least; "front" if one looks straight at it from another side. "buttons": "none: why" for a sealed foil keypad.
A small part (handle, switch, lock, lamp ...) needs an outline or two sizes, and a level for every pair of pieces that meet in view. Every other part needs one size or outline.
"match": {"same_as": "other part"} for a mirrored twin, {"hidden": "why no photo can show it, and what it was read from"} for the rest.
While building the tool finds by itself which pieces meet and fails when the plan says nothing about them. It writes proof/match/PART.png, photo and model side by side with the traced outline on both. Look at each one and write in match.json {"part": {"key": as printed, "same": [three or more things compared], "differs": [{"what", "why"}]}}: a new shape asks for a new look."""
import sys,json,re,fnmatch,hashlib
from pathlib import Path
import numpy as np
from photo import shot
sys.path.insert(0,str(Path(__file__).resolve().parent))
from drawings_check import load,pieces
from detail_check import SMALL,KEYED
kind=lambda k:re.sub(r'(_hex|_pt12)$','',re.sub(r'[LR]?\d*$','',k))
lst=lambda v:v if isinstance(v,list) else [v]
fits=lambda k,z:any(fnmatch.fnmatchcase(k,q) for q in lst(z))
def small(q):return bool(SMALL.search(q.get('part','')) or KEYED.search(q.get('part','')) or q.get('features'))
BUTTON=re.compile(r'\b(push.?button|button|switch|rocker|key ?pad|toggle|window control|call unit)',re.I)
NOBUTTON=re.compile(r'(blank|plug|without|hole of)',re.I)
SEARCH=re.compile(r'(google|bing|duckduckgo|yahoo|pinterest)\.[a-z.]+/|/images?/search|[?&](q|_nkw|query|k)=',re.I)
def share(a,b):
 w=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]));s=lambda c:max(1e-9,(c[2]-c[0])*(c[3]-c[1]));return w/min(s(a),s(b)),max(s(a),s(b))/min(s(a),s(b))
def whole(f,root):
 "The whole picture as a box, so that a crop of one small part of it is told apart from the picture of the assembly."
 for p in (Path(f),Path(root)/f) if f else ():
  if p.is_file():
   try:
    from PIL import Image
    with Image.open(p) as i:return [0,0,*i.size]
   except Exception:return None
LEAST=250;DIM=22.
def detail_of(i):
 "Pixels of real detail along the longer side. A small picture that was blown up can be shrunk again without losing anything: that shows how small it really is."
 import cv2 as cv
 g=cv.cvtColor(i,cv.COLOR_BGR2GRAY).astype('f');lo,hi=np.percentile(g,(1,99));g=np.clip((g-lo)/max(hi-lo,1),0,1);e=np.abs(g-cv.GaussianBlur(g,(0,0),8)).mean()+1e-6;h,w=g.shape;last=1.
 for s in(1.25,1.5,2,3,4,6,8,12):
  q=cv.resize(cv.resize(g,(max(2,round(w/s)),max(2,round(h/s))),interpolation=cv.INTER_AREA),(w,h),interpolation=cv.INTER_CUBIC)
  if np.abs(g-q).mean()/e>.10:break
  last=s
 return round(max(h,w)/last)
def good_photo(J,root='.'):
 "Is the picture a part is measured on good enough to be shaped from?"
 import cv2 as cv
 out=[]
 for q in J.get('parts',[]):
  m=q.get('match') if isinstance(q.get('match'),dict) else {};o=q.get('own_photo') or {}
  if not q.get('pieces') or m.get('hidden') or m.get('same_as'):continue
  y=q.get('only_photo') or {}
  if poor_ok(q):continue
  if y:out.append(f"{q['part']}: only_photo excuses nothing yet: {searched(q)[1] or 'say why nothing better exists'}")
  sharp=False # more pictures of the same part, each laid over the model by pose_check.py: one good one is enough
  for v in m.get('pose_photos',[]):
   p=next((p for p in(Path(str(v)),Path(root)/str(v)) if p.is_file()),None);i=shot(p) if p else None
   if i is not None:sharp|=detail_of(i)>=LEAST and np.percentile(cv.cvtColor(np.float32(i)/255,cv.COLOR_BGR2LAB)[...,0],75)>=DIM
  if sharp:continue
  f=next((p for v in(m.get('photo'),o.get('file')) if v for p in(Path(str(v)),Path(root)/str(v)) if p.is_file()),None);w=q['part']
  if f is None:out.append(f'{w}: its photo is not on this computer, so nobody measured it: save it and name the file');continue
  i=shot(f)
  if i is None:out.append(f'{w}: {f.name} is not a picture');continue
  b=m.get('box') if m.get('photo') and Path(str(m['photo'])).name==f.name else None
  if b and len(b)==4 and b[2]>b[0]+8 and b[3]>b[1]+8:i=i[max(0,int(b[1])):int(b[3]),max(0,int(b[0])):int(b[2])]
  if min(i.shape[:2])<8:continue
  n=detail_of(i);L=cv.cvtColor(np.float32(i)/255,cv.COLOR_BGR2LAB)[...,0];say='look the part up by its number and take the large pictures of its product page, or write only_photo with three places searched'
  if n<LEAST:out.append(f'{w}: its photo {f.name} holds only {n} pixels of real detail across the part ({LEAST} at least): {say}')
  elif np.percentile(L,75)<DIM:out.append(f'{w}: its photo {f.name} is too dark to read its shape: {say}')
 return out
def cut_off(i,much=.22):
 "On a plain background: which edges of the picture cut through the part? much = share of an edge that may hold something else."
 import cv2 as cv
 h,w=i.shape[:2]
 if min(h,w)<60:return []
 g=i.max(2);dark=lambda v:np.percentile(v,95)<26;x0=y0=0;x1,y1=w,h # thin black bars at the sides come from the picture viewer, not from the photo
 while x0<w*.05 and dark(g[:,x0]):x0+=1
 while x1>w*.95 and dark(g[:,x1-1]):x1-=1
 while y0<h*.05 and dark(g[y0]):y0+=1
 while y1>h*.95 and dark(g[y1-1]):y1-=1
 i=i[y0+2*(y0>0):y1-2*(y1<h),x0+2*(x0>0):x1-2*(x1<w)];h,w=i.shape[:2]
 L=cv.cvtColor(np.float32(i)/255,cv.COLOR_BGR2LAB);t=max(2,min(h,w)//100);S={'top':L[:t].reshape(-1,3),'bottom':L[-t:].reshape(-1,3),'left':L[:,:t].reshape(-1,3),'right':L[:,-t:].reshape(-1,3)};A=np.concatenate(list(S.values()));b=np.median(A,0)
 if (np.linalg.norm(A-b,axis=1)<5).mean()<.6:return [] # no plain background: only the eye can tell
 return [k for k,v in S.items() if (np.linalg.norm(v-b,axis=1)>14).mean()>much]
def drawn_on(i):
 "Letters, arrows and frames somebody drew over the photo: thin strokes of one pure color that no real surface has."
 import cv2 as cv
 k=min(1.,900/max(i.shape[:2]));i=cv.resize(i,None,fx=k,fy=k,interpolation=cv.INTER_AREA) if k<1 else i;H=cv.cvtColor(np.float32(i)/255,cv.COLOR_BGR2HSV);pure=((H[...,1]>.86)&(H[...,2]>.8)).astype('uint8');out=[]
 for n,(a,b) in dict(red=(345,15),yellow=(50,68),green=(95,145),blue=(215,250),pink=(290,335)).items():
  m=pure*(((H[...,0]>=a)|(H[...,0]<=b)) if a>b else ((H[...,0]>=a)&(H[...,0]<=b))).astype('uint8');thick=cv.morphologyEx(m,cv.MORPH_OPEN,np.ones((9,9),'uint8'));thin=int((m&(1-cv.dilate(thick,np.ones((5,5),'uint8')))).sum())
  if thin>.0015*m.size and thin>.5*m.sum():out.append(n)
 return out
def shown(J,root='.'):
 "Does the photo show the part itself, or something else in front of it?"
 import cv2 as cv
 out=[]
 for q in J.get('parts',[]):
  m=q.get('match') if isinstance(q.get('match'),dict) else {};o=q.get('own_photo') or {}
  if not q.get('pieces') or m.get('hidden') or m.get('same_as') or not o:continue
  w=q['part'];y=q.get('only_photo') or {};only=poor_ok(q);s=o.get('shown');say='find a photo that shows the part itself, or write only_photo with three places searched'
  if not isinstance(s,dict) or not isinstance(s.get('share'),(int,float)) or not str(s.get('covered','')).strip() or not str(s.get('marks','')).strip():out.append(f'{w}: look at its photo and write how much of the part it shows (own_photo: shown: share, covered, marks)');continue
  if only:continue
  if s['share']<.8:out.append(f"{w}: its photo shows only {s['share']:.0%} of it, behind {s['covered']}: {say}")
  f=next((p for v in(o.get('file'),m.get('photo')) if v for p in(Path(str(v)),Path(root)/str(v)) if p.is_file()),None);i=shot(f) if f else None
  if i is not None and not o.get('crop_of'):
   c=cut_off(i);d=drawn_on(i)
   if c and len(str(s.get('edge','')))<15:out.append(f"{w}: the {' and '.join(c)} edge of the picture cuts through the part ({f.name}): {say}; if only something else is cut there, say what (shown: edge)")
   if d and str(s['marks']).strip().lower() in('none','no','nothing'):out.append(f"{w}: thin pure {' and '.join(d)} lines lie over its photo ({f.name}), yet marks says none: {say}; if they belong to the part, say so in marks")
  b=o.get('box')
  if o.get('alone') and b and len(b)==4: # the box drawn in the photo must hold the whole part too, and nothing of its neighbour
   f=next((p for v in(o.get('crop_of'),o.get('file')) if v for p in(Path(str(v)),Path(root)/str(v)) if p.is_file()),None);i=shot(f) if f else None
   if i is not None:
    x0,y0,x1,y1=[max(0,int(v)) for v in b];c=cut_off(i[y0:y1,x0:x1],.02)
    if c and len(str(s.get('edge','')))<15:out.append(f"{w}: the {' and '.join(c)} side of the box {b} cuts through something ({f.name}): draw it round the whole part and nothing else; if the picture itself ends there, say so (shown: edge)")
  made=[h for h in(q['made'].values() if isinstance(q.get('made'),dict) else [q.get('made')]) if h in('cast','forged','moulded','milled')]
  if made and not small(q):
   n={str(o.get('file') or o.get('source'))}|{str(v) for v in m.get('pose_photos',[])}|{str(v.get('file') or v.get('source')) for v in q.get('sides',[]) if isinstance(v,dict) and len(str(v.get('shows','')))>5}
   if len(n)<3:out.append(f"{w}: a {made[0]} body has shape on every side, and only {len(n)} side{'s have' if len(n)>1 else ' has'} a photo: add photos from other sides (sides: file, source, shows) until there are three")
 return out
def searched(q):
 "Pages really opened while looking for this part by itself -> (good entries, what is missing). The same proof stands behind a crop and behind a poor photo."
 S=[z for z in (q.get('own_photo') or {}).get('searched',[]) if isinstance(z,dict)];ok=[z for z in S if str(z.get('where','')).startswith('http') and not SEARCH.search(str(z['where'])) and len(str(z.get('words','')))>2 and len(str(z.get('found','')))>19];hosts={re.sub(r'^www\.','',str(z['where']).split('/')[2]) for z in ok};no=str(q.get('number','none'));num=[] if no.lower().startswith('none') else [t for t in re.findall(r'[A-Za-z0-9][A-Za-z0-9./-]{2,}',no) if re.search(r'\d{2}',t)]
 if len(ok)<3 or len(hosts)<3:return ok,f"{len(hosts)} site{'' if len(hosts)==1 else 's'} searched for the part alone, three are needed (own_photo: searched: where, words, found)"
 if num and not any(t.lower() in str(z['words']).lower() for z in ok for t in num):return ok,f'nobody looked for it under its own number {no} (searched: words)'
 return ok,''
def poor_ok(q):return len(str((q.get('only_photo') or {}).get('why','')))>24 and not searched(q)[1]
def by_hand(J):
 "Answers that were filled in for many parts at once. Each one is a claim that somebody looked."
 out=[];P=[q for q in J.get('parts',[]) if q.get('pieces')];same={}
 for q in P:
  w=q['part'];o=q.get('own_photo') or {};m=q.get('match') if isinstance(q.get('match'),dict) else {};s=o.get('shown') or {}
  if o.get('alone') is False and len(str(s.get('beside','')))<15:out.append(f'{w}: the photo shows the whole thing: say what stands round this part on it and hides which side (own_photo: shown: beside)')
  why={}
  for k,v in (m.get('without') or {}).items() if isinstance(m.get('without'),dict) else ():why.setdefault(str(v).strip().lower(),set()).add(kindname(k).rstrip('0123456789*?'))
  for v,k in why.items():
   if 'own entry' in v or len(k)>4:out.append(f"{w}: {len(k)} pieces are taken out of the comparison with one sentence ({v[:40]}): without is only for pieces that were really off when the photo was made, each seen on it")
  for a,t in(('shows',o.get('shows')),('only_photo',(q.get('only_photo') or {}).get('why')),('no_size',(q.get('no_size') or {}).get('measured')),('beside',s.get('beside'))):
   if t:same.setdefault((a,re.sub(r'\W+',' ',str(t)).strip().lower()),[]).append(w)
 for (a,t),k in same.items():
  if len(k)>1:out.append(f"{', '.join(k[:4])}: one and the same sentence stands under {a} ({t[:40]}): look at every part by itself")
 return out
def agreed(w,o):
 "Did the person the model is for agree to do without a photo of this very part? -> what is missing, '' when they did."
 a=(o or {}).get('agreed')
 if not isinstance(a,dict):return 'nobody has agreed to do without one: show what was searched and ask (agreed: asked, words, when)'
 if not re.search(rf"(?<!\w){re.escape(w.lower())}(?!\w)",str(a.get('asked','')).lower()):return 'the question that was asked does not name this part (agreed: asked)'
 if not str(a.get('words','')).strip():return 'their own words are missing (agreed: words)'
 return '' if re.fullmatch(r'\d{4}-\d\d-\d\d.*',str(a.get('when',''))) else 'the day they said so is missing (agreed: when)'
def own_photos(J,root='.'):
 "Every part on its own picture; a crop of a wider one only after looking for it alone."
 out=[];used=[];said={};lone=[];pics=[]
 for q in J.get('parts',[]):
  if not q.get('pieces'):continue
  if isinstance(q.get('match'),dict) and ('hidden' in q['match'] or 'same_as' in q['match']) and not q.get('own_photo'):continue
  w=q['part'];o=q.get('own_photo')
  if not o:out.append(f'{w}: no photo of this part by itself (own_photo: source and shows, looked up by its part number)');continue
  s=str(o.get('source',''))
  if not s.startswith('http') or SEARCH.search(s):out.append(f'{w}: own_photo needs the address of the page the photo is on, not of a search')
  if len(str(o.get('shows','')))<6:out.append(f'{w}: say what its own photo shows (part number or name, which side)')
  c=o.get('crop_of');b=o.get('box')
  if c:
   if not b or len(b)!=4 or b[2]<=b[0] or b[3]<=b[1]:out.append(f'{w}: a crop needs its box in the photo');continue
  a=o.get('alone')
  if not isinstance(a,bool):out.append(f'{w}: does its photo show this part alone, off the machine? (own_photo: alone true or false)')
  elif not a:
   ok,why=searched(q)
   if why:out.append(f'{w}: its photo is only a piece of a picture of the whole thing: '+why)
   no=agreed(w,o)
   if no:out.append(f'{w}: its photo is only a piece of a picture of the whole thing, and '+no)
   for z in ok:
    t=re.sub(r'\W+',' ',str(z['found'])).strip().lower()
    if said.setdefault(t,w)!=w:out.append(f'{w}: the same words as for {said[t]} stand under searched: look for every part by itself')
  f=o.get('file')
  if a and not o.get('laid_out'):lone.append((w,str(c or f or s+'|'+str(o.get('shows','')))))
  pics.append((w,str(c or f or s+'|'+str(o.get('shows','')))))
  if f and not Path(f).is_file() and not (Path(root)/f).is_file():out.append(f'{w}: its own photo {f} is not there')
  me=(c or f or s+'|'+str(o.get('shows','')).strip().lower(),b if c else whole(f,root))
  for v,(k,d) in used:
   if k==me[0] and (d is None or me[1] is None or (lambda z:z[0]>.7 and z[1]<2.5)(share(d,me[1]))):out.append(f'{w}: shows the same picture as {v}; each part gets its own');break
  used.append((w,me))
 for w,k in lone:
  v=next((v for v,z in pics if z==k and v!=w),None)
  if v:out.append(f'{w}: its photo is said to show it alone, yet {v} is measured on the same picture: then it shows more than one part (laid_out for loose parts side by side, else alone: false)')
 return out
def plan(J,root='.'):
 out=[];n=0;all_={q.get('part') for q in J.get('parts',[])}
 for q in J.get('parts',[]):
  if not q.get('pieces'):continue
  n+=1;w=q['part'];m=q.get('match')
  if not m:out.append(f'{w}: not measured off its photo yet (match: photo, box, front, level, gap, size, outline)');continue
  if 'same_as' in m:
   if m['same_as'] not in all_-{w}:out.append(f"{w}: same_as names no other part of the list")
   continue
  if 'hidden' in m:
   if len(str(m['hidden']))<25 or small(q):out.append(f'{w}: '+('a small part one can see is measured off a photo, not hidden' if small(q) else 'say why no photo can show it, and what it was read from'))
   continue
  if not m.get('photo'):out.append(f'{w}: match names no photo')
  if len(m.get('front',[]))!=3:out.append(f'{w}: which side does the photo look at? (front)')
  if not str(m.get('photo','')).startswith('http') and m.get('photo') and len(m.get('box',[]))!=4:out.append(f'{w}: where is the part in the photo? (box)')
  if 'without' in m and not (isinstance(m['without'],dict) and all(len(str(v))>14 for v in m['without'].values())):out.append(f'{w}: without: name each piece the photo was made without, and how one sees that it is off')
  for l in m.get('level',[]):
   if not {'a','b','mm'}<=set(l) or len(str(l.get('seen','')))<8:out.append(f'{w}: a level needs a, b, mm and what the photo shows (seen)')
  for l in m.get('gap',[]):
   if not {'a','b','mm'}<=set(l):out.append(f'{w}: a gap needs a, b and mm')
  for l in m.get('size',[]):
   if 'on' not in l or not ('mm' in l or 'of' in l and ({'wide','high'}&set(l))):out.append(f'{w}: a size needs on, and mm or of with wide or high')
  for l in m.get('place',[]):
   if not {'on','in','at'}<=set(l) or len(l['at'])!=2 or l['at'][0] is l['at'][1] is None or not all(v is None or -.5<=float(v)<=2.5 for v in l['at']):out.append(f'{w}: a place needs on, in and at: share from the left and from the top of the other piece on the photo')
   elif None in l['at'] and len(str(l.get('why','')))<25:out.append(f'{w}: a place with one direction left open (None) is only for a piece that travels: say in why how it moves and how the photo differs (25 letters)')
  for l in m.get('outline',[]):
   if len(l.get('px',[]))<4 or 'on' not in l:out.append(f'{w}: an outline needs on and at least four points (px)')
   if 'mirror' in l and len(str(l['mirror']))<25:out.append(f'{w}: outline taken mirrored: say in mirror which two copies are each other mirrored and why the photographed one cannot be named (at least 25 letters)')
  for l in m.get('size',[]):
   if 'of' in l and sorted(map(str,lst(l['on'])))==sorted(map(str,lst(l['of']))):out.append(f"{w}: size of {lst(l['on'])[0]} against itself is always 100%, that measures nothing: compare it with another piece, or trace its outline")
  nz=sum(('wide' in l)+('high' in l)+2*('mm' in l) for l in m.get('size',[]))
  whole_=len(m.get('pose_photos',[]))>1 # pose_check lays the whole outline over two or more photos: more than any two sizes
  if small(q) and not (m.get('outline') or whole_ or nz>1):out.append(f'{w}: trace its outline on the photo, or read two sizes off it')
  if not small(q) and not (m.get('outline') or whole_ or nz or m.get('level')):out.append(f'{w}: read at least one size, level or outline off the photo or drawing')
  bt=m.get('buttons');moves=BUTTON.search(w) and not NOBUTTON.search(w)
  if moves and not bt:out.append(f'{w}: a button has an open slot round it: read its width off the photo (buttons: on, in, mm, deep)')
  if isinstance(bt,str) and len(bt)<20:out.append(f'{w}: buttons: say why there is no slot')
  if isinstance(bt,list):
   for l in bt:
    if not {'on','in','mm'}<=set(l) or not 0<float(l.get('mm',0))<=6:out.append(f'{w}: a button needs on, in and the width of its slot in mm')
  if small(q) and len(q['pieces'])>1 and not m.get('level'):out.append(f'{w}: say how its pieces stand to each other: level, proud or sunk, in mm (level)')
 return out,n
def seen_from(poses,q,least=.86):
 "Where the camera of the part's own photo stood, off proof/pose.json; None when the outline did not fit well enough."
 v=poses.get(q['part'],{}).get('views',{}).get(Path((q.get('match') or {}).get('photo','')).stem);f=np.asarray(q['match']['front'],float);return v if v and v['iou']>=least and not v.get('drawn') and f@np.asarray(v['front'])>.35*np.linalg.norm(f) else None # an outline can fit just as well from behind: the side has to agree
def closer(E,T,N,own,l,m,view):
 "A step of 2 mm between two small pieces is lost in a picture of a part 700 mm long (one point = 2.7 mm, measured 5.4 for a true 2.2): such a pair is looked at again in a picture round its smaller piece."
 if E.h<=1:return E
 z=[*lst(l['a']),*lst(l['b'])];pair=[k for k in own if fits(k,z) and (not m.get('side') or fits(k,m['side']) or not any(fits(q,[y]) and fits(q,m['side']) for y in z if fits(k,[y]) for q in own))]
 size=lambda k:float(np.ptp((T[np.isin(N,k)].reshape(-1,3)@E.B)[:,:2],axis=0).max());two=[g for g in([k for k in pair if fits(k,lst(l[q]))] for q in 'ab') if g]
 if len(two)<2:return E
 small=min(two,key=size) # the frame goes round the smaller one: a foil of 90 mm on a rail of 2 m read 1.0 for a true .2
 if 2*size(small)>size(own):return E
 return Front(T,N,np.isin(N,small),pad=.5,front=l['front']) if len(l.get('front',[]))==3 else Front(T,N,np.isin(N,small),pad=.5,**view)
class Front:
 "The model seen from one side without perspective: for every point the height of the nearest surface, its piece and its slope."
 def __init__(s,T,N,own,front,res=260,pad=.12,turn=0.,up=None): # turn = degrees the part sits turned on the model against its upright photo, clockwise as the photo sees it
  w=np.asarray(front,float);w/=np.linalg.norm(w);u=np.cross((0,0,1) if abs(w[2])<.9 else (0,1,0),w);u/=np.linalg.norm(u);v_=np.cross(w,u);t_=np.radians(turn);u,v_=np.cos(t_)*u-np.sin(t_)*v_,np.sin(t_)*u+np.cos(t_)*v_;
  if up is not None:v_=np.asarray(up,float);v_-=w*(v_@w);v_/=np.linalg.norm(v_);u=np.cross(v_,w) # the view pose_check found for this photo
  s.B=np.stack([u,v_,w],1);Q=T@s.B;q=Q[own].reshape(-1,3);lo,hi=q.min(0),q.max(0);e=(hi-lo)[:2].max();h=s.h=max(e/res,.05);lo=lo[:2]-e*pad;hi_=hi[:2]+e*pad;s.lo=lo;W,H=(np.ceil((hi_-lo)/h).astype(int)+1)
  Z=np.full((H,W),-1e9);I=np.full((H,W),-1);a,b=Q[...,:2].min(1),Q[...,:2].max(1);k=np.flatnonzero((b>=lo).all(1)&(a<=hi_).all(1)&(Q[...,2].min(1)<hi[2]+60))
  for i in k:
   t=Q[i];i0,j0=np.maximum(np.ceil((a[i]-lo)/h).astype(int),0);i1,j1=np.minimum(np.floor((b[i]-lo)/h).astype(int),(W-1,H-1))+1
   if i0>=i1 or j0>=j1:continue
   x=lo[0]+np.arange(i0,i1)*h;y=(lo[1]+np.arange(j0,j1)*h)[:,None];A_,B_,C_=t;d=(B_[1]-C_[1])*(A_[0]-C_[0])+(C_[0]-B_[0])*(A_[1]-C_[1])
   if abs(d)<1e-9:continue
   p=((B_[1]-C_[1])*(x-C_[0])+(C_[0]-B_[0])*(y-C_[1]))/d;r=((C_[1]-A_[1])*(x-C_[0])+(A_[0]-C_[0])*(y-C_[1]))/d;z=p*A_[2]+r*B_[2]+(1-p-r)*C_[2];S=Z[j0:j1,i0:i1];m=(p>=-1e-6)&(r>=-1e-6)&(p+r<=1+1e-6)&(z>S);S[m]=z[m];I[j0:j1,i0:i1][m]=i
  s.Z,s.I=Z,I;s.K=np.where(I>=0,N[I],'');s.U,c=np.unique(s.K,return_inverse=True);s.C=c.reshape(s.K.shape);n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0])@s.B;s.n=n/np.maximum(np.linalg.norm(n,axis=1),1e-12)[:,None]
 def mask(s,z):return np.array([bool(k) and bool(fits(k,z)) for k in s.U],bool)[s.C] # pieces are compared by number: much quicker than by name
 def level(s,a,b):
  "How far a stands out from b where they meet: the faces a little way in from the seam, not its rounded edges."
  from scipy import ndimage as nd
  h=s.h;db,ib=nd.distance_transform_edt(~b,return_indices=True);da=nd.distance_transform_edt(~a);seam=max(3.,4*h)
  near=a&(db*h<seam)
  if near.sum()<4:return None
  deep=lambda m:float(np.percentile(nd.distance_transform_edt(m)[m],95))*h
  ra,rb=min(2.5,.5*deep(a)),min(2.5,.5*deep(b));ds=nd.distance_transform_edt(~near)*h;reach=2.5*seam;fa,fb=[m&(nd.distance_transform_edt(m)*h>=r)&(ds<reach) for m,r in((a,ra),(b,rb))]
  if not fa.any() or not fb.any():fa,fb=a&(ds<reach),b&(ds<reach)
  i=nd.distance_transform_edt(~fb,return_indices=True)[1];return float(np.median((s.Z-s.Z[tuple(i)])[fa]))
 def gap(s,a,b):
  from scipy import ndimage as nd
  h=s.h;d=nd.distance_transform_edt(~b)*h;rim=a&~nd.binary_erosion(a);v=d[rim];v=v[v<max(8.,6*v.min())];return float(max(0,np.median(v)-h)) if len(v) else None
 def meets(s,own):
  "Pairs of pieces that border each other in view over a good part of the smaller one's edge."
  from scipy import ndimage as nd
  g={}
  for i,k in enumerate(s.U):
   if k:g.setdefault(kind(k),[]).append(i)
  M={}
  for q,v in g.items():t=np.zeros(len(s.U),bool);t[v]=True;M[q]=t[s.C]
  R={q:m&~nd.binary_erosion(m) for q,m in M.items()};n={q:int(m.sum()) for q,m in M.items()};l_={q:int(m.sum()) for q,m in R.items()};out=[];mine={kind(k) for k in own};far=max(2.6,2.5*s.h);w=int(far/s.h)+3
  for a in sorted(mine&set(M)):
   if n[a]<12:continue
   y,x=np.nonzero(M[a]);c=np.s_[max(0,y.min()-w):y.max()+w+1,max(0,x.min()-w):x.max()+w+1];d=(nd.distance_transform_edt(~M[a][c])*s.h)<far # only the neighbourhood of a can touch it
   for b in M:
    if b==a or b in mine and b<a or n[b]<12:continue
    t=(R[b][c]&d).sum();l=min(l_[a],l_[b])
    if t>max(6,.22*l):out.append((a,b))
  return out,M
def hull(s,m):
 y,x=np.nonzero(m);return s.lo+np.stack([x,y],1)*s.h
def overlay(px,m,mirror=False):
 "Lays a traced outline over a silhouette: only moved, turned, scaled, a little leaned or squeezed. Returns the share both have in common, how much it was squeezed, and the outline in the picture. A mirrored one counts only when the plan says why (mirror), else a part seen from its wrong side would pass."
 import cv2 as cv
 from scipy.optimize import minimize
 P=np.asarray(px,float)*[1,-1];P=P-P.mean(0);H,W=m.shape
 def raster(Q):o=np.zeros((H,W),np.uint8);cv.fillPoly(o,[np.round(Q*16).astype(np.int32)],1,shift=4);return o>0
 A=raster((P-P.min(0))/np.ptp(P,axis=0).max()*min(H,W)*.8+min(H,W)*.05);ya,xa=np.nonzero(m);c=np.array([xa.mean(),ya.mean()]);sc=np.sqrt(m.sum()/max(cv.contourArea(P.astype('f')),1e-9));best=(0,1,None)
 def place(v,f):a,k,l,t=v[2],np.exp(v[3]),v[4],np.exp(v[5]);M=np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]])@np.array([[k*t,l],[0,k/t]]);return (P*[f,1]*sc)@M.T+c+v[:2]*10
 def cost(v,f):r=raster(place(v,f));u=(r|m).sum();return 1-(r&m).sum()/max(u,1)+.25*max(0,abs(v[5])-.05)+.12*max(0,abs(v[4])-.12)
 for f in((1,-1) if mirror else (1,)):
  for a0 in(0,.18,-.18):
   r=minimize(cost,np.array([0,0,a0,0,0,0.]),args=(f,),method='Nelder-Mead',options=dict(maxiter=500,xatol=1e-3,fatol=1e-4,initial_simplex=np.array([[0,0,a0,0,0,0]]+[[(q==i)*e+(i==2)*a0 for i,e in enumerate((.6,.6,.12,.1,.12,.08))] for q in range(6)])));Q=place(r.x,f);R=raster(Q);j=(R&m).sum()/max((R|m).sum(),1)
   if j>best[0]:best=(float(j),float(np.exp(2*abs(r.x[5]))),Q);X=(r.x,f)
 for f in((1,-1) if mirror else (1,)): # second start: the outline's own box laid on the box of the silhouette, else a row of equal slots catches one slot too far along
  Q=place(np.zeros(6),f);w0=np.ptp(Q,axis=0);k=np.log(max((np.ptp(xa)+1)/max(w0[0],1e-9),(np.ptp(ya)+1)/max(w0[1],1e-9)));d=np.array([xa.min()+xa.max(),ya.min()+ya.max()])/2+.5-c-(Q.min(0)+Q.max(0)-2*c)/2*np.exp(k)
  x=np.array([d[0]/10,d[1]/10,0,k,0,0]);r=minimize(cost,x,args=(f,),method='Nelder-Mead',options=dict(maxiter=400,xatol=1e-3,fatol=1e-4,initial_simplex=np.array([x]+[x+np.eye(6)[q]*g*.3 for q,g in enumerate((.6,.6,.12,.1,.12,.08))])));Q=place(r.x,f);R=raster(Q);j=(R&m).sum()/max((R|m).sum(),1)
  if j>best[0]:best=(float(j),float(np.exp(2*abs(r.x[5]))),Q);X=(r.x,f)
 for e,x,f in((.5,None,0),(.25,None,0),(.2,np.zeros(6),1),*([(.2,np.zeros(6),-1)] if mirror else []),(.25,None,0)) if best[2] is not None else (): # the search stops early in a dent: start again from the best place, so the result no longer hangs on the picture's size
  x,f=X if x is None else (x,f);r=minimize(cost,x,args=(f,),method='Nelder-Mead',options=dict(maxiter=400,xatol=1e-3,fatol=1e-4,initial_simplex=np.array([x]+[x+np.eye(6)[q]*d*e for q,d in enumerate((.6,.6,.12,.1,.12,.08))])));Q=place(r.x,f);R=raster(Q);j=(R&m).sum()/max((R|m).sum(),1)
  if j>best[0]:best=(float(j),float(np.exp(2*abs(r.x[5]))),Q);X=(r.x,f)
 return best
def picture(F,q,m,out,line=None):
 import cv2 as cv
 w=520;n=F.n[F.I];L=np.clip(.35+.65*(n@np.array([-.45,.55,.7])),0,1);g=np.where(F.I>=0,L*225+15,60).astype(np.uint8);k=np.zeros(F.K.shape,np.int32)
 for i,z in enumerate(np.unique(F.K)):k[F.K==z]=i
 e=(np.abs(np.diff(k,axis=0,prepend=k[:1]))+np.abs(np.diff(k,axis=1,prepend=k[:,:1])))>0;g[e]=g[e]//2;im=cv.cvtColor(g,cv.COLOR_GRAY2BGR);f=w/im.shape[1]*2;im=cv.resize(im,None,fx=f,fy=f,interpolation=cv.INTER_LINEAR)
 if line is not None:cv.polylines(im,[np.round(line*f).astype(np.int32)],True,(40,60,235),1,cv.LINE_AA)
 im=im[::-1].copy();S=[im];p=str(m.get('photo',''))
 if p and not p.startswith('http') and Path(p).is_file():
  a=shot(p);x0,y0,x1,y1=[int(v) for v in m['box']];a=a[max(0,y0):y1,max(0,x0):x1]
  if a.size:a=cv.resize(a,None,fx=2*w/a.shape[1],fy=2*w/a.shape[1],interpolation=cv.INTER_CUBIC);S=[a,im]
 out.parent.mkdir(parents=True,exist_ok=True);o=np.vstack([cv.copyMakeBorder(v,0,12,0,max(0,2*w-v.shape[1]),cv.BORDER_CONSTANT,value=(255,255,255))[:,:2*w] for v in S]);cv.imencode('.png',o)[1].tofile(str(out));return len(S)>1
def slot(T,N,k,panel,front,mm,turned=0):
 """Looks straight at one button, square to the face it stands in: how wide the opening round it is, how deep one sees into it, and over how much of its edge it is open."""
 from scipy import ndimage as nd
 F=Front(T,N,np.isin(N,[k]),front,res=240,pad=.0+.35);a=nd.binary_fill_holes(F.K==k);b=F.mask(panel)&~a # a sign printed on the button is not its edge
 if a.sum()<30 or b.sum()<30:return None
 h=F.h;d=nd.distance_transform_edt(~a)*h;s=b&(d>mm+.8)&(d<mm+7)
 if s.sum()<20:return None
 y,x=np.nonzero(s);z=F.Z[s];hi=z>np.percentile(z,30)-1.5;C=np.c_[x,y,np.ones(len(x))];c=np.linalg.lstsq(C[hi],z[hi],rcond=None)[0]
 if turned<3 and np.hypot(c[0],c[1])/h>.06: # the panel slopes: a view from the side hides one flank of the slot, so look again square to it
  return slot(T,N,k,panel,F.B@np.array([-c[0]/h,-c[1]/h,1.]),mm,turned+1)
 Y,X=np.mgrid[:a.shape[0],:a.shape[1]];deep=c[0]*X+c[1]*Y+c[2]-F.Z
 g=(~a)&(d<3*mm+1.5)&(deep>.5)&(F.Z>-1e8);rim=nd.binary_dilation(a)&~a;L,_=nd.label(g);g=np.isin(L,np.setdiff1d(L[nd.binary_dilation(a,iterations=3)&g],[0]));near=nd.distance_transform_edt(~g)*h<max(.35,1.6*h);open_=float(near[rim].mean());wide=float(g.sum()*h*h/max(rim.sum()*h*1.12*max(open_,.05),1e-6));return wide,float(np.percentile(deep[g],75)) if g.any() else 0.,open_
def key(T,N,own):v=np.round(np.sort(T[np.isin(N,own)].reshape(-1,3),axis=0),1);return hashlib.sha1(v.tobytes()).hexdigest()[:10]
def measure(J,T,N,folder=None,looked=None):
 f_=Path(folder)/'proof/pose.json' if folder else None;poses=json.loads(f_.read_text(encoding='utf8')) if f_ and f_.is_file() else {}
 out=[];n=0;said={};names=sorted(set(N)-{''});parts=[q for q in J.get('parts',[]) if q.get('pieces')]
 for q in parts:
  for l in (q.get('match') or {}).get('level',[]):said.setdefault(q['part'],[]).append((l['a'],l['b']))
 T0,N0=T,N
 every=[p for v in said.values() for p in v];tiny=[z for q in parts if small(q) for z in q['pieces']];ask=set()
 link={}
 def group(k):
  while link.get(k,k)!=k:k=link[k]
  return k
 for x,y in every: # pieces whose standing to each other is told, straight or through a third one
  g=sorted({group(kind(k)) for k in names if fits(k,x) or fits(k,y)})
  for k in g[1:]:link[k]=g[0]
 for q in parts:
  m=q.get('match') or {}
  if not m or 'same_as' in m or 'hidden' in m or len(m.get('front',[]))!=3:continue
  w=q['part'];own=[k for k in names if fits(k,q['pieces']) and (not m.get('side') or fits(k,m['side']))];hang=[z for k in('level','gap') for l in m.get(k,[]) for z in(*lst(l['a']),*lst(l['b']))]+[z for l in m.get('outline',[]) for z in lst(l['on'])]+[z for l in m.get('size',[]) for z in lst(l.get('of',[]))]
  if not own:out.append(f'{w}: none of its pieces is on the model');continue
  if m.get('side'):
   gone=sorted({kind(k) for k in names if fits(k,q['pieces'])}-{kind(k) for k in own}-{kind(k) for k in names if fits(k,list(m.get('side_why') or {}))})
   if gone:out.append(f"{w}: {', '.join(gone[:5])}{' ...' if len(gone)>5 else ''}: pieces of this part that nobody compares, side leaves them out (side is for one of two mirrored copies; else side_why: piece: reason)")
  off=m.get('without') or {};T,N=T0,N0
  if (q.get('own_photo') or {}).get('alone') is True:off={**{k:'the photo shows this part alone' for k in names if not fits(k,q['pieces']) and not any(fits(k,z) for z in hang)},**off}
  # # what had been taken off when the photo was made does not stand in the way here either
  if off:s_=np.array([not (fits(k,list(off)) and k not in own) for k in N0]);T,N=T0[s_],N0[s_]
  v_=seen_from(poses,q) # the photo's own direction, when pose_check could work it out
  if v_ and not any(not fits(k,q['pieces']) for z in hang for k in names if fits(k,z)):s_=np.isin(N,own);T,N=T[s_],N[s_] # a loose part on an even background
  view=dict(front=v_['front'],up=v_['up']) if v_ else dict(front=m['front'],turn=m.get('turn',0))
  def spot(on,of,view_): # where the middle of a piece lies in the box of another one: from the left, from the top
   def its(z): # of two mirrored copies only the one this photo shows, unless the piece is named that it leaves out
    g=[k for k in names if fits(k,z)];h=[k for k in g if fits(k,m['side'])] if m.get('side') else g;return h or g
   on,of=its(on),its(of);V=Front(T,N,np.isin(N,on+of),res=420,**view_);a,b=V.mask(on),V.mask(of)
   if not a.any() or not b.any():return None
   a,b=hull(V,a),hull(V,a|b) if set(on)<=set(of) else hull(V,b);z=((a.min(0)+a.max(0))/2-b.min(0))/np.maximum(np.ptp(b,axis=0),1e-9);return np.array([z[0],1-z[1]])
  if v_ and m.get('place'): # the outline of a round part fits many directions: where its marks sit tells which one the photo has
   far=lambda z:sum(float('inf') if v is None else float(np.nanmax(np.abs(v-np.array(l['at'],float)))) for l in m['place'] if len(l.get('front',[]))!=3 for v in[spot(l['on'],l['in'],z)]);view=min(view,dict(front=m['front'],turn=m.get('turn',0)),key=far)
  n+=1;F=Front(T,N,np.isin(N,own),**view);side=lambda z:F.mask(z)&(F.mask(m['side']) if m.get('side') else True)
  for l in m.get('level',[]):
   E=Front(T,N,np.isin(N,own),front=l['front']) if len(l.get('front',[]))==3 else F # one seam may be read off another photo or a square view of the drawing
   E=closer(E,T,N,own,l,m,view)
   a,b=[E.mask(z)&(E.mask(m['side']) if m.get('side') and any(fits(k,z) and fits(k,m['side']) for k in names) else True) for z in(l['a'],l['b'])];v=E.level(a,b) if a.any() and b.any() else None;t=l.get('tol',.8)
   if v is None:out.append(f"{w}: {l['a']} and {l['b']} do not meet in view, the photo shows them side by side")
   elif abs(v-l['mm'])>t:
    say=lambda x:'level' if abs(x)<.25 else f"{abs(x):.1f} mm {'proud' if x>0 else 'sunk'}";out.append(f"{w}: {l['a']} is {say(v)} against {l['b']}, the photo shows {say(l['mm'])} ({l.get('seen','')})")
  for l in m.get('gap',[]):
   a,b=side(l['a']),side(l['b']);v=F.gap(a,b) if a.any() and b.any() else None
   if v is None or abs(v-l['mm'])>l.get('tol',max(.8,.4*l['mm'])):out.append(f"{w}: gap between {l['a']} and {l['b']} is {'missing' if v is None else f'{v:.1f} mm'}, the photo shows {l['mm']:g} mm")
  for l in m.get('size',[]):
   V=F
   if 'of' in l: # the part it is compared with may reach far beyond this one: look at both whole
    big=[k for k in names if fits(k,l['of']) and (not m.get('side') or fits(k,m['side']))]
    if set(big)-set(own):V=Front(T,N,np.isin(N,own+big),res=420,**view)
   side_=lambda z:V.mask(z)&(V.mask(m['side']) if m.get('side') else True);a=side_(l['on'])
   if not a.any():out.append(f"{w}: {l['on']} cannot be seen from the side the photo looks at");continue
   e=np.ptp(hull(V,a),axis=0)+V.h
   if 'mm' in l:
    r=np.asarray(l['mm'],float);t=l.get('tol',.08)
    if (np.abs(e-r)>np.maximum(t*r,1.)).any():out.append(f"{w}: {l['on']} is {e[0]:.0f} x {e[1]:.0f} mm, the real one {r[0]:g} x {r[1]:g} mm")
   if 'of' in l:
    b=side_(l['of']);d=np.ptp(hull(V,b),axis=0)+V.h if b.any() else e*0+1e-9
    for i,z in enumerate(('wide','high')):
     if z in l and abs(e[i]/d[i]-l[z])>l.get('tol',.12)*l[z]+.01:out.append(f"{w}: {l['on']} is {e[i]/d[i]:.2f} of the {'width' if i<1 else 'height'} of {', '.join(lst(l['of']))}, on the photo {l[z]:g}")
  for l in m.get('place',[]):
   v=spot(l['on'],l['in'],dict(front=l['front'],turn=l.get('turn',0)) if len(l.get('front',[]))==3 else view)
   if v is None:out.append(f"{w}: {l['on']} cannot be seen in {l['in']} from the side the photo looks at")
   elif (np.abs(v-np.array(l['at'],float))>l.get('tol',.05)).any():out.append(f"{w}: the middle of {l['on']} lies at {v[0]:.2f} from the left and {v[1]:.2f} from the top of {', '.join(lst(l['in']))}, on the photo at {l['at'][0]} and {l['at'][1]}")
  told=[z for l in m.get('place',[]) for z in lst(l['on'])]
  for l in m.get('size',[]):
   if 'of' not in l or any(fits(k,l['of']) for k in names if fits(k,l['on'])) or all(fits(k,told) for k in names if fits(k,l['on'])):continue
   v=spot(l['on'],l['of'],view)
   if v is not None and np.abs(v-.5).max()>.1:out.append(f"{w}: {l['on']} stands off the middle of {', '.join(lst(l['of']))} ({v[0]:.2f} from the left, {v[1]:.2f} from the top): read its place off the photo too (place: on, in, at)")
  for l in m['buttons'] if isinstance(m.get('buttons'),list) else ():
   on=[k for k in own if fits(k,l['on'])]
   if not on:out.append(f"{w}: button {l['on']} is not on the model")
   for k in on:
    r=slot(T,N,k,l['in'],l.get('front',m['front']),float(l['mm']))
    if r is None:out.append(f"{w}: {k} is not seen in {l['in']} from the front");continue
    a,b,c=r;d=l.get('deep',1.)
    if c<.85:out.append(f"{w}: {k} has no open slot over {100*(1-c):.0f}% of its edge; a button never grows out of a closed panel")
    elif b<d:out.append(f"{w}: the slot round {k} is only {b:.1f} mm deep, one sees at least {d:g} mm into it")
    elif abs(a-l['mm'])>l.get('tol',max(.4,.5*l['mm'])):out.append(f"{w}: the slot round {k} is {a:.1f} mm wide, on the photo {l['mm']:g} mm")
  line=None
  for l in m.get('outline',[]):
   from scipy import ndimage as nd
   a=nd.binary_fill_holes(nd.binary_closing(np.pad(side(l['on']),8),iterations=max(1,int(1.6/F.h/2))))[8:-8,8:-8]
   if not a.any():out.append(f"{w}: nothing of {', '.join(lst(l['on']))} to be seen");continue
   j,sq,Q=overlay(l['px'],a,bool(l.get('mirror')));line=Q if line is None else line
   if j<l.get('same',.93):out.append(f"{w}: only {100*j:.0f}% of its outline is that of the photo")
   elif sq>l.get('squeeze',1.15):out.append(f"{w}: its outline fits the photo only when pulled {100*(sq-1):.0f}% longer one way")
  if small(q):
   for a,b in F.meets(own)[0]:
    if any(all(fits(k,list(off)) for k in own if kind(k)==c) and any(kind(k)==c for k in own) for c in(a,b)):continue # taken off when the photo was made: its place is told by the list of fasteners or by another photo
    if group(a)!=group(b) and tuple(sorted((a,b))) not in ask:
     ask.add(tuple(sorted((a,b))));v=F.level(*[np.isin(F.K,[k for k in names if kind(k)==c]) for c in(a,b)])
     if v is not None and abs(v)<25:out.append(f"{w}: {a} and {b} meet in view, but nobody read off the photo how they stand to each other (the model has {v:+.1f} mm)")
  if folder is not None:
   f=re.sub(r'\W+','_',w);both=picture(F,q,m,Path(folder)/f'proof/match/{f}.png',line)
   if looked is not None:
    h=key(T,N,own);g=looked.get(w) or {}
    if g.get('key')!=h:out.append(f'{w}: look at proof/match/{f}.png beside the photo and write down what you compared (match.json, key {h})')
    elif len([x for x in g.get('same',[]) if len(str(x))>7])<3 or any(len(str(x.get('why','')))<15 for x in g.get('differs',[])):out.append(f'{w}: match.json needs three things compared, and a reason for every difference left')
 return out,n
def run(d,planning=False,shape=None):
 d=Path(d).resolve();J=load(d)
 if not J:return ['no drawings.json: measure the parts off their photos first'],0
 out,n=plan(J,d)
 out=own_photos(J,d)+good_photo(J,d)+shown(J,d)+by_hand(J)+out
 if planning:return out,n
 if shape:z=np.load(shape,allow_pickle=True);G=(z['T'].astype(float)*1000,np.array([kindname(k) for k in z['N'].astype(str)],dtype=object))
 else:
  from assembly_check import named,true_names,copies
  G=named(d);c=copies(d);own=[z for q in J.get('parts',[]) if isinstance(q.get('match'),dict) and 'front' in q['match'] for z in lst(q.get('pieces',[]))];c=[k for k in c if any(z.startswith(k) for z in own)]
  if c:out.append(f"{', '.join(c)}: several copies share one place on the sheet, and art/names0.npz that tells them apart is missing: build the shape again")
  elif G and (d/'art/names0.npz').is_file() and true_names(d,G[0],G[1]) is None:out.append('art/names0.npz belongs to another shape: build the shape again')
 if not G:return out+['no finished model to measure: export it, or give --shape'],n
 f=d/'match.json';L=json.loads(f.read_text(encoding='utf8')) if f.is_file() else {};o,k=measure(J,G[0],G[1],d,None if shape else L);return out+o,k
kindname=lambda k:k.split('/')[0]
def test():
 def box(x0,x1,y0,y1,z0,z1):
  v=np.array([[x,y,z] for x in(x0,x1) for y in(y0,y1) for z in(z0,z1)],float);return v[np.array([(0,1,3),(0,3,2),(4,6,7),(4,7,5),(0,4,5),(0,5,1),(2,3,7),(2,7,6),(0,2,6),(0,6,4),(1,5,7),(1,7,3)])]
 def model(**P):return np.concatenate(list(P.values())),np.concatenate([np.full(len(v),k,dtype=object) for k,v in P.items()])
 def handle(up=0.,gap=1.5,long=100.,extra=None):
  P=dict(frameL=np.concatenate([box(0,long,30,45,0,12),box(0,30,0,30,0,12),box(long-10,long,0,30,0,12)]),gripL=box(30+gap,long-10-gap,0,30-gap,2,12+up),skin=box(-60,long+60,-60,100,-3,0));P.update(extra or {});return model(**P)
 o=[[0,0],[500,0],[500,225],[0,225]];m=dict(photo='https://x/y.jpg',front=[0,0,1],level=[dict(a='grip*',b='frame*',mm=0,seen='one smooth face'),dict(a='frame*',b='skin',mm=12,tol=1.5,seen='stands out a finger')],gap=[dict(a='grip*',b='frame*',mm=1.5)],size=[{'on':'grip*','of':['frame*','grip*'],'wide':.57}],outline=[dict(on=['frame*','grip*'],px=o)])
 J=lambda **k:dict(parts=[dict(part='door handle',pieces=['frame*','grip*'],features=[1],match={**m,**k})]);bad=lambda J_,M:measure(J_,*M)[0]
 assert not plan(J())[0] and not bad(J(),handle()),bad(J(),handle())
 W=dict(proud=(J(),handle(up=5.)),sunk=(J(),handle(up=-4.)),wide_gap=(J(),handle(gap=5.)),longer=(J(),handle(long=140.)),forgotten=(J(level=m['level'][:1]),handle()),unasked=(J(),handle(extra=dict(keyringL=box(5,20,10,25,12,15)))))
 W['unasked'][0]['parts'][0]['pieces'].append('keyring*')
 for k,v in W.items():assert bad(*v),k
 hook=lambda f:[[250+f*(x-250),y] for x,y in ((0,0),(500,0),(500,60),(120,60),(120,225),(0,225))];bent=lambda:model(frameL=np.concatenate([box(0,100,33,45,0,12),box(0,24,0,33,0,12)]));mir=lambda f,**k:dict(parts=[dict(part='hook',pieces=['frame*'],match=dict(photo='https://x/y.jpg',front=[0,0,1],outline=[dict(on=['frame*'],px=hook(f),**k)]))])
 assert not bad(mir(1),bent()),bad(mir(1),bent());assert bad(mir(-1),bent()),'a mirrored part passed';assert not bad(mir(-1,mirror='left and right copy are mirrored twins, the photo shows the other'),bent());assert plan(mir(1,mirror='yes'))[0]
 lean=[[x+.10*y,y+.08*x] for x,y in o];assert not bad(J(outline=[dict(on=['frame*','grip*'],px=lean)]),handle())
 for k,p in dict(nothing=dict(parts=[dict(part='door handle',pieces=['a*'])]),no_level=J(level=[]),no_outline=J(outline=[],size=[]),no_front=J(front=[]),itself=J(size=[dict(on=['grip*'],of='grip*',wide=1.,high=1.)]),hidden=J(hidden='nobody sees it at all, honestly'),why=J(level=[dict(a='grip*',b='frame*',mm=0)])).items():assert plan(p)[0],k
 assert measure(J(),*handle(),None,{})[0]==[]
 far_=lambda up:model(bar=box(-450,450,-6,6,0,8),stop=box(400,420,-8,8,0,8+up),post=box(420,440,-6,6,0,8.01)) # a small step at the end of a part 900 mm long
 for up,good in((2.2,True),(5.4,False),(0.,False)):
  T_,N_=far_(up);F_=Front(T_,N_,np.ones(len(N_),bool),[0,0,1]);l_=dict(a='stop',b='post',mm=2.2);E_=closer(F_,T_,N_,list(np.unique(N_)),l_,dict(front=[0,0,1]),dict(front=[0,0,1]));assert E_.h<.5<1<F_.h;v_=E_.level(E_.mask('stop'),E_.mask('post'));assert (abs(v_-2.2)<.3)==good,('small step on a long part',up,v_)
 T_,N_=model(foot=box(-1000,1000,-22,22,0,7),rail=box(-1000,1000,-15,15,0,8),foil=box(300,388,-12,12,0,8.2));F_=Front(T_,N_,np.ones(len(N_),bool),[0,0,1]);l_=dict(a='foil',b='rail',mm=0);E_=closer(F_,T_,N_,list(np.unique(N_)),l_,dict(front=[0,0,1]),dict(front=[0,0,1]));assert E_.h<1<5<F_.h and abs(E_.level(E_.mask('foil'),E_.mask('rail'))-.2)<.05,'foil on a long rail'
 def key_(kind,g=1.,deep=4.,panel=None):
  hole=lambda g:np.concatenate([box(-40,-10-g,-30,30,-1,0),box(10+g,40,-30,30,-1,0),box(-10-g,10+g,-30,-5-g,-1,0),box(-10-g,10+g,5+g,30,-1,0),box(-40,40,-30,30,-deep-1,-deep)])
  return model(plate=hole(g) if kind=='cut' else box(-40,40,-30,30,-1,0),key1=box(-10,10,-5,5,-deep,3))
 B=lambda **k:dict(parts=[dict(part='window switch',pieces=['key*','plate'],match=dict(photo='https://x/y.jpg',front=[0,0,1],level=[dict(a='key*',b='plate',mm=3,seen='stands a little proud of the plate')],size=[{'on':'key1','of':['plate'],'wide':.25},{'on':'key1','of':['plate'],'high':.167}],**k))])
 sl=[dict(on='key*',mm=1.,deep=3.,**{'in':'plate'})];assert not plan(B(buttons=sl))[0],plan(B(buttons=sl))[0];assert not bad(B(buttons=sl),key_('cut')),bad(B(buttons=sl),key_('cut'))
 tilt=[dict(sl[0],front=[.45,.3,1])];assert not bad(B(buttons=tilt),key_('cut')),bad(B(buttons=tilt),key_('cut'));assert bad(B(buttons=tilt),key_('closed'))
 for k,M_ in dict(closed=key_('closed'),wide=key_('cut',3.),shallow=key_('cut',1.,1.)).items():assert bad(B(buttons=sl),M_),'button '+k
 M_=key_('cut');sign=(np.concatenate([M_[0],box(-7,7,-3,3,3,3.1)]),np.concatenate([M_[1],np.full(12,'key1mark',dtype=object)]));own=B(buttons=[dict(sl[0],on='key1')]);own['parts'][0]['pieces']=['key1','plate'];assert not [q for q in bad(own,sign) if 'slot' in q],'a sign printed on the button is not its edge'
 assert plan(B())[0] and plan(B(buttons='no'))[0],'a button without a word about its slot'
 U=dict(alone=True,source='https://shop.com/part/123',shows='handle 123, front');sr=lambda w,k='handle 55-12':[dict(where=f'https://{h}/p/{w}',words=k,found=f'{w}: {h} shows only the whole door') for h in('a-parts.com','b-shop.com','c-repair.org')];o=lambda *P:own_photos(dict(parts=[dict(part=f'p{i}',pieces=['a'],own_photo=x) if x else dict(part=f'p{i}',pieces=['a']) for i,x in enumerate(P)]));C=dict(U,alone=False,crop_of='car.jpg',box=[0,0,50,50],searched=sr('one'),agreed=dict(asked='a crop for p0, p1, p2, p3 and p?',words='yes',when='2026-12-31'))
 assert not o(U,dict(U,shows='lock 456, front'),C,dict(C,box=[60,0,90,50],searched=sr('two')))
 assert not o(dict(U,crop_of='kit.jpg',box=[0,0,50,50],laid_out=True),dict(U,crop_of='kit.jpg',box=[60,0,90,50],laid_out=True));N_=lambda k:own_photos(dict(parts=[dict(part='p',number='55-12',pieces=['a'],own_photo=dict(C,searched=sr('x',k)))]));assert not N_('handle 55-12') and N_('handle')
 L=dict(none=(None,),search=(dict(U,source='https://www.google.com/search?q=handle'),),shared=(U,U),same_crop=(C,dict(C,box=[2,1,52,50])),lazy_crop=(dict(C,searched=[]),),only_words=(dict(C,searched=[],looked=['whole gun from the left','whole gun from above','parts shop']),),one_site=(dict(C,searched=sr('one')[:1]*3),),copied=(C,dict(C,box=[60,0,90,50])),not_alone=(dict(U,crop_of='gun.jpg',box=[0,0,50,50]),dict(U,crop_of='gun.jpg',box=[60,0,90,50])),not_said=({k:v for k,v in U.items() if k!='alone'},),not_asked=({k:v for k,v in C.items() if k!='agreed'},),other_part=(dict(C,agreed=dict(C['agreed'],asked='a crop for the wheel?')),),no_words=(dict(C,agreed=dict(C['agreed'],words=' ')),),no_day=(dict(C,agreed=dict(C['agreed'],when='lately')),),no_box=(dict(C,box=[]),),unsaid=(dict(U,shows='x'),),lost=(dict(U,file='nowhere.png'),))
 for k,v in L.items():assert o(*v),k
 strip=dict(parts=[dict(part='moulding strip',pieces=['mould'],match=dict(photo='https://x/y.jpg',front=[0,0,1],size=[dict(on='mould',of=['door'],wide=.5,high=.05)],place=[{'on':'mould','in':'door','at':[.26,.5]}]))]);on_=model(door=box(-500,500,-400,400,-5,0),mould=box(-490,10,-20,20,0,8));assert not bad(strip,on_),bad(strip,on_);assert bad(strip,model(door=box(-500,500,-400,400,-5,0),mould=box(-490,300,-20,20,0,8)))
 H_=lambda at=None:dict(parts=[dict(part='ring',pieces=['ring','hole'],match=dict(photo='https://x/y.jpg',front=[0,0,1],size=[dict(on='hole',of=['ring'],wide=.1,high=.1)],**({'place':[{'on':'hole','in':['ring'],'at':at}]} if at else {})))]);rg=lambda x,y:model(ring=box(-50,50,-50,50,-5,0),hole=box(x-5,x+5,y-5,y+5,0,.1))
 assert not bad(H_([.8,.3]),rg(30,20)),bad(H_([.8,.3]),rg(30,20));assert bad(H_([.8,.3]),rg(-30,20)) and bad(H_([.8,.3]),rg(30,-20)),'a mirrored hole';assert bad(H_(),rg(30,20)) and not bad(H_(),rg(0,3)),'off the middle, and nobody read where';assert not bad(H_([.8,None]),rg(30,20)) and bad(H_([.8,None]),rg(-30,20)) and plan(H_([.8,None]))[0]
 import tempfile
 with tempfile.TemporaryDirectory() as t_: # an outline that fitted from a wrong side does not mislead, and does not excuse a mark in the wrong place either
  (Path(t_)/'proof').mkdir();(Path(t_)/'proof/pose.json').write_text(json.dumps({'ring':{'views':{'y':dict(iou=.99,front=[.5,.5,.7],up=[-.6,-.1,.5])}}}),encoding='utf8');g_=lambda M:[l for l in measure(H_([.8,.3]),*M,t_)[0] if 'the middle of' in l]
  assert not g_(rg(30,20)) and g_(rg(-30,20)),g_(rg(30,20))
 assert plan(H_([.8]))[0] and not plan(H_([.8,.3]))[0]
 lid=handle(extra=dict(lid=box(-60,200,-60,100,60,63)));off=J(without=dict(lid='the photo was made with the lid lifted off'));assert bad(J(),lid) and not bad(off,lid) and not plan(off)[0] and plan(J(without=dict(lid='off')))[0],'a piece the photo was made without'
 import tempfile,cv2 as cv
 with tempfile.TemporaryDirectory() as t:
  r=np.random.default_rng(2);big=np.full((400,400,3),235,'uint8')
  for _ in range(90):x,y=r.integers(20,370,2);cv.rectangle(big,(int(x),int(y)),(int(x+r.integers(4,30)),int(y+r.integers(4,30))),[int(v) for v in r.integers(0,200,3)],int(r.integers(1,3)))
  thumb=cv.resize(cv.resize(big,(110,110),interpolation=cv.INTER_AREA),(700,700),interpolation=cv.INTER_CUBIC);pics=dict(sharp=big,thumb=thumb,dark=np.uint8(big*.13));K=lambda n,**k:good_photo(dict(parts=[{**dict(part='bracket',pieces=['a'],own_photo=dict(file=n+'.png')),**k}]),t)
  for n,i in pics.items():cv.imwrite(f'{t}/{n}.png',i)
  assert not K('sharp'),K('sharp');assert not K('thumb',match=dict(pose_photos=['sharp.png'])),'a second sharp picture';assert K('thumb',match=dict(pose_photos=['thumb.png'])),'a second thumbnail';assert K('thumb'),'an enlarged thumbnail';assert K('dark'),'a dark picture';assert K('thumb',only_photo=dict(why='nothing',looked=['one shop'])),'a lazy excuse';assert not K('thumb',only_photo=dict(why='discontinued before the web, no shop pictures it'),own_photo=dict(file='thumb.png',searched=sr('t')));assert K('thumb',only_photo=dict(why='discontinued before the web, no shop pictures it',looked=['shop one 123','shop two 123','forum teardown page'])),'an excuse without pages'
  part=np.full((400,500,3),250,'uint8');cv.ellipse(part,(250,200),(170,120),0,0,360,(90,95,100),-1);cv.circle(part,(250,200),60,(40,42,44),-1);mark=part.copy();cv.putText(mark,'bolt here',(120,120),0,1.4,(0,0,255),3);cv.arrowedLine(mark,(140,140),(240,190),(0,0,255),3);red=part.copy();cv.circle(red,(250,200),90,(20,20,240),-1);bars=cv.copyMakeBorder(part,0,0,9,9,cv.BORDER_CONSTANT,value=(0,0,0))
  for n,i in dict(whole=part,cut=part[:,200:],mark=mark,red=red,bars=bars).items():cv.imwrite(f'{t}/{n}.png',i)
  fine=dict(share=.95,covered='nothing',marks='none');V=lambda n,s=fine,**k:shown(dict(parts=[dict(part='bracket',pieces=['a'],own_photo=dict(file=n+'.png',searched=sr('v') if 'only_photo' in k else [],**({'shown':s} if s else {})),**k)]),t);why=dict(only_photo=dict(why='out of production, no shop shows it from this side'))
  for n in('whole','red','bars'):assert not V(n),(n,V(n))
  assert V('whole',None) and V('cut') and V('mark') and V('whole',dict(fine,share=.5,covered='the fan and two hoses')),'a photo that hides the part'
  import cv2 as cv_
  B_=np.full((300,400,3),255,'u1');cv_.rectangle(B_,(60,80),(330,220),(40,40,40),-1);cv_.imwrite(str(Path(t)/'boxed.png'),B_);W_=lambda b,**k:[x for x in shown(dict(parts=[dict(part='mount',pieces=['a'],own_photo=dict(crop_of='boxed.png',box=b,source='https://a.b/c',shows='mount',alone=True,shown=dict(share=1.,covered='nothing',marks='none',**k)))]),t) if 'side of the box' in x]
  assert not W_([40,60,350,240]) and W_([40,60,250,240]) and W_([40,150,350,240]) and not W_([40,60,250,240],edge='the picture itself ends there'),'a box that cuts the part in half'
  assert not V('cut',dict(fine,edge='only the pipe beside it is cut')) and not V('whole',dict(fine,share=.5,covered='the fan'),**why)
  assert V('whole',made='cast') and not V('whole',made='cast',sides=[dict(file='b.png',shows='from the rear'),dict(file='c.png',shows='from below')]),'a casting from one side only'
 H=lambda *P:by_hand(dict(parts=[dict(dict(part=f'p{i}',pieces=['a']),**x) for i,x in enumerate(P)]));cr=lambda w,**k:dict(own_photo=dict(alone=False,shows=w+' seen from the left',shown=dict(beside=w+' stands between two ribs')),**k)
 assert not H(cr('one'),cr('two')),H(cr('one'),cr('two'))
 for z in((dict(own_photo=dict(alone=False,shows='from the left')),),(cr('one'),cr('one')),(cr('one',match=dict(without={k:'has its own entry' for k in 'ab'})),),(cr('one',match=dict(without={k:'was not there on the day' for k in 'abcde'})),)):assert H(*z),z
 print('filled in by hand: 2 honest parts pass, 4 copied or missing answers fail')
 print('photo shows the part: 3 whole ones pass; covered, cut off, drawn on, unsaid and one-sided ones fail')
 print('photo quality: a sharp one passes, an enlarged thumbnail, a dark one and a lazy excuse fail')
 print(f'buttons: 1 true slot passes, also seen from a slant, closed, wide, shallow and unlisted ones fail');print(f'own photos: 7 good parts pass, {len(L)} bad lists fail');print(f'match: 2 true shapes pass, {len(W)} wrong shapes and 6 unmeasured plans fail')
if __name__=='__main__':
 sys.stdout.reconfigure(encoding='utf8');a=sys.argv[1:]
 if a==['--test']:test()
 elif not a:print(__doc__)
 else:
  shape=a[a.index('--shape')+1] if '--shape' in a else None;bad=0
  for q in [q for q in a if not q.startswith('--') and q!=shape]:b,n=run(q,'--plan' in a,shape);bad+=bool(b);print('\n'.join('MATCH '+x for x in b) or (f'ok   {n} parts have their own photo and are measured, ready to shape' if '--plan' in a else f'ok   {n} parts measure like their photos'))
  sys.exit(bad>0)
