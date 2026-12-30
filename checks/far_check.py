"""Far levels must look like the closest one. Compares the painted colour of every level with LOD0 from ten sides.
python far_check.py game/NAME_LOD0.glb [fit.json]
Catches: a part poking through the band round it, paint of one part on another, a belt or cable that sank out of sight, dark gaps, a part that is gone, a hose or post that
no longer runs in the middle of where it should.
Clear glass and plastic is looked through. A side nobody can ever see, such as a back that is fixed to a wall, goes in fit.json as "away": [{"side": "back", "why": "..."}].
Stickers, dials and printed words ("prints" in fit.json) must keep their shape: at no level may any spot of them slide or bend. A label wrapped round a curved wall lists
its true size as "whole": [width, height] beside the narrow "size" that the other check uses.
A real exception goes in fit.json as "far": [{"at": [x,y,z] metres, "within": metres, "why": "..."}]."""
import json,struct,sys
from pathlib import Path
import numpy as np,cv2 as cv
from fit_check import load,pixels,place,excused
VIEWS=[(1,0,.15),(-1,0,.15),(0,1,.15),(0,-1,.15),(0,0,1)]+[(x,y,.7) for x in(-1,1) for y in(-1,1)]
SIDE=['right','left','back','front','top','back... left','front left','back right','front right'];SIDE[5:]=['front left, above','back left, above','front right, above','back right, above']
FINE=420                      # pixels across the model
REACH={1:.005,2:.008,3:.012}  # share of the model's size a colour may move at each level
OFF={1:44,2:48,3:52}          # how far a colour may differ (of 255) before it is another colour
TINT=6;TINTED={1:.001,2:.001,3:.0022}            # a faint but wide change of hue: a brown board where black vinyl was. Share of the picture it must cover
PATCH={1:.00035,2:.0005,3:.0007} # share of the model's picture a wrong patch must cover to be seen
def paint(path,G):
 "Base colour pictures of a GLB, small enough that one pixel is about one pixel of the view."
 with open(path,'rb') as f:
  h=f.read(20);doc=json.loads(f.read(struct.unpack_from('<I',h,12)[0]));f.read(8);at=f.tell();out=[]
  for m in doc.get('materials',[]):
   q=m.get('pbrMetallicRoughness',{});c=np.array(q.get('baseColorFactor',(1,1,1,1))[:3],float);t=q.get('baseColorTexture')
   if t is None:out.append(np.full((4,4,3),255*np.clip(c,0,1)**(1/2.2),np.float32));continue
   v=doc['bufferViews'][doc['images'][doc['textures'][t['index']]['source']]['bufferView']];f.seek(at+v.get('byteOffset',0));im=cv.imdecode(np.frombuffer(f.read(v['byteLength']),np.uint8),cv.IMREAD_REDUCED_COLOR_2 if v['byteLength']>4e6 else cv.IMREAD_COLOR)
   s=1024/max(im.shape[:2]);im=cv.resize(im,None,fx=s,fy=s,interpolation=cv.INTER_AREA) if s<1 else im;out.append(im.astype(np.float32))
 return out
def picture(G,tex,d,step,lo,shape):
 "Colour seen at every pixel and where that pixel is, without any light."
 p,h,f,up,(H,W),back=pixels(G['T'],d,step);i=np.flatnonzero(np.r_[True,p[1:]!=p[:-1]]);p,h,f=p[i],h[i],f[i];X=back(p,h);u,w,n=axes(d)
 T,U=G['T'][f],G['uv'][f];a,b,c=T[:,0],T[:,1],T[:,2];N=np.cross(b-a,c-a);nn=np.maximum((N*N).sum(1),1e-30);v=(np.cross(X-a,c-a)*N).sum(1)/nn;q=(np.cross(b-a,X-a)*N).sum(1)/nn;t=U[:,0]*(1-v-q)[:,None]+U[:,1]*v[:,None]+U[:,2]*q[:,None]
 C=np.zeros((len(p),3),np.float32)
 for m in np.unique(G['mat'][f]):
  k=G['mat'][f]==m;I=tex[m];C[k]=I[(np.nan_to_num(t[k,1])%1*I.shape[0]).astype(int)%I.shape[0],(np.nan_to_num(t[k,0])%1*I.shape[1]).astype(int)%I.shape[1]]
 A=np.rint(np.stack([X@u,X@w],-1)/step-lo).astype(int);ok=((A>=0)&(A<shape[::-1])).all(1);A=A[ok];o=np.zeros((*shape,3),np.float32);on=np.zeros(shape,np.uint8);Q=np.zeros((*shape,3),np.float32);o[A[:,1],A[:,0]]=C[ok];on[A[:,1],A[:,0]]=1;Q[A[:,1],A[:,0]]=X[ok];return o,on,Q
