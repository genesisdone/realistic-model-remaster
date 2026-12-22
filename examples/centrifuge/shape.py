"""Blood centrifuge. Millimetres, on its feet at z 0, front toward +y (frame of the old model, z + 89).
Case outline with its wedge front, off-side lid with bar handle, front plate and rear plate stand where the old model has them; timer, latch, vent, tray and feet follow the photographed Clay Adams Autocrit Ultra 3."""
exec(compile((K/'steel_file.py').read_text(encoding='utf8'),'steel_file.py','exec'))
from contextlib import contextmanager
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
along,sheet,plate=_on(along),_on(sheet),_on(plate)
EN='enamel';BK='black';ST='steel';ZN='zinc';RB='rubber'
HX=175.;Z0,Z1=26.,154.;YB=-136.
PROF=[(YB,Z0),(110.,Z0),(110.,74.),(135.,96.),(111.,148.),(99.,Z1),(YB,Z1)]
def slope(a,b,x=0.):a,b=np.array(a,float),np.array(b,float);d=(b-a)/np.linalg.norm(b-a);m=(a+b)/2;return Fr((x,m[0],m[1]),(-1,0,0),(0,d[0],d[1])),np.linalg.norm(b-a)
FU,LU=slope((135.,96.),(111.,148.),40.);FD,LD=slope((110.,74.),(135.,96.),40.);BF=Fr((0,YB,0),(1,0,0),(0,0,1))
LX,LY=56.,-24.
def pol(name,kind,P,q,holes=(),dens=1.):poly(name,kind,P,q,holes,mat=M0,dens=dens)
def flat(name,kind,fr,L,z=0,holes=(),dens=1.):q=np.asarray(L,float);pol(name,kind,fr(q[:,0],q[:,1],z),q,[(fr(np.asarray(h)[:,0],np.asarray(h)[:,1],z),np.asarray(h)) for h in holes],dens)
def ringed(name,kind,L,z,w,h,fr,dens=1.6):
 "Small frame round a window: outer wall, flat rim, inner wall."
 i=inset(L,w) if 0 else L;loops(name,kind,[(L,z),(L,z+h),(inset(L,.35),z+h+.35),(inset(L,w),z+h+.35),(inset(L,w),z)] if lod<1 else [(L,z),(L,z+h),(inset(L,w),z+h),(inset(L,w),z)],fr,tol=.02,corners=False,dens=dens)

def case():
 with part('case'):
  R=[1.6,1.2,.8,2.,4.,5.,3.]
  P=rounded(PROF,R,(3,1,0,0)[lod]) if lod<2 else np.array(PROF+PROF[:1]) if lod<3 else np.array([PROF[k] for k in(0,1,2,3,4,6,0)])
  e=1.4;S=[(-HX,e),(-HX+.4,.45),(-HX+e,0),(HX-e,0),(HX-.4,.45),(HX,e)] if lod<1 else [(-HX,0),(HX,0)]
  Q=[inset(P,d) if d else P for _,d in S];rows=np.array([[(x,y,z) for y,z in q] for (x,_),q in zip(S,Q)]);_,c=sheet('wrap',EN,rows,tol=.05,grain='u',least=(2,3),even=True)
  for k,(x,s) in enumerate(((-HX,-1),(HX,1))):
   q=(Q[0] if k==0 else Q[-1])[c[:-1]];f=Fr((x,0,0),(0,s,0),(0,0,1));q=q*[s,1];q=q[::-1] if (q[:,0]*np.roll(q[:,1],-1)-np.roll(q[:,0],-1)*q[:,1]).sum()<0 else q;flat(f'end{k}',EN,f,q)
