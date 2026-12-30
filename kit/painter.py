"""Shared painter: `from painter import *` in a model's paint.py, add one function per finish, then run(globals())."""
import sys,json,zlib,weakref,numpy as np,cv2 as cv
from functools import lru_cache
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import scans as sc,lettering
from pbr import write_set
D=Path('.').resolve();CFG=json.loads((D/'model.json').read_text(encoding='utf8'));I=json.loads((D/'art/islands.json').read_text());sat=lambda a:np.clip(a,0,1);STAT={}
def n(a):
 "Centred scan. A scan taken straight from S keeps the average and spread of the WHOLE scan, so neighbouring pieces agree."
 q=STAT.get(id(a))
 return np.clip((a-q[1])/q[2],-3.2,3.2) if q is not None and q[0]() is a else sc.norm(a)
G=lambda x,y,cx,cy,a,b:np.exp(-((x-cx)/a)**2-((y-cy)/b)**2)
step=lambda a,lo,hi:sat((a-lo)/(hi-lo))**2*(3-2*sat((a-lo)/(hi-lo)))
@lru_cache(60)
def small(id,kind,f):
 a=rust(id) if kind=='Rust' else sc.raw(id,kind);return cv.resize(a,None,fx=f,fy=f,interpolation=cv.INTER_AREA) if f<.99 else a
@lru_cache(200)
def spread(id,kind,f):a=small(id,kind,f);return float(a.mean()),float(a.std())+1e-6
@lru_cache(4)
def rust(id):
 "How brown each point of a rusted scan is."
 r=sc.ROWS[id];a=cv.imread(str(Path(r['folder'])/r['maps']['Color'])).astype('f');return cv.GaussianBlur(sat((a[...,2]-a[...,0]-18)/70),(0,0),.8)
class Piece:
 def __init__(s,key,t,maps):
  s.key,s.t=key,t;g=6;w,h=(t['h'],t['w']) if t['turned'] else (t['w'],t['h']);s.s=t['s'];s.y0,s.x0=max(0,t['y']-g),max(0,t['x']-g);s.y1,s.x1=min(t['N'],int(t['y']+h*s.s)+g+1),min(t['N'],int(t['x']+w*s.s)+g+1);s.box=np.s_[s.y0:s.y1,s.x0:s.x1]
  yy,xx=np.mgrid[s.y0:s.y1,s.x0:s.x1].astype('f');a,b=(xx-t['x'])/s.s,(yy-t['y'])/s.s;s.u,s.v=(b,a) if t['turned'] else (a,b);s.P=maps['place'][s.box].astype('f');s.N=maps['dir'][s.box].astype('f');s.ao=sat(maps['ao'][s.box].astype('f'));s.on=maps['on'][s.box];s.seed=zlib.crc32(key.encode());s.rng=np.random.default_rng(s.seed);s.shape=s.u.shape
  du,dv=t.get('at',(0,0));s.su,s.sv=s.u+du,s.v+dv;s.sseed=zlib.crc32(t['root'].encode()) if 'root' in t else s.seed
  s.gu,s.gv=(s.su,s.sv) if t['grain']=='u' else (s.sv,s.su)
  if t['grain']=='round':cu,cv_=t['w']/2,t['h']/2;r=np.hypot(s.u-cu,s.v-cv_);s.gu,s.gv=np.arctan2(s.v-cv_,s.u-cu)*max(3.,min(cu,cv_)*.7),r
  c=np.zeros(s.shape,'f')
  for ax in(0,1):
   if s.shape[ax]<4:continue
   dP=np.roll(s.P,-1,ax)-np.roll(s.P,1,ax);dN=np.roll(s.N,-1,ax)-np.roll(s.N,1,ax);l=(dP*dP).sum(2);c+=np.where((l<9)&(l>1e-4),(dP*dN).sum(2)/np.maximum(l,.02),0)
  c=cv.GaussianBlur(np.clip(c,-1.5,1.5),(0,0),1.1);s.crest,s.crease=sat(c/.35),sat(-c/.35);s.x,s.y,s.z=s.P[...,0],s.P[...,1],s.P[...,2]
 def S(s,id_,kind='Opacity',k=4.,i=0,grain=False):
  """Scan value at every point; k is scan pixels per millimetre. Normal maps come back as slopes in sheet directions."""
  f=min(1.,round(1.05*s.s/k,3));a=small(id_,kind,f);o=np.random.default_rng(s.sseed+7*i).uniform(0,2000,2)*f;u,v=(s.gu,s.gv) if grain else (s.su,s.sv);h,w=a.shape[:2]
  r=cv.remap(a,np.float32((u*k*f+o[0])%(w-1)),np.float32((v*k*f+o[1])%(h-1)),cv.INTER_LINEAR)
  if kind!='Normal':
   if r.ndim==2:STAT[id(r)]=(weakref.ref(r),*spread(id_,kind,f))
   return r
  su,sv=r[...,0],r[...,1]
  if grain and s.t['grain']=='round':return r*0
  if grain and s.t['grain']!='u':su,sv=-sv,-su
  return np.dstack([-sv,-su]) if s.t['turned'] else np.dstack([su,sv])
 def letters(s,im,W,H,a,b,where=None):
  """A picture of one channel (0-255) laid W x H mm large where a (reading direction) and b (upwards), mm from its middle, say; 0-1, outside 0.
  Stops the painter when it would come out as a mirror image on the model. where: only this side of the piece carries the print."""
  on=(np.abs(a)<W/2)&(np.abs(b)<H/2)&s.on.astype(bool)
  if where is not None:on&=np.asarray(where)>.5
  how=lettering.side(s.P,s.N,a,b,on)
  if how=='mirrored':raise SystemExit(f'MIRRORED LETTERING on {s.key}: turn the sign of one of its two directions, or say with "where" which side carries it')
  if how:print('  LETTERING STANDS ON ITS HEAD on',s.key)
  q=np.asarray(im).astype('f')/255;f=min(1.,s.s*1.6*W/q.shape[1]);q=cv.resize(q,None,fx=f,fy=f,interpolation=cv.INTER_AREA);r=cv.remap(q,np.float32((np.asarray(a)/W+.5)*q.shape[1]-.5),np.float32((.5-np.asarray(b)/H)*q.shape[0]-.5),cv.INTER_LINEAR,borderMode=cv.BORDER_CONSTANT,borderValue=0)
  return r if where is None else r*sat(np.asarray(where,'f'))
 def slope(s,id,k,deg,i=0,grain=False):
  a=s.S(id,'Normal',k,i,grain);ref=sc.raw(id,'Normal');return a*(np.tan(np.radians(deg))/steep(id))