from fit_check import axes
def odd(A,on,B,bn,r):
 "How far each colour of A is from every colour B shows within r pixels. 0 where B shows nothing near."
 k=np.ones((2*r+1,)*2,np.uint8);hi=cv.dilate(np.where(bn[...,None]>0,B,-1e3).astype(np.float32),k);lo=cv.erode(np.where(bn[...,None]>0,B,1e3).astype(np.float32),k);d=np.maximum(A-hi,lo-A).max(2);inner=cv.erode(bn,k);return np.where((on>0)&(inner>0),np.maximum(d,0),0)
THIN=.007;WIDE=.05             # half width of a hose, tube, post or lever, as a share of the model's size
KEEP={1:.62,2:.55,3:.5}       # how much of its half width must still lie on both sides of its middle line
def lean(on,far,l):
 "Hoses, tubes and posts whose middle line is no longer in the middle at the far level: [(pixels, mask)]."
 D=cv.distanceTransform(on,cv.DIST_L2,5);E=cv.distanceTransform(far,cv.DIST_L2,5);size=max(on.shape);top=(D>=cv.dilate(D,np.ones((3,3),np.uint8))-.01)&(D>THIN*size)&(D<WIDE*size)
 # only stretches of an even width count as a hose or post; ends and corners do not
 k=np.ones((9,9),np.uint8);even=cv.erode(np.where(top,D,1e3).astype(np.float32),k)>.8*D;bad=(top&even&(E<KEEP[l]*D-.5)).astype(np.uint8);n,lab,st,_=cv.connectedComponentsWithStats(cv.dilate(bad,np.ones((3,3),np.uint8)),connectivity=8);out=[]
 for i in range(1,n):
  z=(lab==i)&(bad>0);w=D[z].mean()
  if np.hypot(*st[i,2:4])>=max(2.2*w,8):out.append((z.sum(),z,E[z].mean()/w))
 return out
def solid(path,G):
 "The same model without its clear parts. One that is clear throughout, such as a glass beaker, stays whole."
 with open(path,'rb') as f:h=f.read(20);doc=json.loads(f.read(struct.unpack_from('<I',h,12)[0]))
 c=np.array([m.get('alphaMode')=='BLEND' for m in doc.get('materials',[])]+[False]*len(G['names']));k=~c[G['mat']];k=k if k.any() else ~k;return {**G,**{n:G[n][k] for n in('T','uv','mat')}}
AWAY=dict(right=(1,0,0),left=(-1,0,0),back=(0,1,0),front=(0,-1,0),top=(0,0,1),bottom=(0,0,-1))
def seen(S):
 "The views from which somebody can really stand."
 u=[]
 for q in S.get('away',[]):
  assert q.get('side') in AWAY and len(q.get('why',''))>9,'"away" needs a side (right, left, back, front, top, bottom) and a reason';u.append(AWAY[q['side']])
 return [(d,s) for d,s in zip(VIEWS,SIDE) if not any(np.dot(d,a)>.05 for a in u)]
