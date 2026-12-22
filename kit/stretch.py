"""blender -b --python stretch.py   parts whose texture is pulled more than 2.2 times one way, or far coarser than usual"""
import sys;from pathlib import Path
from collections import defaultdict
src=(Path(sys.argv[sys.argv.index('--python')+1]).resolve().parent/'clay.py').read_text(encoding='utf8').split('for l in')[0]
exec(compile(src,'clay','exec'));start(0);model();v=np.array(V);B=defaultdict(lambda:[0,0,0,0])
for q,uv,k in zip(F,U,S):
 for i in range(1,len(q)-1):
  P=v[[q[0],q[i],q[i+1]]];t=np.array([uv[0],uv[i],uv[i+1]],float);e=P[1:]-P[0];a=np.linalg.norm(np.cross(*e))/2
  if a<1e-4:continue
  x=unit(e[0]);y=unit(np.cross(np.cross(e[0],e[1]),e[0]));M=np.array([[e[0]@x,e[0]@y],[e[1]@x,e[1]@y]]);d=t[1:]-t[0]
  s=np.linalg.svd(np.linalg.solve(M,d),compute_uv=False);r=s[0]/max(s[1],1e-6);b=B[k];b[0]+=a;b[1]+=a*min(r,99);b[2]+=a*(r>2.2);b[3]+=a*np.sqrt(s[0]*s[1])
for k,(a,r,w,d) in sorted(B.items(),key=lambda i:-i[1][2]):
 if w>30:print('PULLED %-34s %8.0f of %8.0f mm2, mean pull %.1f, scale %.2f'%(k,w,a,r/a,d/a))
