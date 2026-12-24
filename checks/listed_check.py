"""python listed_check.py MODEL_FOLDER ...    python listed_check.py --fill MODEL_FOLDER    python listed_check.py --test
No rule can be skipped by leaving its list empty. Several checks measure only what fit.json names; this one looks at the names of the model's own pieces and fails when a piece that falls under such a rule is not on its list.
 moving    every button, key, knob, dial, slider, trigger, wheel, caster, lever and pedal: a row in `moving` that lies on it (it is then measured for the open slot round it), or `still`
 cushions  every cushion, mattress, pillow and padded part: a row in `cushions` (crown, sag, creases are measured), or `unpadded`
 lit       every lamp, light, screen and display: a row in `lit`, or `unlit`
 sockets   every socket, jack and outlet: named in the sockets.json that `sockets` points at (outline and depth are measured), or `nosocket`
 marks     every raised symbol, letter and badge is measured here without any list: it lies whole on top of its surface, never sunk in, never hovering; `inlaid` if the real one is let in
still, unpadded, unlit, nosocket and inlaid in fit.json are {"piece*": "why, at least 20 letters"}.
--fill measures and adds the rows for `moving`: place, and the slot width given as `buttons` in drawings.json (else .3 mm). Look at them: a stem or axle that really touches goes under `rests` with its reason."""
import sys,json,re,fnmatch,tempfile
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
END=r'(?=[A-Z_\d]|$)'
KINDS=dict(
 moving=(re.compile(r'(button|knob|rocker|dial|slider?|slide|toggle|trigger|thumbwheel|casterwheel|wheel|pedal|lever|joystick|(^|[a-z])keys?)'+END),re.compile(r'(mark|well|plate|ring|guide|cover|blank|hole|housing|frame|arch|house|box|guard|nut|bolt|screw|hub|cap|bracket|cyl|cylinder|lock|pad|label|print|pin|shaft|stem|rod|washer|line|tag|slot|rib|insert|tip|spoke|tyre|tire|axle|fork|spring)',re.I),'still','has no measured room to move: list it in moving'),
 cushions=(re.compile(r'(cushion|mattress|pillow|upholster\w*|(seat|back|arm|head|leg)(pad|rest))'+END),re.compile(r'(frame|post|bolt|screw|bracket|plate|front|seam|welt|piping|label|button)',re.I),'unpadded','was never measured: a cushion is never flat, list it in cushions'),
 lit=(re.compile(r'((?<![cC])lamp|bulb|(^|_)led|screen|display|light)'+END),re.compile(r'(frame|bezel|housing|shell|bolt|screw|bracket|plate|ring|seat|rim|arm|cover|socket|nut|base|post|cable|mark|gasket|hose|wire|clip|reflector|switch|knob)',re.I),'unlit','does it glow? list it in lit'),
 sockets=(re.compile(r'(socket|jack|outlet)'+END),re.compile(r'(plate|bolt|screw|cover|ring|mark|hose|pipe|pin|plug|head|hex)',re.I),'nosocket','its outline and depth were never measured: list it in the sockets file'))
MARK=re.compile(r'(mark|symbol|emblem|badge|logo|letters?)s?\d*$')
bare=lambda k:re.sub(r'(_hex|_pt12)$','',k)
def excused(k,table):return any(fnmatch.fnmatchcase(bare(k),z) and len(str(w))>=20 for z,w in (table or {}).items())
def falls(k,kind):
 yes,no,_,_=KINDS[kind];return bool(yes.search(bare(k))) and not no.search(bare(k))
def nearest(at,T,N):
 from fit_check import gap
 d=gap(np.repeat(np.asarray(at,float)[None]*1000,len(T),0),T);i=int(d.argmin());return N[i],float(d[i])
