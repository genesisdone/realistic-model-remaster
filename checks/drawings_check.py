"""python drawings_check.py MODEL_FOLDER ...     python drawings_check.py --plan MODEL_FOLDER     python drawings_check.py --test
A model is built from the maker's own drawings, not only from photos: blueprints, exploded parts drawings, assembly plans, the parts list, service manuals.
Written down in drawings.json beside model.json, or as "drawings" in plan.json:
{"documents": [{"kind": "parts drawing", "title": "...", "source": "https://...", "page": "page 19, figure 5", "shows": "what was read from it"}],
 "parts": [{"part": "rear sway bar, 5482", "drawing": "page 19", "pieces": ["swayR"], "joins": "runs through two rubber bushes, each clamped to the axle by a bracket", "seen_in": "photo undercarriage 12"}, {"part": "oil pump, 6600", "drawing": "page 6", "left_out": "inside the closed timing cover"}]}
joins is worked out while planning: how the part meets its neighbours (one pressing with it, bolted through an ear, clipped, pushed in, what closes the corner), and seen_in names the photo or page that shows that very joint.
does says what the real part is for ("keeps the car level in a bend"), and held_by names the parts that hold it, by their names in this list, or "world". full_check.py measures on the finished model that they touch.
--plan is the check before any shaping: a new model may not be shaped until it passes.
THE PARTS LIST COMES FIRST, before sizes, photos and shape: documents[0] is the maker's parts list ("kind": "parts list") with its page, and every part carries its "number" from it (or "none: why"). Sizes and photos are then looked up under that number. Until the list is there, no other planning check says anything else.
No parts list exists: "no_parts_list": {"looked": ["three places or more"], "used": "what the parts were listed from instead"}.
kinds: blueprint, parts drawing, assembly plan, parts list, service manual, patent, standard, dimension drawing.
Fails when there is no drawing, when a part of the real parts list is neither on the model nor explained, or when the model has a piece no parts list knows.
No drawing anywhere: "none_found": {"looked": ["three places or more"], "nearest": "the similar product whose drawing was used, with its source"}. The parts are listed all the same."""
import json,re,sys,fnmatch,tempfile
from pathlib import Path
DRAWN={'blueprint','parts drawing','assembly plan','patent','dimension drawing'};KINDS=DRAWN|{'parts list','service manual','standard'}
bare=lambda n:re.sub(r'(_hex|_pt12)$','',n)
def pieces(d):
 p=d/'art/pieces.json'
 if p.is_file():return sorted({bare(n) for n in json.loads(p.read_text(encoding='utf8'))['0']})
 p=d/'art/islands.json';return sorted({bare(t['part']) for t in json.loads(p.read_text(encoding='utf8')).values()}) if p.is_file() else []
def load(d):
 q=d/'drawings.json'
 if q.is_file():return json.loads(q.read_text(encoding='utf8'))
 J=json.loads((d/'model.json').read_text(encoding='utf8')) if (d/'model.json').is_file() else {};p=d/str(J.get('plan') or 'plan.json')
 return json.loads(p.read_text(encoding='utf8')).get('drawings') if p.is_file() else None
def first(J):
 "The maker's parts list is opened before anything else is looked up."
 J=J or {};D=J.get('documents') or [{}];n=J.get('no_parts_list') or {}
 if len(n.get('looked',[]))>=3 and len(str(n.get('used','')))>=20:return []
 q=D[0]
 if q.get('kind')=='parts list' and all(len(str(q.get(k,'')).strip())>2 for k in('title','source','page','shows')):return []
 return ["the maker's parts list comes first, before sizes, photos and shape: open it, write it as the first of the documents (kind parts list, with its page), and take every part and its number from it"+('; it is on the list, but not first' if any(x.get('kind')=='parts list' for x in D[1:]) else '')]
def numbers(J):
 "Each part's own number off the list: the key for its size and its photo."
 out=[]
 for q in (J or {}).get('parts',[]):
  n=str(q.get('number') or (q.get('no_size') or {}).get('number') or '').strip()
  if q.get('pieces') and (len(n)<3 or n.lower().startswith('none') and len(n)<20):out.append(f"{q.get('part','?')}: give its number from the parts list (number), or \"none: why it has none\"")
 return out
