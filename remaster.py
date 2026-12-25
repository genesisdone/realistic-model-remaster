"""Remaster game props, one command per step. Every step prints what it did and where it put it.

python remaster.py setup [--blender FILE] [--textures FOLDER]   find Blender, download the starter scans (about 450 MB), test everything
python remaster.py new NAME [--original FILE] [--scale S] [--turn DEGREES]   start props/NAME, with the old model measured and photographed
python remaster.py find WORDS          real photos and scanned textures that suit
python remaster.py photo FILE --source URL --object ".." --shows "a; b" --tags "x y" --view front   keep a reference photo
python remaster.py texture ID          download one ambientCG or Poly Haven texture set
python remaster.py have WORDS          fasteners, parts and finishes that were made already and can be reused
python remaster.py plan NAME           is the plan complete?
python remaster.py shape NAME [VIEWS]  build the plain grey shape of all four levels and take pictures (seconds)
python remaster.py build NAME [--draft] [--views a b]   shape, bake, paint, export four levels, check, take pictures
python remaster.py paint NAME [--draft]   the same without rebuilding the shape
python remaster.py part NAME "PART" ..   the texture run of one part: paints only that part, takes its picture alone, lays it beside its own photo and measures it. "all" for every part
python remaster.py check NAME          every check on the finished files
python remaster.py finish NAME [--keep]   the last step: every check once more, all its parts onto the list for reuse, then the leftovers of the build are deleted (--keep only lists them)
                                         and, if rules.json names a "hand_in" script, the finished model is handed in there with its build scripts and pictures
python remaster.py compare NAME [--earlier FILE]   original beside new, same camera and light
python remaster.py review NAME [build|status|verify]   part by part beside the real photos (guide/checks.md)
python remaster.py selftest            the checkers must still catch their wrong examples

NAME is a folder in props/, or a path such as examples/extinguisher."""
import argparse,json,os,shutil,subprocess,sys,time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT=Path(__file__).resolve().parent;KIT=ROOT/'kit';CHECKS=ROOT/'checks';sys.path.insert(0,str(KIT));import settings
PY=[sys.executable,'-X','utf8'];NOISE=('Blender ','Read prefs','Saved:','Fra:','Info:','Baking map','Time:','Deprecat','quit','use_nodes')
def say(*a):print(*a,flush=True)
def folder(name):
 for f in (ROOT/'props'/name,Path(name),ROOT/name):
  if (f/'model.json').is_file():return f.resolve()
 raise SystemExit(f'No model.json in props/{name} or {name}. Start one with: python remaster.py new {name}')
def config(f):return json.loads((f/'model.json').read_text(encoding='utf8'))
def blender(script,*args,cwd=ROOT,makes=None,env=None,quiet=False):
 """Runs one script in Blender. makes: a file it must write. A crash is tried once more: long GPU jobs sometimes lose the card for a moment."""
 b=settings.blender()
 if not b:raise SystemExit('Blender not found. Install it from blender.org, then: python remaster.py setup --blender "path to blender"')
 for t in (1,2):
  t0=time.time();r=subprocess.run([b,'-b','--python-exit-code','1','--python',str(KIT/script),'--',*map(str,args)],cwd=cwd,env={**os.environ,**(env or {})},capture_output=True,text=True,encoding='utf8',errors='replace')
  text=[l for l in (r.stdout+r.stderr).splitlines() if l.strip() and not l.startswith(NOISE) and not l[:3]=='00:' and 'WARN' not in l]
  if r.returncode==0 and (not makes or (Path(cwd)/makes).is_file() and (Path(cwd)/makes).stat().st_mtime>=t0-2):
   if not quiet:
    for l in text:
     if l.startswith(('LOD','SHEET','MODEL','ORIGINAL','  box','  BORROWED','  OTHER','  WRONG','PULLED','KEYS','DEVICE')):say('  ',l[:200])
   return text
  if any(w in l for l in text for w in ('SyntaxError','NameError','AssertionError','KeyError','TypeError','ValueError','IndexError','AttributeError')):break # a mistake in the model, a second try will not help
 say('\n'.join(text[-25:]));raise SystemExit(f'{script} failed')
