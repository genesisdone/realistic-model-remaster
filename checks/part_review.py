"""Per-component physical review. Build an offline comparison, ask in a terminal, or check exported review answers.
Usage: python part_review.py review.json [build|ask|status|verify|suggest] [--answers file.json] [--part ID]
"""
import os,sys,hashlib,json,argparse,webbrowser,importlib.util
from pathlib import Path
from PIL import Image
from urllib.parse import quote
HERE=Path(__file__).resolve().parent
from period import RULES
NEVER=RULES.get('never_print') or []
LIBRARY=Path(os.environ.get('PROP_LIBRARY',Path(__file__).resolve().parents[1]/'library'))
def shelf():
 # Shared list of real photos and scanned materials.
 f=LIBRARY/'library.py'
 if not f.is_file():return None
 spec=importlib.util.spec_from_file_location('prop_library',f);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def suggestions(p,lib,taken):
 """Photos and materials already on file for this part."""
 if not lib:return []
 text=p['label']+' '+str((p.get('counterpart') or {}).get('variant',''))
 out=[f"Photo on file: {r['id']} ({r['object']}, {r['view']})" for r in lib.find_photos(text,5) if r['id'] not in taken]
 return out+[f"Texture {'on file' if r['installed'] else 'to download'}: {r['id']} ({r.get('look') or r['name']})" for r in lib.find_textures(text+' '+str(p.get('finish','')),3)]
def material_failures(spec,root):
 """materials = {exported name: {finish, scan:[library ids], wear:{clean, marks:[{what, where}]}, parts:[ids]} or {plain: reason, parts:[ids]}}. Returns {part id: [reasons]}, '' for all."""
 import surface_check as sc
 table=spec.get('materials') or {};known={p['id'] for p in spec['parts']};out={}
 best=[e for e in spec.get('exports',[]) if e.lower().endswith('.glb')]
 best=[e for e in best if 'LOD0' in e or 'Master' in e] or best[:1]
 if not best:return {'':['No GLB export to measure surfaces on']}
 lib=shelf();have={r['id'] for r in lib.load(lib.TEXTURES)} if lib else None
 for ref in best:
  try:colors={};rows=sc.materials(root/ref,colors)
  except (OSError,ValueError,KeyError,IndexError) as e:out.setdefault('',[]).append('Cannot read surfaces in '+ref+': '+str(e));continue
  if not rows:out.setdefault('',[]).append('No materials in '+ref)
  for name,row in rows.items():
   note=table.get(name);why=sc.failure(name,row,note)
   if not why and have is not None and not (note or {}).get('plain'):
    lost=[k for k in note.get('scan',[]) if k not in have]
    if lost:why=name+': scan is not in the texture library: '+', '.join(lost)
   why=why or sc.wear_failure(name,colors.get(name),note,root)
   owners=[k for k in (note or {}).get('parts',[]) if k in known]
   if note is not None and not owners:out.setdefault('',[]).append(name+': no part uses this material')
   if why:
    for k in owners or ['']:out.setdefault(k,[]).append(why)
 return out
def digest(b):return hashlib.sha256(b).hexdigest()
def signature(o):return digest(json.dumps(o,sort_keys=True,ensure_ascii=False).encode())
def require(test,why):
 if not test:raise ValueError(why)
def filehash(p):
 with p.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
VAGUE={'generic','unknown','standard','typical','port','button','part','screw','connector','knob','misc','various','n/a','tbd','none'}
FASTENERS={'screw','bolt','nut','washer','rivet','push rivet','clip','pin','stud','standoff','thumbscrew','jackscrew','weld'}
DRIVEN={'screw','bolt','thumbscrew'}
def fastener_failures(p):
 """fastener = {type, head, drive, finish}. Rivets, nuts and clips write drive as 'none'."""
 if 'fastener' not in p.get('checks',[]):return []
 f=p.get('fastener') or {};kind=str(f.get('type','')).lower().strip();out=[]
 if kind not in FASTENERS:out.append('Name the fastener type: '+', '.join(sorted(FASTENERS)))
 for k in ('head','drive','finish'):
  if not str(f.get(k,'')).strip():out.append('Fastener '+k+' not recorded')
 if kind in DRIVEN and str(f.get('drive','')).lower().strip() in ('none','blank'):out.append('A '+kind+' needs a real drive, not a blank head')
 return out