@lru_cache(40)
def steep(id):a=sc.raw(id,'Normal');return max(1e-4,float(np.percentile(np.hypot(a[...,0],a[...,1]),95)))
def mix(c,k,t):k=np.asarray(k,"f")[...,None];return c*(1-k)+np.array(t,"f")*k
def axle(p):
 "Direction of the wheel axle: the way the two flat side plates face."
 m=p.N.reshape(-1,3);m=m[(np.abs(m[:,2])<.2)&(np.linalg.norm(m,axis=1)>.5)];w,v=np.linalg.eigh(m.T@m);return v[:,2].astype('f')
def patches(p,seed,mm):
 """Soft random patches of about mm size with finer and finer ones on top, so a stain, a chip or rust gets the broken edge of a real one. One size alone looks smeared up close.
 Laid out by real position: they run on from piece to piece. Mean 0, spread about 1."""
 o=np.zeros(p.shape,'f');w=0.
 for i,(k,f) in enumerate(((1.,1.),(.42,.45),(.17,.27),(.07,.16))):
  if i and mm*k*p.s<=2.5:break # finer than the texture can hold
  g=cv.GaussianBlur(np.random.default_rng(seed+700*i).standard_normal((512,512),dtype='f'),(0,0),1.1);g/=g.std();w+=f*f
  for ax,(a,b) in enumerate(((p.y,p.z),(p.x,p.z),(p.x,p.y))):o+=f*np.abs(p.N[...,ax])*cv.remap(g,np.float32((a/(mm*k)*2+256)%510),np.float32((b/(mm*k)*2+256)%510),cv.INTER_LINEAR)
 return o/w**.5
