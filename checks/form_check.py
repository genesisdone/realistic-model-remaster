"""python form_check.py --plan MODEL_FOLDER          before shaping: how was each real part made, and which round shapes does its photo show?
python form_check.py MODEL_FOLDER [--shape F.npz]    while shaping and at the end: does the model really have them? (--shape: grey triangles, T in metres and N piece names)
python form_check.py --test
A cast, forged, moulded or pressed part has hardly a flat face or a sharp edge: metal and plastic only leave a mould over rounded edges, fillets, bulges and tapered sides. Put together from boxes, slabs and straight extrusions it has the right size and outline, passes every other check and still looks like a toy. So such a part may not be built that way.
In drawings.json, on every part that has pieces:
 "made": "cast" | "forged" | "moulded" | "pressed" | "milled" | "turned" | "tube" | "cut" | "woven"
 or piece by piece when several of these are put together: "made": {"nose*": "cast", "can*": "turned", "plug*": "moulded"}
 cast, forged, moulded, pressed also need the round shapes read off the part's own photo (three; two for pressed), each with its radius in mm:
 "curves": [{"on": "case", "mm": 6, "seen": "fillet where the ribs run into the barrel"}, {"on": "case", "mm": 90, "seen": "barrel over the clutches"}]
 milled is a body machined from the solid or from an extruded bar on several sides (a sight housing, a slide, a receiver): it has true flats, but between them rounded edges, tool radii and curved sides, so its three round shapes are read like those of a casting.
 cut (sawn or stamped flat stock, one straight shape) needs "made_seen": what on the photo shows it. cut is refused for things that are always cast, moulded or pressed (housings, blocks, heads, manifolds, pumps, pans, covers, brackets with ribs ...).
 A large piece that is flat on the real thing too (a machined joint face, a label, a plate): "flat": {"piece*": "what the photo shows"}. Its edges are measured then: they still have to be rounded.
Measured on the triangles: how much of the surface is curved, how many directions it faces, how much of it six directions hold (a box), how much of it is one straight extrusion, and whether every radius read off the photo is there.
Build such parts as ONE body with rounded joins (vehicles: castlib.py), never as a pile of boxes."""
import sys,json,re,fnmatch
from pathlib import Path
from collections import defaultdict
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from drawings_check import load
HOW={'cast':(.55,20,.80,.90,3),'forged':(.5,18,.82,.90,3),'moulded':(.45,14,.85,.92,3),'pressed':(.35,10,.88,.93,2),'milled':(.25,12,.90,.95,3),'turned':(.4,8,.97,1.1,0),'tube':(.6,8,.97,1.1,0),'cut':None,'woven':None} # curved at least, directions at least, six directions at most, one extrusion at most, radii to read
MOULD=re.compile(r'(housing|casing|\bcase\b|block\b|\bheads?\b|manifold|\bpump\b|\bpan\b|\bcover\b|\bcaliper|knuckle|crossover|throttle body|compressor|alternator|starter|gearbox|receiver|stock\b|grip\b|bumper|dashboard|cowl|\bslide\b|\bshroud|\bmount\b|\bframe with)',re.I)
lst=lambda v:v if isinstance(v,list) else [v]
fits=lambda k,z:any(fnmatch.fnmatchcase(k,q) for q in lst(z))
def ways(q):
 h=q.get('made');return h if isinstance(h,dict) else {'*':h}
