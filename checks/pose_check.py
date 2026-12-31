"""pose_check.py MODEL [--shape F.npz: grey triangles, else the finished model] [--only "part"] [--jobs 6] : compares each part with its photo from the photo's own camera.
A product photo is nearly always taken at an angle. This turns the part until its outline lies on the outline in the photo (direction, roll, size, place, nearness of the camera),
then says how much of the two outlines overlap (1 = the same) and draws photo, model and difference side by side in proof/pose/PART.jpg.
Works on photos with an even background; the others are named, not guessed at. Reads drawings.json: match.photo, match.box, match.without; optional "pose_photos": more pictures of the same part, the best must reach LEAST and every one EACH.
"pose_least" lowers the limit for one part and needs "pose_why" (25 letters or more: what in the photo is not part of the model).
"pose_leave": {"photo name": [[x0,y0,x1,y1],...]} leaves a region of the photo out on both sides, as fractions of the thing's own box (what sits hidden in the neighbour part); it needs "pose_why" too. "pose_from": {"photo name": [direction the camera looks, up in the photo, degrees it may be off]} (the degrees are optional; with them the result can not roll onto its side to gain a better outline) in the model's axes, when the part could also lie the wrong way round. The part's own photo is only tried from within 60 degrees of match.front: a flat outline is nearly the same from behind, so a fit from the wrong side proves nothing. "pose_skip": reason, for drawings and photos of the mounted part.
On a line drawing only the ink would count as the thing, so there the outline traced for match_check (match.outline, "on" and "px") is filled and used, for the pieces it was traced for; "pose_outline" (same form) is one traced only for this check, when the drawing looks from another side than match.front; a drawing without a traced outline is a fault. "pose_traced": true does the same for a drawing with grey or colored fields.
--test : checks itself on shapes whose answer is known."""
import sys,json,re,fnmatch
from pathlib import Path
import numpy as np,cv2 as cv
from photo import shot
LEAST=.92;EACH=.85;N=112
def mask_of(path,box=None):
 "Outline of the thing in the photo: everything that is not the even background. None when the background is not even."
 i=shot(path)
 if i is None:return None,None
 if box:
  x0,y0,x1,y1=[int(v) for v in box];i=i[max(0,y0):y1,max(0,x0):x1]
 if min(i.shape[:2])<40:return None,i
 e=np.concatenate([i[:3].reshape(-1,3),i[-3:].reshape(-1,3),i[:,:3].reshape(-1,3),i[:,-3:].reshape(-1,3)]).astype(float);b=np.median(e,0)
 if (np.abs(e-b).max(1)<14).mean()<.72:return None,i
 m=(np.abs(i.astype(float)-b).max(2)>16).astype(np.uint8);k=max(1,round(max(i.shape[:2])/260));m=cv.morphologyEx(m,cv.MORPH_OPEN,np.ones((2,2),np.uint8));m=cv.morphologyEx(m,cv.MORPH_CLOSE,np.ones((2*k+1,)*2,np.uint8))
 n,l,s,_=cv.connectedComponentsWithStats(m,connectivity=8)
 if n<2:return None,i
 big=s[1:,4].max();m=np.isin(l,1+np.flatnonzero(s[1:,4]>=.12*big)).astype(np.uint8)
 inv=1-m;n,l,s,_=cv.connectedComponentsWithStats(inv,connectivity=4);small=1+np.flatnonzero(s[1:,4]<.012*m.sum());m[np.isin(l,small)]=1 # bright glints inside the part are not holes
 return m,i
def inked(path,box=None):
 "True for a line drawing: paper and ink, hardly a tone or a color between."
 i=shot(path)
 if i is None:return False
 if box:x0,y0,x1,y1=[int(v) for v in box];i=i[max(0,y0):y1,max(0,x0):x1]
 i=i.astype(int);g=i.max(2);return bool((i.max(2)-i.min(2)<24).mean()>.985 and (g>225).mean()>.6 and ((g>225)|(g<110)).mean()>.88)
def turn(v):
 a=np.linalg.norm(v)
 if a<1e-9:return np.eye(3)
 k=v/a;K=np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]]);return np.eye(3)+np.sin(a)*K+(1-np.cos(a))*K@K