def on_top(T,N,k):
 "Share of a raised mark that is covered by something else, and how high it lies over its surface (mm)."
 A=T[N==k];n=np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]);l=np.linalg.norm(n,axis=1);A=A[l>1e-6];n=n[l>1e-6]/l[l>1e-6,None];a=l[l>1e-6]
 if not len(A):return None
 lo,hi=A.reshape(-1,3).min(0)-3,A.reshape(-1,3).max(0)+3;B=T[(N!=k)&(T.min(1)<=hi).all(1)&(T.max(1)>=lo).all(1)]
 if not len(B):return 0.,9.
 e1,e2=B[:,1]-B[:,0],B[:,2]-B[:,0];hid=np.zeros(len(A),bool);up=np.full(len(A),9.)
 for i,(t,w) in enumerate(zip(A,n)):
  o=t.mean(0);h=np.cross(w,e2);d=(e1*h).sum(1);ok=np.abs(d)>1e-9;f=1/np.where(ok,d,1);s=o-B[:,0];u=f*(s*h).sum(1);q=np.cross(s,e1);v=f*(q@w);t_=f*(e2*q).sum(1);z=t_[ok&(u>=-1e-6)&(v>=-1e-6)&(u+v<=1+1e-6)]
  hid[i]=((z>.004)&(z<2.5)).any();b=-z[z<=.004];up[i]=b.min() if len(b) else 9.
 return float((a*hid).sum()/a.sum()),float(np.median(np.repeat(up,np.maximum(1,(a/a.sum()*200).astype(int)))))
def judge(T,N,fit,sockets=()):
 "T in mm, N names of the pieces. Returns what is missing on the lists."
 out=[];names=sorted({n for n in N if n});hits={}
 for kind in('moving','cushions','lit'):
  on=set()
  for r in fit.get(kind) or []:
   if len(r.get('at',[]))==3:
    k,d=nearest(r['at'],T,N)
    if d<(12 if kind!='moving' else 3):on.add(k)
  hits[kind]=on
 hits['sockets']={n for n in names if any(str(s).lower() in n.lower() or n.lower() in str(s).lower() for s in sockets)}
 for kind,(_,_,why,text) in KINDS.items():
  bad=[k for k in names if falls(k,kind) and k not in hits[kind] and not excused(k,fit.get(why))]
  for k in bad:out.append(f'{k}: {text}, or say why not ({why})')
 for k in names:
  if MARK.search(k) and not excused(k,fit.get('inlaid')):
   r=on_top(T,N,k)
   if r is None:continue
   if r[0]>.02:out.append(f'{k}: {100*r[0]:.0f}% of the mark is sunk into its surface or covered')
   elif r[1]>1.5:out.append(f'{k}: the mark hovers {r[1]:.1f} mm over its surface')
 return out
def model(d):
 from assembly_check import named
 d=Path(d).resolve();G=named(d);p=d/'fit.json';F=json.loads(p.read_text(encoding='utf8')) if p.is_file() else {};S=[]
 q=d/str(F.get('sockets') or 'sockets.json')
 if q.is_file():S=[s.get('name','') for s in json.loads(q.read_text(encoding='utf8')).get('sockets',[])]
 return G,F,S,p
def fill(d,G=None):
 "Adds a row to moving for every control that has none."
 H,F,S,p=model(d);T,N=(G or H)[:2];J=Path(d)/'drawings.json';wide=[(b['on'],float(b['mm'])) for q in (json.loads(J.read_text(encoding='utf8')).get('parts',[]) if J.is_file() else []) for b in ((q.get('match') or {}).get('buttons') or []) if isinstance(b,dict)]
 rows=F.setdefault('moving',[]);have={nearest(r['at'],T,N)[0] for r in rows};new=0
 for k in sorted({n for n in N if n and falls(n,'moving')}-have):
  if excused(k,F.get('still')):continue
  A=T[N==k];a=np.linalg.norm(np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]),axis=1);at=A[a.argmax()].mean(0);g=next((m*.5 for z,m in wide if fnmatch.fnmatchcase(k,z)),.3);r=dict(name=k,at=[round(float(v)/1000,5) for v in at],gap=round(g,2))
  M=[m for m in sorted({n for n in N if n and n!=k and MARK.search(n) and n.startswith(k)})];R=[]
  for m in M:
   P=T[N==m].reshape(-1,3);c=P.mean(0);R.append(dict(at=[round(float(v)/1000,5) for v in c],within=round(float(np.linalg.norm(P-c,axis=1).max())/1000+.0005,4),why='the mark printed on this very control'))
  if R:r['rests']=R
  rows.append(r);new+=1
 p.write_text(json.dumps(F,indent=1,ensure_ascii=False),encoding='utf8');return new
