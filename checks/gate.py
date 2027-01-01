"""The one gate. Every model of every kind goes through it, and nobody chooses which checks it gets.
python gate.py MODEL_FOLDER ...            before shaping: every planning check there is, and the photo sheet proof/parts_sheet.jpg
python gate.py --final MODEL_FOLDER ...    the finished model: the gate above and every other check there is
python gate.py --shape MODEL_FOLDER        the unpainted model (a folder with its four levels): every check that needs no paint; which ones wait is fixed below, for all models alike
python gate.py --require MODEL_FOLDER      what shaping, baking, painting and exporting call first: stops them unless the gate was passed with the list, the photos and the checks as they are now
python gate.py --test
Which checks run is read from this folder, not from a list somebody keeps: every *_check.py that knows --plan runs before shaping, every *_check.py runs at the end. One that is in no group stops the gate.
It has no option to leave a check out. A check that did not run, crashed or said nothing counts as failed.
A project puts its own limits in a rules.json in the model's folder or above it: "sold_before" (year), "library" (folder of its photos and lists)."""
import sys,json,os,re,hashlib,subprocess,tempfile,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from photo import shot
NEED=('drawings_check.py','detail_check.py','match_check.py','size_check.py','paint_check.py','form_check.py','hidden_check.py','relief_check.py') # must be there and know --plan
FILES=('drawings.json','fasteners.json','model.json')
ELSE={'plan_check.py':'run on plan.json by the gate','finish_check.py':'calls this gate','full_check.py':'run by the gate, sorts everything part by part','light_check.py':'run by the gate on the finished files'}
PAINTED=('unpainted_check.py','join_check.py','surface_check.py','print_check.py','paint_check.py') # nothing to measure before the paint is on
def planning():return [f.name for f in sorted(HERE.glob('*_check.py')) if "'--plan'" in f.read_text(encoding='utf8') and f.name not in ELSE]
def load(f):
 try:return json.loads(Path(f).read_text(encoding='utf8'))
 except (OSError,ValueError):return None
def project(d):
 "Year limit and library of the project the model belongs to."
 for q in(Path(d),*Path(d).parents):
  r=load(q/'rules.json')
  if r is not None and 'sold_before' in r:e={'REMASTER_RULES':str(q/'rules.json')};return {**e,**({'PROP_LIBRARY':str((q/r['library']).resolve())} if r.get('library') else {})}
 return {}
def go(script,*a,cwd=None,env=None):
 r=subprocess.run([sys.executable,'-X','utf8',str(HERE/script),*map(str,a)],cwd=cwd,env={**os.environ,'PYTHONPATH':os.pathsep.join([str(HERE.parent/'kit'),str(HERE)]),'PYTHONIOENCODING':'utf-8',**(env or {})},capture_output=True,text=True,encoding='utf8',errors='replace');t=(r.stdout+r.stderr).strip()
 return bool(r.returncode) or not t or 'Traceback (most recent' in t,t or 'said nothing: it did not run'
def photos(d,J):
 o=set()
 for q in (J or {}).get('parts',[]):
  p=q.get('own_photo') or {};m=q.get('match') if isinstance(q.get('match'),dict) else {}
  for v in(p.get('crop_of'),p.get('file'),m.get('photo'),*m.get('pose_photos',[]),(q.get('relief') or {}).get('photo')):
   for f in(Path(str(v)),d/str(v)) if v else ():
    if f.is_file():o.add(f);break
 return sorted(o)
def plan_file(d):
 m=load(d/'model.json') or {}
 return next((Path(p) for p in(m.get('plan'),d/'plan.json') if p and Path(p).is_file()),None)
def key(d):
 "Changes with the list, the photos and the checks themselves."
 h=hashlib.sha256();F=[d/f for f in FILES if f!='model.json']+[plan_file(d)];m=load(d/'model.json') or {};h.update(json.dumps({k:m.get(k) for k in('name','class','plan','gun','bake')},sort_keys=True).encode())
 for f in F:h.update(f.read_bytes() if f and f.is_file() else b'-')
 for f in photos(d,load(d/'drawings.json')):h.update(f'{f.name}{f.stat().st_size}'.encode())
 for f in sorted(HERE.glob('*.py')):h.update(f.read_bytes())
 return h.hexdigest()
