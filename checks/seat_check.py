"""Raised marks (symbols, letters, badges) must stand clear of the surface they sit on, all the way round.
Usage: python seat_check.py MODEL.glb seat.json
seat.json = {least: metres, marks: [{name, normal:[x,y,z], points:[[just inside xyz, just outside xyz], ...]}]}, metres, Z up.
The points follow the mark's outline. Heights are read from the delivered GLB, so a mark that sinks into its button fails.
"""
import json,struct,sys
from pathlib import Path
import numpy as np
LEAST=1e-4 # metres. A mark lower than this disappears into the grain
POINTS=8
def triangles(path):
 """Every triangle of the GLB in metres, Z up."""
 with open(path,'rb') as f:
  h=f.read(20)
  if len(h)<20 or h[:4]!=b'glTF':raise ValueError('not a GLB')
  doc=json.loads(f.read(struct.unpack_from('<I',h,12)[0]));f.read(8);blob=f.read()
 def read(i):
  a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']];n={'SCALAR':1,'VEC3':3}[a['type']];t={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
  step=v.get('byteStride') or n*np.dtype(t).itemsize;o=v.get('byteOffset',0)+a.get('byteOffset',0)
  return np.ndarray((a['count'],n),t,blob,o,(step,np.dtype(t).itemsize)).copy()
 out=[]
 def walk(i,M):
  n=doc['nodes'][i]
  if 'matrix' in n:L=np.array(n['matrix'],float).reshape(4,4).T
  else:
   x,y,z,w=n.get('rotation',(0,0,0,1));L=np.eye(4);L[:3,:3]=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])*np.array(n.get('scale',(1,1,1)));L[:3,3]=n.get('translation',(0,0,0))
  M=M@L
  for p in doc['meshes'][n['mesh']]['primitives'] if 'mesh' in n else []:
   P=read(p['attributes']['POSITION']).astype(float)@M[:3,:3].T+M[:3,3];I=read(p['indices'])[:,0] if 'indices' in p else np.arange(len(P));out.append(P[I.astype(int)].reshape(-1,3,3))
  for c in n.get('children',[]):walk(c,M)
 for i in doc['scenes'][doc.get('scene',0)]['nodes']:walk(i,np.eye(4))
 T=np.concatenate(out);return np.stack([T[...,0],-T[...,2],T[...,1]],-1)
def tops(T,P,n,reach=.02):
 """Height of the outermost surface at each point, measured along n from the point."""
 n=np.asarray(n,float);n/=np.linalg.norm(n);u=np.cross(n,(1,0,0) if abs(n[0])<.8 else (0,1,0));u/=np.linalg.norm(u);w=np.cross(n,u);F=np.stack([u,w,n])
 T=T@F.T;P=np.asarray(P,float)@F.T;lo,hi=T[...,:2].min(1),T[...,:2].max(1);res=np.full(len(P),np.nan)
 for i,p in enumerate(P):
  k=((lo<=p[:2])&(hi>=p[:2])).all(1);t=T[k]
  if not len(t):continue
  a,b,c=t[:,0],t[:,1],t[:,2];d=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0]);g=abs(d)>1e-16;a,b,c,d=a[g],b[g],c[g],d[g]
  v=((p[0]-a[:,0])*(c[:,1]-a[:,1])-(p[1]-a[:,1])*(c[:,0]-a[:,0]))/d;q=((b[:,0]-a[:,0])*(p[1]-a[:,1])-(b[:,1]-a[:,1])*(p[0]-a[:,0]))/d
  z=(a[:,2]+v*(b[:,2]-a[:,2])+q*(c[:,2]-a[:,2])-p[2])[(v>=-1e-6)&(q>=-1e-6)&(v+q<=1+1e-6)];z=z[abs(z)<reach]
  if len(z):res[i]=z.max()
 return res
def sunk(glb,seat):
 """[(mark, lowest, highest, reason or '')]. Heights in millimetres."""
 spec=json.loads(Path(seat).read_text(encoding='utf8'));T=triangles(glb);least=max(LEAST,float(spec.get('least',LEAST)));out=[]
 if not spec.get('marks'):raise ValueError('no raised marks listed')
 for m in spec['marks']:
  Q=np.asarray(m['points'],float)
  if len(Q)<POINTS:out.append((m['name'],0,0,f'only {len(Q)} test points, {POINTS} needed'));continue
  a,b=tops(T,Q[:,0],m['normal']),tops(T,Q[:,1],m['normal'])
  if np.isnan(a).any() or np.isnan(b).any():out.append((m['name'],0,0,'nothing under some test points'));continue
  r=(a-b)*1000;why='' if r.min()>=least*1000-1e-6 else f'sinks into what it sits on (stands {r.min():.2f} mm clear at the lowest place, {least*1000:.2f} needed)'
  out.append((m['name'],float(r.min()),float(r.max()),why))
 return out
if __name__=='__main__':
 rows=sunk(*sys.argv[1:3])
 for n,a,b,why in rows:print(f'{n:16s} {a:.2f} to {b:.2f} mm',why or 'clear')
 sys.exit(any(r[3] for r in rows))
