"""relief_check.py : is everything the photo shows on the part also on the model, or was it made too simple?
python relief_check.py --plan MODEL_FOLDER ...      before shaping: every surface of every part is numbered on its photo
python relief_check.py MODEL_FOLDER ["part" ...]    the finished model, in plain grey, laid over each photo from the photo's own camera
   [--shape F.npz] triangles T (metres) and names N instead of the finished model   [--model F.glb] another finished file   [--maps DIR] its SHEET_NormalGL.png
python relief_check.py --test
The other checks compare a part with what somebody WROTE about it. Who overlooks a slope also leaves it out of the list, and a plain plate passes. This one asks the photo.
1. The part is drawn without color, seen through the photo's own camera, with the relief that was baked into its normal map: what a player can see of its shape.
2. Every line in the photo (edge, step, slope, hollow, rib) is looked for on that grey picture, at the same place and running the same way.
3. What is missing gets a red ring and a number in proof/relief/PART.jpg and keeps the part shut. So does a piece that stands in the photo where the model has nothing.
Scratches, print and mirrored light make lines too. Each such ring is set aside one by one in relief.json, by somebody who looked at it, and stays visible in amber:
{"PART": [{"at": [x, y] on the photo, "size": as printed, "is": "scratch | print | reflection | shadow | dirt | skin | not on ours | not built", "why": "what is there, 20 letters or more"}]}. A ring that grows afterwards opens again.
In drawings.json each part carries
"surfaces": [{"px": [x, y] on the photo, "what": "slope from the rim down to the floor"}, ...] every face, slope, step, hollow and rib one can tell apart, three at least; really that plain: "surfaces_plain": why, 25 letters. On the model no two of them may be one and the same flat face.
"relief": {"photo", "box", "why", "points": [[[x, y] on the photo, [x, y, z] on the model in mm], ...], "front": [..], "up": [..], "alone": true|false}, all optional. Without it the own photo is used and the camera is found from the outline.
"points" places the camera where an outline can not (part on the gun, other version): three to five of them turn the view about its own axis only and need "front", six or more find the whole camera. "photo" is another one than the own photo only when that shows sides nobody sees on the model ("why", 25 letters); then the whole model is drawn and only this part is judged.
"by_eye": why, 40 letters or more: no photo can be measured (named at every run, never counted as measured)."""
import sys,json,re,fnmatch
from pathlib import Path
import numpy as np,cv2 as cv
sys.path.insert(0,str(Path(__file__).resolve().parent))
from photo import shot
KINDS=('scratch','print','reflection','shadow','dirt','skin','not on ours','not built')
SIZE=720;LEAST=130 # longest side of the part while it is compared; fewer real pixels than LEAST show no detail
TURN=9.       # degrees a surface has to turn within about 2% of the part to count as an edge on the model
STEP=.0017    # or a step of this share of the part's size: the floor of a groove seen square on faces the same way as the rest
NEAR=.014     # how far beside its place an edge may lie
LONG=.05      # missing lines of this length together (share of the part's size) make a ring
fine=lambda a,b:min(max(a,b),(1.5*a*b)**.5) # what counts as small on a part of this length and width: on a long narrow one the width matters too
letters=lambda s:sum(c.isalpha() for c in str(s or ''))
slug=lambda s:re.sub(r'\W+','_',s)
# ---------- the model
def rounded(T,crease=40):
 "Corner normals of bare triangles: faces that meet at less than the crease are shaded as one."
 n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);l=np.linalg.norm(n,axis=1);u=n/np.maximum(l,1e-20)[:,None];s=np.ptp(T.reshape(-1,3),axis=0).max();_,I=np.unique(np.round(T.reshape(-1,3)/s*2e5).astype(np.int64),axis=0,return_inverse=True);I=I.ravel()
 o=np.argsort(I,kind='stable');cut=np.flatnonzero(np.diff(I[o]))+1;out=np.repeat(u[:,None],3,1).reshape(-1,3);c=np.cos(np.radians(crease))
 for g in np.split(o,cut):
  if len(g)<2 or len(g)>400:continue
  f=g//3;w=(u[f]@u[f].T)>c;v=w@n[f];k=np.linalg.norm(v,axis=1);ok=k>1e-20;out[g[ok]]=v[ok]/k[ok,None]
 return out.reshape(-1,3,3)
def finished(d,glb=None,maps=None):
 "The finished near level: triangles in metres, corner normals, texture places, tangents, names of pieces, normal maps."
 import struct,fit_check as F;from assembly_check import named
 name=json.loads((d/'model.json').read_text(encoding='utf8'))['name'];g=Path(glb) if glb else d/f'game/{name}_LOD0.glb';home=g.parent.parent
 if not g.is_file():return None
 b=g.read_bytes();n=struct.unpack_from('<I',b,12)[0];doc=json.loads(b[20:20+n]);blob=b[28+n:]
 def read(i):
  a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']];k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];t={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']];s=v.get('byteStride') or k*np.dtype(t).itemsize;return np.ndarray((a['count'],k),t,blob,v.get('byteOffset',0)+a.get('byteOffset',0),(s,np.dtype(t).itemsize)).copy()
 G=F.load(str(g));NO=[];TA=[]
 for m in doc['meshes']:
  for p in m['primitives']:
   q=p['attributes'];I=read(p['indices'])[:,0].astype(int) if 'indices' in p else np.arange(doc['accessors'][q['POSITION']]['count']);x=read(q['NORMAL']).astype(float)[I].reshape(-1,3,3);NO.append(np.stack([x[...,0],-x[...,2],x[...,1]],-1))
   if 'TANGENT' in q:x=read(q['TANGENT']).astype(float)[I].reshape(-1,3,4);TA.append(np.stack([x[...,0],-x[...,2],x[...,1],x[...,3]],-1))
   else:TA.append(None)
 NO=np.concatenate(NO)
 if len(NO)!=len(G['T']):return None # several placed meshes: not one of ours
 TA=np.concatenate(TA) if all(t is not None for t in TA) else None;N=named(home.resolve());pic={}
 for i,m in enumerate(G['names']):
  s=m.split('_LOD')[0]
  for f in [Path(maps)/f'{s}_NormalGL.png'] if maps else (home/f'maps/{s}_NormalGL.png',home/f'game/textures/{s}_NormalGL.png'):
   if f.is_file():pic[i]=cv.imread(str(f),cv.IMREAD_COLOR)[...,::-1];break
 names=[re.sub(r'~.*','',str(x).split('/')[0]) for x in N[1]] if N and len(N[1])==len(G['T']) else None
 return dict(T=G['T'],V=NO,uv=G['uv'],mat=G['mat'],tan=TA,N=names,maps=pic)