def seen(T,R,near):
 "Triangles in the picture plane: x right, y down, depth away; the part is about 1 across, the camera 1/near away."
 P=T@R.T;d=1+near*P[...,2];return np.stack([P[...,0]/d,P[...,1]/d],-1),P[...,2]
def paint(q,n):
 m=np.zeros((n,n),np.uint8);k=np.round(q*16).astype(np.int32)
 for t in k:cv.fillConvexPoly(m,t,1,shift=4)
 return m
def fit(m,n):
 y,x=np.nonzero(m);c=np.array([(x.min()+x.max())/2,(y.min()+y.max())/2]);w=max(np.ptp(x),np.ptp(y))+1;k=(n-9)/w;A=np.array([[k,0,(n-1)/2-k*c[0]],[0,k,(n-1)/2-k*c[1]]]);return (cv.warpAffine(m.astype(np.float32),A,(n,n),flags=cv.INTER_AREA)>.5).astype(np.uint8),A
def iou(a,b):u=(a|b).sum();return float((a&b).sum())/max(1,u)
def like(a,b):
 "Overlap of two outlines where a rim one part in a hundred wide does not count against them: thin tubes are judged like thick blocks."
 k=np.ones((3,3),np.uint8);x=((a>0)&(cv.dilate(b,k)==0)).sum()+((b>0)&(cv.dilate(a,k)==0)).sum();return float(1-x/max(1,(a|b).sum()))
def directions(n):
 i=np.arange(n)+.5;z=1-2*i/n;a=np.pi*(1+5**.5)*i;r=np.sqrt(1-z*z);return np.stack([r*np.cos(a),r*np.sin(a),z],1)
def look(d):
 d=d/np.linalg.norm(d);u=np.array([0,0,1.]) if abs(d[2])<.93 else np.array([0,1.,0]);x=np.cross(d,u);x/=np.linalg.norm(x);y=np.cross(d,x);return np.array([x,y,d]) # d points away from the camera
def hull(T,most=1400):
 "Large faces first: small ones do not change an outline of a hundred points."
 a=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1);o=np.argsort(-a);return T[o[:most]]
def place(q,n):
 lo,hi=q.reshape(-1,2).min(0),q.reshape(-1,2).max(0);k=(n-9)/max(hi-lo);return (q-(lo+hi)/2)*k+(n-1)/2
