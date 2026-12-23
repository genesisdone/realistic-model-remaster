"""Parts for sheet metal furniture: pressed panels, drawer fronts, label holder, strap pull, thumb latch, lock, glides."""
def rr(w,h,r,n=6):
 "Rounded rectangle that keeps its corner points at any radius, so loops of different size pair up."
 r=max(0.,min(r,w/2,h/2));p=[(0,-h/2)]
 for k,(i,j) in enumerate(((1,-1),(1,1),(-1,1),(-1,-1))):p+=[(i*(w/2-r)+r*sin(t),j*(h/2-r)-r*cos(t)) for t in np.linspace(k*pi/2,(k+1)*pi/2,n+1)]
 return np.array(p[1:]+p[:2])
def box(w,h,x=0,y=0):return np.array([(x+w/2,y-h/2),(x+w/2,y+h/2),(x-w/2,y+h/2),(x-w/2,y-h/2),(x+w/2,y-h/2)],float) # starts at the same corner as rr, so far levels wear the paint of the same side
def loops(name,kind,rows,fr,mat=None,grain='u',tol=1.,dens=1.,least=(2,5),keep=None,corners=True):
 "Skin through loops of equal length: rows of (loop, height). Returns the corner points that were kept."
 m=(len(rows[0][0])-2)//4;n=len(rows[0][0])-1;o=(m-1)//2 if corners and m>1 else 0 # start in the middle of the first corner, so the four sides carry the same names on rounded and plain loops
 if o:rows=[(np.vstack([np.roll(l[:-1],-o,0),l[o:o+1]]),c) for l,c in rows]
 c=sheet(name,kind,np.array([fr(l[:,0],l[:,1],c) for l,c in rows]),mat or M0,tol,grain,dens,least,rows=keep,split=[k*m for k in(1,2,3)] if corners and m>1 else (1,2,3) if corners and n==4 else (),even=True)[1];return (c+o)%n if o else c
def slab(name,kind,w,h,r,b,t,fr,mat=None,holes=(),front=0.,grain='u',dens=1.):
 "Folded sheet front: soft edge b, return t deep, open behind. holes are loops with a wall depth and a floor finish."
 a=np.linspace(0,pi/2,4);R=[(rr(w-2*b*(1-sin(q)),h-2*b*(1-sin(q)),r-b*(1-sin(q))),front-b*(1-cos(q))) for q in a]+[(rr(w,h,r),front-t)]
 c=loops('edge',kind,R,fr,mat,'u',1.,dens);l=R[0][0][c[:-1]];H=[]
 for i,(q,d,floor) in enumerate(holes if lod<2 else ()):
  q=np.asarray(q,float);k=loops(f'h{i}',kind,[(q,front),(q,front-d)],fr,mat,dens=dens);k=k[:-1];H.append((fr(q[k,0],q[k,1],front),q[k]))
  if floor:poly(f'h{i}_end',floor,fr(q[k,0],q[k,1],front-d),q[k])
 poly('face',kind,fr(l[:,0],l[:,1],front),l,H,mat or M0,grain,dens)
def pressed(name,kind,w,h,fr,mat,at=25.,width=3.,deep=1.,dens=1.,grain='u'):
 "Flat panel with a pressed border line."
 L=box(w,h)
 if lod>1:poly(name+'_in',kind,fr(L[:-1,0],L[:-1,1],0),box(w-2*(at+width),h-2*(at+width))[:-1],mat=mat,grain=grain,dens=dens);return # far away the inner panel's paint reaches the edge; the outer one has a hole there
 q=[box(w-2*(at+d),h-2*(at+d)) for d in(0,width/2,width)];poly(name,kind,fr(L[:-1,0],L[:-1,1],0),L[:-1],[(fr(q[0][:-1,0],q[0][:-1,1],0),q[0][:-1])],mat,grain,dens)
 poly(name+'_in',kind,fr(q[2][:-1,0],q[2][:-1,1],0),q[2][:-1],mat=mat,grain=grain,dens=dens)
 for i in range(4):
  s=np.array([[fr(*q[j][k%4],-deep*(j==1)) for k in(i,i+1)] for j in range(3)]);sheet(f'{name}_line{i}',kind,s,mat,.01,'u',dens,(3,2),rows=(0,1,2))