def plan(J):
 out=[];n=0
 for q in J.get('parts',[]):
  if not q.get('pieces'):continue
  n+=1;w=q['part'];H=ways(q)
  if not H or any(h not in HOW for h in H.values()):out.append(f'{w}: say how the real part is made (made: {", ".join(HOW)}, or piece by piece)');continue
  if 'cut' in H.values() and len(str(q.get('made_seen','')))<20:out.append(f'{w}: made "cut": write what on its photo shows that (made_seen)')
  if H.get('*')=='cut' and MOULD.search(w) and not re.search(r'(label|gasket|plate|bolt|washer)',w,re.I):out.append(f'{w}: such a part is cast, moulded, pressed or milled to shape, not cut: look at its photo again')
  need=max([HOW[h][4] for h in H.values() if HOW[h]]+[0])
  if need:
   c=[x for x in q.get('curves',[]) if isinstance(x,dict) and x.get('on') and len(str(x.get('seen','')))>=10 and isinstance(x.get('mm'),(int,float)) and x['mm']>0]
   if len(c)<need:out.append(f'{w}: {", ".join(sorted(set(H.values())))}, so read {need} round shapes off its photo with their radius (curves: on, mm, seen); {len(c)} given')
   elif len({x['mm'] for x in c})<2:out.append(f'{w}: all its curves have the same radius: read the small roundings and the large bulges')
  for k,v in (q.get('flat') or {}).items():
   if len(str(v))<20:out.append(f'{w}: flat {k}: write what the photo shows')
 return out,n
def geometry(T):
 T=np.asarray(T,float);n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);l=np.linalg.norm(n,axis=1);k=l>1e-13;T=T[k];n=n[k]/l[k,None];a=l[k]/2
 q=np.round(T.reshape(-1,3)*2e4).astype(np.int64);_,i=np.unique(q,axis=0,return_inverse=True);F=i.reshape(-1,3);D=defaultdict(list)
 for x in range(3):
  for j,(u,v) in enumerate(zip(F[:,x].tolist(),F[:,(x+1)%3].tolist())):D[(u,v) if u<v else (v,u)].append(j)
 R=[[] for _ in range(len(T))];sharp=corner=0.;P=T.reshape(-1,3);keep=np.zeros(len(i),int);keep[i]=np.arange(len(i))
 for (u,v),s in D.items():
  if len(s)!=2:continue
  p,r=s;t=np.degrees(np.arccos(np.clip(n[p]@n[r],-1,1)))
  if t>25:e=np.linalg.norm(P[keep[u]]-P[keep[v]]);corner+=e;sharp+=e*(t>62)
  if 1.5<t<46: # width of the two triangles across the shared edge: half of each belongs to the bend
   e=np.linalg.norm(P[keep[u]]-P[keep[v]]);d=(a[p]+a[r])/max(e,1e-9);m=d/np.radians(t)*1000;R[p].append(m);R[r].append(m)
 return n,a,R,sharp/max(corner,1e-9)
def shape(T):
 "share of curved surface, number of directions, share in the best six, share of one straight extrusion, and the radius of every triangle's bends"
 n,a,R,sharp=geometry(T);A=a.sum()
 if len(a)<4 or A<=0:return dict(curved=0.,dirs=1,six=1.,ext=1.,sharp=sharp,R=R,a=a)
 rest=np.ones(len(a),bool);first=[];cov=0
 while cov<.9*A and len(first)<120:
  r=np.flatnonzero(rest);c=r[np.argsort(-a[r])[:60]];s=[(a[rest&(n@n[x]>.978)].sum(),x) for x in c];b,x=max(s);rest&=~(n@n[x]>.978);cov+=b;first.append(b/A)
 C=(n*a[:,None]).T@n;_,V=np.linalg.eigh(C);ax=[V[:,z] for z in range(3)]+[n[x] for x in np.argsort(-a)[:4]]
 ext=max(a[(abs(n@v)<.05)|(abs(n@v)>.998)].sum()/A for v in ax)
 return dict(curved=a[[bool(r) for r in R]].sum()/A,dirs=len(first),six=sum(first[:6]),ext=ext,sharp=sharp,R=R,a=a)
