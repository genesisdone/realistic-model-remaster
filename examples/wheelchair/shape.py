"""Folding hospital wheelchair. Millimetres, origin on the floor between the wheels as in the old model, x across, front at +y, z up.
Every tube line, wheel centre and sling line is measured from the old model; parts follow Everest & Jennings folding chairs with one-piece wheels."""
exec(compile((K/'steel_file.py').read_text(encoding='utf8'),'steel_file.py','exec'))
PIECE=900. # longest strip of texture, mm
V_='Vinyl';F_='Frame';H_='Wheels';E='enamel';VI='vinyl';XT=265.5;R=14.5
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
def soft(P,rad,n=8):
 "Line with real bends: arcs of the given radius at the inner corners."
 P=[np.array(p,float) for p in P];o=[P[0]]
 for a,b,c,r in zip(P[:-2],P[1:-1],P[2:],rad):
  u,v=unit(a-b),unit(c-b);h=np.arccos(np.clip(u@v,-1,1))/2;d=r/np.tan(h);m=b+unit(u+v)*r/sin(h);s,e=b+u*d-m,b+v*d-m;w=np.arccos(np.clip(s@e/(r*r),-1,1));k=max(2,int(n*w/1.4))
  o+=[m+(s*sin((1-t)*w)+e*sin(t*w))/sin(w) for t in np.linspace(0,1,k+1)]
 o=np.array(o+[P[-1]]);q=[o[0]]
 for a,b in zip(o,o[1:]): # long straights keep points, so they can be cut into texture strips
  m=max(1,int(np.linalg.norm(b-a)/210));q+=[a+(b-a)*t for t in np.linspace(0,1,m+1)[1:]]
 return np.array(q)
def tube(name,P,rad,r=R,x=XT,kind=E,caps=False,n=(4,3,2,1),upto=3,dens=1.):
 Q=soft(P,rad) if len(P[0])==2 else P;P3=np.array([(x,*q) for q in Q]) if len(P[0])==2 else np.array(P,float)
 with part(name,upto):along('t',kind,ring(2*r,2*r,r-.01,n[lod]),P3,(1,0,0),caps=caps or lod>1,tol=.8,least=(2,5),dens=dens)
def bead(name,fr,r0,r1=2.6,upto=0):
 t=np.linspace(0,2*pi,13);P=fr(r0*np.cos(t),r0*np.sin(t),0)
 with part(name,upto):along('b',E,ring(2*r1,2*r1,r1-.01,1),P,[unit(p-fr.o) for p in P],caps=False,tol=.8,least=(12,5),dens=.8)
