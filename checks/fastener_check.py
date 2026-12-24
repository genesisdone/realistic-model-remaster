"""python fastener_check.py MODEL_FOLDER   (python fastener_check.py --test)
Every screw, bolt, nut, stud, rivet and washer on the model is a real one: written down with its real type, head and size, a photo or a published source,
and shaped that way. The list stands in plan.json as "fasteners", or in fasteners.json for a model without a plan:
 {"id":"cover-bolt","pieces":["cbolt#"],"type":"bolt M6 x 25","head":"hex flange","drive":"hex 8 mm","finish":"zinc","size_mm":[8,8,6],"count":26,
  "where":"rim of the cover","photos":["cover-photo"],"known":"published","source":"https://..."}
pieces: their names in shape.py, # for numbers and sides. size_mm: first the width of the head as you see it, across the flats for a hexagon. washer_mm: a washer or flange that is a piece of its own.
known: "published" (a figure for this very part), "photo" (read off a photo, the usual), "standard" (the common size for that thread). Say which; never state a guess as published.
painted: why, instead of pieces, for a fastener too small to shape. fewer: why, when the model shows another number than count.
Something that only sounds like one goes into "not_fasteners" in fit.json: {"washer_tank":"a bottle"}.
Fails: a fastener that is not on the list, no source, wrong width, wrong number, a hexagon where the real head is round and the other way round.
It also says which ones the shared parts list has already (library/parts_list.py), so that nothing is made twice."""
import sys,json,re,os,tempfile
from pathlib import Path
C=Path(__file__).resolve().parent
LIB=next((p for p in(C.parent/'library',Path((C/'library_at.txt').read_text(encoding='utf8').strip()) if (C/'library_at.txt').is_file() else C/'-') if (p/'parts_list.py').is_file()),None)
if LIB:sys.path.insert(0,str(LIB));import parts_list as L
WORD=re.compile(r'(?:bolt|nut|screw|stud|rivet|washer)s?(?=$|[^a-z])|_hex$|_pt12$',re.I);END=re.compile(r'(_hex|_pt12)$')
OLD=C.parent/'examples';no_list_yet=lambda d:json.loads((d/'model.json').read_text(encoding='utf8')).get('fasteners')=='not listed yet' # only the examples that came before this check
def fits(pattern,name):return re.fullmatch(re.escape(pattern).replace(r'\#',r'[-\w]*?').replace('#',r'[-\w]*?').replace(r'\*','.*'),END.sub('',name)) is not None
def heads_of(d):
 "Measures the heads on the grey shape itself: piece name -> (corners, width across the flats). The build notes where each bolt sits and which way it points."
 g=d/'art/clay0.npz';s=d/'art/stamps.json'
 if not(g.is_file() and s.is_file()):return {}
 import numpy as np
 from scipy.sparse import coo_matrix
 from scipy.sparse.csgraph import connected_components
 z=np.load(g);v,n,i=z['v'],z['n'],z['i'];e=np.repeat(np.concatenate([[0],np.cumsum(n)[:-1]]),n);_,c=connected_components(coo_matrix((np.ones(len(i)),(i[e],i)),shape=(len(v),)*2),directed=False)
 o=np.argsort(c,kind='stable');cut=np.searchsorted(c[o],np.arange(c.max()+2));mid=np.stack([np.bincount(c,v[:,k])/np.bincount(c) for k in range(3)],1);out={}
 for q in json.loads(s.read_text(encoding='utf8')):
  a=np.array(q['z'],float);a/=np.linalg.norm(a);p=np.array(q['o'],float);x=np.array(q['x'],float);y=np.cross(a,x);t=(mid-p)@a;off=np.linalg.norm(mid-p-t[:,None]*a,axis=1);best=None
  for k in np.where((off<.35*q['r'])&(np.abs(t)<4*q['r']+20))[0]: # the last point of a ring stands twice, which pulls its middle a little to one side
   w=v[o[cut[k]:cut[k+1]]]-p;h=np.unique(np.round(np.stack([w@x,w@y],1),2),axis=0);r=np.linalg.norm(h,axis=1);R=r.max()
   if len(h) in(6,12,24) and .5*q['r']<R<2*q['r'] and np.ptp(w@a)>.8 and (w@a).max()>.6: # a head that ends where this one begins belongs to the nut below it
    u=h[r>.985*R];corners=len(u);g_=np.sort(np.degrees(np.arctan2(u[:,1],u[:,0])));step=np.diff(np.concatenate([g_,g_[:1]+360]))
    if corners in(6,12) and np.ptp(step)<4 and not(corners==12 and len(h)==12):best=max(best or (0,0),(corners,round(float(2*R*np.cos(np.pi/6)),2)),key=lambda q:q[1])
  if best:out[q['name']]=best
 return out
