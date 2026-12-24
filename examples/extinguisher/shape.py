"""Carbon dioxide extinguisher. Millimetres, foot at z 0, bottle on the z axis, label toward -y, levers to +x, horn at -x, as on the original.
Bottle with dome and neck, chromed valve, blackened lever, ring pin, crimped hose, steel clip and label follow the photographed Amerex 330 (ext-front, ext-used); the flared horn on its left side is the old model's."""
exec(compile((K/'steel_file.py').read_text(encoding='utf8'),'steel_file.py','exec'))
M0='Body';PIECE=1200;CH='chrome';RC=110.
nn=lambda *v:v[min(lod,len(v)-1)]
def rev(name,kind,prof,n,steps,fr=W,tol=1.,cols=None,dens=1.,start=0.,oval=None,must=()):
 """Turned part with a fixed number of sides. Every level keeps every steps[lod]-th of them, so print and seams stay where they are. cols limits it to some of the sides."""
 q0=np.array(prof,float);k=steps[lod];a,b=cols or (0,n);keep=np.arange(a,b+1,k);th=np.arange(a,b+1)*2*pi/n+start;d=np.diff(q0,axis=0);disc=np.abs(d[:,0])>np.abs(d[:,1])*1.2;i=0;m=0
 while i<len(d):
  j=i
  while j<len(d) and disc[j]==disc[i]:j+=1
  q=q0[i:j+1];s=np.array([oval(z) if oval else (1.,1.,0.) for _,z in q]);x=q[:,:1]*np.cos(th)*s[:,:1]+s[:,2:];y=q[:,:1]*np.sin(th)*s[:,1:2];P=fr(x,y,q[:,1:2]);r=thin(P,TOL[lod]*tol);r=np.unique(np.r_[r,[v-i for v in must if i<=v<=j]]).astype(int)
  if disc[i]:X,Y=x-x.min(),y-y.min()
  else:X=np.repeat(((th-th[0])*(q[:,0]*s[:,:2].mean(1)).mean())[None],len(q),0);Y=np.repeat(np.concatenate([[0],np.hypot(*np.diff(q,axis=0).T).cumsum()])[:,None],len(th),1)
  key=island(f'{name}{m}',X.max(),Y.max(),kind,'round' if disc[i] else 'u',dens,M0);g=np.ix_(r,keep-a);T=np.stack([X[g],Y[g]],-1).reshape(-1,2);w=len(keep)
  add(P[g].reshape(-1,3),[(u*w+v,u*w+v+1,u*w+w+v+1,u*w+w+v) for u in range(len(r)-1) for v in range(w-1)],T,key);i=j;m+=1
 return th[keep-a]
def lid_(name,kind,r,z,n,steps,fr=W,start=0.,dens=1.,oval=None):
 "Flat end of a turned part."
 t=(np.arange(0,n,steps[lod])*2*pi/n+start);s=oval(z) if oval else (1.,1.,0.);x,y=r*np.cos(t)*s[0]+s[2],r*np.sin(t)*s[1];poly(name,kind,fr(x,y,z),np.stack([x,y],1),dens=dens)
def tube(name,kind,r,path,right,n,steps,caps=True,tol=1.,dens=1.):
 "Round section along a path that is thinned for the level."
 P=np.asarray(path,float);P=P[thin(P[:,None],TOL[lod]*tol)] if len(P)>2 else P;t=np.arange(0,n+1,steps[lod])*2*pi/n;s=np.stack([r*np.cos(t),r*np.sin(t)],1);along(name,kind,s,P,right,caps=caps,tol=.001,least=(len(P),len(s)),dens=dens)
def smooth(P,n):
 P=np.array(P,float);out=[]
 for i in range(len(P)-1):
  a,b,c,d=P[max(i-1,0)],P[i],P[i+1],P[min(i+2,len(P)-1)]
  for t in np.linspace(0,1,n+1)[:-1]:out.append(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3))
 return np.array(out+[P[-1]])
def bend(P,r,m):
 a,c,b=(np.array(p,float) for p in P);u,v=unit(a-c),unit(b-c);o=c+(u+v)*r;return np.array([a]+[o-v*r*cos(t)-u*r*sin(t) for t in np.linspace(0,pi/2,m+1)]+[b])
