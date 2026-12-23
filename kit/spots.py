"""The same spot of paint must sit at the same place on the model at every distance. Compares each far face with the near faces that own its paint."""
def spots_of(uv_):
 """Per part: triangles of this level as sheet places and positions, by sheet."""
 e=np.array([b for _,_,b in parts]);o={};s=0
 for q,k in zip(F,S):
  n=parts[int(np.searchsorted(e,q[0],'right'))][0];P=np.array([V[a] for a in q]);t=np.array(uv_[s:s+len(q)],float);s+=len(q);o.setdefault((n,(TABLE.get(k) or stand_in(k,TABLE))['mat']),[]).append((k,t,P))
 return o
def misplaced(near,far,limit):
 """[(part, face, mm)] : far faces whose paint belongs somewhere else on the part."""
 out=[]
 for g,L in far.items():
  N=near.get(g)
  if not N:continue
  T=[];Q=[]
  for _,t,P in N:
   for i in range(1,len(t)-1):T.append(t[[0,i,i+1]]);Q.append(P[[0,i,i+1]])
  T=np.array(T);Q=np.array(Q);a,b,c=T[:,0],T[:,1]-T[:,0],T[:,2]-T[:,0];det=b[:,0]*c[:,1]-b[:,1]*c[:,0];ok=np.abs(det)>1e-14;T,Q,a,b,c,det=(x[ok] for x in(T,Q,a,b,c,det));worst={}
  if not len(T):continue
  for k,t,P in L:
   m=t.mean(0);M=P.mean(0)
   for u,p in zip(np.vstack([t*.8+m*.2,m]),np.vstack([P*.8+M*.2,M])):
    d=u-a;x=(d[:,0]*c[:,1]-d[:,1]*c[:,0])/det;y=(b[:,0]*d[:,1]-b[:,1]*d[:,0])/det;x,y=np.clip(x,0,1),np.clip(y,0,1);z=np.maximum(1,x+y);x,y=x/z,y/z;e=np.linalg.norm(a+x[:,None]*b+y[:,None]*c-u,axis=1);i=np.where(e<=e.min()+1e-6)[0];r=np.linalg.norm(Q[i,0]+x[i,None]*(Q[i,1]-Q[i,0])+y[i,None]*(Q[i,2]-Q[i,0])-p,axis=1).min();worst[k]=max(worst.get(k,0),r)
  out+=[(g[0],k,round(float(r),1)) for k,r in worst.items() if r>limit]
 return sorted(out,key=lambda q:-q[2])