def soil(p):
 "Masks every piece shares."
 q=type('q',(),{})();q.film=sat(p.S('SurfaceImperfections016',i=1)*1.5);q.speck=sat(p.S('SurfaceImperfections014',i=2)*1.5);q.lint=p.S('SurfaceImperfections013',i=3,k=5);q.cloud=n(p.S('SurfaceImperfections008',k=3,i=4));q.scr=np.maximum(p.S('Scratches003',i=5,k=3.4),.8*p.S('Scratches002',k=5,i=6));q.hand=p.S('Fingerprints002',k=8,i=7)
 q.low=step(p.z,240,60);q.up=sat(p.N[...,2]);q.grime=sat(p.crease*.7+1.15*sat(.86-p.ao)*(.5+.7*q.film)+.10*q.film+.22*q.low*(.4+q.film));q.dust=sat(q.up*(.12+.42*q.film*q.speck+.2*q.speck)*sat(p.ao*1.4)+.3*p.crease*q.film+.22*sat(q.lint-.35));return q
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
def dark(p,w):a=n(p.S('Rubber004','Roughness',4,91));return np.array([24,23,22],'f')*(1+.1*a)[...,None],.86+.02*a,0*a,.5+.01*a,p.slope('Rubber004',4,5,91)
import settings
font=settings.font_named
def cracks(p,cx,cy,rad,seed):
 """Worn-through skin as on the photographed seat: ragged flakes where it is worst, short hairline splits around them."""
 f=G(p.x,p.y,cx,cy,rad[0],rad[1])*(.8+.35*n(p.S('SurfaceImperfections008',k=8,i=seed)));fl=p.S('Metal053C','Rust',17,seed)*.65+.35*p.S('PaintedMetal014','Rust',11,seed+1);flake=step(fl*sat(1.5*f-.35),.33,.42)
 w=n(cv.GaussianBlur(p.rng.standard_normal(p.shape,dtype='f'),(0,0),1.3*p.s))*1.6;w2=n(cv.GaussianBlur(p.rng.standard_normal(p.shape,dtype='f'),(0,0),1.1*p.s))*1.4
 g=np.random.default_rng(seed);m=int(p.shape[0]*p.shape[1]/(p.s*6.)**2);a=np.full(p.shape,255,'uint8');a[g.integers(0,p.shape[0],m),g.integers(0,p.shape[1],m)]=0;_,l=cv.distanceTransformWithLabels(a,cv.DIST_L2,5,labelType=cv.DIST_LABEL_PIXEL)
 yy,xx=np.mgrid[0:p.shape[0],0:p.shape[1]].astype('f');l=cv.remap(l.astype('f'),xx+w*p.s*.9,yy+w2*p.s*.9,cv.INTER_NEAREST);e=((l!=np.roll(l,1,0))|(l!=np.roll(l,1,1))).astype('f');hair=cv.GaussianBlur(e,(0,0),.55)*1.5*step(n(p.S('SurfaceImperfections008',k=14,i=seed+2))+2.2*f,.9,1.9)
 cut=sat(np.maximum(flake,.75*hair*step(f,.18,.5)));lip=sat(cv.GaussianBlur(cut,(0,0),2.)*1.7-cut);return cut,lip
