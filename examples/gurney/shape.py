"""Powered ward gurney. Millimetres, origin on the floor under the middle of the old model, x across, pull handle at +y, z up.
Legs, rails, pods, handle, pad waves and caster places follow the old model; parts and tube sizes follow the Stryker Power-PRO 6500 of 2006."""
exec(compile((K/'steel_file.py').read_text(encoding='utf8'),'steel_file.py','exec'))
PIECE=1300. # longest strip of texture, mm
P_='Pad';F_='Frame';B_='Black';E='enamel';BE='blackenamel'
@contextmanager
def onto(m):
 global M0
 a,M0=M0,m;yield;M0=a
def _on(f):
 "Builders use the sheet that is current when they are called."
 import inspect
 i=list(inspect.signature(f).parameters).index('mat')
 def g(*a,**k):
  if len(a)<=i:k.setdefault('mat',M0)
  return f(*a,**k)
 return g
along,plate,poly=_on(along),_on(plate),_on(poly)
box_=box
def soft(P,rad,n=8,run=230):
 "Line with real bends: arcs of the given radius at the inner corners."
 P=[np.array(p,float) for p in P];o=[P[0]];rad=[rad]*(len(P)-2) if np.isscalar(rad) else rad
 for a,b,c,r in zip(P[:-2],P[1:-1],P[2:],rad):
  u,v=unit(a-b),unit(c-b);h=np.arccos(np.clip(u@v,-1,1))/2;d=r/np.tan(h);m=b+unit(u+v)*r/sin(h);s,e=b+u*d-m,b+v*d-m;w=np.arccos(np.clip(s@e/(r*r),-1,1));k=max(2,int(n*w/1.4))
  o+=[m+(s*sin((1-t)*w)+e*sin(t*w))/sin(w) for t in np.linspace(0,1,k+1)]
 o=np.array(o+[P[-1]]);q=[o[0]]
 for a,b in zip(o,o[1:]):m=max(1,int(np.linalg.norm(b-a)/run));q+=[a+(b-a)*t for t in np.linspace(0,1,m+1)[1:]]
 return np.array(q)
def tube(name,P,rad=40,r=16.,kind=E,right=(1,0,0),caps=False,n=(4,3,2,1),upto=3,dens=1.,tol=.8):
 with part(name,upto):along('t',kind,ring(2*r,2*r,r-.01,n[lod]),soft(P,rad),right,caps=caps,tol=tol,least=(2,5),dens=dens)
def Z(o,d):
 "Frame at o whose third direction is d."
 d=unit(np.array(d,float));x=unit(np.cross((0,0,1.) if abs(d[2])<.9 else (0,1.,0),d));return Fr(o,x,np.cross(d,x))
def carry(P):
 "First direction for every point of a free line, turned as little as possible from point to point."
 P=np.asarray(P,float);d=unit(P[1]-P[0]);x=unit(np.cross(d,(0,0,1.) if abs(d[2])<.9 else (1.,0,0)));o=[]
 for i in range(len(P)):t=unit(P[min(i+1,len(P)-1)]-P[max(i-1,0)]);x=unit(x-t*(x@t));o.append(x)
 return o
def bead(name,fr,r0,r1=2.6):
 t=np.linspace(0,2*pi,17);P=fr(r0*np.cos(t),r0*np.sin(t),0)
 with part(name,0):along('b',E,ring(2*r1,2*r1,r1-.01,1),P,[unit(p-fr.o) for p in P],caps=False,tol=.8,least=(16,5),dens=.8)
def sock(name,fr,r,h,kind='blackzinc',upto=0):
 "Button head screw with a hexagon socket."
 with part(name,upto):
  t=np.linspace(0,2*pi,13);H=r*.42;a=t[::2];q=[(r,-.3),(r*.97,h*.45),(r*.82,h*.82),(r*.6,h)];S=np.array([fr(b*np.cos(t),b*np.sin(t),z) for b,z in q]);sheet('head',kind,S,M0,.3,'u',1.,(4,13),even=True)
  o=np.stack([r*.6*np.cos(t[:-1]),r*.6*np.sin(t[:-1])],1);x=np.stack([H*np.cos(a),H*np.sin(a)],1);poly('top',kind,fr(o[:,0],o[:,1],h),o,[(fr(x[:-1,0],x[:-1,1],h),x[:-1])]);d=h*.65;sheet('pit','dark',np.array([fr(x[:,0],x[:,1],h),fr(x[:,0],x[:,1],h-d)]),M0,.01);poly('end','dark',fr(x[:-1,0],x[:-1,1],h-d),x[:-1])