def run(d):
 G,F,S,_=model(d)
 if not G:return None
 return judge(G[0],G[1],F,S)
def test():
 def box(x0,x1,y0,y1,z0,z1):
  v=np.array([[x,y,z] for x in(x0,x1) for y in(y0,y1) for z in(z0,z1)],float);return v[np.array([(0,1,3),(0,3,2),(4,6,7),(4,7,5),(0,4,5),(0,5,1),(2,3,7),(2,7,6),(0,2,6),(0,6,4),(1,5,7),(1,7,3)])]
 flat=lambda z,x=0:np.array([[(x-2,-2,z),(x+2,-2,z),(x+2,2,z)],[(x-2,-2,z),(x+2,2,z),(x-2,2,z)]],float)
 def M(**P):return np.concatenate(list(P.values())),np.concatenate([np.full(len(v),k,dtype=object) for k,v in P.items()])
 P=dict(case=box(-50,50,-50,50,-20,0),powerbutton=box(-5,5,-5,5,-3,3),powerbuttonmark=flat(3.1),seatcushion=box(60,90,-10,10,0,10),lamp0=box(-40,-30,-5,5,0,4),phonejack=box(20,30,20,30,0,1),wheelarch=box(-50,-45,40,45,0,2),clamp1=box(40,48,40,48,0,4),knob_shaft=box(-20,-18,30,32,0,5),lampframe=box(-42,-28,-7,-6,0,2))
 F=dict(moving=[dict(name='power',at=[0,0,.003],gap=.3)],cushions=[dict(name='seat',at=[.075,0,.01],normal=[0,0,1])],lit=[dict(name='lamp',at=[-.035,0,.004])]);S=['phonejack']
 assert not judge(*M(**P),F,S),judge(*M(**P),F,S)
 for k in('moving','cushions','lit'):assert len(judge(*M(**P),{**F,k:[]},S))==1,k
 assert len(judge(*M(**P),F,[]))==1 and len(judge(*M(**P),{**F,'moving':[dict(name='power',at=[-.035,0,.004])]},S))==1,'a row that lies on something else'
 assert not judge(*M(**P),{**F,'moving':[],'still':{'power*':'sealed foil keypad, photo keypad2.jpg shows one sheet'}},S) and judge(*M(**P),{**F,'moving':[],'still':{'power*':'no'}},S)
 for k,z in dict(sunk=2.5,hovering=6.).items():assert judge(*M(**{**P,'powerbuttonmark':flat(z)}),F,S),k
 print('self test ok: every rule fails on an empty list, a false row, an empty reason, a sunk and a hovering mark')
if __name__=='__main__':
 sys.stdout.reconfigure(encoding='utf8');a=sys.argv[1:]
 if a==['--test']:test()
 elif not a:print(__doc__)
 elif a[0]=='--fill':print(*(f'{q}: {fill(q)} rows added to moving' for q in a[1:]),sep='\n')
 else:
  bad=0
  for q in a:
   r=run(q)
   if r is None:print(f'{Path(q).resolve().parent.name}: no finished level 0 with its sheet table yet');bad+=1;continue
   bad+=bool(r);print('\n'.join('LISTED '+x for x in r) or 'ok   no rule skipped: everything that moves, glows, cushions or plugs is on its list, marks lie whole')
  sys.exit(bad>0)
