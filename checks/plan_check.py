"""A plan must hold everything needed to build the model, so nothing has to be looked up later.
Usage: python plan_check.py path/plan.json | --test
Photos are named by id: from library/photos.json, or from photos.json in the plan's folder: [{id, file, object, shows:[..], view, url}]"""
import json,os,sys,copy
from pathlib import Path
H=Path(__file__).resolve().parent;LIB=Path(os.environ.get('PROP_LIBRARY',H.parent/'library'))
import period as PERIOD,intent as INTENT
VIEWS=('front','back','side','top','underside')
COVER=('materials and aging','labels and print','seams and panel gaps','vents and grilles','hinges and latches','feet and casters','cables and strain relief','welds','screens and lights','back','underside')
VAGUE=('tbd','todo','unknown','not sure','to be decided','find later','look up','needs photo','figure out','somehow','etc.','as needed','if possible','placeholder','???')
def known():
 out=set()
 for f in('photos.json','textures.json','symbols.json','texture_catalog.json'):
  p=LIB/f
  if p.is_file():
   d=json.loads(p.read_text(encoding='utf8'));out|=set(d) if isinstance(d,dict) else {r['id'] for r in d if 'id' in r}
 return out
def staged(folder):
 """Photos saved beside the plan. A photo you may not pass on can be listed as {"id", "linked_only": true, "url"} in an example that is published; it does not count anywhere else."""
 p=folder/'photos.json'
 if not p.is_file():return {}
 rows=json.loads(p.read_text(encoding='utf8'));example=folder.parent.name=='examples'
 ok=lambda r:str(r.get('url','')).strip() and ((example and r.get('linked_only')) or ('file' in r and (folder/r['file']).is_file() and (folder/r['file']).stat().st_size>8000))
 return {r['id']:r for r in rows if ok(r)}
def texts(x,path=''):
 if isinstance(x,dict):
  for k,v in x.items():yield from texts(v,path+'/'+str(k))
 elif isinstance(x,list):
  for i,v in enumerate(x):yield from texts(v,path+'/'+str(i))
 elif isinstance(x,str):yield path,x
