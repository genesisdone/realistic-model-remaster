"""Pack original numeric material fields. C is sRGB 0..255. Other inputs are linear 0..1.
Height increases outward. The first array row corresponds to the top of the texture.
"""
from pathlib import Path
import cv2 as cv,numpy as np,tone
def write_set(root,name,c,r,m,h,ao,depth=2.5,levels=4,slope=None):
    root=Path(root);maps=root/'maps';game=root/'game'/'textures'
    maps.mkdir(exist_ok=True,parents=True);game.mkdir(exist_ok=True,parents=True)
    if not name.isidentifier():raise ValueError('Use a material identifier')
    c=np.asarray(c);h=np.asarray(h,dtype='f')
    rule=tone.rules(root).get(name) # tone.json beside model.json: see tone.py
    if rule:c=tone.grade(c,rule)
    if c.shape!=h.shape+(3,) or h.ndim!=2 or not np.ptp(h)>0:raise ValueError('Check color and height fields')
    if min(h.shape)<2**max(1,levels-1):raise ValueError('Insufficient size for mip chain')
    def unit(a):return a/np.maximum(1e-6,np.linalg.norm(a,axis=2,keepdims=True))
    def enc(n):return np.uint8(np.rint(127.5+127.5*unit(n)))
    def put(p,img):
        if p.exists() and p.parent.name not in ("maps","textures"):raise FileExistsError(p)
        if not cv.imwrite(str(p),img[:,:,::-1] if img.ndim==3 else img):raise IOError(p)
    dy,dx=np.gradient(cv.GaussianBlur(h,(0,0),.62))
    # slope carries scanned relief (x, y over z, OpenGL up), added to the relief of the height field.
    sx,sy=(slope[...,0],slope[...,1]) if slope is not None else (0,0)
    normal=enc(np.dstack([-dx*depth+sx,dy*depth+sy,np.ones_like(dx)]))
    pack=np.dstack([np.broadcast_to(a,h.shape) for a in (ao,r,m)])
    if not all(np.isfinite(a).all() for a in (h,pack,c)):raise ValueError('Non-finite input')
    orm=np.uint8(np.rint(255*np.clip(pack,0,1)))
    put(maps/(name+'_Height.png'),np.uint16(np.clip(h,0,1)*65535))
    for i,k in enumerate(('AO','Roughness','Metallic')):put(maps/(name+'_'+k+'.png'),orm[:,:,i])
    for k,img in [('BaseColor',np.uint8(np.clip(c,0,255))),('NormalGL',normal),('ORM',orm)]:
        put(maps/(name+'_'+k+'.png'),img)
        for i in range(levels):
            small=img if not i else cv.resize(img,(img.shape[1]>>i,img.shape[0]>>i),interpolation=cv.INTER_AREA)
            if i and k=='NormalGL':small=enc(small.astype('f')/127.5-1)
            put(game/f'{name}_LOD{i}_{k}.png',small)

