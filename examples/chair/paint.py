"""Office chair: paints both sheets piece by piece from scans, the baked shape and real positions (mm). It has its own Piece class, an early version of the one in kit/painter.py."""
import sys,json,zlib,numpy as np,cv2 as cv
from functools import lru_cache
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import scans as sc
from pbr import write_set
import settings
D=Path('.').resolve();I=json.loads((D/'art/islands.json').read_text());sat=lambda a:np.clip(a,0,1);LAST=[None,0,1]
def n(a):
 "Even swing round zero. Strips that were cut from one long wall share the scan's own middle and spread, so their tone runs on."
 return np.clip((a-LAST[1])/LAST[2],-3,3).astype('f') if a is LAST[0] else sc.norm(a)
G=lambda x,y,cx,cy,a,b:np.exp(-((x-cx)/a)**2-((y-cy)/b)**2)
step=lambda a,lo,hi:sat((a-lo)/(hi-lo))**2*(3-2*sat((a-lo)/(hi-lo)))
@lru_cache(60)
def small(id,kind,f):
 a=rust(id) if kind=='Rust' else sc.raw(id,kind);return cv.resize(a,None,fx=f,fy=f,interpolation=cv.INTER_AREA) if f<.99 else a
@lru_cache(4)
def rust(id):
 "How brown each point of a rusted scan is."
 r=sc.ROWS[id];a=cv.imread(str(Path(r['folder'])/r['maps']['Color'])).astype('f');return cv.GaussianBlur(sat((a[...,2]-a[...,0]-18)/70),(0,0),.8)
class Piece:
 def __init__(s,key,t,maps):
  s.key,s.t=key,t;g=6;w,h=(t['h'],t['w']) if t['turned'] else (t['w'],t['h']);s.s=t['s'];s.y0,s.x0=max(0,t['y']-g),max(0,t['x']-g);s.y1,s.x1=min(t['N'],int(t['y']+h*s.s)+g+1),min(t['N'],int(t['x']+w*s.s)+g+1);s.box=np.s_[s.y0:s.y1,s.x0:s.x1]
  yy,xx=np.mgrid[s.y0:s.y1,s.x0:s.x1].astype('f');a,b=(xx-t['x'])/s.s,(yy-t['y'])/s.s;s.u,s.v=(b,a) if t['turned'] else (a,b);s.P=maps['place'][s.box].astype('f');s.N=maps['dir'][s.box].astype('f');s.ao=sat(maps['ao'][s.box].astype('f'));s.on=maps['on'][s.box];b=key.split('.')[0];s.base=zlib.crc32(b.encode());s.du,s.dv=t.get('at',(0.,0.)) if '.' in key else (0.,0.);s.long=max(max(q['w']+q.get('at',(0,0))[0],q['h']+q.get('at',(0,0))[1]) for k_,q in I.items() if k_.split('.')[0]==b and '.' in k_) if '.' in key else max(t['w'],t['h']);s.seed=zlib.crc32(key.encode());s.rng=np.random.default_rng(s.seed);s.shape=s.u.shape
  s.gu,s.gv=(s.u,s.v) if t['grain']=='u' else (s.v,s.u)
  if t['grain']=='round':cu,cv_=t['w']/2,t['h']/2;r=np.hypot(s.u-cu,s.v-cv_);s.gu,s.gv=np.arctan2(s.v-cv_,s.u-cu)*max(3.,min(cu,cv_)*.7),r
  c=np.zeros(s.shape,'f')
  for ax in(0,1):
   if s.shape[ax]<4:continue
   dP=np.roll(s.P,-1,ax)-np.roll(s.P,1,ax);dN=np.roll(s.N,-1,ax)-np.roll(s.N,1,ax);l=(dP*dP).sum(2);c+=np.where((l<9)&(l>1e-4),(dP*dN).sum(2)/np.maximum(l,.02),0)
  c=cv.GaussianBlur(np.clip(c,-1.5,1.5),(0,0),1.1);s.crest,s.crease=sat(c/.35),sat(-c/.35);s.x,s.y,s.z=s.P[...,0],s.P[...,1],s.P[...,2]
 def S(s,id,kind='Opacity',k=4.,i=0,grain=False):
  """Scan value at every point; k is scan pixels per millimetre. Normal maps come back as slopes in sheet directions."""
  a=s.spread(id,kind,k,i) if kind!='Normal' and not grain and id.startswith(('Surface','Scratches','Fingerprints')) and s.t['grain']!='round' and s.long*k>.6*sc.raw(id,kind).shape[0] else s.once(id,kind,k,i,grain)
  if '.' in s.key and kind!='Normal':b=small(id,kind,min(1.,round(1.05*s.s/k,3)));LAST[:]=[a,float(b.mean()),max(1e-6,float(b.std()))]
  return a
 def spread(s,id,kind,k,i):
  "Several stretches of one scan, each at its own place and turn, melted together along ragged borders, so no patch comes back on a large part."
  key=(id,kind,k,i);s.memo=getattr(s,'memo',{})
  if key in s.memo:return s.memo[key]
  g=np.random.default_rng(s.base+97*i+5);u0,v0,du,dv=s.u,s.v,s.du,s.dv;out=0;tot=0;cells=np.random.default_rng(s.base+i);U,V=u0+du,v0+dv;s.du=s.dv=0.
  for j in range(6): # borders live in the coordinates of the whole wall, so they run on across a cut
   t=g.uniform(0,2*np.pi);s.u,s.v=U*np.cos(t)-V*np.sin(t)+900,U*np.sin(t)+V*np.cos(t)+900;a=s.once(id,kind,k,i+1000+13*j,False);m=cv.GaussianBlur(cells.standard_normal((160,260),dtype='f'),(0,0),4.);m=cv.remap(m/m.std(),np.float32(U/8+20),np.float32(V/8+20),cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT);m=np.exp(np.clip(5.*m,-40,40));out=out+a*m;tot=tot+m
  s.u,s.v,s.du,s.dv=u0,v0,du,dv;s.memo[key]=out/tot;return s.memo[key]
 def once(s,id,kind='Opacity',k=4.,i=0,grain=False):
  f=min(1.,round(1.05*s.s/k,3));a=small(id,kind,f);o=np.random.default_rng(s.base+7*i).uniform(0,2000,2)*f;d=(s.du,s.dv) if not grain or s.t['grain']=='u' else (s.dv,s.du);u,v=(s.gu,s.gv) if grain else (s.u,s.v);u,v=(u,v) if s.t['grain']=='round' else (u+d[0]+2e3/k,v+d[1]+2e3/k);h,w=a.shape[:2]
  r=cv.remap(a,np.float32((u*k*f+o[0])%(w-1)),np.float32((v*k*f+o[1])%(h-1)),cv.INTER_LINEAR)
  if kind!='Normal':return r
  su,sv=r[...,0],r[...,1]
  if grain and s.t['grain']=='round':return r*0
  if grain and s.t['grain']!='u':su,sv=-sv,-su
  return np.dstack([-sv,-su]) if s.t['turned'] else np.dstack([su,sv])
 def slope(s,id,k,deg,i=0,grain=False):
  a=s.S(id,'Normal',k,i,grain);ref=sc.raw(id,'Normal');return a*(np.tan(np.radians(deg))/steep(id))