def solve(T,m,n=N,dirs=170,skip=None,known=None,side=None):
 "T triangles of the part, m its outline in the photo -> overlap, turn, nearness, place"
 c=(T.reshape(-1,3).min(0)+T.reshape(-1,3).max(0))/2;s=np.linalg.norm(T.reshape(-1,3)-c,axis=1).max();T=(T-c)/s/2;H=hull(T);h=hull(T,420);M,A=fit(m,n);ms,a_=fit(m,48);best=[];w=lambda A,n:(cv.warpAffine(skip.astype(np.float32),A,(n,n))<.5).astype(np.uint8) if skip is not None else 1;G,gs=w(A,n),w(a_,48)
 if known is not None: # which way the photo looks is known: search only around it
  z=np.array(known[0],float);z/=np.linalg.norm(z);y=-np.array(known[1],float);y-=z*(y@z);y/=np.linalg.norm(y);K=np.array([np.cross(y,z),y,z]);far=1+2*np.cos(np.deg2rad(known[2])) if len(known)>2 else 1.35;near_=lambda R:np.trace(R@K.T)>far
 for d in directions(dirs*3 if known is not None else dirs*2 if side is not None else dirs):
  if known is not None and d@z<.7:continue
  if known is None and side is not None and -(d@side)<.5*np.linalg.norm(side):continue
  R0=look(d);q,_=seen(h,R0,.25)
  for r in np.arange(0,360,30 if known is None else 15):
   a=np.deg2rad(r)
   if known is not None and not near_(turn(np.array([0,0,a]))@R0):continue
   W=np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]]);best.append((iou(paint(place(q@W.T,48),48)*gs,ms),tuple(d),a))
 best.sort(key=lambda v:-v[0]);keep=[]
 for b in best:
  R=turn(np.array([0,0,b[2]]))@look(np.array(b[1]))
  if all(np.trace(R@k.T)<2.72 for k in keep):keep.append(R)
  if len(keep)>=7:break
 if known is not None:keep.insert(0,K) # the side it was told is always a start of its own: the coarse steps above miss a narrow limit
 def score(v,R,X=H):
  if known is not None and len(known)>2 and not near_(turn(v[:3])@R):return -1 # the walk may not leave the side it was told
  q,_=seen(X,turn(v[:3])@R,np.clip(v[3],0,.9));q=place(q,n);q=(q-(n-1)/2)*np.exp(v[4])+(n-1)/2+v[5:7]*n;return iou(paint(q,n)*G,M)
 out=(0,None,None)
 for R in keep:
  v=np.array([0,0,0,.25,0,0,0.]);f=score(v,R);step=np.array([.22,.22,.18,.15,.03,.02,.02])
  while step[0]>.006: # simple walk along each number, halving the step
   moved=False
   for i in range(7):
    for e in(1,-1):
     w=v.copy();w[i]+=e*step[i];g=score(w,R)
     if g>f+1e-5:v,f,moved=w,g,True;break
   if not moved:step=step*.55
  if f>out[0]:out=(f,v,R)
 f,v,R=out;q,_=seen(hull(T,20000),turn(v[:3])@R,np.clip(v[3],0,.9));q=place(q,n);q=(q-(n-1)/2)*np.exp(v[4])+(n-1)/2+v[5:7]*n;f=like(paint(q,n)*G,M);return dict(G=G,iou=f,R=turn(v[:3])@R,near=float(np.clip(v[3],0,.9)),v=v,T=T,A=A,M=M,n=n)
def picture(o,photo,out,title,h=420):
 n=o['n'];k=h/n;q,z=seen(o['T'],o['R'],o['near']);v=o['v'];H=hull(o['T']);p,_=seen(H,o['R'],o['near']);lo,hi=p.reshape(-1,2).min(0),p.reshape(-1,2).max(0);s=(n-9)/max(hi-lo);q=((q-(lo+hi)/2)*s)*np.exp(v[4])+(n-1)/2+v[5:7]*n
 P=o['T']@o['R'].T;nn=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]);nn/=np.linalg.norm(nn,axis=1)[:,None]+1e-12;L=np.array([-.4,-.7,-.6]);L/=np.linalg.norm(L);sh=np.where(nn[:,2]<0,1,-1)[:,None]*nn;g=70+165*np.clip(sh@L,0,1);im=np.full((h,h,3),235,np.uint8);K=np.round(q*k*16).astype(np.int32)
 for i in np.argsort(-z.max(1)):cv.fillConvexPoly(im,K[i],(int(g[i]),)*3,lineType=cv.LINE_AA,shift=4)
 A=o['A']*k;ph=cv.warpAffine(photo,A,(h,h),flags=cv.INTER_AREA if A[0,0]<1 else cv.INTER_CUBIC,borderValue=(235,235,235));m=paint(q,n);d=np.full((n,n,3),235,np.uint8);d[(np.ones((n,n))*o['G']<1)]=(205,225,235);d[(m&o['M'])>0]=(170,170,170);d[(m>0)&(o['M']==0)]=(60,60,230);d[(m==0)&(o['M']>0)]=(230,120,40);d=cv.resize(d,(h,h),interpolation=cv.INTER_NEAREST)
 b=np.hstack([ph,im,d]);cv.putText(b,f'{title}  {o["iou"]:.2f}',(8,20),0,.55,(0,0,0),1,cv.LINE_AA);cv.putText(b,'red: model only  blue: photo only',(2*h+8,h-10),0,.45,(0,0,0),1,cv.LINE_AA);cv.imwrite(str(out),b)