S48=(1,2,3,6);S16=(1,2,2,4);S12=(1,2,2,3) # sides left out per level
TOP=362.;DOME=[(RC*cos(a),TOP+104*sin(a)) for a in np.linspace(0,radians(73),13)]
def bottle():
 with part('bottle'):
  F_=[(62,12),(74,2),(82,0)]+[(82+28*sin(a),28-28*cos(a)) for a in np.linspace(0,pi/2,6)[1:]]+[(RC,32)];lid_('under','red',62,12,48,S48,dens=.5);rev('foot','red',F_,48,S48,tol=1.2,dens=.8,must=(2,) if lod<3 else ())
  rev('front','red',[(RC,32),(RC,TOP)],48,S48,cols=(30,42),dens=1.5);rev('wall','red',[(RC,32),(RC,TOP)],48,S48,cols=(42,78)) # label and maker's mark are stuck on 'front'
  D_=DOME+[(28.6,464),(27,468),(27,487)];rev('dome','red',D_,48,S48,tol=nn(1.2,1.2,1.2,1.25))
 with part('band'):
  B_=[(RC-.3,336),(RC+1.4,336),(RC+1.4,360),(RC-.3,360)]
  for i,q in enumerate((B_[:2],B_[1:3],B_[2:])):rev(f'b{i}','redband',q,48,S48,tol=.1) if lod<3 or i==1 else None
 z=348.;r=18.2;y0=r*sin(radians(48));x0=-168+r*cos(radians(48));a=np.radians(np.linspace(-48,-312,17));C=[(-107.5,-y0),(x0+3,-y0)]+[(-168+r*cos(t),r*sin(t)) for t in a]+[(x0+3,y0),(-107.5,y0)];C=np.array(C)
 if lod<2:C=C[thin(C[:,None],TOL[lod]*nn(.7,.9))]
 else:g=np.radians([45,0,-45,-90,-135,-180,-225,-270,-315])[::-1];rr_=18.6/cos(radians(0));C=np.array([(-107.5,-y0),(x0+3,-y0)]+[(-168+rr_*cos(t),rr_*sin(t)) for t in np.radians([-45,-90,-135,-180,-225,-270,-315])]+[(x0+3,y0),(-107.5,y0)]) # the grip has eight sides here, corners at every 45 degrees
 n=len(C);R_=np.array([unit(np.append(C[min(i+1,n-1)]-C[max(i-1,0)],0)) for i in range(n)]);P=np.c_[C,np.full(n,z)]
 with part('clip',orient=True):
  along('c','redband',np.array([(-.75,-12),(.75,-12),(.75,12),(-.75,12),(-.75,-12)]),P,np.cross(R_,(0,0,1)),tol=.001,least=(n,5))
  if lod>2:cur['f']=[q for q in cur['f'] if any(np.hypot(cur['v'][i][0]+168,cur['v'][i][1])>18.9 and True for i in q[0]) and (max(cur['v'][i][0] for i in q[0])>x0+2 or np.ptp([cur['v'][i][2] for i in q[0]])>10)] # nobody sees the inside and the thin edges of the band round the grip
 bolt('clip_bolt',Fr((-133,-y0-.7,z),(1,0,0),(0,0,1)),11.1,4.2,False);bolt('clip_nut',Fr((-133,y0+.7,z),(-1,0,0),(0,0,1)),11.1,5.2,False)
def chan(w,h,t):a=[(-w/2,-h),(-w/2,0),(w/2,0),(w/2,-h)];return np.array(a+([(w/2-t,-h),(w/2-t,-t),(-w/2+t,-t),(-w/2+t,-h)] if lod<2 else [])+a[:1],float) # outer faces first, so far levels without the hollow wear the same paint
def pressed_lever(name,kind,Q,t):
 "Folded steel lever: Q holds x, z of the top, width and depth of the sides at each place."
 Q=np.array(Q,float);P=np.c_[Q[:,0],0*Q[:,0],Q[:,1]]
 with part(name):along('l',kind,chan(1,1,.1),P,(0,1,0),scale=lambda i,s:chan(Q[i,2],Q[i,3],t),tol=nn(.5,.8,.9,1.5),least=(nn(4,4,4,3),9 if lod<2 else 5))