@lru_cache(40)
def steep(id):a=sc.raw(id,'Normal');return max(1e-4,float(np.percentile(np.hypot(a[...,0],a[...,1]),95)))
mix=lambda c,k,t:c*(1-k[...,None])+np.array(t,'f')*k[...,None]
def axle(p):
 "Direction of the wheel axle: the way the two flat side plates face."
 m=p.N.reshape(-1,3);m=m[(np.abs(m[:,2])<.2)&(np.linalg.norm(m,axis=1)>.5)];w,v=np.linalg.eigh(m.T@m);return v[:,2].astype('f')
def spots(p,seed,mm,cover):
 "Ragged flake field: above zero over about `cover` of the piece."
 g=np.random.default_rng(p.seed+seed);f=lambda m:n(cv.GaussianBlur(g.standard_normal(p.shape,dtype='f'),(0,0),max(.5,m*p.s)));a=f(mm*.35)+.35*f(mm*.1);return a-np.quantile(a[::5,::5],1-cover) if a.size>400 else a-9
def hairs(p,per=1.,mm=(6,70)):
 "Scratches drawn one by one, so no mark ever repeats. per = how many on each 100 cm2."
 g=np.random.default_rng(p.seed+401);H,W_=p.shape;o=np.zeros(p.shape,'uint8');main=g.uniform(0,np.pi)
 for _ in range(int(per*H*W_/p.s**2/1e4*(.8+.4*g.random()))+1):
  l=np.exp(g.uniform(np.log(mm[0]),np.log(mm[1])))*p.s;a=main+g.normal(0,.55) if g.random()<.7 else g.uniform(0,np.pi);b=g.normal(0,.35);t=np.linspace(-.5,.5,14);x=g.uniform(0,W_)+l*t*np.cos(a)-l*b*t*t*np.sin(a);y=g.uniform(0,H)+l*t*np.sin(a)+l*b*t*t*np.cos(a);i0,i1=sorted(g.integers(0,14,2)) if g.random()<.3 else (0,13)
  if i1>i0:cv.polylines(o,[np.int32(np.stack([x,y],1)[i0:i1+1]*16)],False,int(g.uniform(60,255)),1 if g.random()<.82 else 2,cv.LINE_AA,4)
 a=o.astype('f')/255;return sat(a*(.55+.6*sat(p.S('SurfaceImperfections014',i=77)*1.6)))
def thread(p,pitch,deep,ax=(0,0,1)):
 "Real screw thread: depth in mm at every point, running round the axis of the piece."
 a=np.array(ax,'f');P=p.P-np.median(p.P[p.on>0],0) if np.any(p.on>0) else p.P;z=(p.P*a).sum(2);e=np.array((1,0,0) if abs(a[0])<.5 else (0,1,0),'f');f=np.cross(a,e);N=p.N;t=np.arctan2((N*f).sum(2),(N*e).sum(2))/(2*np.pi);w=(z/pitch-t)%1;return -deep*np.clip(np.abs(w-.5)*3.2-.35,0,1)
def lint(p,per=3.,mm=(4,13)):
 "Curled fibres and crumbs drawn one by one: none of them ever comes twice."
 g=np.random.default_rng(p.seed+733);H,W_=p.shape;o=np.zeros(p.shape,'uint8')
 for _ in range(g.poisson(per*H*W_/p.s**2/1e4)):
  m=g.integers(9,17);l=np.exp(g.uniform(np.log(mm[0]),np.log(mm[1])))*p.s;a=g.uniform(0,2*np.pi)+np.cumsum(g.normal(g.normal(0,.22),.24,m));q=np.stack([np.cos(a),np.sin(a)],1).cumsum(0)*l/m+[g.uniform(0,W_),g.uniform(0,H)];cv.polylines(o,[np.int32(q*16)],False,int(g.uniform(70,230)),1,cv.LINE_AA,4)
 for _ in range(g.poisson(per*2.5*H*W_/p.s**2/1e4)):cv.circle(o,(int(g.uniform(0,W_)*16),int(g.uniform(0,H)*16)),int(g.uniform(.12,.4)*p.s*16),int(g.uniform(60,200)),-1,cv.LINE_AA,4)
 return o.astype('f')/255
def relief(p,mm):
 "Slopes of a height drawn in millimetres on the surface."
 dy,dx=np.gradient(cv.GaussianBlur(mm.astype('f'),(0,0),.7));return np.dstack([-dx,dy])*p.s
@lru_cache(1)
def fine_data():
 z=np.load(D/'art/fine.npz');return {k:z[k] for k in z}
def true_surface(p):
 """Difference between the light mesh and the exact smooth surface it stands for, as slopes, and the height of small folds in mm."""
 k=p.key.replace('/','__');F=fine_data()
 if k+'__P' not in F:return None
 from scipy.interpolate import LinearNDInterpolator as L
 P,uv=F[k+'__P'].astype('f8'),F[k+'__uv'].astype('f8');a,b=np.gradient(P,axis=0),np.gradient(P,axis=1);N=np.cross(a,b);l=np.linalg.norm(N,axis=2,keepdims=True);N/=np.maximum(l,1e-9);ok=l[...,0]>1e-6;f=L(uv[ok],np.concatenate([N[ok],P[ok]],1),fill_value=np.nan)
 q=2;u,v=p.u[::q,::q],p.v[::q,::q];o=f(u,v).astype('f');bad=np.isnan(o[...,0]);o[bad]=0;w=cv.resize((~bad).astype('f'),p.shape[::-1],interpolation=cv.INTER_LINEAR);o=cv.resize(o,p.shape[::-1],interpolation=cv.INTER_LINEAR);n_=o[...,:3];n_=n_*np.where((n_*p.N).sum(2)<0,-1,1)[...,None]
 X=cv.GaussianBlur(p.P,(0,0),1.5);gy,gx=np.gradient(X,axis=0),np.gradient(X,axis=1);M=p.N/np.maximum(np.linalg.norm(p.N,axis=2,keepdims=True),1e-6);t=lambda g:(lambda e:e/np.maximum(np.linalg.norm(e,axis=2,keepdims=True),1e-6))(g-(g*M).sum(2,keepdims=True)*M)
 T,U=t(gx),t(-gy);z=np.maximum((n_*M).sum(2),.35);e=cv.erode((p.on>0).astype('uint8'),np.ones((5,5),'uint8'))*step(w,.97,1.);sl=np.dstack([(n_*T).sum(2)/z,(n_*U).sum(2)/z]);sl=np.nan_to_num(np.clip(sl,-1.3,1.3))*e[...,None];b_=lambda a,q_:cv.GaussianBlur(a,(0,0),q_);f1,f2=b_(sl,2.2),b_(e,2.2);sl=np.where((e>.5)[...,None],sl,f1/np.maximum(f2,.02)[...,None])*step(f2,.0,.03)[...,None]*(p.on>0)[...,None];h=((o[...,3:]-p.P)*M).sum(2)*e;return np.nan_to_num(sl).astype('f'),np.nan_to_num(h).astype('f')