BEND={1:.03,2:.045,3:.07}      # how far a spot of a print may slide, as a share of its shorter side
SLIDE={1:(.0008,0),2:(.0012,.0006),3:(.0018,.0015)} # and what nobody can see at the distance of that level: metres, or this share of the model's size
LARGE=25                      # a print bigger than 1/25 of the model must still be there at the farthest level
def cast(G,O,d,reach):
 "Every triangle each ray meets within reach: (ray, distance, triangle, texture place, 3D place)."
 T=G['T'];lo=np.minimum(O,O+d*reach).min(0)-1e-6;hi=np.maximum(O,O+d*reach).max(0)+1e-6;F=np.flatnonzero((T.min(1)<=hi).all(1)&(T.max(1)>=lo).all(1));a=T[F,0];e,f=T[F,1]-a,T[F,2]-a;h=np.cross(d,f);q=(e*h).sum(1);ok=np.abs(q)>1e-14;F,a,e,f,h,q=(v[ok] for v in(F,a,e,f,h,q));U=G['uv'];out=[]
 for i,o in enumerate(O):
  s=o-a;u=(s*h).sum(1)/q;k=np.cross(s,e);v=(k@d)/q;t=(f*k).sum(1)/q
  for j in np.flatnonzero((u>=-1e-6)&(v>=-1e-6)&(u+v<=1+1e-6)&(t>0)&(t<reach)):out.append((i,t[j],F[j],U[F[j]].T@np.array((1-u[j]-v[j],u[j],v[j])),o+d*t[j]))
 return out
def bent(G,L,p,l,n=(11,7)):
 "How far, in metres, the spots of one print have moved over its surface at a far level, and the share of them that is no longer there."
 un=lambda v:np.asarray(v,float)/np.linalg.norm(v);c=np.array(p['at'],float);z=un(p['normal']);y=un(p['up']);x=np.cross(y,z);W,H=p.get('whole',p['size']);up=min(.03,max(W,H)*.6+.004)
 if H>W:n=n[::-1]
 P_=c+z*up;O=np.array([P_+x*W*i+y*H*j for i in np.linspace(-.47,.47,n[0]) for j in np.linspace(-.47,.47,n[1])]);A={}
 deep=.0008 if p.get('covered') else max(.002,.012*np.ptp(G['T'].reshape(-1,3),axis=0).max()) # a far level may fill in the recess a label lies in, which brings the label forward
 def front(M,i,t,k,want,near=.002): # the face that is seen where the print should be, not what lies a hair behind it
  T=M['T'][k];return np.cross(T[1]-T[0],T[2]-T[0])@z>0 and (abs(t-want)>near,t if abs(t-want)<=near else abs(t-want))
 for i,t,f,uv,X in cast(G,O,-z,2*up):
  q=front(G,i,t,f,up)
  if q and (i not in A or q<A[i][4]):A[i]=(t,f,uv,X,q)
 if not A:return 0.,0.
 r=max(W,H)*.75+.01;near=np.flatnonzero((np.linalg.norm(G['T']-c,axis=2).min(1)<r)|((G['T'].min(1)<c+r).all(1)&(G['T'].max(1)>c-r).all(1)));U=G['uv'][near];M=G['mat'][near];a=U[:,0];e,f=U[:,1]-a,U[:,2]-a;D=e[:,0]*f[:,1]-e[:,1]*f[:,0];D=np.where(np.abs(D)<1e-16,np.inf,D);S={}
 B={}
 for i,t,k,uv,_ in cast(L,O,-z,2*up):
  if i in A and abs(t-A[i][0])<.012:
   q=front(L,i,t,k,A[i][0],deep)
   if q and (i not in B or q<B[i][3]):B[i]=(t,k,uv,q)
 for i,(t,k,uv,_) in B.items(): # which spot of the closest level wears the paint seen here
  s=uv-a;u=(s[:,0]*f[:,1]-s[:,1]*f[:,0])/D;v=(e[:,0]*s[:,1]-e[:,1]*s[:,0])/D;ok=np.flatnonzero((u>=-.02)&(v>=-.02)&(u+v<=1.02)&(M==L['mat'][k]))
  for j in ok:
   T=G['T'][near[j]];Y=T[0]*(1-u[j]-v[j])+T[1]*u[j]+T[2]*v[j];X=Y-A[i][3];w=np.hypot(X@x,X@y)
   if i not in S or (round(w,5),-(Y@z))<(round(S[i][0],5),-(S[i][1]@z)):S[i]=(w,Y)
 K=list(S);top={} # paint that lies under the print on the closest level: the label itself is gone here and only what it stuck on is left
 if K:
  Y=np.array([S[i][1] for i in K]);Q=Y+(up-(Y-c)@z)[:,None]*z
  for i,t,*_ in cast(G,Q,-z,2*up):
   if t>up-(Y[i]-c)@z-(deep if p.get('covered') else .003):top[i]=min(top.get(i,9.),t)
  S={k:S[k][0] for i,k in enumerate(K) if top.get(i,9.)>up-(Y[i]-c)@z-6e-5}
 return (float(np.percentile(list(S.values()),95)) if S else 0.),1-len(S)/len(A)
