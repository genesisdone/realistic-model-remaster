"""The office chair. Millimetres, origin on the floor under the column, x right, front is -y, z up.
Main sizes and outlines follow the old game model; parts follow photographed office chairs of the 1970s."""
from math import sin,cos,pi,radians,tan,atan2,hypot
import numpy as np
G=lambda x,y,a,b:np.exp(-(x/a)**2-(y/b)**2)
SEAT=rounded([(214,-193),(256,-137),(211,195),(-211,195),(-256,-137),(-214,-193)],[26,26,34,34,26,26],8)
BACK=rounded([(118,0),(150,170),(139,213),(-139,213),(-150,170),(-118,0)],[18,24,16,16,24,18],7)
_corners,_island=corners,island
def corners(L,least=40.):
 "Cuts at the real corners; a loop that already starts in a corner needs no second cut there."
 n=len(L)-1;return [i for i in _corners(L,least) if 6<i<n-6]
def from_corner(L,k=0):
 "Same loop, but starting in the middle of a corner, so the texture never joins in the middle of a flat side."
 q=np.asarray(L)[:-1];i=_corners(L)[k];q=np.roll(q,-i,0);return np.vstack([q,q[:1]])
def ringc(w,h,r,n=8,c=1):
 "Rounded rectangle that starts in the middle of corner c (0 lower right, 1 upper right, 2 upper left, 3 lower left)."
 q=ring(w,h,r,n)[:-1];q=np.roll(q,-(1+c*(n+1)+n//2),0);return np.vstack([q,q[:1]])
def island(name,w,h,kind,grain,dens,mat):
 "Sharper texture on the enamel people look at, less on what only shows as darkness."
 key=cur['share']+'/'+name
 if kind=='dark':dens=min(dens,.95)
 if kind=='enamel' and key.startswith(('back_shell','shell_rib','dimple')):dens*=1.75
 elif kind=='enamel' and key.startswith(('seat_pan','pan_rib')):dens*=1.3
 return _island(name,w,h,kind,grain,dens,mat)
SEAT,BACK=from_corner(SEAT,2),from_corner(BACK,1)
FINE={};PLEAT=[]
def fine(name,P,uv):
 "Keeps the exact smooth surface of a flat-laid sheet, so paint.py can put its true direction into the normal map."
 if lod==0 and cur['share']==cur['name']:FINE[cur['share']+'/'+name]=(np.asarray(P,'f'),np.asarray(uv,'f'))
def folds(L,seed,corner,edge,extra=()):
 """List of creases in a stretched cover: (x, y, direction, length, half width, depth, bend). Gathers fan out of every corner,
 short puckers stand along the seam, extra ones are sitting creases."""
 g=np.random.default_rng(seed);q=np.asarray(L)[:-1];d=np.roll(q,-1,0)-q;l=np.linalg.norm(d,axis=1);at=np.concatenate([[0],l.cumsum()]);mid=q.mean(0)*[.6,1];o=[]
 def on(t):i=min(len(l)-1,np.searchsorted(at,t%at[-1],'right')-1);k=(t%at[-1]-at[i])/max(l[i],1e-6);e=d[i]/max(l[i],1e-6);n=np.array([-e[1],e[0]]);n=n if n@(mid-q[i])>0 else -n;return q[i]+d[i]*k,n
 for c in sorted(set([0]+list(corners(L)))):
  if seed==11: # sewn pleat in every corner of the seat cover
   v=mid-q[c];v/=np.linalg.norm(v);o.append((*(q[c]+v*7),np.arctan2(v[1],v[0]),52,1.3,2.3,0.));PLEAT.append((*q[c],*v))
  for k in range(corner[0]):
   p,n=on(at[c]+(k-(corner[0]-1)/2)*corner[1]*g.uniform(.8,1.2));v=mid-q[c];v/=np.linalg.norm(v);w=unit(.45*n+.75*v+g.normal(0,.10,2));o.append((*(p+n*g.uniform(3,6)),np.arctan2(w[1],w[0]),corner[2]*g.uniform(.55,1.25),g.uniform(1.8,3.0),corner[3]*g.uniform(.6,1.2),g.normal(0,.003)))
 t=0.
 while t<at[-1]:
  t+=g.uniform(*edge[0]);p,n=on(t);a=np.arctan2(n[1],n[0])+g.normal(0,.32);o.append((*(p+n*2.5),a,g.uniform(*edge[1]),g.uniform(1.3,2.4),edge[2]*g.uniform(.4,1.2),g.normal(0,.008)))
 return o+list(extra)
def creased(x,y,F_,deep=0.):
 "Height change by all folds deeper than `deep`: a soft valley with a small swell beside it, fading out along its length."
 z=np.zeros(np.shape(x))
 for x0,y0,a,l,w,d,b in F_:
  if d<deep:continue
  t=(x-x0)*cos(a)+(y-y0)*sin(a);n=-(x-x0)*sin(a)+(y-y0)*cos(a)-b*t*t;k=np.clip(t/l,0,1);e=np.clip(t/(.12*l)+.6,0,1)*(1-k)**.8*(t>-.1*l);z=z+e*d*(-np.exp(-(n/w)**2)+.38*np.exp(-((np.abs(n)-2.3*w)/(1.3*w))**2))
 return z
def cushion(name,L,fr,z0,rise,roll,shape,nu=64,nv=56,tol=1.,dens=1.,F_=(),deep=1.5):
 """Padded skin. The mesh carries the padding and the deep folds; the exact skin with every crease goes to the normal map."""
 ends=lambda n:.5-.5*np.cos(np.linspace(0,pi,n+1));lo,hi=L[:,1].min(),L[:,1].max()
 def grid(nu,nv,deep):
  y=lo+(hi-lo)*(.72*ends(nv)+.28*np.linspace(0,1,nv+1));y[0]+=1e-4;y[-1]-=1e-4;ch=chords(L,y);u=.8*ends(nu)+.2*np.linspace(0,1,nu+1);x=ch[:,:1]+(ch[:,1:]-ch[:,:1])*u;p=np.stack([x,np.repeat(y[:,None],nu+1,1)],-1)
  g,out=edge_gap(L,p,True);k=np.clip(g/roll,0,1);a=np.linspace(0,1,80);zz=np.hypot(np.diff(a)*roll,rise*np.diff(np.sqrt(1-(1-a)**2)));more=np.concatenate([(zz-np.diff(a)*roll)[::-1].cumsum()[::-1],[0]]);uv=p+out*np.interp(k,a,more)[...,None]
  z=z0+rise*np.sqrt(1-(1-k)**2)+(shape(x,p[...,1],g)+creased(x,p[...,1],F_,deep))*(lambda t:t*t*t*(t*(6*t-15)+10))(np.clip((g+roll*.15)/(roll*1.75),0,1));return p,z,fr(x,p[...,1],z),uv
 p,z,P,uv=grid(nu,nv,deep)
 with part(name):
  r,c=sheet('skin','vinyl',P,'Vinyl',tol,'u',dens,(5,5),flat=uv)
  if lod==0:q=grid(nu*6,nv*6,0.);fine('skin',q[2],q[3]-uv.reshape(-1,2).min(0))
  B=[(0,j) for j in c]+[(i,nu) for i in r[1:]]+[(nv,j) for j in c[::-1][1:]]+[(i,0) for i in r[::-1][1:-1]];q=np.array([p[b] for b in B]);w=np.array([P[b] for b in B]);poly('back','dark',w,q) if lod>1 else island('back',*np.ptp(q,0),'dark','u',1.,'Frame') # only the coarse levels can show the underside
 return p,z
LEAN=.0749;B=Fr((0,290,841),(1,0,0),(0,LEAN,1)) # back pad: a across, b up, c toward the sitter
R=lambda a,b,c=0:Fr(B(a,b,-c),(-1,0,0),B.y) # same place looking out of the rear
down=lambda x,y,z:Fr((x,y,z),(1,0,0),(0,-1,0))
def bead(name,path,r=2.2,kind='weld',upto=0,right=(0,0,1)):
 with part(name,upto):along('b',kind,ring(2*r,2*r,r*.98,2),path,right,caps=np.linalg.norm(np.array(path[0])-np.array(path[-1]))>.01,least=(2,4),tol=1.6)
def ellipse(w,h,n):t=np.linspace(0,2*pi,n+1);return np.stack([w/2*np.cos(t),h/2*np.sin(t)],1)
def loop(fr,L):return fr(L[:,0],L[:,1],0*L[:,0])
def welt(name,L,fr,z,r,upto=1):
 """Covered cord round an outline."""
 q=inset(L,.6);keep=thin(np.array([q]).transpose(1,0,2)*1.,(.45,1.2,3,8)[lod]);q=q[keep];n=len(q)-1;P=[]
 for i in range(n+1):
  a,b=q[(i-1)%n],q[(i+1)%n];t=unit(b-a);o=np.array([t[1],-t[0]])
  w=np.append(np.radians(np.linspace(-100,200,11)),radians(260)) if lod==0 else np.linspace(0,2*pi,5);P.append(fr(q[i%n][0]+o[0]*r*np.cos(w),q[i%n][1]+o[1]*r*np.cos(w),z+r*np.sin(w)))
 with part(name,upto):sheet('cord','vinyl',np.array(P),'Vinyl',.05 if lod==0 else .3,'v',.8,(n+1,12 if lod==0 else 5))
def press(name,path,right,w,h,kind='enamel',upto=0):
 "Soft rib pressed into sheet metal: low round crown that runs out to nothing at both ends."
 t=np.linspace(0,pi,7);sec=np.array([(w/2*cos(a),h*sin(a)**1.4-.15) for a in t]+[(w/2,-.15)]);n=len(path)-1
 path=np.array(path);l=np.linalg.norm(path[-1]-path[0]);d=np.array([0,.02,.08,.2,.4,.7,1.])*w*.62;d=np.concatenate([d,l-d[::-1]]);path=path[0]+(path[-1]-path[0])*(d/l)[:,None];n=len(path)-1
 def fade(i,q):e=min(1,min(d[i],l-d[i])/(w*.62));return np.array(q)*[max(.04,np.sqrt(max(0,1-(1-e)**2))),max(.02,sin(pi*e/2)**1.3)]
 with part(name,upto):along('r',kind,sec,np.array(path),right,scale=fade,grain='v',least=(7,6),tol=.6)
def channel(name,L,zt,zb,t=2.2,upto=2):
 "Pressed arm: flat web against the pan at zt with one folded flange running right round it down to zb."
 with part(name,upto):
  if lod>1:q=L[thin(L[:,None]*1.,TOL[lod]*.6)][:-1];top,bot=[np.column_stack([q,np.full(len(q),z)]) for z in(zt,zb)];poly('top','dark',top,q);poly('web','enamel',bot,q);c=np.vstack([q,q[:1]]);sheet('wall','enamel',np.array([np.column_stack([c,np.full(len(c),z)]) for z in(zt,zb)]),tol=.01);return
  K=[(0,zt),(0,zb+.8),(.6,zb),(t-.6,zb),(t,zb+.6),(t,zt-4.6),(t+1.4,zt-3.2)];_,c=sheet('wall','enamel',np.array([np.column_stack([inset(L,i) if i else L,np.full(len(L),z)]) for i,z in K]),tol=.55,least=(5 if lod else 7,6));q=inset(L,t+1.4)[c[:-1]];poly('web','enamel',np.column_stack([q,np.full(len(q),zt-3.2)]),q);q=L[c[:-1]];poly('top','dark',np.column_stack([q,np.full(len(q),zt)]),q)
# seat ---------------------------------------------------------------------------------------------------------
def seat():
 def top(x,y,g):
  c=np.clip(1-(x/250)**2,0,1)*np.clip(1-(y/200)**2,0,1);return 32*c**.95-9.*(G(x-92,y+62,58,104)+G(x+90,y+56,58,108))-7.5*G(x-6,y-62,118,58)
 L=inset(SEAT,3.4);sit=[(-150,-104,.50,84,3.4,1.25,.0016),(150,-100,2.60,80,3.4,1.15,-.0016),(-122,96,-.46,86,3.8,1.05,.0013),(120,100,3.62,90,3.8,1.05,-.0013),(-66,-24,.07,66,4.2,.75,.0012),(34,22,-.14,84,4.2,.8,-.0011)]
 cushion('seat_cushion',L,W,574,9,26,top,64,56,2.8,1.,folds(L,11,(6,9.,72,2.7),((9,26),(12,34),1.15),sit),99)
 q=[(0,556),(-.9,561),(-1.1,566),(-.4,571),(1.2,574.4)]
 with part('seat_boxing'):
  sheet('wall','vinyl',np.array([loop(W.at(0,0,z),inset(L,i)) for i,z in q]),'Vinyl',1.4,'u')
  l=inset(L,1.2);q=l[thin(np.array([l]).transpose(1,0,2),TOL[lod])][:-1]
  if lod==3:poly('lid','dark',W(q[:,0],q[:,1],574.4),q,dens=.1)
  if not lod:island('lid',*np.ptp(q,0),'dark','u',.1,'Frame')
 welt('seat_welt',L,W,574.2,3.1)
 holes=[circle(4.6,x,y,14) for x,y in((-150,-60),(150,-60),(0,-172),(-120,130),(120,130))]
 tray('seat_pan',SEAT,W,516,561,'pan','enamel',2.2,7,holes)
 for i,x in enumerate((-213,213)):press(f'pan_rib{i}',[W(x,-96+190*k,516.1) for k in np.linspace(0,1,11)],(1,0,0),11,1.9)
 press('pan_rib2',[W(0,40+80*k,516.1) for k in np.linspace(0,1,9)],(1,0,0),11,1.9)
 for i,(x,y) in enumerate(((-196,-150),(196,-150),(-226,-20),(226,-20),(-184,160),(184,160))):screw(f'pan_screw{i}',down(x,y,516.1),3.6,1.5)
 with part('label',2):plate('l','paper',rounded([(39,-20.5),(39,20.5),(-39,20.5),(-39,-20.5)],[4]*4,4),.25,down(156,-112,516.05).at(turn=-.8),0,dens=2.4)
 with part('tag',2):plate('l','paper',rounded([(42,-15),(42,15),(-42,15),(-42,-15)],[1.5]*4,2),.25,down(-154,-114,516.05).at(turn=1.6),0,dens=2.4)
# back ---------------------------------------------------------------------------------------------------------
def back():
 def face(x,y,g):
  b=y-104;c=np.clip(1-(x/150)**2,0,1)*np.clip(1-(b/108)**2,0,1);return 20.5*c**.8+4*(x/150)**2*np.clip(g/40,0,1)-4.4*G(x,b+50,130,22)
 L=inset(BACK,5.4);lean=[(-62,150,-.10,104,3.4,1.0,.0011),(6,66,.12,84,3.8,.95,-.0011),(-70,84,.35,46,3.2,.7,.0016)]
 cushion('back_cushion',L,B,27,13,15,face,48,40,2.5,1.15,folds(L,23,(5,7.,46,2.1),((8,22),(9,24),.95),lean),99)
 CS=((-96,20),(96,20),(-116,190),(116,190));tray('back_shell',BACK,B,0,36,'pan','enamel',5.2,8,[circle(6.6,x,b,14) for x,b in CS],26)
 for i,x in enumerate((-72,72)):press(f'shell_rib{i}',[R(x,30+126*k,0)(0,0,0) for k in np.linspace(0,1,13)],-R(0,0).x,13,2.1)
 for i,(x,b) in enumerate(CS): # screws sit in small pressed dimples
  with part(f'dimple{i}',1,False):
   K_=[(6.6,0),(5.6,-.45),(4.1,-1.08)];_,k=sheet('d','enamel',np.array([(lambda e:R(x,b)(e[:,0],e[:,1],z_))(circle(r_,n=14)) for r_,z_ in K_]),tol=1,rows=range(3),least=(3,6),flat=np.array([circle(r_,n=14) for r_,_ in K_]));e=circle(4.1,n=14)[k[:-1]];poly('d_end','enamel',R(x,b)(e[:,0],e[:,1],-1.08),e)
  screw(f'corner_screw{i}',R(x,b,-1.05),3.3,1.5)
 # name card holder above the end of the post
 h=R(0,197)
 with part('holder',1):plate('p','black',rounded([(38,-9.5),(38,9.5),(-38,9.5),(-38,-9.5)],[9]*4,7),1.2,h,.35,tol=.5)
 with part('holder_frame',0):plate('f','black',ring(56,12,1.7,4),1.3,h.at(0,0,1.1),.35,[ring(48,7.4,1.1,3)],tol=.25)
 with part('holder_card',0):plate('c','paper',ring(50,8.4,.5,1),.3,h.at(0,0,1.15),0,dens=2)
 for i,x in enumerate((-32.6,32.6)):
  with part(f'holder_rivet{i}',0):turn('r','zinc',[(2.9,-.2),(2.9,.8),(2.4,1.25),(1.8,1.05),(1.3,.35),(0,.3)],h.at(x,0,1.2),12)
def post():
 y0=304;z0=494;r=36;up=unit(A(0,LEAN,1));cy=y0+LEAN*(z0-841);t=r*tan(atan2(1,LEAN)/2);c=A(0,cy-t,z0+r);th=atan2(up[2],up[1]);q=[(0,42,z0),(0,120,z0),(0,cy-t,z0)]+[tuple(c+r*A(0,sin(a),-cos(a))) for a in np.linspace(0,th,13)[1:]]
 top=[(0,y0+LEAN*(z-841),z) for z in(640,760,880)]+[(0,y0+LEAN*(1024-10+10*sin(a)-841),1024-10+10*sin(a)) for a in np.linspace(0,pi/2,6)];n=len(q)+len(top);k=n-6
 def cut(i,s):s=np.array(s);w=28-(10-10*cos((i-k)/5*pi/2)) if i>=k else 28;s[:,0]*=w/28;return s
 with part('post'):along('bar','steel',ringc(56,8,1.6,3,0),q+top,(1,0,0),scale=cut,least=(4,4))
 # bracket: two folded sides, a slotted back plate and two ears screwed to the shell
 b0,b1=31,103;m=(b0+b1)/2
 Q=lambda x,b,c:B(x,b,-np.asarray(c,float));t4=np.linspace(0,pi/2,4 if lod<1 else 2)
 with part('bracket',2): # one folded sheet: ears, bends, sides and slotted back share their edges, so no joint can show
  O_=[(36,2.6)]+[(34.4-3.2*sin(a)+.0,5.8-3.2*cos(a)) for a in t4]+[(31.2-3.2*(1-cos(a)),18.+3.2*sin(a)) for a in t4]+[(27,21.2)];N_=[(36,.1)]+[(30.2-1.6*sin(a),1.7-1.6*cos(a)) for a in t4]+[(28.6-1.6*(1-cos(a)),17.+1.6*sin(a)) for a in t4]+[(26.9999,18.6)];N_[-1]=(27,18.6)
  for s in(-1,1):
   n_='LR'[s>0];q=[]
   for nm,l in(('out',O_),('in',N_)):l=np.array(l)*[s,1];_,c=sheet(nm+n_,'bracket',np.array([Q(l[:,0],b,l[:,1]) for b in(b0,b1)]),tol=.3,rows=[0,1]);q.append(l[c])
   e=np.vstack([q[0],q[1][::-1]])
   for b in(b0,b1):poly(f'cap{n_}{b}','bracket',Q(e[:,0],b,e[:,1]),e)
   a_=np.linspace(0,pi/2,6 if lod<1 else 3);E=np.array([(36,b0)]+[(48+8*sin(a),b0+8-8*cos(a)) for a in a_]+[(48+8*cos(a),b1-8+8*sin(a)) for a in a_]+[(36,b1)])*[s,1]
   for nm,c_ in(('ear',2.6),('earback',.1)):poly(nm+n_,'bracket',Q(E[:,0],E[:,1],c_),E)
   sheet('rim'+n_,'bracket',np.array([Q(E[:,0],E[:,1],c_) for c_ in(2.6,.1)]),tol=.01,rows=[0,1],grain='u')
  r_=np.array([(27,b0),(27,b1),(-27,b1),(-27,b0)],float);h=ring(9,58,4.4,4)+[0,m];H=[]
  if lod<2:_,k=sheet('slot','bracket',np.array([Q(h[:,0],h[:,1],c_) for c_ in(21.2,18.6)]),tol=.5,rows=[0,1],grain='u',least=(2,5));H=h[k[:-1]]
  for nm,c_ in(('face',21.2),('faceback',18.6)):poly(nm,'bracket',Q(r_[:,0],r_[:,1],c_),r_,[(Q(H[:,0],H[:,1],c_),H)] if lod<2 else [])
  for b in(b0,b1):sheet(f'edge{b}','bracket',np.array([Q(A(-27,27),b,c_) for c_ in(21.2,18.6)]),grain='u')
 for s in(-1,1):
  for j,d in enumerate((-19,19)):screw(f'ear_screw{s}_{j}',R(s*45,m+d,2.6),4.5,2.6)
 k=R(0,m,21.2);N=40
 with part('knob_washer',0):turn('w','zinc',[(0,0),(12.5,0),(12.5,1.4),(11.8,1.7),(0,1.7)],k,26)
 with part('knob',2):turn('k','plastic',[(9,1.7),(9.6,8.4),(11.4,11.4),(14,12.6),(19.4,13),(21.4,14),(22.2,16),(22.4,20),(21.9,23),(20.4,25),(17.6,26.1),(13,26.8),(7,27.4),(0,27.6)],k,40,least=10,shape=lambda t,r:1-.10*min(1,max(0,(r-13)/7))*(.5-.5*cos(10*t))**1.6,tol=1.4)
# arms ---------------------------------------------------------------------------------------------------------
def arms():
 z=498.5;p=[(-283.5,13,703),(-283.5,13,z),(283.5,13,z),(283.5,13,703)]
 with part('arm_bar'):along('tube','steel',ringc(28,25,3,3,1),p,(0,1,0),least=(4,5))
 for s in(-1,1):
  n='R' if s>0 else 'L';a=6.2*s;F_=Fr((s*284.5,9,0),(1,0,0),(0,1,0)).at(turn=a) # pads stand further apart at the front
  with part(f'arm_plate{n}',2):plate('p','steel',rounded([(22,-46),(22,46),(-22,46),(-22,-46)],[5]*4,3),4,F_.at(0,4,702.8),.7)
  O=from_corner(rounded([(36,-180.5),(36,180.5),(-36,180.5),(-36,-180.5)],[15]*4,8));tray(f'arm_tray{n}',O,F_.at(0,0,706.6),0,22.5,'pan',None,1.8,3.4,(),6,'u')
  def top(x,y,g,s=s):v=np.clip(1-(x/36)**2,0,1)*np.clip(1-(np.abs(y)/186)**4,0,1);ay=np.abs(y);w=np.clip(1-(x/34)**4,0,1);return 10.*v**.75-5.4*G(x,y-70,27,54)-1.7*np.exp(-((ay-161)/2.2)**2)*w+.8*np.exp(-((ay-154)/4.5)**2)*w
  L=inset(O,2.6);use=[(-22,20,.5,44,1.9,1.,.002),(18,96,2.6,40,1.9,1.,-.002),(-18,60,-.4,42,1.8,.9,.002),(20,-40,2.3,38,1.8,.9,.002),(-20,-96,.9,36,1.8,.9,-.002)]+[(i*27,j*163,atan2(j*14,-i*7),21,1.9,2.2,0) for i in(-1,1) for j in(-1,1)]+[(i*14,j*163,j*pi/2+i*.35,15,1.5,1.2,0) for i in(-1,1) for j in(-1,1)]
  cushion(f'arm_pad{n}',L,F_.at(0,0,706.6),16.5,15.5,13,top,20,56,1.6,1.1,folds(L,31+s,(3,5.,15,1.1),((10,30),(6,13),.6),use),99)
  for j,d in enumerate((-34,34)):f=F_.at(0,4+d,702.8);screw(f'arm_screw{n}{j}',Fr(f.o,f.x,-f.y),5.2,3)
  for j,x in enumerate((112,158)):bolt(f'bar_bolt{n}{j}',down(s*x,13,486),13,5.5,upto=1)
  with part(f'spacer{n}',2):plate('s','steel',ring(74,24,3,2),5.4,W.at(s*135,13,510.8),.4)
# mechanism ----------------------------------------------------------------------------------------------------
def tilt():
 with part('housing',3): # folded channel, open below, with rolled lower edges
  q=[(0,-12.5),(44,-12.5),(46.8,-11.6),(48,-9),(48,11.6),(47.4,12.4),(46,12.4),(45.3,11.6),(45.3,-8.4),(44,-9.8),(0,-9.8)];q=np.array(q+[(-a,b) for a,b in q[::-1]][1:]);along('box','enamel',q if lod<2 else ring(96,25,.01,1),[(0,-84,473.8),(0,72,473.8)],(1,0,0),least=(2,5))
  if lod<2: # end plate at the front carries the spring rod
   e=ring(90,21,.01,1);loops_=np.array([[(a,y,474.6-b*.98) for a,b in e] for y in(-83,-80.5)]);sheet('front','enamel',loops_,least=(2,5));[poly(f'front{m}','enamel',loops_[m][:-1],e[:-1]) for m in(0,1)]
 with part('sleeve',2):
  o=ringc(63,15,2.4,3,1);i=ring(57.2,9.2,1.4,3)[:-1];k=len(o)-1;ys=(34,124);f=[Fr((0,y,494),(1,0,0),(0,0,1)) for y in ys] # tube the post slides in
  sheet('out','enamel',np.array([q(o[:,0],o[:,1]) for q in f]),grain='v');j=np.vstack([i,i[:1]]);sheet('in','dark',np.array([q(j[:,0],j[:,1]) for q in f]),dens=.9)
  for n_,q in zip('ab',f):poly('end'+n_,'enamel',q(o[:-1,0],o[:-1,1]),o[:-1],[(q(i[:,0],i[:,1]),i)])
 for s in(-1,1):bead(f'sleeve_weld{s}',[(s*31.6,36,487.4),(s*31.6,54,487.2),(s*31.6,71,487.4)],2.)
 with part('shaft',1):turn('s','zinc',[(0,-62.6),(3.4,-63.2),(5.4,-64),(7,-62.8),(7,62.8),(5.4,64),(3.4,63.2),(0,62.6)],Fr((0,-54,474),(0,1,0),(0,0,1)),20,shape=lambda t,r:1+(.13*cos(5*t) if r<6 else 0))
 for s in(-1,1):
  for j,(y,z) in enumerate(((-18,474),(14,480),(46,470))):rivet(f'side_rivet{s}{j}',Fr((s*48,y,z),(0,s,0),(0,0,1)),6.6,4.4)
  # mounting arm: one pressed channel from its single bolt back along the housing; its inner flange runs on down as the pivot ear
  with part(f'arm_ear{s}',1):plate('e','enamel',rounded([(15,-15),(17,36.5),(-21,36.5),(-15,-15)],[13,4,4,13],6),3,Fr((s*(49.6 if s>0 else 52.6),-54,474),(0,1,0),(0,0,1)),.5)
  L=rounded([(49.2,-.4),(49.2,-76),(81.,-162.6),(107.2,-153.6),(77.4,-72),(77.4,-.4)],[3,60,13.2,13.2,60,3],6)*[s,1];channel(f'mount_arm{s}',from_corner(L),515.9,505.6)
  k=down(s*90.2,-145.6,512.7)
  with part(f'pan_star{s}',0):turn('w','zinc',[(0,-.4),(9.2,-.4),(9.2,.5),(8.6,.9),(0,.9)],k,24,shape=lambda t,r:1+(.05*cos(12*t) if r>8 else 0))
  bolt(f'pan_bolt{s}',k.at(0,0,.9),13,5.5,False)
 # tilt spring in front of the housing
 S=Fr((0,-84,474),(1,0,0),(0,0,1)) # third direction points to the front
 with part('spring_rod',1):turn('r','zinc',[(5,-1),(5,64.4),(4,65.8),(0,65.8)],S,16,tol=.5,dens=1.5)
 if lod<2:
  t=np.linspace(0,1,(5 if lod==0 else 4)*(15 if lod==0 else 14)+1);w=t*2*pi*5;z=4+t*32+0*t;P=S(14*np.cos(w),14*np.sin(w),z);rad=np.stack([S.x*cos(a)+S.y*sin(a) for a in w])
  with part('spring'):along('coil','zinc',circle(2,n=10 if lod==0 else 12),P,rad,least=(69 if lod==0 else 33,(11 if lod==0 else 4)),tol=(.01 if lod==0 else 1.2))
 with part('spring_solid',3):
  if lod>1:turn('c','zinc',[(0,0),(15.5,1),(15.5,38),(0,39)],S,12)
 with part('spring_cup',1):turn('c','zinc',[(5.2,37.6),(17.2,37.2),(18.4,36),(19,36.8),(18.4,39.6),(5.2,40.2)],S,28)
 with part('hand_nut',2):
  turn('n','enamel',[(4.9,40.4),(11,40.6),(11.4,48),(9.6,51.6),(4.9,52)],S,20,cap=True)
 for s in(-1,1):
  with part(f'nut_wing{s}',1): # rounded cast lobes, swept a little forward
   along('w','enamel',ellipse(11.4,6.6,10)[::1],[S(s*a,b,c) for a,b,c in((8,0,46.4),(13,0,46.6),(18.5,-.4,47.4),(23.4,-1.4,49.4),(26.2,-2.2,51.),(27.3,-2.6,51.9))],S.y,scale=lambda i,q:np.array(q)*(.92,.94,1.08,1.05,.72,.3)[i],least=(5,(11 if lod<1 else 6)),tol=(.4 if lod<1 else 1.))
 # clamp knob under the sleeve
 k=down(0,100,486.8)
 with part('clamp_boss',1):turn('b','enamel',[(11,-.4),(11,5),(9.6,6.4),(4.2,6.4)],k,20)
 with part('clamp_stud',1):turn('s','zinc',[(4.2,5),(4.2,23),(3.4,24),(0,24)],k,14,tol=.5,dens=1.5)
 with part('clamp_knob',2):turn('c','zinc',[(4.2,17.4),(12,16.8),(16.6,17.6),(19,20.2),(19.3,26.6),(18.1,26.6),(17.6,21),(15.8,19.2),(4.2,19)],k,40,least=8,cap=True,shape=lambda t,r:1-.09*min(1,max(0,(r-14)/4))*(.5-.5*cos(8*t))**1.5,tol=1.3)
# base ---------------------------------------------------------------------------------------------------------
LEGS=(90,162,234,306,18);RAD=269
def base():
 with part('column'):turn('tube','steel',[(37,440),(37,447),(39.4,449),(42,446.4),(42,410),(41.1,409),(41.1,406.4),(42,405.4),(42,300),(42,181.8),(43.2,180.6),(43.4,179.),(42,172)],W,44,least=7)
 with part('column_cap',1):turn('cap','zinc',[(14,455.6),(20,455.4),(30,453.6),(39,450.8),(44.6,447.8),(46,446),(45.6,444.8),(43,445.2),(43,446.6),(41.8,446.8)],W,44)
 with part('stem',2):turn('s','zinc',[(13,446),(13,455.4),(16.4,455.5),(16.4,457.8),(13,458),(13,484)],W,24,tol=1,dens=2.2) # rides on a thrust washer in the column cap
 with part('stem_boss',1):turn('b','enamel',[(13.2,466),(17.6,466),(19,467.2),(19,483.9)],W,28)
 with part('boss_weld',0):turn('w','weld',[(19,479.6),(20.6,480.2),(22.4,482),(22.9,483.9)],W,28)
 casting()
 with part('stem_end',1):turn('e','zinc',[(14,136),(14,114),(12.6,111.4),(9,109.4),(0,108.6)],W,28,dens=1.8)
 for i,a in enumerate(LEGS):
  t=radians(a);u=A(cos(t),sin(t),0);side=A(-sin(t),cos(t),0);caster(i,Fr((u[0]*RAD,u[1]*RAD,0),u,side).at(turn=(25,140,205,300,80)[i]-a),'A' if i in(0,2,3) else 'B')
def relax(P,turns=60):
 "Lay a curved grid flat with as little stretch as possible (as-rigid-as-possible)."
 h,w=P.shape[:2];q=P.reshape(-1,3);n=h*w;I=np.arange(n).reshape(h,w);a,b,c,d=(I[:-1,:-1],I[:-1,1:],I[1:,1:],I[1:,:-1]);T=np.concatenate([np.stack(k,-1).reshape(-1,3) for k in((a,b,c),(a,c,d),(a,b,d),(b,c,d))])
 e1,e2=q[T[:,1]]-q[T[:,0]],q[T[:,2]]-q[T[:,0]];z=np.linalg.norm(np.cross(e1,e2),axis=1);k=z>1e-3;T,e1,e2,z=T[k],e1[k],e2[k],z[k];l=np.linalg.norm(e1,axis=1);X=np.zeros((len(T),3,2));X[:,1,0]=l;X[:,2,0]=(e1*e2).sum(1)/l;X[:,2,1]=z/l
 L=np.zeros((n,n));C=[]
 for i in range(3):
  j,o=(i+1)%3,(i+2)%3;u,v=X[:,i]-X[:,o],X[:,j]-X[:,o];ct=np.clip((u*v).sum(1)/z,.05,8.);C.append((i,j,ct));np.add.at(L,(T[:,i],T[:,i]),ct);np.add.at(L,(T[:,j],T[:,j]),ct);np.add.at(L,(T[:,i],T[:,j]),-ct);np.add.at(L,(T[:,j],T[:,i]),-ct)
 x=np.concatenate([np.zeros((h,1)),np.linalg.norm(np.diff(P,axis=1),axis=2).cumsum(1)],1);x=x-x[:,-1:]/2;y=np.concatenate([[0],np.linalg.norm(np.diff(P,axis=0),axis=2).mean(1).cumsum()]);U=np.stack([x.ravel(),np.repeat(y,w)],1);inv=np.linalg.inv(L+np.eye(n)*1e-6)
 for _ in range(turns):
  S=sum(ct[:,None,None]*np.einsum('ni,nj->nij',U[T[:,i]]-U[T[:,j]],X[:,i]-X[:,j]) for i,j,ct in C);u,_,v=np.linalg.svd(S);u[:,:,1]*=np.sign(np.linalg.det(u@v))[:,None];R=u@v;B=np.zeros((n,2))
  for i,j,ct in C:t=ct[:,None]*np.einsum('nij,nj->ni',R,X[:,i]-X[:,j]);np.add.at(B,T[:,i],t);np.add.at(B,T[:,j],-t)
  U=inv@(B+1e-6*U)
 return U.reshape(h,w,2)
def soften(P,Kv,C5,turns=70):
 "Evens out the fillets between the legs. Points only move square to the surface; across a valley the next leg is the mirror image."
 P=P.copy();n=np.array([-sin(C5),cos(C5),0]);m=np.array([-sin(C5),-cos(C5),0]);hub=slice(4,Kv)
 for _ in range(turns):
  Q=np.empty((len(P),P.shape[1]+2,3));Q[:,1:-1]=P;a=P[:,1];b=P[:,-2];Q[:,0]=a-2*(a@m)[:,None]*m;Q[:,-1]=b-2*(b@n)[:,None]*n
  U,V=Q[1:-1,2:]-Q[1:-1,:-2],Q[2:,1:-1]-Q[:-2,1:-1];N=np.cross(U,V);N/=np.maximum(np.linalg.norm(N,axis=2,keepdims=True),1e-9)
  du,dv=np.linalg.norm(U,axis=2),np.linalg.norm(V,axis=2);w=(1/np.maximum(du,1)**2,1/np.maximum(dv,1)**2);D_=(w[0][...,None]*((Q[1:-1,2:]+Q[1:-1,:-2])/2-P[1:-1])+w[1][...,None]*((Q[2:,1:-1]+Q[:-2,1:-1])/2-P[1:-1]))/(w[0]+w[1])[...,None]
  M=(D_*N).sum(2,keepdims=True)*N*.5;k=np.zeros((len(P)-2,P.shape[1],1));k[3:Kv-1]=1;k[Kv-1:Kv+2,1:-1]=(np.array([.8,.5,.25])[:,None,None]);P[1:-1]+=M*k
 return P
def dense(P,k=5):
 "Smooth finer copy of a grid."
 def C(Y,m):
  n=len(Y);M=np.eye(n);R_=np.zeros_like(Y);M[0,1]=M[-1,-2]=-1 # end curvature carries on, so no flat strip at the borders
  for i in range(1,n-1):M[i,i-1:i+2]=1,4,1;R_[i]=6*(Y[i+1]-2*Y[i]+Y[i-1])
  c=np.linalg.solve(M,R_.reshape(n,-1)).reshape(Y.shape);t=np.linspace(0,n-1,(n-1)*m+1);i=np.minimum(t.astype(int),n-2);u=(t-i).reshape((-1,)+(1,)*(Y.ndim-1));v=1-u
  return v*Y[i]+u*Y[i+1]+((v**3-v)*c[i]+(u**3-u)*c[i+1])/6
 P=np.asarray(P,float);return C(C(P,k).swapaxes(0,1),3).swapaxes(0,1)
def casting():
 """Hub and five hollow legs as one casting. Every leg is a skin from valley to valley, so the hub flows into the legs, and each tip
 turns down into its own caster socket. Rows run outward, columns run across from one lower edge over the ridge to the other."""
 C5=36*pi/180
 # ridge (r, z), lower edge (r, half width, z), how leg-like the row is, how closed the tip is
 K=[((41.4,179.6),(41.4,179.6),0),((46.2,179.5),(46.2,179.5),0),((47.4,178.2),(47.4,178.2),0),((47.9,174.8),(47.9,174.8),0)]
 K=[(c,(e[0]*cos(C5),e[0]*sin(C5),e[1]),h,0) for c,e,h in K]
 for c,(ro,z),h in(((52,171.6),(50.2,169.6),.05),((59,169.4),(53.2,164.4),.18),((70,166.8),(56,158),.40),((82,163.8),(58,150.6),.62),((94,160.6),(59,142),.80)):K.append((c,(ro*cos(C5),ro*sin(C5),z),h,0))
 K+=[((99.5,158.8),(51.8,31.4,140.8),.88,0),((108,155.8),(70,27.4,138.2),.92,0),((124,149.8),(92,23.6,132.4),1,0),((150,139.6),(130,20.4,121.6),1,0),((184,126),(172,17.6,108.2),1,0),((216,113.2),(208,15.2,95.6),1,0),((239,104),(235,13.8,85.6),1,.0),((251,98.8),(245.6,13.2,78.6),1,.16),((256.8,96.1),(248.8,12.8,75.4),1,.28),((262,92.8),(251.4,12.6,72.4),1,.42),((267.2,88.8),(252.9,12.6,69.8),1,.57),((271.4,84),(254,12.6,67.4),1,.72),((275.2,79.1),(254.7,12.7,65.4),1,.83),((278,73.6),(255.2,12.8,63.6),1,.93),((281.4,64.4),(255.4,13,61),1,1),((282.4,60),(255.6,13.4,60),1,1)]
 Kv,Kt,N=8,15,len(K)-1;w=np.linspace(-1,1,25);aw=np.abs(w)
 wide=np.interp(aw,[0,.13,.27,.42,.56,.68,.78,.88,1],[0,.23,.47,.70,.87,.965,1.0,1.005,1]);deep=np.interp(aw,[0,.13,.27,.42,.56,.68,.78,.88,1],[0,.012,.05,.13,.27,.43,.60,.79,1])
 def row(k):
  (rc,zc),(re,se,ze),h,q=K[k];ro=hypot(re,se);p=rc+(ro-rc)*w*w;hub=np.stack([p*np.cos(w*C5),p*np.sin(w*C5),zc+(ze-zc)*w*w],1)
  leg=np.stack([rc+(re-rc)*deep,np.sign(w)*wide*se,zc+(ze-zc)*deep],1);o=hub*(1-h)+leg*h
  if q:x=(rc+re)/2;f=(1-np.cos(pi*w))/2;cir=np.stack([rc+(re-rc)*f,(13.4 if k>14 else se)*np.sin(pi*w),zc+(ze-zc)*f],1);o=o*(1-q)+cir*q
  return o
 G_=soften(np.array([row(k) for k in range(N+1)]),Kv,C5);keep=([0,1,3,4,6,8,9,11,13,14,15,16,17,18,19,20,21,22,24],[0,2,3,5,7,8,9,11,13,15,18,20,22,24],[0,3,6,8,12,15,20,24],[0,8,15,24])[lod];flat_=relax(G_);low=[k for k in keep if Kv<=k<=Kt];tip=[k for k in keep if k>=Kt]
 # inside of the leg: 3.4 thick walls, a roof 5 under the skin, one stiffening rib
 iw=A(-1,-.99,-.9,-.10,-.07,.07,.10,.9,.99,1);roof=A(0,0,1,1,.2,.2,1,1,0,0)
 def under(k):
  e0,e1=G_[k][0],G_[k][-1];(rc,zc),(re,se,ze),h,q=K[k];t=3.4/max(se,1);f=np.where(np.abs(iw)>.95,np.sign(iw)*np.where(np.abs(iw)>.995,1,1-t),iw*(1-t)/.9*.94);d=roof*max(0,(zc-ze)-5.5)*(.70 if k==Kv else .8 if k==Kv+1 else .9 if k==Kv+2 else 1);j=np.clip(np.abs(iw),0,1)
  return np.stack([re+(rc-re)*d/max(1e-6,zc-ze)*.9*(0,.35,.8,1)[min(3,k-Kv)]+(0 if k>Kv else -(1-f*f)*(re-44)),f*abs(e1[1]),ze+d],1)
 if lod<2:
  f=under(Kv);zr=f[:,2].max();ir=np.abs(iw)<.2;yr=f[:,1];rv=hypot(f[0,0],f[0,1])-4.6
  def floor_(r_,out):
   q=np.where(np.abs(iw)>.95,out,r_);return np.stack([np.where(ir,np.sqrt(np.maximum(1,r_*r_-yr*yr)),q*np.cos(iw*C5)),np.where(ir,yr,q*np.sin(iw*C5)),np.where(np.abs(iw)<.08,zr*.8+f[:,2].min()*.2-5.,zr)],1)
  LOW=np.array([floor_(20.,20.),floor_(38.,rv)]+[under(k) for k in range(Kv,Kt+1)])
 in_=relax(LOW) if lod<2 else None # the folded inside is laid flat like the skin, or its walls pull the texture
 with part('casting'):
  for i,a in enumerate(LEGS):
   t=radians(a);pl=lambda P:np.stack([P[...,0]*cos(t)-P[...,1]*sin(t),P[...,0]*sin(t)+P[...,1]*cos(t),P[...,2]],-1)
   j_=np.arange(0,25,2) if lod<1 else np.arange(25);_,c=sheet(f'leg{i}','cast',pl(G_)[:,j_],tol=(.01 if lod<1 else 1.3),rows=keep,least=(2,(13,9,5,3)[lod]),flat=flat_[:,j_]);c=j_[c]
   if lod<1: # exact skin; up to the valley one more column from the mirrored neighbour leg, so both sides share one direction there
    X_,Y_=dense(G_),dense(flat_)-flat_.reshape(-1,2).min(0);m_=5*Kv+1
    def past(P,e,q_,f):
     o=2*P[:,e]-P[:,q_]
     if f:d_=A(cos(C5),f*sin(C5));b=P[:m_,q_,:2];o[:m_,:2]=2*(b@d_)[:,None]*d_-b;o[:m_,2]=P[:m_,q_,2]
     return o[:,None]
    fine(f'leg{i}',pl(np.concatenate([past(X_,0,1,-1),X_,past(X_,-1,-2,1)],1)),np.concatenate([past(Y_,0,1,0),Y_,past(Y_,-1,-2,0)],1))
   if lod<2:
    q=pl(under(Kt));poly(f'stop{i}','cast',q,under(Kt)[:,1:],dens=.6)
    sheet(f'low{i}','cast',pl(LOW),tol=.01,rows=[0,1]+[k-Kv+2 for k in low],least=(2,10),flat=in_,dens=.6) # recess and rib run on to the round boss
   else:
    E=np.array([[G_[k][0],G_[k][-1]] for k in range(N+1)]);sheet(f'low{i}','cast',pl(E),tol=.3,rows=low,least=(2,2),dens=.6);add_=pl(np.array([[0,0,141.]]+[E[Kv][0],E[Kv][1]]));poly(f'belly{i}','cast',add_,A((0,0),(40,-34),(40,34)),dens=.6)
   E=np.array([[G_[k][0],G_[k][-1]] for k in range(N+1)]);sheet(f'heel{i}','cast',pl(E),tol=.3,rows=tip,least=(2,2));b=G_[N][c[:-1]];poly(f'foot{i}','cast',pl(b),b[:,:2])
 with part('hub_boss',1):turn('b','cast',[(23.4,158),(23.4,141.6),(22.4,140.),(20.6,139.4),(18.8,139.8),(18.4,134),(17.4,133),(13.6,133)],W,28)
def caster(i,c,v):
 """Hooded wheel. c is the swivel axis; the wheel trails 13 mm behind it."""
 h=lambda n:None if i==(0 if v=='A' else 1) else f'caster{0 if v=="A" else 1}_{n}'
 X=Fr(c(-13,0,24.),-c.x,(0,0,1)) # wheel plane: a backwards, b up, third direction along the axle
 with part(f'caster{i}_wheel',2,share=h('wheel')):turn('w','rubber',[(9,-12.),(20.4,-10.7),(23.1,-7.9),(24,-3.8),(24,3.8),(23.1,7.9),(20.4,10.7),(9,12.)] if lod<1 else [(8,-9.7),(20.4,-9.5),(24,-5),(24,5),(20.4,9.5),(8,9.7)],X,32 if lod<1 else 24,least=8,tol=(.3 if lod<1 else .8),dens=1.25,cap=True,shape=lambda t,r:1)
 with part(f'caster{i}_hood',2,share=h('hood')):
  a0,a1=radians(-40),radians(120);y5=np.linspace(0,pi/2,4 if lod<1 else 3);o=[(7,13.4)]+[(22.9+6.8*sin(k),6.6+6.8*cos(k)) for k in y5];o+=[(a_,-b_) for a_,b_ in o[::-1]];n=[(7,-12.6),(22.7,-12.6),(27.2,-9.4),(28.4,-6.2)];n+=[(a_,-b_) for a_,b_ in n[::-1]]
  if lod>1:o=[(7,13.4),(22.9,13.4),(29.7,6.6),(29.7,-6.6),(22.9,-13.4),(7,-13.4)];n=[]
  s=np.array(o+n+[o[0]]);inn=s[:,0]==7 # thin pressed scoop near by, one solid cap farther away
  t=np.linspace(a0,a1,19)
  def ring_(q,u): # straight front edge from the collar to the axle, soft rear corner, as on the photographed caster
   r_=s[:,0]-1.8*max(0,1-u/.09)**2*(s[:,0]>24);st=np.arcsin(-14.3/np.maximum(r_,14.31));q=st+(a1-st)*u;x,y=r_*np.cos(q),r_*np.sin(q);e0,e1=A(np.sqrt(22.2**2-14.3**2),-14.3),A(-15,14.2);m0,m1=A(6,-14.8),A(-17,-11.5);low=e0*(1-u)**3+3*m0*u*(1-u)**2+3*m1*u*u*(1-u)+e1*u**3;x[inn],y[inn]=low;return X(x,y,s[:,1])
  P=np.array([ring_(q,u) for q,u in zip(t,np.linspace(0,1,19))]);m=len(o);r=thin(P,TOL[lod]*(.9 if lod<1 else 2.2));k=np.arange(len(s))
  if len(r)<5:r=np.unique(np.rint(np.linspace(0,18,5)).astype(int))
  loc=np.array([[(X.x@(q-X.o),X.y@(q-X.o)) for q in row] for row in P]) # side plates lie flat on the sheet, the crown is a straight strip
  for n_,c0,c1,g in(('sideA',0,1,1),('shell',1,m-2,0),('sideB',m-2,m-1,1)):sheet(n_,'zinc',P[:,c0:c1+1],tol=.01,rows=r,flat=loc[:,c0:c1+1] if g else None)
  e=len(s)-1
  for n_,c0,c1,g in((('inside',m-1,e,0),) if e-m<3 else (('rimA',m-1,m,0),('inA',m,m+1,1),('inside',m+1,e-2,0),('inB',e-2,e-1,1),('rimB',e-1,e,0))):sheet(n_,'zinc',P[:,c0:c1+1],tol=.01,rows=r,flat=loc[:,c0:c1+1] if g else None,dens=.5)
  for m_,q in(('a',0),('b',-1)):poly('end'+m_,'zinc',P[q][k[:-1]],s[k[:-1]])
 if lod==2:
  with part(f'caster{i}_neckfar'):turn('f','zinc',[(0,41),(12.8,41),(12.8,60)],c,8,least=5)
 with part(f'caster{i}_neck',1,share=h('neck')):
  q=np.linspace(-pi,pi,(15,13,9,9)[lod]);k_=int(np.abs(q-1.875).argmin());q[k_]=1.875;q[-1-k_]=-1.875;zl=[37.6 if cos(t)>-.31 else 49.7 for t in q];wall=lambda r_,z_:np.array([c(r_*cos(t),r_*sin(t),z) for t,z in zip(q,z_)]) # front half hangs down before the wheel, the rest ends inside the hood
  za=np.array(zl)-37.6;fl=lambda *y:np.array([np.stack([(pi-q)*13.7,b+0*q],1) for b in y]);R0=[wall(13.3,zl),wall(13.7,[z+.5 for z in zl]),wall(13.7,[52]*len(q))];R1=[wall(13.3,zl),wall(12.72,zl),wall(12.72,[50.4]*len(q))]
  if lod:R0,R1=[R0[0],R0[2]],[R1[0],R1[2]]
  sheet('skirt','zinc',np.array(R0),tol=.01,rows=range(len(R0)),flat=fl(*([za,za+.6,14.8] if not lod else [za,14.8])));sheet('lining','zinc',np.array(R1),tol=.01,rows=range(len(R1)),flat=fl(*([za,za+.8,13.6] if not lod else [za,13.6])),dens=.6)
  d_=np.array([(12.72*cos(t),12.72*sin(t)) for t in q[:-1]]);poly('roof','zinc',c(d_[:,0],d_[:,1],50.4),d_,dens=.4)
  turn('n','zinc',[(13.7,52),(13.4,53.4),(9.4,54.2),(12.8,54.8),(12.8,56.6),(5.6,57.2),(5.6,60)],c,20)
 far_caster(i,X)
 with part(f'caster{i}_studend',0,share=h('studend')):turn('e','zinc',[(2.7,14.4),(2.7,20.2),(2.1,20.9),(0,20.9)],Fr(X.o,X.x,-X.y),12)
 for s_ in(-1,1):
  f=X.at(0,0,0) if s_>0 else Fr(X.o,X.x,-X.y);nm='head' if s_>0 else 'nut'
  with part(f'caster{i}_disc{nm}',1,share=h('disc'+nm)):turn('d','zinc',[(8.6,12.4),(9,14.2),(8.4,14.8),(0,14.8)],f,18)
  bolt(f'caster{i}_{nm}',f.at(0,0,14.6),10,3.6,False,upto=0) if not h('x') else shared_bolt(i,nm,f,h(nm))
def far_caster(i,X):
 "Farthest level only: wheel, hood and neck as one six-sided block, coloured from the hood and wheel islands."
 if lod<3:return
 with part(f'caster{i}_far'):
  L=[(-24,0),(-15,-24),(10,-24),(21,-4),(20,28),(-2,52),(-26,50),(-29,14)];a=np.array(L,float);P=np.concatenate([X(a[:,0],a[:,1],-13),X(a[:,0],a[:,1],13)]);n=len(L);w='caster0_wheel/w1';h='caster0_hood/shell';I=TABLE
  uv=lambda k:[(I[k]['w']*(.15+.7*(x+30)/60),I[k]['h']*(.15+.7*(y+24)/80)) for x,y in L]*2
  add(P,[tuple(range(n)),tuple(range(2*n-1,n-1,-1))],uv(h),h);add(P,[(j,(j+1)%n,n+(j+1)%n,n+j) for j in range(4,n)],uv(h),h);k=[k for k in I if k.startswith('caster0_wheel/')][1];add(P,[(j,j+1,n+j+1,n+j) for j in range(4)],uv(k),k)
def shared_bolt(i,nm,f,key):
 global part
 old=part
 def part(name,upto=3,orient=True):return old(name,upto,orient,key+('_hex' if name.endswith('_hex') else ''))
 try:bolt(f'caster{i}_{nm}',f.at(0,0,14.6),10,3.6,False,upto=0)
 finally:part=old
def chair():
 FINE.clear();PLEAT.clear();seat();back();post();arms();tilt();base()
 if lod==0:np.savez(D/'art/fine.npz',pleat=np.array(PLEAT),**{k.replace('/','__')+'__'+n:a for k,v in FINE.items() for n,a in zip(('P','uv'),v)})
model=chair