def soil(p):
 "Masks every piece shares."
 q=type('q',(),{})();q.film=sat(p.S('SurfaceImperfections016',i=1)*1.5);q.speck=sat(p.S('SurfaceImperfections014',i=2)*1.5);q.lint=lint(p,2.);q.cloud=n(p.S('SurfaceImperfections008',k=3,i=4));q.scr=np.maximum(p.S('Scratches003',i=5,k=3.4),.8*p.S('Scratches002',k=5,i=6));q.hand=p.S('Fingerprints002',k=8,i=7)
 q.low=step(p.z,240,60);q.up=sat(p.N[...,2]);wide=cv.GaussianBlur(p.ao,(0,0),max(1,11*p.s));near=sat(p.ao/np.maximum(wide,.05)) if p.key.endswith('/floor') else p.ao;q.grime=sat(p.crease*.7+1.15*sat(.86-near)*(.5+.7*q.film)+(.16*sat(.6-p.ao)*q.film if p.key.endswith('/floor') else 0)+.10*q.film+.22*q.low*(.4+q.film));q.dust=sat(q.up*(.12+.42*q.film*q.speck+.2*q.speck)*sat(p.ao*1.4)+.3*p.crease*q.film+.3*q.lint);return q
def metal(p,wear,tone_,grain_id,k,deg,rough,haze=.05,oxide=.25,rusty=.0,streak=1.):
 g=p.S(grain_id,'Color',k,11,True);m0=float(sc.raw(grain_id,'Color').mean());h=p.S('Metal055A','Color',2.6,12);hr=n(p.S('Metal055A','Roughness',2.6,12));base=np.array(tone_,'f');v=(1+streak*(g/m0-1))*(1+haze*n(h))
 c=base*np.clip(v,.6,1.35)[...,None];r=rough+.035*hr+.10*streak*(1-g/m0);sl=p.slope(grain_id,k,deg,11,True)+.4*p.slope('Metal055A',2.6,1.2,12);ht=.5+.03*(g/m0-1);m=np.ones(p.shape,'f')
 if not wear:return c,r,m,ht,sl
 q=soil(p);ox=sat(.35+.35*q.cloud)*oxide;c=c*(1-.16*ox[...,None])+ox[...,None]*np.array([10,10,11],'f');r=r+.16*ox
 rub=sat(p.crest*(.45+.5*q.cloud));c=c*(1+.10*rub[...,None]);r=r-.07*rub
 sc_=sat(q.scr*(.5+.5*sat(q.cloud+.3)));c=c*(1+.10*sc_[...,None]);r=r+.05*sc_;ht=ht-.03*sc_
 if rusty:
  spot=p.S('Metal053C','Rust',3.,13);where=sat(p.crease*1.2+1.3*sat(.8-p.ao)+.5*sat(q.cloud-.4))*rusty;ru=step(spot*where,.18,.5);c=mix(c,ru*.85,(104,74,50));r=r+.3*ru;m=m*(1-.8*ru);ht=ht+.02*ru
 return dirt(p,q,c,r,m,ht,sl)
def dirt(p,q,c,r,m,ht,sl,grime=(66,58,48),dust=(140,133,120)):
 k=.55*q.grime;c=mix(c,k,grime);r=r*(1-k)+.72*k;m=m*(1-.75*k);k=.42*q.dust;c=mix(c,k,dust);r=r*(1-k)+.88*k;m=m*(1-.8*k);return c,r,m,ht,sl
def steel(p,w):
 c,r,m,h,s=metal(p,w,(181,180,177),'Metal009',4.2,2.6,.36,.05,.3,.55,.8)
 if w:
  q=soil(p);col=np.hypot(p.x,p.y)<48 # shoes on the column, hands on the arm posts, the bracket's slide track on the back post
  k=(np.exp(-((p.z-245)/48)**2)*col+.8*np.exp(-((p.z-530)/50)**2)*(np.abs(p.x)>250))*sat(.15+.6*q.cloud)*(.35+q.scr);k=sat(k);c=mix(c,.55*k,(52,50,48));r=r+.18*k;m=m*(1-.5*k)
  sl_=(p.y>250)*(p.N[...,1]>.6)*(np.abs(p.x)<30);g_=n(p.S('Metal009','Color',9,87,True)) # where the bracket slides: two bright bands, long vertical scores, a scribed line for the height
  if np.any(sl_):
   t=(np.exp(-((np.abs(p.x)-17.5)/5.2)**4)+.35*np.exp(-(p.x/8)**4))*step(p.z,772,806)*step(p.z,985,955)*sl_*sat(.72+.18*g_+.16*q.cloud);c=mix(c,.62*sat(t),(216,213,206));r=r-.12*sat(t)
   g=np.random.default_rng(41);v_=np.zeros(p.shape,'f')
   for _ in range(46):x0=g.choice([-1,1])*g.normal(17,5);z0,l_=g.uniform(780,960),g.uniform(12,90);v_=np.maximum(v_,g.uniform(.3,1)*np.exp(-((p.x-x0-g.normal(0,.006)*(p.z-z0))/g.uniform(.14,.34))**2)*step(np.abs(p.z-z0),l_/2,l_/2-8))
   v_=v_*sl_;c=mix(c,.5*v_,(92,88,82));s=s+relief(p,-.12*v_);r=r+.08*v_;sc_=np.zeros(p.shape,'f') # ring scars where the tip of the clamp screw bit into the bar, as on the photographed post
   for z0 in (823,834.5,858,891,917.5):x0=g.normal(0,1.6);d_=np.hypot(p.x-x0,p.z-z0);sc_=np.maximum(sc_,g.uniform(.35,1)*np.maximum(np.exp(-((d_-g.uniform(2.6,3.3))/.32)**2),.6*np.exp(-((d_-1.5)/.3)**2))*step(np.sin(np.arctan2(p.z-z0,p.x-x0)+g.uniform(0,6)),-.1,.7))
   sc_=sc_*sl_;sc_=cv.GaussianBlur(sc_,(0,0),.5)*sat(.25+.75*q.cloud+.35*g_);c=mix(c,.42*sc_,(104,98,90));s=s+relief(p,-.022*sc_);r=r+.08*sc_
   e_=np.exp(-((np.abs(p.x)-25.4)/1.1)**2)*step(p.z,772,800)*step(p.z,990,960)*sl_*sat(.4+.5*q.cloud);c=mix(c,.6*e_,(140,118,88))
  bk=(np.abs(p.x)<24)*(p.y>250)*(p.N[...,1]>.6);ln=sum(np.exp(-((p.z-z0-.04*p.x)/.35)**2)*(np.abs(p.x-x0)<w0) for z0,x0,w0 in((806,0,15),(792,2,9),(778,-1,14),(764,1,8),(750,0,15)))*bk;c=mix(c,.7*sat(ln),(58,55,51));h=h-.10*sat(ln);r=r+.1*sat(ln)
  if p.key.startswith('column'):d=np.abs(np.arctan2(p.x,p.y))*42;k=np.exp(-(d/.55)**2)*(p.y>0)*(p.z<444);b=np.exp(-((d-3)/2.4)**2)*(p.y>0);c=mix(c,.75*k,(52,48,43));h=h-.14*k+.03*b;c=mix(c,.18*b,(120,112,100));r=r+.08*b
  if p.key.startswith('arm_bar'):
   d=np.abs((np.abs(p.x)-283.5)+(p.z-498.5))*.707;jn=np.exp(-(d/2.2)**2);c=mix(c,.30*jn,(205,203,198));r=r-.05*jn;h=h+.03*jn*p.S('Scratches003',k=5,i=88)
   for d0,b0,k0_,col in((5.2,1.8,.34,(170,138,84)),(9.,2.2,.36,(126,88,72)),(13.,2.4,.30,(84,92,122)),(17.,3.,.18,(140,140,146))):c=mix(c,k0_*np.exp(-((d-d0-.8*q.cloud)/b0)**2),col)
   jl=np.exp(-(d/.28)**2)*sat(.4+.5*q.cloud);c=mix(c,.6*jl,(70,64,56));h=h-.06*jl
  a=(np.abs(p.x)>250)*(p.z>600);r=r-.09*a*q.hand+.03*a
 return c,r,m,h,s