RX,RZ=340.,941.;YB,YF,ZB=-414.,462.,186.;TA,TB,ZT=352.,-290.,885.;OUTR,INN=226.,172.
sd=lambda s:'r' if s>0 else 'l'
def rails():
 for s in(-1,1):
  n=sd(s);p=np.linspace(-985,985,10)
  with part(f'rail_{n}'):along('r',E,rr(46,58,10,(4,3,2,1)[lod]),[(s*RX,y,RZ) for y in p],(1,0,0),caps=lod>1,tol=.8,least=(2,5))
  with onto(B_):
   with part(f'slot_{n}',2):along('s','plastic',rr(3.2,15,1.4,1) if lod<2 else box_(3.4,15),[(s*(RX+23.6),-968,926),(s*(RX+23.6),968,926)],(1,0,0),tol=.6 if lod<2 else .1,dens=.8) # black rubbing strip along the lower half
   with part(f'cap_{n}',3):along('c','plastic',rr(50,62,12,(4,3,2,1)[lod]),[(s*RX,-956,RZ),(s*RX,-994,RZ),(s*RX,-999,RZ)],(1,0,0),scale=lambda i,q:np.array(q)*(1,1,.88)[i],tol=.6)
   with part(f'socket_{n}',3):along('c','plastic',rr(52,66,13,(4,3,2,1)[lod]),[(s*RX,962,RZ),(s*RX,968,RZ),(s*RX,1036,RZ),(s*RX,1042,RZ)],(1,0,0),scale=lambda i,q:np.array(q)*(.95,1,1,.92)[i],tol=.6)
   for i,(y,z) in enumerate(((978,955),(978,927),(1022,955),(1022,927))):sock(f'socket_screw_{n}{i}',Fr((s*(RX+25.8),y,z),(0,s,0),(0,0,1)),6.4,4.2)
   for i,y in enumerate((-968,-986)):sock(f'cap_screw_{n}{i}',Fr((s*RX,y,RZ+30.8),(1,0,0),(0,1,0)),4.6,2.8)
  # cast saddles hold the rails to the cross tubes
  for i,y in enumerate((TA,TB)):
   L=rounded([(-104,926),(104,926),(104,892),(58,850),(-58,850),(-104,892)],[5,5,14,20,20,14],4);f=Fr((s*256,y,0),(0,s,0),(0,0,1))
   with part(f'saddle_{n}{i}'):plate('s',E,L*[s,1] if s>0 else L*[s,1],61,f,3,tol=1.)
   with onto(B_):
    with part(f'rest_{n}{i}',1):plate('r','rubber',rr(40,60,5,2),3.6,Fr((s*285,y,925.2),(1,0,0),(0,1,0)),.8,tol=1.)
    for j in(-1,1):sock(f'saddle_screw_{n}{i}{j}',Z((s*287,y+j*81.,871.),(0,j*42,-46)),7,4.4)
 for i,y in enumerate((TA,TB)):tube(f'cross_top{i}',[(-290,y,ZT),(290,y,ZT)],0,21.5,right=(0,1,0))
def litter():
 L=[(284,0,944),(284,972,944),(-284,972,944),(-284,-992,944),(284,-992,944),(284,0,944)];P=soft(L,120)
 with part('litter_frame'):along('f',E,ring(32,32,15.99,(4,3,2,1)[lod]),P,(0,0,1),caps=False,tol=.8,least=(6,5))
 with onto(B_):
  for k,(a,b) in enumerate(((-988,-190),(-181,461),(470,968))):
   c=106;q=[(-277,a),(277,a),(277,b),(-277,b)] if k==1 else [(-277+c,a),(277-c,a),(277,a+c),(277,b),(-277,b),(-277,a+c)] if k==0 else [(-277,a),(277,a),(277,b-c),(277-c,b),(-277+c,b),(-277,b-c)]
   H=[circle(19,x,y,12) for x in(-168,-56,56,168) for y in np.arange(np.ceil((a+70)/112)*112,b-50,112) if not(abs(x)>100 and (y<-890 or y>880))]
   with part(f'litter_plate{k}'):plate('p','litter',np.array(q+q[:1],float),2.,Fr((0,0,927.8),(1,0,0),(0,1,0)),.4,H if lod<1 else (),tol=.5)
   for i,y in enumerate(np.linspace(a+(130 if k==0 else 40),b-(130 if k==2 else 40),max(3,int((b-a)/110)))):
    for s in(-1,1):rivet(f'plate_rivet{k}{sd(s)}{i}',Fr((s*262,y,928),(1,0,0),(0,-1,0)),4.6,1.8,'alu')
  with part('serial',1,face=(0,-sin(1.15),-cos(1.15))):t=np.linspace(-.72,.72,7);sheet('s_top','serial',np.array([[(x,TB+21.9*sin(a-SA_),ZT-21.9*cos(a-SA_)) for x in(-38,38)] for a in t]),B_,.3,'u',2.2,(5,2),even=True)
SA_=1.15
def leg(n,x,a,b,lab):
 a,b=A(x,a,ZB),A(x,b,ZT);d=unit(b-a);T=np.linalg.norm(b-a);s=1 if x>0 else -1;at=lambda q:a+d*q;f=Z(a,d)
 with onto(B_):
  with part(f'inner_{n}'):along('i','tube',ring(42,42,20.99,(4,3,2,1)[lod]),[at(28),at(130),at(236 if lod<2 else 215)],(1,0,0),caps=lod>2,tol=.8,least=(2,5))
  with part(f'collar_{n}',2):turn('c','plastic',[(20.8,190),(31,190),(33,192),(33,213),(31,217),(31,226),(29,229),(25.8,229)],f,32,tol=2.)
  with part(f'chafe_{n}',1):turn('t','tape',[(21.2,62),(21.7,62.2),(21.7,95.8),(21.2,96)],f,32,tol=1.)
  sock(f'collar_screw_{n}',Fr(at(203)+A(s*32.6,0,0),(0,s,0),(0,0,1)),4.6,2.8)
 with part(f'sleeve_{n}'):along('s',E,ring(52,52,25.99,(5,4,2,1)[lod]),[at(q) for q in np.linspace(212,T-28,6)],(1,0,0),caps=lod>2,tol=.8,least=(2,5))
 for k,(o,q) in enumerate(((a,1),(b,-1))):
  g=Fr(o,(0,1,0),(0,0,1))
  with part(f'eye_{n}{k}',2):turn('e',E,[(21.6,-25),(31,-25),(32.6,-23.4),(32.6,23.4),(31,25),(21.6,25)] if lod<2 else [(21.6,-25),(32.6,-25),(32.6,25),(21.6,25)],g,32,tol=2.)
  with part(f'neck_{n}{k}',2):along('n',E,ring(1,1,.499,(4,3,2,1)[lod]),[o+q*d*w for w in(26,36,46 if k else 40)],(1,0,0),caps=not k,scale=lambda i,c:np.array(c)*((46,46,51.6) if k else (46,46,42.6))[i],tol=.8)
  if k:bead(f'neck_weld_{n}',Z(o+q*d*29,d),26)
  with onto(B_):sock(f'eye_screw_{n}{k}',Z(o+A(0,0,0)-q*d*32.2,-q*d),5.4,3.2)
