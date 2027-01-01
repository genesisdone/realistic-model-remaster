"""The list of all checks, shared by light_check.py, full_check.py and remaster.py. By itself it only runs its own test (--test).
LIGHT needs only the finished files: does it look right and is everything where it belongs?
REAL needs the photos, the parts list and the sizes: is every part like the real one?"""
import json,os,subprocess,sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE=Path(__file__).resolve().parent
def config(f):return json.loads((Path(f)/'model.json').read_text(encoding='utf8'))
def python(script,*args,cwd=None,env=None):
 r=subprocess.run([sys.executable,'-X','utf8',str(script),*map(str,args)],cwd=cwd,env={**os.environ,'PYTHONPATH':os.pathsep.join([str(HERE.parent/'kit'),str(HERE)]),'PYTHONIOENCODING':'utf-8',**(env or {})},capture_output=True,text=True,encoding='utf8',errors='replace');return r.returncode,(r.stdout+r.stderr).strip()
def jobs(f,kind='all'):
 "[(name, script, arguments, what a pass means)] for one model folder"
 f=Path(f);C=config(f);N=C['name'];g=[f/f'game/{N}_LOD{l}.glb' for l in range(4)];c=f/'checks';J=[]
 if kind in('all','light'):
  notes=next((f/k for k in('model.json','fit.json') if (f/k).is_file() and 'finish' in json.loads((f/k).read_text(encoding='utf8'))),None)
  if notes is None and (f/'review.json').is_file(): # older models describe their materials there
   m=json.loads((f/'review.json').read_text(encoding='utf8')).get('materials',{});c.mkdir(exist_ok=True);notes=c/'finish.json';notes.write_text(json.dumps(dict(finish={k:{'plain':v['plain']} if v.get('plain') else v.get('finish','textured') for k,v in m.items()})),encoding='utf8')
  notes=notes or f/'model.json'
  J=[('surface','surface_check.py',[g[0],notes],'no flat color'),('fit','fit_check.py',[g[0],f/'fit.json'],'pieces fit, nothing floats or flickers'),('triangles','topology_check.py',g+(['--class',C['class']] if C.get('class') else []),'triangle use'),('curves','facet_check.py',[g[0],f/'fit.json'],'curves are curves'),('round holes','round_check.py',[g[0],f/'fit.json'],'holes, bosses and rims are round with even sides, equal ones alike'),('cables and print','connect_check.py',[g[0],f/'fit.json'],'cables sit in their sockets, print has a reason and stays clear of hardware')]
  if list(f.glob('art/*_on.npy')):J.append(('unpainted','unpainted_check.py',[f],'no level shows bare texture'))
  if (f/'art/pieces.json').is_file():J.append(('pieces','pieces_check.py',[f],'far levels keep every piece'))
  J.append(('far levels','far_check.py',[g[0],f/'fit.json'],'far levels show what the closest one shows'))
  if (f/'art/islands.json').is_file():J.append(('joins','join_check.py',[f],'the pattern runs on where two texture pieces meet'))
  J+=[(n,s,[g[0],f/k],w) for n,s,k,w in (('raised marks','seat_check.py','seat.json','symbols stand clear'),('sockets','socket_check.py','sockets.json','ports have the real outline and depth')) if (f/k).is_file()]
  if (f/'prints.json').is_file():q=json.loads((f/'prints.json').read_text(encoding='utf8'));c.mkdir(exist_ok=True);p=c/'prints_list.json';p.write_text(json.dumps(q['list']));J.append(('print','print_check.py',[f/q['picture'],p,f],'words can be read'))
 if kind in('all','real'):
  J+=[(n,s,[f],w) for n,s,w in(
   ('out of sight','hidden_check.py','only what can be seen is modelled: no piece, end or back that no side of the model shows'),
   ('see-through','through_check.py','nobody can look right through it: no end, back or underside is missing where a side of the model shows it, at any level'),
   ('fasteners','fastener_check.py','every screw, bolt and nut is a real one, with its real size'),
   ('assembly','assembly_check.py','bolts sit whole and can be reached, no cut pipe ends, nothing through glass, a real photo for every piece'),
   ('drawings','drawings_check.py',"built from blueprints and the maker's parts list, every part there or explained"),
   ('real sizes','size_check.py','every size comes from a drawing, manual or catalogue, and the model measures the same'),
   ('detail','detail_check.py','handles, switches, speakers and the like have what their close-ups show'),
   ('nothing skipped','listed_check.py','everything that moves, glows, cushions or plugs is on its list and measured, marks lie whole'),
   ('photo match','match_check.py','every part has its own photo and measures like it: outline, sizes, gaps, what is level, proud or sunk'),
   ('round shapes','form_check.py','cast, forged, moulded and pressed parts are as round as the real ones, not put together from boxes'),
   ('too simple','relief_check.py',"every edge, step, slope, hollow and rib its photo shows is on the plain grey model too"),
   ('outline','pose_check.py',"every part lies on its photo's outline when it is seen through the photo's own camera"),
   ('texture runs','paint_check.py','every part has its own finish, and it looks like its own photo'))]
  from travel_check import gun
  if gun(f) or json.loads((f/'fit.json').read_text(encoding='utf8') if (f/'fit.json').is_file() else '{}').get('travel'):J.append(('travel','travel_check.py',[f],'every moving part clears everything on its whole way, and nothing opens to an empty inside'))
  if gun(f):J.append(('gun','gun_check.py',[f],"the game gun's outline, hand and muzzle points, sharp in the hand, every attachment passed and seated"))
 return J
def run(f,kind='all',workers=3,say=print,only=None):
 "Runs them, writes checks/NAME.txt for each -> {name: (failed, text, what a pass means)}. The outline check goes before the photo match, which uses the directions it finds."
 f=Path(f).resolve();c=f/'checks';c.mkdir(exist_ok=True);J=only or jobs(f,kind);late=[j for j in J if j[0]=='photo match'];out={}
 go=lambda j:python(HERE/j[1],*j[2],cwd=f)
 with ThreadPoolExecutor(workers) as pool:
  for part in([j for j in J if j not in late],late):
   for j,(code,t) in zip(part,pool.map(go,part)):out[j[0]]=(bool(code) or not t,t or 'the check said nothing, so it did not run',j[3]);(c/(j[0].replace(' ','_')+'.txt')).write_text(t,encoding='utf8')
 return {j[0]:out[j[0]] for j in J}
def selftest():
 "Only a check that ran, answered and ended well may count as passed."
 import tempfile
 with tempfile.TemporaryDirectory() as t:
  t=Path(t);w=lambda n,x:(t/n).write_text(x,encoding='utf8') and str(t/n)
  J=[('good',w('a.py',"print('fine')"),[],''),('bad',w('b.py',"print('a gap');raise SystemExit(1)"),[],''),('crash',w('c.py','1/0'),[],''),('silent',w('d.py','pass'),[],''),('gone',str(t/'none.py'),[],'')]
  got={k:v[0] for k,v in run(t,only=J).items()};want=dict(good=False,bad=True,crash=True,silent=True,gone=True)
 print('check runner: a passing check passes; a failing, crashing, silent or missing one fails' if got==want else f'check runner: wrong verdicts {got}');return got==want
if __name__=='__main__':
 if '--test' not in sys.argv:raise SystemExit('This is the shared list of checks. Run checks/gate.py, or this with --test')
 raise SystemExit(not selftest())
