"""One function per finish named in shape.py. Each gets a piece p and wear w (0 clean, 1 worn) and returns
color 0..255, roughness, metalness, height, relief. The whole toolkit is described in guide/paint.md."""
from painter import *
def paint(p,w):
 "Grey-green enamel on sheet steel."
 a=n(p.S('PaintedMetal014','Roughness',6,61));c=np.broadcast_to(np.array((112,122,112),'f'),(*p.shape,3))*(1+.02*a+.02*n(p.S('Metal041A','Color',5,62)))[...,None]
 r=.44+.04*a;m=np.zeros(p.shape,'f');h=.5+.004*a;s=p.slope('Plastic010',4,4.,64)
 if not w:return c,r,m,h,s
 q=soil(p);c=c*(1+.05*q.cloud)[...,None] # q holds dust, grime, scratches and finger marks for this place
 worn=step(p.crest*(.75+.5*q.cloud)+.25*q.film,.62,.8);c=mix(c,worn,(150,146,138));r=r-.06*worn;m=m+.8*worn;h=h-.05*worn # paint rubbed off the edges
 hand=sat(q.hand)*sat(p.N[...,2])*.6;r=r-.10*hand;c=mix(c,.18*hand,(74,70,60)) # fingers on the lid
 k=sat(q.scr*1.3*(.5+.5*q.cloud));c=mix(c,.5*k,(150,152,146));h=h-.03*k
 spot=p.S('Metal053C','Rust',4.,13);low=step(p.z,16+7*q.cloud,7) # rust where water stands: broken spots, darker in the middle, a stain around them
 ru=step(spot*(.9*low+sat(p.crease)+.9*sat(.75-p.ao))*(.6+.6*q.film),.34,.62);stain=sat(cv.GaussianBlur(ru,(0,0),1.6*p.s)*1.5-ru)
 c=mix(c,.4*stain,(126,100,72));c=mix(c,.9*ru,(92,58,36));c=c*(1-.3*ru*spot)[...,None];r=r+.34*ru;h=h-.04*ru
 low=step(p.z,24,8)*sat(.3+q.film);c=mix(c,.35*low,(70,64,54));r=r+.1*low # floor dirt
 return dirt(p,q,c,r,m,h,s)
def zinc(p,w):return metal(p,w,(164,164,158),'Metal041A',5.,3.,.40,.06,.5,.8,.8)
def rubber(p,w):
 a=n(p.S('Rubber004','Roughness',4,3));c=np.broadcast_to(np.array((38,37,35),'f'),(*p.shape,3))*(1+.1*a)[...,None];z=np.zeros(p.shape,'f');q=(c,.8+.04*a,z,.5+.01*a,p.slope('Rubber004',4,10,4))
 return dirt(p,soil(p),*q) if w else q
if __name__=='__main__':run(globals())