def faults(d,shots,lib,root=Path('.')):
 out=[];A=out.append;has=lambda q:(q in shots or q in lib)
 full=lambda v,n=1:isinstance(v,str) and len(v.strip())>=n
 def pics(ids,where):
  if not ids:A(where+': no real photo');return
  for q in ids:
   if not has(q):A(f'{where}: photo {q} is neither in the library nor saved by the planner')
 for k in('object','slug','file'):
  if not full(d.get(k)):A('missing '+k)
 o=d.get('original') or {}
 if len(o.get('size_mm') or [])!=3:A('original: size_mm needs width, depth and height')
 if not o.get('pictures'):A('original: no picture of the game model')
 for p in o.get('pictures') or []:
  if not (Path(p).is_file() or (root/p).is_file()):A('original: picture not found '+str(p))
 if len(o.get('features') or [])<3:A('original: list at least 3 shape or color features to keep')
 if not o.get('places'):A('original: say where it stands in the game')
 c=d.get('current') or {}
 if not c.get('faults'):A('current: list what is wrong with the model we have')
 if 'keep' not in c:A('current: say what can be kept')
 r=d.get('counterpart') or {}
 if len(str(r.get('variant','')).split())<2:A('counterpart: name the exact real make and model')
 if not full(r.get('why'),30):A('counterpart: say why this variant matches the original')
 out.extend('counterpart: '+w for w in PERIOD.faults(r.get('period')))
 if len(r.get('sources') or [])<2:A('counterpart: 2 sources needed')
 out.extend(INTENT.faults(d,has)+INTENT.marks(d)+INTENT.budget(d))
 dims=d.get('dimensions') or []
 if len(dims)<6:A('dimensions: at least 6 measured sizes')
 for q in dims:
  if not isinstance(q.get('mm'),(int,float,list)) or not full(q.get('from'),4):A('dimensions: '+str(q.get('what'))+' needs mm and where it comes from')
 v=d.get('views') or {}
 for k in VIEWS:
  e=v.get(k)
  if isinstance(e,list) and e:pics(e,'view '+k)
  elif not(isinstance(e,dict) and full(e.get('none'),40) and e.get('tried') and full(e.get('instead'),30)):A(f'view {k}: give photos, or none (why), tried (list of searches) and instead (exactly what to build)')
 parts=d.get('parts') or [];ids={p.get('id') for p in parts};mats={m.get('name') for m in d.get('materials') or []}
 if len(parts)<(1 if d.get('simple') else 5):A('parts: too few, list every separate piece of the real object')
 for p in parts:
  w='part '+str(p.get('id'))
  if not full(p.get('shape'),60):A(w+': describe the exact shape and how it is made')
  if not p.get('size_mm'):A(w+': no size')
  if not full(p.get('joins'),10):A(w+': say how it joins its neighbors')
  pics(p.get('photos'),w)
  if p.get('material') not in mats:A(w+': material not described: '+str(p.get('material')))
  if not p.get('details'):A(w+': list its small real details')
 for k in('fasteners','moving','cushions','glow','sockets','marks'):
  if k not in d:A(k+': missing. Give the list, empty only if the real one has none')
 for f in d.get('fasteners') or []:
  w='fastener '+str(f.get('id'))
  for k in('type','head','drive','finish','size_mm','count','where'):
   if f.get(k) in(None,'',[]):A(f'{w}: no {k}')
  pics(f.get('photos'),w)
 for m in d.get('moving') or []:
  if not all(full(str(m.get(k,''))) for k in('part','travel','gap_mm')):A('moving: part, travel and gap_mm needed')
 for m in d.get('cushions') or []:
  for k in('part','crown_mm','sag_mm','creases','seams'):
   if m.get(k) in(None,''):A(f"cushion {m.get('part')}: no {k}")
  if isinstance(m.get('crown_mm'),(int,float)) and m['crown_mm']<=0:A(f"cushion {m.get('part')}: flat")
 for m in d.get('glow') or []:
  if not all(m.get(k) for k in('part','color','where')):A('glow: part, color and where needed')
 for m in d.get('sockets') or []:
  if not all(m.get(k) for k in('part','standard','depth_mm')):A('sockets: part, standard and depth_mm needed')
 for m in d.get('marks') or []:
  w='mark '+str(m.get('id'))
  if not(full(m.get('text')) or full(m.get('symbol'))):A(w+': give the exact wording or the symbol')
  if not full(m.get('source')):A(w+': no published or photographed source')
  for k in('size_mm','place','sits'):
   if not m.get(k):A(f'{w}: no {k}')
 for m in d.get('materials') or []:
  w='material '+str(m.get('name'))
  if not m.get('scan'):A(w+': no scanned texture chosen')
  for q in m.get('scan') or []:
   if q not in lib:A(f'{w}: scan {q} is not in the library')
  if m.get('finish') not in('textured','smooth','bare metal','clear'):A(w+': finish must be textured, smooth, bare metal or clear')
  if len(m.get('rgb') or [])!=3:A(w+': no color')
  if len(m.get('roughness') or [])!=2:A(w+': no roughness range')
  if len(m.get('wear') or [])<3:A(w+': 3 kinds of wear needed, each with its place')
  for q in m.get('wear') or []:
   if not all(full(q.get(k),3) for k in('what','where','how')):A(w+': wear needs what, where and how')
  if not full(m.get('uv'),20):A(w+': say how it is laid out and at what texture density')
 cov=d.get('coverage') or {}
 for k in COVER:
  e=cov.get(k)
  if isinstance(e,list) and e:
   for q in e:
    if q not in ids and q not in mats:A(f'coverage {k}: unknown part {q}')
  elif isinstance(e,dict) and full(e.get('absent'),8) and k not in('back','underside'):pass
  else:A('coverage: '+k)
 l=d.get('lods') or []
 if len(l)!=4:A('lods: 4 levels')
 for q in l:
  if not isinstance(q.get('triangles'),int) or not full(q.get('keeps'),10):A('lods: triangles and what each level keeps')
 if len(d.get('steps') or [])<6:A('steps: at least 6 ordered build steps')
 for q in d.get('steps') or []:
  if not full(q,30):A('steps: a step is too short to follow')
 if len(d.get('proof') or [])<5:A('proof: at least 5 pictures to render, each with what it must show')
 if 'reuse' not in d:A('reuse: list shared parts made for other models, or an empty list')
 for q in d.get('decisions') or []:
  if not(full(q.get('question'),10) and full(q.get('chosen'),10) and full(q.get('why'),20)):A('decisions: question, chosen and why')
 if d.get('open'):A('open questions left: '+'; '.join(map(str,d['open'])))
 for p,t in texts(d):
  if p.startswith(('/counterpart/sources','/decisions','/current')) or '/tried' in p:continue
  for z in VAGUE:
   if z in t.lower():A(f'vague wording at {p}: "{z}"');break
 return out
