"""python size_check.py MODEL_FOLDER [--shape F.npz]     python size_check.py --plan MODEL_FOLDER     python size_check.py --test
Real sizes come from paper first: blueprints, dimension sheets, workshop manuals, the maker's or a spare-part maker's catalogue under the part number. A photo gives the shape, never the first word on a size.
Every part of the real parts list in drawings.json says where its size comes from, one of
 "sizes": [{"on": "crankpulley", "span": "round", "mm": 179.0, "source": "https://...", "says": "Overall Outside Diameter: 179.00 mm", "tol": 0.02}]
 "no_size": {"number": "6W1T-11000-AA", "looked": [{"kind": "drawing", "where": "https://... or manual.pdf, page 12", "found": "exploded view, no figures"}, {"kind": "manual", ...}, {"kind": "catalogue", ...}],
             "measured": "what was measured on which photo", "against": [{"mm": 78, "px": 405, "source": "https://...", "says": "starter motor diameter 78 mm (3 inches)"}, a second one]}
A size off a photo is the very last way and is refused until a drawing, a manual AND a catalogue were opened: each entry names the page itself and what stood there, the catalogue one under the part's own number (or "number": "none: why").
Even then the photo is scaled by two published sizes that agree with each other (px = their length on that photo). One wrong figure, a carton size for instance, shows up there: 11.3 in and 78 mm on one starter gave two scales a quarter apart. "one_only": why, if only a single size of the whole thing was ever published.
A bare outer length, width, height or depth over 100 mm is often the shipping box even where the page does not say so: it needs "second": {"source", "says"}, another maker or sheet with the same figure.
span: x, y or z (the model's axes), round (outer diameter of a disc, whichever way it faces), flats (a hexagon or square across its flats: spanner size), long, middle or short (its three sides, whichever way it is turned). on may name several pieces: ["pan", "panflange"].
The whole, and what the old model already had, keep the size of the original: "source": "original model accordion_divider_A03", "says": "height 2412 mm". It never tells how a part is made.
Sizes that disagree between two catalogues: give the one for this part number and write the other in "other".
Fails when a part names no size and no proper search, when the source is a search page, when the figure is the size of the shipping box, when the source's words do not hold the figure, or when the model measures different (2 % or 1 mm unless tol says otherwise, 5 % at most)."""
import json,re,sys,fnmatch,tempfile
from pathlib import Path
import numpy as np
SPANS={'x','y','z','round','flats','long','middle','short'};BOX=re.compile(r'packag|shipping|\bbox\b|item dimensions|carton',re.I);FROM_PHOTO=re.compile(r'photo|picture|pixel',re.I)
many=lambda v:v if isinstance(v,list) else [v]
KINDS=('drawing','manual','catalogue');BARE=re.compile(r'(?:^|[;,:]\s*)(?:overall |maximum |max\.? )?(?:length|width|height|depth)\b',re.I);norm=lambda t:re.sub(r'[^a-z0-9]','',str(t).lower())
def page(w):
 "Is this the very page: a link deeper than a front page and not a search, or a document with its page?"
 w=str(w)
 if re.fullmatch(r'original model [\w .-]{4,}',w):return True # a remaster keeps the size of what it replaces
 if re.match(r'https?://',w):return 'search?' not in w and not re.search(r'[?&](q|query|search)=',w) and len(re.sub(r'https?://[^/]+/?','',w))>2
 return bool(re.search(r'\.(pdf|txt|html?)\b.*\bpages? ?\d',w,re.I))
def off_photo(w,e):
 "Why a size read off a photo is refused."
 L=e.get('looked') or [];out=[]
 if not all(isinstance(x,dict) for x in L):return [f'{w}: looked needs kind, where and found for every search, not a sentence']
 for k in KINDS:
  if not any(x.get('kind')==k for x in L):out.append(f'{w}: a size off a photo is refused, no {k} was opened first')
 for x in L:
  if not page(x.get('where','')):out.append(f"{w}: \"{x.get('where','')}\" is not the page itself (a link to the part's own page, or document and page number)")
  if len(str(x.get('found','')))<20:out.append(f"{w}: say what {x.get('where','that page')} showed")
 n=str(e.get('number',''))
 if len(n)<4 or n.startswith('none') and len(n)<20:out.append(f"{w}: give the part's own number, sizes are looked up under it (or \"none: why\")")
 elif not n.startswith('none') and not any(x.get('kind')=='catalogue' and norm(n) in norm(str(x.get('where'))+str(x.get('found'))) for x in L):out.append(f'{w}: no catalogue page was opened under its number {n}')
 if len(str(e.get('measured','')))<25:out.append(f'{w}: say which photo was measured and what on it')
 A=e.get('against') or [];r=[]
 for a in A:
  t=str(a.get('says',''))
  if not page(a.get('source','')) or not isinstance(a.get('mm'),(int,float)) or not a.get('px') or not said(a['mm'],t) or BOX.search(t) or FROM_PHOTO.search(t):out.append(f"{w}: the scale \"{t}\" needs mm, px, its page, and words that hold the figure");continue
  r.append(a['mm']/a['px'])
 if len(A)<2 and not (len(A)==1 and len(str(e.get('one_only','')))>=25):out.append(f'{w}: scale the photo by two published sizes, one alone may be the shipping box')
 if len(r)>1 and max(r)/min(r)>1.06:out.append(f'{w}: its published sizes give scales {100*(max(r)/min(r)-1):.0f} % apart on that photo, so one of them is wrong (a carton size?). Nothing may be measured until that is cleared up')
 return out