def before(d,say=print):
 "Everything that can be known before the first shape. -> {check: [complaints]}"
 d=Path(d).resolve();J=load(d/'drawings.json');E=project(d);R={};miss=[f for f in FILES if not (d/f).is_file()];C=planning()
 R['files']=[f'{f} is missing' for f in miss]+[f'{c} is gone from the checks or no longer knows --plan' for c in NEED if c not in C]
 p=plan_file(d)
 if not p:R['plan_check']=['no plan.json: model.json names none (plan)']
 else:
  b,t=go('plan_check.py',p,env=E);R['plan_check']=t.splitlines() if b else []
  c=(load(p) or {}).get('counterpart') or {};r=subprocess.run([sys.executable,'-X','utf8','-c','import sys,json,period;print("\\n".join(period.faults(json.loads(sys.stdin.read()))))'],input=json.dumps(c.get('period')),env={**os.environ,**E,'PYTHONPATH':str(HERE),'PYTHONIOENCODING':'utf-8'},capture_output=True,text=True,encoding='utf8');R['period']=[l for l in (r.stdout+r.stderr).splitlines() if l.strip()]
 with ThreadPoolExecutor(3) as X:
  for c,(b,t) in zip(C,X.map(lambda c:go(c,'--plan',d,env=E),C)):R[c[:-3]]=[l for l in t.splitlines() if l.strip()] if b else []
 (d/'checks').mkdir(exist_ok=True);(d/'checks/gate_plan.json').write_text(json.dumps(dict(key=key(d),ok=not any(R.values()),when=time.strftime('%Y-%m-%d %H:%M'),checks=list(R),bad=R),indent=1,ensure_ascii=False),encoding='utf8')
 if J:sheet(d,J,R)
 return R
