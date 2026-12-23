"""Carbon dioxide extinguisher: one function per finish. See guide/paint.md."""
from painter import *
from math import pi,sin,cos
ga=lambda a,b:np.exp(-(a/b)**2)
lift=lambda x:.080*40*np.logaddexp(0,(x-190)/40)
def full(p,c):return np.broadcast_to(np.array(c,'f'),(*p.shape,3)).copy()
def spots(p,seed,mm,cover):
 g=np.random.default_rng(p.seed+seed);a=n(cv.GaussianBlur(g.standard_normal(p.shape,dtype='f'),(0,0),max(.5,mm*p.s*.35)))+.35*n(cv.GaussianBlur(g.standard_normal(p.shape,dtype='f'),(0,0),max(.5,mm*p.s*.1)));return a-np.quantile(a[::7,::7],1-cover) if a.size>400 else a-9
def stamp(p,im,W,H,u=None,v=None):
 "Printed picture W x H mm laid on a flat piece, sampled softly."
 a=np.asarray(im).astype('f');f=min(1.,p.s*1.6*W/a.shape[1]);a=cv.resize(a,None,fx=f,fy=f,interpolation=cv.INTER_AREA);u=p.u if u is None else u;v=p.v if v is None else v;return cv.remap(a,np.float32(u/W*a.shape[1]-.5),np.float32((1-v/H)*a.shape[0]-.5),cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
def plastic(p,w,base,rough=.52,scan='Plastic012B',soilk=1.,relief=9.):
 a=n(p.S(scan,'Roughness',5,3));c=full(p,base)*(1+.02*a)[...,None];r=rough+.03*a;m=np.zeros(p.shape,'f');h=np.full(p.shape,.5,'f')+.006*a;s=p.slope('Plastic010',6,relief,4)
 if not w:return c,r,m,h,s
 q=soil(p);c=c*(1+.05*q.cloud)[...,None];rub=sat(p.crest*(.35+.5*q.cloud));hi=np.minimum(np.array(base)*1.35+18,215);c=mix(c,.4*rub,hi);r=r-.05*rub;k=sat(q.scr*(.4+.5*q.cloud));c=mix(c,.4*k,hi);h=h-.04*k;q.grime=q.grime*soilk;q.dust=q.dust*soilk*1.3;return dirt(p,q,c,r,m,h,s)
def rubberlike(p,w,base,kick=1.):
 a=n(p.S('Rubber002','Color',4,3)) if 'Rubber002' in sc.ROWS else n(p.S('Rubber004','Roughness',4,3));c=full(p,base)*(1+.035*a)[...,None];r=.70+.04*a;m=np.zeros(p.shape,'f');h=np.full(p.shape,.5,'f')+.01*a;s=p.slope('Rubber004',4,8,4)
 if not w:return c,r,m,h,s
 q=soil(p);c=c*(1+.06*q.cloud)[...,None];k=sat(q.scr*1.2+.8*step(spots(p,3,5,.12),0,.4))*kick;c=mix(c,.5*k,(44,42,40));r=r+.04*k;q.grime=q.grime*.9;return dirt(p,q,c,r,m,h,s)
def band(p,w):
 a=n(p.S('Plastic012A','Roughness',5,3));c=full(p,(70,46,32))*(1+.03*a)[...,None];r=.46+.03*a;m=0*r;h=.5+.006*a;s=p.slope('Plastic010',5,4.,4)
 if not w:return c,r,m,h,s
 q=soil(p);k=step(spots(p,5,3.6,.16)+.5*p.crest,0,.4);c=mix(c,.8*k,(156,126,92));h=h-.07*k;r=r+.2*k;return dirt(p,q,c,r,m,h,s)
def arcs(p,x,y,seed,n_,W_,H_,L,b,ang=.5):
 "Marks left by things pushed across a flat face: long, bent, each its own weight."
 g=np.random.default_rng(seed);k=np.zeros(p.shape,'f')
 for _ in range(n_):
  x0,y0,l,w,an,cu,t=g.uniform(-W_,W_),g.uniform(-H_,H_),g.uniform(*L),g.uniform(*b),g.normal(0,ang),g.normal(0,.0012),g.uniform(.3,1.);u=(x-x0)*np.cos(an)+(y-y0)*np.sin(an);v=-(x-x0)*np.sin(an)+(y-y0)*np.cos(an)-cu*u*u;k=np.maximum(k,t*ga(v,w)*step(np.abs(u),l*.5,l*.3))
 return k*sat(.45+.4*cl(p,2.2,seed))
def chipped(p,q,c,r,m,h,bias,rust,mm=3.6,prime=(148,147,141),pits=1.):
 ch=step(bias+.30*spots(p,11,mm,.5)-.90,0,.10);ch=np.maximum(ch,.9*pits*step(spots(p,15,mm,.006)-.6*(1-sat(.2+q.cloud)),0,.35));deep=step(spots(p,12,mm*.6,.5),-.1,.5)*ch;ru=step(spots(p,14,mm*.8,.35)+rust,0,.5)*deep
 t=full(p,prime);t=mix(t,deep,(122,119,113));t=mix(t,ru,(108,64,38));c=c*(1-ch[...,None])+t*ch[...,None];r=r*(1-ch)+.58*ch;m=m+.55*ch*deep*(1-ru);h=h-.09*ch;halo=sat(cv.GaussianBlur(ru,(0,0),2.2*p.s)*1.7-ch);return mix(c,.45*halo,(128,86,54)),r+.1*halo,sat(m),h
FT=3.6
def base(p,w,col=(156,165,157)):
 "Hammer-smooth air-dried paint with the original's soft pale and warm clouds."
 a=n(p.S('PaintedMetal014','Roughness',14,61));b1=n(p.S('SurfaceImperfections016',k=3.,i=5));b2=n(p.S('SurfaceImperfections008',k=1.6,i=6));c=full(p,col)*(1+.012*a)[...,None]
 c=c*(1+.018*b1+.016*b2)[...,None];c=c*(1+sat(.5*b2)[...,None]*np.array([.015,.0,-.02],'f'));r=.47+.035*a+.05*b1;h=np.full(p.shape,.5,'f')+.006*a;s=1.1*p.slope('Plastic013B',14,8.,64);return c,r,np.zeros(p.shape,'f'),h,s
def slits(a,b,c,st,n,rows,hw,hh):
 "Dark punched slots for the far levels, where the holes are closed: along a from c in steps st, rows at b."
 i=np.clip(np.rint((a-c)/st),0,n-1);return ((np.abs(a-c-i*st)<hw)&(np.minimum(*[np.abs(b-q) for q in rows])<hh)).astype('f')
def cover(p,w):
 c,r,m,h,s=cover_(p,w);y,z=p.y,p.z-FT;k=slits(y,z,17.6,49.8/7,8,(38,56),1.02,6.9)*(np.abs(p.x)>59.9)+slits(y,p.x,17.6,49.8/7,8,(-12.75,9.75),1.02,9.1)*(z>93.9);return mix(c,k,(20,20,19)),r+.2*k,m,h*(1-k)+.2*k,s
def cover_(p,w):
 c,r,m,h,s=base(p,w,(114,154,138));r=r-.07;x,y,z=p.x,p.y,p.z-FT;N=p.N
 seam=ga(y-(91.5-7.6),.28)*(np.abs(N[...,1])<.5);h=h-.12*seam;c=mix(c,.55*seam,(70,72,66)) # folded rear flange shows as a line round the box
 if not w:return c,sat(r),m,h,s
 q=soil(p);f=cl(p,3.,81);f2=cl(p,8.,22);c=c*(1-sat(.4+.4*f)[...,None]*np.array([.0,.02,.07],'f'))
 up=step(N[...,2],.6,.9);dn=step(N[...,2],-.6,-.9);sd=(1-up)*(1-dn)
 fr=np.maximum(ga(y+92,1.6),.7*ga(y-91.5,1.6));e=np.minimum(60-np.abs(x),47-np.abs(z-47));bend=ga(np.hypot(np.maximum(np.abs(x)-57,0),np.maximum(np.abs(z-47)-44,0))-3,.9)
 c,r,m,h=chipped(p,q,c,r,m,h,1.0*p.crest*(.5+.45*q.cloud)+.62*fr*sat(.35+.6*f2)+.42*bend*sat(.25+.6*f),-.6,1.3,(128,130,122),.1)
 k=arcs(p,x+0*y,y,5,46,70,100,(8,70),(.12,.5),.6)*up;c=mix(c,.55*k,(104,106,98));h=h-.03*k;r=r+.08*k
 k=arcs(p,y,z-47,9,30,95,46,(8,60),(.15,.7),.12)*sd;c=mix(c,.55*k,(66,66,62));r=r+.03*k
 d=np.hypot(x+16,y+38);k=(ga(d-31,.8)+.5*ga(d-29.4,.5))*sat(.45+.5*np.sin(np.arctan2(y+38,x+16)*2+1)+.4*f)*up;c=mix(c,.5*k,(116,92,62)) # cup ring
 dx,dy=x-26,y+58;u=dx*.96+dy*.28;v=-dx*.28+dy*.96;t=step(np.maximum(np.abs(u)-21,np.abs(v)-8)+.35*f2,.4,-.4)*up;c=mix(c,.30*t,(178,166,132));r=r+.2*t;k=ga(np.maximum(np.abs(u)-21,np.abs(v)-8),.4)*up;c=mix(c,.55*k,(106,90,64)) # glue of a tape strip
 k=up*sat(.22+.45*q.film);c=mix(c,.34*k,(140,134,118));r=r+.14*k # dust
 vy=np.abs(y-43)-26;k=np.exp(-np.maximum(np.maximum(vy,np.abs(z-47)-17),0)/7)*sd*sat(.35+.55*q.film);c=mix(c,.38*k,(92,86,72));k=step(z,16,2)*sd*sat(.4+.5*q.film);c=mix(c,.45*k,(88,80,64));r=r+.1*k
 k=dn*sat(.45+.4*q.film);c=mix(c,.35*k,(110,102,86))
 d=np.hypot(x+49,y-80);k=ga(d-5.6,.7)*dn;c=mix(c,.8*k,(104,82,48));k=step(d,5.4,4.9)*dn;c=mix(c,.4*k,(150,132,92)) # glue ring of the lost foot
 k=sat(p.crease)*.8;c=mix(c,.7*k,(56,53,44));r=r+.15*k;return c,sat(r),sat(m),h,s
def front(p,w):
 c,r,m,h,s=base(p,w,(180,192,185));x,z=p.x,p.z-FT-47;K_=(48,50,48);k=26
 im=Image.new('L',(116*k,90*k),0);rd=Image.new('L',(116*k,90*k),0);d=ImageDraw.Draw(im);R_=ImageDraw.Draw(rd);P=lambda X,Z:((X+58)*k,(45-Z)*k)
 # red brush lettering like the old model's, over a dark line of small print
 g=np.random.default_rng(4);t=Image.new('L',(60*k,18*k),0);f=font('impact.ttf',int(13*k));ImageDraw.Draw(t).text((30*k,9*k),'ULTOR',font=f,fill=255,anchor='mm');t=t.transform(t.size,Image.AFFINE,(1,.16,-1.4*k,0,1,0),Image.BICUBIC);ta=np.asarray(t).astype('f')/255;yy=np.linspace(0,1,ta.shape[0])[:,None];st=cv.GaussianBlur(g.standard_normal(ta.shape,dtype='f'),(0,0),sigmaX=22,sigmaY=1.6);st/=st.std();ta=ta*np.clip(1.15+.5*st-.7*np.clip(np.linspace(0,1,ta.shape[1])[None]-.72,0,1)*4,0,1);rd.paste(Image.fromarray((np.clip(ta,0,1)*255).astype('uint8')),(int(P(-5,0)[0]),int(P(0,42)[1])))
 d.text(P(25,22.8),'AIR SOURCE  MODEL 101',font=font('arialbd.ttf',int(3.1*k)),fill=255,anchor='mm')
 for i in range(6):
  a=np.radians(232-i*56.8);d.line((*P(22+19*np.cos(a),-18+19*np.sin(a)),*P(22+21.6*np.cos(a),-18+21.6*np.sin(a))),fill=255,width=int(.6*k));d.text(P(22+25*np.cos(a),-18+25*np.sin(a)),str(i),font=font('arialbd.ttf',int(4.2*k)),fill=255,anchor='mm')
 d.text(P(22,-41.4),'SET PRESSURE',font=font('arialbd.ttf',int(2.9*k)),fill=255,anchor='mm');d.text(P(-28.2,-10.6),'OUTPUT',font=font('arialbd.ttf',int(2.9*k)),fill=255,anchor='mm')
 d.text(P(-28.2,-15.),'MAX. 100 PSI',font=font('arial.ttf',int(2.5*k)),fill=255,anchor='mm')
 on=p.N[...,1]<-.6;A=stamp(p,im,116.,90.,np.clip(x+58,0,116),np.clip(z+45,0,90))/255*on;B=stamp(p,rd,116.,90.,np.clip(x+58,0,116),np.clip(z+45,0,90))/255*on
 if w:
  f2=cl(p,8.,22);wear=step(spots(p,17,1.3,.18),0,.4);dk=np.hypot(x-22,z+18);A=A*(1-.8*wear)*(1-.75*ga(np.hypot(x-40,z+8),7));B=B*(1-.6*wear)
 c=mix(c,.92*B,(140,40,34));c=mix(c,.88*A,K_);h=h+.012*(A+B);r=r-.05*(A+B)
 if not w:return c,sat(r),m,h,s
 q=soil(p);f=cl(p,3.,81);c=c*(1-sat(.4+.4*f)[...,None]*np.array([.0,.02,.07],'f'));c,r,m,h=chipped(p,q,c,r,m,h,.3*ga(np.hypot(np.abs(x)-51,np.abs(z)-38)-4,1.6)*sat(.4+.5*f2),-.3,1.1,(128,130,122),.25)
 k=ga(dk-19,5)*sat(.45+.5*q.film);c=mix(c,.36*k,(98,88,70));r=r-.04*k;e=np.minimum(58.6-np.abs(x),45.6-np.abs(z));k=np.exp(-np.maximum(e,0)/1.5)*sat(.55+.5*q.film);c=mix(c,.72*k,(66,60,48));r=r+.15*k;k=step(z,-32,-45)*sat(.3+.5*q.film);c=mix(c,.3*k,(98,90,74))
 k=arcs(p,x,z,15,22,55,42,(4,26),(.1,.35),.9)*on;c=mix(c,.5*k,(186,190,180));h=h-.03*k;d=np.abs(np.hypot(x+28.2,z-15.2)-21.4);k=np.exp(-d/1.3)*sat(.5+.5*q.film);c=mix(c,.55*k,(70,64,52));return c,sat(r),sat(m),h,s
def dark(p,w):
 c=full(p,(21,21,20));mesh=(np.sin(p.u*2*pi/1.3)*np.sin(p.v*2*pi/1.3)>.0).astype('f');c=c*(1+.7*mesh)[...,None];r=np.full(p.shape,.75,'f');h=np.full(p.shape,.5,'f')+.05*mesh
 if w:q=soil(p);k=sat(.3+.5*q.film);c=mix(c,.4*k,(88,82,70))
 return c,r,np.zeros(p.shape,'f'),h,np.zeros((*p.shape,2),'f')
cl=lambda p,k,i:n(p.S('SurfaceImperfections008',k=k,i=i))
RED=(168,36,34)
INK=(24,24,24)
PAPER=(222,220,211)
LRED=(178,38,34)
f_=lambda name,s:font(name,int(s))
def turnat(p):return np.degrees(np.arctan2(p.y,p.x))
def around(a,a0):return (a-a0+180)%360-180
def flame(d,x,y,s,col):d.polygon([(x+a*s,y+b*s) for a,b in ((-9,0),(-12,-8),(-9,-7),(-10,-16),(-5,-11),(-3,-24),(1,-13),(5,-20),(6,-10),(10,-14),(9,-6),(12,-8),(9,0))],fill=col);d.polygon([(x+a*s,y+b*s) for a,b in ((-4,0),(-5,-5),(-2,-4),(0,-10),(2,-4),(5,-6),(4,0))],fill=PAPER)
def person(d,x,y,s,col):
 "Man seen from the side holding the horn toward the fire at his left."
 d.ellipse((x-3.2*s,y-41*s,x+3.4*s,y-34*s),fill=col);d.polygon([(x+a*s,y+b*s) for a,b in ((-4,-33),(4,-33),(6,-18),(5,-17),(9,0),(4.6,0),(.8,-14),(-4,0),(-8.4,0),(-4,-17))],fill=col)
 d.line([(x-1*s,y-31*s),(x-8*s,y-24*s),(x-15*s,y-22*s)],fill=col,width=int(3*s),joint='curve');d.line([(x+3*s,y-30*s),(x+8*s,y-22*s),(x+6*s,y-16*s)],fill=col,width=int(2.8*s),joint='curve')
 d.rounded_rectangle((x+2.6*s,y-17*s,x+9.4*s,y-2*s),2*s,fill=LRED);d.polygon([(x-14*s,y-24*s),(x-14*s,y-20*s),(x-23*s,y-16*s),(x-24.5*s,y-22*s)],fill=INK)
def labelart(k=10):
 "The original's label: black title bar, three red-ticked steps beside a red picture, boxed small print, maker, bottom strip."
 W,H=173,176;im=Image.new('RGB',(W*k,H*k),PAPER);d=ImageDraw.Draw(im);B='arialbd.ttf';T=lambda x,y,t,s,c=INK,a='lm',f=B:d.text((x*k,y*k),t,font=f_(f,s*k),fill=c,anchor=a)
 d.rounded_rectangle((7*k,8*k,166*k,25*k),4*k,fill=INK);T(86.5,16.6,'INSTRUCTIONS',13,PAPER,'mm');d.rounded_rectangle((7*k,32*k,166*k,140*k),2.4*k,outline=(120,118,112),width=int(.6*k))
 for y,t in((47,('HOLD UPRIGHT.','PULL RING PIN.')),(69,('START BACK 10 FEET.','AIM AT BASE OF FIRE.')),(91,('SQUEEZE LEVER AND','SWEEP SIDE TO SIDE.'))):
  i={47:1,69:2,91:3}[y];d.polygon([(9*k,(y-7)*k),(19*k,(y-7)*k),(23*k,y*k),(19*k,(y+7)*k),(9*k,(y+7)*k)],fill=LRED);T(14.6,y,str(i),10,PAPER,'mm')
  T(26,y-3.7,t[0],6.7);T(26,y+3.9,t[1],6.7)
 flame(d,115*k,97*k,.86*k,LRED);flame(d,111.4*k,97*k,.46*k,(206,92,40));person(d,152.5*k,97*k,.98*k,INK);[d.line(((128.4-i*2.6)*k,(79.6+j*2.2+i*(2.4+j))*k,(126.6-i*2.6)*k,(81.2+j*2.2+i*(2.4+j))*k),fill=INK,width=int(.6*k)) for i in range(3) for j in range(2)];d.line((106*k,97.6*k,162*k,97.6*k),fill=INK,width=int(.7*k))
 d.rounded_rectangle((11*k,106*k,100*k,136*k),4*k,outline=(96,94,90),width=int(.7*k))
 for i,t in enumerate(('For fires of liquids and electrical equipment.','Discharge in closed rooms: leave at once and air','before entering. Horn gets very cold, hold the grip.','Recharge after any use. Weigh every six months;','refill when 10 percent of the charge is gone.')):T(15,111.5+i*4.9,t,3.75,f='arial.ttf' if i else B)
 for x,c,t in((104,'B','LIQUIDS'),(122,'C','ELECTRICAL')):
  d.rectangle((x*k,104*k,(x+15)*k,119*k),fill=INK);T(x+7.5,111.6,c,12,PAPER,'mm');T(x+7.5,121.6,t,2.5,a='mm')
 d.rectangle((140*k,104*k,162*k,119*k),outline=INK,width=int(.6*k));T(151,108.6,'NET WT',3,a='mm');T(151,114.4,'10 LB',5.6,a='mm');T(133,131,'ULTOR',11,a='mm')
 d.rounded_rectangle((7*k,147*k,166*k,169*k),3*k,outline=(120,118,112),width=int(.6*k));T(86.5,158,'CARBON  DIOXIDE',13.5,a='mm');return im
def diamond(k=12):
 im=Image.new('RGB',(104*k,44*k),RED);d=ImageDraw.Draw(im);P=lambda q:[((52+a*q)*k,(22+b*q)*k) for a,b in((-51,0),(0,-21),(51,0),(0,21))];d.polygon(P(1),fill=PAPER);d.polygon(P(.95),fill=INK);d.polygon(P(.915),fill=PAPER);d.text((52*k,22.4*k),'ULTOR',font=f_('arialbd.ttf',15*k),fill=INK,anchor='mm')
 M=Image.new('L',im.size,0);ImageDraw.Draw(M).polygon(P(1),fill=255);return im,M
def print_(p,im,W,H,u,v,edge=0):c=stamp(p,im,W,H,np.clip(u,0,W),np.clip(v,0,H));return c
def enamel(p,w,base=RED):
 a=n(p.S('PaintedMetal014','Roughness',6,61));c=full(p,base)*(1+.012*n(p.S('Metal041A','Color',5,62))+.01*a)[...,None];r=.32+.035*a;m=np.zeros(p.shape,'f');h=np.full(p.shape,.5,'f')+.005*a;s=1.*p.slope('Plastic010',3,3.2,64);return c,r,m,h,s
def wearlabel(p,c,r,h,e,seed):
 "Handled print: yellowed film, fine scratches, dirt along the edge, one worn corner."
 q=soil(p);c=c*(1+.03*q.cloud)[...,None]*np.array([1.,.965,.87],'f');k=sat(p.S('Scratches003',k=7,i=seed)*1.6)*sat(.35+.5*q.cloud);c=mix(c,.5*k,(150,60,54));r=r+.2*k;k=np.exp(-np.maximum(e,0)/1.6)*sat(.45+q.film);c=mix(c,.6*k,(92,74,58));r=r+.14*k;return c,r,h
def worn_label(p,c,u,v,on):
 "Years of handling on the instruction print: yellowed film, scratches, a scraped corner, a dirty lower edge. Returns roughness, lifted edge and what is gone, with the color."
 r=np.full(p.shape,.34,'f')+.02*cl(p,1.,3);h=np.full(p.shape,.5,'f');e=np.minimum(np.minimum(u,173-u),np.minimum(v,176-v));c,r,h=wearlabel(p,c,r,h,e,3);q=soil(p);d=np.hypot(u-173,v-0)+2.4*cl(p,2.,5);t=step(d,17,15.6);k=ga(d-17,1.3);c=mix(c,.7*k,(232,226,210));lift=k
 k=arcs(p,u-86,v-88,41,9,86,88,(18,80),(.3,1.1),.8);c=mix(c,.6*k,(172,60,54));k=ga(np.hypot(u-38,v-120)-7,1.1)*sat(.5+.5*q.cloud);c=mix(c,.3*k,(128,98,60));k=sat(p.S('Fingerprints002',k=6,i=7));r=r+.14*k*q.film;k=step(v,40,0)*sat(.35+.4*q.film);c=mix(c,.34*k,(96,78,62));r=r+.1*k
 return (r,lift,t),c
def red(p,w):
 c,r,m,h,s=enamel(p,w);x,y,z=p.x,p.y,p.z;a=turnat(p);R=np.hypot(x,y);RT=110.;u=np.radians(around(a,0))*RT;n2=cl(p,2.4,72)
 # serial stamped round the shoulder before the paint went on
 k=22;t='DOT-3AL1800   ULTOR   U639-4071   06 + 98   REE 57   TARE 15.2 LB';im=Image.new('L',(330*k,9*k),0);ImageDraw.Draw(im).text((3*k,4.5*k),t,font=font('consolab.ttf',int(7.6*k)),fill=255,anchor='lm')
 us=np.radians(around(a,-90))*90.+165;zs=422.;on=(np.abs(z-zs)<4.4)&(us>0)&(us<330)&(R>74)&(z>400);T=stamp(p,im,330.,9.,np.clip(us,0,330),np.clip(4.5+z-zs,0,9))/255*on;T=cv.GaussianBlur(np.ascontiguousarray(T.astype('f')),(0,0),.6);h=h-.34*T;c=c*(1-.12*T)[...,None]
 # diamond maker's sticker under the label
 dm,mk=diamond();ud=np.radians(around(a,-90))*RT+52-1.;vd=z-64+.02*ud;on=((ud>0)&(ud<104)&(vd>0)&(vd<44)&(R>100)).astype('f');dc=stamp(p,dm,104.,44.,np.clip(ud,0,104),np.clip(vd,0,44));da=stamp(p,mk,104.,44.,np.clip(ud,0,104),np.clip(vd,0,44))/255*on
 q=soil(p) if w else None
 if w:da=da*(1-step(ud+2.*n2,17,14.4));dc=dc*np.array([.99,.95,.85],'f')*(1+.03*q.cloud)[...,None] # left tip torn away
 # printed label repeated under the sticker for the distant versions
 ul=np.radians(around(a,-90))*RT+86.5;vl=z-137.;on=((ul>0)&(ul<173)&(vl>0)&(vl<176)).astype('f');lc=print_(p,labelart(8),173.,176.,ul,vl);lm=on
 if w:lw,lr=worn_label(p,lc,ul,vl,on);lm=on*(1-lw[2]);lc=lr;h=h+.05*lw[1]*on
 c=c*(1-lm[...,None])+lc*lm[...,None];r=r*(1-lm)+(lw[0] if w else .34)*lm;h=h+.10*lm+.02*ga(np.minimum(np.minimum(ul,173-ul),np.minimum(vl,176-vl))-.5,.5)*lm
 if not w:c=c*(1-da[...,None])+dc*da[...,None];return c,sat(r),m,h,s
 f=cl(p,.6,81);up=step(z,380,465);c=c*(1+.04*q.cloud+.03*f)[...,None];c=mix(c,.05*sat(.5+.5*f)*(1-on),(176,92,80));r=r+.03*f
 # long marks from pulling the bottle out of its case, a matte strip where the horn swings, a bruise from the clip
 bh=np.radians(around(a,180))*RT;k=ga(bh,8.)*step(z,60,90)*step(z,330,290)*sat(.55+.5*n2);c=mix(c,.38*k,(120,38,34));r=r+.22*k
 k=np.maximum(arcs(p,z-210,bh+2,5,34,170,11,(12,90),(.3,1.2),.06),.9*arcs(p,z-120,bh,8,12,60,12,(10,46),(.8,2.),.1));c=mix(c,.75*k,(40,30,28));h=h-.05*k
 k=arcs(p,z-200,u,31,70,210,345,(20,190),(.25,.9),.05)*(1-on);c=mix(c,.42*k,(206,120,108));r=r+.12*k;h=h-.03*k
 k=arcs(p,z-200,u,37,22,200,345,(8,48),(.7,2.2),.7)*(1-on);c=mix(c,.62*k,(74,24,22));h=h-.03*k
 # chips to grey primer and aluminium: foot rim, collar edge, a few knocks on the wall
 g=np.random.default_rng(12);bias=step(z,34,8)*(.55+.45*n2)+.85*ga(R-101,5.)*step(z,24,12)*sat(.6+.5*n2);ch=step(bias+.25*spots(p,11,3.,.1)-.72,0,.10)
 for A,Z,S in((-20,262,9),(-28,92,7),(20,180,11),(60,330,8),(100,140,13),(140,404,6),(-160,70,8),(-62,36,6),(-128,428,7),(35,52,10),(-15,356,5)):
  du=np.radians(around(a,A))*RT;t_=g.uniform(0,pi);du,dz=du*cos(t_)+(z-Z)*sin(t_),(z-Z)*cos(t_)-du*sin(t_);cu=g.uniform(0,2*pi,6)+np.arange(6)*0;rr_=np.max([np.cos(b)*du*g.uniform(.75,1.3)+np.sin(b)*dz*g.uniform(.9,1.7) for b in np.linspace(0,2*pi,7)[:-1]+cu*.12],0)+.10*S*cl(p,1.1,30)+.12*S*cl(p,2.6,31);ch=np.maximum(ch,step(rr_,S*.40,S*.33))
 ch=ch*(1-on);deep=step(cv.GaussianBlur(ch,(0,0),1.1*p.s),.55,.8);met=full(p,(150,150,146))*(1+.05*n(p.S('Metal009','Color',5,55)))[...,None];t=full(p,(128,124,116));t=t*(1-deep[...,None])+met*deep[...,None]
 c=c*(1-ch[...,None])+t*ch[...,None];m=np.maximum(m,.85*ch*deep);r=r*(1-ch)+(.5-.08*deep)*ch;h=h-.10*ch;ed=sat(cv.GaussianBlur(ch,(0,0),.7*p.s)*2-ch*2);c=mix(c,.5*ed,(98,26,24))
 for A,Z,S,D in((52,300,22,1.),(-150,120,26,.8)):h=h-D*.6*ga(np.hypot(np.radians(around(a,A))*RT,(z-Z)*.8),S*.5)
 c=c*(1-da[...,None])+dc*da[...,None];r=r*(1-da)+.40*da;k=ga(np.hypot((ud-52)*.41,vd-22)-21,.6)*da;c=mix(c,.3*k,(92,74,58))
 # black road film climbing from the foot, as on the original; dust and a hand-wiped patch on the shoulder
 k=np.exp(-np.maximum(z-14,0)/30)*sat(.72+.35*q.film+.12*n2);c=mix(c,.80*k,(34,24,21));r=r+.34*k;m=m*(1-.7*k)
 k=step(z,408,466)*sat(.35+.55*q.film)*(1-.8*step(np.abs(around(a,-60+6*n2)),26,16));c=mix(c,.44*k,(146,126,110));r=r+.32*k;c=mix(c,.75*T*sat(.6+.4*q.film),(74,28,24))
 k=ga(z-463.5,3.5)*sat(.6+.4*q.cloud);c=mix(c,.7*k,(48,32,27));r=r+.2*k;k=(ga(z-361,1.1)+ga(z-335,1.1))*sat(.6+.4*q.film)*(R>105);c=mix(c,.7*k,(52,30,26))
 k=sat(p.S('Fingerprints002',k=6,i=7))*step(z,330,400)*q.film;r=r+.12*k;k=step(R,27.6,27.1)*(z>480);c=mix(c,.3*k,(90,40,34));return c,sat(r),sat(m),h,s
def redband(p,w):
 c,r,m,h,s=enamel(p,w,(166,41,38))
 if not w:return c,r,m,h,s
 q=soil(p);n2=cl(p,2.,22);far=step(p.x,-112,-128);c,r,m,h=chipped(p,q,c,r,m,h,.95*p.crest*(.55+.5*n2)+far*(.42*sat(.4+.6*n2)),.15,2.4,(140,134,124));k=sat(p.crease)*.9;c=mix(c,.7*k,(52,34,29));r=r+.2*k;return dirt(p,q,c,sat(r),sat(m),h,s)
def chrome(p,w):
 lev=p.key.startswith(('handle','lever'));c,r,m,h,s=metal(p,w,(182,181,175),'Metal049B',5.,1.6,.17 if lev else .24,.05,.3,.5,.4);k0=p.key.split('/')[0]
 if k0=='disc':
  f=Fr=None;k=20;im=Image.new('L',(18*k,18*k),0);d=ImageDraw.Draw(im)
  for y,t in((5.2,'AX'),(9.,'3000'),(12.6,'PSI')):d.text((9*k,y*k),t,font=font('arialbd.ttf',int(3.6*k)),fill=255,anchor='mm')
  on=(p.y<-19.5).astype('f');T=stamp(p,im,18.,18.,np.clip(p.x+9,0,18),np.clip(p.z-516+9,0,18))/255*on;h=h-.3*T;c=c*(1-(.6 if w else .35)*T)[...,None];r=r+.2*T
 if w:
  q=soil(p);f=cl(p,3.,31);k=sat(p.crest*(.9+.5*q.cloud));c=mix(c,.8*k,(170,142,92));r=r+.06*k;k=sat(.14+.42*q.film+.28*f);c=mix(c,.5*k,(116,106,90));r=r+.24*k;m=m*(1-.2*k);k=sat(p.crease)*.9;c=mix(c,.75*k,(52,45,36));m=m*(1-.6*k);r=r+.28*k
  k=step(spots(p,21,1.1,.02),-.1,.4)*sat(.5+.6*f);c=mix(c,.85*k,(104,66,40));m=m*(1-.7*k);r=r+.25*k;h=h-.05*k # pinhole rust through the plating
  if lev:k=step(p.x,60,104)*sat(p.N[...,2])*sat(.4+.5*f);r=r-.10*k;c=mix(c,.35*k,(186,164,120));k=arcs(p,p.x-70,p.y,8,30,60,11,(6,34),(.15,.6),.3);c=mix(c,.6*k,(96,90,80));h=h-.05*k
  if k0=='valve':k=ga(p.z-487.5,2.6)*sat(.5+.5*q.film);c=mix(c,.5*k,(96,116,98));r=r+.2*k # thin green bloom under the valve
 return c,sat(r),sat(m),h,s
def steel(p,w):
 c,r,m,h,s=metal(p,w,(156,155,149),'Metal041A',5.,2.2,.34,.06,.5,1.2,.7)
 z=p.z;k=np.zeros(p.shape,'f')
 for z0 in((540,564) if z.mean()>480 else (414.5,443.5)):k=np.maximum(k,ga(z-z0,1.1))
 h=h-.35*k;c=c*(1-.16*k)[...,None]
 if w:q=soil(p);t=sat(.8*k+.3*q.film);c=mix(c,.5*t,(70,62,50));r=r+.2*t;m=m*(1-.4*t)
 return c,sat(r),sat(m),h,s
def oxide(p,w):
 "Squeeze lever: black oxide on sheet steel, rubbed to bare metal where hands close on it."
 c,r,m,h,s=metal(p,w,(58,57,56),'Metal041A',5.,2.2,.44,.05,.3,1.2,.9)
 if w:
  q=soil(p);f=cl(p,2.2,31);k=sat(p.crest*(1.+.5*q.cloud));c=mix(c,.85*k,(158,154,146));r=r-.12*k;k=step(p.x,50,100)*sat(.42+.55*f);c=mix(c,.62*k,(122,117,110));r=r-.10*k;k=arcs(p,p.x-80,p.y,8,30,60,11,(6,34),(.15,.6),.3);c=mix(c,.55*k,(168,162,152));k=step(spots(p,9,1.6,.06),0,.5)*sat(.5+.5*f);c=mix(c,.8*k,(108,66,40));m=m*(1-.7*k);r=r+.3*k;h=h-.05*k
 return c,sat(r),sat(m),h,s
def zinc(p,w):return metal(p,w,(158,157,150),'Metal041A',5.,2.2,.40,.06,.5,1.4,.8)
def wire(p,w):return metal(p,w,(170,169,163),'Metal009',4.,2.,.30,.05,.4,.8,.5)
def hose(p,w):
 "Ribbed cloth print in the rubber, one broken white line of type along the outside."
 c,r,m,h,s=rubberlike(p,w,(33,32,31),1.);L=p.gu if p.t['w']>p.t['h'] else p.gv;C=p.gv if p.t['w']>p.t['h'] else p.gu;k=.5+.5*np.sin(2*pi*(L+C)/2.2)*np.sin(2*pi*(L-C)/2.2);h=h+.05*k
 k=16;im=Image.new('L',(400*k,8*k),0);d=ImageDraw.Draw(im)
 for i in range(3):d.text((6*k+i*132*k,4*k),'ULTOR  CO2  3/8 IN  W.P. 1250 PSI  1Q98',font=font('arialbd.ttf',int(4.6*k)),fill=255,anchor='lm')
 mid=min(p.t['w'],p.t['h'])*.5;T=stamp(p,im,400.,8.,np.clip(L%400,0,400),np.clip(C-mid*.6+4,0,8))/255*(np.abs(C-mid*.6)<4)
 if w:T=T*sat(.62+.55*cl(p,1.6,9))
 c=mix(c,.75*T,(176,174,166));r=r-.05*T
 if w:
  q=soil(p);f=cl(p,1.5,21);k=sat(p.N[...,2])*sat(.45+.55*q.film);c=mix(c,.42*k,(116,107,94));r=r+.1*k;top=step(p.z,565,600);k=step(spots(p,5,1.6,.10),0,.5)*top*sat(.5+.5*f);c=mix(c,.7*k,(12,11,10));h=h-.18*k;k=top*sat(p.crest+.4)*sat(.4+.5*f);c=mix(c,.25*k,(96,92,86))
 return c,sat(r),m,h,s
def horn(p,w):
 "Hard black moulding: seams at both sides, moulded ribs on the grip, grey bloom and scrapes at the mouth."
 c,r,m,h,s=plastic(p,w,(33,33,34),.50,'Plastic012B',1.,10.);x,y,z=p.x+168.,p.y,p.z;a=np.degrees(np.arctan2(y,x));out=p.N[...,2]>-9
 g=step(z,322,325)*step(z,409,406);k=np.maximum(0,np.cos(np.radians(a)*12))**1.*g*(np.abs(z-348)>12.6);h=h+.55*k-.25*g;c=c*(1+.10*k)[...,None];se=np.minimum(np.abs(around(a,0)),np.abs(around(a,180)))*np.radians(1)*np.hypot(x,y);t=ga(se,.35);h=h+.22*t;r=r-.06*t
 if w:
  q=soil(p);f=cl(p,.8,21);f2=cl(p,2.2,24);c=mix(c,.42*sat(.35+.5*f)*step(z,320,250),(86,85,83));r=r+.12*sat(.4+.5*f);k=g*(1-k)*sat(.4+.6*q.film);c=mix(c,.5*k,(112,104,92));r=r+.12*k
  k=arcs(p,z-150,y,3,46,150,62,(8,80),(.3,1.4),.35);c=mix(c,.62*k,(142,139,132));r=r+.08*k;h=h-.06*k;k=arcs(p,z-60,y*1.2,4,30,50,70,(6,34),(.6,2.2),.9);c=mix(c,.6*k,(126,123,116));h=h-.07*k
  k=ga(z-29,4.5)*sat(.55+.6*f2);c=mix(c,.85*k,(136,132,124));r=r+.12*k;h=h-.05*k;k=arcs(p,z-90,y,17,7,60,50,(8,34),(1.2,3.),.4)*sat(.4+.5*f2);c=mix(c,.75*k,(138,40,36)) # red paint picked up from the bottle
 return c,sat(r),m,h,s
def horn_in(p,w):return dark(p,w)
def seal(p,w):
 c,r,m,h,s=plastic(p,w,(206,170,52),.42,relief=6.)
 if w:q=soil(p);c=mix(c,.35*sat(.3+.6*q.film),(128,104,62))
 return c,r,m,h,s
def tagart(k=12):
 W,H=67,134;Y=(214,182,76);im=Image.new('RGB',(W*k,H*k),Y);d=ImageDraw.Draw(im);B='arialbd.ttf';T=lambda x,y,t,s,a='mm',f=B,c=INK:d.text((x*k,y*k),t,font=f_(f,s*k),fill=c,anchor=a)
 T(33.5,22,'DO NOT REMOVE',6.2);T(33.5,28.4,'BY ORDER OF THE STATE FIRE MARSHAL',2.7);T(33.5,36.6,'ULTOR',8.6);T(33.5,43,'FIRE PROTECTION SERVICE',3.3);d.line((8*k,47*k,59*k,47*k),fill=INK,width=int(.5*k))
 for i,t in enumerate(('ANNUAL MAINTENANCE','NEW EXTINGUISHER','RECHARGED','HYDRO TEST')):d.rectangle((9*k,(50.5+i*6)*k,(12.6)*k,(54.1+i*6)*k),outline=INK,width=int(.35*k));T(15,52.5+i*6,t,3.5,'lm')
 d.line([(9.4*k,52*k),(10.8*k,54*k),(14*k,48.8*k)],fill=(28,36,96),width=int(.7*k))
 for i,t in enumerate('JAN FEB MAR APR MAY JUN'.split()):T(4.6,79+i*8.4,t,2.9);T(62.4,79+i*8.4,'JUL AUG SEP OCT NOV DEC'.split()[i],2.9)
 for i,t in enumerate(('2005','2006','2007')):T(20+i*13.5,79,t,4.2)
 T(12,89,'TYPE',2.8,'lm');T(24,88.4,'CO2  10',5.4,'lm','segoepr.ttf',(28,36,96));T(12,98,'SERIAL',2.8,'lm');T(26,97.4,'U639-4071',5.,'lm','segoepr.ttf',(28,36,96));T(12,107,'BY',2.8,'lm');T(20,106.,'R. Mills',6.2,'lm','segoesc.ttf',(28,36,96));T(12,116,'LIC. NO.',2.8,'lm');T(28,115.4,'0417',5.,'lm','segoepr.ttf',(28,36,96))
 for y in(92.8,101.8,110.8,119.8):d.line((11*k,y*k,56*k,y*k),fill=(70,60,30),width=int(.25*k))
 T(33.5,127,'STATE CORRECTIONAL FACILITY',2.9);return im
def card_():
 P=np.array([(42,468.4),(58,463),(80,447),(100,419),(110,389),(112.5,358)],float);o=[]
 for i in range(5):
  a,b,c,d=P[max(i-1,0)],P[i],P[i+1],P[min(i+2,5)]
  for t in np.linspace(0,1,9)[:-1]:o.append(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3))
 return np.array(o+[P[-1]])