def one(job):
 cv.setNumThreads(1);part,T,f,box,out,leave,known,side,px=job;m,i=mask_of(f,box) if px is None else (None,shot(f))
 if px is not None:m=np.zeros(i.shape[:2],np.uint8);cv.fillPoly(m,[np.round(np.array(px,float)).astype(np.int32)],1)
 if m is None:return part,None
 skip=None
 if leave:
  y,x=np.nonzero(m);X,Y,W,H=x.min(),y.min(),np.ptp(x)+1,np.ptp(y)+1;skip=np.zeros_like(m)
  for a,b,c,d in leave:skip[Y+round(b*H):Y+round(d*H),X+round(a*W):X+round(c*W)]=1
  m=m*(1-skip)
 o=solve(T,m,skip=skip,known=known,side=None if side is None else np.array(side,float));picture(o,i,out,part+' '+Path(f).stem);return part,dict(iou=round(o['iou'],3),photo=str(f),front=[round(float(v),3) for v in -o['R'][2]],up=[round(float(v),3) for v in -o['R'][1]],near=round(o['near'],2),drawn=px is not None)
def test():
 def box(w,d,h,o=(0,0,0)):
  c=np.array([[x,y,z] for x in(0,w) for y in(0,d) for z in(0,h)],float)+o;f=[(0,1,3),(0,3,2),(4,6,7),(4,7,5),(0,4,5),(0,5,1),(2,3,7),(2,7,6),(0,2,6),(0,6,4),(1,5,7),(1,7,3)];return c[np.array(f)]
 A=np.concatenate([box(10,3,2),box(3,3,7,(0,0,2)),box(2,6,2,(8,0,0))]);B=np.concatenate([box(10,3,2),box(3,3,3,(4,0,2)),box(2,9,2,(8,0,0))]);R=turn(np.array([.5,.9,.2]))@look(np.array([.4,.7,-.5]));T=(A-5)/12;q,_=seen(T,R,.3);m=paint(place(q,300),300)
 g,b=solve(A,m)['iou'],solve(B,m)['iou'];print('same shape',round(g,3),'other shape',round(b,3));v=-R[2];e=solve(A,m,side=v);w=float(-e['R'][2]@v);print('from the side given',round(e['iou'],3),'within',round(np.degrees(np.arccos(min(1,w)))),'degrees');kn=lambda t:solve(A,m,known=[R[2],-turn(R[2]*np.deg2rad(t))@R[1],25]);h,l=kn(0),kn(90);t1,t2=(solve(A,m,known=[R[2],-turn(R[2]*np.deg2rad(t))@R[1],1]) for t in(0,20));print('held within one degree',round(t1['iou'],3),'held on a wrong side',round(t2['iou'],3));print('camera told',round(h['iou'],3),'told a quarter turn off',round(l['iou'],3));a=np.full((200,200,3),255,np.uint8);cv.rectangle(a,(40,40),(160,150),(20,20,20),2);c=a.copy();cv.rectangle(c,(40,40),(160,150),(150,150,60),-1);from tempfile import TemporaryDirectory as Y;y=Y();cv.imwrite(y.name+'/a.png',a);cv.imwrite(y.name+'/c.png',c);ink=(inked(y.name+'/a.png'),inked(y.name+'/c.png'));print('line drawing known as one',ink[0],'photo taken for one',ink[1]);y.cleanup();ok=ink==(True,False) and g>.97 and b<LEAST and e['iou']>.97 and w>.5 and h['iou']>.97 and l['iou']<LEAST and t1['iou']>.97 and t2['iou']<LEAST;print('self-test','passed' if ok else 'FAILED');return ok