def legs():
 for s in(-1,1):
  n=sd(s);leg('a'+n,s*OUTR,YB,TA,1);leg('b'+n,s*INN,YF,TB,0)
  # cast web over the crossing
  d=unit(A(TA-YB,ZT-ZB));c=A(28.,589.4);u=A(d[0],d[1]);v=A(-d[1],d[0]);q=[(-118,-20),(-60,-26),(-28,-62),(26,-66),(58,-28),(118,-20),(118,20),(58,28),(26,40),(-28,40),(-60,26),(-118,20)];L=rounded([c+u*i+v*j for i,j in q],[12,30,18,18,30,12,12,30,18,18,30,12],3)*[s,1]
  f=Fr((s*250.4,0,0),(0,s,0),(0,0,1))
  with part(f'web_{n}',2):plate('w',E,L,7.4,f,1.6,tol=1.)
  for i,(p,af) in enumerate(((c,19),(c+u*4-v*46,13))):
   with onto(B_):bolt(f'web_bolt_{n}{i}',f.at(p[0]*s,p[1],7.2),af,af*.44,upto=1)
 with onto(B_):
  with part('pivot_shaft',2):turn('s','tube',[(0,-250),(12.5,-250),(12.5,250),(0,250)],Fr((0,28,589.4),(0,1,0),(0,0,1)),20,tol=1.)