def knit(maps,near,isles,*L):
 """Two pieces of one material that meet on a smooth surface take their pattern from different spots of the scan, so color and
 shine jump there. Both sides are brought to their middle: broad differences over 14 mm, fine ones over 1 mm, so nothing smears."""
 from scipy.spatial import cKDTree
 z=np.ones((3,3),np.uint8);Q=[];B=[]
 for i,t in enumerate(isles):
  w,h=(t['h'],t['w']) if t['turned'] else (t['w'],t['h']);b=np.s_[max(0,int(t['y'])-1):int(np.ceil(t['y']+h*t['s']))+1,max(0,int(t['x'])-1):int(np.ceil(t['x']+w*t['s']))+1];q=near[b]>.5;B.append((b,q));e=q&(cv.erode(q.astype(np.uint8),z,borderType=cv.BORDER_CONSTANT,borderValue=0)<1);y,x=np.nonzero(e)
  if len(y):Q.append(np.c_[np.full(len(y),i),y,x,maps['place'][b][y,x],maps['dir'][b][y,x]])
 if not Q:return
 Q=np.concatenate(Q).astype('f8');i=Q[:,0].astype(int);yx=Q[:,1:3];P,N=Q[:,3:6],Q[:,6:];kind=np.unique([t['kind'] for t in isles],return_inverse=True)[1][i];s=np.array([t['s'] for t in isles])[i]
 D,J=cKDTree(P).query(P,k=min(24,len(P)),workers=4);J=np.minimum(J,len(P)-1);ok=(D<1.3/s[:,None]+.15)&(kind[J]==kind[:,None])&((N[J]*N[:,None]).sum(2)>.906)&((i[J]!=i[:,None])|(np.abs(yx[J]-yx[:,None]).max(2)>12));f=ok.argmax(1);got=ok.any(1);j=J[np.arange(len(J)),f]
 if not got.any():return
 at=lambda a:np.concatenate([a[B[k][0]][tuple(yx[i==k].astype(int).T)].reshape((i==k).sum(),-1) for k in np.unique(i)]) # Q is sorted by island
 V=[at(a) for a in L];d=[np.where(got[:,None],(v[j]-v)/2,0) for v in V];d[0][np.abs(d[0]).max(1)>40]=0 # a label that ends here is no seam
 for k in np.unique(i[got]):
  b,q=B[k];g=i==k;y,x=yx[g].astype(int).T;S=isles[k]['s'];e=np.zeros(q.shape,'f');e[y,x]=1;l0=np.uint8(e<1);dist,lab=cv.distanceTransformWithLabels(l0,cv.DIST_L2,5,labelType=cv.DIST_LABEL_PIXEL);own=np.zeros(lab.max()+1,'i8');own[lab[y,x]]=np.arange(len(y));near_=own[lab];half=min(isles[k]['w'],isles[k]['h'])/2
  for a,v in zip(L,d):
   v=v[g].astype('f');soft=[]
   for r in(4.,1.):n_=cv.GaussianBlur(e,(0,0),r*S)[y,x]+1e-6;m=np.zeros(q.shape+(v.shape[1],),'f');m[y,x]=v;m=cv.GaussianBlur(m,(0,0),r*S);soft.append(m.reshape(q.shape+(-1,))[y,x]/n_[:,None])
   add=sum(band[near_]*step(-dist/S,-min(R,half),0.)[...,None] for band,R in((soft[0],14.),(soft[1]-soft[0],4.),(v-soft[1],1.2)));w_=a[b];w_[q]+=add.reshape(w_.shape)[q]
def carry_on(on,isles,*L):
 """Far levels have fewer corners, so they reach past what the near level shows. Every unpainted point takes the paint of
 the nearest painted one, from its own island first."""
 on=np.asarray(on)>.5
 if not on.any():return L
 L=[None if a is None else a.copy() for a in L];have=on.copy()
 def fill(b,src,to):
  _,l=cv.distanceTransformWithLabels(np.uint8(~src),cv.DIST_L2,5,labelType=cv.DIST_LABEL_PIXEL);w=np.zeros(l.max()+1,'i8');w[l[src]]=np.flatnonzero(src);k=w[l[to]]
  for a in L:
   if a is not None:v=a[b];v[to]=v.reshape((-1,)+v.shape[2:])[k]
 for t in isles:
  w,h=(t['h'],t['w']) if t['turned'] else (t['w'],t['h']);b=np.s_[max(0,int(t['y'])):int(np.ceil(t['y']+h*t['s'])),max(0,int(t['x'])):int(np.ceil(t['x']+w*t['s']))];q=on[b]
  if q.any() and not q.all():fill(b,q,~q);have[b]=1
 if not have.all():fill(np.s_[:,:],have.copy(),~have)
 return L
FAST={'zinc':(150,148,140),'steel':(150,149,144),'nickel':(158,155,147),'chrome':(170,170,168),'black':(52,52,50),'dark':(52,52,50),'brass':(150,124,78)}
key_top=lambda p:p.key.endswith('/top')
def far_marks(p,t,near,marks,c,r,m,h,s,ao):
 """What only far levels show: closed openings stay dark openings, fasteners that are no longer built stay visible as flat heads."""
 far=p.on&~near
 if t.get('holes') and far.any():
  k=np.zeros(p.shape,'u1');o=np.array([t['x'],t['y']],float)
  for q in t['holes']:
   a=np.array(q,float)*t['s'];a=a[:,::-1] if t['turned'] else a;cv.fillPoly(k,[np.int32(np.round((a+o-np.array([p.x0,p.y0]))*16))],1,shift=4)
  k=(k>0)&far;c[k]=(20,19,18);r[k]=.85;m[k]=0;h[k]=.34;s[k]=0;ao[k]=1
 if not p.on.any():return
 lo,hi=p.P[p.on].min(0)-1,p.P[p.on].max(0)+1
 for q in marks:
  o=np.array(q['o'],'f')
  mine=t['part']==q['name']
  if mine and not(q['cross'] and key_top(p)) or (o<lo-q['r']).any() or (o>hi+q['r']).any():continue
  d=p.P-o;z,x=np.array(q['z'],'f'),np.array(q['x'],'f');e=d@z;R=np.linalg.norm(d-e[...,None]*z,axis=2)/q['r'];k=p.on&(mine|(np.abs(e)<.7))&(R<1)&(p.N@z>.7)
  if not k.any():continue
  b=np.array(FAST.get(q['kind']) or c[k].mean(0)*.9,'f');v=c.copy()
  if not mine:v[k]=b*(1.08-.5*step(R,.70,1.))[k][:,None]
  if q['cross']:u=np.abs(d@x)/q['r'];w=np.abs(d@np.cross(z,x))/q['r'];g=k&(np.maximum(u,.5*u+.866*w)<.44) if q['cross']=='hex' else k&(np.minimum(u,w)<.13)&(np.maximum(u,w)<.52);v[g]=(24,23,21);h[g]=.22
  c[k]=v[k]
  if mine:continue
  r[k]=.42;m[k]=.6 if q['kind'] in FAST and q['kind'] not in('black','dark') else 0;ao[k]=1