def label(name,fr,share=None):
 "Aluminium holder with a rounded ridge, open for the card."
 with part(name,3,share=share):
  loops('ridge','alu',[(rr(108-2*d,62-2*d,max(3-d*.4,1.2)),c) for d,c in((0,0),(0,1.6),(.8,2.6),(2.4,3.7),(4.2,4.),(6.,3.5),(7.6,2.3),(8.6,2.),(9.5,1.9),(9.5,.6))],fr,tol=(.6,.6,2.,2.)[lod],keep=(None,(0,2,4,6,9),(0,3,9),(0,9))[lod],least=(2,5) if lod<2 else (2,2))
 with part(name+'_card',3,face=fr.z):l=box(90,44);P=fr(l[:-1,0],l[:-1,1],.8 if lod<3 else 2.7);poly('face','paper',P,l[:-1],dens=1.2)
def pull(name,fr,share=None):
 "Flat strap bent to a U, bowed along the grip. Its ends pass through the front."
 a=np.linspace(0,pi/2,9);p=[(-62,-1.)]+[(-46-16*cos(t),20+16*sin(t)) for t in a]+[(x,36+2.4*(1-(x/46)**2)) for x in np.linspace(-46,46,13)[1:-1]]+[(46+16*cos(t),20+16*sin(t)) for t in a[::-1]]+[(62,-1.)];P=np.array([fr(x,-2.2*min(1,max(0,c)/30),c) for x,c in p])
 with part(name,3,share=share):along('strap','alu',rr(16,4,1.4,3) if lod<2 else rr(16,4,0,1),P,fr.y,caps=False,grain='v',tol=.9 if lod<2 else .8,least=((4,5),(4,5),(4,5),(4,3))[lod])
def latch(name,fr,share=None):
 "Bent thumb tab coming out of its slot, outer edge rolled."
 a=np.linspace(0,pi*.8,7);p=[(7.5,-1.5),(7.5,2.2),(6.6,3.4),(5.2,3.9),(-4,4.3)]+[(-7.6-4.*sin(t),8.1-4.*cos(t)*.95) for t in a[1:]] if lod<2 else [(7.5,0),(7.5,4.5),(-9,5.6),(-11.5,10.5)]
 with part(name,2,share=share):along('tab','alu',rr(22,1.6,.6,2) if lod<2 else rr(22,1.6,0,1),np.array([fr(x,0,c) for x,c in p]),fr.y,grain='v',tol=.7,least=(4,5))
def keyway(s=1.):
 "S-shaped slot of a wafer lock."
 return np.array([(-1.1,-5.),(.5,-5.),(.5,-1.4),(1.5,-.6),(1.5,4.8),(-.5,4.8),(-.5,1.2),(-1.1,.4)])*s
def lock(name,fr,r=12.5,h=6.):
 with part(name+'_ring',2):turn('r','chrome',[(r,-.4),(r,h*.35),(r*.955,h*.62),(r*.86,h*.86),(r*.77,h*.92),(r*.69,h*.8),(r*.66,h*.55)]+([(0,h*.55)] if lod>1 else []),fr,32,tol=.5)
 with part(name+'_plug',1,face=fr.z):
  n=24 if lod<1 else 12;c=circle(r*.67,n=n)[:-1];k=keyway(r/12.5);z=h*.55
  if lod<1:q=np.vstack([k,k[:1]]);loops('way','dark',[(q,z),(q*.92,z-7)],fr);poly('end','dark',fr(k[:,0]*.92,k[:,1]*.92,z-7),k*.92);poly('face','chrome',fr(c[:,0],c[:,1],z),c,[(fr(k[:,0],k[:,1],z),k)],grain='round',dens=1.6)
  else:poly('face','chrome',fr(c[:,0],c[:,1],z),c,grain='round',dens=1.6)
def glide(name,x,y,top,share=None):
 with part(name,1,share=share):turn('g','steel',[(0,0),(13,0),(15.4,.9),(16,2.4),(15,4),(6,5),(5,6),(5,top)],Fr((x,y,0)),16,tol=1.6,dens=CFG.get('glide',.95))