def socket_failures(p,spec,root):
 """Openings must have the real outline. socket = {'measured': sockets.json} for sockets, or {'none': why this port is not a socket}."""
 if 'port' not in p.get('checks',[]):return []
 note=p.get('socket') or {}
 if str(note.get('none','')).strip():return []
 if not note.get('measured'):return ["The opening was never measured against the real socket's outline"]
 import socket_check as sk
 best=[e for e in spec.get('exports',[]) if e.lower().endswith('.glb')];best=[e for e in best if 'LOD0' in e or 'Master' in e] or best[:1];out=[]
 if not best:return ['No GLB export to measure sockets on']
 for ref in best:
  try:out+=[n+' '+why for n,why in sk.wrong(root/ref,root/note['measured']) if why]
  except (OSError,ValueError,KeyError,IndexError,TypeError) as e:out.append('Cannot measure sockets: '+str(e))
 return out
def seat_failures(p,spec,root):
 """Marks must be whole. seat = {'flat': how it lies on the surface} and/or {'raised': seat.json}. Raised marks are measured on the best export."""
 if 'print' not in p.get('checks',[]):return []
 note=p.get('seat') or {};out=[]
 if not str(note.get('flat','')).strip() and not note.get('raised'):return ['Say how the marks sit: printed flat, or raised with a measured outline']
 if note.get('raised'):
  import seat_check as st
  best=[e for e in spec.get('exports',[]) if e.lower().endswith('.glb')];best=[e for e in best if 'LOD0' in e or 'Master' in e] or best[:1]
  if not best:return ['No GLB export to measure raised marks on']
  for ref in best:
   try:rows=st.sunk(root/ref,root/note['raised'])
   except (OSError,ValueError,KeyError,IndexError,TypeError) as e:out.append('Cannot measure raised marks: '+str(e));continue
   out+=[f'Raised mark {n} {why}' for n,lo,hi,why in rows if why]
 return out
def fit_failures(spec,root):
 """How the pieces fit, measured on the best export. fit = path of fit.json, whose lists may be empty."""
 if not spec.get('fit'):return ['Never checked for floating pieces, open or flickering faces, stretched texture, LOD outline and plug seating. Give the review a fit list']
 import fit_check as ft
 best=[e for e in spec.get('exports',[]) if e.lower().endswith('.glb')];best=[e for e in best if 'LOD0' in e or 'Master' in e] or best[:1];out=[]
 for ref in best:
  try:out+=ft.cached(root/ref,root/spec['fit'])
  except (OSError,ValueError,KeyError,IndexError,TypeError) as e:out.append('Cannot measure the fit: '+str(e))
 return out
PADDED=('cushion','upholster','seat pad','back pad','arm pad','backrest','armrest','mattress','pillow','padding','padded')
def cushion_failures(p,spec,root):
 """A cushion is never flat. It is named in fit.json's cushions list by part id, or says why it is not padded: 'unpadded': reason."""
 words=' '.join(str(p.get(k,'')) for k in('id','label')).lower().replace('_',' ').replace('-',' ')
 if not('cushion' in p.get('checks',[]) or any(w in words for w in PADDED)) or str(p.get('unpadded','')).strip() or p.get('checks')==['fastener']:return []
 try:rows=json.loads((root/spec['fit']).read_text(encoding='utf8')).get('cushions',[]) if spec.get('fit') else []
 except (OSError,ValueError) as e:return ['Cannot read the cushion list: '+str(e)]
 return [] if any(str(r.get('name','')).split(':')[0].strip()==p['id'] for r in rows) else ['Cushion never measured. A cushion is never flat. Add it to cushions in fit.json']