def tray():
 L=lambda d,n:rr(344-2*d,240-2*d,12-d*.6,n)+[0,-13]
 n=(5,2,1,0)[lod]
 with part('tray'):
  R=[(9.,7.),(4.,8.2),(1.2,12.),(0,17.),(0,Z0),(3.,Z0)] if lod<1 else [(7.,7.),(0,15.),(0,Z0+.1)] if lod<2 else [(3,3 if lod>1 else 7),(0,Z0+.1)]
  c=loops('t',BK,[(L(d,n),z) for d,z in R],W,tol=.4,corners=False,least=(2,5));q=L(R[0][0],n)[c[:-1]]*[1,-1];H=[]
  if lod<1:
   for i in range(6):
    for y in(-60,34):H.append((rr(5,42,2.4,2)+[-60+24*i,-y])[:-1])
  g=Fr((0,0,R[0][1]),(1,0,0),(0,-1,0));flat('b','under',g,q[::-1],0,[h[::-1] for h in H],.7)
  for i,h in enumerate(H):h=np.vstack([h,h[:1]]);loops(f'slot{i}','under',[(h[::-1],-4.),(h[::-1],0)][::-1] if 0 else [(h,0),(h,-4.)],g,tol=.05,corners=False,dens=.6);flat(f'slotb{i}','dark',g,h[:-1],-4.,dens=1.)
 for i,(x,y) in enumerate(((-150,-113),(150,-113),(-150,84),(150,84),(0,88))):
  if lod<3:
   f=Fr((x,y,8.6),(1,0,0),(0,-1,0))
   with part(f'foot{i}',2,share='foot0' if i else None):turn('f',RB,[(12,-1),(11.4,5.4),(10.2,8.),(8.6,8.6),(5.,8.6),(4.6,8.),(4.6,3.2),(0,3.2)] if lod<1 else [(12,-1),(11,8.6),(0,8.6)],f,24,tol=1.)
   if lod<1:screw(f'foot_screw{i}',f.at(0,0,3.,31*i),3.6,2.2,ZN)
 if lod<1:screw('chain_screw',Fr((-118,90,7.3),(1,0,0),(0,-1,0)).at(turn=20),4.,2.4,ZN)
def lid():
 n=(4,2,1,0)[lod];L=lambda d:rr(210-2*d,206-2*d,8-d*.7,n)+[LX,LY]
 with part('gasket',1):plate('g','gasket',rr(200,196,5,2 if lod<1 else 0),2.2,W.at(LX,LY,Z1-.5),0,dens=.6)
 with part('lid',orient=False):
  R=[(1.,Z1+1.2),(0,Z1+2.),(0,166.),(.5,167.6),(1.6,168.7),(3.2,169.)] if lod<1 else [(0,Z1+1.2),(0,167.6),(1.6,169.)] if lod<2 else [(0,Z1),(0,169.)]
  c=loops('w',EN,[(L(d),z) for d,z in R],W,tol=.08,corners=lod<2,least=(2,5));q=L(R[-1][0])[c[:-1]];H=[(circle(20.5,LX,LY,24)[:-1])[::-1]] if lod<1 else [];flat('top',EN,W,q,169.,H)
  if lod<2:q=L(R[0][0])[c[:-1]]*[1,-1];flat('low',EN,Fr((0,0,R[0][1]),(1,0,0),(0,-1,0)),q[::-1],0,[],.4)
 if lod<1:
  with part('vent_ring',0,orient=False):turn('r','ring',[(20.,166.6),(20.,169.6),(20.6,170.4),(27.6,170.4),(28.7,169.9),(29,168.8)][::-1],W.at(LX,LY,0),32,tol=.6,dens=1.3)
 if lod<3:
  with part('vent',2,face=(0,0,1)):r=20.4 if lod<1 else 29;c=circle(r,0,0,(24,16,10)[lod]);pol('m_top','mesh' if lod<1 else 'meshfar',W.at(LX,LY,167. if lod<1 else 169.4)(c[:-1,0],c[:-1,1],0),c[:-1],dens=1.8)
 with part('caution',1,face=(0,0,1)):q=box(52,21)[:-1];pol('c_top','caution',W.at(LX+2,44,169.25,2)(q[:,0],q[:,1],0),q,dens=2.2)
 # bar handle, bent from sheet and open below
 U_=[(70.,169.),(70.,176.4),(71.6,178.),(87.4,178.),(89.,176.4),(89.,169.),(87.8,169.),(87.8,176.),(87.,176.8),(72.,176.8),(71.2,176.),(71.2,169.),(70.,169.)] if lod<1 else [(70.,169.),(70.,177.),(71.,178.),(88,178.),(89.,177.),(89.,169.),(70.,169.)] if lod<2 else [(70.,169.),(70.,178.),(89.,178.),(89.,169.),(70.,169.)]
 with part('handle'):along('h',ST,np.array([(a,b) for a,b in U_])[::1],[(LX-105,0,0),(LX+105,0,0)],(0,1,0),tol=.05,least=(2,5),dens=1.2)
 if lod<1:
  for k,x in enumerate((LX-104.4,LX+104.4)): # folded ends, spot-welded
   with part(f'handle_end{k}',0):plate('e',ST,rr(16,7,1,1),1.,Fr((x-(.5 if k else -.5)-(.5 if k==0 else -.5),79.5,173.2),(0,1,0),(0,0,1)),0)
  for k,x in enumerate((LX-88,LX+88)):
   with part(f'handle_tab{k}',0):plate('t',ST,rr(20,12,2,2),1.,W.at(x,64.8,168.9),.2)
   for j in(-1,1):
    with part(f'tab_weld{k}{j}',0):turn('w',ST,[(2.6,0),(2.2,-.25),(0,-.35)][::1] if 0 else [(2.4,-.1),(2.1,.3),(0,.35)],W.at(x+j*5,64.4,169.9),12,tol=.8)
 if lod<2: # latch under the bar
  f=W.at(LX,92.2,Z1-.2)
  with part('latch',1):plate('b',BK,rr(62,13.6,2.4,2 if lod<1 else 0),12.6,f,.8 if lod<1 else 0)
  g=Fr((LX,99.0,Z1+6.4),(-1,0,0),(0,0,1))
  if lod<1:
   with part('latch_push',0):plate('p','window',rr(50,8.4,1.4,2),1.5,g.at(0,0,-.1),.5,dens=1.5)
   with part('latch_bolt',0):turn('b',ZN,[(3,-.2),(3,.8),(2.4,1.2),(0,1.2)],W.at(LX,90.2,Z1+12.4),12,tol=.8)