def pan(p,w):
 c,r,m,h,s=metal(p,w,(188,188,185),'Metal009',4.6,2.4,.37,.045,.35,.35,.7)
 if w:
  if p.key.startswith('arm_tray') and 'wall' in p.key: # knocks at the ends that hit desks
   g=np.random.default_rng(zlib.crc32(p.key[:9].encode()));y0,y1=p.y[p.on>0].min(),p.y[p.on>0].max();z0=np.median(p.z);mm=np.zeros(p.shape,'f')
   for k_ in range(7):
    e_=(-168,-150,-120,-60,20,110,160)[k_]+g.uniform(-6,6);x_=(1 if g.random()<.5 else -1);a_,b_=g.uniform(3.5,8),g.uniform(2.6,6);w_=np.exp(-((p.y-9-e_)/a_)**2-((p.z-z0-g.uniform(-9,9))/b_)**2)*((p.N[...,0]*x_>-.2));mm-=g.uniform(.35,.9)*w_;c=mix(c,.25*w_,(120,117,112))
   s=s+relief(p,mm)
  q=soil(p);d=sat(p.S('Scratches005',k=3,i=21)*1.3)*sat(.4+.4*q.cloud);c=c*(1+.10*d[...,None]);h=h-.05*d;b=sat(q.cloud-1.2);h=h-.10*cv.GaussianBlur(b,(0,0),4);k=sat(sat(.92-p.ao)*(.3+q.film));c=mix(c,.25*k,(80,72,60))
 return c,r,m,h,s
def cast(p,w):
 c,r,m,h,s=metal(p,w,(174,174,173),'Metal041A',3.6,2.2,.45,.05,.55,.12,1.)
 q=soil(p);e=n(p.S('Metal041A','Height',9,31));s=s+.8*p.slope('Metal053C',9,3.2,32);h=h+.012*e;r=r+.02*e
 ts=true_surface(p)
 if ts:s=s+ts[0]
 if w:
  k=q.up*step(p.z,190,150)*sat(.25+.5*q.cloud)*step(np.hypot(p.x,p.y),60,170);z=sat(k*(.25+1.4*q.scr));c=c*(1+.16*z[...,None]);r=r-.06*z;h=h-.05*z*q.scr;f=sat(k*sat(q.cloud));c=mix(c,.35*f,(70,67,63));r=r+.12*f;m=m*(1-.35*f)
 return c,r,m,h,s
def axle_dir(p):
 m=p.N.reshape(-1,3);m=m[np.linalg.norm(m,axis=1)>.5];_,v=np.linalg.eigh(m.T@m);return v[:,0]
def bracket(p,w):
 "Folded sheet with thin grey paint, rubbed to the metal on its folds, round the knob and along the slot."
 M=metal(p,w,(170,168,162),'Metal049B',5,2.4,.33,.05,.3,.5,.6);E=enamel(p,w)
 if not w:return E
 q=soil(p);d=np.hypot(p.x,p.z-906);k=sat(step(spots(p,71,2.4,.035)+1.1*p.crest*(.6+.4*q.cloud)+.5*np.exp(-((d-23)/3.5)**2),0,.35));o=[]
 for a,b in zip(E,M):o.append(a*(1-(k[...,None] if a.ndim==3 else k))+b*(k[...,None] if a.ndim==3 else k))
 sr=hairs(p,45,(6,60));o[0]=mix(o[0],.5*sr,(172,170,165));dn=n(p.S('SurfaceImperfections008',k=9,i=72));run=sum(np.exp(-((p.x-x_)/w_)**2)*step(p.z,z_,z_-3)*step(p.z,z_-l_,z_-l_*.4) for x_,z_,w_,l_ in((-45,925,2.,34),(45,887,2.4,22),(-27,949,1.6,30),(12,949,1.4,16),(27,949,1.8,24)))*sat(.55+.4*dn);o[0]=mix(o[0],.6*sat(run),(120,80,50));o[1]=o[1]+.2*sat(run);o[2]=o[2]*(1-.6*sat(run));o[3]=o[3]-.05*k-.03*sr;return tuple(o)
def black(p,w):
 "Black stove enamel of the name holder, chipped to steel along its edges."
 a=n(p.S('PaintedMetal014','Roughness',9,61));c=np.array([30,30,31],'f')*(1+.04*a)[...,None];r=.36+.03*a;m=np.zeros(p.shape,'f');h=np.full(p.shape,.5,'f')+.004*a;s=p.slope('Plastic010',7,5.,64)
 if not w:return c,r,m,h,s
 q=soil(p);k=step(spots(p,5,1.6,.07)+1.1*p.crest*(.55+.5*q.cloud),.1,.5);c=mix(c,k,(150,146,138));m=m+.8*k;h=h-.10*k;c=mix(c,.4*q.scr,(98,96,92));return dirt(p,q,c,r,m,h,s)