def moving_failures(p,spec,root):
 """Every control must be measured for room to move. It is named in fit.json's moving list by part id, or says why it cannot move: 'still': reason."""
 if 'control' not in p.get('checks',[]) or str(p.get('still','')).strip() or not spec.get('fit'):return []
 try:rows=json.loads((root/spec['fit']).read_text(encoding='utf8')).get('moving',[])
 except (OSError,ValueError) as e:return ['Cannot read the moving list: '+str(e)]
 return [] if any(str(r.get('name','')).split(':')[0].strip()==p['id'] for r in rows) else ['Never measured for room to move. Add it to moving in fit.json']
COVERAGE={'materials and aging':1,'labels and print':1,'seams and panel gaps':1,'vents and grilles':1,'hinges and latches':1,'feet and casters':1,
 'cables and strain relief':1,'welds':1,'screens and lights':1,'back':0,'underside':0} # 0 can never be absent
def artwork_failures(p,spec,lib):
 """Printed marks must come from published artwork or a photo. artwork = {mark: symbol id | image id | {'design': the user's words} | {'brand': name, 'as': 'text' or 'logo', 'cm': width}}."""
 if 'print' not in p.get('checks',[]):return []
 table=p.get('artwork') or {};known={r['id'] for r in lib.load(lib.HERE/'symbols.json')} if lib else set();out=[]
 if not table:return ['Printed marks have no source. List each mark with a published symbol, a photo or the user\'s design']
 for mark,ref in table.items():
  if any(n.lower() in str(mark).lower() for n in NEVER):out.append('rules.json says never to use this name: '+mark);continue
  if isinstance(ref,dict) and str(ref.get('design','')).strip():continue
  if isinstance(ref,dict) and ref.get('brand'): # {'brand': name in brands.json, 'as': 'text' | 'logo', 'cm': printed width}
   f=lib.HERE/'brands/brands.json' if lib else None;row=next((b for b in lib.load(f)['brands'] if b['name'].lower()==str(ref['brand']).lower()),None) if f and f.is_file() else None
   if row is None:out.append(f"Brand {ref['brand']} is not in library/brands/brands.json");continue
   if ref.get('as')=='text':continue
   try:wide=float(ref['cm'])
   except(KeyError,TypeError,ValueError):out.append(f"{mark}: say how wide the logo is printed (cm), or 'as': 'text'");continue
   if wide>row['sharp_up_to_cm']:out.append(f"{mark}: the logo is {wide:g} cm wide but sharp only to {row['sharp_up_to_cm']:g} cm. Print it smaller or write the name as text")
   continue
  if isinstance(ref,str) and (ref in known or (spec['images'].get(ref) or {}).get('role') in ('photo','macro','original')):continue
  out.append('Invented artwork: '+mark+'. Use a published symbol or trace a photo')
 return out
def coverage_failures(spec):
 """coverage = {category: [part ids] or {'absent': reason}}. Every listed part then needs its own real photograph."""
 table=spec.get('coverage') or {};known={p['id'] for p in spec['parts']};out=[]
 for name,optional in COVERAGE.items():
  row=table.get(name)
  if isinstance(row,dict) and str(row.get('absent','')).strip():
   if not optional:out.append('The '+name+' cannot be skipped. Give it a part and a real photo')
  elif isinstance(row,list) and row:
   out+=['Coverage of '+name+' points to an unknown part: '+k for k in row if k not in known]
  else:out.append('No photo-backed part covers '+name)
 return out
def inventory_failures(spec):
 """Every fastener family on the model must be listed and reviewed as its own part."""
 if 'fasteners' not in spec:return ['Fasteners not inventoried. List every screw, bolt, nut, rivet and clip family, or an empty list if there are none']
 own={p['id'] for p in spec['parts'] if 'fastener' in p.get('checks',[])}
 return ['Fastener family has no part of its own: '+k for k in spec['fasteners'] if k not in own]+['Fastener part missing from the inventory: '+k for k in sorted(own-set(spec['fasteners']))]