def X(s,x,y,z):return Fr((s*x,y,z),(0,s,0),(0,0,1)) # looks outward on that side
back=lambda z:np.interp(z,[262,682,1040],[-249,-271,-342])
seat=lambda y:542+.0538*(y+263)
low=lambda y:269+.0522*(y+379)
foot=lambda z:400+(521-z)*.306
def frame(s):
 n=f'{"r" if s>0 else "l"}';x=s*XT
 tube(f'post_{n}',[(-249,274),(-271,682),(-352,1091),(-440,1091)],[330,48],x=x)
 tube(f'arm_{n}',[(-287,784),(261.5,812.7),(289,302)],[95],x=x)
 tube(f'rail_{n}',[(-260,seat(-260)),(275,seat(275))],[],x=x)
 tube(f'base_{n}',[(-372,low(-372)),(452,low(452))],[],x=x)
 tube(f'hanger_{n}',[(322,seat(322)),(383,576.8),(495,210)],[70],x=x,caps=True)
 D=lambda y,z,dy,dz:Fr((x,y,z),(1,0,0),np.cross((0,dy,dz),(1,0,0)))
 for i,(y,z,dy,dz) in enumerate(((-273,784.8,1,.05),(-247,seat(-250),1,.05),(258,seat(258),-1,-.05),(-249.5,low(-249)+13,0,1),(288.6,low(289)+13,0,1))):bead(f'weld_{n}{i}',D(y,z,dy,dz),R+.6)
 with onto(F_):
  with part(f'tip_{n}',2):turn('t','black',[(14.6,-34),(17.6,-34),(18.4,-32.6),(18.4,3),(16.6,6.4),(0,7.4)],D(-372,low(-372),-1,-.0522),24,tol=1.)
  with part(f'bump_{n}',2):turn('t','black',[(14.6,-12),(17.2,-12),(17.8,-10.8),(17.8,-3),(14.5,.6),(0,1.6)],D(449,low(449),1,.0522),24,tol=1.)
  # caster housing, brazed to the outside of the front post
  h=W.at(s*297,287,0)
  with part(f'housing_{n}',3):turn('h',E,[(0,256.6),(17,256.6),(18,257.8),(18,272),(17,273),(17,360),(18,361),(18,372),(17,373.4),(15.4,373.4)] if lod<1 else [(0,257),(17.6,257),(17.6,373.4),(0,373.4)],h,28,tol=1.)
  with part(f'dust_{n}',1):turn('c','zinc',[(15.6,373.2),(15.6,375),(14,378.6),(9,381),(0,382)],h,24,tol=1.)
  for i,z in enumerate((286,352)):
   with part(f'gusset_{n}{i}',1):along('g',E,box_(26,7),[(s*276,288-(z-300)*.05,z),(s*286,287.5,z)],(0,1,0),caps=False,tol=.01,dens=.8)
  # hinge of the swing-away footrest: two lugs with pins on the post, two plates of the hanger dropped over them
  for i,z in enumerate((541,606)):
   yp=277-(z-541)*.05;a=np.linspace(pi*.6,pi*1.4,9);l=[((R+4)*cos(t),(R+4)*sin(t)) for t in a]+[(34+9*cos(t),9*sin(t)) for t in np.linspace(-pi/2,pi/2,7)];l=np.array(l+l[:1]);fr=Fr((x,yp,z),(0,1,0),(-1,0,0))
   with part(f'lug_{n}{i}',2):plate('l',E,l,5,fr,.5,tol=1.)
   l2=np.array([(34+10*cos(t),10*sin(t)) for t in np.linspace(pi/2,3*pi/2,7)]+[(58,-10),(58,10),(34,10)]);fr2=fr.at(0,0,5.2)
   with part(f'leaf_{n}{i}',2):plate('l',E,l2,4,fr2,.5,tol=1.)
   with part(f'pin_{n}{i}',1):turn('p','zinc',[(4.6,8.8),(4.6,13),(3.6,15),(0,15.8)],fr.at(34,0),12,tol=1.2)
  with part(f'web_{n}',2):l=np.array([(308,545),(345,545),(345,556),(330,564),(330,590),(345,598),(345,621),(308,621),(308,612),(319,600),(319,560),(308,552),(308,545)],float);plate('w',E,l,4,Fr((x-2,0,0),(0,1,0),(0,0,1)),.4,tol=.5)
  # release lever, sticks out to the side
  with part(f'latch_{n}',2):along('l','zinc',box_(12,3),[(x-s*4,338,622.3),(x+s*22,338,622.6),(x+s*34,342,629),(x+s*50,346,630)],(0,1,0),tol=.6,dens=1.3)
  with part(f'latch_tip_{n}',1):along('t','black',ring(15,7,3.4,3),[(x+s*34.6,342,629),(x+s*41,343.7,629.4),(x+s*53,346.8,630.1),(x+s*55,347,630.2)],(0,1,0),scale=lambda i,q:np.array(q)*(.8,1,1,.7)[i],tol=.8,least=(3,5),dens=1.3)
  rivet(f'latch_pin_{n}',Fr((x,338,624.1),(1,0,0),(0,1,0)),4.5,2.4,'zinc',0)
  # lower end of the hanger: clamp collar, height bolt, footplate barrel
  t=unit(A(0,.306,-1.));c=Fr((x,foot(262)-0,262),(1,0,0),np.cross(t,(1,0,0)))
  with part(f'collar_{n}',2):turn('c',E,[(14.4,-13),(17.6,-13),(18.2,-12.2),(18.2,12.2),(17.6,13),(14.4,13)],c,24,tol=1.)
  bolt(f'height_bolt_{n}',Fr((x+s*18,foot(262),262),(0,s,0),(0,0,1)),10,4.5,upto=0)
  with part(f'end_{n}',1):turn('e','black',[(14.6,-1),(14.6,1),(11,4),(0,4.6)],Fr((x,495,210),(1,0,0),np.cross(t,(1,0,0))),20,tol=1.)
def footplate(s):
 n='r' if s>0 else 'l';u=unit(A(0,136,41.));w=np.cross(u,(-s,0,0))*1.;up=unit(A(0,-41.,136));o=A(s*XT,484,254)
 with onto(F_):
  b=Fr(o,(1,0,0),np.cross(u,(1,0,0)))
  with part(f'barrel_{n}',2):turn('b','alu',[(0,-9),(15,-9),(16.4,-7.6),(16.4,66),(15,67.4),(0,67.4)],b,24,tol=1.)
  f=Fr(o,(-s,0,0),u) # across inward, forward
  down=f.z@up
  L=rounded([(8,2),(206,2),(206,140),(8,140)],[3,16,22,10],5);
  if s<0:L=L*[1,1]
  T=12.;fr=f if down>0 else Fr(o+up*0,(-s,0,0),u)
  z0=-6 if fr.z@up>0 else -6
  sg=1 if fr.z@up>0 else -1
  bent=lambda q:4.*np.clip((q[:,0]-150)/56,0,1)*np.clip((q[:,1]-90)/50,0,1)*(s>0) # the right plate has a bent front corner
  with part(f'step_{n}',3):
   I=inset(L,1.5) if lod<2 else L;rows=[(I,-T/2),(L,-T/2+1.5),(L,T/2-1.5),(I,T/2)] if lod<2 else [(L,-T/2),(L,T/2)]
   P=np.array([fr(q[:,0],q[:,1],sg*(z-bent(q))) for q,z in rows]);_,c=sheet('edge','alu',P,F_,1.,'u',1.,(len(rows),5),even=True)
   for m,k,z in(('tread','tread',T/2),('under','alu',-T/2)):q=I[c[:-1]];poly(m,k,fr(q[:,0],q[:,1],sg*(z-bent(q))),q,dens=1. if m=='tread' else .6)
  with part(f'heel_{n}',2):along('h','alu',rounded([(-3,0),(3,0),(2,14),(-2,14)],[.4,.4,1.8,1.8],2),[fr(12,6,sg*(T/2-.5)),fr(200,6,sg*(T/2-.5))],u,tol=.6) if (np.cross((-s,0,0),u)@up)*1>0 else along('h','alu',rounded([(-3,0),(3,0),(2,-14),(-2,-14)],[.4,.4,1.8,1.8],2),[fr(12,6,sg*(T/2-.5)),fr(200,6,sg*(T/2-.5))],u,tol=.6)
  with part(f'step_spring_{n}',0):turn('s','zinc',[(16.6,20),(18.6,20.4),(18.6,29.6),(16.6,30)],b,20,tol=1.)
