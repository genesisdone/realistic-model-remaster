"""Cables sit fully in their sockets, and printed words belong where they are and stay clear of hardware.
Usage: python connect_check.py MODEL_LOD0.glb fit.json      python connect_check.py --test
fit.json, metres, Z up as in Blender:
 "plugged": [{"name", "mouth": [x,y,z] middle of the socket or collar mouth, "out": [x,y,z] way the cable leaves, "radius": of the cable, "deep": how far it goes in}]
   a flat cord gives "flat": [half its width, half its thickness] and "across": [x,y,z] the way its width runs, in place of "radius"
 "prints":  [{"name", "at": [x,y,z] middle of the print on its surface, "normal": [x,y,z], "up": [x,y,z], "size": [width, height], "why": the photo or real reason it is there}]
A model without cables or without print says so: "plugged": [] and "prints": []. A missing list fails.
Real things do cover print now and then: "covered": "photo id and why" on that print lets it pass."""
import json,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from seat_check import triangles
ABOVE=.006 # hardware lower than this over a print hides it
GAP=.0005 # widest dark ring allowed round a cable
def unit(v):v=np.asarray(v,float);return v/np.linalg.norm(v)
def hits(T,o,d,far):
 "Distances along one ray to every triangle it crosses."
 a=T[:,0];e,f=T[:,1]-a,T[:,2]-a;h=np.cross(d,f);q=(e*h).sum(1);ok=np.abs(q)>1e-16;q=np.where(ok,q,1);s=o-a;u=(s*h).sum(1)/q;k=np.cross(s,e);v=(k@d)/q;t=(f*k).sum(1)/q
 return np.sort(t[ok&(u>=-1e-6)&(v>=-1e-6)&(u+v<=1+1e-6)&(t>0)&(t<far)])
def near(T,c,r):return T[(T.min(1)<=c+r).all(1)&(T.max(1)>=c-r).all(1)]
def cable(T,p):
 m=np.array(p['mouth'],float);o=unit(p['out']);fl=p.get('flat');r=float(max(fl) if fl else p['radius']);deep=float(p['deep']);u=np.cross(o,(0,0,1) if abs(o[2])<.8 else (1,0,0)) if not fl else np.array(p['across'],float);u=unit(u-o*(u@o));w=np.cross(o,u);Q=near(T,m,deep+8*r);bad=[]
 if deep<.002:bad.append('goes in less than 2 mm')
 W=np.linspace(0,2*np.pi,16,endpoint=False)+.1;A=[np.cos(a)*u+np.sin(a)*w for a in W];rs=[1/np.hypot(np.cos(a)/fl[0],np.sin(a)/fl[1]) if fl else r for a in W] # how far the skin of the cord is, every way
 def ring(x):return sum(bool(((h>.72*q)&(h<1.12*q)).any()) for h,q in ((hits(Q,m+o*x,a,2*r),q) for a,q in zip(A,rs)))/16
 if ring(-(deep-.0006))<.8:bad.append(f'does not reach {deep*1000:.0f} mm into its socket')
 if ring(.0015)<.8:bad.append('is not in line with its socket where it comes out')
 n=sum(not len(hits(Q,m+a*(q+GAP)+o*.002,-o,.0032)) for a,q in zip(A,rs))
 if n>1:bad.append(f'leaves an open gap round {n} of 16 points of the mouth')
 return bad
def printed(T,p):
 c=np.array(p['at'],float);n=unit(p['normal']);y=unit(p['up']);x=np.cross(y,n);W,H=p['size'];Q=near(T,c,max(W,H)*.6+.02);bad=[];over=miss=0;m=0
 for i in np.linspace(-.5,.5,21):
  for j in np.linspace(-.5,.5,9):
   o=c+x*W*i+y*H*j;m+=1;h=hits(Q,o+n*.0004,n,ABOVE);over+=len(h)>0;miss+=not len(hits(Q,o+n*.0004,-n,.0012))
 if not str(p.get('why','')).strip():bad.append('has no photo or real reason to be there')
 if over>.01*m and not p.get('covered'):bad.append(f'lies under hardware at {over} of {m} points')
 if miss>.04*m:bad.append(f'runs off its surface or over a hole at {miss} of {m} points')
 return bad
def check(T,fit):
 out=[]
 for k in('plugged','prints'):
  if k not in fit:out.append(f'no "{k}" list in fit.json. List every '+('cable end' if k=='plugged' else 'word and label')+', or write [] if there is none')
 for p in fit.get('plugged',[]):out+=[f"cable {p['name']}: {b}" for b in cable(T,p)]
 R=fit.get('prints',[])
 for p in R:out+=[f"print {p['name']}: {b}" for b in printed(T,p)]
 for i,a in enumerate(R):
  for b in R[:i]:
   n=unit(a['normal']);d=np.array(a['at'],float)-b['at']
   if n@unit(b['normal'])>.98 and abs(d@n)<.001:
    y=unit(a['up']);x=np.cross(y,n)
    if abs(d@x)<(a['size'][0]+b['size'][0])/2 and abs(d@y)<(a['size'][1]+b['size'][1])/2:out.append(f"prints {b['name']} and {a['name']} run into each other")
 return out
