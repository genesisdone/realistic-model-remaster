"""What has been made already: every real screw, bolt, nut and rivet (fasteners.json) and every finished model with its parts, finishes and scans (parts.json).
Look here before you make one again. finish adds your model by itself.

python remaster.py have <words>                    search fasteners, parts, finishes and scans in use
python library/parts_list.py add-model FOLDER      list a finished model and its fasteners
python library/parts_list.py collect FOLDER        list every model below a folder, such as a shared project's remakes
python library/parts_list.py check | --test        nothing double, every entry has a source
"""
import json,os,re,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;FAST=HERE/'fasteners.json';PARTS=HERE/'parts.json'
KINDS=('washer','rivet','stud','nut','bolt','screw','pin','clip','plug')
KNOWN=('published','photo','standard') # a published figure for this very part; read off a photo; the common size for that thread
def load(p):return json.loads(p.read_text(encoding='utf8')) if p.exists() else []
def store(p,v):t=p.with_suffix('.tmp');t.write_text(json.dumps(v,indent=1,ensure_ascii=False)+'\n',encoding='utf8');os.replace(t,p)
def words(t):return [w[:-1] if len(w)>3 and w.endswith('s') and not w.endswith('ss') else w for w in re.findall(r'[a-z0-9]+(?:[/.-][0-9]+)*',str(t).lower()) if len(w)>1 and w not in('the','of','and','with','for','mm','in')]
def kind(q):
 t=str(q.get('type','')).lower();k=[(t.find(w),w) for w in KINDS if w in t];return min(k)[1] if k else 'other'
def thread(q):
 m=re.search(r'\bM\d+(?:\.\d+)?|#\d+(?:-\d+)?|\b\d+/\d+(?:-\d+)?(?=\s|-|$)',str(q.get('thread') or q.get('type','')));return m[0] if m else ''
def head(q):
 t=(str(q.get('head',''))+' '+str(q.get('type',''))).lower()
 for w,k in(('12-point','12-point'),('12 point','12-point'),('hex flange','hex flange'),('hex washer','hex washer'),('acorn','hex dome'),('hex dome','hex dome'),('hex','hex'),('countersunk','flat countersunk'),('truss','truss'),('pan','pan'),('oval','oval'),('button','button'),('dome','dome'),('round','round'),('flat','flat'),('square','square')):
  if w in t:return k
 return re.split(r'[,(]',str(q.get('head','')).lower())[0].strip()
def across(q):
 a=q.get('across_mm');s=q.get('size_mm');return float(a if a else s[0] if isinstance(s,(list,tuple)) and s else s or 0)
def drive(q):
 t=str(q.get('drive','')).lower();D=[k for w,k in(('phillips','phillips'),('pozi','pozidriv'),('slot','slot'),('torx','torx'),('allen','socket'),('socket','socket'),('square','square'),('lug','lugs')) if w in t]
 return '+'.join(sorted(set(D))) or ('wrench' if re.search(r'hex|wrench|spanner|12.point',t) or 'hex' in head(q) else re.split(r'[\d,(]',t)[0].strip().replace('none visible','none'))
def key(q):return kind(q),thread(q).lower(),head(q),drive(q)
def same(a,b):
 "The same fastener: kind, thread, head and drive agree and the heads are equally wide."
 return key(a)==key(b) and bool(thread(a) or kind(a) in('rivet','pin','clip')) and abs(across(a)-across(b))<=max(.3,.04*across(b))
def twin(q,rows=None):return next((r for r in (load(FAST) if rows is None else rows) if same(q,r)),None)
def name_of(q):
 return re.sub(r'[^a-z0-9.]+','-',f"{head(q)} {kind(q)} {thread(q).replace('/','-').replace('#','no')} {across(q):g}mm".lower()).strip('-')