def cross():
 for k,(s,y) in enumerate(((1,-9.),(-1,17.))):
  a,b=A(-s*XT,y,low(y)),A(s*XT,y,seat(y));d=unit(b-a)
  with part(f'cross{k}'):along('c',E,ring(24,24,11.99,(4,3,2,1)[lod]),[a+d*17,a+d*160,(a+b)/2,b-d*160,b-d*15],(0,1,0),caps=lod>1,tol=.8,least=(2,5))
  with onto(F_):
   with part(f'sleeve{k}',2):turn('s',E,[(14.8,-36),(18.2,-36),(18.8,-35),(18.8,35),(18.2,36),(14.8,36)],Fr(a,(1,0,0),(0,.0522,-1)),24,tol=1.)
   t=np.linspace(pi*1.02,pi*1.98,9);sec=np.array([(18*cos(q),18*sin(q)) for q in t]+[(15*cos(q),15*sin(q)) for q in t[::-1]]);sec=np.vstack([sec,sec[:1]])
   with part(f'saddle{k}',2):along('s',E,sec,[b-A(0,34,34*.0538),b+A(0,34,34*.0538)],(-1,0,0),tol=.8,least=(2,6))
   m=lambda q:Fr(q,(0,1,0),np.cross(d,(0,1,0)))
   bead(f'cross_weld{k}0',m(a+d*18.6),12.6);bead(f'cross_weld{k}1',m(b-d*17.6),12.6)
 c=A(0,4,(low(4)+seat(4))/2)
 with onto(F_):
  with part('washer',0):turn('w','ivory',[(5,-1.1),(13,-1.1),(13,1.1),(5,1.1)],Fr(c,(1,0,0),(0,0,-1)),20,tol=1.)
  bolt('pivot',Fr(c+A(0,25.2,0),(1,0,0),(0,0,-1)),13,7.4,upto=1);bolt('pivot_nut',Fr(c-A(0,25.2,0),(1,0,0),(0,0,1)),13,9,upto=1)