PR=card_()
PL=np.concatenate([[0],np.cumsum(np.hypot(*np.diff(PR,axis=0).T))])
def tag(p,w):
 az=np.radians(-38);U=-np.sin(az)*p.x+np.cos(az)*p.y+33.5;D=np.interp(-(p.z-1.2),-PR[:,1],PL);V=134.*(1-D/PL[-1]);im=tagart();c=stamp(p,im,67.,134.,np.clip(U,0,67),np.clip(V,0,134));up=(np.cos(az)*p.N[...,0]+np.sin(az)*p.N[...,1]+.6*p.N[...,2]>0).astype('f');c=c*up[...,None]+np.array([210.,178.,74.],'f')*(1-up[...,None]);r=np.full(p.shape,.62,'f');m=np.zeros(p.shape,'f');h=np.full(p.shape,.5,'f');s=p.slope('Paper004',6,5.,95)
 for x,y in((33.5+0,79.+6.),(4.6,79+2*8.4+4.)):t=step(np.hypot(U-x,V-(134-y)),2.6,2.3);c=mix(c,t,(20,18,16));h=h-.2*t # punched: 2006, March
 q_=np.hypot(U-33.5,V-125.5);t=step(q_,4.6,4.4);c=mix(c,t,(150,146,134));m=m+.8*t;r=r-.25*t;h=h+.15*ga(q_-3.4,.8);t=step(q_,2.2,2.);c=mix(c,t,(14,13,12));m=m*(1-t)
 if w:
  q=soil(p);f=cl(p,1.2,21);e=np.minimum(np.minimum(U,67-U),np.minimum(V,134-V));c=c*(1+.05*q.cloud)[...,None];k=np.exp(-np.maximum(e,0)/3.)*sat(.4+q.film);c=mix(c,.5*k,(112,88,50));k=ga(V-70+.05*U,.7);c=mix(c,.7*k,(236,218,160));h=h+.12*k;k=ga(V-66,5.)*sat(.4+.5*f);c=mix(c,.3*k,(126,98,54))
  k=ga(np.hypot(U-50,V-112)-15,1.5)*sat(.5+.4*f);c=mix(c,.5*k,(134,94,44));k=sat(ga(np.hypot((U-12)*.8,V-14),8)*(.6+.5*q.film));c=mix(c,.55*k,(94,78,56));k=step(np.hypot(U-67,V)+1.2*f,8,7);c=mix(c,.8*k,(228,206,140));h=h-.05*k
 return c,sat(r),sat(m),h,s
if __name__=='__main__':run(globals())