def period_failures(p,spec):
 "Nothing newer than 2007 may be the reference. The whole model states its year once in `period`; a part taken from another product states its own in `counterpart.period`."
 import period
 return period.faults((p.get('counterpart') or {}).get('period') or spec.get('period'))
def intent_failures(spec,root):
 "The original says what it is, the real thing how it is made: class, limits, earlier, shared, true curves and readable print."
 import intent,facet_check,round_check,print_check
 lib=shelf();have={r['id'] for r in lib.load(lib.PHOTOS)} if lib and hasattr(lib,'PHOTOS') else None
 out=intent.faults(spec,lambda q:q in spec.get('images',{}) or have is None or q in have)
 best=[e for e in spec.get('exports',[]) if e.lower().endswith('.glb')];best=[e for e in best if 'LOD0' in e or 'Master' in e] or best[:1]
 try:rules=json.loads((root/spec['fit']).read_text(encoding='utf8')) if spec.get('fit') else {}
 except (OSError,ValueError):rules={}
 for ref in best:
  try:out+=facet_check.check(root/ref,rules)+round_check.check(root/ref,rules)[0]
  except (OSError,ValueError,KeyError,IndexError) as e:out.append('Cannot measure curves: '+str(e))
 q=spec.get('prints') or {}
 if not str(q.get('none','')).strip():
  try:out+=print_check.check(root/q['picture'],json.loads((root/q['list']).read_text(encoding='utf8')),root)
  except KeyError:out.append('Print people read was never measured. Give prints: {picture, list}, or {none: why nothing on it is read}')
  except (OSError,ValueError) as e:out.append('Cannot measure print: '+str(e))
 return out
def counterpart_failures(p,files):
 """Every part is modeled after one tracked real variant. Less detail than that variant is a failure.
 counterpart = {variant, source, photos:[image ids], features:{real detail: 'modeled' | 'missing' | 'simplified' | {'adapted': reason}}}
 """
 c=p.get('counterpart') or {};out=[]
 name=str(c.get('variant','')).strip();words=[w for w in name.lower().replace('-',' ').split() if w not in VAGUE]
 if not name:out.append('No real-world variant tracked for this part')
 elif len(words)<2:out.append('Variant is too vague to model from: '+name)
 if not str(c.get('source','')).strip():out.append('No source recorded for the real variant')
 shots=c.get('photos') or []
 good=[k for k in shots if k in p.get('views',[]) and k in files and files[k]['role'] in ('photo','macro') and not files[k]['error']]
 if not good or len(good)!=len(shots):out.append('No usable photograph of the tracked variant in this part\'s views')
 features=c.get('features') or {}
 if len(features)<3:out.append('List at least three real details of the variant to compare against')
 for label,state in features.items():
  if state=='modeled':continue
  if isinstance(state,dict) and str(state.get('adapted','')).strip():continue
  out.append('Less detailed than the real '+(name or 'part')+': '+label+(' ('+state+')' if isinstance(state,str) else ''))
 return out