def valve():
 with part('valve'):rev('v',CH,[(27.6,486.4),(27.6,493),(26,495),(17.4,497.4),(17.4,510)],24,(1,2,3,4),tol=nn(.6,.7,.8,2.4),start=radians(7.5));lid_('low',CH,27.6,486.4,24,(1,2,3,4),start=radians(7.5),dens=.8) if lod<3 else None;lid_('high',CH,17.4,510,24,(1,2,3,4),start=radians(7.5),dens=.3) if lod<3 else None
 with part('block'):plate('h',CH,rounded([(-18,508.8),(18,508.8),(18,543),(-18,543)],[4]*4,nn(3,1,1,1)),26,Fr((0,13,0),(1,0,0),(0,0,1)),nn(1.,.8,0,0),tol=.4)
 with part('disc'):F_=Fr((0,0,516),(1,0,0),(0,0,1));rev('d',CH,[(9.8,12.5),(9.8,19.4),(8.8,20.6)],16,S16,F_,tol=.7,start=pi/4);lid_('face',CH,8.8,20.6,16,S16,F_,start=pi/4,dens=1.8)
 with part('elbow'):tube('e',CH,8.4,bend([(-15,0,514),(-38,0,514),(-38,0,526)],10,5),(0,1,0),12,S12,tol=.7)
 pressed_lever('handle',CH,[(-22.5,543.5,26,7),(-20.5,548.8,29.6,14),(-15,551,29.8,19),(20,551.6,29.8,19),(42,553,28,15.5),(70,556,25,11.5),(104,560.4,22,9.),(126,563.6,18.6,6.5),(133,564.8,13,3.)],1.6)
 pressed_lever('lever','oxide',[(12,537.5,21,17),(34,533.4,21,17),(48,529.8,21,15.4),(58,526.6,20.6,14.),(67,523.4,20.2,14.6),(76,519.8,19.8,12.2),(85,515.8,19.4,12.8),(94,511.4,19,10.2),(104,505.6,18,9.6),(115,497.8,15,6.),(121,492.4,11,2.6)],2.)
 for s in(-1,1):
  for i,x in enumerate((-13,11)):rivet(f'rivet{i}{s}',Fr((x,s*nn(14.7,14.7,13.6),538),(1,0,0),(0,0,-s)),4.5,nn(2.4,2.4,1.4),CH)
 with part('pin',2):F_=Fr((31,0,541.5),(1,0,0),(0,0,1));rev('p','wire',[(2.1,-17),(2.1,19.5)],8,(1,2,2,2),F_);[lid_(f'e{i}','wire',2.1,z,8,(1,2,2,2),F_) for i,z in enumerate((-17,19.5))]
 t=np.linspace(0,2*pi,25)[::nn(1,2,3,4)];c=A(31,-18.6,527.4)
 with part('pin_ring',2,orient=True): # it hangs on the pin, and goes with it
  q=np.linspace(0,2*pi,(6,5,4,3)[lod]);P=np.array([[c+A((14.2+1.4*cos(b))*sin(a),1.4*sin(b)-1.2*cos(a)*0,(14.2+1.4*cos(b))*cos(a)) for a in t] for b in q]);sheet('r','wire',P,tol=.001,least=(len(q),len(t)),grain='u')
 # pull seal: a yellow strap round handle and lever, its flag in front
 L=[(48,-15.2,554.8),(48,15.2,554.8),(50,12,513.4),(50,-12,513.4)];P=np.array(L+L[:1]);Rm=lambda k:np.array([P[i%4]+k*A(0,np.sign(P[i%4][1])*.7,.7 if i%4<2 else -.7) for i in range(5)])
 with part('seal',2,orient=True):sheet('s','seal',np.array([Rm(k)+A(d,0,0) for k,d in((0,-1.4),(1,-1.4),(1,1.4),(0,1.4),(0,-1.4))]),tol=.001,least=(5,5),grain='u',dens=1.2)
 with part('flag',2):plate('f','seal',rr(9,15,1.4,nn(2,1,1,1)),1.,Fr((50.,-12.2,507.),(1,0,0),(0,0,1)),.2,dens=1.8)
