"""Does print come out the right way round on the model? The painter calls this for every label, word and number before it lays it down.
Usage: python lettering.py --test      in paint.py: p.letters(picture, W, H, a, b)
a grows in reading direction and b upwards, both in mm from the middle of the print. P is where every point of the sheet lies on the model, N which way it faces."""
import sys
import numpy as np
def side(P,N,a,b,on):
 "'' when the print reads properly, 'mirrored' when it is a mirror image, 'upside down' when its letters stand on their heads. None: too few points to tell."
 on=np.asarray(on,bool).copy();on[[0,-1]]=False;on[:,[0,-1]]=False
 if on.sum()<30 or min(on.shape)<4:return None
 d=lambda q:np.stack(np.gradient(np.asarray(q,'f'))[::-1],-1);A,B=d(a),d(b);Py,Px=np.gradient(np.asarray(P,'f'),axis=(0,1))
 jump=np.maximum(np.linalg.norm(Px,axis=2),np.linalg.norm(Py,axis=2));det=A[...,0]*B[...,1]-A[...,1]*B[...,0];ok=on&(np.abs(det)>1e-9)
 if ok.sum()<30:return None
 ok&=jump<4*np.median(jump[ok])+1e-6 # not across the edge of a piece
 if ok.sum()<30:return None
 q=np.where(np.abs(det)>1e-9,det,1)[...,None];ea=(Px*B[...,1:]-Py*B[...,:1])/q;eb=(-Px*A[...,1:]+Py*A[...,:1])/q
 if np.median((np.cross(ea,eb)*N).sum(2)[ok])<0:return 'mirrored'
 return 'upside down' if np.median(eb[...,2][ok])<-.5 else ''
def test():
 h,w=60,120;v,u=np.mgrid[:h,:w].astype('f');u-=w/2;v-=h/2;on=np.ones((h,w),bool);one=lambda *n:np.broadcast_to(np.float32(n),(h,w,3))
 wall=np.stack([u,0*u,-v],-1) # a wall seen from the front (-y): x to the right, z up
 assert side(wall,one(0,-1,0),u,-v,on)=='';assert side(wall,one(0,-1,0),-u,-v,on)=='mirrored';assert side(wall,one(0,-1,0),u,v,on)=='mirrored'
 assert side(wall,one(0,-1,0),-u,v,on)=='upside down'
 back=np.stack([-u,0*u,-v],-1);assert side(back,one(0,1,0),u,-v,on)=='';assert side(wall,one(0,1,0),u,-v,on)=='mirrored' # the same print carried to the back of the wall
 flip=np.stack([-u,0*u,-v],-1);assert side(flip,one(0,-1,0),u,-v,on)=='mirrored';assert side(flip,one(0,-1,0),-u,-v,on)=='' # the sheet itself lies mirrored
 top=np.stack([u,-v,0*u],-1);assert side(top,one(0,0,1),u,-v,on)=='';assert side(top,one(0,0,1),-u,v,on)=='';assert side(top,one(0,0,1),-u,-v,on)=='mirrored' # flat on a table there is no upside down
 few=on&False;few[5,5:12]=True;assert side(wall,one(0,-1,0),-u,-v,few) is None
 print('lettering: good print passes; mirrored and upside down print is caught')
if __name__=='__main__':
 if '--test' in sys.argv:test()
 else:print(__doc__)