def zinc(p,w):
 cas='caster' in p.key;c,r,m,h,s=metal(p,w,(172,170,164),'Metal049B',5,2.4,.33,.05,.3,(.3 if 'hood' in p.key else 1.) if cas else .55,.6);k0=p.key.split('/')[0]
 if k0 in('stem','spring_rod','clamp_stud') or 'studend' in k0 or k0.startswith('stem_end'):
  ax=(0,-1,0) if k0=='spring_rod' else tuple(axle_dir(p)) if 'studend' in k0 else (0,0,1);side=np.abs((p.N*np.array(ax,'f')).sum(2))<.6;pt,dp=dict(stem=(2.4,.95),stem_end=(2.4,.9)).get(k0,(1.6,.55));t=thread(p,pt,dp,ax)*side;h=h+t*p.s/7;c=c*(1+.28*(t/dp+.5)[...,None]*side[...,None]);c=mix(c,(.55 if w else .1)*sat(-t/dp-.45)*side,(40,35,29))
 if k0=='column_cap':
  if w:d_=np.hypot(p.x,p.y);k=np.exp(-((d_-14.5)/4.)**2)*sat(.7+.2*n(p.S('SurfaceImperfections008',k=6,i=19)));c=mix(c,.72*k,(50,43,35));r=r+.22*k;m=m*(1-.6*k)
  a_=np.arctan2(p.y,p.x);k=np.maximum(np.abs(np.sin(a_/2))<.026,np.abs(np.cos(a_/2))<.026)*(np.hypot(p.x,p.y)>43.8);k=cv.GaussianBlur(k.astype('f'),(0,0),.7);c=mix(c,.7*k,(58,53,47));h=h-.5*k;m=m*(1-.6*k);r=r+.4*k
 if w:
  q=soil(p)
  if cas and 'hood' in p.key:sp=n(cv.GaussianBlur(p.rng.standard_normal(p.shape,dtype='f'),(0,0),.16*p.s))+.9*n(cv.GaussianBlur(p.rng.standard_normal(p.shape,dtype='f'),(0,0),.55*p.s));flat=np.abs((p.N*axle(p)).sum(2));crown=step(1-flat,.25,.8);k=sat(crown*(.42+.45*sat(.5+.5*q.cloud))+.10)*(1. if 'caster0' in p.key else .6);k=k*(.35+.65*step(sp+3.2*k,1.1,2.3));c=mix(c,k*(.55+.4*sat(.6+.4*n(p.S('Metal053C','Color',9,42)))),(92,66,45));r=r+.28*k;m=m*(1-.75*k);h=h+.02*k
  if any(a in p.key for a in('stem','spring','shaft','clamp_stud')):k=sat(.55+.3*q.cloud);c=mix(c,.55*k,(44,38,31));r=r*(1-k)+.27*k;m=m*(1-.6*k)
 return c,r,m,h,s
def brass(p,w):return metal(p,w,(176,154,108),'Metal049B',6,2.4,.34,.05,.35,.2,.6)
def weld(p,w):
 c,r,m,h,s=metal(p,w,(132,128,122),'Metal041A',8,3,.5,.08,.5,.9,1.);b=np.sin(p.v*2*np.pi/1.9+1.2*np.sin(p.u*1.3))
 return c*(1+.06*b[...,None]),r,m,h+.06*b,s+1.2*p.slope('Metal053C',9,5,51)
def enamel(p,w):
 if p.key.startswith(('shell_rib','pan_rib','dimple')):p.ao=np.clip(.88+.12*p.ao,0,1);p.crest=p.crest*.12;p.crease=p.crease*0 # pressed out of the sheet itself: no joint, no dirt line
 a=n(p.S('PaintedMetal014','Roughness',9,61));c=np.broadcast_to(np.array([125,128,128],'f'),(*p.shape,3))*(1+.018*n(p.S('Metal041A','Color',6,62)))[...,None];r=.47+.02*a;m=np.zeros(p.shape,'f');h=np.full(p.shape,.5,'f');s=.9*p.slope('Metal041A',8,3.,63)+p.slope('Plastic010',7,6.,64)
 if not w:return c,r,m,h+.002*a,s
 q=soil(p);c=c*(1+.03*q.cloud)[...,None];ch=step(p.S('PaintedMetal014','Rust',5.5,65)*sat(1.5*p.crest*(.55+.5*q.cloud)+.42*sat(q.cloud-1.)),.32,.42);ch=cv.GaussianBlur(ch,(0,0),.7)
 sr=sat(p.S('Scratches003',k=2.6,i=66)*1.4)*sat(.25+.5*q.cloud);c=mix(c,.45*sr,(168,170,170));h=h-.05*sr;c=mix(c,ch,(150,146,140));m=m+.8*ch;r=r*(1-ch)+.42*ch;h=h-.08*ch
 big=p.key.startswith(('back_shell','seat_pan'));ex=np.zeros(p.shape,'f')
 if big or p.key.startswith(('shell_rib','pan_rib','dimple')):
  far=n(p.S('SurfaceImperfections008',k=.8,i=81));ho=sum(np.exp(-(np.hypot(p.x-a_,p.y-b_)/17)**2) for a_,b_ in((-150,-60),(150,-60),(0,-172),(-120,130),(120,130)))*(p.z<530)*(p.z>510);edge=np.exp(-np.minimum(np.minimum(p.u,p.t['w']-p.u),np.minimum(p.v,p.t['h']-p.v)).clip(0)/9.) if big and hasattr(p,'u') else 0*far;zone=1.25*step(far,1.15,2.1)+.8*ho+.9*edge*sat(.4+.5*q.cloud)+.8*p.crest*(.5+.4*q.cloud);ex=step(.42*spots(p,21,5.5,.30)+.20*spots(p,27,1.6,.3)+zone-1.15,0,.22);sr2=hairs(p,16,(8,150));c=mix(c,.6*sr2,(176,174,168));h=h-.07*sr2;m=m+.3*sr2
  lone=step(spots(p,22,1.7,.0022),0,.3);ex=np.maximum(ex,lone);bro=step(spots(p,23,3.4,.34),-.1,.6)*ex;c=mix(c,ex,(146,141,133));c=mix(c,bro,(88,60,42));m=m*(1-ex)+.75*ex*(1-bro);r=r*(1-ex)+(.45+.35*bro)*ex;h=h-.12*ex;ha=sat(cv.GaussianBlur(bro,(0,0),3.*p.s*.5)*2-ex);c=mix(c,.42*ha,(132,96,66));ch=np.maximum(ch,ex)
  run=sat(far-.35)*sat(.4+.5*n(p.S('SurfaceImperfections014',k=1.6,i=83)));c=mix(c,.26*run,(118,98,74));r=r+.10*run
 if p.key.startswith(('arm_ear','housing','sleeve')): # old grease squeezed out of the pivot and run down
  d_=np.hypot(p.y+54,p.z-474);f_=n(p.S('SurfaceImperfections008',k=7,i=91));ax_=np.abs(p.x)>44;k=np.exp(-((d_-9.5-1.2*f_)/4.2)**2)*ax_;k=np.maximum(k,.9*np.exp(-((p.y+54+1.5*f_)/3.4)**2)*step(p.z,474,466)*step(p.z,438,456)*ax_)
  if p.key.startswith('sleeve'):k=np.maximum(k,step(np.abs(p.x),30,42)*sat(.55+.3*f_))
  k=sat(k*(.95+.25*f_));c=mix(c,.88*k,(38,32,25));r=r*(1-k)+.30*k;m=m*(1-k);s=s*(1-.7*k)[...,None]+relief(p,.35*k)
 if p.key=='seat_pan/floor': # spot welds of the rib plates inside, and the draw marks of the press at the corners
  mm=np.zeros(p.shape,'f')
  for i_,(a_,b_) in enumerate([(sx*x_,y_) for sx in(-1,1) for x_,y_ in((108,-160),(150,-168),(204,60),(204,110),(120,150),(66,158),(172,-62),(172,-8))]):
   d_=np.hypot(p.x-a_-((i_*37)%7-3),p.y-b_-((i_*53)%9-4));mm-=.42*np.exp(-(d_/2.6)**4);mm+=.16*np.exp(-((d_-4.2)/1.2)**2);k=np.exp(-((d_-3.4)/.8)**2)*sat(.55+.4*q.cloud);c=mix(c,.42*k,(96,82,66))
  for sx in(-1,1):
   for sy in(-1,1):
    t_=np.arctan2(sy*p.y-120,sx*p.x-165);d_=np.hypot(sx*p.x-165,sy*p.y-120);mm+=.22*np.sin(t_*15+sx+2*sy)*step(d_,34,62)*(sx*p.x>165)*(sy*p.y>120)
  s=s+relief(p,mm)
 rim=sat(cv.GaussianBlur(ch,(0,0),2.4)*1.6-ch);c=mix(c,.45*rim,(112,82,56));hole=sum(np.exp(-((np.hypot(p.x-a_,p.y-b_)-6)/4)**2) for a_,b_ in((-150,-60),(150,-60),(0,-172),(-120,130),(120,130)))*(p.z<530)*(p.z>510);k=sat(hole*(.5+.35*q.cloud));c=mix(c,.6*k,(116,78,50));r=r+.2*k
 return dirt(p,q,c,r,m,h,s)