def add_fastener(q,model,rows,photos=None):
 r=twin(q,rows)
 if r is None:
  i=b=name_of(q);n=2
  while any(x['id']==i for x in rows):i=f'{b}-{n}';n+=1
  r=dict(id=i,kind=kind(q),type=q.get('type'),head=q.get('head'),drive=q.get('drive'),thread=thread(q),across_mm=round(across(q),2),size_mm=q.get('size_mm'),finish=[],known=q.get('known') or 'photo',source=[],used=[]);rows.append(r)
 f=str(q.get('finish') or '')
 if f and f not in r['finish']:r['finish'].append(f)
 S=q.get('source') or [];S=[S] if isinstance(S,str) else list(S)
 for p in q.get('photos') or []:
  u=(photos or {}).get(p,'');S.append(u or p)
 r['source']+=[s for s in dict.fromkeys(S) if s not in r['source']]
 if KNOWN.index(q.get('known') or 'photo')<KNOWN.index(r['known']):r['known']=q['known']
 r['used']=[u for u in r['used'] if (u['model'],u['as'])!=(model,q['id'])]+[dict(model=model,**{'as':q['id']},count=q.get('count'),where=q.get('where'))];return r
def table(d):
 "The model's own fasteners: from plan.json, or fasteners.json for a model without a plan."
 C=json.loads((d/'model.json').read_text(encoding='utf8')) if (d/'model.json').is_file() else {}
 for f in('fasteners.json','plan.json',C.get('plan','')): # "plan" in model.json: where the plan stands when it is kept apart
  if f and (d/f).is_file():
   j=json.loads((d/f).read_text(encoding='utf8'))
   if isinstance(j,list):return j
   if 'fasteners' in j:return j['fasteners']
 return None
CALL=re.compile(r"(?<![\w.])([a-z_]\w*)\(\s*(f?)'([A-Za-z][\w{}+*%/. -]{1,40}?)'")
SKIP=set('open read text exec compile stamp kind scan print join on S isin dict int str float getattr replace split endswith startswith get group sheet poly turn'.split())
def pieces_of(d):
 "Piece names with the line they are made on, from shape.py and the files it reads its shapes from."
 out={}
 for p in [d/'shape.py',*sorted(q for q in d.glob('*.py') if q.name in('form.py','monitor.py'))]:
  if not p.is_file():continue
  for i,l in enumerate(p.read_text(encoding='utf8',errors='ignore').splitlines(),1):
   for m in CALL.finditer(l):
    n=re.sub(r'\{[^}]*\}','#',m[3]).strip()
    if m[1] in SKIP or not re.fullmatch(r'[A-Za-z][\w#-]*',n) or len(n)<3:continue
    out.setdefault(n,dict(made_by=m[1],at=f'{p.name}:{i}'))
 return out
def scans_of(d):
 p=d/'paint.py'
 if not p.is_file():return [],[]
 t=p.read_text(encoding='utf8',errors='ignore');return sorted(set(re.findall(r"'([A-Z][A-Za-z]+\d{3}[A-Z]?)'",t))),sorted(n for n in set(re.findall(r'^\s*def ([a-z]\w+)\(p,w',t,re.M))|set(re.findall(r'^([a-z]\w+)=lambda p,w',t,re.M)))
def add_model(d,slug=None,plan=None,photos=None,where=None,rows=None,parts=None,save=True):
 d=Path(d).resolve();C=json.loads((d/'model.json').read_text(encoding='utf8')) if (d/'model.json').is_file() else {};rows=load(FAST) if rows is None else rows;parts=load(PARTS) if parts is None else parts
 P=plan or (json.loads((d/'plan.json').read_text(encoding='utf8')) if (d/'plan.json').is_file() else {});slug=slug or P.get('slug') or C.get('slug') or C.get('name') or d.name
 if photos is None and (d/'photos.json').is_file():
  j=json.loads((d/'photos.json').read_text(encoding='utf8'));photos={q['id']:q.get('source') or q.get('url','') for q in j if isinstance(q,dict) and 'id' in q} if isinstance(j,list) else {}
 F=(table(d) if not plan else None) or P.get('fasteners') or [];ids=[add_fastener(q,slug,rows,photos)['id'] for q in F if q.get('type') and across(q)]
 s,f=scans_of(d);W={}
 if (d/'art/widths.json').is_file():W=json.loads((d/'art/widths.json').read_text()).get('0',{})
 pc=pieces_of(d)
 for n,q in pc.items():
  r=re.compile(re.escape(n).replace(r'\#','[-\\w]*')+r'(_hex|_pt12)?$');w=[x for k,x in W.items() if r.match(k)]
  if w:q['wide_mm']=round(max(w),1)
 rec=dict(model=slug,name=P.get('object') or C.get('name') or slug,real=(P.get('counterpart') or {}).get('variant',''),folder=where or d.name,size_mm=(P.get('original') or {}).get('size_mm'),fasteners=sorted(set(ids)),picture=next((f'{where}/{q}' for q in('proof/latest_front.webp','latest_front.webp') if where and (d/q).is_file()),''),scans=s,finishes=f,parts=pc)
 parts[:]=[q for q in parts if q['model']!=slug]+[rec];parts.sort(key=lambda q:q['model']);rows.sort(key=lambda r:(r['kind'],r['across_mm'],r['id']))
 if save:store(FAST,rows);store(PARTS,parts)
 return rec