def compile_review(path):
 spec=json.loads(path.read_bytes());root=path.parent
 rules=json.loads((HERE/'part_questions.json').read_bytes())
 files={};exports={};global_gaps=[];lib=shelf()
 require(spec.get('parts') and spec.get('asset'),'An asset and parts inventory are required')
 for ref in spec.get('exports',[]):
  f=root/ref
  if not f.is_file() or not f.stat().st_size:global_gaps.append('Missing export '+ref)
  else:exports[ref]=filehash(f)
 if not exports:global_gaps.append('No current export')
 if not spec.get('sources'):global_gaps.append('No documentation')
 for k,item in spec['images'].items():
  if 'library' in item:
   lib=lib or shelf();row=next((r for r in lib.load(lib.PHOTOS) if r['id']==item['library']),None) if lib else None
   require(row,'Not in the photo library: '+item['library'])
   require(row['kind']=='photo' or item.get('role') not in (None,'photo','macro'),'A drawing is not a photograph: '+item['library'])
   item={'role':'photo','source':row['source'],'angle':row['view'],'label':row['object'],**item,'file':str(lib.path_of(row))}
  f=root/item['file'];record=dict(item)
  record['src']=Path(item['file']).as_uri() if Path(item['file']).is_absolute() else quote(Path(item['file']).as_posix(),safe='/._-')
  record['error']=''
  try:
   with Image.open(f) as img:
    record['size']=img.size;img.verify()
   record['hash']=filehash(f)
   if item['role'] in ['photo','macro'] and not item.get('source'):record['error']='Missing photo source'
  except (OSError,ValueError,SyntaxError):record['error']='Missing or unreadable image'
  files[k]=record
 full=[im for im in files.values() if im['role']=='photo' and not im['error']]
 if len({im['hash'] for im in full})<2 or len({im.get('angle') for im in full if im.get('angle')})<2:
  global_gaps.append('Two distinct real object photographs from different angles required')
 if not any(im['role']=='original' and not im['error'] for im in files.values()):global_gaps.append('Missing original model view')
 if not any(im['role']=='render' and not im['error'] for im in files.values()):global_gaps.append('No model render')
 real={i['hash'] for i in files.values() if not i['error'] and i['role'] in ('photo','macro')}
 if real.intersection(i['hash'] for i in files.values() if not i['error'] and i['role'] in ('render','concept','original')):
  global_gaps.append('A reference duplicates a render, concept or original')
 flat=material_failures(spec,root);flat.setdefault('',[]).extend(fit_failures(spec,root)+intent_failures(spec,root))
 used=set();parts=[]
 for p in spec['parts']:
  key=p['id']
  require(key and key not in used,'Duplicate or empty part '+key);used.add(key)
  gaps=list(global_gaps)+p.get('missing',[])
  images=p.get('views',[])
  for k in images:
   if k not in files:raise ValueError('Unknown image '+k)
   if files[k]['error']:gaps.append(k+' • '+files[k]['error'])
  roles={files[k]['role'] for k in images if not files[k]['error']}
  for role in ('photo','render'):
   if role not in roles:gaps.append('Missing '+role)
  if p.get('macro') and 'macro' not in roles:gaps.append('Missing independent detail photograph')
  for k,box in p.get('crop',{}).items():
   require(k in images and len(box)==4 and all(0<=v<=1 for v in box) and min(box[2:])>0 and box[0]+box[2]<=1.0001 and box[1]+box[3]<=1.0001,'Invalid focus rectangle '+key+'/'+k)
  require(p.get('question') and p.get('checks'),'Specify a part-specific question and check families for '+key)
  q={'detail':p['question']}
  for group in dict.fromkeys(['counterpart',*p['checks']]):
   require(group in rules,'Unknown review group '+group)
   q.update(rules[group])
  fails=period_failures(p,spec)+inventory_failures(spec)+coverage_failures(spec)+counterpart_failures(p,files)+fastener_failures(p)+artwork_failures(p,spec,lib)+seat_failures(p,spec,root)+socket_failures(p,spec,root)+moving_failures(p,spec,root)+cushion_failures(p,spec,root)+flat.get('',[])+flat.get(key,[])
  revision=signature([exports,p,q,[files[k] for k in images],spec.get('sources'),gaps])
  short=[t for t in fails+gaps if 'photograph' in t or 'photo' in t.lower() or 'Less detailed' in t or 'flat color' in t or 'scan' in t]
  tips=suggestions(p,lib,{spec['images'][k].get('library') for k in images}) if short else []
  parts.append(dict(p,questions=q,gaps=gaps,fails=fails,tips=tips,revision=revision))
 return dict(asset=spec['asset'],images=files,parts=parts,exports=exports,sources=spec.get('sources',[]))
def verdict(p,answers):
 record=answers.get(p['id'],{})
 if record and record.get('revision')!=p['revision']:return 'stale'
 if p['fails']:return 'failed'
 if p['gaps']:return 'blocked'
 checks=record.get('checks',{})
 if 'fix' in checks.values():return 'fix'
 if set(checks)!=set(p['questions']) or any(v!='yes' for v in checks.values()):return 'open'
 if not str(record.get('note','')).strip():return 'open'
 return 'reviewed'
