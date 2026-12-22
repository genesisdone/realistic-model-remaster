"""Carbon dioxide extinguisher. Millimetres, foot at z 0, bottle on the z axis, label toward -y, levers to +x, horn at -x, as on the old model.
Valve, levers, ring pin, hose, clip and label follow the photographed Amerex 330; the stout bottle, broad collar and flat fanned horn are the old model's."""
exec(compile((K/'steel_file.py').read_text(encoding='utf8'),'steel_file.py','exec'))
M0='Body';PIECE=1200;CH='chrome';RB='hose';HN='horn';RC=110.
nn=lambda *v:v[min(lod,len(v)-1)]
def flat(name,kind,fr,L,z=0,dens=1.,holes=()):q=np.asarray(L,float);poly(name,kind,fr(q[:,0],q[:,1],z),q,[(fr(np.asarray(h)[:,0],np.asarray(h)[:,1],z),np.asarray(h)) for h in holes],mat=M0,dens=dens)
def tubesec(*a):q=ring(*a);return np.vstack([q[1:-1],q[1:2]])
def disc(r,n):t=np.linspace(0,2*pi,n+1)+pi/n;return np.stack([r*np.cos(t),r*np.sin(t)],1)
def bez(P,n):
 P=np.array(P,float);out=[]
 for i in range(len(P)-1):
  a,b,c,d=P[max(i-1,0)],P[i],P[i+1],P[min(i+2,len(P)-1)]
  for t in np.linspace(0,1,n+1)[:-1]:out.append(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3))
 return np.array(out+[P[-1]])
SHO=[(RC-(RC-34)*(1-cos(a)**.8),398+76*sin(a)**.9) for a in np.linspace(0,pi/2,10)] # broad shoulder
def bottle():
 sh=SHO if lod<1 else [SHO[i] for i in ((0,2,4,6,9) if lod<2 else (0,4,9))]
 foot=[(0,12),(58,10),(74,1.6),(79,0),(86,1.2),(100,9),(107.5,18),(RC,30)] if lod<1 else [(0,10),(74,0),(86,1),(104,12),(RC,30)] if lod<2 else [(0,0),(96,0),(RC,24)]
 with part('bottle'):turn('c','red',foot+sh,W,nn(48,24,14,8),tol=.4,start=pi/nn(48,24,14,8) if lod>1 else 0.)
 with part('collar'):turn('k',CH,[(39,470),(39,472.6),(40,473.6),(40,488),(38.6,490),(27,491.6),(24,492.6),(21.4,492.6)] if lod<1 else [(40,466),(40,489),(21,492.6)] if lod<2 else [(40,464),(40,490),(0,491)],W,nn(32,20,10,6),tol=.5)
 with part('band',2):turn('b','redband',[(RC-.2,373),(RC+1.5,373),(RC+1.5,397),(RC-.2,397)],W,nn(48,24,14),tol=.4,start=pi/14 if lod>1 else 0.)
 z=385.;C=A(-168,0,z);r=18.2;a=np.radians(np.linspace(-48,-312,nn(16,7)+1)) if lod<2 else None
 if lod<2:
  y0=r*sin(np.radians(48));x0=-168+r*cos(np.radians(48));P=[(-108.,-y0,z),(x0+3,-y0,z)]+[tuple(C+A(r*cos(t),r*sin(t),0)) for t in a]+[(x0+3,y0,z),(-108.,y0,z)]
  with part('clip',1,orient=False):along('c','redband',box(1.5,24),P,(0,1,0) if 0 else [np.cross((0,0,1),unit(np.array(P[min(i+1,len(P)-1)])-np.array(P[max(i-1,0)]))) for i in range(len(P))],caps=False,tol=.3,least=(5,5))
  if lod<1:bolt('clip_bolt',Fr((-133,-y0-.7,z),(1,0,0),(0,0,1)),11.1,4.2,True,'zinc',0);bolt('clip_nut',Fr((-133,y0+.7,z),(-1,0,0),(0,0,1)),11.1,5.2,False,'zinc',0)