def main():
 a=sys.argv[1:]
 if '--test' in a:sys.exit(0 if test() else 1)
 get=lambda k,d=None:a[a.index(k)+1] if k in a else d
 M=Path(a[0])
 if get('--shape'):z=np.load(get('--shape'));T,N=z['T'].astype(float),z['N']
 else: # the finished model
  from assembly_check import named
  G=named(M.resolve())
  if not G:sys.exit('no finished model to compare: export it, or give --shape')
  T,N=G[0]/1000,[str(n).split('/')[0] for n in G[1]]
 names=np.array([re.sub(r'~.*','',str(n)) for n in N]);D=json.loads((M/'drawings.json').read_text(encoding='utf8'));(M/'proof/pose').mkdir(parents=True,exist_ok=True);J=[];skip=[];least={};bare=0
 for p in D['parts']:
  if get('--only') and p['part']!=get('--only'):continue
  t=p.get('match')
  if t and t.get('pose_skip'):print(f"by eye {p['part']}: {t['pose_skip']}" if len(t['pose_skip'])>=25 else f"POSE {p['part']}: pose_skip needs a reason of 25 letters");continue
  if not t or t.get('drawing'):continue
  pp=t.get('pose_pieces');w=[k[1:] for k in pp if k[0]=='!'] if pp else list((t.get('without') or {}));pos=[k for k in pp or p['pieces'] if k[0]!='!'];ok=lambda n:any(fnmatch.fnmatch(n,k) for k in pos) and not any(fnmatch.fnmatch(n,k) for k in w)
  L=t.get('pose_outline') or t.get('outline') or [];L=[L] if isinstance(L,dict) else L;px=None
  if t.get('photo') and not t.get('pose_photos') and (t.get('pose_traced') or inked(t['photo'],t.get('box'))):
   L=[l for l in L if len(l.get('px',[]))>=8 and l.get('on')]
   if not L:print(f"POSE {p['part']}: {Path(t['photo']).name} is a line drawing; trace the outline of the part on it (match.outline), add a photo of the loose part (pose_photos) or say why neither goes (pose_skip)");bare+=1;continue
   l=max(L,key=lambda l:len(l['px']));px=l['px'];ok=lambda n,on=([l['on']] if isinstance(l['on'],str) else l['on']):any(fnmatch.fnmatch(n,k) for k in on)
  k=np.isin(names,[n for n in set(names) if ok(n)])
  if not k.any():continue
  fs=[(f,None) for f in t.get('pose_photos',[])] or ([(t['photo'],t.get('box'))] if t.get('photo') else []);gone=t.get('pose_leave',{});J+=[(p['part'],T[k],f,b,M/'proof/pose'/(re.sub(r'\W+','_',p['part'])+f'_{j}.jpg'),gone.get(Path(f).stem),t.get('pose_from',{}).get(Path(f).stem),t.get('front') if Path(f).stem==Path(t.get('photo') or '').stem else None,px) for j,(f,b) in enumerate(fs)];least[p['part']]=(t.get('pose_least',LEAST),t.get('pose_why',''),bool(gone))
 from concurrent.futures import ProcessPoolExecutor as E
 bad=bare;out={};views={}
 with E(int(get('--jobs',6))) as e:
  for part,r in e.map(one,J):
   if r is None:skip.append(part);continue
   if r['iou']>out.get(part,{}).get('iou',0):out[part]={**r,'all':out.get(part,{}).get('all',[])}
   out[part]['all'].append([Path(r['photo']).stem,r['iou']]);views.setdefault(part,{})[Path(r['photo']).stem]={k:r[k] for k in('iou','front','up','drawn')}
  for part,r in out.items():
   l,w,cut=least[part];low=min(b for _,b in r['all']);f=r['iou']<l or low<min(EACH,l) or ((l<LEAST or cut) and len(w)<25);bad+=f;print(('POSE ' if f else 'ok   ')+f"{part}: outline overlaps {r['iou']:.2f} (at least {l:.2f}) with {Path(r['photo']).name}"+(' ('+', '.join(f'{b:.2f}' for _,b in r['all'])+')' if len(r['all'])>1 else '')+('' if not f else ': look at proof/pose, red is model without photo, blue is photo without model'))
 skip=[k for k in dict.fromkeys(skip) if k not in out]
 if skip:print('no even background, compare by eye:',', '.join(skip))
 f=M/'proof/pose.json';old=json.loads(f.read_text(encoding='utf8')) if f.is_file() else {};keep={k:v for k,v in old.items() if k not in out and any(k==p['part'] for p in D['parts'])} # a run for one part leaves the others standing
 for k,v in out.items():v['views']=views[k]
 f.write_text(json.dumps({**keep,**out},indent=1),encoding='utf8');sys.exit(1 if bad else 0)
if __name__=='__main__':main()