SPO=8;WR=371.5
def wheel(s,turned):
 "One-piece wheel, tire and handrim. Both wheels are the same casting, turned round."
 o=A(s*300.5,-255.,WR);a0=radians(turned);n='r' if s>0 else 'l';f=Fr(o,(0,s*cos(a0),sin(a0)),(0,-s*sin(a0),cos(a0)));q=(48,32,20,12)[lod]*1
 kw=dict(n=(64,80,80,96)[lod],shape=lambda t,r:1.);kh=dict(n=(32,40,48,64)[lod],shape=lambda t,r:1.)
 with onto(H_):
  with part(f'tire_{n}'):
   g=[(343,-16.6),(352,-17),(361,-15.4),(367.6,-11.6),(370.6,-7),(371.2,-6),(370.2,-5.2),(370.2,-4.4),(371.5,-3.6),(371.5,3.6),(370.2,4.4),(370.2,5.2),(371.2,6),(370.6,7),(367.6,11.6),(361,15.4),(352,17),(343,16.6)]
   turn('t','tire',g if lod<1 else [(343,-16.6),(358,-16.4),(371,-6),(371,6),(358,16.4),(343,16.6)] if lod<2 else [(343,-16.6),(371,-9),(371,9),(343,16.6)],f,**kw)
  with part(f'rim_{n}',orient=False):turn('r','red',([(344,-14.2),(346.4,-15.6),(346,-18),(341,-18),(338,-14),(326,-11),(316,-9),(313.6,-7),(313.6,7),(316,9),(326,11),(338,14),(341,18),(346,18),(346.4,15.6),(344,14.2)] if lod<1 else [(345,-17.6),(340,-17.6),(316,-9),(316,9),(340,17.6),(345,17.6)] if lod<2 else [(345,-17.6),(316,-9),(316,9),(345,17.6)])[::-1],f,**kw)
  for i in range(SPO):
   t=radians(22.5+45*i);d=f.x*cos(t)+f.y*sin(t)
   sec=np.array([(1,-.42),(1,.42),(.18,1),(-.18,1),(-1,.42),(-1,-.42),(-.18,-1),(.18,-1),(1,-.42)]) if lod<2 else np.array([(1,0),(0,1),(-1,0),(0,-1),(1,0)],float)
   rad=(40,70,130,230,296,317);W2=(29,25,20,15.4,13.4,15);T2=(15,12.6,10,8.6,8.4,9)
   with part(f'spoke_{n}{i}'):along('s','red',sec,[f.o+d*r for r in rad],np.cross(f.z,d),caps=False,scale=lambda j,c:np.array(c)*[W2[j],T2[j]],tol=.8,least=(2,5))
  with part(f'hub_{n}'):turn('h','red',[(0,-26),(24,-26),(26,-24),(27,-14),(44,-12),(47,-9.6),(48,-6),(48,9),(46.6,12.6),(43,14.4),(38,14.8),(36,12),(30,12),(28.6,14),(28,30),(26.4,32),(15.6,32.4)] if lod<1 else [(0,-26),(26,-26),(27,-13),(48,-9),(48,12),(43,14.6),(28,15),(28,32),(0,32)],f,**kh)
  with part(f'axle_{n}',1):turn('a','chrome',[(16.4,31.4),(16.4,34),(14.8,36.6),(9,38.2),(0,38.6)],f,24,tol=1.)
  with part(f'handrim_{n}'):
   m=(5,3,2,1)[lod];t=np.linspace(0,2*pi,4*m+1);turn('r','chrome',[(329.5-9.5+9.3*cos(k),49+9.3*sin(k)) for k in t],f,**kw)
  for i in range(SPO):
   t=radians(22.5+45*i);d=f.x*cos(t)+f.y*sin(t);e=np.cross(f.z,d)
   with part(f'tab_{n}{i}',2):along('t','chrome',box_(24,3.2) if lod<1 else box_(24,4),[f.o+d*334+f.z*11.4,f.o+d*326+f.z*13.4,f.o+d*322+f.z*18,f.o+d*320+f.z*41] if lod<2 else [f.o+d*330+f.z*12,f.o+d*320+f.z*41],e,tol=.5,dens=1.2)
   screw(f'tab_screw_{n}{i}',Fr(f.o+d*331+f.z*13.6+0*d,e,unit(np.cross(unit(f.z+.24*d),e))),4.6,3.2)
 with onto(F_):
  bolt(f'axle_nut_{n}',Fr((s*(XT-14.2),-254.6,WR),(0,-s,0),(0,0,1)),19,10,upto=1)
  with part(f'spacer_{n}',1):turn('s','zinc',[(9,0),(13,0),(13,-10),(9,-10)],Fr((s*274.6,-255,WR),(0,s,0),(0,0,1)).at(0,0,10),20,tol=1.)
def caster(s,turned,roll):
 n='r' if s>0 else 'l';h=W.at(s*297,287,0,turned) # turns about the housing
 c=h(0,47,121.6);t0=radians(roll);ax=h.x*s;f=Fr(c,h.y*cos(t0)*s+A(0,0,1)*sin(t0),-h.y*sin(t0)*s+A(0,0,1)*cos(t0));kw=dict(n=(36,48,56,64)[lod],shape=lambda t,r:1.)
 with onto(H_):
  with part(f'ctire_{n}'):turn('t','tire',[(101,-12.6),(110,-14),(117,-11.6),(120.4,-7),(121.4,0),(120.4,7),(117,11.6),(110,14),(101,12.6)] if lod<1 else [(101,-13),(114,-13),(121.4,-5),(121.4,5),(114,13),(101,13)] if lod<2 else [(101,-13),(121.4,-7),(121.4,7),(101,13)],f,**kw)
  with part(f'crim_{n}',orient=False):turn('r','red',([(102,-12),(103.4,-13.2),(100,-13.8),(95,-10),(87,-8),(85,-6.4),(85,6.4),(87,8),(95,10),(100,13.8),(103.4,13.2),(102,12)] if lod<1 else [(102.6,-13.4),(98,-13),(85,-7),(85,7),(98,13),(102.6,13.4)] if lod<2 else [(102,-13),(85,-7),(85,7),(102,13)])[::-1],f,**kw)
  for i in range(5):
   t=2*pi*i/5;d=f.x*cos(t)+f.y*sin(t);sec=np.array([(1,-.5),(1,.5),(.2,1),(-.2,1),(-1,.5),(-1,-.5),(-.2,-1),(.2,-1),(1,-.5)]) if lod<2 else np.array([(1,0),(0,1),(-1,0),(0,-1),(1,0)],float)
   with part(f'cspoke_{n}{i}'):along('s','red',sec,[f.o+d*r for r in(14,40,70,87)],np.cross(f.z,d),caps=False,scale=lambda j,c:np.array(c)*[(15,11.4,8.6,9.6)[j],(9,7.4,6.6,7)[j]],tol=.8,least=(2,5))
  with part(f'chub_{n}'):turn('h','red',[(0,-20.9),(9,-20.9),(9,-16),(12,-16),(13,-15),(15,-9.6),(20,-9),(21,-7.6),(21,7.6),(20,9),(15,9.6),(13,15),(12,16),(9,16),(9,20.9),(0,20.9)] if lod<1 else [(0,-20.9),(11,-20.9),(13,-15),(21,-8),(21,8),(13,15),(11,20.9),(0,20.9)],f,n=(20,24,32,48)[lod],shape=lambda t,r:1.)
 with onto(F_):
  with part(f'crown_{n}',2):turn('c',E,[(0,241),(20,241),(21.4,242.4),(21.4,250),(20,251.6),(8,252),(8,256.8)],h,24,tol=1.)
  for j in(-1,1):
   P=[h(j*8,2,246),h(j*20,4,243),h(j*23,8,236),h(j*23,26,186),h(j*23,47,128),h(j*23,51,115)]
   with part(f'arm{j}_{n}'):along('a',E,rr(24,4.4,1.,1) if lod<1 else box_(24,4.4),P,[h.y]*2+[unit(h.y+.3*h.z)]*4,tol=.7,least=(3,4))
   bolt(f'caxle_{n}{j}',Fr(h(j*25.2,47,121.6),h.y*j,(0,0,1)),17,7.6,upto=1)