def bends(G,L,S,l):
 out=[];size=np.ptp(G['T'].reshape(-1,3),axis=0).max()
 for p in S.get('prints',[]):
  W,H=p.get('whole',p['size']);w,gone=bent(G,L,p,l)
  if excused(p['at'],S.get('far',[])):continue
  if gone<.6 and w>max(SLIDE[l][0],SLIDE[l][1]*size,BEND[l]*min(W,H)):out.append(f"LOD{l} print {p['name']} is bent or shifted: its spots lie up to {w*1000:.1f} mm from where LOD0 has them. Give the surface straight columns and rows along the edges of the print, the same at every level")
  if gone>.25 and (l<3 or np.sqrt(W*H)>=size/LARGE):out.append(f"LOD{l} print {p['name']}: {100*gone:.0f}% of it is not there")
 return out
def faults(glb,spec=None,levels=(1,2,3)):
 glb=Path(glb);S=json.loads(Path(spec).read_text(encoding='utf8')) if spec and Path(spec).is_file() else {};G=solid(glb,load(glb));far={}
 for l in levels:
  f=glb.with_name(glb.name.replace('LOD0',f'LOD{l}'))
  if f.is_file():far[l]=(lambda f=f:(lambda L:(L,paint(f,L)))(solid(f,load(f))))
 return compare(G,paint(glb,G),far,S)+[b for l in far for b in bends(G,far[l]()[0],S,l)]
def compare(G,tex,far,S={}):
 P=G['T'].reshape(-1,3);size=np.ptp(P,axis=0).max();step=size/FINE;out=[];near=[]
 blur=lambda c,on:cv.GaussianBlur(c*on[...,None],(0,0),1.)/np.maximum(cv.GaussianBlur(on.astype(np.float32),(0,0),1.),1e-3)[...,None]
 views=seen(S)
 for d,_ in views:
  u,w,n=axes(d);q=np.stack([P@u,P@w],-1)/step;lo=np.floor(q.min(0))-8;shape=tuple((np.ceil(q.max(0))-lo+9).astype(int)[::-1]);c,on,X=picture(G,tex,d,step,lo,shape);near.append((lo,shape,blur(c,on),on,X))
 for l,get in far.items():
  L,tl=get();r=max(2,round(REACH[l]*FINE));found=[]
  for d,side,(lo,shape,c,on,X) in ((d,s,q) for (d,s),q in zip(views,near)):
   a,an,Y=picture(L,tl,d,step,lo,shape);a=blur(a,an);least=max(8,PATCH[l]*on.sum())
   for a_,z,e in lean(on,an,l):
    at=np.median(X[z],0)
    if excused(at,S.get('far',[])) or any(np.linalg.norm(at-q[0])<size/12 and q[3][:4]=='tube' for q in found):continue
    found.append((at,a_*step**2*1e6,e,f'tube, hose or post is off its line or too thin ({100*e:.0f}% of its half width left on one side)',side))
   hue=lambda q,o:(lambda v:60*(v/(v.mean(2,keepdims=True)+20)-(v/(v.mean(2,keepdims=True)+20)).mean(2,keepdims=True)))(cv.GaussianBlur(q*o[...,None],(0,0),2.)/np.maximum(cv.GaussianBlur(o.astype(np.float32),(0,0),2.),1e-3)[...,None]);T=[(odd(hue(a,an),an,hue(c,on),on,r),Y,'has another tint than LOD0 there',TINT,max(least,TINTED[l]*on.sum()))]+([(odd(hue(c,on),on,hue(a,an),an,r),X,'has lost a tint LOD0 shows there',TINT,max(least,TINTED[l]*on.sum()))] if l<3 else [])
   for D,Z,what,off,least in[(odd(a,an,c,on,r),Y,'shows a colour LOD0 does not have there',OFF[l],least),(odd(c,on,a,an,r),X,'has lost something LOD0 shows there',OFF[l],least)]+T:
    m=cv.morphologyEx((D>off).astype(np.uint8),cv.MORPH_OPEN,np.ones((2,2) if off>TINT else (3,3),np.uint8));n,lab,st,_=cv.connectedComponentsWithStats(m,connectivity=8)
    for i in range(1,n):
     if st[i,4]<least:continue
     z=lab==i;at=np.median(Z[z],0)
     if excused(at,S.get('far',[])) or any(np.linalg.norm(at-q[0])<size/25 and what==q[3] for q in found):continue
     found.append((at,st[i,4]*step**2*1e6,D[z].mean(),what,side))
  out+=[f'LOD{l} {what}: {a_:.0f} mm2 at {place(at)}, seen from the {side}' for at,a_,e,what,side in sorted(found,key=lambda q:-q[1])]
 return out