def collect(root):
 root=Path(root).resolve();rows=load(FAST);parts=load(PARTS);top=root if root.name!='remakes' else root.parent
 for p in sorted((root/'remakes' if (root/'remakes').is_dir() else root).rglob('shape.py')):
  d=p.parent;where=d.relative_to(top).as_posix();slug=where.removeprefix('remakes/');q=top/f'plans/{slug}.json';ph=None;plan=None
  if not (d/'plan.json').is_file() and q.is_file():plan=json.loads(q.read_text(encoding='utf8'))
  add_model(d,slug,plan,ph,where,rows,parts,False)
 store(FAST,rows);store(PARTS,parts);print(len(parts),'models,',sum(len(q['parts']) for q in parts),'parts,',len(rows),'fasteners')
def links(photos):
 "Swap photo names for the page they come from. photos: a photos.json."
 L={q['id']:q.get('source') for q in load(Path(photos))};rows=load(FAST);n=0
 for r in rows:
  new=[L.get(s) or s for s in r['source']];n+=new!=r['source'];r['source']=list(dict.fromkeys(new))
 store(FAST,rows);print(n,'entries now link to the page of their photo')
def find(text,limit=8):
 q=words(text);out=[]
 def score(t):s=set(words(t));return sum(1 if w in s else .5 if any(x.startswith(w) or w.startswith(x) and len(x)>3 for x in s) else 0 for w in q)/max(1,len(q))
 for r in load(FAST):
  s=score(' '.join(map(str,[r['id'],r['kind'],r['type'],r['head'],r['drive'],r['thread'],f"{r['across_mm']:g}mm {r['across_mm']:g}",*r['finish']])));u=', '.join(dict.fromkeys(x['model'].split('/')[-1] for x in r['used']))
  if s>=.6:out.append((s+.05,f"FASTENER {r['id']} | {r['type']} | head {r['head']}, {r['across_mm']:g} mm across | drive {r['drive']} | size {r['known']} | in {u} | {(r['source'] or [''])[0]}"))
 for m in load(PARTS):
  s=score(m['name']+' '+m['model']+' '+str(m['real']))
  if s>=.6:out.append((s,f"MODEL {m['model']} | {m['name']} | real one: {str(m['real'])[:90]} | {len(m['parts'])} parts | {m.get('picture') or m['folder']}"))
  for n,p in m['parts'].items():
   s=score(re.sub(r'[_#-]+',' ',n)+' '+p['made_by'])
   if s>=.75:out.append((s-.1,f"PART {n} of {m['model']}"+(f" | {p['wide_mm']} mm wide" if p.get('wide_mm') else '')+f" | {m['folder']}/{p['at']}"))
  for n in m['finishes']:
   if score(n)>=.75:out.append((.6,f"FINISH {n} of {m['model']} | {m['folder']}/paint.py"))
  for n in m['scans']:
   if score(re.sub(r'(?<=[a-z])(?=[A-Z])|\d+',' ',n)+' '+n)>=.75:out.append((.5,f"SCAN {n} is used by {m['model']}"))
 out.sort(key=lambda x:-x[0]);seen={};R=[]
 for s,t in out:
  k=t.split()[0];seen[k]=seen.get(k,0)+1
  if seen[k]<=limit:R.append(t)
 return R