def skirt(s):
 n='r' if s>0 else 'l';y0,y1=-243.,254.;z=lambda y:(y-y0)*.0538
 "Thin ribbed plate with rolled rims, lower edge bent out."
 L=np.array([(s*(XT+5),580),(s*(XT+1.6),588),(s*(XT+.4),600)]+[(s*(XT+.4),k) for k in(640,680,704)]+[(s*(XT+4.4-4*cos(a)),706+4*sin(a)) for a in np.linspace(0,1.55*pi,8)])
 with onto(F_):
  yy=np.linspace(y0,y1,5);M=np.array([[(q[0],y,q[1]-14+z(y)*1.) for y in yy] for q in L])
  L2=np.array([(q[0]-s*1.6,q[1]) for q in L[:-8]]+[(s*(XT+4.4-5.6*cos(a)),706+5.6*sin(a)) for a in np.linspace(0,1.55*pi,8)]);M2=np.array([[(q[0],y,q[1]-14+z(y)) for y in yy] for q in L2])
  with part(f'skirt_{n}',3,face=(s,0,0)):sheet('p','ribbed',M[:,::1],F_,.5 if lod<2 else 3.,'u',1.,(2,2),even=True)
  with part(f'skirt_in_{n}',3,face=(-s,0,0)):sheet('p','ribbed',M2,F_,.5 if lod<2 else 3.,'u',.8,(2,2),even=True)
  with part(f'skirt_ends_{n}',1):
   for i,y in enumerate((y0,y1)):along(f'e{i}',E,box_(2.6,2.),[(s*(XT-.4),y,590-14+z(y)),(s*(XT-.4),y,704-14+z(y)+6)],(0,1,0),tol=1.,dens=.6)
  for i,(y,zc) in enumerate(((-243,612),(-243,676),(254,640),(254,700))):
   yc=back(zc) if y<0 else 289-(zc-302)*(27.5/510.7);t=np.linspace(.25*pi,1.75*pi,13) if y<0 else np.linspace(.75*pi,-.75*pi,13);P=[(s*(XT+(R+1.2)*sin(k)),yc+(R+1.2)*cos(k),zc) for k in t];e=(s*(XT+2),y+(26 if y<0 else -26),zc);P=[(s*(XT+2.6),*e[1:])]+P if True else P
   with part(f'clip_{n}{i}',1):along('c','zinc',box_(1.8,16),P,[unit(A(p[0]-s*XT,p[1]-yc,0)) if k else A(s,0,0) for k,p in enumerate(P)],tol=1.,least=(5,4),dens=1.2)
   rivet(f'clip_rivet_{n}{i}',Fr((s*(XT+3.4),y+(18 if y<0 else -18),zc),(0,s,0),(0,0,1)),3.2,1.8,'zinc',0)
  with part(f'badge_{n}',1,face=(s,0,0)):y,zz=np.meshgrid(np.linspace(168,232,3),np.linspace(620,684,3));P=np.stack([0*y+s*(XT+.75),y,zz+(y-168)*.0538],-1);sheet('b_top','badge',P if s>0 else P[:,::-1],F_,.3,'u',2.4,(2,2),even=True)