def pump():
 M=A(0,14,655)
 with onto(B_):
  g=lambda x:Fr((x,*M[1:]),(0,1,0),(0,0,1)) # third direction +x
  prof=[(0,-128),(30,-128),(34,-126),(37,-121),(37,-112),(42,-110),(42,-64),(40.4,-63),(40.4,-61),(42,-60),(42,86),(40.4,87),(40.4,89),(42,90),(42,112),(38,117),(16,119),(15,126),(0,127)] if lod<2 else [(0,-126),(42,-118),(42,112),(0,124)]
  with part('motor'):turn('m',BE,prof,g(0),32,tol=1.)
  for i in range(7):
   with part(f'rib{i}',1):turn('r','alu',[(41.6,-50+i*9),(48,-50+i*9),(48,-46.6+i*9),(41.6,-46.6+i*9)],g(0),32,tol=1.)
  with part('valve',2):plate('v','alu',rounded([(-32,-38),(32,-38),(32,38),(-32,38)],[3]*4,2),58,Fr((40,96,628),(-1,0,0),(0,0,1)).at(0,0,-46),1.4,tol=.8)
  for i,(x,z) in enumerate(((22,650),(58,606))):bolt(f'valve_plug{i}',Fr((x+0,107.8,z),(-1,0,0),(0,0,1)),19,7,upto=1)
 for s in(-1,1):
  n=sd(s);L=rounded([(-62,556),(70,556),(92,600),(92,690),(40,716),(-34,716),(-72,676)],[22,22,18,18,16,16,24],3);H=[rounded([(-36,574),(6,574),(-36,612)],[6,6,6],2),rounded([(52,574),(74,606),(52,614)],[5,5,5],2)]
  with onto(B_):
   with part(f'pump_plate_{n}'):plate('p',BE,L*[s,1],4,Fr((s*64,0,0),(0,s,0),(0,0,1)),.6,[h*[s,1] for h in H] if lod<1 else (),tol=1.)
   for i,(y,z) in enumerate(((-46,628),(74,632),(0,706))):sock(f'pump_screw_{n}{i}',Fr((s*68,y,z),(0,s,0),(0,0,1)),6,3.6)
   # flat stays up to the cross tube
   with part(f'stay_{n}',2):along('s',BE,box_(5,30),[(s*71,-30,700),(s*71,-170,790),(s*71,TB+4,ZT-14),(s*71,TB-6,ZT-8)],(1,0,0),tol=.6)
   with part(f'stay_clip_{n}',1):turn('c',BE,[(21.6,-16),(25,-16),(25,16),(21.6,16)],Fr((s*71,TB,ZT),(0,1,0),(0,0,1)),24,tol=1.)
 a=A(0,46.,632.);b=A(0,YF,ZB);d=unit(b-a);T=np.linalg.norm(b-a);f=Z(a,d)
 with onto(B_):
  with part('strut_pin',1):turn('p','tube',[(0,-70),(8,-70),(8,70),(0,70)],Fr(a,(0,1,0),(0,0,1)),14,tol=1.)
  with part('cylinder'):turn('c',BE,[(0,-14),(18,-14),(22.5,-10),(22.5,18),(24.6,19.4),(24.6,27),(22.5,28.4),(22.5,398),(25.6,400),(25.6,424),(23,428),(12,430),(11,432),(0,432)] if lod<2 else [(0,-14),(22.5,-12),(22.5,424),(0,430)],f,28,tol=1.)
  with part('rod',2):turn('r','chrome',[(10,428),(10,T-44)],f,20,tol=1.)
  with part('rod_nut',1):t=np.linspace(0,2*pi,7);along('n','zinc',np.stack([18.4*np.cos(t),18.4*np.sin(t)],1),[a+d*(T-62),a+d*(T-46)],(1,0,0),tol=.01)
  with part('rod_end',3):along('e',BE,rr(38,44,8,2),[a+d*(T-46),a+d*(T-20)],(1,0,0),tol=.8)
  with part('strut_foot',3):plate('f',BE,rounded([(YF-34,ZB-34),(YF+34,ZB-34),(YF+34,ZB+34),(YF-34,ZB+34)],[16]*4,4),116,Fr((-58,0,0),(0,1,0),(0,0,1)),2,tol=1.)
  for i,x in enumerate((-46,46)):sock(f'foot_screw{i}',Fr((x,YF+33.8,ZB),(-1,0,0),(0,0,1)),7,4.4)
  for i,(p,q,k) in enumerate(((A(18,107.6,612),24.,1),(A(58,107.6,642),404.,-1))):
   e=a+d*q+A(k*24.,0,0)
   m=[p+A(0,-2,0),p+A(0,24,0),p+A(4,52,-22),p+A(26,58,-62),p+A(46,24,-74),e+A(40,8,-22),e+A(20,1,-3),e] if i==0 else [p+A(0,-2,0),p+A(0,24,0),p+A(-14,58,-16),p+A(-58,72,-62),a+d*150+A(-46,34,10),a+d*270+A(-52,26,8),a+d*360+A(-50,16,6),e+A(-24,2,3),e]
   V_=[2*m[0]-m[1]]+m+[2*m[-1]-m[-2]];q=[]
   for u in range(1,len(V_)-2):
    w,x,y,z=V_[u-1:u+3];q+=[.5*(2*x+(y-w)*t+(2*w-5*x+4*y-z)*t*t+(3*x-w-3*y+z)*t**3) for t in np.arange(4)/4]
   q=np.array(q+[m[-1]])
   with part(f'hose{i}',2):along('t','hose',ring(11.2,11.2,5.59,(2,2,1,1)[lod]),q,carry(q),caps=False,tol=.8,least=(6,5))
   for j,(w,z) in enumerate(((p,(0,1,0)),(e,(k,0,0)))):
    with part(f'ferrule{i}{j}',1):turn('f','zinc',[(0,-2),(9,-2),(9,5),(7.6,7),(7.6,24),(6,25),(0,25)],Z(w,z),14,tol=1.)
 c=[(70,40,700),(112,150,770),(148,290,846),(150,400,850),(150,520,884),(130,800,907),(100,1010,905),(70,1120,908),(60,1160,908)]
 with onto(B_):
  with part('cable',2):along('c','hose',rr(14,7,3,(2,1,1,1)[lod]),soft(c,[90,90,60,60,200,200,60]),(1,0,0),tol=1.,least=(4,5),caps=False)
  for i,(y,x,z) in enumerate(((345,149.6,848.5),(700,137,898.6))):
   with part(f'tie{i}',0):along('t','plastic',rr(17,10,3,2),[(x,y-3,z-(.2 if i==0 else .8)),(x,y+3,z+(.2 if i==0 else .5))],(1,0,0),tol=.5)
def pods():
 for s in(-1,1):
  n=sd(s);L=rounded([(-75,911),(690,911),(640,845),(-25,845)],[5,5,16,16],4);f=Fr((s*298,0,0),(0,s,0),(0,0,1))
  with onto(B_):
   with part(f'pod_{n}'):plate('p','plastic',L*[s,1],49,f,3.,tol=1.)
   with part(f'pod_rim_{n}',1):q=rounded([(80,890),(560,890),(540,862),(100,862)],[8]*4,3);plate('r','plastic',q*[s,1],1.4,f.at(0,0,48.8),.6,tol=.8)
   with part(f'pod_label_{n}',2):plate('l','podlabel',rr(330,21,8,3),.3,f.at(s*320,876.5,50.2 if lod<2 else 49.),0,tol=.6,dens=1.8)
   for i,y in enumerate((-38,-8,620,652)):sock(f'pod_screw_{n}{i}',f.at(s*y,895,48.8),5.2,3.3)
