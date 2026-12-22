"""python -X utf8 where.py [LEVEL]: run in a model folder. Lists which pieces hold the stretched, too coarse or too fine texture that fit_check reports."""
import sys,json,os,glob
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'checks'))
import numpy as np,fit_check as f
l=sys.argv[1] if len(sys.argv)>1 else '0';g=glob.glob(f'game/*_LOD{l}.glb')[0];G=f.load(g);seen=f.looks(G)[1];T,U=G['T'],G['uv'];I=json.load(open('art/islands.json',encoding='utf8'))
e1,e2=T[:,1]-T[:,0],T[:,2]-T[:,0];n=np.cross(e1,e2);A=np.linalg.norm(n,axis=1)/2;k=(A>1e-10)&(seen>0);x=e1/np.maximum(np.linalg.norm(e1,axis=1),1e-12)[:,None];y=np.cross(n/np.maximum(2*A,1e-18)[:,None],x)
tx=np.array([G['texels'][m] for m in G['mat']],float);t=U*tx[:,None];E=np.stack([np.stack([np.linalg.norm(e1,axis=1),0*A],-1),np.stack([(e2*x).sum(1),(e2*y).sum(1)],-1)],1)*1000
J=np.zeros((len(A),2,2));J[k]=np.linalg.solve(E[k],np.stack([t[k,1]-t[k,0],t[k,2]-t[k,0]],1));s=np.linalg.svd(J,compute_uv=False);q=s[:,0]/np.maximum(s[:,1],1e-9);den=np.sqrt(s[:,0]*s[:,1]);names=list(I);out={}
B={}
for nm in names:
 d=I[nm];w,h=(d['h'],d['w']) if d.get('turned') else (d['w'],d['h']);B.setdefault(d['mat'],[]).append((nm,d['x'],d['y'],d['x']+w*d['s'],d['y']+h*d['s'],d['N']))
c=t.mean(1)
def held(b,i,flip):
 nm,a,b0,c1,d1,N=b;u=c[i][0]*N/tx[i][0];v=c[i][1]*N/tx[i][1];v=N-v if flip else v;return a-2<=u<=c1+2 and b0-2<=v<=d1+2
r=np.random.default_rng(0).choice(np.flatnonzero(k),min(300,k.sum()),replace=False);flip=max((0,1),key=lambda f_:sum(any(held(b,i,f_) for b in B.get(G['names'][G['mat'][i]].split('_LOD')[0],[])) for i in r))
for m in np.unique(G['mat']):
 kk=k&(G['mat']==m);o=np.argsort(den[kk]);w=A[kk][o];mid=den[kk][o][np.searchsorted(np.cumsum(w),w.sum()/2)]
 for why,bad in(('stretched',q>f.LONG),('coarse',den<mid/f.DENSITY),('fine',den>mid*f.DENSITY)):
  for i in np.flatnonzero(kk&bad):
   hit=[b[0] for b in B.get(G['names'][m].split('_LOD')[0],[]) if held(b,i,flip)] or ['?'];z=out.setdefault((why,hit[0]),[0,0,0]);z[0]+=A[i]*1e6;z[1]=max(z[1],q[i] if why=='stretched' else mid/max(den[i],1e-9));z[2]=np.round(T[i].mean(0)*1000)
for (why,nm),(a,r,p) in sorted(out.items(),key=lambda v:-v[1][0])[:14]:print(f'{why:10}{nm:34}{a:9.0f} mm2  {r:6.2f}  {p}')