def lock(s):
 n='r' if s>0 else 'l';y=150.;zs=seat(y)
 with onto(F_):
  t=np.linspace(-pi*.62,pi*.62,11);P=[(s*(XT+17*cos(k)),y,zs+17*sin(k)) for k in t]
  sec=lambda w:box_(2.6,w)
  with part(f'clamp_{n}',2):
   L=np.array([((R+4)*cos(k),(R+4)*sin(k)) for k in np.linspace(.32*pi,1.68*pi,15)]+[(26,-12),(26,12)]);L=np.vstack([L,L[:1]]);plate('c','chrome',L,34,Fr((s*XT,y+17,zs),(s,0,0),(0,0,1)) if s>0 else Fr((s*XT,y-17,zs),(s,0,0),(0,0,1)),.6,tol=1.)
  f=X(s,XT+26,y,zs) # plate outside the clamp; a runs to the front on the right chair side, so use world places below
  loc=lambda yy,zz:((yy-y)*s,zz-zs)
  L=np.array([loc(*q) for q in((118,seat(118)+20),(182,seat(182)+18),(186,seat(182)-14),(160,520),(128,506),(112,520),(118,seat(118)+20))]);L=rounded(L[:-1],[6]*6,3)
  with part(f'lockplate_{n}',2):plate('p','chrome',L,4,f,.5,tol=1.)
  for i,yy in enumerate((132,168)):bolt(f'lock_bolt_{n}{i}',X(s,XT+30,yy,seat(yy)+1),10,4,upto=0)
  piv=(136,528)
  L=np.array([(piv[0]-8,518),(piv[0]+8,520),(172,612),(166,622),(154,620),(piv[0]-10,540)]);L=rounded(np.array([loc(*q) for q in L]),[7,7,6,6,6,7],3)
  with part(f'lever_{n}',2):plate('l','chrome',L,4,f.at(0,0,4.6),.5,tol=1.)
  if s<0: # the right one lost its rubber tip long ago
   with part(f'lever_tip_{n}',2):along('t','black',ring(24,12,5,3),[(s*(XT+32.6),158.5,602),(s*(XT+32.6),159.6,606),(s*(XT+32.6),165,634),(s*(XT+32.6),166,639)],(0,1,0),scale=lambda i,q:np.array(q)*(.9,1,1,.7)[i],tol=.9,least=(3,5),dens=1.2)
  # shoe: serrated bar across the tire, 6 mm clear of it when open
  a=np.arctan2(512-WR,128+255);r=WR+6+4;c=A(0,-255+r*cos(a),WR+r*sin(a));rad_=A(0,cos(a),sin(a));tan_=A(0,-sin(a),cos(a))
  with part(f'shoe_{n}',2):along('s','chrome',rr(30,8,1.6,2),[c+A(s*278,0,0),c+A(s*326,0,0)],tan_,tol=.6)
  with part(f'link_{n}',1):along('k','chrome',box_(14,4),[c+rad_*3+A(s*(XT+37),0,0),A(s*(XT+37),134,527)],unit(np.cross(A(1.,0,0),A(0,134,527)-c-rad_*3)),tol=.6)
  for i,(yy,zz,xx) in enumerate(((piv[0],piv[1],XT+38.8),(148,548,XT+34.4),(126,518,XT+38.8))):rivet(f'lock_rivet_{n}{i}',X(s,xx,yy,zz),5,2.6,'zinc',0)
def grip(s,turned):
 n='r' if s>0 else 'l';P=[(-424,1091),(-428,1091),(-452,1090.6),(-470,1090),(-490,1089),(-510,1087.6),(-530,1085.8),(-552,1083),(-570,1080),(-577,1078.6)];t0=radians(turned)
 def sc(i,q):
  q=np.array(q,float);k=(.86,1,1,1,1,1,1,1.04,1.02,.80)[i];w=4.6*np.cos((P[i][0]+461)/20.*np.pi)*(2<=i<=7);d=q[:,1]*cos(t0)+q[:,0]*sin(t0);return q*k*(1-(w/17+.03)*np.clip(d/17,0,1)[:,None]**1.0) if lod<2 else q*k
 with onto(F_):
  with part(f'grip_{n}'):along('g','grip',ring(34,34,16.99,(5,4,2,1)[lod]),[(s*XT,*p) for p in P],(1,0,0),scale=sc,tol=.9,least=(5,6),dens=1.2)
def pad(s):
 n='r' if s>0 else 'l';m=.0523;y0,y1=-266.,123.;L=rr(62,y1-y0,29.5,7)+[0,(y0+y1)/2];base=lambda y:784+(y+287)*m+R-1
 crown=lambda y:1-.30*np.abs((y-(y0+y1)/2)/195)**3;dent=lambda x,y:4.6*np.exp(-((y-28-6*s)/46)**2-((x-2)/24)**2)
 rows=[(9,-.4),(3,0),(.4,2.6),(0,7),(0,16),(.8,22),(3.4,28),(8,33),(14,36.6),(21,38.8),(27,39.6)]
 rows=[rows[i] for i in((0,1,2,4,5,6,7,8,9,10),(0,1,4,6,7,9,10),(0,1,4,7,10),(1,4,7,10))[lod]]
 G=[]
 for d,z in rows:q=inset(L,d) if d else L;h=z*np.where(z>10,crown(q[:,1]),1)-dent(q[:,0],q[:,1])*np.clip((z-16)/20,0,1);G.append(np.stack([s*XT+q[:,0],q[:,1],base(q[:,1])+h],1))
 with part(f'pad_{n}'):
  _,c=sheet('p',VI,np.array(G),V_,1.,'u',1.,(len(rows),8),even=True);q=inset(L,rows[-1][0])[c[:-1]];poly('t',VI,G[-1][c[:-1]],q,mat=V_);q=inset(L,9 if lod<3 else 3)[c[:-1]];poly('u','board',G[0][c[:-1]],q,mat=V_,dens=1.)
 with onto(F_):
  for i,y in enumerate((-190,56)):bolt(f'pad_screw_{n}{i}',Fr((s*XT,y,784+(y+287)*m-R+.6),(1,0,0),(0,-1,-m)),12,3.4,upto=0)