def siderails():
 for s in(-1,1):
  n=sd(s);x=s*330;f=lambda y,z:Fr((x,y,z),(1,0,0),(0,1,0))
  for i,y in enumerate((-260,380)):
   with part(f'bracket_{n}{i}',2):plate('b',E,rr(40,52,6,2),5,f(y,969.4),1,tol=.8)
   for j in(-1,1):
    with part(f'cheek_{n}{i}{j}',2):plate('c',E,rounded([(-18,970),(18,970),(14,1000),(-14,1000)],[1,1,12,12],3)+[y,0],4,Fr((x+j*9.4-2,0,0),(0,1,0),(0,0,1)),.6,tol=.8)
   with part(f'leg_{n}{i}'):along('l',E,rr(14,28,4,(2,1,1,1)[lod]),[(x,y,976),(x,y,1078)],(1,0,0),tol=.6)
   with onto(B_):
    bolt(f'leg_nut_{n}{i}',Fr((x+s*11.2,y,987),(0,s,0),(0,0,1)),13,6.5,upto=1)
    with part(f'leg_socket_{n}{i}',2):turn('s','plastic',[(13,1066),(17.6,1066),(18.4,1067.4),(18.4,1092),(16.4,1095),(12.4,1095)],Fr((x,y,0),(1,0,0),(0,1,0)),24,tol=1.)
  with onto(B_):
   tube(f'hoop_{n}',[(x,-260,1072),(x,-260,1146),(x,380,1146),(x,380,1072)],42,12.6,BE,right=(1,0,0))
   g=np.linspace(-196,316,6)
   with part(f'hoop_grip_{n}',2):along('g','foam',ring(35,35,17.49,(4,3,2,1)[lod]),[(x,-200,1146),*[(x,y,1146) for y in g],(x,320,1146)],(1,0,0),scale=lambda i,q:np.array(q)*(.9 if i in(0,7) else 1.),tol=.8,caps=lod<2)
   with part(f'latch_{n}',1):along('l','red',rr(9,17,3,2),[(x+s*3,374,1036),(x+s*13,370,1037),(x+s*18,360,1043),(x+s*20,332,1068),(x+s*20,322,1078)],(s*.3,.9,.4),scale=lambda i,q:np.array(q)*(1,1,1,1,.7)[i],tol=.6,least=(4,5),dens=1.4)
   # second pair, swung down on the rail
   tube(f'low_bar_{n}',[(x,-861,1002),(x,-420,1002)],0,12.6,BE,caps=True)
   for i,y in enumerate((-791,-467)):
    with part(f'block_{n}{i}',3):plate('b','plastic',rounded([(-26,968.8),(26,968.8),(26,1012),(17,1030),(-17,1030),(-26,1012)],[2,2,8,10,10,8],2)+[y,0],40,Fr((x-20,0,0),(0,1,0),(0,0,1)),1.4,tol=.9)
    sock(f'block_screw_{n}{i}',Fr((x+s*19.8,y,984),(0,s,0),(0,0,1)),5.4,3.4)
   for i,y in enumerate((-861,-420)):
    with part(f'bar_end_{n}{i}',1):turn('e','plastic',[(12,-14),(15.6,-14),(16,-13),(16,1),(14,3.6),(0,4.2)],Z((x,y,1002),(0,-1 if i==0 else 1,0)),20,tol=1.)
def handle():
 U=[(RX-3,1000,957),(RX-3,1200,957),(-RX+3,1200,957),(-RX+3,1000,957)];Lw=[(RX-3,1000,926),(RX-3,1066,926),(RX-6,1130,856),(RX-10,1190,856),(-RX+10,1190,856),(-RX+6,1130,856),(-RX+3,1066,926),(-RX+3,1000,926)]
 with onto(B_):
  tube('loop_up',U,58,14.4,BE,right=(0,0,1));tube('loop_low',Lw,[30,30,46,46,30,30],14.4,BE,right=(0,0,1))
  P=soft(U,58)
  for s in(-1,1):
   n=sd(s);q=soft([(s*(RX-3),1112,957),(s*(RX-3),1200,957),(s*112,1200,957)],58,10)
   with part(f'grip_{n}',3):along('g','foam',ring(43,43,21.49,(4,3,2,1)[lod]),q,(0,0,1),tol=.8,caps=True,least=(5,5))
   # uprights of the control box, clamped over both loops
   c=lambda y,z:(s*62,y,z);sec=rr(22,20,5,2)
   with part(f'upright_{n}',2):along('u','plastic',sec,[(s*84,1222,972),(s*82,1226,950),(s*70,1222,905),(s*76,1216,862),(s*80,1212,840)],(1,0,0),tol=.7,least=(4,5))
   for i,(xx,yy,zz) in enumerate(((82.5,1235.8,953),(78.4,1225.8,858))):sock(f'box_screw_{n}{i}',Fr((s*xx,yy,zz),(-1,0,0),(0,0,1)),5.2,5.)
  # switch heads
  for i,(o,d) in enumerate(((A(RX-3,1078,957),(0,1,0)),(A(RX-6,1131,857),(.0,1,0)))):
   if i:o=A(210,1190,856)
   up=A(0,0,1);t=A(0,1,0) if not i else A(1,0,0);f=Fr(o,t,up) # third direction across the tube
   L=rounded([(-27,-19),(27,-19),(27,14),(20,30),(-14,44),(-27,40)],[8,8,4,3,5,6],3)
   with part(f'switch{i}',2):plate('s','plastic',L,44,f.at(0,0,-22),2.4,tol=.8)
   with part(f'rocker{i}',1):plate('r','rocker',rr(31,15,5,3),4.6,Fr(f(8,33.6,0),f.z,unit(f.x*.925-f.y*.38)),1.4,tol=.8,dens=2.)
   sock(f'switch_screw{i}',Fr(f(8,-18.8,0),f.x,-f.z),4.6,2.8)
  with part('battery',2):plate('b','plastic',rounded([(-66,858),(66,858),(66,972),(-66,972)],[8]*4,3),40,Fr((0,1152.4,0),(1,0,0),(0,0,1)),2.4,tol=.9)
  with part('battery_latch',1):plate('l','red',rr(30,14,4,2),4,Fr((0,1112.6,958),(1,0,0),(0,0,1)),1,tol=.7,dens=1.6)
  with part('window',2):plate('w','window',rr(62,20,5,3),.8,Fr((0,1230.6 if lod<1 else 1232.3,926),(-1,0,0),(0,0,1)),.2,tol=.6,dens=2.6)
  with part('release',1):along('r','red',rr(54,9,4,3),[(0,1172,992),(0,1176,1001),(0,1186,1006),(0,1206,1006),(0,1214,1000)],(1,0,0),tol=.6,least=(4,5),dens=1.4)
  with part('grommet',0):turn('g','rubber',[(7,-2),(11,-2),(11,2),(9,4),(7,4)],Z((60,1152,908),(0,-1,0)),16,tol=1.)
 L=rounded([(-85,842),(85,842),(76,992),(-76,992)],[12,12,18,18],4)
 with part('control_box'):plate('b',E,L,82,Fr((0,1150.4,0),(-1,0,0),(0,0,1)),3.,(),tol=.9)
 with part('window_frame',1):sheet('f','plastic',np.array([[(x,1232.2+b,926+z) for x,z in rr(w,h,r_,3)] for w,h,r_,b in((80,36,9,-.4),(78,34,8,2.4),(66,24,6,2.4),(62,20,5,-1.4))]),B_,.4,'u',1.6,(4,9),even=True)
