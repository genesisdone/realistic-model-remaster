"""Every socket opening must have the outline of the real socket, cut through to a real depth, with its contacts in place.
Usage: python socket_check.py MODEL.glb sockets.json
sockets.json = {sockets: [{name, standard: id in the library's sockets.json, centre: xyz, normal: xyz out of the socket, up: xyz, scale: metres per real mm}]}, metres, Z up.
The library says how deep the real plug goes in; an opening shallower than that fails, and so do contact holes that are only marked on.
A square hole where the real one has cut corners fails: the point just outside the cut corner is a hole in place of a wall.
"""
import json,os,sys
from pathlib import Path
import numpy as np
from seat_check import triangles,tops
LIB=Path(os.environ.get('PROP_LIBRARY',Path(__file__).resolve().parents[1]/'library'))/'sockets.json'
EDGE=.5 # real mm to each side of the outline
SHALLOW=1. # real mm. Less than this is a mark on the panel, not an opening
SETBACK=.3 # contacts sit at least this far behind the rim
def standards():return {s['id']:s for s in json.loads(LIB.read_text(encoding='utf8'))}
def border(outline,step=.6):
 """Test points just inside and just outside the outline, evenly spaced along every side."""
 P=np.asarray(outline,float);n=np.roll(P,-1,0);area=(P[:,0]*n[:,1]-n[:,0]*P[:,1]).sum();I=[];O=[]
 turn=lambda i:abs(np.degrees(np.arctan2(*[f(P[i]-P[i-1],P[(i+1)%len(P)]-P[i]) for f in (lambda u,v:u[0]*v[1]-u[1]*v[0],np.dot)])))>30 # a true corner, not a step of a curve
 for k,(a,b) in enumerate(zip(P,n)):
  L=np.linalg.norm(b-a);d=(b-a)/L;out=np.array((d[1],-d[0]))*(1 if area>0 else -1);c0,c1=turn(k),turn((k+1)%len(P))
  for t in np.linspace(0,1,max(1,int(L/step))+2)[1:-1]:
   if c0 and t*L<EDGE*.8 or c1 and (1-t)*L<EDGE*.8:continue # corners are rounded on real mouldings
   p=a+t*(b-a);I.append(p-out*EDGE);O.append(p+out*EDGE)
 if len(I)<8:raise ValueError('outline gives too few test points')
 return np.array(I),np.array(O)
def wrong(glb,spec):
 """[(socket, reason or '')]"""
 spec=json.loads(Path(spec).read_text(encoding='utf8'));T=triangles(glb);S=standards();out=[]
 if not spec.get('sockets'):raise ValueError('no sockets listed')
 for k in spec['sockets']:
  s=S.get(k.get('standard'))
  if not s:out.append((k['name'],'has no real outline in the library: '+str(k.get('standard'))));continue
  m=float(k['scale']);n=np.asarray(k['normal'],float);n/=np.linalg.norm(n);up=np.asarray(k['up'],float);up-=n*(up@n);up/=np.linalg.norm(up);right=np.cross(up,n)
  at=lambda q:np.asarray(k['centre'],float)+(np.outer(np.asarray(q,float)[:,0],right)+np.outer(np.asarray(q,float)[:,1],up))*m
  I,O=border(s['outline']);reach=.03*m/.001;i,o=[tops(T,at(q),n,reach)/m for q in (I,O)];why=[]
  if not s.get('raised'):o=np.fmax(o,tops(T,at(O-(O-I)*.3),n,reach)/m) # a thin steel rim is narrower than the test distance
  if np.isnan(o).any():why.append('nothing around part of the opening')
  else:
   if s.get('raised') and np.isnan(i).any():why.append('nothing where the shell should stand');out.append((k['name'],why[0]));continue
   i=np.where(np.isnan(i),-99,i) # open right through counts as deep
   d=(i-o if s.get('raised') else o-i);cut=d>=SHALLOW;bad=~cut # is there an opening here at all
   if bad.any():
    q=I[bad].mean(0);side=('right' if q[0]>2 else 'left' if q[0]<-2 else 'middle')+(' top' if q[1]>2 else ' bottom' if q[1]<-2 else '')
    why.append(f"opening does not follow the real {s['name']} outline ({bad.sum()} of {len(bad)} points wrong, mostly {side})")
   if cut.any() and np.median(d[cut])<s['depth']-.05:why.append(f"{'stands out' if s.get('raised') else 'goes in'} only {np.median(d[cut]):.1f} mm, the real one {s['depth']:g}")
   elif (d[cut]<s['depth']-.05).sum()>len(d)*.15: # contact wires may cross a few points
    why.append(f"part of it is shallower than the real {s['depth']:g} mm")
   if not why and s.get('contacts'):
    c=tops(T,at(s['contacts']),n,reach)/m;floor=np.median(i)
    if np.isnan(c).any() or (c-floor<s['stand']).any():why.append('contacts are missing or in the wrong place')
    elif (c>o.min()-SETBACK).any():why.append('contacts are not set back behind the rim')
   if not why and s.get('bores'):
    h=tops(T,at(s['bores']),n,reach)/m;h=np.where(np.isnan(h),-99,h);r=1.15*np.array([[1,0],[-1,0],[0,1],[0,-1]]);B=np.asarray(s['bores'],float)
    face=np.median(np.stack([tops(T,at(B+v),n,reach)/m for v in r]),0);g=face-h
    if np.isnan(g).any() or (g<s['bore_depth']).any():why.append(f"{int((~(g>=s['bore_depth'])).sum())} of {len(B)} contact holes are shallow or missing, {s['bore_depth']:g} mm needed")
  out.append((k['name'],'; '.join(why)))
 return out
if __name__=='__main__':
 rows=wrong(*sys.argv[1:3])
 for n,why in rows:print(n+':',why or 'matches the real outline')
 sys.exit(any(r[1] for r in rows))