def bare(f):
 z=np.load(f,allow_pickle=True);T=z['T'].astype(float);return dict(T=T,V=rounded(T),uv=None,mat=None,tan=None,N=[re.sub(r'~.*','',str(n)) for n in z['N']],maps={})
# ---------- the camera: photo px = a * seen + b
def seen(P,C):
 q=(P-C['c'])/C['s'];q=q@C['R'].T;d=1+C['near']*q[...,2];return np.stack([q[...,0]/d,q[...,1]/d],-1)*C['a']+C['b'],q[...,2]/d*C['a']
def by_outline(T,photo,box,side,known=None):
 "The camera from the outline of the thing on an even background (pose_check)."
 import pose_check as O
 m,i=O.mask_of(photo,box)
 if m is None:return None,'its background is not even'
 o=O.solve(T,m,side=None if side is None else np.array(side,float),known=known);P=T.reshape(-1,3);c=(P.min(0)+P.max(0))/2;s=np.linalg.norm(P-c,axis=1).max()*2;q,_=O.seen(O.hull(o['T'],20000),o['R'],o['near']);lo,hi=q.reshape(-1,2).min(0),q.reshape(-1,2).max(0);n=o['n'];k=(n-9)/max(hi-lo)*np.exp(o['v'][4]);A=o['A'];a=k/A[0,0];b=(-(lo+hi)/2*k+(n-1)/2+o['v'][5:7]*n-A[:,2])/A[0,0]
 if box:b=b+np.maximum(0,np.array(box[:2],float))
 return dict(c=c,s=s,R=o['R'],near=o['near'],a=a,b=b,good=o['iou'],how=f"outline {o['iou']:.2f}"),None
def by_points(P,front,up=None):
 "The camera from places that are known on both: six or more free it, fewer keep the direction that was given."
 from scipy.optimize import least_squares
 import pose_check as O
 px=np.array([p[0] for p in P],float);X=np.array([p[1] for p in P],float)/1000;c=X.mean(0);s=max(1e-6,np.linalg.norm(X-c,axis=1).max()*2);f=-np.array(front,float);f/=np.linalg.norm(f);u=np.array(up if up is not None else ((0,0,1) if abs(f[2])<.93 else (1,0,0)),float);y=-(u-f*(u@f));y/=np.linalg.norm(y);R0=np.array([np.cross(y,f),y,f]);free=len(P)>=6
 C=lambda v:dict(c=c,s=s,R=O.turn(v[:3] if free else np.array([0,0,v[2]]))@R0,near=float(np.clip(v[3],0,.9)) if free else 0.,a=np.exp(v[4]),b=v[5:7]);a=max(1.,np.linalg.norm(px-px.mean(0),axis=1).max()*2)
 r=least_squares(lambda v:np.r_[((seen(X,C(v))[0]-px)/a).ravel(),.02*v[:4]],[0,0,0,.05,np.log(a),*px.mean(0)],x_scale=[.2,.2,.2,.2,.1,a*.1,a*.1]);o=C(r.x);e=np.linalg.norm(seen(X,o)[0]-px,axis=1);o.update(good=None,miss=float(np.sqrt((e**2).mean())/a),worst=int(e.argmax()),far=float(e.max()/a),how=f'{len(P)} places, {np.sqrt((e**2).mean())/a*100:.1f}% off');return o,None
# ---------- drawing the grey model
def picked(p,uv):
 "The map's value at each place, blended between its four nearest points."
 h,w=p.shape[:2];x=(uv[:,0]%1)*w-.5;y=(uv[:,1]%1)*h-.5;i=np.floor(x).astype(int);j=np.floor(y).astype(int);a=(x-i)[:,None];b=(y-j)[:,None];g=lambda j,i:p[j%h,i%w].astype(float);return (g(j,i)*(1-a)+g(j,i+1)*a)*(1-b)+(g(j+1,i)*(1-a)+g(j+1,i+1)*a)*b