def valve():
 H=Fr((0,0,0),(1,0,0),(0,0,1)) # c toward the viewer
 if lod<3:
  with part('valve',2):turn('v',CH,[(22,489),(22,500),(20.4,502),(16.6,503.4),(16.6,517)] if lod<1 else [(22,489),(22,501),(16.6,504),(16.6,517)] if lod<2 else [(20,488),(20,517)],W,nn(6 if 0 else 24,12,7),tol=.6)
 L=rounded([(-19,514),(20,514),(27,522),(27,545),(-15,547.5),(-21,540)],[3,3,3,2,3,3],nn(3,1,0)) if lod<2 else np.array([(-19,512 if lod<3 else 487),(24,512 if lod<3 else 487),(27,547),(-20,547),(-19,512 if lod<3 else 487)],float)
 with part('head',3):plate('h',CH,L,28,H.at(0,0,-14),1. if lod<2 else 0,tol=.5)
 if lod<2:
  with part('disc',1):turn('d',CH,[(9.8,13),(9.8,20.),(8.8,21.4),(6.,21.4),(5.4,20.6),(0,20.6)] if lod<1 else [(9.8,13),(9.8,21.4),(0,21.4)],Fr((3,0,509),(1,0,0),(0,0,1)),16 if lod<1 else 8,tol=.5,dens=1.6)
  P=arcs_([(-14,0,508),(-35,0,508),(-35,0,527)],10,nn(5,2))
  with part('elbow',1):along('e',CH,disc(8.4,nn(14,8)),P,(0,1,0),caps=False,tol=.4,least=(3,nn(12,7)))
 # handle above, lever below, both folded from sheet
 ch=lambda w,h,t:np.array([(-w/2,0),(w/2,0),(w/2,-h),(w/2-t,-h),(w/2-t,-t),(-w/2+t,-t),(-w/2+t,-h),(-w/2,-h),(-w/2,0)],float)
 top=[(-19,0,549.4),(27,0,547.6),(96,0,549.6),(124,0,552.6),(133,0,556.6)];low=[(16,0,520.),(44,0,519.),(92,0,512.5),(106,0,508.),(112,0,502.5)]
 w=lambda i,q:q*np.array([(1.42,1.,.92,.86,.7)[i],1.])
 for nme,P,h in(('handle',top,8.),('lever',low,6.5)):
  s=ch(20,h,1.7) if lod<2 else box(18,3.2,0,-1.6)
  if lod>2:P=[P[0],P[-1]]
  sc_=w if lod<3 else None
  with part(nme):along('l',CH,s,P,(0,-1,0),caps=True,scale=sc_,tol=.2,least=(len(P),len(s)))
 if lod<1:
  for s in(-1,1):rivet(f'pivot{s}',Fr((12,s*14.0,534),(1,0,0),(0,0,-s)),4.6,2.8,CH)
  t=np.linspace(0,2*pi,25);c=A(38,-21.,524)
  with part('pin_ring',0,orient=False):along('r','wire',disc(1.35,6),[c+A(14*cos(q+.5),1.2*sin(q),14*sin(q+.5)-10) for q in t],[A(0,1,0)]*25,caps=False,tol=.25,least=(18,7))
  with part('pin',0):turn('p','wire',[(0,-22.5),(1.6,-22.),(2,-21),(2,17),(1.,19),(0,19)],Fr((38,0,527.5),(1,0,0),(0,0,1)),8,tol=.5)
  q=[(44,-11.4,541),(44,-11.4,551.4),(44,11.4,551.4),(44,11.4,539.4),(46,2,515),(45,-14,512),(44,-17.,520),(44,-11.4,541)]
  with part('seal',0,orient=False):along('s','seal',box(.7,2.2),bez(q,2),(1,0,0),caps=False,tol=.3,least=(10,5))
  with part('flag',0):plate('f','sealflag',rr(9,15,1,2),1.,Fr((52.,-15.5,508),(1,-.25,0),(.1,0,1)),.2,dens=1.8)
def arcs_(P,r,m):
 a,c,b=(np.array(p,float) for p in P);u,v=unit(a-c),unit(b-c);o=c+(u+v)*r;return np.array([a]+[o-v*r*cos(t)-u*r*sin(t) for t in np.linspace(0,pi/2,m+1)]+[b])