def sheet(d,J,R):
 "One picture with every part, its number and its own photo. Red: only a piece of a bigger picture, or a complaint about it. This is what the user sees before anything is shaped."
 from PIL import Image,ImageDraw,ImageFont
 import textwrap
 try:F=[ImageFont.truetype('arial.ttf',k) for k in(19,15)]
 except OSError:F=[ImageFont.load_default()]*2
 P=J.get('parts',[]);W,H,n=370,410,5;S=Image.new('RGB',(W*n,H*-(-len(P)//n)+64),(24,25,27));D=ImageDraw.Draw(S);own=0
 for i,q in enumerate(P):
  x,y=i%n*W,i//n*H+64;o=q.get('own_photo') or {};m=q.get('match') if isinstance(q.get('match'),dict) else {};w=q.get('part','?');bad=[l for k in('match_check','detail_check','size_check','drawings_check','paint_check','form_check','hidden_check','relief_check') for l in R.get(k,[]) if re.search(rf'(^|[ ,]){re.escape(w)}[:,]',l)]
  f=next((g for v in(o.get('crop_of'),o.get('file'),m.get('photo')) if v for g in(Path(str(v)),d/str(v)) if g.is_file()),None);b=o.get('box') or (m.get('box') if f and Path(str(m.get('photo',''))).name==f.name else None);gone=not q.get('pieces')
  sh=o.get('shown') if isinstance(o.get('shown'),dict) else {};part_seen=sh['share'] if isinstance(sh.get('share'),(int,float)) else 1.
  why=f"not built: {q.get('left_out','no reason given')}" if gone else f"no photo: {m['hidden']}" if m.get('hidden') else f"same as {m['same_as']}" if m.get('same_as') else 'NO PHOTO' if not f else f"THE PHOTO SHOWS ONLY {part_seen:.0%} OF IT" if part_seen<.8 else 'photo of this part alone' if o.get('alone') is True else 'ONLY A PIECE OF A BIGGER PICTURE' if o.get('alone') is False else 'NOT SAID WHETHER IT SHOWS THE PART ALONE'
  c=(110,112,116) if gone else (214,170,60) if m.get('hidden') else (92,176,104) if not bad and (o.get('alone') is True and part_seen>=.8 or m.get('same_as')) else (222,72,62);own+=c==(92,176,104)
  if o.get('agreed') and not gone:why='agreed: '+str((o.get('agreed') or {}).get('words',''));c=(214,170,60)
  if f and not gone:
   g=Image.fromarray(shot(f)[...,::-1])
   if b and len(b)==4:g=g.crop(tuple(int(v) for v in b))
   g.thumbnail((W-24,250)) if max(g.size)>W-24 or g.height>250 else None
   if g.width<W-24 and g.height<250:k=min((W-24)/g.width,250/g.height,3.);g=g.resize((max(1,int(g.width*k)),max(1,int(g.height*k))))
   S.paste(g,(x+(W-g.width)//2,y+8+(250-g.height)//2))
  D.rectangle((x+4,y+2,x+W-5,y+H-6),outline=c,width=4);D.text((x+14,y+264),w[:36],font=F[0],fill=(238,238,234));D.text((x+14,y+288),('number '+str(q.get('number','not given')))[:46],font=F[1],fill=(176,178,182))
  for k,l in enumerate(textwrap.wrap(why,34 if why.isupper() else 44)[:2]):D.text((x+14,y+308+17*k),l,font=F[1],fill=c)
  for k,l in enumerate(textwrap.wrap(bad[0].split(': ',1)[-1],44)[:3] if bad else []):D.text((x+14,y+344+17*k),l,font=F[1],fill=(200,160,150))
 b=sum(bool(q.get('pieces')) for q in P);D.text((14,18),f"{(load(d/'model.json') or {}).get('name',d.name)}: {b} parts to build, {own} with a photo of their own and nothing open",font=F[0],fill=(240,240,236));(d/'proof').mkdir(exist_ok=True);S.save(d/'proof/parts_sheet.jpg',quality=88)
def after(d,bare=False):
 "Every check on the finished files. What is in the folder runs; what did not run has failed."
 import run_checks as RC
 d=Path(d).resolve();E=project(d);os.environ.update(E);R={};N=(load(d/'model.json') or {}).get('name','');g=d/f'game/{N}_LOD0.glb'
 if not g.is_file():return {'files':[f'{g.name} is not built']}
 J=[j for j in RC.jobs(d,'all') if not(bare and j[1] in PAINTED)];O=RC.run(d,'all',only=J);ran={j[1] for j in J}
 for k,(b,t,_) in O.items():R[k]=[l for l in t.splitlines() if l.strip()] or ['said nothing: it did not run'] if b or not t.strip() else []
 if 'connect_check.py' not in ran:b,t=go('connect_check.py',g,d/'fit.json',cwd=d,env=E);R['connect']=t.splitlines() if b else [];ran.add('connect_check.py')
 from travel_check import gun
 text=(d/'paint.py').read_text(encoding='utf8',errors='replace') if (d/'paint.py').is_file() else ''
 idle={'travel_check.py':'' if gun(d) else 'nothing on it travels (no fit.json travel, no gun)','gun_check.py':'' if gun(d) else 'not a gun','seat_check.py':'its marks are measured by listed_check','socket_check.py':'its sockets are asked for by listed_check','print_check.py':'' if re.search(r'\b(letters|stamp|wordmark|ImageDraw)\b',text) else 'nothing is printed on it'}
 for c in sorted(HERE.glob('*_check.py')):
  if c.name in ran or c.name in ELSE or bare and c.name in PAINTED:continue
  why=idle.get(c.name)
  if not why:R[c.stem]=[{'print_check.py':'words are painted on it, but prints.json does not list them: nobody checked that they can be read','unpainted_check.py':'art/*_on.npy is missing: bake it again, then check','pieces_check.py':'art/pieces.json is missing: build the shape again','join_check.py':'art/islands.json is missing: build the shape again'}.get(c.name,'this check exists and was not run')]
 if bare: # nothing glows before it is painted
  R['fit']=[l for l in R.get('fit',[]) if 'does not glow, and it should' not in l]
  if not [l for l in R['fit'] if l.strip() and not l.strip().startswith(('ok','class','LOD0 ')) and not l.endswith('| ok') and 'flat-waste' not in l]:R['fit']=[]
 for c in() if bare else('light_check.py','full_check.py'):b,t=go(c,d,'--fast',cwd=d,env=E);R[c[:-3]]=[l for l in t.splitlines() if l.strip()][-14:] if b else []
 (d/'checks/gate_final.json').write_text(json.dumps(dict(ok=not any(R.values()),bare=bare,when=time.strftime('%Y-%m-%d %H:%M'),checks=list(R),bad={k:v for k,v in R.items() if v}),indent=1,ensure_ascii=False),encoding='utf8')
 return R
def show(d,R,what,lines=6,say=print):
 bad={k:v for k,v in R.items() if v};say(f"{'GATE OPEN' if not bad else 'GATE CLOSED'} {Path(d).parent.name}/{Path(d).name}, {what}: {len(R)} checks ran, {len(bad)} failed")
 for q in (load(Path(d)/'drawings.json') or {}).get('parts',[]):
  a=(q.get('own_photo') or {}).get('agreed')
  if a:say(f"  without a photo of its own, by agreement: {q.get('part')} ({a.get('when') if isinstance(a,dict) else '?'}: \"{a.get('words') if isinstance(a,dict) else a}\")")
 for k,v in R.items():
  if v:
   say(f'  {k}: {len(v)} open')
   for l in v[:lines]:say('     '+l[:230])
 return not bad
def passed(d):
 "For scripts inside Blender: was the gate passed with everything as it is now? Runs nothing."
 g=load(Path(d)/'checks/gate_plan.json') or {};return bool(g.get('ok')) and g.get('key')==key(Path(d).resolve())
def need(d):
 d=Path(d).resolve();g=load(d/'checks/gate_plan.json') or {}
 if g.get('key')!=key(d):before(d);g=load(d/'checks/gate_plan.json') or {}
 if g.get('ok'):return True
 n=sum(map(len,(g.get('bad') or {}).values()));print(f"ERROR: GATE CLOSED for {d.parent.name}/{d.name}: {n} points open in {', '.join(k for k,v in (g.get('bad') or {}).items() if v)}. Nothing is shaped, baked, painted or exported before the parts list, the sizes and a photo of every part by itself are there. See checks/gate_plan.json and proof/parts_sheet.jpg");return False
def test():
 import shutil
 have={f.name for f in HERE.glob('*_check.py')};assert set(NEED)<=set(planning()),set(NEED)-set(planning())
 import run_checks as RC;src=(HERE/'run_checks.py').read_text(encoding='utf8')+Path(__file__).read_text(encoding='utf8');lost=[c for c in sorted(have) if c not in ELSE and f"'{c}'" not in src];assert not lost,('checks nobody runs',lost)
 with tempfile.TemporaryDirectory() as t:
  d=Path(t)/'Thing/R1';d.mkdir(parents=True);assert not need(d),'an empty folder';(d/'model.json').write_text('{"name":"Thing"}');(d/'drawings.json').write_text('{"documents":[],"parts":[{"part":"dial","pieces":["dial"]}]}');(d/'fasteners.json').write_text('[]');assert not need(d),'a part without a photo';R=load(d/'checks/gate_plan.json');assert {c[:-3] for c in planning()}<=set(R['checks']),'every planning check ran'
  assert (d/'proof/parts_sheet.jpg').is_file();g=d/'checks/gate_plan.json';J=load(g);J['ok']=True;g.write_text(json.dumps(J));assert need(d),'a pass counts while nothing changed';(d/'drawings.json').write_text('{"documents":[],"parts":[{"part":"dial","pieces":["dial","knob"]}]}');assert not need(d),'a changed list asks again'
  assert after(d).get('files'),'nothing built'
 print(f'gate: {len(planning())} planning checks and {len(have)-len(ELSE)} final checks all have a place; an empty folder, a part without a photo and a list changed afterwards are stopped')
if __name__=='__main__':
 sys.stdout.reconfigure(encoding='utf8');a=sys.argv[1:];D=[q for q in a if not q.startswith('--')];odd=[q for q in a if q.startswith('--') and q not in('--test','--final','--require','--shape')]
 if odd:sys.exit(f"{' '.join(odd)}: the gate has no such option. No check can be left out.")
 if a==['--test']:test()
 elif not D:print(__doc__)
 elif '--require' in a:sys.exit(not all([need(d) for d in D]))
 else:
  ok=True
  for d in D:
   if '--shape' in a:ok&=show(d,after(d,True),'shape, before paint');continue
   R=before(d);ok&=show(d,R,'before shaping')
   if '--final' in a:ok&=show(d,after(d),'finished model')
  sys.exit(not ok)
