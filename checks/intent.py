"""The original says WHAT an object is, the real thing says how it is made. Checks these fields of a plan or review:
class     sheet | simple | furniture | device | complex (complex also needs budget_why)
limits    [{feature, original, real, photos:[ids], build}] what the old mesh or texture could not show, or {none: what was compared and why all of it is deliberate}
earlier   [{better, kept}] what an earlier remake did better and how the new one keeps it, or {none: why}
shared    {places:[...]} for a prop used in more than one place, or {single: why it can only stand here}. Then every mark says only_here true/false"""
import re
from topology_check import BUDGET
LAZY=re.compile(r'^\W*(same |just |exactly )?(as|like|copy|keep|follow)\w*\W+(in |on |it |the )*(original|game|old mesh|source)\W*$',re.I)
full=lambda v,n:isinstance(v,str) and len(v.strip())>=n
def faults(d,photo=lambda q:True):
 out=[];A=out.append;k=d.get('class')
 if k not in BUDGET:A('class: choose '+', '.join(BUDGET))
 elif k=='complex' and not full(d.get('budget_why'),30):A('class complex: say in budget_why why it needs that many triangles')
 l=d.get('limits')
 if isinstance(l,dict):
  if not full(l.get('none'),80):A('limits: say what was compared with the real thing and why every feature is deliberate')
 elif not l:A('limits: list what the old game could not show (straight strips for a curve, bare boxes, one plain color, missing parts)')
 else:
  for q in l:
   w='limit '+str(q.get('feature'))
   for f,n in(('feature',4),('original',10),('real',20),('build',20)):
    if not full(q.get(f),n):A(f'{w}: {f} is missing or too short')
   if LAZY.match(str(q.get('build',''))):A(w+': "as in the original" is not a reason')
   if not q.get('photos'):A(w+': no photo of the real one')
   for p in q.get('photos') or []:
    if not photo(p):A(f'{w}: photo {p} not found')
 e=d.get('earlier')
 if isinstance(e,dict):
  if not full(e.get('none'),15):A('earlier: say why there is nothing to compare with')
 elif not e:A('earlier: list what an earlier remake does better, or none with the reason')
 else:
  for q in e:
   if not(full(q.get('better'),10) and full(q.get('kept'),15)):A('earlier: every point needs better and kept')
 s=d.get('shared') or {}
 if not s.get('places') and not full(s.get('single'),15):A('shared: name the other places it is or could be used, or say why it can only stand here')
 return out
def marks(d):
 "A shared prop carries nothing that belongs to one place."
 if not (d.get('shared') or {}).get('places'):return []
 out=[]
 for m in d.get('marks') or []:
  w='mark '+str(m.get('id'))
  if not isinstance(m.get('only_here'),bool):out.append(w+': the prop is shared, say only_here true or false')
  elif m['only_here'] and 'separate' not in str(m.get('sits','')).lower():out.append(w+': belongs to one place, so it must be a separate removable sticker (say so in sits)')
 return out
def budget(d):
 b=BUDGET.get(d.get('class'));return [f"lods: level {i} has {q['triangles']} triangles, {b[i]} is the ceiling for a {d['class']}" for i,q in enumerate(d.get('lods') or []) if b and i<4 and isinstance(q.get('triangles'),int) and q['triangles']>b[i]]
