"""How every check opens a photo. A cut-out picture (PNG or WebP with see-through parts) keeps any color in the parts nobody sees; read carelessly, that color looks like the thing itself. It is laid on white here, as a browser shows it."""
import numpy as np,cv2 as cv
def white(i):
 "Picture as loaded unchanged -> three colors (blue, green, red), 8 bit, on white."
 if i is None:return None
 if i.dtype==np.uint16:i=np.uint8(i>>8)
 if i.ndim==2:return cv.cvtColor(i,cv.COLOR_GRAY2BGR)
 if i.shape[2]<4:return i[...,:3]
 a=i[...,3:].astype(np.float32)/255;return np.uint8(np.rint(i[...,:3]*a+255*(1-a)))
def shot(p):
 try:b=np.fromfile(str(p),np.uint8)
 except OSError:return None
 if not len(b):return None
 i=cv.imdecode(b,cv.IMREAD_UNCHANGED)
 return white(i) if i is not None and i.ndim==3 and i.shape[2]==4 else cv.imdecode(b,cv.IMREAD_COLOR) # the plain way also turns phone pictures upright
def test():
 i=np.full((20,20,4),(255,60,255,0),np.uint8);i[5:15,5:15]=(20,30,40,255);i[0,0]=(0,0,0,128);w=white(i);assert (w[1,1]==255).all() and tuple(w[8,8])==(20,30,40) and abs(int(w[0,0,0])-127)<2,'see-through parts are white'
 assert white(np.zeros((4,4),np.uint8)).shape==(4,4,3)
 print('ok   cut-out photos are read on white')
if __name__=='__main__':test()