def python(script,*args,cwd=ROOT,env=None):
 r=subprocess.run([*PY,str(script),*map(str,args)],cwd=cwd,env={**os.environ,'PYTHONPATH':os.pathsep.join([str(KIT),str(CHECKS)]),**(env or {})},capture_output=True,text=True,encoding='utf8',errors='replace');return r.returncode,(r.stdout+r.stderr).strip()
class step:
 def __init__(s,what):s.what=what
 def __enter__(s):s.t=time.time();say(s.what+' ...')
 def __exit__(s,*e):
  if not e[0]:say(f'   {time.time()-s.t:.0f} s')
def sheet(files,out,columns,width=620,labels=None):
 from PIL import Image,ImageDraw
 im=[]
 for f in files:a=Image.open(f).convert('RGB');a.thumbnail((width,width));im.append(a)
 rows=[im[i:i+columns] for i in range(0,len(im),columns)];H=[max(a.height for a in r)+22 for r in rows];S=Image.new('RGB',(width*columns,sum(H)),(28,29,31));d=ImageDraw.Draw(S);y=0
 for i,r in enumerate(rows):
  for j,a in enumerate(r):S.paste(a,(j*width+(width-a.width)//2,y+22));d.text((j*width+8,y+4),(labels or [Path(f).stem for f in files])[i*columns+j],fill=(235,235,230),font=settings.font(14))
  y+=H[i]
 S.save(out,quality=92);say('   picture:',out)
def shape(f,views=(),env=None):
 with step('Shape, four levels'):blender('clay.py',cwd=f,makes='art/clay3.npz',env=env)
 V=config(f)['views'];v=[q for q in views if q in V] or list(V)[:6]
 with step('Grey pictures'):blender('look.py','proof/shape.png',0,*v,cwd=f,makes='proof/shape.png');say('   picture:',f/'proof/shape.png')
def fetch(f):
 "Downloads the scans that this model's paint.py names and this computer does not have yet."
 import re
 known={r['id'] for r in json.loads((ROOT/'library/texture_catalog.json').read_text(encoding='utf8'))};have={i for i,r in settings.scans().items() if r['maps'] and all((Path(r['folder'])/m).is_file() for m in r['maps'].values())}
 want=[i for i in dict.fromkeys(settings.STARTER+re.findall(r"['\"]([\w-]+)['\"]",(f/'paint.py').read_text(encoding='utf8'))) if i in known and i not in have]
 for k,i in enumerate(want):
  with step(f'Scan {i} ({k+1} of {len(want)})'):
   code,t=python(ROOT/'library/library.py','get-texture',i)
   if code:raise SystemExit(f'Could not download {i}: '+t.splitlines()[-1])
def paint(f,draft,views):
 fetch(f)
 C=config(f);env={'REMASTER_SCALE':'.5'} if draft else {};N=C['name']
 for s in C['sheets']:
  for w in ('worn',) if draft else ('worn','clean'):
   with step(f'Paint {s}, {w}'):
    code,t=python(f/'paint.py',s,w,cwd=f,env=env)
    if code:say(t[-3000:]);raise SystemExit('paint.py failed')
 with step('Game files'):
  blender('make.py','game',cwd=f,makes=f'game/{N}_LOD3.glb',env=env)
  if not draft:blender('make.py','clean',0,cwd=f,env=env,quiet=True)
 if not draft and (f/'drawings.json').is_file():
  with step('Pictures of every part alone'):part_pictures(f)
 ok=check(f);v=[q for q in views if q in C['views']] or list(C['views'])
 with step('Pictures'):blender('scene.py','wear',0,'soft',*v,cwd=f,makes=f'proof/{v[-1]}_soft_wear0.png');sheet([f/f'proof/{q}_soft_wear0.png' for q in v],f/'proof/all.jpg',3,labels=v)
 say(f"{'All checks pass' if ok else 'Some checks FAILED, see above'}. Files: {f/'game'}");return ok
def part_pictures(f,want=(),textures=None):
 code,t=python(CHECKS/'paint_check.py','--list',f,*want)
 if code:say(t);raise SystemExit('No such part')
 blender('partshot.py',f,*([textures] if textures else []),cwd=f,quiet=True)
def part(f,want):
 "One part's own texture run. Nothing of the model changes until `paint`."
 P=[q['part'] for q in (json.loads((f/'drawings.json').read_text(encoding='utf8')) if (f/'drawings.json').is_file() else config(f) and json.loads((f/'plan.json').read_text(encoding='utf8')).get('drawings') or {}).get('parts',[]) if q.get('pieces')]
 want=P if want==['all'] else [p for p in P if p.lower() in [w.lower() for w in want]]
 if not want:say('Parts of this model:',', '.join(P));raise SystemExit('Name one or more of them, or all')
 if not next(iter(f.glob('game/*_LOD0.glb')),None) or not list(f.glob('art/*_on.npy')):raise SystemExit('The shape has to be baked first: python remaster.py build '+f.name+' --draft')
 t=f/'art/parts';shutil.rmtree(t,ignore_errors=True);fetch(f)
 with step('Paint '+', '.join(want)):
  code,o=python(f/'paint.py','--part',t,*want,cwd=f)
  if code:say(o[-3000:]);raise SystemExit('paint.py failed')
 with step('Pictures of each part alone'):part_pictures(f,want,t)
 code,o=python(CHECKS/'paint_check.py',f,*want);say(o)
 for w in want:say('   photo | part | part turned:',f/'proof/paint'/(''.join(c if c.isalnum() else ' ' for c in w.lower()).strip().replace(' ','_')+'.jpg'))
 return not code
def build(f,draft,views):
 # nothing is shaped before the drawings, the parts list and every joint are worked out
 if not any((f/'game').glob('*_LOD0.glb')):
  code,o=python(CHECKS/'drawings_check.py','--plan',f)
  if code and 'parts list comes first' in o:say(o);raise SystemExit('Start with the parts list. Nothing else is looked up or shaped before it (see guide/plan.md, step 1).')
  c2,o2=python(CHECKS/'detail_check.py','--plan',f);c3,o3=python(CHECKS/'match_check.py','--plan',f);c4,o4=python(CHECKS/'paint_check.py','--plan',f);c5,o5=python(CHECKS/'size_check.py','--plan',f);c6,o6=python(CHECKS/'form_check.py','--plan',f);code=code or c2 or c3 or c4 or c5 or c6
  if code:say(o,o2,o3,o4,o5,o6);raise SystemExit('Plan first: write down the drawings, the parts, their published sizes and how each one joins its neighbours (see guide/plan.md), then build.')
 env={'REMASTER_SCALE':'.5'} if draft else {};t=time.time();shape(f,views,env)
 with step('Bake places, directions and shading'):blender('bake.py',cwd=f,makes=f"art/{list(config(f)['sheets'])[-1]}_on.npy",env=env)
 ok=paint(f,draft,views);say(f'Finished in {time.time()-t:.0f} s');return ok
def check(f):
 C=config(f);N=C['name'];g=[f/f'game/{N}_LOD{l}.glb' for l in range(4)];c=f/'checks';c.mkdir(exist_ok=True)
 if not g[0].is_file():raise SystemExit('Nothing to check yet. Run: python remaster.py build '+f.name)
 J=[('surface','surface_check.py',[g[0],f/'model.json'],'no flat color'),('fit','fit_check.py',[g[0],f/'fit.json'],'pieces fit, nothing floats or flickers'),('triangles','topology_check.py',g+(['--class',C['class']] if C.get('class') else []),'triangle use'),('curves','facet_check.py',[g[0],f/'fit.json'],'curves are curves'),('cables and print','connect_check.py',[g[0],f/'fit.json'],'cables sit in their sockets, print has a reason and stays clear of hardware')]
 if list(f.glob('art/*_on.npy')):J.append(('unpainted','unpainted_check.py',[f],'no level shows bare texture'))
 if (f/'art/pieces.json').is_file():J.append(('pieces','pieces_check.py',[f],'far levels keep every piece'))
 J.append(('fasteners','fastener_check.py',[f],'every screw, bolt and nut is a real one, with its real size'))
 J.append(('assembly','assembly_check.py',[f],'bolts sit whole and can be reached, no cut pipe ends, nothing through glass, a real photo for every piece'))
 J.append(('drawings','drawings_check.py',[f],"built from blueprints and the maker's parts list, every part there or explained"))
 J.append(('real sizes','size_check.py',[f],'every size comes from a drawing, manual or catalogue, and the model measures the same'))
 J.append(('detail','detail_check.py',[f],'handles, switches, speakers and the like have what their close-ups show'))
 J.append(('nothing skipped','listed_check.py',[f],'everything that moves, glows, cushions or plugs is on its list and measured, marks lie whole'))
 J.append(('photo match','match_check.py',[f],'every part has its own photo and measures like it: outline, sizes, gaps, what is level, proud or sunk'))
 J.append(('round shapes','form_check.py',[f],'cast, forged, moulded and pressed parts are as round as the real ones, not put together from boxes'))
 J.append(('outline','pose_check.py',[f],"every part lies on its photo's outline when it is seen through the photo's own camera"))
 J.append(('texture runs','paint_check.py',[f],'every part has its own finish, and it looks like its own photo'))
 J.append(('far levels','far_check.py',[g[0],f/'fit.json'],'far levels show what the closest one shows'))
 if (f/'art/islands.json').is_file():J.append(('joins','join_check.py',[f],'the pattern runs on where two texture pieces meet'))
 J+=[(n,s,[g[0],f/k],w) for n,s,k,w in (('raised marks','seat_check.py','seat.json','symbols stand clear'),('sockets','socket_check.py','sockets.json','ports have the real outline and depth')) if (f/k).is_file()]
 if (f/'prints.json').is_file():q=json.loads((f/'prints.json').read_text(encoding='utf8'));p=c/'prints_list.json';p.write_text(json.dumps(q['list']));J.append(('print','print_check.py',[f/q['picture'],p],'words can be read'))
 say('Checks ...');good=True
 with ThreadPoolExecutor(3) as pool:R=list(pool.map(lambda j:python(CHECKS/j[1],*j[2],cwd=f),J))
 for (n,_,_,what),(code,t) in zip(J,R):
  (c/(n.replace(' ','_')+'.txt')).write_text(t,encoding='utf8');good&=not code;say(f"   {'ok  ' if not code else 'FAIL'} {n}: {what}")
  if code:say('\n'.join('        '+l[:220] for l in t.splitlines()[-12:]))
 return good
def finish(f,keep):
 import finish_check
 ok=finish_check.finish(f,not keep,lambda d,n:[] if check(f) and on_list(f) else ['a check'])
 return ok and (keep or hand_in(f))
def on_list(f):
 "A model is only finished when all it is made of stands on the parts list, so that the next one can reuse it."
 c,t=python(ROOT/'library/parts_list.py','enter',f);say('   '+t.strip());return not c
def hand_in(f):
 "A shared project can take finished models by script: its path stands in rules.json as hand_in. It gets the prop folder and whatever that model needs, from model.json."
 h=json.loads((ROOT/'rules.json').read_text(encoding='utf8')).get('hand_in') if (ROOT/'rules.json').is_file() else None
 if not h:return True
 h=(ROOT/h).resolve()
 if not h.is_file():say(f'rules.json names {h} to hand the model in, but it is not there');return False
 say('Handing in ...');return subprocess.run([*PY,str(h),str(f),*map(str,config(f).get('hand_in',[]))],cwd=h.parent).returncode==0
def compare(f,earlier=None):
 N=config(f)['name'];M={};o=f/'original/original.glb'
 if o.is_file():M['original']=o
 if earlier:M['earlier']=Path(earlier).resolve()
 M['new']=f/f'game/{N}_LOD0.glb'
 if len(M)<2:raise SystemExit('No original to compare with. Give one to: python remaster.py new NAME --original FILE')
 with step('Same camera and light for '+', '.join(M)):blender('views.py',f/'compare',*[f'{k}={v}' for k,v in M.items()],makes=f/'compare/new_underside.png')
 S=('front','back','left','right','top','underside');sheet([f/f'compare/{k}_{s}.png' for s in S for k in M],f/'compare/compare.jpg',len(M),labels=[f'{k}, {s}' for s in S for k in M])
def new(a):
 f=ROOT/'props'/a.name
 if (f/'model.json').exists():raise SystemExit(f'{f} exists already')
 if not a.name.replace('-','').replace('_','').isalnum():raise SystemExit('Use letters, numbers, - and _ in the name')
 shutil.copytree(ROOT/'templates/model',f,dirs_exist_ok=True);n=''.join(w.capitalize() for w in a.name.replace('_','-').split('-'))
 for q in ('model.json','plan.json'):p=f/q;p.write_text(p.read_text(encoding='utf8').replace('NAME_HERE',n).replace('SLUG_HERE',a.name),encoding='utf8')
 if a.original:measure(f,a)
 say('Started',f);say('Next: fill in plan.json (guide/plan.md), then: python remaster.py plan',a.name)
def measure(f,a):
 with step('Measure and photograph the original'):blender('original.py',Path(a.original).resolve(),f/'original',a.scale,a.turn,makes=f/'original/info.json')
 S=('front','back','left','right','top','underside');sheet([f/f'original/original_{s}.png' for s in S],f/'original/sheet.jpg',3)
 p=f/'plan.json'
 if p.is_file(): # what was measured goes into the plan, unless it is filled in already
  d=json.loads(p.read_text(encoding='utf8'));i=json.loads((f/'original/info.json').read_text(encoding='utf8'));o=d.setdefault('original',{});d['file']=d.get('file') or i['file']
  if not o.get('size_mm'):o['size_mm'],o['triangles']=i['size_mm'],i['triangles'];p.write_text(json.dumps(d,indent=1,ensure_ascii=False)+'\n',encoding='utf8')
def start_review(f):
 "Writes shown.json as far as the plan and the settings can fill it. Which picture shows which part has to be looked up by eye."
 C=config(f);d=json.loads((f/'plan.json').read_text(encoding='utf8'));P=[q['id'] for k in ('parts','fasteners','marks') for q in d.get(k) or []];M=d.get('materials') or []
 if not P:raise SystemExit('The review follows the plan, and plan.json has no parts yet')
 w=[dict(what=q['what'],where=q['where']) for m in M for q in m['wear']]
 S=dict(asset=C['name'],exports=[f"game/{C['name']}_LOD0.glb"],original=d['original']['pictures'],proof='proof/{}_soft_wear0.png',views={i:[] for i in P},
  materials={s:dict(**(lambda q:q if isinstance(q,dict) else dict(finish=q))(C.get('finish',{}).get(s,'textured')),scan=list(dict.fromkeys(q for m in M for q in m['scan'])),wear=dict(clean=f'Clean/maps/{s}_BaseColor.png',marks=w),parts=[q['id'] for q in d['parts']]) for s in C['sheets']},modeled={},checks={},add={},coverage={})
 (f/'shown.json').write_text(json.dumps(S,indent=1,ensure_ascii=False)+'\n',encoding='utf8')
 say('Wrote',f/'shown.json');say('Open the pictures in proof/ and fill in "views": for each part, the names of the pictures that show it. Pictures:',', '.join(C['views']));say('With several texture sheets, keep only the parts, scans and wear that belong to each. Then run this again.')
def selftest():
 J=['test_part_review.py','plan_check.py --test','facet_check.py --test','print_check.py --test','topology_check.py --test','connect_check.py --test','unpainted_check.py --test','finish_check.py --test','fastener_check.py --test','assembly_check.py --test','drawings_check.py --test','paint_check.py --test','detail_check.py --test','form_check.py --test','size_check.py --test','match_check.py --test','pose_check.py --test','../kit/lettering.py --test','listed_check.py --test','../library/parts_list.py --test','../library/parts_list.py check','far_check.py --test','surface_check.py --test','join_check.py --test'];ok=True
 with ThreadPoolExecutor(3) as pool:
  for j,(code,t) in zip(J,pool.map(lambda j:python(CHECKS/j.split()[0],*j.split()[1:]),J)):ok&=not code;say('   ok  ' if not code else '   FAIL',([l for l in t.splitlines() if l.strip() and 'WARN' not in l] or [''])[-1][:150]);code and say(t[-1500:])
 return ok
def setup(a):
 say('Python',sys.version.split()[0]);missing=[]
 for m,p in (('numpy','numpy'),('scipy','scipy'),('cv2','opencv-python'),('PIL','pillow')):
  try:__import__(m)
  except ImportError:missing.append(p)
 if missing:raise SystemExit('Missing: '+', '.join(missing)+f'\nRun: "{sys.executable}" -m pip install -r requirements.txt')
 if a.blender:settings.save(blender=str(Path(a.blender).resolve()))
 if a.textures:settings.save(textures=str(Path(a.textures).resolve()))
 b=settings.blender()
 if not b:raise SystemExit('Blender not found. Install Blender 5 from blender.org, or give its place: python remaster.py setup --blender "path to blender"')
 settings.save(blender=b);v=subprocess.run([b,'--version'],capture_output=True,text=True).stdout.splitlines()[0];say(v,'at',b)
 if int(v.split()[1].split('.')[0])<5:say('   These tools were made and tested with Blender 5.2. Older ones may not work.')
 blender('device_test.py');say('Scans in',settings.textures())
 if not a.no_textures:
  r=subprocess.run([*PY,str(ROOT/'library/library.py'),'starter'])
  if r.returncode:raise SystemExit('A download failed. Run setup again, it goes on where it stopped.')
 say('Checkers:');ok=selftest();say('Ready. Try: python remaster.py build examples/extinguisher' if ok else 'A checker does not work here');return ok
def main():
 sys.stdout.reconfigure(encoding='utf8')
 if len(sys.argv)>1 and sys.argv[1] in ('find','photo','texture'):
  c={'find':'find','photo':'add-photo','texture':'get-texture'}[sys.argv[1]];sys.exit(subprocess.run([*PY,str(ROOT/'library/library.py'),c,*sys.argv[2:]]).returncode)
 if len(sys.argv)>1 and sys.argv[1]=='have':sys.exit(subprocess.run([*PY,str(ROOT/'library/parts_list.py'),'find',*sys.argv[2:]]).returncode)
 if len(sys.argv)<2:sys.argv.append('--help')
 p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter);s=p.add_subparsers(dest='c',required=True,metavar='COMMAND')
 q=s.add_parser('setup');q.add_argument('--blender');q.add_argument('--textures');q.add_argument('--no-textures',action='store_true')
 q=s.add_parser('new');q.add_argument('name');q.add_argument('--original')
 r=s.add_parser('measure');r.add_argument('name');r.add_argument('original')
 for x in (q,r):x.add_argument('--scale',type=float,default=1.);x.add_argument('--turn',type=float,default=0.)
 s.add_parser('plan').add_argument('name');q=s.add_parser('shape');q.add_argument('name');q.add_argument('views',nargs='*')
 for n in ('build','paint'):q=s.add_parser(n);q.add_argument('name');q.add_argument('--draft',action='store_true');q.add_argument('--views',nargs='*',default=[])
 q=s.add_parser('part');q.add_argument('name');q.add_argument('parts',nargs='+')
 s.add_parser('check').add_argument('name');q=s.add_parser('finish');q.add_argument('name');q.add_argument('--keep',action='store_true');q=s.add_parser('compare');q.add_argument('name');q.add_argument('--earlier')
 q=s.add_parser('review');q.add_argument('name');q.add_argument('do',nargs='?',default='build',choices=['build','status','verify','suggest']);s.add_parser('selftest');a=p.parse_args()
 if a.c=='setup':ok=setup(a)
 elif a.c=='new':ok=new(a) is None
 elif a.c=='selftest':ok=selftest()
 else:
  f=folder(a.name);ok=True
  if a.c=='measure':measure(f,a)
  elif a.c=='plan':
   code,t=python(CHECKS/'plan_check.py',f/'plan.json');say(t);ok=not code
   say(python(ROOT/'library/parts_list.py','suggest',f/'plan.json')[1].strip())
  elif a.c=='shape':shape(f,a.views)
  elif a.c=='build':ok=build(f,a.draft,a.views)
  elif a.c=='part':ok=part(f,a.parts)
  elif a.c=='paint':ok=paint(f,a.draft,a.views)
  elif a.c=='check':ok=check(f)
  elif a.c=='finish':sys.path.insert(0,str(CHECKS));ok=finish(f,a.keep)
  elif a.c=='compare':compare(f,a.earlier)
  elif a.c=='review':
   if not (f/'shown.json').is_file() and not (f/'review.json').is_file():start_review(f);sys.exit(1)
   if (f/'shown.json').is_file() and not (f/'review.json').is_file():
    code,t=python(CHECKS/'from_plan.py',f/'plan.json',f);say(t)
    if code:sys.exit(1)
   code,t=python(CHECKS/'part_review.py',f/'review.json',a.do);say(t);ok=not code
 sys.exit(not ok)
if __name__=='__main__':main()