def check(path,lib):
 try:d=json.loads(path.read_text(encoding='utf8'))
 except (OSError,ValueError) as e:return ['cannot read: '+str(e)]
 return faults(d,staged(path.parent),lib,path.parent)
def test():
 PERIOD.LIMIT=2008
 lib={'Metal01'};im=str(H/'plan_check.py');ph={'a':{},'b':{}}
 part=lambda i:dict(id=i,shape='x'*70,size_mm=[1,2,3],joins='sits in a slot',photos=['a'],material='Steel',details=['rolled edge'])
 new={'class':'simple','limits':[dict(feature='knob',original='six flat sides',real='round fluted knob in photo a',photos=['a'],build='round with 24 flutes at the same size')],'earlier':{'none':'no earlier remake exists'},'shared':dict(places=['ward','office'])}
 g=dict(**new,object='T',slug='t',file='f',original=dict(size_mm=[1,2,3],pictures=[im],features=['a','b','c'],places=['x']),current=dict(faults=['flat'],keep=[]),counterpart=dict(period=dict(introduced=1998,source='maker manual 1998'),variant='Acme 12',why='w'*40,sources=[1,2]),dimensions=[{'what':str(i),'mm':i,'from':'sheet'} for i in range(6)],
  views={k:['a'] for k in VIEWS},parts=[part(str(i)) for i in range(5)],fasteners=[],moving=[],cushions=[dict(part='0',crown_mm=12,sag_mm=4,creases='two',seams='welt')],glow=[],sockets=[],marks=[],materials=[dict(name='Steel',scan=['Metal01'],finish='smooth',rgb=[1,2,3],roughness=[.2,.4],wear=[dict(what='rust',where='edge',how='mask')]*3,uv='one sheet, 6 px per mm')],
  coverage={k:['0'] for k in COVER},lods=[dict(triangles=9,keeps='everything here')]*4,steps=['s'*31]*6,proof=['p']*5,reuse=[],open=[])
 assert faults(g,ph,lib)==[],faults(g,ph,lib)
 bad={'no year':lambda d:d['counterpart'].pop('period'),'too new':lambda d:d['counterpart']['period'].update(introduced=2011),'photo':lambda d:d['parts'][0].update(photos=['zz']),'no fastener list':lambda d:d.pop('fasteners'),'flat cushion':lambda d:d['cushions'][0].update(crown_mm=0),'open question':lambda d:d.update(open=['q']),'vague':lambda d:d['parts'][1].update(shape='t'*70+' TBD'),
  'no underside':lambda d:d['views'].update(underside={'none':'no'}),'scan':lambda d:d['materials'][0].update(scan=['Nope']),'wear':lambda d:d['materials'][0].update(wear=[]),'material':lambda d:d['parts'][2].update(material='Gold'),'lods':lambda d:d.update(lods=[]),'coverage':lambda d:d['coverage'].pop('welds'),'back absent':lambda d:d['coverage'].update(back={'absent':'against the wall'}),'steps':lambda d:d.update(steps=['build it']*6),
  'no class':lambda d:d.pop('class'),'limits empty':lambda d:d.update(limits=[]),'limit without photo':lambda d:d['limits'][0].update(photos=[]),'as in the original':lambda d:d['limits'][0].update(build='exactly as in the original'),
  'heavy':lambda d:d.update(lods=[dict(triangles=7000,keeps='everything here')]*4),'earlier forgotten':lambda d:d.pop('earlier'),'shared unknown':lambda d:d.pop('shared'),
  'room sticker on a shared prop':lambda d:d.update(marks=[dict(id='ckt',text='ROOM 14 LIGHTS',source='photo a',size_mm=[1,2],place='plate',sits='flat on the plate',only_here=True)])}
 for k,f in bad.items():
  q=copy.deepcopy(g);f(q);assert faults(q,ph,lib),k
 print('1 full plan passes,',len(bad),'plans with a gap fail')
if __name__=='__main__':
 if sys.argv[1:]==['--test']:test();sys.exit()
 p=Path(sys.argv[1]).resolve();w=check(p,known());print(('GAPS  ' if w else 'FULL  ')+p.parent.name+('' if not w else f' ({len(w)})'))
 for q in w[:60]:print('   ',q)
 sys.exit(bool(w))