SEAMS=np.linspace(-171,171,10)
def puff(x,lo=-171,hi=171,w=38.,h=3.):return np.where((x>lo)&(x<hi),h*np.sqrt(np.abs(np.sin(np.pi*(x-lo)/w))),0)
def sag(x,d):x=np.minimum(np.abs(x)/250.,1.);return d*(1-x**2)
def seat_sling():
 "Vinyl trough hung over both seat rails and screwed down."
 y=np.concatenate([np.linspace(-254,-214,4),np.linspace(-180,200,9),np.linspace(222,266,5)]);g=np.random.default_rng(3)
 t=np.linspace(pi*1.12,pi*.5,6);side=[(-XT+(R+1.6)*cos(k),(R+1.6)*sin(k)) for k in t];mid=np.concatenate([[-246,-228,-205],np.sort(np.concatenate([SEAMS,(SEAMS[1:]+SEAMS[:-1])/2])),[205,228,246]]);col=side+[(x,None) for x in mid]+[(-a,b) for a,b in side[::-1]]
 N=len(col);xs=np.array([c[0] for c in col]);Z=np.zeros((len(y),N));Y=np.repeat(y[:,None],N,1).astype(float)
 for i,v in enumerate(y):
  inside=(v>-205)&(v<212);front=np.clip((v-222)/40,0,1);d=40+5*np.exp(-((v+60)/120)**2)-6*front
  for j,(x,h) in enumerate(col):
   Z[i,j]=seat(v)+(h if h is not None else R+1.6-sag(x,d)+puff(x)*(1 if inside else .0)-7*front**2*np.cos(x/250*pi/2))
  if front>.5:Y[i]+=3.4*np.sin(xs/96+1.)*(np.abs(xs)<246)
  if v<-240:Y[i]+=3*np.sin(xs/80)*(np.abs(xs)<246)
 X_=np.repeat(xs[None],len(y),0);P=np.stack([X_,Y,Z],-1);nrm=np.zeros_like(P);nrm[...,2]=-1
 for j,(x,h) in enumerate(col):
  if h is not None:c=np.sign(x)*XT;nrm[:,j]=[-(x-c)/(R+1.6),0,-h/(R+1.6)]
 with part('seat',face=(0,0,1)):r,c=sheet('top',VI,P,V_,1.1,'u',1.,(6,9) if lod<2 else (2,5),even=True)
 Q=P+nrm*3.
 with part('seat_under',face=(0,0,-1)):sheet('under','backing',Q[r][:,c],V_,.001,'u',.7,(len(r),len(c)),even=True)
 for k,i in(('f',-1),('b',0)):
  with part(f'seat_edge_{k}',3,face=(0,1 if k=='f' else -1,0)):sheet('e',VI,np.array([P[i][c],Q[i][c]]),V_,.001,'u',1.,(2,len(c)),even=True)
 for s in(-1,1):
  for i,v in enumerate((-212,-72,70,214)):cup(f'seat_screw{"r" if s>0 else "l"}{i}',Fr(A(s*XT,v,seat(v)+R+1.4),(1,0,0),(0,1,.0538)),8.5,VI)
def cup(name,f,r,_=None):
 "Oval head screw in a pressed cup washer."
 with onto(F_):
  with part(name,1):turn('w','nickel',[(r,-.6),(r,.3),(r*.9,1.1),(r*.62,1.9),(r*.56,1.4)] if lod<1 else [(r,-.6),(r*.8,1.6),(0,2.6)],f,18,tol=1.)
  if lod<1:screw(name+'_s',f.at(0,0,1.),r*.56,2.2,'nickel')
def wrap(name,line,zs,xs_r,sagf,gap,kinds,hem,puffs=None,tiltz=True,nmid=None):
 "Closed band round both tubes: front skin, rear skin, narrow edges. line(z)=(y of the tube centre); sagf(x,z) backward."