def base():
 for i,y in enumerate((YB,YF)):tube(f'base_tube{i}',[(-306,y,ZB),(306,y,ZB)],0,21.5,right=(0,1,0))
 for s in(-1,1):
  n=sd(s);tube(f'side_{n}',[(s*268,YB+16,ZB-2),(s*268,-322,ZB-2),(s*232,-250,126),(s*232,320,126),(s*268,392,ZB-2),(s*268,YF-16,ZB-2)],[45,55,55,45],16)
  for i,y in enumerate((YB,YF)):
   with part(f'tee_{n}{i}',2):turn('t',E,[(21.6,-22),(25.6,-22),(27,-20.6),(27,20.6),(25.6,22),(21.6,22)] if lod<2 else [(21.6,-22),(26.6,-22),(26.6,22),(21.6,22)],Fr((s*268,y,ZB),(0,1,0),(0,0,1)),28,tol=2.)
   bead(f'tee_weld_{n}{i}',Z((s*268,y+(26 if i==0 else -26),ZB-1),(0,1,0)),16.4)
   with part(f'corner_{n}{i}',3):along('c',E,rr(1,1,.42,(4,3,2,1)[lod]),[(s*291,y,ZB),(s*300,y,ZB),(s*322,y,ZB+1.4),(s*336,y,ZB+2)],(0,1,0),scale=lambda j,q:np.array(q)*[(49,49),(52,50),(56,38),(50,34)][j],tol=.8,caps=lod<2)
   with part(f'boss_{n}{i}',3):turn('b',E,[(0,170.4),(29,170.4),(30.6,172),(30.6,202),(29,204),(0,204)] if lod<2 else [(0,170.4),(30.6,170.4),(30.6,206),(0,206)],Fr((s*340,y,0),(1,0,0),(0,1,0)),28,tol=2.)
   with onto(B_):
    with part(f'boss_cap_{n}{i}',2):turn('c','plastic',[(28.6,203.6),(28.6,207),(26,212),(19,215.6),(8,217),(0,217)],Fr((s*340,y,0),(1,0,0),(0,1,0)),24,tol=1.)
    sock(f'corner_screw_{n}{i}',Fr((s*306,y,ZB+24.6),(1,0,0),(0,1,0)),6.4,4.)
  with onto(B_):
   for i,y in enumerate((-120,196)):
    with part(f'gripband_{n}{i}',1):turn('t','griptape',[(16.1,-40),(16.6,-39.6),(16.6,39.6),(16.1,40)],Z((s*232,y,126),(0,1,0)),24,tol=1.)
 with onto(B_):
  with part('post',2):turn('p','zinc',[(0,14),(9,14),(9,50),(13,51),(13,60),(11.6,62),(0,62.6)],Fr((232,276,126),(1,0,0),(0,1,0)),18,tol=1.)
 with part('post_clip',1):turn('c',E,[(16,-14),(19,-14),(19,14),(16,14)],Z((232,276,126),(0,1,0)),24,tol=1.)