def judge(J,names,plan=False):
 if plan and first(J):return first(J)
 if not J:return ['no drawings: look up blueprints, exploded parts drawings, assembly plans and the parts list, and write them in drawings.json']
 out=[];D=J.get('documents',[])
 for i,q in enumerate(D):
  gone=[k for k in('kind','title','source','page','shows') if len(str(q.get(k,'')).strip())<3]
  if gone:out.append(f"document {i+1} ({q.get('title','no title')}) lacks {', '.join(gone)}")
  elif q['kind'] not in KINDS:out.append(f"document {i+1}: unknown kind {q['kind']}")
  elif 'search?' in q['source']:out.append(f"document {i+1} ({q['title']}): a search page is not a source, name the page the drawing is on")
 if not any(q.get('kind') in DRAWN for q in D):
  n=J.get('none_found') or {}
  if len(n.get('looked',[]))<3 or len(str(n.get('nearest','')))<20:out.append('no blueprint, parts drawing or assembly plan among the documents; if none exists, say in none_found where you looked (3 places or more) and which similar product was used')
 L=J.get('parts',[]);use=set();out+=numbers(J) if plan else []
 if not L:out.append('the parts list is empty: list every part of the real thing')
 for q in L:
  w=q.get('part','?')
  if len(str(q.get('drawing','')))<3:out.append(f'{w}: which drawing or page shows it?')
  if plan:names=[re.sub(r'\[(.)[^]]*\]',r'\1',k).replace('*','0') for z in L for k in z.get('pieces',[])]
  hit=[n for n in names if any(fnmatch.fnmatchcase(n,k) for k in q.get('pieces',[]))];use|=set(hit)
  lost=[k for k in q.get('pieces',[]) if not fnmatch.filter(names,k)]
  if lost:out.append(f"{w}: the model has no piece {', '.join(lost)}")
  if hit and (len(str(q.get('joins','')))<15 or len(str(q.get('seen_in','')))<3):out.append(f'{w}: say in joins how it meets its neighbours, and in seen_in which photo or page shows that joint')
  if plan and q.get('pieces') and len(re.sub(r'\W','',str(q.get('does',''))))<12:out.append(f'{w}: what is the real one for? Say it in a few words as does, before it is shaped')
  if not hit and not lost and len(str(q.get('left_out','')))<15:out.append(f'{w}: is on the real one, but neither on the model nor explained in left_out')
 more=[] if plan else sorted({re.sub(r'\d+$','',n) for n in names if n not in use})
 if L and more:out.append(f"{len(more)} kinds of piece that no part of the list covers: {', '.join(more[:40])}"+(' ...' if len(more)>40 else ''))
 return out
def test():
 n=['bar','nut0','nut1'];D=dict(kind='parts drawing',title='Rear axle',source='https://maker/p19',page='page 19',shows='bar and nuts');j=dict(joins='bolted through the ear of the bracket',seen_in='page 19');P=[dict(j,part='bar',drawing='page 19',pieces=['bar']),dict(j,part='nut',drawing='page 19',pieces=['nut*']),dict(part='pin',drawing='page 19',left_out='inside the closed housing')];g=dict(documents=[D],parts=P)
 good=[g,dict(documents=[],none_found=dict(looked=['maker site','patents','manual archive'],nearest='Acme 12 bracket, https://maker/12'),parts=P),dict(documents=[D,dict(D,kind='service manual')],parts=P)]
 bad=[None,{},dict(documents=[],parts=P),dict(documents=[dict(D,page='')],parts=P),dict(documents=[dict(D,source='https://x.com/images/search?q=a')],parts=P),dict(documents=[dict(D,kind='photo')],parts=P),dict(documents=[dict(D,kind='service manual')],parts=P),dict(documents=[D],parts=[]),dict(documents=[D],parts=P[:1]),dict(documents=[D],parts=P+[dict(part='spring',drawing='page 19')]),dict(documents=[D],parts=P+[dict(part='cap',drawing='page 19',pieces=['cap'])]),dict(documents=[D],parts=P+[dict(part='clip',pieces=['bar'])]),dict(documents=[],none_found=dict(looked=['one']),parts=P),dict(documents=[D],parts=P[1:]+[dict(part='bar',drawing='page 19',pieces=['bar'])]),dict(documents=[D],parts=P[1:]+[dict(P[0],seen_in='')])]
 for q in good:assert not judge(q,n),judge(q,n)
 for q in bad:assert judge(q,n),q
 PL=dict(D,kind='parts list',title='Axle parts');N=[dict(q,number='5482-A',does='holds the axle in its place') for q in P];p=dict(documents=[PL,D],parts=N)
 assert not judge(p,[],True),judge(p,[],True)
 assert not judge(dict(documents=[D],parts=N,no_parts_list=dict(looked=['maker site','archive','dealer'],used='listed from the exploded drawing, page 19')),[],True)
 for q in(None,g,dict(p,documents=[D]),dict(p,documents=[D,PL]),dict(p,documents=[dict(PL,page=''),D]),dict(p,parts=P),dict(p,parts=[dict(N[0],does='')]+N[1:]),dict(p,parts=[dict(N[0],number='none')]+N[1:]),dict(p,parts=bad[-1]['parts']),dict(p,no_parts_list=dict(looked=['web'],used='x'),documents=[D])):assert judge(q,[],True),q
 assert len(judge(dict(p,documents=[D],parts=P),[],True))==1,'while the list is missing nothing else is said'
 with tempfile.TemporaryDirectory() as t:
  d=Path(t);(d/'art').mkdir();(d/'art/pieces.json').write_text(json.dumps({'0':n}));assert judge(load(d),pieces(d));(d/'plan.json').write_text(json.dumps(dict(drawings=g)));assert not judge(load(d),pieces(d))
 print(f'drawings: {len(good)+1} good lists pass, {len(bad)+1} bad ones fail')
if __name__=='__main__':
 sys.stdout.reconfigure(encoding='utf8')
 if sys.argv[1:]==['--test']:test()
 elif not sys.argv[1:]:print(__doc__)
 else:
  bad=0;plan='--plan' in sys.argv
  for a in [a for a in sys.argv[1:] if a!='--plan']:
   d=Path(a);b=judge(load(d),[] if plan else pieces(d),plan);bad+=bool(b);print('\n'.join('DRAWINGS '+q for q in b) or 'ok   built from the drawings, every part of the list is there or explained')
  sys.exit(bad>0)