def hinges():
 if lod>1:return
 for k,x in enumerate((LX-72,LX+72)):
  c=(x,-132.4,159.2)
  with part(f'leaf_low{k}',1):plate('l',ZN,rr(34,17,1.4,1 if lod<1 else 0),1.2,Fr((x,YB+.1,150.6),(1,0,0),(0,0,1)),.2 if lod<1 else 0)
  with part(f'leaf_lid{k}',1):plate('l',ZN,rr(34,10.4,1.2,1 if lod<1 else 0),1.2,Fr((x,-126.9,162.6),(1,0,0),(0,0,1)),.2 if lod<1 else 0)
  with part(f'barrel{k}',1):turn('b',ZN,[(0,-17),(4.2,-17),(4.2,17),(0,17)],Fr(c,(0,1,0),(0,0,1)),16,tol=.8)
  if lod<1:
   for j in(-1,1):
    with part(f'pin{k}{j}',0):turn('p',ZN,[(2.4,16.8),(2.4,18.2),(1.8,18.8),(0,18.8)],Fr(c,(0,j,0),(0,0,1)),12,tol=.8)
    screw(f'hinge_screw{k}{j}',Fr((x+j*10,YB-1.0,147.8),(1,0,0),(0,0,1)).at(turn=30*k+44*j),2.9,1.7,ZN)