HOSE=smooth([(-38,0,552),(-38,0,575),(-44,0,594),(-58,0,607),(-80,0,611.4),(-108,0,602),(-132,0,574),(-150,0,528),(-162,0,480),(-166.6,0,452),(-167.4,0,428)],6)
def hose():
 with part('hose'):HP=np.vstack([(-38,0,nn(552,552,552,530)),(-38,0,571.5),HOSE[8:-8],(-167.4,0,452),(-167.4,0,428)]);tube('h','hose',nn(9.5,9.7,9.9,10.8),HP if lod<3 else [(-38,0,530),(-38,0,584),(-70,0,614),(-118,0,594),(-162,0,482),(-167.4,0,428)],(0,1,0),12,(1,2,2,3),tol=nn(1.,1.,.9,.1))
 E_=Fr((-38,0,0),(1,0,0),(0,1,0));t=np.linspace(0,2*pi,7);R=[(8.2,521.),(12.9,521),(13.9,522.6),(13.9,535),(12.9,536.6),(9.6,536.6)];R=[R,[R[0],(13.9,521),(13.9,536.6),R[-1]],[R[0],(13.9,521),(13.9,536.6),R[-1]],[(13.9,521),(13.9,536.6)]][lod]
 with part('nut'):sheet('n',CH,np.array([E_(a*np.cos(t),a*np.sin(t),z) for a,z in R]),tol=.001,least=(len(R),7),grain='u',dens=1.3)
 with part('crimp_a'):rev('f','steel',[(10.,534.6),(11.9,536.8),(11.9,566),(11.2,567.6),(9.2,567.6)] if lod<3 else [(11.9,534.6),(11.9,567.6)],16,(1,2,2,4),E_,tol=.6);lid_('low','steel',10.,534.6,16,(1,2,2,4),E_,dens=.3) if lod<3 else None
 with part('crimp_b'):F_=Fr((-167.4,0,0),(1,0,0),(0,1,0));rev('f','steel',[(12.2,404),(12.2,445.6),(11.4,447),(9.2,447)] if lod<3 else [(12.2,404),(12.2,447)],16,(1,2,2,4),F_,tol=.6);lid_('low','steel',12.2,404,16,(1,2,2,4),F_,dens=.3) if lod<3 else None
def horn():
 "Grip, collar and flared horn in one moulding; the mouth is oval as on the original."
 k=lambda z:float(np.clip((305-z)/266,0,1));ov=lambda z:(1-.0*k(z),1.+.58*k(z)**.8,-168-1.*k(z)) # r is the half width in x
 O=[(14.6,411),(17.2,409),(17.2,321),(21,318),(21,310.5),(18.8,304),(21.6,250),(27,170),(38.2,37),(38.6,32),(37.4,28)];I_=[(34.6,28.6),(33.4,42),(23.6,170),(15,262)]
 with part('horn'):
  s=(1,2,4,4);lid_('top','horn',14.6,411,32,s,oval=ov,dens=.6);rev('o','horn',O,32,s,oval=ov,tol=nn(1.,.9,.9,2.2));rev('lip','horn',[O[-1],I_[0]],32,s,oval=ov) if lod<3 else None;rev('in','horn_in',I_ if lod<3 else [O[-1]]+I_[1:],32,s,oval=ov,tol=nn(1.2,1.2,1.2,4.));lid_('deep','horn_in',15,262,32,s,oval=ov)
TAG=[(42,468.4),(58,463),(80,447),(100,419),(110,389),(112.5,358)]
def tag():
 "Inspection card on a wire: lies over the shoulder at the right front, its foot on the band."
 az=radians(-38);d=A(cos(az),sin(az),0);s=A(-sin(az),cos(az),0);P=smooth([d*r+A(0,0,z) for r,z in TAG],3);P=P[thin(P[:,None],TOL[lod]*nn(1.6,1.2,1.,.8))]
 with part('tag'):along('card','tag',np.array([(-33.5,0),(33.5,0),(33.5,.6),(-33.5,.6),(-33.5,0)]),P,s,tol=.001,least=(len(P),5),dens=1.2)
 t=np.linspace(0,2*pi,17)[::nn(1,2,2,4)];q=np.linspace(0,2*pi,4)
 with part('tie',2):kt=nn(28.,29.6,29.6);P_=np.array([[A((kt+.8*cos(b))*cos(a),(kt+.8*cos(b))*sin(a),477+.8*sin(b)) for a in t] for b in q]);sheet('w','wire',P_,tol=.001,least=(4,len(t)),grain='u')
 with part('tie_link',2):tube('l','wire',.8,[d*nn(28.,29.4,29.4)+A(0,0,477),d*40+A(0,0,474.6),d*49+A(0,0,469.),d*50.2+A(0,0,464.6)],s,3,(1,1,1,1),tol=.6)
def model():bottle();valve();hose();horn();tag()
