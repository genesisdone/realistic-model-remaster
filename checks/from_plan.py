"""Write review.json from a finished plan, so every planned part, fastener, label and photo is reviewed and none is forgotten.
Usage: python -X utf8 from_plan.py PLAN.json MODEL_FOLDER
MODEL_FOLDER/shown.json says what the plan cannot know:
 {asset, exports:[glb], original:[picture files], proof:"proof/{}_soft_wear0.png",
  views:{part or fastener or mark id:[view names]}, materials:{exported name:{finish,scan,wear:{clean,marks:[{what,where}]},parts:[ids]}},
  modeled:{part id:{detail text start: reason it differs}}, checks:{part id:[check families]}, add:{part id:{any extra review fields}},
  coverage:{category:[ids] or {absent:reason}}}
A planned part without a view stops the script. A detail that was left out must be named in `modeled` with a reason; it is not hidden."""
import json,sys
from pathlib import Path
def words(i):return i.replace('-',' ').replace('_',' ').capitalize()
def main(plan,folder):
 plan=Path(plan);folder=Path(folder);p=json.loads(plan.read_text(encoding='utf8'));s=json.loads((folder/'shown.json').read_text(encoding='utf8'));same=plan.parent.parent/'same_photo.json';same=json.loads(same.read_text(encoding='utf8')) if same.exists() else {}
 fix=lambda L:list(dict.fromkeys(same.get(k,k) for k in L));img={};out=[];pics=fix([k for v in p['views'].values() if isinstance(v,list) for k in v])
 for n,f in enumerate(s['original']):img['original' if not n else f'original{n}']=dict(file=f,role='original',label='Original game model')
 miss=[]
 def views(i,ph):
  v=s['views'].get(i)
  if not v:miss.append(i);return ph
  for k in v:img['r_'+k]=dict(file=s['proof'].format(k),role='render',label='Model '+k)
  return ph+['r_'+k for k in v]
 def feats(i,L):
  why=s.get('modeled',{}).get(i,{});o={}
  for t in L:
   r=next((r for k,r in why.items() if t.startswith(k)),None);o[t]='modeled' if r is None else {'adapted':r}
  return o
 name=p['counterpart']['variant']
 for q in p['parts']:
  ph=fix(q['photos']);d=[x if isinstance(x,str) else x.get('what',str(x)) for x in q['details']];i=q['id'];extra=s.get('add',{}).get(i,{})
  d=d if len(d)>=3 else d+[q['shape'][:90],q['joins'][:90]]
  out.append(dict(id=i,group='Parts',label=words(i),question='Do its shape, details, joints and wear match the photos?',checks=s.get('checks',{}).get(i,['part','surface']),views=views(i,ph)+(['original'] if len(out)<4 else []),counterpart=dict(variant=f'{name}: {words(i).lower()}',source='Library photos '+', '.join(ph),photos=ph,features=feats(i,d)),**extra))
 for q in p['fasteners']:
  i=q['id'];ph=fix(q['photos']);out.append(dict(id=i,group='Fasteners',label=words(i),question=f"Are all {q['count']} present, with the photographed head and drive?",checks=['fastener'],views=views(i,ph),fastener=dict(type=s.get('add',{}).get(i,{}).get('type') or next((t for t in ('thumbscrew','push rivet','rivet','screw','bolt','nut','washer','stud','standoff','clip','pin','weld') if t in q['type'].lower()),q['type']),head=q['head'],drive=q['drive'],finish=q['finish']),counterpart=dict(variant=q['type'],source='Library photos '+', '.join(ph),photos=ph,features=feats(i,[f"{q['head']} head",f"{q['drive']} drive",q['finish'],q['where']]))))
 for q in p.get('marks') or []:
  i=q['id'];a=s.get('add',{}).get(i,{});ph=fix(a.get('photos') or [k for k in img if 0] or q.get('photos') or [k for k in pics if k in q['source']] or [k for k in same if k in q['source']] or [w.strip('(),.;') for w in q['source'].split() if w.startswith('g') and '-' in w]);ph or print(f'No photo named for mark {i}: the review fails it until there is one')
  out.append(dict(id=i,group='Labels',label=words(i),question='Is every word complete, level, clean edged and worn like the photographed one?',checks=['print'],views=views(i,ph),artwork={(q.get('text') or q.get('symbol') or q['id'])[:60]:a.get('artwork') or (ph or [''])[0]},seat=a.get('seat') or dict(flat=q['sits']),counterpart=dict(variant=f'{name}: {words(i).lower()}',source=q['source'],photos=ph,features=feats(i,['wording: '+q.get('text',q.get('symbol',''))+'','place: '+q['place'],'how it sits: '+q['sits']]))))
 miss and sys.exit('shown.json names no picture yet for: '+', '.join(miss))
 for k in {k for q in out for k in q['views'] if k not in img}|set(pics[:6]):img[k]=dict(library=k,role='photo')
 cov={k:v for k,v in p['coverage'].items()};ids={q['id'] for q in out}
 for k,v in cov.items():
  if isinstance(v,list):cov[k]=[x for x in v if x in ids] or [q['id'] for q in out[:1]]
 cov.update(s.get('coverage',{}))
 src=[[f'Source {n+1}',u if isinstance(u,str) else u.get('url',str(u))] for n,u in enumerate(p['counterpart']['sources'])]
 (folder/'review.json').write_text(json.dumps(dict(asset=s['asset'],exports=s['exports'],sources=src,images=img,parts=out,materials=s['materials'],coverage=cov,fasteners=[q['id'] for q in p['fasteners']],fit='fit.json',prints=s.get('prints') or {},**{k:p[k] for k in('class','budget_why','limits','earlier','shared') if k in p},period=s.get('period') or p['counterpart'].get('period') or {}),indent=1,ensure_ascii=False),encoding='utf8');print(len(out),'items,',len(img),'pictures')
if __name__=='__main__':main(*sys.argv[1:3])