def uncover(a,on):
 "Paint under a part that lies flat on it bakes to black. Far levels have smaller or fewer parts there, so that paint gets the shade of the open paint beside it: soft at the edge, clean further in. Closed insides, which have no open paint, stay as they are."
 z=np.ones((3,3),np.uint8);k=cv.morphologyEx(((a<.008)&(on>0)).astype(np.uint8),cv.MORPH_OPEN,z)
 if not k.any():return
 k=cv.dilate(k,z,iterations=2);ok=(k<1)&(on>0)
 if ok.sum()<.05*(on>0).sum():return
 d,l=cv.distanceTransformWithLabels((~ok).astype(np.uint8),cv.DIST_L2,5,labelType=cv.DIST_LABEL_PIXEL);v=np.zeros(l.max()+1,'f');v[l[ok]]=a[ok];g=(k>0)&(on>0);a[g]=np.maximum(v[l[g]],.72*np.clip(d[g]/8.,0,1))
def sheet(name,wears,own):
 maps={k:np.load(D/f'art/{name}_{k}.npy') for k in('place','dir','ao','on')};near=np.load(D/f'art/{name}_near.npy') if (D/f'art/{name}_near.npy').exists() else maps['on'];marks=json.loads((D/'art/stamps.json').read_text()) if (D/'art/stamps.json').exists() else [];N=maps['ao'].shape[0]
 for key,t in I.items():
  if t['mat']==name:p=Piece(key,t,maps);uncover(maps['ao'][p.box],near[p.box])
 for wear in wears:
  clear=np.ones((N,N),'f') if name in CFG.get('clear',()) else None;glow=np.zeros((N,N,3),'f') if name in CFG.get('glow',{}) else None;c=np.full((N,N,3),70,'f');r=np.full((N,N),.6,'f');m=np.zeros((N,N),'f');h=np.full((N,N),.5,'f');s=np.zeros((N,N,2),'f');ao=np.ones((N,N),'f')
  for key,t in I.items():
   if t['mat']!=name:continue
   p=Piece(key,t,maps);q=own[t['kind']](p,wear);deep=.45+.55*sat(p.ao*1.25) if clear is None else np.ones_like(p.ao);c[p.box]=q[0]*deep[...,None];r[p.box],m[p.box],h[p.box],s[p.box]=q[1],q[2],q[3],q[4];ao[p.box]=sat(p.ao)
   far_marks(p,t,near[p.box],marks,c[p.box],r[p.box],m[p.box],h[p.box],s[p.box],ao[p.box])
   if clear is not None and len(q)>5 and q[5] is not None:clear[p.box]=sat(q[5])
   if glow is not None and len(q)>6:glow[p.box]=np.clip(q[6],0,255)
  knit(maps,near,[t for t in I.values() if t['mat']==name],c,r,m)
  c,r,m,h,s,ao,clear,glow=carry_on(maps['on'],[t for t in I.values() if t['mat']==name],c,r,m,h,s,ao,clear,glow)
  write_set(D if wear else D/'Clean',name,np.clip(c,0,255),np.clip(r,.16 if clear is None else .04,.97),sat(m),sat(h),ao,7.,slope=s);see_through(D if wear else D/'Clean',name,clear);lit(D if wear else D/'Clean',name,glow);print('painted',name,'worn' if wear else 'clean',flush=True)