def said(mm,words):
 "Does the quoted line really hold this figure, in millimetres or inches?"
 n=[]
 for a in re.findall(r'\d+-\d+/\d+|\d+/\d+|\d*\.\d+|\d+',words.replace(',','.')):
  w,_,f=a.rpartition('-');n.append((float(w) if w else 0)+float(f.split('/')[0])/float(f.split('/')[1]) if '/' in f else float(a))
 return any(abs(v*k-mm)<=max(.35,mm*.006) for v in n for k in(1,25.4,10))
def plan(J):
 out=[];n=0
 for q in (J or {}).get('parts',[]):
  if not q.get('pieces'):continue
  w=q.get('part','?');S=q.get('sizes') or []
  if not S:
   e=q.get('no_size')
   if e:out+=off_photo(w,e)
   else:out.append(f'{w}: no published size. Look it up under its part number: drawing, manual, catalogue, in this order, and write it in sizes')
   continue
  for s in S:
   k=f"{w}, {s.get('on','?')}";n+=1
   if not s.get('on') or s.get('span') not in SPANS or not isinstance(s.get('mm'),(int,float)) or s['mm']<=0:out.append(f'{k}: needs on, span ({", ".join(sorted(SPANS))}) and mm');continue
   src=str(s.get('source',''));t=str(s.get('says',''))
   if not page(src):out.append(f'{k}: name the very page or sheet the size is printed on')
   if FROM_PHOTO.search(t):out.append(f'{k}: a size read off a photo is not a published size, that belongs in no_size')
   if BOX.search(t):out.append(f'{k}: "{t}" is the size of the shipping box, not of the part')
   if not said(s['mm'],t):out.append(f"{k}: the quoted words \"{t}\" do not hold {s['mm']} mm")
   if s['mm']>100 and BARE.search(t) and not re.search('diam',t,re.I):
    z=s.get('second') or {}
    if not page(z.get('source','')) or z.get('source')==src or not said(s['mm'],str(z.get('says',''))):out.append(f'{k}: "{t}" may be the size of the carton, name a second page with the same figure (second: source, says)')
   if s.get('tol',.02)>.05:out.append(f'{k}: tol above 5 % is no size any more')
 return out,n
def spans(P):
 "Sides of a cloud of corners: along the axes, the outer diameter of a disc, and the three sides however it is turned."
 e=np.ptp(P,0);r=dict(x=e[0],y=e[1],z=e[2]);c=(P.max(0)+P.min(0))/2;Q=P-c;w,v=np.linalg.eigh(np.cov(Q.T) if len(Q)>3 else np.eye(3));R=np.ptp(Q@v,0)
 if np.prod(R)>np.prod(e)*.98:R,v=e,np.eye(3)
 o=np.sort(R)[::-1];r.update(long=o[0],middle=o[1],short=o[2])
 best=None
 for i in range(3): # the axis round which it is most evenly round
  B=Q@np.delete(v,i,1);B=B-(B.max(0)+B.min(0))/2;a=np.linspace(0,np.pi,60,endpoint=False);W=np.array([np.ptp(B@[np.cos(t),np.sin(t)]) for t in a]);u=W.std()/W.mean()
  if best is None or u<best[0]:best=(u,W.max(),W.min())
 r['round'],r['flats']=best[1:];return r
def judge(J,T,N):
 out,n=plan(J);N=np.array([str(x) for x in N])
 for q in (J or {}).get('parts',[]):
  for s in q.get('sizes') or []:
   if s.get('span') not in SPANS or not isinstance(s.get('mm'),(int,float)):continue
   hit=np.array([any(fnmatch.fnmatchcase(x,w) for w in many(s['on'])) for x in N])
   if not hit.any():out.append(f"{q['part']}: the model has no piece {s['on']}");continue
   v=float(spans(np.unique(T[hit].reshape(-1,3).round(3),axis=0))[s['span']]);far=abs(v-s['mm'])
   if far>max(1. if s['mm']>=20 else .5,s['mm']*s.get('tol',.02)):out.append(f"{q['part']}: {s['on']} measures {v:.1f} mm ({s['span']}), the published size is {s['mm']:g} mm")
 return out,n
def shape_of(d,shape=None):
 if shape:z=np.load(shape,allow_pickle=True);return z['T']*1000,z['N']
 from assembly_check import named
 G=named(Path(d).resolve());return (G[0],np.array([str(n).split('/')[0] for n in G[1]])) if G else (None,None)