def rubber(p,w):
 a=n(p.S('Rubber004','Color',9,71));c=np.array([50,50,52],'f')*(1+.05*a)[...,None];r=.72+.03*a;m=0*r;h=.5+.01*a;s=p.slope('Rubber004',9,7,71)
 if p.t['grain']=='round': # moulded ring and size number on the side of the wheel
  e_,f_=p.u-p.t['w']/2,p.v-p.t['h']/2;d_=np.hypot(e_,f_);im=np.zeros((240,240),'uint8');cv.putText(im,'2',(62,200),cv.FONT_HERSHEY_DUPLEX,7.,255,20,cv.LINE_AA);q_=cv.remap(cv.GaussianBlur(im,(0,0),5).astype('f')/255,np.float32(120+(e_)/5.2*240),np.float32(120-(f_+15.6)/5.2*240),cv.INTER_LINEAR,borderValue=0)
  mm=.55*np.exp(-((d_-18.9)/.55)**2)-.5*np.exp(-((d_-11.8)/.7)**2)+.5*q_;s=s+relief(p,mm);c=c*(1+.10*sat(mm*2))[...,None]
 if not w:return c,r,m,h,s
 q=soil(p);tread=(p.key.endswith(('w3','w2','w4')))*sat(.35+.4*q.cloud);k=sat(.45*q.film+.55*tread*q.speck+.15);c=mix(c,.6*k,(118,112,102));r=r+.12*k;c=mix(c,.4*q.scr,(120,117,111));h=h-.05*q.scr
 if p.t['grain']!='round': # nicks in the tread, one flat worn spot
  g=np.random.default_rng(p.seed);mm=np.zeros(p.shape,'f')
  for _ in range(7):a_=g.normal(0,.5);x_,y_=p.u-g.uniform(0,p.t['w']),p.v-g.uniform(4,p.t['h']-4);d_=x_*np.cos(a_)+y_*np.sin(a_);e_=-x_*np.sin(a_)+y_*np.cos(a_);mm-=g.uniform(.4,1.)*np.exp(-(d_/g.uniform(1.4,3.6))**2-(e_/.42)**2)
  s=s+relief(p,mm);c=c*(1-.45*sat(-mm))[...,None]
 else: # hair wound round the axle
  g=np.random.default_rng(p.seed);o=np.zeros(p.shape,'uint8');C_=((p.t['w']/2-p.u[0,0])*p.s,(p.t['h']/2-p.v[0,0])*p.s) if not p.t['turned'] else ((p.t['h']/2-p.v[0,0])*p.s,(p.t['w']/2-p.u[0,0])*p.s)
  for _ in range(16):a_=g.uniform(0,6.3)+np.linspace(0,g.uniform(1,5),26);d_=(g.uniform(9.4,12.8)+g.normal(0,.5)*np.sin(a_*g.uniform(1,3)))*p.s;cv.polylines(o,[np.int32(np.stack([C_[0]+d_*np.cos(a_),C_[1]+d_*np.sin(a_)],1)*16)],False,int(g.uniform(90,240)),1,cv.LINE_AA,4)
  k=o.astype('f')/255;c=mix(c,.75*k,(74,60,46));h=h+.08*k
 return c,sat(r),m,h,s
def plastic(p,w):
 a=n(p.S('Plastic013B','Roughness',8,81));c=np.array([31,31,31],'f')*(1+.03*a)[...,None];r=.42+.03*a;m=0*r;h=.5+.004*a;s=p.slope('Plastic010',8,4.5,82)
 if not w:return c,r,m,h,s
 q=soil(p);r=r-.10*p.crest*(.5+q.hand);c=c+(20*p.crest*sat(.4+.5*q.cloud)+22*q.scr)[...,None];h=h-.04*q.scr;
 if p.key.startswith('knob'):
  y_=p.y-LEAN_*(p.z-906);v_=np.abs(p.N[...,1])<.35;y0=np.median(y_[v_&(p.on>0)]) if np.any(v_&(p.on>0)) else -1e4;mm=.28*np.exp(-((y_-y0)/.42)**2)*v_;d_=np.hypot(p.x,p.z-906);mm+=.3*np.exp(-((d_-9)/.6)**2)*(~v_)-.5*np.exp(-(d_/2.6)**2)*(~v_)
  ch=step(spots(p,9,1.5,.008)+.9*p.crest*(.4+.6*q.cloud),.3,.8);mm-=.22*ch;c=mix(c,.7*ch,(74,72,69));r=r+.2*ch;s=s+relief(p,mm);c=mix(c,.5*sat(.96-p.ao)*v_*sat(.8+.3*q.cloud),(112,103,90))
 k=sat(.75*p.crease+.8*sat(.85-p.ao)+.25*q.film);c=mix(c,.45*k,(122,115,103));r=r+.28*k;return c,r,m,h,s