def caster(s,i,turned,roll,brake):
 y=(YB,YF)[i];n=f'{sd(s)}{i}';h=W.at(s*340,y,0,turned);c=h(0,34,79);t0=radians(roll);f=Fr(c,h.y*cos(t0)+A(0,0,1)*sin(t0),-h.y*sin(t0)+A(0,0,1)*cos(t0)) # third direction = h.x
 kw=dict(n=(40,48,48,56)[lod],shape=lambda t,r:1.)
 O=rounded([(-30,168),(44,168),(96,152),(108,108),(70,72),(44,58),(22,60),(4,86),(-30,134)],[4,30,14,18,16,14,14,30,14],3);H=rounded([(56,142),(84,138),(92,112),(66,96),(58,112)],[7,7,8,6,6],2)
 for j in(-1,1):
  g=Fr(h(j*31.5,0,0),h.y*j,(0,0,1))
  with part(f'fork_{n}{j}'):plate('f',E,O*[j,1],4,g,.7,[H*[j,1]] if lod<2 else (),tol=1.)
  with onto(B_):
   bolt(f'axle_{n}{j}',g.at(j*34,79,3.9),17,6.4 if j>0 else 8,upto=1)
 with part(f'hood_{n}',2):along('h',E,box_(64,4),[h(0,-29,136),h(0,-29,164.6),h(0,-24,167.6),h(0,46,167.4),h(0,82,157.4),h(0,96,148),h(0,103,126)],h.x,tol=.7,least=(4,4))
 with onto(B_):
  with part(f'spacer_{n}',0):turn('s','zinc',[(9,-31.6),(13,-31.6),(13,31.6),(9,31.6)],f,18,tol=1.)
  with part(f'tire_{n}'):turn('t','tire',[(52,-22),(56,-25.4),(66,-27),(73,-26),(77,-22),(79,-14),(79,14),(77,22),(73,26),(66,27),(56,25.4),(52,22)] if lod<1 else [(52,-24),(70,-27),(79,-15),(79,15),(70,27),(52,24)] if lod<2 else [(52,-26),(72,-27),(79,-18),(79,18),(72,27),(52,26)] if lod<3 else [(0,-26),(79,-24),(79,24),(0,26)],f,**kw)
  with part(f'hub_{n}',2):turn('h','hub',[(9.6,-28),(17,-28),(19,-26),(20,-18),(40,-15),(47,-17),(51,-22.6),(53,-23),(53,23),(51,22.6),(47,17),(40,15),(20,18),(19,26),(17,28),(9.6,28)] if lod<1 else [(0,-28),(18,-27),(20,-17),(46,-16),(53,-24),(53,24),(46,16),(20,17),(18,27),(0,28)] if lod<2 else [(0,-24),(53,-24),(53,24),(0,24)],f,n=(24,32,32,32)[lod],shape=lambda t,r:1.)
  for j in(-1,1):
   with part(f'sticker_{n}{j}',1):L=circle(14,0,0,20);plate('s','manual',L*[1,1],.22,Fr(h(j*35.45,16,118),h.y*j,(0,0,1)),0,tol=.6,dens=2.2)
  if brake:
   with part(f'pedal_{n}',3):along('p','red',box_(54,7),[h(0,98,140),h(0,112,141),h(0,122,136),h(0,150,118)],h.x,tol=.6,least=(3,5),dens=1.3)
   for j in range(5):
    e=j/4;q=h(0,121+e*26,140.4-e*16.7)
    with part(f'pedal_rib_{n}{j}',0):along('r','red',box_(50,3.2),[q-A(0,0,1.6),q+unit(h.y*.52+A(0,0,.85))*2.6],h.x,tol=.4,dens=1.2)
# pad ------------------------------------------------------------------------------------------------------------
PW,Y0,Y1,ZP=262.,-972.,952.,930.;HINGE=(-186.,466.);STR=(-560.,168.)
wave=lambda y:np.interp(y,[-972,-900,-700,-560,-430,-300,-150,0,150,280,400,490,580,680,830,900,952],[-10,-2,10,6,20,28,20,10,0,-12,-24,-32,-24,-5,16,12,-4])
def smooth(y):
 y=np.asarray(y,float);return sum(w*wave(y+d) for d,w in((-60,.1),(-30,.2),(0,.4),(30,.2),(60,.1)))
def edge(y):
 y=np.asarray(y,float);o=62+.62*smooth(y)
 for k in STR:o=o-9*np.exp(-((y-k)/36)**4)
 for k in HINGE:o=o-5*np.exp(-((y-k)/11)**2)
 return o
def crown(x,y,gap=None):
 "Height of the top skin above the edge line, away from the rounded border."
 x,y=np.asarray(x,float),np.asarray(y,float);u=np.clip(np.abs(x)/PW,0,1);o=.38*smooth(y)+8*(1-u**2)
 o=o-15*np.exp(-((y-215)/150)**2-(x/150)**2)-6*np.exp(-((y+420)/200)**2-((x+30)/130)**2)-9*np.exp(-((y-800)/95)**2-((x-12)/110)**2)
 for k in STR:o=o-7*np.exp(-((y-k)/36)**4)*(1-.3*u)
 for k in HINGE:
  o=o-10*np.exp(-((y-k)/10)**2)
  for m,a in enumerate((-.9,-.45,.1,.5,1.)):o=o-2.6*np.exp(-((y-k-np.abs(x-150*a)*.42*(1 if m%2 else -1)-18)/9)**2)*np.exp(-((x-150*a)/70)**2)
 for m,(a,b,c) in enumerate(((96,.10,-60),(128,-.08,30),(262,.06,-20),(300,-.12,60),(236,.15,-120))):o=o-3.2*np.exp(-((y-a-b*x-9*np.sin(x/61+m))/8)**2)*np.exp(-((x-c)/110)**2)
 return o+1.2*np.sin(x/47+y/90)*np.sin(y/61)