def test():
 "Each fault found on a real model, made again on purpose. A new kind of fault gets its own case here."
 from fit_check import sunk,floating,crumbs
 def pipe(path,rad,n,m,turn=0.):
  P=np.array(path,float);R=[];t=np.linspace(0,2*np.pi,n,endpoint=False)+turn
  for i in range(len(P)):d=P[min(i+1,len(P)-1)]-P[max(i-1,0)];d/=np.linalg.norm(d);x=np.cross(d,(0,1.,0));x/=np.linalg.norm(x);y=np.cross(d,x);R.append(P[i]+rad*(np.cos(t)[:,None]*x+np.sin(t)[:,None]*y))
  T=[]
  for a,b in zip(R,R[1:]):
   for j in range(n):k=(j+1)%n;T+=[(a[j],b[k],a[k]),(a[j],b[j],b[k])]
  for c,o in((R[0],1),(R[-1],-1)):
   for j in range(1,n-1):T.append((c[0],c[j],c[j+1])[::o])
  T=np.array(T);v=(T[:,0]*np.cross(T[:,1],T[:,2])).sum();return (T if v>0 else T[:,::-1]),m
 def slab(lo,hi,m):
  x,y,z=zip(lo,hi);c=np.array([(x[i],y[j],z[k]) for i in(0,1) for j in(0,1) for k in(0,1)],float);q=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)];return np.array([c[list(t)] for a,b,d,e in q for t in((a,b,d),(a,d,e))]),m
 def model(*A):T=np.concatenate([a for a,_ in A]);return dict(T=T,uv=np.zeros((len(T),3,2)),mat=np.concatenate([np.full(len(a),m) for a,m in A]),names=['red','black','no material'],texels=[(4,4)]*3)
 tex=[np.full((4,4,3),c,np.float32) for c in((30,30,200),(25,25,25))];bottle=slab((-.08,-.08,0),(.08,.08,.5),0);run=lambda a,b,l=3:compare(a,tex,{l:lambda:(b,tex)})
 arc=[(.12+.1*np.cos(a),0,.5+.1*np.sin(a)) for a in np.linspace(np.pi,0,13)];grip=lambda n,r:pipe([(.22,0,.5),(.22,0,.2)],r,n,1);band=lambda r,n:pipe([(.22,0,.38),(.22,0,.34)],r,n,0)
 good=model(bottle,pipe(arc,.012,16,1),grip(16,.02),band(.022,16));assert not run(good,model(bottle,pipe(arc[::2],.0125,8,1),grip(8,.02),band(.0225,8))),'an honest far level must pass'
 assert any('colour' in q for q in run(good,model(bottle,pipe(arc[::2],.0125,8,1),grip(8,.024),band(.0225,8)))),'the grip pokes through its red band'
 assert any('off its line' in q for q in run(good,model(bottle,pipe([arc[0],arc[4],arc[12]],.012,3,1),grip(8,.02),band(.0225,8)))),'the hose cuts its bend and has three sides'
 assert any('lost' in q for q in run(good,model(bottle,pipe(arc[::2],.0125,8,1),grip(8,.02)))),'the band is gone'
 behind=model(bottle,slab((-.05,.08,.1),(.05,.09,.4),1));assert run(behind,model(bottle)) and not compare(behind,tex,{3:lambda:(model(bottle),tex)},{'away':[{'side':'back','why':'fixed to the wall'}]}),'a plate that only the wall can see'
 cloth=[np.full((4,4,3),c,np.float32) for c in((48,48,48),(30,43,62))];seat=lambda *A:model(slab((-.2,-.2,0),(.2,.2,.1),0),*A);board=slab((-.2,-.2,.1),(.2,-.14,.101),1);assert not compare(seat(),cloth,{2:lambda:(seat(),cloth)}) and any('tint' in q for q in compare(seat(),cloth,{2:lambda:(seat(board),cloth)})),'a brown board beside a black cushion'
 pad=slab((-.25,-.9,0),(.25,.9,.08),0);belt=lambda z:slab((-.24,-.025,z),(.24,.025,z+.002),1)
 for l in range(4):assert not sunk(model(pad,belt(.08))['T'],l) and sunk(model(pad,belt(.06))['T'],l),f'a belt under the mattress, level {l}'
 bar=lambda x:slab((x,-.02,.2),(x+.3,.02,.24),1);f=lambda x:floating(model(bottle,bar(x))['T'],span=.0024);assert not f(.08) and f(.09),'a handle that nothing holds'
 def grip_(rows,cols,edge): # a handle that gets narrower in the middle, with a sticker down its back
  Y=np.linspace(0,.2,21);w=.018+.012*np.abs(np.linspace(-1,1,21))**2;X=np.array([[(-w_ if not k else w_ if k==6 else (edge if edge else w_*2/3)*(k-3)/2) for k in range(7)] for w_ in w]);P_=np.stack([X,np.repeat(Y[:,None],7,1),.03-X**2*9],-1);u_=np.stack([(X+.04)/.08,np.repeat(Y[:,None],7,1)/.2],-1);r_,c_=list(rows),list(cols);T_=[];V_=[]
  for a_,b_ in zip(r_,r_[1:]):
   for p_,q_ in zip(c_,c_[1:]):
    for t_ in(((a_,p_),(a_,q_),(b_,q_)),((a_,p_),(b_,q_),(b_,p_))):T_.append([P_[i] for i in t_]);V_.append([u_[i] if edge else ((u_[i][0]*.08-.04)*.03/w[i[0]]/.08+.5,u_[i][1]) for i in t_])
  return dict(T=np.array(T_),uv=np.array(V_),mat=np.zeros(len(T_),int),names=['a'])
 st=dict(prints=[dict(name='sticker',at=[0,.1,.03],normal=[0,0,1],up=[0,1,0],size=[.024,.16],why='test')]);full=(range(21),range(7));few=((0,10,20),(0,1,5,6))
 assert not bends(grip_(*full,.012),grip_(*few,.012),st,3),'a sticker between two straight edges keeps its shape'
 assert any('bent' in q for q in bends(grip_(*full,0),grip_((0,5,20),(0,3,6),0),st,3)),'a sticker over columns that run in and out with the handle gets mangled'
 back=slab((-.1,-.1,0),(.1,.1,.02),0);tag=slab((-.04,-.02,.02),(.04,.02,.0203),1)
 def two(*A):
  g=model(*A);n=0
  for a,m in A:g['uv'][n:n+len(a)]=(a[...,:2]+.1)/.2;n+=len(a)
  return g
 st=dict(prints=[dict(name='plate',at=[0,0,.0203],normal=[0,0,1],up=[0,1,0],size=[.07,.036],why='test')]);assert not bends(two(back,tag),two(back,tag),st,3) and any('not there' in q for q in bends(two(back,tag),two(back),st,3)),'a big label that is gone far away'
 up=two(back,tag);up['T']=up['T'].copy();up['T'][-len(tag[0]):]+=(0,0,.0022);assert not bends(two(back,tag),up,st,2),'a label whose recess was filled in lies a little further out, but it is there'
 z=good['T'].copy();assert not crumbs(z)[1];z[4,2]=z[4,1];assert crumbs(z)[1]==1,'a triangle without any size'
 print('self test ok')
if __name__=='__main__':
 if sys.argv[1:]==['--test']:test();sys.exit()
 r=faults(*sys.argv[1:3]);print('\n'.join(r) if r else 'Far levels show what the closest one shows');sys.exit(bool(r))