def front():
 KX=51. # the knob stands at x -11, its scale round it
 if lod>1:
  if lod<3:
   with part('plate',2,face=FU.z):q=box(220,LU-4)[:-1];pol('p_top','plate',FU(q[:,0],q[:,1],.5),q,dens=1.8)
   with part('plate_low',2,face=FD.z):q=box(220,LD-3)[:-1];pol('p_top','platelow',FD(q[:,0],q[:,1],.5),q,dens=1.)
  with part('knob'):turn('k','knob',[(18,.4),(18,20),(0,20)],FU.at(KX,-1,0),12 if lod<3 else 6,tol=1.5 if lod<3 else 4)
  return
 with part('plate',1):plate('p','plate',rr(220,LU-4,2.4,2 if lod<1 else 0),1.2,FU.at(0,0,-.1),.25 if lod<1 else 0,dens=1.8)
 with part('plate_low',1):plate('p','platelow',rr(220,LD-3,2.4,2 if lod<1 else 0),1.2,FD.at(0,0,-.1),.25 if lod<1 else 0,dens=1.)
 k=FU.at(KX,-1,1.1)
 n=36;st=1 if lod<1 else 1;a=np.linspace(0,2*pi,2*n+1);rib=lambda r,g:np.stack([(r-g*(np.arange(2*n+1)%2))*np.cos(a),(r-g*(np.arange(2*n+1)%2))*np.sin(a)],1)
 if lod<1:
  with part('knob',0,orient=False):
   loops('s','knob',[(rib(17.6,.1),.8),(rib(18.,.9),2.),(rib(17.8,.9),8.6),(rib(16.8,.2),9.8),(rib(12.6,0),10.6)],k,tol=.02,corners=False,dens=1.3);c=circle(12.6,0,0,24);loops('n','knob',[(c,10.6),(c*(12.2/12.6),20.),(c*(11.4/12.6),21.),(c*(7.5/12.6),21.)],k,tol=.05,corners=False,dens=1.3);c=circle(7.5,0,0,24);loops('w','dark',[(c,21.),(c,18.6)],k,tol=.05,corners=False);flat('d','dark',k,c[:-1],18.6,dens=.4)
  with part('knob_button',0):turn('b','button',[(6.9,18.),(6.9,21.8),(6.2,22.7),(3.4,23.2),(0,23.3)],k,20,tol=.6,dens=1.4)
  with part('knob_line',0):plate('l','white',box(1.4,3.6),.35,k.at(-17.6*sin(-.9)*.87,17.6*cos(-.9)*.87,10.1,degrees(-.9) if 0 else -51.6),0)
 else:
  with part('knob',1):turn('k','knob',[(18,.2),(18,9),(12.6,10.6),(12.2,21),(0,21)],k,24,tol=1.4)
 l=FU.at(KX+30.5,17.5,1.1)
 if lod<1:
  with part('lamp_ring',0,orient=False):turn('r','ring',[(5.8,-.2),(5.8,.8),(5.2,1.5),(4.5,1.5),(4.5,.4)],l,20,tol=.6)
  with part('lamp',0):turn('l','lens',[(4.5,.4),(4.5,3.2),(3.6,4.8),(1.8,5.7),(0,5.9)],l,16,tol=.5,dens=1.6)
  for i,(x,y) in enumerate(((-105,-21.6),(105,-21.6),(-105,21.6),(105,21.6))):screw(f'plate_screw{i}',FU.at(x,y,1.0,23+41*i),2.7,1.1,'blackscrew')
 else:
  with part('lamp',1):turn('l','lens',[(5,0),(4,5),(0,5.6)],l,12,tol=2.)
 with part('service',1,face=FU.z):q=box(26,33)[:-1];pol('s_top','service',FU.at(158.,3,.3,-2.5)(q[:,0],q[:,1],0),q,dens=2.2)
def rear():
 if lod<3:
  with part('rear_plate',2):plate('r','foil',rr(118,64,2.4,2 if lod<1 else 0),.7 if lod<2 else .5,BF.at(-113,62,-.1),0,dens=2.)
 f=Fr((120,YB,46),(1,0,0),(0,0,1))
 if lod<1:
  with part('relief',0):turn('r',RB,[(11,-.4),(11,2.),(10,2.8),(8.,3.)]+[q for i in range(6) for q in((7.4-.45*i,4.+4*i),(7.4-.45*i,6.4+4*i),(5.6-.2*i,6.6+4*i),(5.6-.2*i,7.8+4*i))]+[(4.6,28.4),(3.4,28.6)],f,16,tol=.5)
 else:
  with part('relief',3):turn('r',RB,[(11,0),(11,2.6),(7,3),(4.6,28.4),(3.4,28.6)] if lod<2 else [(9,0),(3.5,42),(0,42)],f,12,tol=1.5)
 if lod>1:return
 with part('cord',1):along('c',RB,ring(7,7,3.49,(3,1)[lod]),[f(0,0,26),f(0,-.6,34),f(0,-2.6,42)],(1,0,0),caps=True,tol=.6,least=(2,6))
def model():
 case();tray();lid();hinges();front();rear()