def dark(p,w):a=n(p.S('Rubber004','Roughness',4,91));return np.array([62,48,34] if p.key.startswith(('seat_pan','back_shell','seat_boxing')) else [24,23,22],'f')*(1+.1*a)[...,None],.86+.02*a,0*a,.5+.01*a,p.slope('Rubber004',4,5,91)
LEAN_=.0749
def printed(p):
 """Label artwork, drawn upright and sampled where a runs right and b runs up."""
 W_,H_=p.t['w'],p.t['h'];q=12;im=Image.new('RGB',(int(W_*q),int(H_*q)),(226,221,204));d=ImageDraw.Draw(im);X=W_*q/2
 def t(txt,y,mm,f='arial.ttf',c=(48,60,58),x=None,gap=.0,a='mm'):
  o=settings.font_named(f,int(mm*q*1.36));w=sum(o.getlength(i)+gap*q for i in txt)-gap*q;x0=(X if x is None else x*q)-(w/2 if a=='mm' else 0)
  for i in txt:d.text((x0,y*q),i,font=o,fill=c,anchor='lm');x0+=o.getlength(i)+gap*q
 if p.key.startswith('label'):
  t('ULTOR',6.6,3.3,gap=.75);t('CHAIRS',13.2,3.1,'arialbd.ttf',gap=.12);t('55SCB  DEC 6 1973',21.2,3.7,'cour.ttf',(112,112,108),gap=.1);t('ULTOR BUSINESS FURNITURE, INC.',31.,2.5,gap=.12)
 elif p.key.startswith('tag'):
  R=(196,88,70);t('PROPERTY OF',5.2,2.4,c=R,gap=.45);t('Ultor Corrections',13.,3.7,'timesi.ttf',R);d.line([(30*q,18.6*q),(54*q,18.6*q)],R,2);t('DO NOT REMOVE',24.4,1.9,c=R,x=6,gap=.25,a='l');t('N',24.,3.5,'arialbd.ttf',R,x=54,a='l');t('o',22.9,2.3,'arialbd.ttf',R,x=57.6,a='l');d.line([(57.7*q,24.9*q),(59.4*q,24.9*q)],R,3);t('2915',24.,3.5,'arialbd.ttf',R,x=62,a='l')
 else:
  t('7',H_/2,5.6,'segoepr.ttf',(38,52,120))
 a=np.asarray(im).astype('f');a=cv.GaussianBlur(a,(0,0),max(.4,q/p.s*.42));return cv.remap(a,np.float32(np.clip(p.u*q,0,a.shape[1]-1)),np.float32(np.clip((H_-p.v)*q,0,a.shape[0]-1)),cv.INTER_LINEAR)
def paper(p,w):
 face=p.key.endswith('_top');c=printed(p) if face else np.broadcast_to(np.array([222,216,198],'f'),(*p.shape,3)).copy();a=n(p.S('Paper001','Color',10,95));c=c*(1+.012*a)[...,None];r=.5+.02*a;m=0*r;h=.5+.006*a;s=p.slope('Paper001',10,5,95)
 if not w or not face:return c,r,m,h,s
 q=soil(p);e=np.minimum(np.minimum(p.u,p.t['w']-p.u),np.minimum(p.v,p.t['h']-p.v));k=np.exp(-np.maximum(e,0)/2.4);c=c*(1-(.10+.16*k)[...,None]*np.array([.35,.6,1],'f'));rub=sat(G(p.u,p.v,p.t['w']*.72,p.t['h']*.6,12,7)*1.1*(.6+.4*q.cloud));c=mix(c,.42*rub,(206,199,178));sp=step(q.speck*q.film,.45,.8);c=mix(c,.35*sp,(120,104,80));c=mix(c,.4*np.exp(-np.maximum(e,0)/.35),(96,86,70));c=mix(c,.3*sat(q.scr),(188,180,160))
 if p.key.startswith(('label','tag')): # one corner has come loose and curls
  e_=(p.t['w']-p.u)+(p.v if p.key[0]=='l' else p.t['h']-p.v);mm=1.5*step(e_,15,4);s=s+relief(p,mm)*.8;f_=np.exp(-((e_-14.6)/.6)**2);c=mix(c,.5*f_,(150,138,112));c=c*(1-.20*step(e_,17,14.6)*step(e_,9,14)[...,None][...,0])[...,None];c=mix(c,.45*step(e_,7,2),(120,98,70))
 return c,r+.05*k,m,h-.02*q.scr,s
def cracks(p,cx,cy,rad,seed):
 """Worn-through skin as on the photographed seat: ragged flakes where it is worst, short hairline splits around them."""
 f=G(p.x,p.y,cx,cy,rad[0],rad[1])*(.8+.35*n(p.S('SurfaceImperfections008',k=8,i=seed)));fl=p.S('Metal053C','Rust',17,seed)*.65+.35*p.S('PaintedMetal014','Rust',11,seed+1);flake=step(fl*sat(1.5*f-.35),.33,.42)
 w=n(cv.GaussianBlur(p.rng.standard_normal(p.shape,dtype='f'),(0,0),1.3*p.s))*1.6;w2=n(cv.GaussianBlur(p.rng.standard_normal(p.shape,dtype='f'),(0,0),1.1*p.s))*1.4
 g=np.random.default_rng(seed);m=int(p.shape[0]*p.shape[1]/(p.s*6.)**2);a=np.full(p.shape,255,'uint8');a[g.integers(0,p.shape[0],m),g.integers(0,p.shape[1],m)]=0;_,l=cv.distanceTransformWithLabels(a,cv.DIST_L2,5,labelType=cv.DIST_LABEL_PIXEL)
 yy,xx=np.mgrid[0:p.shape[0],0:p.shape[1]].astype('f');l=cv.remap(l.astype('f'),xx+w*p.s*.32,yy+w2*p.s*.32,cv.INTER_NEAREST);e=((l!=np.roll(l,1,0))|(l!=np.roll(l,1,1))).astype('f');hair=cv.GaussianBlur(e,(0,0),.55)*1.5*step(n(p.S('SurfaceImperfections008',k=14,i=seed+2))+2.2*f,.9,1.9)
 cut=sat(np.maximum(flake,.75*hair*step(f,.18,.5)));lip=sat(cv.GaussianBlur(cut,(0,0),2.)*1.7-cut);return cut,lip