def test():
 def grid(f,n,m):
  P=np.array([[f(i/n,j/m) for j in range(m+1)] for i in range(n+1)],float);return np.array([t for i in range(n) for j in range(m) for t in((P[i,j],P[i+1,j],P[i+1,j+1]),(P[i,j],P[i+1,j+1],P[i,j+1]))])
 tube=lambda r,a,b,dx=0:grid(lambda s,t:(r*np.cos(6.28318531*s)+dx,a+(b-a)*t,r*np.sin(6.28318531*s)),20,1)
 lip=lambda r,R,y:grid(lambda s,t:((r+(R-r)*t)*np.cos(6.28318531*s),y,(r+(R-r)*t)*np.sin(6.28318531*s)),20,1)
 wall=grid(lambda s,t:(s*.1-.05,0,t*.1-.05),1,1);C=dict(name='hose',mouth=[0,.02,0],out=[0,1,0],radius=.004,deep=.01);F=lambda **k:dict(dict(plugged=[],prints=[]),**k)
 good=np.concatenate([wall,tube(.004,.008,.06),tube(.0055,0,.02),lip(.0039,.0055,.02)])
 assert not check(good,F(plugged=[C])),'a seated hose must pass'
 assert check(np.concatenate([wall,tube(.004,.018,.06),tube(.0055,0,.02),lip(.0039,.0055,.02)]),F(plugged=[C])),'a hose only 2 mm in must fail'
 assert check(np.concatenate([wall,tube(.004,.008,.06),tube(.0055,0,.02),lip(.005,.0055,.02)]),F(plugged=[C])),'a loose collar must fail'
 assert check(np.concatenate([wall,tube(.004,.008,.06,.003),tube(.0055,0,.02),lip(.0039,.0055,.02)]),F(plugged=[C])),'a hose beside its socket must fail'
 band=lambda a,b,dx=0:grid(lambda s,t:(.0025*np.cos(6.28318531*s)+dx,a+(b-a)*t,.00125*np.sin(6.28318531*s)),20,1);face=grid(lambda s,t:(s*.008-.004,.02,t*.007-.0035),1,1);B=dict(name='flat cord',mouth=[0,.02,0],out=[0,1,0],flat=[.0025,.00125],across=[1,0,0],deep=.005)
 assert not check(np.concatenate([wall,band(.014,.06),face]),F(plugged=[B])),'a flat cord in its plug must pass'
 assert check(np.concatenate([wall,band(.014,.06,.0015),face]),F(plugged=[B])),'a flat cord beside its place must fail'
 assert check(np.concatenate([wall,band(.018,.06),face]),F(plugged=[B])),'a flat cord only 2 mm in must fail'
 assert check(np.concatenate([wall,band(.014,.06),face]),F(plugged=[dict(B,across=[0,0,1])])),'a flat cord turned on edge must fail'
 P=lambda x,z=.03,**k:dict(dict(name='label',at=[x,0,z],normal=[0,1,0],up=[0,0,1],size=[.02,.004],why='photo'),**k);nut=np.concatenate([wall,lip(0,.007,.0012),tube(.007,0,.0012)])
 assert not check(nut,F(prints=[P(0)])),'clear print must pass'
 assert check(nut,F(prints=[P(0,.005)])),'print under a washer must fail'
 assert not check(nut,F(prints=[P(0,.005,covered='photo x: washer sits on the word')])),'a real case with its photo must pass'
 assert check(nut,F(prints=[P(0,why='')])),'print without a reason must fail'
 assert check(nut,F(prints=[P(.045)])),'print over the edge must fail'
 assert check(nut,F(prints=[P(0),dict(P(.01),name='b')])),'prints on top of each other must fail'
 assert check(nut,{}),'missing lists must fail'
 print('connect: 4 good cases pass, 11 bad ones fail')
if __name__=='__main__':
 A=sys.argv[1:]
 if A==['--test']:test();sys.exit()
 fit=json.loads(Path(A[1]).read_text(encoding='utf8'));bad=check(triangles(A[0]),fit)
 for b in bad:print('CONNECT',b)
 print('connect',('FAILED' if bad else f"ok ({len(fit['plugged'])} cables, {len(fit['prints'])} prints)"));sys.exit(bool(bad))