def run(d):
 d=Path(d).resolve();bad=[];note=[];fit=json.loads((d/'fit.json').read_text(encoding='utf8')) if (d/'fit.json').is_file() else {};no=fit.get('not_fasteners',{});w=d/'art/widths.json'
 T=L.table(d);W=json.loads(w.read_text()).get('0',{}) if w.is_file() else None
 if W is None:return ['No sizes to compare with (art/widths.json). Build the shape again first.'],note
 names={n for n in W if WORD.search(n) and not any(fits(k,n) for k in no)}
 for k,v in no.items():
  if len(str(v))<6:bad.append(f'not_fasteners {k}: say what it is instead')
 if T is None and OLD in d.parents and no_list_yet(d):return bad,['NOT COMPARED: this example is older than the fastener list, its '+str(len(names))+' fasteners still have to be matched to real ones']
 if T is None:
  if names:bad.append(f'No list of fasteners, and the model has {len(names)}: '+', '.join(sorted(names)[:12])+'. Run this file without a folder to see how to write one.')
  return bad,note
 told=set();real=heads_of(d)
 for q in T:
  i=q.get('id') or '?';miss=[k for k in('type','head','drive','finish','size_mm','count','where') if q.get(k) in(None,'',[])]
  if miss:bad.append(f'{i}: no '+', '.join(miss));continue
  k=q.get('known','photo')
  if k not in L.KNOWN:bad.append(f'{i}: known must be one of '+', '.join(L.KNOWN))
  if not q.get('photos'):bad.append(f'{i}: no photo of the real one')
  if k!='photo' and not q.get('source'):bad.append(f'{i}: the size is called {k}, so name the page it stands on')
  P=q.get('pieces') or [];hit={n for n in W if any(fits(p,n) for p in P)};told|=hit
  if q.get('painted'):continue
  if not P:bad.append(f'{i}: which pieces are it? Give "pieces", or "painted" with the reason');continue
  if not hit:bad.append(f'{i}: the model has no piece called '+' or '.join(P));continue
  heads={n for n in hit if END.search(n)};six={n for n in heads if n.endswith('_hex')};dozen=heads-six;n_=len({END.sub('',n) for n in hit});h=L.head(q);a=L.across(q)
  if n_!=q['count'] and not q.get('fewer'):bad.append(f"{i}: the real one has {q['count']}, the model {n_}")
  if h=='12-point' and len(dozen)<n_:bad.append(f'{i}: the real head has twelve points, {n_-len(dozen)} on the model do not')
  if h!='12-point' and dozen:bad.append(f'{i}: twelve points on the model, but the real head is "{q["head"]}"')
  if 'hex' in h and len(six)<n_ and 'socket' not in h:bad.append(f'{i}: the real head is a hexagon, {n_-len(six)} on the model are not')
  if 'hex' not in h and six:bad.append(f'{i}: a hexagon on the model, but the real head is "{q["head"]}"')
  near=max(.3,.03*a);off=[]
  for n in sorted(heads or hit):
   m=real.get(END.sub('',n)) if heads else None
   if m:
    if abs(m[1]-a)>near:off.append(f'{n} {m[1]:g}')
    if (m[0]==12)!=(h=='12-point'):bad.append(f'{i}: {n} has {m[0]} points')
   elif heads and not a-near<=W[n]<=a*1.155+near:off.append(f'{n} about {W[n]:g}') # turned any way, a hexagon measures between its flats and its corners
   elif not heads and abs(W[n]-a)>max(.3,.06*a):off.append(f'{n} {W[n]:g}')
  if off:bad.append(f'{i}: the real head is {a:g} mm wide, on the model '+', '.join(off[:5]))
  rest=hit-heads if heads else set();f=q.get('washer_mm');off=[f'{n} {W[n]:g}' for n in sorted(rest) if f and abs(W[n]-f)>max(.5,.08*f)]
  if rest and not f:bad.append(f'{i}: its washer or flange is a piece of its own ({W[sorted(rest)[0]]:g} mm), give washer_mm')
  if off:bad.append(f'{i}: the real washer or flange is {f:g} mm wide, on the model '+', '.join(off[:5]))
  t=L.twin(q);m=json.loads((d/'model.json').read_text(encoding='utf8')).get('name') if (d/'model.json').is_file() else ''
  if t:
   o=[u for u in t['used'] if u['model'].split('/')[-1] not in(m,json.loads((d/'plan.json').read_text(encoding='utf8')).get('slug') if (d/'plan.json').is_file() else m)]
   if o:note.append(f"{i} exists already: {t['id']}, in "+', '.join(sorted({u['model'] for u in o})[:4]))
 left=names-told
 if left:bad.append(f'{len(left)} fasteners stand on no list: '+', '.join(sorted(left)[:14])+(' ...' if len(left)>14 else ''))
 return bad,note