def run(d,planning=False,shape=None):
 d=Path(d);from drawings_check import load,first
 J=load(d)
 if planning and first(J):return first(J),0
 if not J or not J.get('parts'):return ['no parts list (drawings.json, or drawings in plan.json): it comes with its published sizes before any shape'],0
 if planning:return plan(J)
 T,N=shape_of(d,shape)
 if T is None:b,n=plan(J);return b+['no shape to measure: give --shape F.npz'],n
 return judge(J,T,N)
def test():
 t=np.linspace(0,2*np.pi,49);disc=lambda r,h,R=np.eye(3):np.array([[[0,0,0],[r*np.cos(a),r*np.sin(a),0],[r*np.cos(b),r*np.sin(b),h]] for a,b in zip(t,t[1:])])@R.T
 c,s_=np.cos(.6),np.sin(.6);tilt=np.array([[1,0,0],[0,c,-s_],[0,s_,c]]);g=dict(on='wheel',span='round',mm=179.,source='https://catalogue/594311',says='Overall Outside Diameter: 7.048 IN; 179.00 mm')
 J=lambda *S,**k:dict(parts=[dict(dict(part='damper',pieces=['wheel']),**(dict(sizes=list(S)) if S else {}),**k)]);M=lambda r,R=np.eye(3):(disc(r,40,R),np.array(['wheel']*48))
 look=[dict(kind='drawing',where='parts2003.pdf, page 9',found='exploded view, drawn without figures'),dict(kind='manual',where='https://m.org/1997/starter',found='only the brush length is given'),dict(kind='catalogue',where='https://shop.com/1W7Z-6312-AA.html',found='weight and fit, no size at all')]
 A1=dict(mm=179.,px=358,source='https://catalogue/594311',says='Outside Diameter: 179 mm');A2=dict(mm=78.,px=156,source='https://m.org/1997/starter',says='diameter 78 mm (3 inches)')
 N0=dict(number='1W7Z-6312-AA',looked=look,measured='bolt circle on photo damper.jpg, seen straight on',against=[A1,A2]);G=dict(g,on='wheel',mm=179.,says='Overall Length: 7.05 IN')
 good=[(J(dict(g,source='original model wheel_01')),M(89.5)),(J(dict(G,second=dict(source='https://other.com/p/5512',says='Length 179 mm'))),M(89.5)),(J(no_size=dict(N0,against=[A1],one_only='nothing else on this damper was ever printed')),M(50)),(J(g),M(89.5)),(J(g),M(89.5,tilt)),(J(dict(g,on='wh*',span='x',mm=177.8,says='Diameter; 7"; Width: 2-1/16"')),M(88.9)),(J(dict(g,mm=52.4,span='short',says='Width: 2-1/16"',tol=.05)),(disc(89.5,52.4),M(1)[1])),(J(no_size=N0),M(50))]
 for q,m in good:b,_=judge(q,*m);assert not b,b
 bad=dict(vague=J(dict(g,source='original model')),none=J(),small=J(g),search=J(dict(g,source='https://x.com/search?q=1')),box=J(dict(g,says='Item Dimensions 179 x 8 mm')),photo=J(dict(g,says='179 mm in the photo')),words=J(dict(g,says='Outside Diameter: 6 in')),carton=J(G),same=J(dict(G,second=dict(source=g['source'],says='Length 179 mm'))),lazy=J(no_size=dict(looked=['web'],measured='photo')),told=J(no_size=dict(N0,looked=['maker site, 1W7Z','parts catalogue one','workshop manual'])),nodraw=J(no_size=dict(N0,looked=look[1:])),nomanual=J(no_size=dict(N0,looked=look[::2])),front=J(no_size=dict(N0,looked=[dict(look[0],where='https://shop.com/')]+look[1:])),mute=J(no_size=dict(N0,looked=[dict(look[0],found='nothing')]+look[1:])),number=J(no_size=dict(N0,number='9X9Z-1-B')),clash=J(no_size=dict(N0,against=[A1,dict(A2,px=200)])),single=J(no_size=dict(N0,against=[A1])),loose=J(dict(g,tol=.2)),span=J(dict(g,span='about')),piece=J(dict(g,on='tyre')))
 for k,q in bad.items():assert judge(q,*M(82. if k=='small' else 89.5))[0],k
 assert not plan(J(g))[0] and plan(J())[0];print(f'sizes: {len(good)} good lists pass, {len(bad)} bad ones fail')
if __name__=='__main__':
 sys.stdout.reconfigure(encoding='utf8');a=sys.argv[1:]
 if a==['--test']:test()
 elif not a:print(__doc__)
 else:
  shape=a[a.index('--shape')+1] if '--shape' in a else None;bad=0
  for q in [q for q in a if not q.startswith('--') and q!=shape]:b,n=run(q,'--plan' in a,shape);bad+=bool(b);print('\n'.join('SIZE '+x for x in b) or f'ok   {n} published sizes, the model measures the same')
  sys.exit(bad>0)
