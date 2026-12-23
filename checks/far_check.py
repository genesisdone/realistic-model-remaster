"""Far levels must look like the closest one. Compares the painted colour of every level with LOD0 from ten sides.
python far_check.py game/NAME_LOD0.glb [fit.json]
Catches: a part poking through the band round it, paint of one part on another, a belt or cable that sank out of sight, dark gaps, a part that is gone, a hose or post that
no longer runs in the middle of where it should.
Clear glass and plastic is looked through. A side nobody can ever see, such as a back that is fixed to a wall, goes in fit.json as "away": [{"side": "back", "why": "..."}].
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
 "The same model without its clear parts."
 with open(path,'rb') as f:h=f.read(20);doc=json.loads(f.read(struct.unpack_from('<I',h,12)[0]))
 c=np.array([m.get('alphaMode')=='BLEND' for m in doc.get('materials',[])]+[False]*len(G['names']));k=~c[G['mat']];return {**G,**{n:G[n][k] for n in('T','uv','mat')}}
AWAY=dict(right=(1,0,0),left=(-1,0,0),back=(0,1,0),front=(0,-1,0),top=(0,0,1),bottom=(0,0,-1))
def seen(S):
 "The views from which somebody can really stand."
 u=[]
 for q in S.get('away',[]):
  assert q.get('side') in AWAY and len(q.get('why',''))>9,'"away" needs a side (right, left, back, front, top, bottom) and a reason';u.append(AWAY[q['side']])
 return [(d,s) for d,s in zip(VIEWS,SIDE) if not any(np.dot(d,a)>.05 for a in u)]
def faults(glb,spec=None,levels=(1,2,3)):
 glb=Path(glb);S=json.loads(Path(spec).read_text(encoding='utf8')) if spec and Path(spec).is_file() else {};G=solid(glb,load(glb));far={}
 for l in levels:
  f=glb.with_name(glb.name.replace('LOD0',f'LOD{l}'))
  if f.is_file():far[l]=(lambda f=f:(lambda L:(L,paint(f,L)))(solid(f,load(f))))
 return compare(G,paint(glb,G),far,S)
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
 z=good['T'].copy();assert not crumbs(z)[1];z[4,2]=z[4,1];assert crumbs(z)[1]==1,'a triangle without any size'
 print('self test ok')
if __name__=='__main__':
 if sys.argv[1:]==['--test']:test();sys.exit()
 r=faults(*sys.argv[1:3]);print('\n'.join(r) if r else 'Far levels show what the closest one shows');sys.exit(bool(r))