def test():
 with tempfile.TemporaryDirectory() as t:
  d=Path(t);(d/'art').mkdir();q=dict(id='cover',pieces=['cbolt#'],type='bolt M8 x 20',head='hex flange',drive='hex 13 mm',finish='zinc',size_mm=[13,13,8],count=2,where='cover',photos=['a'],washer_mm=18)
  w={'cbolt0':18,'cbolt0_hex':13,'cbolt1':18,'cbolt1_hex':13,'cover':200}
  def go(q=q,w=w,fit={}):
   (d/'art/widths.json').write_text(json.dumps({'0':w}));(d/'fit.json').write_text(json.dumps(fit));(d/'fasteners.json').write_text(json.dumps([q] if q else []));return run(d)[0]
  assert not go(),go()
  for n,b in {'not on the list':dict(w=dict(w,pan_screw=6)),'no list':dict(q=None),'too wide':dict(w=dict(w,cbolt1_hex=17)),'too few':dict(w={k:v for k,v in w.items() if '1' not in k}),'round head':dict(w={'cbolt0':13,'cbolt1':13}),'twelve points':dict(q=dict(q,head='12-point flange')),
   'flange':dict(w=dict(w,cbolt0=24)),'no photo':dict(q=dict(q,photos=[])),'claimed size':dict(q=dict(q,known='published')),'gone':dict(q=dict(q,pieces=['bolt9#'])),'hexagon for a pan head':dict(q=dict(q,head='pan')),'made up word':dict(q=dict(q,known='probably'))}.items():assert go(**b),n+' must fail'
  assert not go(w=dict(w,washer_tank=90),fit={'not_fasteners':{'washer_tank':'the bottle for washer fluid'}});assert go(w=dict(w,washer_tank=90))
  assert not go(q=dict(q,head='12-point flange',drive='12-point 13 mm'),w={k.replace('_hex','_pt12'):v for k,v in w.items()})
  import numpy as np
  t=np.linspace(0,2*np.pi,7)
  def grey(af,corners=6):
   t=np.linspace(0,2*np.pi,2*corners+1 if corners==12 else 7);R=af/np.sqrt(3);r=np.where(np.arange(len(t))%2,R*.9,R) if corners==12 else R;V=np.concatenate([np.stack([r*np.cos(t)+50,r*np.sin(t),0*t+z],1) for z in(0,8)]);k=len(t);F=np.array([(j,j+1,j+k+1,j+k) for j in range(k-1)])
   np.savez(d/'art/clay0.npz',v=V,n=np.full(len(F),4),i=F.ravel())
  (d/'art/stamps.json').write_text(json.dumps([dict(name=f'cbolt{j}',o=[50,0,0],z=[0,0,1],x=[1,0,0],r=6.5) for j in(0,1)]))
  grey(13);assert heads_of(d)['cbolt0'][0]==6 and abs(heads_of(d)['cbolt0'][1]-13)<.05 and not go(),(heads_of(d),go());grey(14);assert go(),'one millimetre too wide must fail';grey(13,12);assert go(),'twelve points for a hexagon must fail'
 print('self test ok')
if __name__=='__main__':
 sys.stdout.reconfigure(encoding='utf8')
 if not LIB:sys.exit('FAIL library/parts_list.py not found')
 if sys.argv[1:]==['--test']:test()
 elif not sys.argv[1:]:print(__doc__)
 else:
  bad,note=run(sys.argv[1]);print('\n'.join('FAIL '+b for b in bad) or ('' if any('NOT COMPARED' in n for n in note) else 'ok   every fastener is a real one'));print('\n'.join('   '+n for n in note));sys.exit(bool(bad))