def pad():
 L=rr(2*PW,Y1-Y0,46,7)+[0,(Y0+Y1)/2];q=[L[0]] # long sides get points, so the edge line can follow the waves
 for a,b in zip(L,L[1:]):m=max(1,int(np.linalg.norm(b-a)/24));q+=[a+(b-a)*t for t in np.linspace(0,1,m+1)[1:]]
 L=np.array(q);bul=lambda q:2.*np.sin(q[:,1]/57)+1.2*np.sin(q[:,0]/43+q[:,1]/91)
 rows=[(7,0.),(1.5,.03),(0,.12),(-3.4,.36),(-3.8,.6),(-1.6,.86),(0,1.)] if lod<2 else [(1,0.),(-3.,.5),(0,1.)]
 G=[]
 for d,k in rows:p=inset(L,d) if d else L;p=p+(inset(L,-1)-L)*(bul(L)*4*k*(1-k))[:,None];G.append(np.stack([p[:,0],p[:,1],ZP+k*edge(L[:,1])],1))
 with onto(P_):
  with part('pad_band'):
   _,c=sheet('band','band',np.array(G),P_,1.2,'u',1.,(len(rows),12),split=corners(L) if lod<3 else (),even=False);w=inset(L,rows[0][0])[c[:-1]];poly('bottom','padunder',G[0][c[:-1]],w,mat=P_,dens=.9)
   if lod>2:w=L[c[:-1]]
  fr=lambda a,b,z:np.stack(np.broadcast_arrays(a,b,z+ZP+edge(b)),-1)
  cushion('pad_top',L,fr,0.,9.,34.,crown,40,120,1.9 if lod<1 else 1.3 if lod<3 else 1.,1.,'vinyl',P_,back=False)
  Q=np.stack([L[:,0],L[:,1],ZP+edge(L[:,1])+.6],1);nrm=np.vstack([(L-inset(L,1)),]);
  with part('piping',2):along('p','piping',ring(6.4,6.4,3.19,(2,1,1,1)[lod]),Q,[A(*v,0) for v in nrm],caps=False,tol=1.,least=(8,5),dens=1.3)
def surf(x,y):
 k=np.clip((PW-np.abs(x))/34,0,1);return ZP+edge(y)+9*np.sqrt(1-(1-k)**2)+crown(x,y)*np.clip((PW-np.abs(x))/27.2,0,1)
def strap(k,y0,tails):
 "Webbing over the pad, down both sides and round the rails."
 x=np.linspace(-PW+4,PW-4,27);top=[(a,y0+3*sin(a/90),float(max(surf(a,y0-20),surf(a,y0),surf(a,y0+20)))+1.5) for a in x]
 e=float(edge(y0))+ZP;side=lambda s:[(s*(RX+25.6),y0,914),(s*(RX+25.6),y0,962),(s*(RX+20),y0,970.6),(s*(RX-16),y0,972),(s*(PW+22),y0,972 if e>972 else 966),(s*(PW+8),y0,e-9),(s*(PW+2.4),y0,e+5.4)]
 P=side(-1)+top+side(1)[::-1]
 with onto(P_):
  with part(f'strap{k}'):along('s','web',box_(50,1.8),P,(0,1,0),tol=1.1 if lod<2 else 1.6,least=(9,5))
  for s in(-1,1): # end sewn back round the rail
   with part(f'strap_loop{k}{sd(s)}',1):along('l','web',box_(50,1.8),[(s*(RX+25.6),y0,915),(s*(RX+23),y0,910.6),(s*(RX+8),y0,909.6),(s*(RX-15),y0,909.8)] if not -110<y0<720 else [(s*(RX+25.6),y0,915),(s*(RX+25.2),y0,911)],(0,1,0),tol=.8)
 with onto(B_):
  xb=70.;i=int(np.argmin(np.abs(x-xb)));a,b=A(*top[i-1]),A(*top[i+1]);t=unit(b-a);f=Fr(A(*top[i])+A(0,0,.6),t,(0,1,0));f=Fr(f.o,t,unit(np.cross(np.cross(t,(0,1,0)),t)))
  with part(f'buckle{k}',2):plate('b','chrome',rr(70,58,7,3),4.,f,1.2,tol=.8);
  with part(f'buckle_case{k}',2):along('c','plastic',rounded([(-26,3),(26,3),(24,15),(-24,15)],[2,2,5,5],3),[f(-30,0,0),f(-26,0,0),f(18,0,0),f(22,0,0)],f.y,scale=lambda i,q:np.array(q)*[(1,.7),(1,1),(1,1),(1,.8)][i]*A(1,-1. if np.cross(t,f.y)@f.z<0 else 1.),tol=.6)
  with part(f'buckle_button{k}',1):plate('r','red',rr(17,30,3,2),2.4,f.at(8,0,14.2),.8,tol=.6,dens=1.6)
def loose():
 "Third strap: open, hanging from the left rail with a curled end."
 y=-700.;x=-(RX+25.8);P=[(x+19,y,973),(x+6,y,972.4),(x+.4,y,966),(x,y,915),(x-2,y+2,840),(x-5,y+5,760),(x-3,y+8,680),(x+3,y+9,640),(x+2,y+9,622),(x-9,y+9,612),(x-20,y+9,619),(x-22,y+9,634),(x-14,y+9,641)]
 with onto(P_):
  with part('strap_loose',3):along('s','web',box_(50,1.8),P,[(0,1,0)]*5+[(.03,1,0)]*8,tol=1.,least=(6,5))
 with onto(B_):
  with part('strap_slide',1):plate('s','chrome',rr(62,36,4,2),3.,Fr((x-3.4-3,y+4,790),(0,-1,0),(.04,0,1)),.9,tol=.7)
def marks():
 for s in(-1,1):
  with onto(B_):
   with part(f'pinch_{sd(s)}',1):plate('p','pinch',rr(34,34,3,2),.24,Fr((s*(RX+22.95),-150,951),(0,s,0),(0,0,1)),0,tol=.6,dens=2.2)
def model():
 with onto(F_):
  rails();litter();legs();pump();pods();siderails();handle();base()
  caster(1,0,152.,10.,False);caster(-1,0,196.,40.,False);caster(1,1,-14.,70.,True);caster(-1,1,38.,25.,True);marks()
 pad();strap(0,STR[0],0);strap(1,STR[1],0);loose()