def measure(J,T,N):
 out=[];rows=[];N=np.asarray(N).astype(str);U=sorted(set(N))
 for q in J.get('parts',[]):
  H=ways(q) if q.get('pieces') else {}
  if not any(HOW.get(h) for h in H.values()):continue
  w=q['part'];K=[k for k in U if fits(k,q['pieces']) and not fits(k,q.get('without',[]))];rows.append(w);seen=set();flat=q.get('flat') if isinstance(q.get('flat'),dict) else {}
  if not K:out.append(f'{w}: none of its pieces is in the model');continue
  for z,h in H.items():
   k=[x for x in K if fits(x,z) and x not in seen];seen|=set(k);lim=HOW.get(h)
   if not k:out.append(f'{w}: made names {z}, which is not in the model');continue
   if not lim:continue
   # screws and nuts are real ones of their own: the body is judged without them
   body=[x for x in k if not re.search(r'(bolt|nut|screw|stud|rivet|washer|_hex)',x)]
   for x in [x for x in body if fits(x,list(flat))]:
    t=shape(T[N==x]);body.remove(x)
    if lim[4] and t['sharp']>.5:out.append(f"{w}: {x} may be flat, but {t['sharp']:.0%} of its edges are sharp corners: a {h} piece has rounded ones")
   if not body:continue
   s=shape(T[np.isin(N,body)]);say=[]
   if s['curved']<lim[0]:say.append(f"only {s['curved']:.0%} of its surface is curved ({lim[0]:.0%} at least)")
   if s['dirs']<lim[1]:say.append(f"it faces only {s['dirs']} directions ({lim[1]} at least)")
   if s['six']>lim[2]:say.append(f"six directions hold {s['six']:.0%} of it, a box ({lim[2]:.0%} at most)")
   if s['ext']>lim[3]:say.append(f"{s['ext']:.0%} of it is one straight extrusion ({lim[3]:.0%} at most)")
   if say:out.append(f"{w}: {h}{'' if z=='*' else ' ('+z+')'}, but built from simple flat shapes: "+', '.join(say))
   A=s['a'].sum()
   for x in body:
    if len(body)<2:break
    t=shape(T[N==x]);sh=t['a'].sum()/A
    if lim[4] and sh>.12 and t['curved']<.22 and t['six']>.92:out.append(f"{w}: {x} is a plain block ({sh:.0%} of the part, {t['curved']:.0%} curved): give it the shape of the photo, or say in \"flat\" what the photo shows")
  for c in q.get('curves',[]):
   if not isinstance(c,dict) or not c.get('on') or not c.get('mm'):continue
   k=[x for x in K if fits(x,c['on'])]
   if not k:out.append(f"{w}: the curve \"{c.get('seen')}\" is on {c['on']}, which is not in the model");continue
   g=shape(T[np.isin(N,k)]);m=float(c['mm']);tol=c.get('tol',.45);hit=sum(a for a,r in zip(g['a'],g['R']) if any(m*(1-tol)<=x<=m*(1+tol) for x in r))/g['a'].sum()
   if hit<.002:out.append(f"{w}: no rounding of {m:g} mm on {c['on']} ({c.get('seen')})")
 return out,rows