def report(data,state,verbose=False):
 tally={};openparts=[];every=[x for x in (data['parts'][0]['fails']+data['parts'][0]['gaps'] if len(data['parts'])>1 else []) if all(x in p['fails']+p['gaps'] for p in data['parts'])]
 if verbose and every:print('WHOLE MODEL, counts against every part:');[print('  ',x) for x in every]
 for p in data['parts']:
  v=verdict(p,state);tally[v]=tally.get(v,0)+1
  if v!='reviewed':
   openparts.append(p['id'])
   if verbose:print(p['id'],v,' | '.join(x for x in p['fails']+p['gaps'] if x not in every) or p.get('finding','') or 'only the faults of the whole model')
 print(data['asset'],len(data['parts']),'items',sum(len(p['questions']) for p in data['parts']),'questions',tally)
 return not openparts
def save(path,state):
 tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(state,indent=2,ensure_ascii=False),encoding='utf8');os.replace(tmp,path)
def page(root,data,state):
 template=(HERE/'part_review.html').read_text(encoding='utf8')
 content=json.dumps([data,state],ensure_ascii=False).replace('<',r'\u003c')
 dest=root/'Inspect.html';dest.write_text(template.replace('/*REVIEW_DATA*/',content),encoding='utf8')
 return dest
def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('inventory',type=Path);parser.add_argument('command',choices=['build','status','ask','verify','suggest'],nargs='?',default='build')
 parser.add_argument('--answers',type=Path);parser.add_argument('--part');parser.add_argument('--open',action='store_true')
 a=parser.parse_args()
 path=a.inventory.resolve();d=compile_review(path);root=path.parent
 journal=a.answers or root/'answers.json'
 state=json.loads(journal.read_bytes()) if journal.exists() else {}
 require(isinstance(state,dict),'Review log must be a dictionary')
 if a.command=='suggest':
  lib=shelf();require(lib,'Photo and texture library not found at '+str(LIBRARY))
  for p in d['parts']:
   if a.part and p['id']!=a.part:continue
   print(p['id'],p['label'])
   for t in suggestions(p,lib,set()):print('  ',t)
  return
 if a.command in ('status','verify'):
  complete=report(d,state,True)
  if a.command=='verify' and not complete:sys.exit(2)
  return
 dest=page(root,d,state);print(dest)
 if a.part:require(a.part in [p['id'] for p in d['parts']],'Unknown part identifier')
 if a.open:webbrowser.open(dest.as_uri()+('#'+a.part if a.part else ''))
 if a.command=='ask':
  for p in d['parts']:
   if a.part and p['id']!=a.part:continue
   if not a.part and verdict(p,state)=='reviewed':continue
   print('\n',p['id'],p['label'],dest.as_uri()+'#'+p['id'])
   for k in p['views']:print(d['images'][k]['role'],d['images'][k]['file'])
   for reason in p['fails']:print('FAILED',reason)
   for reason in p['gaps']:print('BLOCKED',reason)
   for tip in p['tips']:print('HAVE   ',tip)
   if p.get('finding'):print(p['finding'])
   if verdict(p,state)=='stale':state.pop(p['id'])
   row=state.setdefault(p['id'],dict(revision=p['revision'],checks={},note=''))
   note=input('Visible evidence, discrepancies or remaining unknowns (q to stop) > ').strip()
   if note=='q':break
   if note:row['note']=note
   for k,question in p['questions'].items():
    print(question)
    while True:
     action=input('[y] yes, [f] fix, [u] unresolved, [s] skip, [q] save and stop > ').strip().lower()
     if action in ['y','f','u','s','q']:break
    if action in ['y','f','u']:row['checks'][k]={'y':'yes','f':'fix','u':'open'}[action]
    save(journal,state)
    if action=='q':
     page(root,d,state);return
  page(root,d,state)
 report(d,state)
if __name__=='__main__':main()
