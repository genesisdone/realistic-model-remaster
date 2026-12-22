"""Optional color rule for old plastics. pbr.write_set applies it to every color map, so a repaint keeps it.
tone.json beside model.json: {material: {"yellow": share of the yellow kept, 0 to 1, "light": Lab lightness added}}"""
import json
from pathlib import Path
import cv2 as cv,numpy as np
def rules(root):
 root=Path(root)
 for p in(root/'tone.json',root.parent/'tone.json'):
  if p.is_file():return json.loads(p.read_text())
 return {}
def grade(c,q):
 """c RGB 0..255. Takes the yellow out of pale plastic only: dark dirt, ink, rust and colored parts keep their color."""
 out=np.empty(c.shape,'f');s=1024
 for y in range(0,len(c),s):
  a=c[y:y+s].astype('f')/255
  L=cv.cvtColor(a,cv.COLOR_RGB2LAB);l,A,B=[L[...,i] for i in range(3)];ch=np.hypot(A,B);hue=np.degrees(np.arctan2(B,A))
  step=lambda x,p,r:np.clip((x-p)/(r-p),0,1);w=step(l,32,60)*step(hue,55,72)*(1-step(hue,115,130))*(1-step(ch,36,48));w=np.where(ch<3,step(l,32,60),w)
  k=1-w*(1-q.get('yellow',1));L=np.dstack([np.clip(l+q.get('light',0)*w*np.clip((98-l)/28,0,1),0,100),A*k,B*k]);out[y:y+s]=np.clip(cv.cvtColor(L.astype('f'),cv.COLOR_LAB2RGB),0,1)*255
 return out