def test():
 def grid(f,u,v):
  U,V=np.meshgrid(u,v,indexing='ij');P=np.stack(f(U,V),-1);a,b,c,d=P[:-1,:-1],P[1:,:-1],P[1:,1:],P[:-1,1:];return np.concatenate([np.stack([a,b,c],2).reshape(-1,3,3),np.stack([a,c,d],2).reshape(-1,3,3)])
 def box(x,y,z,w,d,h):
  q=[(-1,0),(1,0)];o=[]
  for ax in range(3):
   for s in(-1,1):
    e=np.eye(3)*np.array([w,d,h])/2;c=np.array([x,y,z])+s*e[ax];u,v=e[(ax+1)%3]*s,e[(ax+2)%3];p=[c-u-v,c+u-v,c+u+v,c-u+v];o+=[[p[0],p[1],p[2]],[p[0],p[2],p[3]]]
  return np.array(o)
 def cast(w,d,h,r):
  "a box whose edges and corners are round, its sides bulged a little"
  p=lambda x:np.sign(x)*np.abs(x)**.55
  return grid(lambda U,V:(w/2*p(np.cos(V))*p(np.cos(U)),d/2*p(np.cos(V))*p(np.sin(U)),h/2*p(np.sin(V))),np.linspace(0,2*np.pi,49),np.linspace(-np.pi/2,np.pi/2,25))
 J=dict(parts=[dict(part='pump housing',pieces=['body*'],made='cast',curves=[dict(on='body*',mm=20,seen='rounded edges all round',tol=.45),dict(on='body*',mm=60,seen='bulged side over the wheel',tol=.6),dict(on='body*',mm=25,seen='corner towards the outlet',tol=.6)])])
 pile=[box(0,0,0,.2,.12,.1),box(.05,0,.07,.06,.06,.05),box(-.06,.07,0,.05,.03,.06),box(0,0,-.06,.24,.14,.02)];T=np.concatenate(pile);N=np.concatenate([[f'body{i}']*len(p) for i,p in enumerate(pile)])
 L=[(x,y) for x,y in ((-.1,-.05),(.1,-.05),(.1,.02),(.04,.06),(-.1,.06))];S=np.array([[(*L[i],-.05),(*L[(i+1)%5],-.05),(*L[(i+1)%5],.05)] for i in range(5)]+[[(*L[i],-.05),(*L[(i+1)%5],.05),(*L[i],.05)] for i in range(5)]+[[(*L[0],z),(*L[i],z),(*L[i+1],z)] for z in(-.05,.05) for i in range(1,4)])
 C=cast(.2,.12,.1,.012);ok=lambda T,N:measure(J,T,N)[0]
 a,b,c=ok(T,N),ok(S,['body0']*len(S)),ok(C,['body0']*len(C))
 assert any('simple flat shapes' in x for x in a) and any('plain block' in x for x in a) and any('no rounding' in x for x in a),a
 assert any('simple flat shapes' in x for x in b),b
 assert not c,c
 far=json.loads(json.dumps(J));far['parts'][0]['curves'][0]['mm']=.8;assert any('0.8 mm' in x for x in measure(far,C,['body0']*len(C))[0])
 assert not plan(J)[0],plan(J)
 for k,v,e in(('made','','how the real part'),('made','cut','not cut'),('curves',J['parts'][0]['curves'][:2],'round shapes'),('curves',[dict(on='body*',mm=5,seen='rounded edge here')]*3,'same radius')):
  Q=json.loads(json.dumps(J));Q['parts'][0][k]=v;assert any(e in x for x in plan(Q)[0]),(k,v,plan(Q))
 two=dict(parts=[dict(J['parts'][0],pieces=['body*','foot'],made={'body*':'cast','foot':'moulded'},flat={'foot':'the photo shows a flat square foot'})])
 M=(np.concatenate([C,box(0,0,-.08,.2,.1,.02)]),['body0']*len(C)+['foot']*12);assert not plan(two)[0] and any('sharp corners' in x for x in measure(two,*M)[0]) and not any('simple' in x for x in measure(two,*M)[0])
 print('ok   form check: a pile of boxes, a straight extrusion and a missing rounding are refused, the rounded casting passes')
def main():
 a=sys.argv[1:]
 if '--test' in a:return test()
 S=a[a.index('--shape')+1] if '--shape' in a else None;f=Path([x for x in a if not x.startswith('--') and x!=S][0]);J=load(f)
 if J is None:print('FORM no drawings.json');sys.exit(1)
 if '--plan' in a:out,n=plan(J);ok=f'{n} parts say how the real one is made and which round shapes it has'
 else:
  if not S:
   from assembly_check import named;G=named(f.resolve())
   if not G:print('FORM no finished model to measure: export it, or give --shape');sys.exit(1)
   T,N=np.asarray(G[0],float)/1000,np.array([str(k).split('/')[0] for k in G[1]])
  else:z=np.load(S);T,N=z['T'],z['N']
  out,r=measure(J,T,N);p,_=plan(J);out=p+out;ok=f'{len(r)} cast, forged, moulded or pressed parts are as round as the real ones'
 for x in out:print('FORM',x)
 if not out:print('ok  ',ok)
 sys.exit(bool(out))
if __name__=='__main__':main()