def suggest(plan):
 "What the plan asks for and the list has already."
 P=json.loads(Path(plan).read_text(encoding='utf8'));me=P.get('slug');out=[];rows=load(FAST)
 for q in P.get('fasteners') or []:
  t=twin(q,rows) if q.get('type') and across(q) else None;u=sorted({x['model'] for x in t['used'] if x['model'].split('/')[-1]!=me}) if t else []
  if u:out.append(f"FASTENER {q['id']} exists as {t['id']}, in "+', '.join(u[:4]))
 for p in P.get('parts') or []:
  q=set(words(re.sub(r'[_-]+',' ',str(p.get('id')))));H=[(m,n,v) for m in load(PARTS) if m['model'].split('/')[-1]!=me for n,v in m['parts'].items() if q and q<=set(words(re.sub(r'[_#-]+',' ',n)))]
  if H:out.append(f"PART {p['id']} was made before: "+', '.join(f"{m['folder']}/{v['at']} ({n})" for m,n,v in H[:3]))
 for m in P.get('materials') or []:
  for s in m.get('scan') or []:
   H=[q['model'] for q in load(PARTS) if s in q['scans'] and q['model'].split('/')[-1]!=me]
   if H:out.append(f"SCAN {s} is used by "+', '.join(H[:4])+(f' and {len(H)-4} more' if len(H)>4 else ''))
 return ['Made before, so look there first:',*('   '+o for o in dict.fromkeys(out))] if out else ['Nothing in the parts list matches this plan yet']
def check():
 rows=load(FAST);bad=[]
 for i,r in enumerate(rows):
  for k in('id','kind','type','head','across_mm','used','source'):
   if not r.get(k):bad.append(f"{r.get('id')}: no {k}")
  if r['known'] not in KNOWN:bad.append(f"{r['id']}: known must be one of {KNOWN}")
  t=twin(r,rows[:i])
  if t:bad.append(f"{r['id']} is the same as {t['id']}")
 if len({r['id'] for r in rows})<len(rows):bad.append('an id stands twice')
 return bad
def test():
 a=dict(id='a',type='bolt M8 x 20',head='hex flange 13 mm',drive='hex 13 mm',finish='zinc',size_mm=[13,13,7],count=4,where='x',source='http://a');rows=[]
 r=add_fastener(a,'one',rows);assert add_fastener(dict(a,id='b',finish='black',type='bolt M8 x 45'),'two',rows) is r and len(rows)==1 and len(r['used'])==2,'another length is the same bolt head'
 for k,v in(('type','bolt M10 x 20'),('head','pan'),('size_mm',[15,15,7]),('type','nut M8')):add_fastener(dict(a,**{k:v}),'three',rows)
 assert len(rows)==5,'another thread, head, width or kind is another fastener';add_fastener(a,'one',rows);assert len(rows[0]['used'])==2,'listing a model again must not count it twice';print('self test ok')
if __name__=='__main__':
 sys.stdout.reconfigure(encoding='utf8');A=sys.argv[1:]
 if A==['--test']:test()
 elif A[:1]==['find']:print('\n'.join(find(' '.join(A[1:]))) or 'Nothing like this has been made yet')
 elif A[:1]==['add-model']:
  for d in A[1:]:q=add_model(d);print('Listed',q['model'],'with',len(q['parts']),'parts and',len(q['fasteners']),'fasteners')
 elif A[:1]==['collect']:collect(A[1])
 elif A[:1]==['links']:links(A[1])
 elif A[:1]==['suggest']:print('\n'.join(suggest(A[1])))
 elif A==['check']:b=check();print('\n'.join(b) or f'{len(load(FAST))} fasteners, {len(load(PARTS))} models, nothing double');sys.exit(bool(b))
 else:print(__doc__);sys.exit(1)