def hose():
 P=[(-35,0,556) if lod<2 else (-17,0,532),(-36,0,584),(-52,0,605),(-82,0,611.4),(-112,0,600),(-136,0,570),(-152,0,522),(-162,0,472),(-167,0,436),(-168,0,410)];Q=bez(P,3) if lod<1 else bez(P,1) if lod<2 else np.array([P[i] for i in ((0,1,3,5,7,9) if lod<3 else (0,3,6,9))],float)
 with part('hose',orient=True):along('h',RB,disc(9.5,nn(12,8,5,4)),Q,(0,1,0),caps=lod>1,tol=.45,least=(5 if lod<2 else len(Q),nn(11,7,5,4)))
 if lod<2:
  E_=Fr((-35,0,0),(1,0,0),(0,1,0))
  if lod<1:
   t=np.linspace(0,2*pi,7);o=np.stack([13.9*np.cos(t),13.9*np.sin(t)],1)
   with part('nut',0):loops('n',CH,[(o*.62,522.),(o*.93,522.),(o,523.6),(o,536.4),(o*.93,538.),(o*.62,538.)],E_,tol=.1,corners=True,dens=1.4)
  with part('crimp_a',1):turn('f','steel',[(8.6,535),(10.8,537.5),(11.8,539),(11.8,566),(10.8,567.6),(9.3,567.6)] if lod<1 else [(12.6,522),(12,566),(9,567.6)],E_,nn(18,8),tol=.5)
  with part('crimp_b',1):turn('f','steel',[(9.3,446),(11.8,446.6),(12.2,448),(12.2,413.),(12.2,409)][::-1] if lod<1 else [(12.2,409),(12.2,447),(9,447)],Fr((-167.4,0,0),(1,0,0),(0,1,0)),nn(18,8),tol=.5)
def horn():
 n=nn(36,16,8,6);t=np.linspace(0,2*pi,n+1)+(pi/n if lod>1 else 0);S=lambda z,a,b,x=-168.:np.stack([x+a*np.cos(t),b*np.sin(t),0*t+z],1)
 if lod<1:R=[S(413,11.5,11.5),S(414,15,15),S(412.6,16.8,16.8),S(410,17.2,17.2),S(320,17.2,17.2),S(318.6,20.4,20.4),S(317,21,21),S(311,21,21),S(309.6,20,20.4),S(303,18.6,19.6),S(270,21,25.4),S(150,29,42.,-168.6),S(39,36.2,57.8,-169),S(37,38.,59.8,-169),S(32,38.4,60.2,-169),S(29,37.6,59.4,-169),S(28,35.8,57.6,-169),S(29.4,34,55.8,-169),S(100,29.6,46,-168.8)]
 elif lod<2:R=[S(414,9,9),S(413,17.2,17.2),S(320,17.2,17.2),S(316,21,21),S(309,20,20.4),S(270,21,25.4),S(39,36.2,57.8,-169),S(35,38.2,60,-169),S(28,37,58.6,-169),S(30,34,55.8,-169),S(100,29.6,46,-168.8)]
 elif lod<3:R=[S(413,17.2,17.2),S(300,18.6,19.6),S(28,38,60,-169)]
 else:R=[S(413,17,17),S(28,38,60,-169)]
 with part('horn',orient=lod>1):
  P=np.array(R)[:,::-1];sheet('h',HN,P,tol=.4,least=(3 if lod>1 else 6,n+1 if lod>1 else 7),even=True)
  if lod<2:q=P[-1];q=q[thin(P.transpose(1,0,2),TOL[lod]*.4)][:-1];poly('deep','horn_in',q[::-1],q[::-1][:,:2]);
  else:
   for q,s in((R[0],1),(R[-1],-1)):q=q[:-1][::s];poly('e'+str(s),HN,q,q[:,:2]*[1,1])
def tag():
 "Inspection card on a wire: lies over the shoulder at the right front."
 if lod>1:return
 az=np.radians(-38);d=A(cos(az),sin(az),0);s=A(-sin(az),cos(az),0);prof=[(44,484),(62,478.5),(86,463),(103,437),(111.8,404),(113.,383)]
 P=[d*r+A(0,0,z+1.2) for r,z in prof]
 with part('tag',1,orient=False):along('card_top','tag',box(67,.6),P,s,caps=False,tol=.2,least=(len(P),5),dens=1.1)
 if lod<1:
  t=np.linspace(0,2*pi,19);L=[A(25.4*cos(q),25.4*sin(q),495.5) for q in t]
  with part('tie',0,orient=False):along('w','wire',disc(.8,5),L,(0,0,1),caps=False,tol=.3,least=(12,6))
  with part('tie_link',0,orient=False):along('w','wire',disc(.8,5),bez([d*25+A(0,0,495.5),d*36+A(0,0,495),d*50+A(0,0,485.6),d*53+A(0,0,480)],2),s,caps=True,tol=.3,least=(5,6))
def label():
 "Instruction label, laid on the straight wall as on the original: 173 x 176 mm."
 if lod>1:return
 t=np.radians(np.linspace(-135,-45,nn(13,7)))
 with part('label',1,orient=False):sheet('l_top','label',np.array([np.stack([(RC+.14)*np.cos(t),(RC+.14)*np.sin(t),0*t+z],1)[::-1] for z in(313.,137.)]),dens=1.7,tol=.1,least=(2,nn(13,7)),even=True)
def model():label();bottle();valve();hose();horn();tag()