def back_sling():
 zz=np.array([524,532,548,600,660,700,740,790,850,910,960,1000,1012,1020.]);yc=back(zz);rr_=R+1.8
 mid=np.concatenate([[-247,-226,-206],np.linspace(-196,-16,6),[0],np.linspace(16,196,6),[206,226,247]]);t=np.linspace(-pi/2,pi/2,6)
 def lay(front):
  o=np.zeros((len(zz),len(mid)+12,3))
  for i,(z,y0) in enumerate(zip(zz,yc)):
   sg=lambda x:sag(x,46)*(1+.10*np.sin((z-524)/496*pi));f=rr_-sg(mid);b=np.where(np.abs(mid)<200,f-6.5,np.interp(np.abs(mid),[200,226,247],[0,0,0]));k=np.clip((np.abs(mid)-196)/51,0,1);b=(1-k)*(f-6.5)+k*(-rr_)
   inside=(z>560)&(z<985);p=np.where((np.abs(mid)>16)&(np.abs(mid)<196),2.6*np.abs(np.sin((np.abs(mid)-16)/36*pi))**.5,0)*inside
   m=f+p if front else b;a=np.array([(-XT-rr_*cos(q)*1.,rr_*sin(q)) for q in np.linspace(0,pi/2,6)])
   if not front:a[:,1]*=-1
   x=np.concatenate([a[:,0],mid,-a[::-1,0]]);y=np.concatenate([a[:,1],m,a[::-1,1]]);droop=-9*np.cos(x/265*pi/2)*np.exp(-(1020-z)/30)+5*np.sin(x/58+.7)*np.exp(-(z-524)/22)*(np.abs(x)<250)
   o[i]=np.stack([x,y0+y,z+droop],1)
  return o
 A_,B_=lay(True),lay(False)
 with part('back',face=(0,1,0)):r,c=sheet('front',VI,A_,V_,1.1,'u',1.,(7,9) if lod<2 else (2,5),even=True)
 with part('back_rear',face=(0,-1,0)):sheet('rear',VI,B_[r][:,c],V_,.001,'u',1.,(len(r),len(c)),even=True)
 for k,i in(('t',-1),('b',0)):
  with part(f'back_edge_{k}',3,face=(0,0,1 if k=='t' else -1)):sheet('e',VI,np.array([A_[i][c],B_[i][c]]),V_,.001,'u',.8,(2,len(c)),flat=np.array([A_[i][c],B_[i][c]])[...,:2])
 for s in(-1,1):
  for i,z in enumerate((556,760,984)):cup(f'back_screw{"r" if s>0 else "l"}{i}',Fr(A(s*(XT+(R+1.6)*.5),back(z)-(R+1.6)*.866,z),(s*.866,.5,0) if s<0 else (.866*s,.5,0),(0,0,1)) if False else Fr(A(s*XT,back(z)-R-1.9,z),(1,0,0),(0,-.17,1)),7,VI)
def calf():
 zz=np.array([318,324,342,366,390,408,414.]);rr_=R+1.6;mid=np.array([-246,-225,-190,-140,-90,-45,-8,0,8,45,90,140,190,225,246.])
 def lay(front):
  o=[]
  for z in zz:
   v=(z-318)/96;f=rr_-sag(mid,30+4*np.sin(v*pi))+2.2*np.exp(-(mid/5)**2);k=np.clip((np.abs(mid)-190)/56,0,1);m=f if front else (1-k)*(f-4.5)+k*(-rr_);a=np.array([(-XT-rr_*cos(q),rr_*sin(q)*(1 if front else -1)) for q in np.linspace(0,pi/2,5)])
   x=np.concatenate([a[:,0],mid,-a[::-1,0]]);y=np.concatenate([a[:,1],m,a[::-1,1]]);o.append(np.stack([x,foot(z)+y,z+2.4*np.sin(x/47)*(np.abs(x)<246)],1))
  return np.array(o)
 A_,B_=lay(True),lay(False)
 with part('calf',face=(0,1,0)):r,c=sheet('front',VI,A_,V_,1.1,'u',1.,(4,7) if lod<2 else (2,4),even=True)
 with part('calf_rear',face=(0,-1,0)):sheet('rear',VI,B_[r][:,c],V_,.001,'u',1.,(len(r),len(c)),even=True)
 for k,i in(('t',-1),('b',0)):
  with part(f'calf_edge_{k}',3,face=(0,0,1 if k=='t' else -1)):sheet('e',VI,np.array([A_[i][c],B_[i][c]]),V_,.001,'u',.8,(2,len(c)),even=True)
 with onto(F_):
  for s in(-1,1):
   for i,z in enumerate((342,390)):
    with part(f'snap{"r" if s>0 else "l"}{i}',1):turn('s','nickel',[(7,-.6),(7,.6),(5.6,1.8),(3.4,2.),(2.6,1.2),(0,1.2)],Fr(A(s*226,foot(z)-.643*rr_+.357*(rr_-sag(226.,30+4*sin((z-318)/96*pi))-4.5)+.3,z),(1,0,0),(0,0,1)),14,tol=1.)
def rating():
 with onto(F_):
  with part('rating',1,face=(1,0,0)):
   y=np.linspace(60,110,2);a=np.linspace(-.5,.5,5);P=np.array([[(-XT+(R+.35)*cos(k),v,low(v)+(R+.35)*sin(k)) for v in y] for k in a]);sheet('r_top','rating',P,F_,.2,'u',2.6,(4,2),even=True)
def model():
 with onto(F_):
  for s in(1,-1):frame(s)
  cross()
 for s in(1,-1):footplate(s);skirt(s);lock(s);pad(s)
 wheel(1,0.);wheel(-1,12.);caster(1,-10.,8.);caster(-1,35.,41.);grip(1,0.);grip(-1,20.)
 seat_sling();back_sling();calf();rating()