def vinyl(p,w):
 a=n(p.S('Leather032','Color',13,101));b=n(p.S('Leather026','Color',5,102));c=np.array([33,32,31],'f')*(1+.07*a+.03*b)[...,None];r=.47+.025*n(p.S('Leather032','Roughness',13,101))+.015*b;m=0*r;ht=n(p.S('Leather032','Height',13,101));h=.5+.012*ht;s=1.*p.slope('Leather032',13,15,101)
 ts=true_surface(p);fold=np.zeros(p.shape,'f')
 if ts:s=s+ts[0];fold=ts[1]-cv.GaussianBlur(ts[1],(0,0),9*p.s);c=c*(1-.38*sat(-fold/1.3)+.10*sat(fold/1.))[...,None]
 p.crest=cv.GaussianBlur(p.crest,(0,0),5*p.s)*.9 if ts else p.crest
 seat='seat_cushion' in p.key;back='back_cushion' in p.key;arm='arm_pad' in p.key
 if seat or back: # stitched line inside the welt
  o=np.uint8(p.on);L=max(cv.findContours(o,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_NONE)[0],key=len)[:,0];z=np.full(p.shape,255,'uint8');z[L[:,1],L[:,0]]=0;d,lab=cv.distanceTransformWithLabels(z,cv.DIST_L2,5,labelType=cv.DIST_LABEL_PIXEL);d/=p.s;q=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(L,axis=0),axis=1))])/p.s;T=np.zeros(lab.max()+1);T[lab[L[:,1],L[:,0]]]=q;t=T[lab]%4.4
  at=9. if seat else 7.;thread=np.exp(-((d-at)/.5)**4)*sat((3.3-t)/.4)*sat(t/.4)*p.on;groove=np.exp(-((d-at)/1.4)**2)*p.on;h=h-.10*groove+.13*thread;c=mix(c*(1-.12*groove[...,None]),.8*thread,(70,68,64));r=r+.12*thread
 if seat: # sewn pleats in the corners
  for x_,y_,a_,b_ in fine_data()['pleat']:
   d_=(p.x-x_)*a_+(p.y-y_)*b_;e_=-(p.x-x_)*b_+(p.y-y_)*a_;k=step(d_,9,12)*step(d_,56,50)*(p.N[...,2]>.1);t=d_%4.4;th=np.exp(-((np.abs(e_)-2.6)/.42)**4)*sat((3.3-t)/.4)*sat(t/.4)*k;gr=np.exp(-(e_/.55)**2)*k;c=mix(c*(1-.55*gr[...,None]),.8*th,(70,68,64));h=h+.13*th;r=r+.12*th
 if arm: # cover folded over and stitched at both ends
  sg=1 if np.median(p.x[p.on>0])>0 else -1;a_=np.radians(6.2)*sg;dx_,dy_=p.x-sg*284.5,p.y-9.;b_=(a_,-a_)[int(np.ptp((dx_*np.cos(a_)+dy_*np.sin(a_))[p.on>0])>np.ptp((dx_*np.cos(a_)-dy_*np.sin(a_))[p.on>0]))];e_=np.abs(dy_*np.cos(b_)-dx_*np.sin(b_))-156.5;x_=dx_*np.cos(b_)+dy_*np.sin(b_);t=x_%4.4;k=(np.abs(x_)<31)*(p.N[...,2]>.05);th=np.exp(-(e_/.42)**4)*sat((3.3-t)/.4)*sat(t/.4)*k;gr=np.exp(-((e_-3.6)/.55)**2)*k;c=mix(c*(1-.55*gr[...,None]),.85*th,(74,72,67));h=h+.13*th-.12*gr;r=r+.12*th
 if not w:return c,r,m,h,s
 q=soil(p);q.scr=hairs(p,9 if seat else 11,(4,60))*sat(.45+.5*q.cloud);press=np.zeros(p.shape,'f')
 if seat:press=sat(G(p.x,p.y,0,-20,170,140))
 if back:press=sat(G(p.x,p.z,0,955,105,60))
 if arm:press=sat(G(p.y,0,60,0,70,1)*step(p.N[...,2],.35,.95)+.5*p.crest)
 press=sat(press*(.85+.22*q.cloud));r=r+.035-.075*press*(.55+.6*sat(.6+.4*n(p.S('SurfaceImperfections014',k=1.3,i=36))));s=s*(1-.28*press)[...,None];c=mix(c*(1+.16*press)[...,None],.20*press,(82,77,70))
 edge=sat(p.crest*(.5+.6*q.cloud));c=mix(c,.55*edge,(98,92,83));c=mix(c,sat(.62*q.scr*sat(.3+.6*q.cloud)),(104,99,91));r=r+.10*q.scr;h=h-.03*q.scr
 fine=step(n(p.S('SurfaceImperfections008',k=6,i=9)),.2,2.4);c=mix(c,.12*fine,(112,106,96));r=r+.06*fine
 if seat:
  for cx,cy,rad,sd in((-196,-150,(46,30),3),(150,-176,(40,14),8),(20,-190,(60,8),12),(206,-60,(16,34),15)):
   cut,lip=cracks(p,cx,cy,rad,sd);c=mix(c,cut,(158,146,122));r=r*(1-cut)+.9*cut;h=h-.16*cut+.09*lip;c=mix(c,.35*lip,(84,80,74))
 if back: # cut on the upper edge with cotton showing, as on the photographed green chair
  d=np.hypot((p.x-104)*.8+(p.z-1036)*.6,((p.z-1036)*.8-(p.x-104)*.6)*2.6)+1.1*n(p.S('SurfaceImperfections008',k=12,i=41));t=step(d,8.5,7.);c=mix(c,t,(166,156,134));r=r*(1-t)+.92*t;h=h-.22*t+.10*step(np.abs(d-9.5),1.6,.4);c=c+(14*t*n(p.S('SurfaceImperfections013',k=9,i=42)))[...,None]
 if 'arm_padL' in p.key and 'skin' in p.key:
  cut,lip=cracks(p,-300,-150,(26,20),5);c=mix(c,cut,(158,146,122));r=r*(1-cut)+.9*cut;h=h-.16*cut+.09*lip;c=mix(c,.35*lip,(84,80,74))
 k=sat(.12*q.dust+.9*p.crease*(.5+q.film)+(1.1 if seat else .75)*sat(.82-p.ao)*(.15+.9*q.film+.35*q.cloud));c=mix(c,.70*k,(132,124,109));r=r+.24*k;k=sat(-fold/1.1)*sat(.35+.5*q.film);c=mix(c,.55*k,(118,110,97));k=sat(fold/.8)*sat(.5+.4*q.cloud);c=mix(c,.30*k,(92,87,79));k=lint(p,3.4 if seat or back else 2.);c=mix(c,.62*k,(142,137,126));r=r+.2*k;return c,sat(r),m,h,s
def sheet(name,wears=(0,1)):
 maps={k:np.load(D/f'art/{name}_{k}.npy') for k in('place','dir','ao','on')};N=maps['ao'].shape[0]
 for wear in wears:
  c=np.full((N,N,3),70,'f');r=np.full((N,N),.6,'f');m=np.zeros((N,N),'f');h=np.full((N,N),.5,'f');s=np.zeros((N,N,2),'f');ao=np.ones((N,N),'f')
  for key,t in I.items():
   if t['mat']!=name:continue
   p=Piece(key,t,maps);q=globals()[t['kind']](p,wear);wide=cv.GaussianBlur(p.ao,(0,0),max(1,9*p.s));near=sat(p.ao/np.maximum(wide,.05));deep=(.90+.10*sat(p.ao*1.4))*(.72+.28*sat(near*1.12));c[p.box]=q[0]*deep[...,None];r[p.box],m[p.box],h[p.box],s[p.box]=q[1],q[2],q[3],q[4];ao[p.box]=.30+.70*sat(p.ao)
  write_set(D if wear else D/'Clean',name,np.clip(c,0,255),np.clip(r,.16,.97),sat(m),sat(h),ao,7.,slope=s);print('painted',name,'worn' if wear else 'clean',flush=True)
if __name__=='__main__':
 w=[k for k,v in(('clean',0),('worn',1)) if k in sys.argv];w=[('clean','worn').index(k) for k in w] or [0,1]
 for a in [a for a in sys.argv[1:] if a in('Frame','Vinyl')] or('Frame','Vinyl'):sheet(a,w)