def see_through(root,name,clear):
 "Clear plastic, glass and water: how solid each point is goes into the fourth channel of the color picture."
 if clear is None:return
 for f in [root/'maps'/f'{name}_BaseColor.png']+sorted((root/'game/textures').glob(f'{name}_LOD*_BaseColor.png')):
  b=cv.imread(str(f))[:,:,:3];cv.imwrite(str(f),np.dstack([b,np.uint8(255*cv.resize(clear,(b.shape[1],b.shape[0]),interpolation=cv.INTER_AREA))]))
def lit(root,name,glow):
 "Lit screens and lamps: a painter's seventh value is the light a point gives off."
 if glow is None:return
 for f in sorted((root/'game/textures').glob(f'{name}_LOD*_BaseColor.png')):
  b=cv.imread(str(f));cv.imwrite(str(f).replace('_BaseColor','_Glow'),np.uint8(cv.resize(glow,(b.shape[1],b.shape[0]),interpolation=cv.INTER_AREA))[:,:,::-1])
OWN=[]
def _parts():
 for f,g in((D/'drawings.json',lambda j:j),(D/str(CFG.get('plan') or 'plan.json'),lambda j:j.get('drawings') or {})):
  if f.is_file():return [q for q in g(json.loads(f.read_text(encoding='utf8'))).get('parts',[]) if q.get('pieces')]
 return []
def part_of(piece,P=None):
 import fnmatch
 return next((q['part'] for q in (_parts() if P is None else P) if any(fnmatch.fnmatchcase(piece,w) for w in q['pieces'])),None)
def own(part,*finishes,only=None):
 """A finish that belongs to one part of drawings.json: @own('water pump','cast') def _(p,w): ... takes the place of `cast` on the pieces of the water pump and nowhere else.
 only: piece names, when just some of them. Give no finish name to take all of the part."""
 import fnmatch
 P=_parts()
 def put(f):
  n='own_%d'%len(OWN);hit=0
  for t in I.values():
   k=t.setdefault('kind0',t['kind'])
   if part_of(t['part'],P)==part and (not finishes or k in finishes) and (only is None or any(fnmatch.fnmatchcase(t['part'],w) for w in ([only] if isinstance(only,str) else only))):t['kind']=n;hit+=1
  if not hit:raise SystemExit(f'own: the part "{part}" has no piece with the finish {finishes or "any"} {only or ""}')
  OWN.append((n,f));return f
 return put
def tried(own_,want,out):
 "Paints only the pieces of these parts, near level, into the folder out: a trial that leaves the model alone."
 global write_set,carry_on,see_through,lit
 P=_parts();out=Path(out);out.mkdir(parents=True,exist_ok=True)
 for k in list(I):
  if part_of(I[k]['part'],P) not in want:del I[k]
 if not I:raise SystemExit('Nothing to paint for '+', '.join(want))
 def put(root,mat,c,r,m,h,ao,depth=2.5,levels=4,slope=None):
  h=np.asarray(h,'f');dy,dx=np.gradient(cv.GaussianBlur(h,(0,0),.62));s=np.zeros((*h.shape,2),'f') if slope is None else slope;N_=np.dstack([-dx*depth+s[...,0],dy*depth+s[...,1],np.ones_like(dx)]);N_/=np.linalg.norm(N_,axis=2,keepdims=True)
  for k,a in(('BaseColor',c),('NormalGL',127.5+127.5*N_),('ORM',255*np.dstack([np.broadcast_to(q,h.shape) for q in(ao,r,m)]))):cv.imencode('.png',np.uint8(np.clip(a,0,255))[:,:,::-1],[cv.IMWRITE_PNG_COMPRESSION,1])[1].tofile(str(out/f'{mat}_{k}.png'))
 write_set=put;carry_on=lambda on,isles,*L:L;see_through=lambda *a:None;lit=lambda *a:None
 for a in dict.fromkeys(t['mat'] for t in I.values()):sheet(a,[1],own_)
def run(own):
 own.update(OWN)
 if '--part' in sys.argv:q=sys.argv.index('--part');return tried(own,sys.argv[q+2:],sys.argv[q+1])
 w=[k for k in('clean','worn') if k in sys.argv];w=[('clean','worn').index(k) for k in w] or [0,1]
 for a in [a for a in sys.argv[1:] if a in CFG['sheets']] or CFG['sheets']:sheet(a,w,own)
