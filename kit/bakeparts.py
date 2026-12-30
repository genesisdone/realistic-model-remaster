"""Shading part by part, run by bake.py when model.json says "bake":"parts" (every gun must).
Each part of drawings.json is baked alone (art/SHEET_own.npy). The shading the painter uses (art/SHEET_ao.npy) then adds only what is fixed to it for good:
pieces that move together (fit.json travel) or come off together (model.json "comes_off": {"scope":["scope*"]}) shade each other and nothing else, and nothing else shades them. No floor, no wall: a gun is held.
Writes art/baked_parts.json, which gun_check.py reads."""
import fnmatch,json,sys
built=lambda J:[(p['part'],p['pieces']) for p in J.get('parts',[]) if p.get('pieces')] # a part that nobody can see stays on the list without pieces
def by_part(all_,dup):
 J=lambda f:json.loads((D/f).read_text(encoding='utf8')) if (D/f).is_file() else {}
 hit=lambda n,L:any(fnmatch.fnmatchcase(n,q) for q in L);PARTS=built(J('drawings.json'))
 SETS=[('comes off: '+k,v) for k,v in CFG.get('comes_off',{}).items()]+[('moves: '+t['name'],t['on']) for t in J('fit.json').get('travel',[])]
 part=lambda n:next((k for k,v in PARTS if hit(n,v)),None);rigid=lambda n:next((k for k,v in SETS if hit(n,v)),'fixed');CLEAR=set(CFG.get('clear',()))
 names=list(SHEETS);seen={o.name:o.hide_render for o in bpy.context.scene.objects};note={'laid':LAID,'parts':{},'sets':{}}
 for o in bpy.context.scene.objects:o.hide_render=True
 own=[a[2].copy() for a in all_];done=[np.zeros(a[3].shape,bool) for a in all_];G=globals();keep=G['start'],G['model'];mats=None
 for l in range(4):
  keep[0](l);keep[1]();G['start']=lambda l:None;G['model']=lambda:None
  try:
   T=json.loads((D/'art/islands.json').read_text());mat={};ends=[b for _,_,b in parts];k=0
   lost=sorted({n for n,*_ in parts if part(n) is None})
   if lost:raise SystemExit('bake by part: in no part of drawings.json: '+', '.join(lost[:12]))
   first={}
   for i,q in enumerate(F):
    while q[0]>=ends[k]:k+=1
    first.setdefault(parts[k][0],(T.get(S[i]) or stand_in(S[i],T))['mat'])
   key=lambda n:(part(n) if l==0 else 'all',rigid(n),first.get(n) in CLEAR)
   groups={};extra={}
   for n in dict.fromkeys(n for n,*_ in parts):
    if n in first:(extra if dup(n) else groups).setdefault(key(n) if not dup(n) else ('copy',)+key(n)[1:],set()).add(n)
   if not mats:
    mats=[bpy.data.materials.new(m+'_part') for m in names];_t=bpy.data.meshes.new('t')
    for m in mats:_t.materials.append(m)
    ready(bpy.data.objects.new('t',_t));pics=list(imgs)
   O={}
   for g,L in list(groups.items())+list(extra.items()):
    O[g]=build(l,f'part{l}_{len(O)}',mats=mats,only=lambda n,L=L:n in L,known=g in groups and l>0);O[g].hide_render=True
  finally:G['start'],G['model']=keep
  def go(near):
   for i in pics:i.pixels.foreach_set(np.full(i.size[0]**2*4,-1.,'f'))
   sc.cycles.samples=48 if l==0 else 24
   for g in groups:
    o=O[g]
    if not len(o.data.polygons):continue
    for h,x in O.items():x.hide_render=not(h==g or near and h[1]==g[1] and (g[2] or not h[2]))
    bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
    bpy.ops.object.bake(type='AO',margin=0,use_clear=False)
   r=[]
   for i in pics:
    n=i.size[0];a=np.empty(n*n*4,'f');i.pixels.foreach_get(a);a=a.reshape(n,n,4)[::-1][...,0].copy()
    for _ in range(6): # the rim of every island takes the tone beside it
     for ax,s in((0,1),(0,-1),(1,1),(1,-1)):b=np.roll(a,s,ax);m=(a<0)&(b>=0);a[m]=b[m]
    r.append(a)
   return r
  contact=go(True);alone=go(False) if l==0 else contact
  for j,a in enumerate(all_):
   on=(a[3] if l else np.load(D/f'art/{names[j]}_near.npy'))&(contact[j]>=0)
   on&=~done[j]
   a[2][on]=contact[j][on];own[j][on]=alone[j][on]
   done[j]=done[j]|on
  if l==0:
   for g,L in groups.items():note['parts'].setdefault(g[0],[]).extend(sorted(L));note['sets'].setdefault(g[1],[]).extend(sorted(L))
  for x in O.values():bpy.data.objects.remove(x,do_unlink=True)
  print('BAKED BY PART level',l,len(groups),'parts' if l==0 else 'sets',flush=True)
 for o in bpy.context.scene.objects:o.hide_render=seen.get(o.name,False)
 for m,a in zip(names,own):
  np.save(D/f'art/{m}_own.npy',a.astype('f2'))
 (D/'art/baked_parts.json').write_text(json.dumps(note,indent=1))
if __name__=='__main__' and sys.argv[1:]==['--test']:
 J=dict(parts=[dict(part='housing',pieces=['body']),dict(part='battery',number='12-3',left_out='inside the closed housing'),dict(part='nut',pieces=[])]);assert built(J)==[('housing',['body'])],'a part without pieces';print('bake by part: a list with parts that are not built is read')
