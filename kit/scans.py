"""Real scanned surfaces from the shared PBR library, resampled to the prop's physical scale."""
import json,cv2 as cv,numpy as np
from functools import lru_cache
from pathlib import Path
import settings
ROWS=settings.scans()
WAVY={'Plastic012B','Plastic013A','Plastic013B','Plastic018B'}
@lru_cache(10)
def raw(id,kind):
 r=ROWS[id];a=cv.imread(str(Path(r['folder'])/r['maps'][kind]),cv.IMREAD_UNCHANGED);a=a.astype('f')/(65535. if a.dtype==np.uint16 else 255.)
 if kind=='Normal':
  n=a[...,2::-1]*2-1;z=np.maximum(n[...,2],.05);return np.dstack([n[...,0]/z,n[...,1]/z])
 if a.ndim==3:a=a[...,:3]@np.array([.114,.587,.299],'f')
 if id in WAVY:
  # These scans carry stretched grain that reads as wood. Keep their stains and tone, take the grain from Plastic004.
  a=cv.GaussianBlur(cv.copyMakeBorder(a,24,24,24,24,cv.BORDER_WRAP),(0,0),5)[24:-24,24:-24]
 return a
def grab(id,kind,w,h,scale=1.,ox=0,oy=0,turn=False):
 """Wrapped sample. scale is scan pixels per output pixel. turn swaps the axes."""
 a=raw(id,kind)
 if turn:a=np.swapaxes(a,0,1);a=a[...,::-1] if a.ndim==3 else a
 if abs(scale-1)>.02:a=cv.resize(a,None,fx=1/scale,fy=1/scale,interpolation=cv.INTER_AREA if scale>1 else cv.INTER_CUBIC)
 y=(np.arange(h)+oy)%a.shape[0];x=(np.arange(w)+ox)%a.shape[1];return a[y][:,x]
def tile(id,kind,n,scale=1.,ox=0,oy=0,turn=False):
 """Square patch that repeats without a seam, by fading its border into the opposite side."""
 e=n//8;a=grab(id,kind,n+e,n+e,scale,ox,oy,turn).copy();k=np.linspace(0,1,e,dtype='f')
 k=k*k*(3-2*k);kx=k[None,:,None] if a.ndim==3 else k[None,:];ky=k[:,None,None] if a.ndim==3 else k[:,None]
 a[:,:e]=a[:,:e]*kx+a[:,n:n+e]*(1-kx);a[:e]=a[:e]*ky+a[n:n+e]*(1-ky);return a[:n,:n]
def norm(a):return np.clip((a-a.mean())/max(1e-6,a.std()),-3.2,3.2)
def relief(s,p95):
 """Scale slopes so the steep end of the grain matches a measured angle in degrees."""
 t=np.hypot(s[...,0],s[...,1]);return s*(np.tan(np.radians(p95))/max(1e-6,np.percentile(t,95)))
def spangle(w,h,mm,seed=4417,wrap=False):
 """Zinc crystals. Returns crystal id noise, a finer frost, and each crystal's own tilt."""
 g=np.random.default_rng(seed);px=w/mm;n=int(w*h/(px*1.55)**2)
 lab=np.full((h,w),255,np.uint8);lab[g.integers(0,h,n),g.integers(0,w,n)]=0
 if wrap:e=min(w,h)//8;lab=cv.copyMakeBorder(lab,e,e,e,e,cv.BORDER_WRAP)
 _,near=cv.distanceTransformWithLabels(lab,cv.DIST_L2,5,labelType=cv.DIST_LABEL_PIXEL)
 if wrap:near=near[e:-e,e:-e]
 k=near.max()+1;tone=g.standard_normal(k,dtype='f')[near];tilt=g.standard_normal((k,2),dtype='f')[near];tone,tilt=[cv.GaussianBlur(q,(0,0),max(.4,px*.13)) for q in (tone,tilt)]
 frost=cv.GaussianBlur(g.standard_normal((h,w),dtype='f'),(0,0),max(.5,px*.18));return tone,frost/frost.std(),tilt