def draw(G,C,M,wh,own):
 "M: photo -> working picture. Gives the normals the player sees (toward the camera: z < 0), depth in working pixels and whose face it is."
 W,H=wh;T=G['T'];q,z=seen(T,C);q=q*M[0,0]+M[:,2];z=z*M[0,0];Z=np.full((H,W),np.inf);I=np.full((H,W),-1);A=np.zeros((H,W,3),np.float32);lo=np.floor(q.min(1)).astype(int);hi=np.ceil(q.max(1)).astype(int)
 for t in np.flatnonzero((hi[:,0]>=0)&(hi[:,1]>=0)&(lo[:,0]<W)&(lo[:,1]<H)):
  a,b,c=q[t];d=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
  if abs(d)<1e-9:continue
  x0,y0=max(0,lo[t,0]),max(0,lo[t,1]);x1,y1=min(W,hi[t,0]+1),min(H,hi[t,1]+1);x=np.arange(x0,x1)[None];y=np.arange(y0,y1)[:,None]
  k=((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/d;l=((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/d;m=1-k-l;w=k*z[t,0]+l*z[t,1]+m*z[t,2];S=Z[y0:y1,x0:x1];on=(k>=-1e-6)&(l>=-1e-6)&(m>=-1e-6)&(w<S)
  if on.any():S[on]=w[on];I[y0:y1,x0:x1][on]=t;v=A[y0:y1,x0:x1];v[on]=np.stack(np.broadcast_arrays(k,l,m),-1)[on]
 on=I>=0;t=I[on];w=A[on].astype(float);n=(G['V'][t]*w[...,None]).sum(1);n/=np.linalg.norm(n,axis=1)[:,None]+1e-12
 if G['maps'] and G['uv'] is not None:
  uv=(G['uv'][t]*w[...,None]).sum(1)
  if G['tan'] is not None:g=(G['tan'][t]*w[...,None]).sum(1);ta,si=g[:,:3],np.sign(g[:,3])
  else:
   P,U=T[t],G['uv'][t];e1,e2=P[:,1]-P[:,0],P[:,2]-P[:,0];u1,u2=U[:,1]-U[:,0],U[:,2]-U[:,0];det=u1[:,0]*u2[:,1]-u2[:,0]*u1[:,1];ta=(e1*-u2[:,1:]+e2*u1[:,1:])*-np.sign(det)[:,None];si=-np.sign(det)
  ta=ta-n*(ta*n).sum(1)[:,None];ta/=np.linalg.norm(ta,axis=1)[:,None]+1e-12;bi=np.cross(n,ta)*si[:,None];out=n.copy()
  for m,p in G['maps'].items():
   k=G['mat'][t]==m
   if not k.any():continue
   h_,w_=p.shape[:2];# one texel of the map may be smaller than a pixel here: an even mean of it, not a lucky one
   s=int(np.clip(np.log2(max(1,np.median(np.abs(np.gradient(uv[k][:,0]))[np.abs(np.gradient(uv[k][:,0]))<.01] if k.sum()>9 else [0])*w_)),0,3));p_=cv.resize(p,(w_>>s,h_>>s),interpolation=cv.INTER_AREA) if s else p;c=picked(p_,uv[k])/127.5-1;out[k]=ta[k]*c[:,:1]+bi[k]*c[:,1:2]+n[k]*c[:,2:]
  n=out/(np.linalg.norm(out,axis=1)[:,None]+1e-12)
 n=n@C['R'].T;n[n[:,2]>0]*=-1;N=np.zeros((H,W,3),np.float32);N[on]=n;Z[~on]=np.nan;mine=np.zeros((H,W),bool);mine[on]=own[t];return N,Z.astype(np.float32),on,mine
def grey(N,on,Z=None):
 l=np.array([-.45,-.62,-.64]);l/=np.linalg.norm(l);f=np.array([.7,.1,-.7]);f/=np.linalg.norm(f);g=45+150*np.clip(N@l,0,1)+42*np.clip(N@f,0,1)
 if Z is not None and on.any(): # what lies deeper than its surroundings is darker, or a groove seen square on could not be seen
  z=np.where(on,Z,0);S=max(on.shape);q=cv.GaussianBlur(on.astype(np.float32),(0,0),.006*S);d=z-cv.GaussianBlur(z.astype(np.float32),(0,0),.006*S)/np.maximum(q,1e-3);g=g*(1-.5*np.clip(d/(.004*S),0,1))
 i=np.full(on.shape,236.,np.float32);i[on]=g[on];return cv.cvtColor(np.uint8(np.clip(i,0,255)),cv.COLOR_GRAY2BGR)
# ---------- lines
def model_lines(N,Z,on,soft=False,near=NEAR):
 "For six directions: where the grey model has an edge running that way (or one step beside it). soft: a slow bend counts too, for the soft lines of the photo."
 H,W=on.shape;S=max(H,W);d=max(2,round((.028 if soft else .008)*S));n=cv.GaussianBlur(N,(0,0),max(.8,.0016*S));k=cv.GaussianBlur(on.astype(np.float32),(0,0),max(.8,.0016*S));n=n/np.maximum(k,1e-3)[...,None];n[~on]=0;s=lambda A,x,y:cv.warpAffine(A,np.float32([[1,0,x],[0,1,y]]),(W,H),borderMode=cv.BORDER_REPLICATE)
 gx,gy=s(n,-d,0)-s(n,d,0),s(n,0,-d)-s(n,0,d);a,b,c=(gx**2).sum(2),(gx*gy).sum(2),(gy**2).sum(2);e=np.sqrt(np.maximum(0,(a+c)/2+np.sqrt(((a-c)/2)**2+b*b)));way=.5*np.arctan2(2*b,a-c);act=e>2*np.sin(np.radians(TURN)/2)
 if soft:act|=cv.dilate((~on).astype(np.uint8),np.ones((2*d+1,)*2,np.uint8))>0
 z=np.where(on,Z,np.nanmax(Z)+S*.2 if on.any() else 0).astype(np.float32);zz=lambda x,y:np.abs(s(z,x,y)+s(z,-x,-y)-2*z);hx,hy=zz(d,0),zz(0,d);st=np.maximum(hx,hy)>max(.7,STEP*S);sx,sy=s(z,-d,0)-s(z,d,0),s(z,0,-d)-s(z,0,d);w2=np.arctan2(sy,sx);r=max(2,round(near*S));K=cv.getStructuringElement(cv.MORPH_ELLIPSE,(2*r+1,)*2);o=[]
 for i in range(6):
  f=lambda w:np.abs((w-np.pi*(i+.5)/6+np.pi/2)%np.pi-np.pi/2)<np.pi/12+np.pi/7
  o.append(cv.dilate(((act&f(way))|(st&f(w2))).astype(np.uint8),K)>0)
 return o,act|st
def photo_lines(i,inside,D=None):
 "Thin lines in the photo and the direction across them. Skin and noise set how strong a line has to be; short crumbs are left out."
 H,W=inside.shape;S=D or fine(H,W);L=cv.cvtColor(i,cv.COLOR_BGR2LAB)[...,0].astype(np.float32);g=np.log(L+14);g=cv.bilateralFilter(g,7,.13,2.6);best=None
 for s in(1.3,2.6):
  b=cv.GaussianBlur(g,(0,0),s);x,y=cv.Sobel(b,cv.CV_32F,1,0,ksize=3)*s/4,cv.Sobel(b,cv.CV_32F,0,1,ksize=3)*s/4;m=np.hypot(x,y);best=(x,y,m) if best is None else tuple(np.where(m>best[2],p,q) for p,q in zip((x,y,m),best))
 x,y,m=best;b=cv.GaussianBlur(g,(0,0),4.2);wide=np.hypot(cv.Sobel(b,cv.CV_32F,1,0,ksize=3),cv.Sobel(b,cv.CV_32F,0,1,ksize=3))*4.2/4;b=cv.GaussianBlur(g,(0,0),1.3);thin=np.hypot(cv.Sobel(b,cv.CV_32F,1,0,ksize=3),cv.Sobel(b,cv.CV_32F,0,1,ksize=3))*1.3/4;v=m[inside];raw=cv.GaussianBlur(np.log(L+14),(0,0),1.);skin=np.abs(raw-cv.GaussianBlur(raw,(0,0),1.6))[inside];noise=float(np.median(skin))*1.5 if len(skin) else 0;hi=max(.028,min(3.2*noise,.06));lo=.4*hi;k=4000;e=cv.Canny(np.int16(np.clip(x*k,-32000,32000)),np.int16(np.clip(y*k,-32000,32000)),lo*k,hi*k,L2gradient=True)>0;e&=inside
 n,l,s,_=cv.connectedComponentsWithStats(e.astype(np.uint8),connectivity=8);keep=np.flatnonzero(np.hypot(s[:,2],s[:,3])>=.034*S);e=np.isin(l,keep[keep>0])
 # grain and pebbles make lines that wander: over a length of several pixels their direction does not hold
 c2,s2=cv.blur(np.where(e,np.cos(2*np.arctan2(y,x)),0).astype(np.float32),(13,13)),cv.blur(np.where(e,np.sin(2*np.arctan2(y,x)),0).astype(np.float32),(13,13));e&=np.hypot(c2,s2)>.55*cv.blur(e.astype(np.float32),(13,13));n,l,s,_=cv.connectedComponentsWithStats(e.astype(np.uint8),connectivity=8);keep=np.flatnonzero(np.hypot(s[:,2],s[:,3])>=.03*S);e=np.isin(l,keep[keep>0]);n,l,s,_=cv.connectedComponentsWithStats(e.astype(np.uint8),connectivity=8);top=np.bincount(l[e],m[e],n)/np.maximum(1,np.bincount(l[e],minlength=n));keep=np.flatnonzero((top>.045)|(np.hypot(s[:,2],s[:,3])>=.06*S));e=np.isin(l,keep[keep>0]);return e,np.arctan2(y,x),cv.dilate(thin,np.ones((5,5),np.uint8))<.6*wide # a hard edge answers the same at both widths, a slow slope only at the wide one
def rings(miss,S,least=LONG,thick=False):
 r=max(3,round(.018*S));m=cv.dilate(miss.astype(np.uint8),cv.getStructuringElement(cv.MORPH_ELLIPSE,(2*r+1,)*2));n,l=cv.connectedComponents(m);o=[]
 for k in range(1,n):
  p=(l==k)&miss;c=p.sum()/S
  if c<least:continue
  y,x=np.nonzero(p);a=np.array([x.mean(),y.mean()]);j=np.hypot(x-a[0],y-a[1]).argmin();o.append(dict(at=(float(x[j]),float(y[j])),mid=((x.min()+x.max())/2,(y.min()+y.max())/2),r=max(.02*S,np.hypot(np.ptp(x),np.ptp(y))/2+.012*S),size=round(float(c),3),px=p,box=(x.min(),y.min(),x.max(),y.max())))
 return sorted(o,key=lambda q:-q['size'])
def parted(a,b,N,Z,on,S):
 "Are two numbered places two different faces of the model? An edge, a step or another direction between them parts them."
 n=max(8,int(np.hypot(*(np.array(a)-b))));x=np.linspace(a[0],b[0],n).round().astype(int);y=np.linspace(a[1],b[1],n).round().astype(int);H,W=on.shape;k=(x>=0)&(y>=0)&(x<W)&(y<H);x,y=x[k],y[k]
 if not on[y,x].all():return True
 v=N[y,x];z=Z[y,x];c=v[0]@v[-1]
 if c<np.cos(np.radians(6)):return True
 d=max(2,round(.01*S))
 if len(v)<=2*d:d=1
 return bool(((v[d:]*v[:-d]).sum(1)<np.cos(np.radians(7))).any() or (np.abs(z[2*d:]-2*z[d:-d]+z[:-2*d])>max(.7,STEP*S)).any())
def settle(g,C,i,box,wide=.03,turn_=4.):
 "Moves the camera a little until the model's edges lie on lines of the photo: places read by eye are a few pixels off, and a camera beside its place would turn good edges into missing ones. It may not go far, and it starts from where it was told."
 from scipy.optimize import least_squares
 import pose_check as O
 p,_=seen(g['T'],C);lo,hi=p.reshape(-1,2).min(0),p.reshape(-1,2).max(0)
 if box:lo,hi=np.maximum(lo,np.array(box[:2],float)),np.minimum(hi,box[2:])
 lo=np.maximum(lo,0);hi=np.minimum(hi,[i.shape[1],i.shape[0]]);real=max(hi-lo)
 if real<20:return C
 k=min(620/real,1.6);m=.06*real;wh=tuple(int(np.ceil((v+2*m)*k)) for v in hi-lo);M=np.array([[k,0,(m-lo[0])*k],[0,k,(m-lo[1])*k]]);j=i if k>.7 else cv.GaussianBlur(i,(0,0),.42/k);pic=cv.warpAffine(j,M,wh,flags=cv.INTER_LINEAR if k<1 else cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE);e,_,_=photo_lines(pic,np.ones(wh[::-1],bool))
 if e.sum()<60:return C
 D=cv.GaussianBlur(cv.distanceTransform((~e).astype(np.uint8),cv.DIST_L2,5),(0,0),1.);S=real*k;far=wide*S
 for _ in range(3):
  N,Z,on,_m=draw(g,C,M,wh,np.ones(len(g['T']),bool));d=2;n=np.where(on[...,None],N,0);a=np.zeros(on.shape);a[:,d:-d]=np.linalg.norm(n[:,2*d:]-n[:,:-2*d],axis=2);b=np.zeros(on.shape);b[d:-d]=np.linalg.norm(n[2*d:]-n[:-2*d],axis=2);s=np.maximum(a,b)*on;y,x=np.nonzero((s>.35)&(s>=cv.dilate(s,np.ones((3,3)))-1e-6))
  if len(x)<60:return C
  if len(x)>3000:q=np.random.default_rng(0).permutation(len(x))[:3000];x,y=x[q],y[q]
  z=Z[y,x]/k/C['a'];w=1/np.maximum(1e-6,1-C['near']*z);P=((np.stack([(x-M[0,2])/k,(y-M[1,2])/k],1)-C['b'])/C['a']*w[:,None]);X=np.c_[P,z*w]@C['R']*C['s']+C['c'];B=dict(C)
  def cam(v):r=np.radians(turn_);return dict(B,R=O.turn(np.clip(v[:3],-1,1)*r)@B['R'],near=float(np.clip(B['near']+v[3]*.1,0,.9)),a=B['a']*np.exp(np.clip(v[4],-1,1)*.03),b=B['b']+np.clip(v[5:7],-1,1)*wide*real)
  def miss(v):
   q,_=seen(X,cam(v));u=(q*k+M[:,2]).astype(np.float32);return np.r_[np.minimum(cv.remap(D,u[:,:1],u[:,1:],cv.INTER_LINEAR,borderValue=far)[:,0],far)/far,v*len(x)**.5*.02]
  r=least_squares(miss,np.zeros(7),loss='soft_l1',f_scale=.3,diff_step=.02,max_nfev=40);C=cam(r.x)
  if np.abs(r.x[4:]).max()<.05:break
 return dict(C,how=C['how']+', settled on its lines')
# ---------- one part
def compare(q,G,put=(),out=None,cams=None):
 "-> (complaints, notes). q is the part as drawings.json has it."
 w=q['part'];o=q.get('own_photo') or {};r=q.get('relief') or {};t=q.get('match') if isinstance(q.get('match'),dict) else {};bad=[];note=[]
 if r.get('by_eye'):return ([] if letters(r['by_eye'])>=40 else ['relief.by_eye needs a reason of 40 letters']),[f"by eye only: {r['by_eye']}"]
 f=r.get('photo') or o.get('crop_of') or o.get('file');box=r.get('box') or (o.get('box') if not r.get('photo') or r.get('photo')==(o.get('crop_of') or o.get('file')) else None);i=shot(f) if f else None
 if i is None:return [f'its photo can not be opened: {f}'],note
 pos=[k for k in q['pieces'] if k[0]!='!'];own=np.array([any(fnmatch.fnmatchcase(n,k) for k in pos) for n in G['N']])
 if not own.any():return ['the model has no piece of this name: '+', '.join(pos)],note
 alone=r.get('alone',o.get('alone') is not False and not(r.get('photo') and r['photo']!=(o.get('crop_of') or o.get('file'))));g=G
 if alone:g={**G,**{k:(G[k][own] if G[k] is not None else None) for k in('T','V','uv','mat','tan')}};ow=np.ones(own.sum(),bool)
 else:ow=own
 front=r.get('front') or t.get('front')
 if r.get('points'):
  if len(r['points'])<3:return ['"points" needs three places or more'],note
  if len(r['points'])<6 and not r.get('front'):return ['fewer than six "points" need the direction the photo is taken from ("front")'],note
  C,e=by_points(r['points'],front or [0,1,0],r.get('up'))
  if C['miss']>.015 or C['far']>.015:bad.append(f"the places given for the camera do not fit together ({C['miss']*100:.1f}% off, one by {C['far']*100:.1f}%, worst is number {C['worst']+1}): one of them is not where the list says, or the shape is wrong there")
 else:
  if not alone:return ['a photo of the part in its place needs "points" to find the camera'],note
  C,e=by_outline(g['T'],f,box,front,t.get('pose_from',{}).get(Path(f).stem))
  if e:return [f'{Path(f).name}: {e}; give "points"'],note
  if C['good']<.85:bad.append(f"no direction lays the model over the photo (outline {C['good']:.2f}): the shape is another one, or \"points\" are needed")
 if r.get('points') and not r.get('exact'):C=settle(g,C,i,box)
 if cams is not None:cams[w]=C
 p,_=seen(G['T'][own],C);lo,hi=p.reshape(-1,2).min(0),p.reshape(-1,2).max(0)
 if alone:
  if box:lo=np.minimum(lo,box[:2]);hi=np.maximum(hi,box[2:])
 elif box:lo=np.maximum(lo,box[:2]);hi=np.minimum(hi,box[2:])
 lo=np.maximum(lo,0);hi=np.minimum(hi,[i.shape[1],i.shape[0]]);real=max(hi-lo)
 if real<20:return ['the camera puts the part outside the photo'],note
 a_=(p.reshape(-1,2).max(0)-p.reshape(-1,2).min(0)).max();a_=min(a_,real)
 if a_<LEAST:bad.append(f'the part is only {a_:.0f} pixels long in {Path(f).name}: too small to show detail, find a closer one')
 k=min(min(SIZE*2,max(SIZE,260*real/max(20,min(hi-lo))))/real,1.6);m=.05*real;wh=tuple(int(np.ceil((v+2*m)*k)) for v in hi-lo);M=np.array([[k,0,(m-lo[0])*k],[0,k,(m-lo[1])*k]]);j=i if k>.7 else cv.GaussianBlur(i,(0,0),.42/k);pic=cv.warpAffine(j,M,wh,flags=cv.INTER_LINEAR if k<1 else cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
 N,Z,on,mine=draw(g,C,M,wh,ow);S=a_*k;D=fine(S,max(8.,min(p.reshape(-1,2).max(0)-p.reshape(-1,2).min(0))*k));r1=max(2,round(.012*S));E=lambda v,b:cv.dilate(v.astype(np.uint8),np.ones((2*b+1,)*2,np.uint8))>0
 inside=E(mine,r1)&(mine|~on);fg=None
 if alone:
  import pose_check as O
  fm,_=O.mask_of(f,box)
  if fm is not None:full=np.zeros(i.shape[:2],np.uint8);b=[int(v) for v in(box or [0,0,i.shape[1],i.shape[0]])];x0,y0=max(0,b[0]),max(0,b[1]);full[y0:y0+fm.shape[0],x0:x0+fm.shape[1]]=fm;fg=cv.warpAffine(full,M,wh,flags=cv.INTER_NEAREST)>0;inside=(E(mine,r1)|fg)
 fx,fy=(np.arange(wh[0])-M[0,2])/k,(np.arange(wh[1])-M[1,2])/k;inside&=((fx>2)&(fx<i.shape[1]-3))[None]&((fy>2)&(fy<i.shape[0]-3))[:,None] # past the edge of the picture there is nothing to read
 if not mine.any():return bad+['the part is not to be seen from there: wrong camera, or other pieces cover it'],note
 L,act=model_lines(N,Z,on);Q,_=model_lines(N,Z,on,True);e,way,soft=photo_lines(pic,inside,D);b=np.floor((way%np.pi)/np.pi*6).astype(int)%6;Y,_=model_lines(N,Z,on,near=.0045);at_=lambda q:np.choose(b,[x.astype(np.uint8) for x in q])>0;q_=max(3,int(.05*S)|1);thick=np.stack([cv.blur(x.astype(np.float32),(q_,q_))/np.maximum(cv.blur(on.astype(np.float32),(q_,q_)),.05)>.8 for x in L]);dense=np.choose(b,[x.astype(np.uint8) for x in thick])>0 # between close ribs every place is near some rib: there a line has to lie on its own one
 hit=np.where(soft&~dense,at_(Q),np.where(dense,at_(Y),at_(L)));miss=e&~hit;total=e.sum()/D
 if total<.35:bad.append(f'hardly a line can be read in {Path(f).name} (dark, blurred or empty): it proves nothing about detail')
 R=[dict(x,why='line') for x in rings(miss&(~fg|E(mine,round(.02*S))) if fg is not None else miss,D)]
 if fg is not None:
  x=fg&~E(mine,max(3,round(.014*D)));n,l,s,c=cv.connectedComponentsWithStats(cv.morphologyEx(x.astype(np.uint8),cv.MORPH_OPEN,np.ones((5,5),np.uint8)))
  R+=[dict(at=tuple(map(float,np.argwhere(l==v)[s[v,4]//2][::-1])),mid=(s[v,0]+s[v,2]/2,s[v,1]+s[v,3]/2),r=np.hypot(s[v,2],s[v,3])/2+.01*S,size=round(float(s[v,4]/max(1,fg.sum())),3),px=l==v,box=(s[v,0],s[v,1],s[v,0]+s[v,2],s[v,1]+s[v,3]),why='piece') for v in range(1,n) if s[v,4]>max(.004*fg.sum(),40)]
 back=lambda p:[round(float((p[0]-M[0,2])/k)),round(float((p[1]-M[1,2])/k))];left=[dict(p) for p in put];aside=0
 for x in R:
  y=np.array(x['box'],float)+[-.01*S,-.01*S,.01*S,.01*S];x['photo']=back(x['at'])
  for p in left:
   u=np.array(p.get('at',(-1,-1)),float)*k+M[:,2]
   if p.get('used') or not(y[0]<=u[0]<=y[2] and y[1]<=u[1]<=y[3]):continue
   if x['size']>float(p.get('size',0))*1.35+.02:continue # it grew since: look again
   p['used']=True
   if p.get('is') not in KINDS:bad.append(f"relief.json: \"is\" at {p.get('at')} has to be one of {', '.join(KINDS)}");continue
   if letters(p.get('why'))<20:bad.append(f"relief.json: the ring at {p.get('at')} is set aside without a word on what is there");continue
   x['aside']=p;aside+=x['size'] if x['why']=='line' else 0;break
 w_=[str(p.get('why','')).strip().lower() for p in put]
 if len(w_)!=len(set(w_)):bad.append('relief.json: two rings are set aside with the same words: each was looked at by itself, or none was')
 open_=[x for x in R if 'aside' not in x]
 for n_,x in enumerate(open_,1):x['n']=n_
 bad+=[f"{x['n']}: "+(f"the photo has lines at {x['photo']} the model does not have" if x['why']=='line' else f"the photo shows a piece at {x['photo']} where the model has nothing")+f", size {x['size']}" for x in open_]
 note+=[f"set aside at {x['photo']} ({x['aside']['is']}): {x['aside']['why']}" for x in R if 'aside' in x]
 K_=[];F=q.get('surfaces') or []
 for s in F:
  if r.get('photo') and r['photo']!=(o.get('crop_of') or o.get('file')) and not s.get('here'):pass
  u=np.array(s['px'],float)*k+M[:,2];x,y=int(round(u[0])),int(round(u[1]));ok=0<=x<wh[0] and 0<=y<wh[1]
  if not ok or not mine[max(0,y-2):y+3,max(0,x-2):x+3].any():bad.append(f"surface \"{s['what']}\" at {s['px']}: the model has nothing of this part there")
  elif mine[y,x]:K_.append((s,(x,y)))
 for a in range(len(K_)):
  for b_ in range(a):
   if not parted(K_[a][1],K_[b_][1],N,Z,on,S):bad.append(f"\"{K_[b_][0]['what']}\" and \"{K_[a][0]['what']}\" are two surfaces in the photo and one flat face on the model")
 found=1-miss.sum()/max(1,e.sum());note.insert(0,f"camera from {C['how']}; {found*100:.0f}% of the photo's lines are on the model, {len(open_)} places open, {len(R)-len(open_)} set aside ({aside/max(total,1e-6)*100:.0f}% of the lines)")
 if out is not None:
  v=pic.copy();v[E(e&hit,0)]=(90,190,60);v[E(miss,1)]=(40,40,235)
  g_=grey(N,on,Z);dim=~mine;g_[dim&on]=np.uint8(g_[dim&on]*.35+150);z=[pic.copy(),v,g_]
  for im in z[1:]:
   for x in R:
    c=(20,170,250) if 'aside' in x else (30,30,230);cv.circle(im,tuple(int(a) for a in x['mid']),int(x['r']),c,2,cv.LINE_AA)
    if 'n' in x:cv.putText(im,str(x['n']),(int(x['mid'][0]+x['r']*.7),max(14,int(x['mid'][1]-x['r']*.7))),0,.6,c,2,cv.LINE_AA)
  for n_,s in enumerate(F,1):
   u=np.array(s['px'],float)*k+M[:,2]
   for im in(z[0],z[2]):cv.circle(im,(int(u[0]),int(u[1])),3,(220,120,0),-1,cv.LINE_AA);cv.putText(im,str(n_),(int(u[0])+5,int(u[1])+5),0,.45,(220,120,0),1,cv.LINE_AA)
  join=np.hstack if wh[1]>wh[0]*.8 else np.vstack;s_=join([cv.copyMakeBorder(x,0,6,0,6,cv.BORDER_CONSTANT,value=(40,40,40)) for x in z]);h=np.full((54,max(s_.shape[1],760),3),40,np.uint8);cv.putText(h,f"{w}: {'OPEN, '+str(len(bad)) if bad else 'nothing open'}",(8,20),0,.58,(80,80,250) if bad else (140,220,140),1,cv.LINE_AA);cv.putText(h,'photo with its numbered surfaces | lines: green on the model, red missing, amber set aside | model in plain grey',(8,42),0,.43,(225,225,225),1,cv.LINE_AA)
  if s_.shape[1]<h.shape[1]:s_=cv.copyMakeBorder(s_,0,0,0,h.shape[1]-s_.shape[1],cv.BORDER_CONSTANT,value=(40,40,40))
  cv.imencode('.jpg',np.vstack([h,s_]),[cv.IMWRITE_JPEG_QUALITY,90])[1].tofile(str(out))
 return bad,note
# ---------- the list, before shaping
def plan(d):
 f=Path(d)/'drawings.json'
 if not f.is_file():return ['drawings.json is missing']
 bad=[]
 for q in json.loads(f.read_text(encoding='utf8')).get('parts',[]):
  if not q.get('pieces'):continue
  w=q.get('part');o=q.get('own_photo') or {};r=q.get('relief') or {};s=q.get('surfaces') or [];own=o.get('crop_of') or o.get('file');ph=r.get('photo') or own;least=3
  if r.get('by_eye'):
   if letters(r['by_eye'])<40:bad.append(f'{w}: relief.by_eye needs a reason of 40 letters')
   continue
  if q.get('surfaces_plain'):
   least=1
   if letters(q['surfaces_plain'])<25:bad.append(f'{w}: surfaces_plain needs a reason of 25 letters')
  if len(s)<least:bad.append(f"{w}: number every surface its photo shows (surfaces: px, what), {least} at least: each face, slope, step, hollow and rib; {len(s)} are there");continue
  if r.get('photo') and r['photo']!=own and letters(r.get('why'))<25:bad.append(f'{w}: relief uses another picture than the photo of the part; say what its own photo does not show (why, 25 letters)')
  i=shot(ph) if ph else None
  if i is None:bad.append(f'{w}: the photo for its surfaces can not be opened ({ph})');continue
  T=[str(x.get('what','')).strip().lower() for x in s]
  if len(set(T))<len(T):bad.append(f'{w}: two surfaces carry the same words')
  for x in s:
   p=x.get('px') or (-1,-1)
   if letters(x.get('what'))<8:bad.append(f'{w}: a surface without words at {p}')
   if not(0<=p[0]<i.shape[1] and 0<=p[1]<i.shape[0]):bad.append(f'{w}: surface "{x.get("what")}" lies outside the photo')
  if any(np.hypot(*(np.array(a['px'],float)-b['px']))<4 for n,a in enumerate(s) for b in s[:n]):bad.append(f'{w}: two surfaces sit on the same spot')
 return bad
def job(a):
 cv.setNumThreads(1);q,G,put,out=a
 try:return (q['part'],*compare(q,G,put,out))
 except Exception as e:return q['part'],[f'the check broke on it: {type(e).__name__} {e}'],[]
def run(d,want=(),shape=None,glb=None,maps=None,jobs=6,out=None):
 d=Path(d).resolve();J=json.loads((d/'drawings.json').read_text(encoding='utf8'));G=bare(shape) if shape else finished(d,glb,maps)
 if G is None:print('RELIEF: there is no finished model to look at');return False
 if G['N'] is None:print('RELIEF: the pieces of the finished model have no names (art/islands.json)');return False
 try:P=json.loads((d/'relief.json').read_text(encoding='utf8'))
 except FileNotFoundError:P={}
 o=Path(out) if out else d/'proof/relief';o.mkdir(parents=True,exist_ok=True);L=[q for q in J['parts'] if q.get('pieces') and (not want or q['part'] in want)];ok=bool(L);S=[]
 if not G['maps']:print('note: without a normal map only real shape is seen, baked relief is not')
 from concurrent.futures import ProcessPoolExecutor as E
 with E(min(jobs,len(L) or 1)) as e:
  for w,b,n in e.map(job,[(q,G,P.get(q['part'],[]),o/(slug(q['part'])+'.jpg')) for q in L]):
   ok&=not b;S.append(dict(part=w,open=b,notes=n));print(('ok   ' if not b else 'OPEN ')+w+(': '+n[0] if n else ''));[print('       RELIEF',w+':',x) for x in b];[print('       ',x) for x in n[1:]]
 (o/'result.json').write_text(json.dumps(S,indent=1,ensure_ascii=False),encoding='utf8');print(f"relief: {len(L)} parts looked at, {sum(bool(x['open']) for x in S)} open; pictures in {o}");return ok
# ---------- itself
DBG=None
def test():
 import tempfile
 def box(x0,x1,y0,y1,z0,z1,skip=''):
  c=np.array([[x,y,z] for x in(x0,x1) for y in(y0,y1) for z in(z0,z1)],float);f=dict(l=(0,1,3,2),r=(4,6,7,5),f=(0,4,5,1),b=(2,3,7,6),d=(0,2,6,4),u=(1,5,7,3));return np.concatenate([c[np.array([(a,b,e),(a,e,g)])] for k,(a,b,e,g) in f.items() if k not in skip])
 quad=lambda *p:np.array([[p[0],p[1],p[2]],[p[0],p[2],p[3]]],float)
 # a plate 80 x 40 mm, seen from the front (-y): a slope along the top, a sunk field, four ribs, a boss; and the same plate as a plain block
 def part(slope=1,field=1,ribs=4,boss=1):
  o=[box(0,80,0,10,0,40 if not slope else 32)]
  if slope:o+=[quad((0,0,32),(80,0,32),(80,5,40),(0,5,40)),quad((0,5,40),(80,5,40),(80,10,40),(0,10,40)),quad((80,0,32),(80,10,32),(80,10,40),(80,5,40)),quad((0,10,32),(0,0,32),(0,5,40),(0,10,40))]
  if field:o=[t for t in o];o[0]=np.concatenate([box(0,80,3,10,0,o[0].reshape(-1,3)[:,2].max()),box(0,10,0,3,0,32),box(34,80,0,3,0,32),box(10,34,0,3,0,8),box(10,34,0,3,24,32)])
  if field and not slope:o.append(box(0,80,0,3,32,40))
  o+=[box(50+7*i,53+7*i,-2.5,0,4,28) for i in range(ribs)]
  if boss:o.append(box(38,46,-4,0,12,20))
  return np.concatenate(o)/1000
 def photo(T,f,extra=None,soft=0,view=(.25,-1,.3)):
  G=dict(T=T,V=rounded(T,25),uv=None,mat=None,tan=None,N=['a']*len(T),maps={});v=-np.array(view,float);v/=np.linalg.norm(v);import pose_check as O
  R=O.look(v);c=T.reshape(-1,3).mean(0);s=.1;C=dict(c=c,s=s,R=R,near=.12,a=620.,b=np.array([400.,260.]));N,Z,on,_=draw(G,C,np.array([[1.,0,0],[0,1,0]]),(800,520),np.ones(len(T),bool));l=np.array([.5,-.7,-.5]);l/=np.linalg.norm(l);i=np.full((520,800),244.,np.float32);i[on]=26+70*np.clip(N[on]@l,0,1)**1.5+np.random.default_rng(1).normal(0,1.5,on.sum());i=cv.GaussianBlur(i,(0,0),.8+soft);i=cv.cvtColor(np.uint8(np.clip(i,0,255)),cv.COLOR_GRAY2BGR)
  if extra:extra(i,lambda p:tuple(int(x) for x in seen(np.array(p,float)/1000,C)[0]))
  cv.imwrite(f,i);return C
 names=lambda T:dict(T=T,V=rounded(T,25),uv=None,mat=None,tan=None,N=['a']*len(T),maps={})
 with tempfile.TemporaryDirectory() as t:
  t=Path(t);f=str(t/'p.png');full=part();C=photo(full,f);at=lambda *p:[int(x) for x in seen(np.array(p,float)/1000,C)[0]]
  S=[dict(px=at(30,2.5,36),what='slope along the top'),dict(px=at(70,0,31),what='narrow band under the slope'),dict(px=at(22,3,16),what='floor of the sunk field'),dict(px=at(4,0,16),what='face beside the field')];q=dict(part='plate',pieces=['a'],own_photo=dict(file=f,alone=True),match=dict(front=[.25,-1,.3]),surfaces=S)
  b,n=compare(q,names(full),out=DBG);print(' the same part:',n[0]);assert not b,b
  plain,n=compare(q,names(part(0,0,0,0)),out=t/'plain.jpg');print(' a plain block:',n[0]);assert sum('lines' in x for x in plain)>=2 and any('one flat face' in x for x in plain),plain
  for k,a in(('slope left out',(0,1,4,1)),('sunk field left out',(1,0,4,1)),('ribs left out',(1,1,0,1)),('two of four ribs left out',(1,1,2,1)),('boss left out',(1,1,4,0))):b,_=compare(q,names(part(*a)));assert b,k;print(' refused:',k,'->',b[0][:90])
  def dirt(i,p):cv.line(i,p((40,0,3)),p((48,0,10)),(190,190,190),2);cv.putText(i,'A7',p((12,3,12)),0,.9,(200,200,200),2)
  photo(full,f,dirt);b,_=compare(q,names(full));assert b,'a scratch and print make rings';get=lambda b:[dict(at=json.loads(re.search(r'\[.*?\]',x)[0]),size=float(re.search(r'size ([\d.]+)',x)[1])) for x in b if 'lines at' in x]
  P=[dict(x,**{'is':'scratch','why':f'bright scratch or painted number in place {n}, nothing raised'}) for n,x in enumerate(get(b))];assert not compare(q,names(full),P)[0],compare(q,names(full),P)[0];assert compare(q,names(full),[dict(x,why='x') for x in P])[0],'set aside without a reason';assert compare(q,names(full),[dict(x,size=x['size']/3) for x in P])[0],'a ring that grew';assert compare(q,names(full),[dict(P[0],why=p_) if 0 else dict(x,why='the very same words for every ring here') for x in P for p_ in '1'])[0] or len(P)<2,'same words';print(' a scratch and print: set aside one by one, with a reason each')
  photo(full,f,soft=14);assert compare(q,names(full))[0],'a blurred photo proves nothing';print(' a blurred photo is refused')
  photo(full,f);pts=[[at(*p),list(p)] for p in((0,0,0),(80,0,0),(80,10,40),(0,10,40),(10,0,8),(34,0,24),(46,-4,20))];r=dict(q,relief=dict(points=pts,front=[.25,-1,.3]));b,n=compare(r,names(full));assert not b,b;print(' camera from places:',n[0]);pts[2][0][0]-=120;assert any('do not fit' in x for x in compare(r,names(full))[0]),'a wrong place'
  J=dict(parts=[q]);(t/'drawings.json').write_text(json.dumps(J));assert not plan(t),plan(t)
  for k,v in(('no surfaces',dict(surfaces=[])),('two only',dict(surfaces=S[:2])),('same words',dict(surfaces=[dict(x,what='a flat face') for x in S])),('off the photo',dict(surfaces=S[:2]+[dict(px=[5000,3],what='somewhere else')])),('other photo without a reason',dict(relief=dict(photo=str(t/'plain.jpg'))))):(t/'drawings.json').write_text(json.dumps(dict(parts=[dict(q,**v)])));assert plan(t),k
 print('relief: the real shape passes; a plain block, a lost slope, field, rib or boss, a blurred photo, a wrong camera and excuses without a reason are refused')
if __name__=='__main__':
 sys.stdout.reconfigure(encoding='utf8');a=sys.argv[1:]
 if a==['--test']:test();sys.exit()
 opt={}
 for k in('--shape','--model','--maps','--jobs','--out'):
  if k in a:n=a.index(k);opt[k[2:]]=a[n+1];del a[n:n+2]
 if not a:print(__doc__);sys.exit(1)
 if '--plan' in a:
  bad=[x for d in a if d!='--plan' for x in plan(d)];[print('RELIEF',x) for x in bad];print('every surface is numbered on its photo' if not bad else f'{len(bad)} open');sys.exit(bool(bad))
 sys.exit(not run(a[0],a[1:],opt.get('shape'),opt.get('model'),opt.get('maps'),int(opt.get('jobs',6)),opt.get('out')))
