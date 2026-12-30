"""python light_check.py MODEL_FOLDER [--fast]      python light_check.py --test
The quick look over a finished model, in about a minute: nothing about photos or parts lists, only whether the files themselves are right.
 maps      every material has its color, normal and roughness/metal map, in the right slot, from the right sheet, up to date, facing the right way; metal is metal; no black holes
 text      every word and label can be read: looked at square on, its letters are sharp and stand out, are not mirrored or upside down, and say what they should
 labels    they sit where fit.json puts them, on their own part, clear of screws and edges; words nobody listed are found too
 places    no part floats, sinks, flickers or is turned inside out; all four levels have the same size and place and keep every part
 textures  nothing flat, stretched, blurred, unpainted or broken off at a join
Writes checks/light.txt and checks/light.jpg: the model from six sides, its four levels, every label close up, every map. LOOK lines are for your eyes: open the picture.
In fit.json each row of "prints" may also say:
 "text": "ULTOR 7000"   what it reads. With it the check compares; without it you only get told what was read
 "on": "case_back*"     the piece it belongs on (needs art/islands.json)
 "worn": true           rubbed or faded on the real one too; "moulded": true: raised letters without paint; "symbol": true: a picture, no words; "turned": "why": really upside down on the real thing
 "arc": .0089           words set round a circle of this radius, heads outward ("size" = length along the arc, height): straightened before they are read
 "covered": "photo and why": another part really hides some of it; only what lies on its own surface is looked at
--fast leaves out the slow checks of the whole shape (fit, far levels, triangles)."""
import sys,json,re,struct,subprocess,shutil,tempfile,time
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
from pathlib import Path
import numpy as np,cv2 as cv
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fit_check import load,pixels,axes,place
from print_check import light
import run_checks
SHARP=(5.,8.)      # letters lower than this many texture pixels are mush; below the second they are soft
STANDS=(1.8,3.)    # contrast of ink and ground (WCAG): below the first nobody can read it, below the second only close by
READ=.7            # share of the letters the text reader must get right
unit=lambda v:np.asarray(v,float)/np.linalg.norm(v)
clean=lambda s:re.sub(r'[^0-9a-z]','',s.lower())
class Glb:
 "One level with the pictures inside it."
 def __init__(s,path):
  s.path=Path(path);s.G=load(path)
  with open(path,'rb') as f:h=f.read(20);s.doc=json.loads(f.read(struct.unpack_from('<I',h,12)[0]));f.read(8);s.at=f.tell()
  s.mats=s.doc.get('materials',[]);s.kept={}
 def slot(s,m,k):
  q=s.mats[m];p=q.get('pbrMetallicRoughness',{});return {'color':p.get('baseColorTexture'),'orm':p.get('metallicRoughnessTexture'),'normal':q.get('normalTexture'),'ao':q.get('occlusionTexture'),'glow':q.get('emissiveTexture')}[k]
 def raw(s,m,k):
  t=s.slot(m,k)
  if t is None:return None
  im=s.doc['images'][s.doc['textures'][t['index']]['source']]
  if 'bufferView' not in im:p=s.path.parent/im.get('uri','');return p.read_bytes() if p.is_file() else None
  v=s.doc['bufferViews'][im['bufferView']]
  with open(s.path,'rb') as f:f.seek(s.at+v.get('byteOffset',0));return f.read(v['byteLength'])
 def image(s,m,k,small=False):
  if (m,k,small) not in s.kept:
   b=s.raw(m,k);s.kept[m,k,small]=None if b is None else cv.imdecode(np.frombuffer(b,np.uint8),cv.IMREAD_REDUCED_COLOR_4 if small else cv.IMREAD_COLOR)
  return s.kept[m,k,small]
def spots(G,m,n=6000,seed=1):
 "Texture places of n points spread evenly over the surface of one material."
 k=np.flatnonzero(G['mat']==m);T,U=G['T'][k],G['uv'][k];a=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1);r=np.random.default_rng(seed)
 if not len(k) or a.sum()<=0:return np.zeros((0,2))
 i=r.choice(len(k),n,p=a/a.sum());u,v=r.random(n),r.random(n);f=u+v>1;u[f],v[f]=1-u[f],1-v[f];return U[i,0]*(1-u-v)[:,None]+U[i,1]*u[:,None]+U[i,2]*v[:,None]
def at(im,uv):h,w=im.shape[:2];return im[np.clip((uv[:,1]%1*h).astype(int),0,h-1),np.clip((uv[:,0]%1*w).astype(int),0,w-1)]
def facing(n,h,uv):
 "How well a normal map follows its height map: near 1 right, below 0 in y means that green points down (DirectX style)."
 H,W=h.shape[:2];s=min(1024/max(H,W),1);h=cv.resize(h.astype(np.float32),None,fx=s,fy=s,interpolation=cv.INTER_AREA) if s<1 else h.astype(np.float32);n=cv.resize(n,h.shape[1::-1],interpolation=cv.INTER_AREA).astype(np.float32)
 h=cv.GaussianBlur(h,(0,0),1.);x,y=cv.Sobel(h,cv.CV_32F,1,0),cv.Sobel(h,cv.CV_32F,0,1);p=lambda q:at(q,uv).astype(float);nx,ny,x,y=p(n[...,2])-127.5,p(n[...,1])-127.5,p(x),p(y)
 def c(a,b):
  k=np.abs(b)>np.percentile(np.abs(b),70) # flat places say nothing
  return float(np.corrcoef(a[k],b[k])[0,1]) if k.sum()>50 and a[k].std()>.5 and b[k].std()>1e-6 else None
 return c(nx,-x),c(ny,y)
def maps(L,d,out):
 "The pictures inside the files."
 A=L[0]
 if not A.mats:out.append(('FAIL','maps','the model has no material at all'));return
 sheets={p.name[:-len('_BaseColor.png')]:p for p in d.glob('maps/*_BaseColor.png')};thumb={k:cv.imread(str(p),cv.IMREAD_REDUCED_COLOR_8) for k,p in sheets.items()}
 def one(m):
  o=[];n=A.G['names'][m];uv=spots(A.G,m)
  if not len(uv) or np.isnan(uv).any():return o if not len(uv) else [('FAIL','maps',f'{n}: no texture layout')]
  im={k:A.image(m,k) for k in('color','normal','orm')}
  for k,w in(('color','color'),('normal','normal'),('orm','roughness and metal')):
   if im[k] is None:o.append(('FAIL','maps',f'{n}: its {w} map is missing'))
  size={k:v.shape[:2] for k,v in im.items() if v is not None}
  for k,(h,w) in size.items():
   if h&(h-1) or w&(w-1):o.append(('FAIL','maps',f'{n}: the {k} map is {w} x {h}, not a power of two'))
  if len(set(size.values()))>1:o.append(('LOOK','maps',f'{n}: its maps have different sizes: '+', '.join(f'{k} {v[1]} x {v[0]}' for k,v in size.items())))
  if im['color'] is not None:
   c=at(im['color'],uv).astype(float);b=c.mean(0)
   if b[0]>200 and 95<b[1]<160 and 95<b[2]<160 and c.std(0).max()<45:o.append(('FAIL','maps',f'{n}: the color slot holds a normal map'))
   dark=(c.max(1)<4).mean();mag=((c[:,0]>235)&(c[:,2]>235)&(c[:,1]<25)).mean()
   if dark>.05:o.append(('FAIL','maps',f'{n}: {100*dark:.0f}% of its surface is pure black: a hole in the color map'))
   if mag>.002:o.append(('FAIL','maps',f'{n}: {100*mag:.1f}% of its surface is the pink of a missing texture'))
   key=n.split('_LOD')[0]
   if key in thumb:
    q=at(cv.resize(im['color'],thumb[key].shape[1::-1],interpolation=cv.INTER_AREA),uv).astype(float);D={k:np.abs(at(cv.resize(t,thumb[key].shape[1::-1],interpolation=cv.INTER_AREA),uv).astype(float)-q).mean() for k,t in thumb.items()};b=min(D,key=D.get)
    if D[key]>6 and b!=key and D[b]<D[key]/2:o.append(('FAIL','maps',f'{n}: wears the color map of {b}'))
    elif D[key]>9:o.append(('FAIL','maps',f'{n}: the color inside the model is not the one in maps/ (off by {D[key]:.0f} of 255): export it again'))
  if im['normal'] is not None:
   q=at(im['normal'],uv).astype(float)[:,::-1]/127.5-1;l=np.linalg.norm(q,axis=1)
   if q[:,2].mean()<.6 or np.percentile(np.abs(l-1),90)>.2:o.append(('FAIL','maps',f'{n}: the normal slot does not hold a normal map (mean {np.round(q.mean(0),2).tolist()})'))
   else:
    if np.percentile(np.hypot(q[:,0],q[:,1]),98)<.01:o.append(('LOOK','maps',f'{n}: its normal map is empty, no relief at all. Only polished metal or glass looks like that'))
    h=d/f"maps/{n.split('_LOD')[0]}_Height.png"
    if h.is_file():
     x,y=facing(im['normal'],cv.imread(str(h),cv.IMREAD_ANYDEPTH|cv.IMREAD_GRAYSCALE),uv)
     for v,w in((x,'red: left and right are swapped'),(y,'green: it points down, as in DirectX, dents look like bumps')):
      if v is not None and v<-.25:o.append(('FAIL','maps',f'{n}: normal map is the wrong way round in {w} (follows the height map by {v:.2f})'))
  if im['orm'] is not None:
   p=at(im['orm'],uv).astype(float)/255;r,me=p[:,1],p[:,0];f=A.mats[m].get('pbrMetallicRoughness',{})
   if r.std()<.004:o.append(('FAIL','maps',f'{n}: its roughness is one value everywhere ({r.mean():.2f})'))
   if (r<.03).mean()>.05:o.append(('FAIL','maps',f'{n}: {100*(r<.03).mean():.0f}% of it is a perfect mirror, rough below .03'))
   half=((me>.25)&(me<.75)).mean()
   if half>.2:o.append(('LOOK','maps',f'{n}: {100*half:.0f}% of it is half metal. Real things are metal or not, only dirt and rust lie between'))
   if im['color'] is not None:
    k=me>.8;v=light(at(im['color'],uv)[:,::-1])
    if k.sum()>200 and (v[k]<.02).mean()>.5:o.append(('LOOK','maps',f'{n}: most of its metal has a nearly black color and will look like a hole, not like metal'))
   for k in('metallicFactor','roughnessFactor'):
    if f.get(k,1)<.99:o.append(('FAIL','maps',f'{n}: {k} is {f[k]}, so the map does not show at full strength'))
   if A.slot(m,'ao') is not None and (p[:,2]<.06).mean()>.35:o.append(('FAIL','maps',f'{n}: its shadow map is black over {100*(p[:,2]<.06).mean():.0f}% of it'))
  for l in range(1,len(L)): # the far levels wear the same pictures
   B=L[l];j=next((i for i,q in enumerate(B.G['names'][:-1]) if q.split('_LOD')[0]==n.split('_LOD')[0]),None)
   if j is None:continue
   for k in('color','normal','orm'):
    if A.slot(m,k) is not None and B.slot(j,k) is None:o.append(('FAIL','maps',f'LOD{l} {n}: its {k} map is missing'))
   if A.slot(m,'color') is not None and B.slot(j,'color') is not None:
    x,y=A.image(m,'color',True),B.image(j,'color',True);q=np.abs(cv.resize(x,(256,256),interpolation=cv.INTER_AREA).astype(float)-cv.resize(y,(256,256),interpolation=cv.INTER_AREA)).mean() if x is not None and y is not None else 99
    if q>9:o.append(('FAIL','maps',f'LOD{l} {n}: wears another color map than LOD0'))
  return o
 used=[m for m in range(len(A.mats)) if (A.G['mat']==m).any()]
 with ThreadPoolExecutor(3) as pool:
  for o in pool.map(one,used):out+=o
 bare=(A.G['mat']<0).sum()
 if bare:out.append(('FAIL','maps',f'{bare} triangles have no material'))
def straight(p,q,x,y,z,W,H,px):
 "A word on an arc laid out flat: the picture q was taken large enough for the whole arc."
 R=p['arc'];im,on,dens,I=q;h,w=on.shape;gx,gy=np.meshgrid((np.arange(int(W*px))+.5)/px-W/2,H/2-(np.arange(int(H*px))+.5)/px);a=gx/R;u=(R+gy)*np.sin(a);v=(R+gy)*np.cos(a)-R;mx,my=((u*px+w/2-.5).astype(np.float32),(h/2-v*px-.5).astype(np.float32));near=lambda k:cv.remap(k.astype(np.float32),mx,my,cv.INTER_NEAREST,borderMode=cv.BORDER_CONSTANT,borderValue=-1)
 return cv.remap(im,mx,my,cv.INTER_LINEAR,borderMode=cv.BORDER_CONSTANT,borderValue=(128,128,128)),near(on)>0,dens,near(I).astype(int)
def look(A,p,x,y,z,W,H,px,**k):
 "One label square on: only its own surface where the list says another part hides it, unrolled where it runs round a circle."
 c=np.array(p['at'],float);front=.0008 if p.get('covered') else .03
 if not p.get('arc'):return window(A,c,x,y,z,W,H,px,front=front,**k)
 R=p['arc'];s=min(W/2/R,np.pi/2);w=2*(R+H)*np.sin(s);h=2*(R-(R-H/2)*np.cos(s))+H;return straight(p,window(A,c,x,y,z,w,h,px,front=front,**k),x,y,z,W,H,px)
def window(A,c,x,y,z,W,H,px,deep=.03,slot='color',front=.03):
 "Square-on picture of a small place, px picture points per metre: color, whether something is there, texture pixels per metre, triangle."
 T=A.G['T'];nx,ny=max(8,int(W*px)),max(8,int(H*px));X,Y,Z=(T-c)@x,(T-c)@y,(T-c)@z;k=np.flatnonzero((X.min(1)<W/2)&(X.max(1)>-W/2)&(Y.min(1)<H/2)&(Y.max(1)>-H/2)&(Z.min(1)<deep)&(Z.max(1)>-deep))
 P=np.stack([(X[k]+W/2)*px-.5,(H/2-Y[k])*px-.5],-1);B=np.full((ny,nx),-1e9);I=np.full((ny,nx),-1);UV=np.zeros((ny,nx,2),np.float32)
 for i,t in enumerate(k):
  a,b,q=P[i];D=(b[0]-a[0])*(q[1]-a[1])-(b[1]-a[1])*(q[0]-a[0])
  if D>=-1e-9:continue # turned away from us
  x0,y0=np.maximum(np.ceil(P[i].min(0)),0).astype(int);x1,y1=np.minimum(np.floor(P[i].max(0)),(nx-1,ny-1)).astype(int)
  if x1<x0 or y1<y0:continue
  gx,gy=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1));v=((gx-a[0])*(q[1]-a[1])-(gy-a[1])*(q[0]-a[0]))/D;w=((b[0]-a[0])*(gy-a[1])-(b[1]-a[1])*(gx-a[0]))/D;u=1-v-w;zz=u*Z[t,0]+v*Z[t,1]+w*Z[t,2];S=np.s_[y0:y1+1,x0:x1+1];g=(u>=-1e-6)&(v>=-1e-6)&(w>=-1e-6)&(zz>B[S])&(zz<front)
  if not g.any():continue
  B[S]=np.where(g,zz,B[S]);I[S]=np.where(g,t,I[S]);U=A.G['uv'][t];UV[S]=np.where(g[...,None],u[...,None]*U[0]+v[...,None]*U[1]+w[...,None]*U[2],UV[S])
 on=I>=0;out=np.full((ny,nx,3),128,np.uint8);dens=[]
 for m in np.unique(A.G['mat'][I[on]]) if on.any() else []:
  im=A.image(m,slot) if m>=0 else None;g=on&(A.G['mat'][np.maximum(I,0)]==m)
  if im is None:continue
  h,w=im.shape[:2];r=cv.remap(im,(UV[...,0]%1*w-.5).astype(np.float32),(UV[...,1]%1*h-.5).astype(np.float32),cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE);out[g]=r[g]
  t,n=np.unique(I[g],return_counts=True)
  for j,q in zip(t,n):
   U=A.G['uv'][j]*(w,h);e,q_=U[1]-U[0],U[2]-U[0];a=abs(e[0]*q_[1]-e[1]*q_[0]);b=np.linalg.norm(np.cross(T[j,1]-T[j,0],T[j,2]-T[j,0]))
   if b>0:dens.append((q,np.sqrt(a/b)))
 dens=float(np.average([b for _,b in dens],weights=[a for a,_ in dens])) if dens else 0.
 return out,on,dens,I
OCR=r"""param([string]$list)
[Console]::OutputEncoding=[Text.Encoding]::UTF8
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null=[Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime];$null=[Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime];$null=[Windows.Graphics.Imaging.BitmapDecoder,Windows.Graphics,ContentType=WindowsRuntime]
$m=([System.WindowsRuntimeSystemExtensions].GetMethods()|?{$_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'})[0]
function W($t,$r){$x=$m.MakeGenericMethod($r).Invoke($null,@($t));$x.Wait(-1)|Out-Null;$x.Result}
$e=[Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages();if($null -eq $e){exit 3}
$i=0;foreach($f in Get-Content -Encoding UTF8 $list){
$s=W ([Windows.Storage.StorageFile]::GetFileFromPathAsync($f)) ([Windows.Storage.StorageFile]);$t=W ($s.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
$d=W ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($t)) ([Windows.Graphics.Imaging.BitmapDecoder]);$b=W ($d.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap]);$r=W ($e.RecognizeAsync($b)) ([Windows.Media.Ocr.OcrResult])
foreach($l in $r.Lines){foreach($w in $l.Words){$q=$w.BoundingRect;"$i`t$([int]$q.X)`t$([int]$q.Y)`t$([int]$q.Width)`t$([int]$q.Height)`t$($w.Text)"}};$t.Dispose();$i++}
"""
def read(pics):
 "[[(word, x, y, w, h)]] for each picture with the text reader of Windows, or tesseract where that is installed. None: this computer has neither."
 if not pics:return []
 out=[[] for _ in pics]
 with tempfile.TemporaryDirectory() as t:
  t=Path(t).resolve();F=[]
  for i,p in enumerate(pics):F.append(t/f'{i}.png');cv.imwrite(str(F[-1]),p)
  if sys.platform=='win32':
   (t/'r.ps1').write_text(OCR,encoding='utf-8-sig');(t/'l.txt').write_text('\n'.join(map(str,F)),encoding='utf8');r=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(t/'r.ps1'),str(t/'l.txt')],capture_output=True)
   if r.returncode==0:
    for l in r.stdout.decode('utf8','replace').splitlines():
     q=l.split('\t')
     if len(q)==6 and q[0].isdigit():out[int(q[0])].append((q[5],*map(int,q[1:5])))
    return out
  if shutil.which('tesseract'):
   for i,f in enumerate(F):
    for l in subprocess.run(['tesseract',str(f),'-','--psm','11','tsv'],capture_output=True).stdout.decode('utf8','replace').splitlines()[1:]:
     q=l.split('\t')
     if len(q)>11 and q[11].strip() and float(q[10])>40:out[i].append((q[11],*map(int,q[6:10])))
   return out
 return None
def letters(g):
 "Height in picture points of a typical letter, and contrast of ink and ground."
 q=light(np.repeat(g[...,None],3,2));m=np.median(q);n=max(3,int(.03*q.size));s=np.sort(q.ravel());r=lambda a,b:(max(a,b)+.05)/(min(a,b)+.05);C=float(max(r(m,np.median(s[:n])),r(m,np.median(s[-n:]))))
 t,b=cv.threshold(g,0,255,cv.THRESH_BINARY+cv.THRESH_OTSU);b=255-b if (b>0).mean()>.5 else b;k,_,S,_=cv.connectedComponentsWithStats(b);h,w=g.shape;S=S[1:];E=S[(S[:,4]>max(8,.0004*h*w))&(S[:,2]<.2*w)&(S[:,3]>.06*h)];S=S[(S[:,3]>max(4,.03*h))&(S[:,3]<.97*h)&(S[:,2]<3*S[:,3])&(S[:,2]*12>S[:,3])&(S[:,4]>8)]
 cut=max((E[:,1]<=1).sum(),(E[:,1]+E[:,3]>=h-1).sum(),((E[:,0]<=1)&(E[:,3]<.4*h)).sum(),((E[:,0]+E[:,2]>=w-1)&(E[:,3]<.4*h)).sum()) # letters that run out over the upper or lower edge
 return (float(np.median(S[:,3])) if len(S) else None),C,int(cut)
LOOKS=dict(upright=lambda g:g,left=lambda g:np.rot90(g).copy(),right=lambda g:np.rot90(g,3).copy(),mirrored=lambda g:g[:,::-1].copy(),over=lambda g:g[::-1,::-1].copy())
def raised(n):n=n[...,::-1].astype(float)-127.5;return stretchd(np.clip(128+n[...,0]-n[...,1],0,255)) # letters moulded into a surface show in its relief, not in its color
def stretchd(g):a,b=np.percentile(g,(1,99));return np.clip((g.astype(float)-a)/max(b-a,8)*255,0,255).astype(np.uint8)
def score(want,got):
 a,b=clean(want),clean(got)
 return sum(m.size for m in SequenceMatcher(None,a,b,False).get_matching_blocks() if m.size>1 or len(a)<4)/max(1,len(a))
def labels(A,S,names,out,tiles):
 "Every print of fit.json looked at square on, and read."
 R=S.get('prints',[]);P=[]
 for p in R:
  z,y=unit(p['normal']),unit(p['up']);x=unit(np.cross(y,z));y=np.cross(z,x);W,H=p.get('whole',p['size']);c=np.array(p['at'],float);px=min(max(1000/max(W,H),200/min(W,H)),2400/max(W,H));_,_,dens,_=look(A,p,x,y,z,W,H,120/max(W,H));px=min(max(px,min(dens*1.5,2400/max(W,H))),2400/max(W,H));im,on,dens,I=look(A,p,x,y,z,W,H,px);P.append((p,im,on,dens,px,I,z,y))
 T={};grey=[stretchd(cv.cvtColor(q[1],cv.COLOR_BGR2GRAY)) for q in P];form=set()
 for i,q in enumerate(P):
  if q[0].get('moulded') or letters(cv.cvtColor(q[1],cv.COLOR_BGR2GRAY))[1]<1.25: # nothing in the color: is it moulded in?
   p,z,y=q[0],q[6],q[7];W,H=p.get('whole',p['size']);n=look(A,p,np.cross(y,z),y,z,W,H,q[4],slot='normal')[0]
   if p.get('moulded') or n.astype(float)[...,1:].std()>6:form.add(i);grey[i]=raised(n)
 todo=[i for i,q in enumerate(P) if not q[0].get('symbol') and q[2].mean()>=.6];got=[]
 def ask(L):
  "Reads these labels in these positions, dark on light and light on dark."
  q=[(i,k,v) for i in L[0] for k in L[1] for v in(0,1)];w=read([cv.copyMakeBorder(LOOKS[k](255-grey[i] if v else grey[i]),40,40,40,40,cv.BORDER_REPLICATE) for i,k,v in q])
  if w is not None:
   for (i,k,v),x in zip(q,w):T.setdefault((i,k),[]).append(' '.join(t[0] for t in x))
  return w
 good=lambda i:any((score(P[i][0]['text'],t)>=READ) if P[i][0].get('text') else len(clean(t))>7 for t in T.get((i,'upright'),[]))
 if todo:
  got=ask((todo,['upright']))
  if got is None:out.append(('LOOK','text','no text reader on this computer (Windows has one, elsewhere install tesseract): read every label in checks/light.jpg yourself'))
  else: # only what did not read well is turned round and tried again
   again=[i for i in todo if not good(i)]
   if again:ask((again,[k for k in LOOKS if k!='upright']))
 for i,(p,im,on,dens,px,I,z,y) in enumerate(P):
  n=p['name'];g=cv.cvtColor(im,cv.COLOR_BGR2GRAY);h,C,cut=letters(g);im=im if i not in form else cv.cvtColor(grey[i],cv.COLOR_GRAY2BGR);tall=h/px*dens if h else None;worn=bool(p.get('worn') or p.get('covered'));bad=[];say=lambda a,b,t:(out.append((a,b,f'{n}: {t}')),bad.append(a))
  if on.mean()<.6:say('FAIL','labels',f'only {100*on.mean():.0f}% of its place is there: it hangs over an edge or lies on nothing');tiles.append((n,im,'FAIL','not there'));continue
  if i in form:
   h=tall=None;cut=0
   if grey[i].astype(float).std()<8 or look(A,p,np.cross(y,z),y,z,*p.get('whole',p['size']),px,slot='normal')[0].astype(float)[...,1:].std()<3:say('FAIL','text','its letters should be moulded in, but the surface is smooth there')
   if not p.get('moulded') and not p.get('symbol'):say('LOOK','text','has no color of its own, only relief. Moulded letters say "moulded": true')
  elif C<1.25:say('FAIL','text','there is nothing printed where fit.json says it is')
  elif C<STANDS[0] and not worn:say('FAIL','text',f'too faint to read, contrast {C:.1f}')
  elif C<STANDS[1] and not worn:say('LOOK','text',f'faint, contrast {C:.1f}')
  if tall is not None and not p.get('symbol'):
   if tall<SHARP[0]:say('FAIL','text',f'its letters are only {tall:.1f} texture pixels high ({h/px*1000:.1f} mm): give this label more texture')
   elif tall<SHARP[1]:say('LOOK','text',f'its letters are {tall:.1f} texture pixels high ({h/px*1000:.1f} mm), soft from close by')
  if cut>2 and not p.get('symbol'):say('FAIL','labels',f'its place in fit.json cuts through {cut} letters: give the true middle and size')
  said='';want=str(p.get('text','')).strip()
  if got is not None and not p.get('symbol'):
   best=lambda k:max(T.get((i,k),['']),key=lambda t:score(want,t) if want else len(clean(t)));v={k:(score(want,best(k)) if want else len(clean(best(k)))) for k in LOOKS};up=max(('upright','left','right'),key=v.get);said=best(up)
   back='mirrored, as in a mirror' if v['mirrored']>=v['over'] else 'upside down';b=max(v['mirrored'],v['over'])
   if want:
    if v[up]>=READ:pass
    elif b>=.6 and b>v[up]+.2 and not p.get('turned'):say('FAIL','text',f'is {back}')
    elif len(clean(want))<4 or worn or p.get('moulded'):say('LOOK','text',f'should say "{want}", the reader sees "{said[:60]}"')
    else:say('FAIL','text',f'should say "{want}", but reads "{said[:80]}"')
   elif b>=6 and b>2*v[up]+2 and not p.get('turned'):say('FAIL','text',f'is {back}')
   elif len(clean(said))<2:say('FAIL','text','no word can be made out at its place. Either the place in fit.json is wrong or nobody can read it; a picture without words says "symbol": true')
   else:say('LOOK','text',f'reads "{said[:80]}". Right? Then write it in fit.json as "text"')
  if y[2]<-.3 and abs(z[2])<.8 and not p.get('turned'):say('FAIL','labels','stands on its head for somebody in front of it; write "turned" with the reason if the real one does')
  if names is not None:
   t,k=np.unique([str(names[j]).split('~')[0] for j in I[I>=0][::7]],return_counts=True);on_=t[k.argmax()]
   if p.get('on'):
    import fnmatch
    if not any(fnmatch.fnmatch(on_,q) for q in([p['on']] if isinstance(p['on'],str) else p['on'])):say('FAIL','labels',f"should be on {p['on']}, but sits on {on_ or 'an unnamed piece'}")
   n=f'{n}, on {on_}'
  tiles.append((n,im,'FAIL' if 'FAIL' in bad else 'LOOK' if bad else 'ok',f'reads: {said[:60]}' if said else 'symbol' if p.get('symbol') else ''))
SIDES=dict(front=(0,-1,0),back=(0,1,0),left=(-1,0,0),right=(1,0,0),top=(0,0,1),below=(0,0,-1))
WIDE=1500 # points across the six pictures
def view(A,d,size,small=True,px=None):
 "The painted model from one side with a little daylight -> picture, step, corner, pixel depth to place"
 T=A.G['T'];step=size/(px or WIDE);k=np.flatnonzero(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0])@unit(d)>0);p,h,f,up,(H,W),back=pixels(T[k],d,step);f=k[f];i=np.flatnonzero(np.r_[True,p[1:]!=p[:-1]]);i=i[up[i]];p,h,f=p[i],h[i],f[i];X=back(p,h);im=np.full((H*W,3),246.,np.float32);a=T[f,0];e,g=T[f,1]-a,T[f,2]-a;s=X-a;aa,bb,cc,dd,ee=[(q*r).sum(1) for q,r in((e,e),(e,g),(g,g),(s,e),(s,g))];D=np.where(np.abs(aa*cc-bb*bb)<1e-20,1,aa*cc-bb*bb);v=(cc*dd-bb*ee)/D;w=(aa*ee-bb*dd)/D;U=A.G['uv'][f];uv=U[:,0]*(1-v-w)[:,None]+U[:,1]*v[:,None]+U[:,2]*w[:,None];M=A.G['mat'][f];n=np.cross(e,g);n/=np.linalg.norm(n,axis=1)[:,None]+1e-15;ax=axes(d);L=unit(ax[2]*1.+ax[1]*.7-ax[0]*.45);s_=.42+.62*np.clip(n@L,0,1)
 for m in np.unique(M):
  k=M==m;t=A.image(m,'color',small) if m>=0 else None;im[p[k]]=(at(t,np.nan_to_num(uv[k])).astype(np.float32) if t is not None else 150)*s_[k][:,None]
 return np.clip(im.reshape(H,W,3)[::-1],0,255).astype(np.uint8),step,X,p,(H,W)
def loose_words(A,S,V,out):
 "Words that show on the model but stand on no list, and words that must never be there."
 W=[s for s in V];got=read([stretchd(cv.cvtColor(V[s][0],cv.COLOR_BGR2GRAY)) for s in W]);never=[]
 if got is None:return
 r=run_checks.HERE.parent/'rules.json'
 if r.is_file():never=[clean(w) for w in json.loads(r.read_text(encoding='utf8')).get('never_print',[]) if clean(w)]
 for s,w in zip(W,got):
  im,step,X,p,(H,Wd)=V[s];Z=np.full(H*Wd,-1);Z[p]=np.arange(len(p));Z=Z.reshape(H,Wd)[::-1];new=[]
  for t,x,y,a,b in w:
   c=clean(t);q=Z[min(H-1,y+b//2),min(Wd-1,x+a//2)]
   if q<0 or len(c)<3:continue
   if any(k in c for k in never):out.append(('FAIL','labels',f'the word "{t}" is on the list of words that must never be printed, at {place(X[q])}'));continue
   if len(c)<4 or not re.search('[a-z]{3}',c) or len(set(c))<3:continue
   if not any(abs((X[q]-o['at'])@unit(np.cross(o['up'],o['normal'])))<max(o.get('whole',o['size']))*.6+.004 and np.linalg.norm(X[q]-o['at'])<max(o.get('whole',o['size']))*.75+.006 for o in S.get('prints',[])):new.append(f'"{t}" at {place(X[q])}')
  if new:out.append(('LOOK','labels',f'{s} side: '+', '.join(new[:6])+(f' and {len(new)-6} more' if len(new)>6 else '')+' look like words, but are not in "prints" of fit.json'))
def places(L,out):
 B=[(g.G['T'].reshape(-1,3).min(0),g.G['T'].reshape(-1,3).max(0)) for g in L];size=max(B[0][1]-B[0][0]);n=[len(g.G['T']) for g in L]
 for l in range(1,len(L)):
  o=max(np.abs(B[l][0]-B[0][0]).max(),np.abs(B[l][1]-B[0][1]).max())/size
  if o>(.012,.025,.045)[l-1]:out.append(('FAIL','places',f'LOD{l} is not in the same place or size as LOD0: off by {100*o:.1f}% of the model'))
  if n[l]>=n[l-1]:out.append(('FAIL','places',f'LOD{l} has {n[l]} triangles, not fewer than LOD{l-1} with {n[l-1]}'))
 lo,hi=B[0]
 if (np.maximum(lo,0)+np.maximum(-hi,0)>.25*size).any():out.append(('LOOK','places',f'the model stands far away from its own zero point: it reaches from {place(lo)} to {place(hi)}'))
 if size<.004 or size>40:out.append(('FAIL','places',f'it is {size:.3f} m big: wrong unit?'))
def tile(im,w,h,cap,col=(40,40,40)):
 a=np.full((h,w,3),246,np.uint8);k=min(w/im.shape[1],(h-24)/im.shape[0]);b=cv.resize(im,(max(1,int(im.shape[1]*k)),max(1,int(im.shape[0]*k))),interpolation=cv.INTER_AREA if k<1 else cv.INTER_CUBIC);y,x=24+(h-24-b.shape[0])//2,(w-b.shape[1])//2;a[y:y+b.shape[0],x:x+b.shape[1]]=b;cv.putText(a,cap.encode('ascii','replace').decode()[:w//8],(5,16),0,.45,col,1,cv.LINE_AA);return a
def sheet(rows,f):
 w=max(sum(t.shape[1] for t in r) for r in rows if r);o=[np.hstack(r+([np.full((r[0].shape[0],w-sum(t.shape[1] for t in r),3),246,np.uint8)] if sum(t.shape[1] for t in r)<w else [])) for r in rows if r];cv.imwrite(str(f),np.vstack(o),[cv.IMWRITE_JPEG_QUALITY,88])
COL=dict(FAIL=(30,30,210),LOOK=(0,120,200),ok=(60,130,40))
def check(d,fast=False,say=print,others=True):
 "-> [(FAIL or LOOK, group, sentence)]"
 t0=time.time();d=Path(d).resolve();N=run_checks.config(d)['name'];F=[d/f'game/{N}_LOD{l}.glb' for l in range(4)];out=[];gone=[f.name for f in F if not f.is_file()]
 if gone:out.append(('FAIL','places','missing files: '+', '.join(gone)))
 if not F[0].is_file():return out
 S=json.loads((d/'fit.json').read_text(encoding='utf8')) if (d/'fit.json').is_file() else {}
 if 'prints' not in S:out.append(('FAIL','labels','fit.json has no "prints": list every word and label, or write [] if there is none'))
 pool=ThreadPoolExecutor(1);rest=pool.submit(run_checks.run,d,'light',3) if others and not fast else None;L=[Glb(f) for f in F if f.is_file()];A=L[0];names=None
 try:
  from assembly_check import named
  q=named(d);names=q[1] if q else None
  if q:
   from full_check import stale
   if stale(*q[:2],A.G['uv']):names=None;out.append(('FAIL','places','the shape was built again after the game file was made (art/islands.json and game/ do not belong together): bake and export again'))
 except Exception as e:out.append(('LOOK','places',f'the pieces have no names here ({type(e).__name__})'))
 tiles=[];maps(L,d,out);labels(A,S,names,out,tiles);places(L,out);size=np.ptp(A.G['T'].reshape(-1,3),axis=0).max()
 with ThreadPoolExecutor(3) as p2:V=dict(zip(SIDES,p2.map(lambda s:view(A,SIDES[s],size,False),SIDES)));far=list(p2.map(lambda g:view(g,(-.75,-1,.55),size,True,700)[0],L))
 loose_words(A,S,V,out)
 if rest:
  G=dict(surface='textures',joins='textures',unpainted='textures',curves='places',fit='places',triangles='places',pieces='places',print='text')
  for n,(bad,t,_) in rest.result().items():
   if bad:out+=[('FAIL',G.get(n,'labels' if n in('cables and print','raised marks') else 'places'),f'{n}: {l.strip()[:230]}') for l in [q for q in t.splitlines() if q.strip() and (n!='triangles' or q.startswith('TOPOLOGY')) and not re.match(r'\s*(ok\b|class |[\w ]+ relief [\d.]+ rough)',q) or ': reads' in q][:14]]
 W=2000;rows=[[tile(V[s][0],W//3,460,s) for s in list(SIDES)[i:i+3]] for i in(0,3)]+[[tile(im,W//4,400,f"LOD{l}  {len(L[l].G['T'])} triangles") for l,im in enumerate(far)]]
 rows+=[[tile(im,W//4,250,f'{v}  {n}  {t}',COL[v]) for n,im,v,t in tiles[i:i+4]] for i in range(0,len(tiles),4)]
 M=[(f"{A.G['names'][m]} {k}",A.image(m,k,True)) for m in range(len(A.mats)) for k in('color','normal','orm') if (A.G['mat']==m).any()];M=[q for q in M if q[1] is not None];rows+=[[tile(im,W//6,W//6+24,n) for n,im in M[i:i+6]] for i in range(0,len(M),6)]
 c=d/'checks';c.mkdir(exist_ok=True);sheet(rows,c/'light.jpg');out=list(dict.fromkeys(out));out.sort(key=lambda q:(q[0]!='FAIL',['maps','text','labels','places','textures'].index(q[1])))
 text=[f'{a} {b}: {t}' for a,b,t in out]+[f"{'NOT OK' if any(q[0]=='FAIL' for q in out) else 'OK'}: {sum(q[0]=='FAIL' for q in out)} faults, {sum(q[0]=='LOOK' for q in out)} things to look at yourself, {time.time()-t0:.0f} s",f"Now open {c/'light.jpg'}: does every label sit straight, read right and belong there? Is any part missing, crooked or in the wrong color? Does any texture look flat, smeared or cut?"]
 (c/'light.txt').write_text('\n'.join(text)+'\n',encoding='utf8');say('\n'.join(text));return out

def write_glb(path,T,U,pics):
 "A small model for the self test: triangles in metres, Z up, one material."
 P=np.stack([T[...,0],T[...,2],-T[...,1]],-1).reshape(-1,3).astype('<f4');b=[P.tobytes(),U.reshape(-1,2).astype('<f4').tobytes()]+[cv.imencode('.png',i)[1].tobytes() for i in pics.values()];b=[q+b'\0'*(-len(q)%4) for q in b];o=np.cumsum([0]+[len(q) for q in b]);K=list(pics);t=lambda k:{'index':K.index(k)}
 m={'name':'Body_LOD0','pbrMetallicRoughness':{**({'baseColorTexture':t('color')} if 'color' in pics else {}),**({'metallicRoughnessTexture':t('orm')} if 'orm' in pics else {})},**({'normalTexture':t('normal')} if 'normal' in pics else {})}
 d=dict(asset={'version':'2.0'},scene=0,scenes=[{'nodes':[0]}],nodes=[{'mesh':0}],meshes=[{'primitives':[{'attributes':{'POSITION':0,'TEXCOORD_0':1},'material':0}]}],materials=[m],textures=[{'source':i} for i in range(len(K))],images=[{'bufferView':i+2,'mimeType':'image/png'} for i in range(len(K))],
  accessors=[dict(bufferView=0,componentType=5126,count=len(P),type='VEC3',min=P.min(0).tolist(),max=P.max(0).tolist()),dict(bufferView=1,componentType=5126,count=len(P),type='VEC2')],bufferViews=[dict(buffer=0,byteOffset=int(o[i]),byteLength=len(q)) for i,q in enumerate(b)],buffers=[{'byteLength':int(o[-1])}])
 j=json.dumps(d).encode();j+=b' '*(-len(j)%4);B=b''.join(b);Path(path).write_bytes(struct.pack('<4sII',b'glTF',2,28+len(j)+len(B))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(B),b'BIN\0')+B)
def test():
 global WIDE
 WIDE=420
 from PIL import Image,ImageDraw,ImageFont
 n=512;rng=np.random.default_rng(2)
 def art(text='ULTOR 7000',ink=(25,25,30),blur=0):
  i=Image.new('RGB',(n,n),(196,190,172))
  try:font=ImageFont.truetype('arial.ttf',52)
  except OSError:font=ImageFont.load_default(52)
  ImageDraw.Draw(i).text((n//2,n//2),text,font=font,fill=ink,anchor='mm');a=np.array(i)[...,::-1].astype(float)+rng.normal(0,2,(n,n,1));a=cv.GaussianBlur(a,(0,0),blur) if blur else a;return np.clip(a,0,255).astype(np.uint8)
 h=cv.GaussianBlur(rng.normal(0,1,(n,n)).astype(np.float32),(0,0),3);h=(h-h.min())/np.ptp(h);gx,gy=cv.Sobel(h,cv.CV_32F,1,0),cv.Sobel(h,cv.CV_32F,0,1)
 def norm(sy=1):q=np.stack([-gx,sy*gy,np.full_like(h,1.2)],-1);q/=np.linalg.norm(q,axis=2,keepdims=True);return ((q*.5+.5)*255).round().astype(np.uint8)[...,::-1]
 k_=cv.GaussianBlur((255-light(art()[...,::-1])*255).astype(np.float32),(0,0),1.2)/255;q=np.stack([-cv.Sobel(k_,cv.CV_32F,1,0),cv.Sobel(k_,cv.CV_32F,0,1),np.full_like(h,1.2)],-1);q/=np.linalg.norm(q,axis=2,keepdims=True);stamp=((q*.5+.5)*255).round().astype(np.uint8)[...,::-1]
 orm=np.stack([np.zeros((n,n)),140+40*h,np.full((n,n),230)],-1).astype(np.uint8)
 def box(m,dx=0.):
  T=[];U=[]
  for d in SIDES.values(): # each side of a 20 cm cube shows the whole picture
   u,w,z=axes(d);c=z*.1+(dx,0,0);k=np.linspace(-1,1,m+1)
   for a in range(m):
    for b in range(m):
     q=[(k[a],k[b]),(k[a+1],k[b]),(k[a+1],k[b+1]),(k[a],k[b+1])];P=[c+u*.1*x+w*.1*y for x,y in q];V=[((x+1)/2,(1-y)/2) for x,y in q]
     for t in((0,1,2),(0,2,3)):T.append([P[i] for i in t]);U.append([V[i] for i in t])
  return np.array(T),np.array(U)
 base=dict(color=art(),normal=norm(),orm=orm);row=dict(name='name plate',at=[0,-.1,0],normal=[0,-1,0],up=[0,0,1],size=[.16,.03],why='photo',text='ULTOR 7000');others=[dict(row,name=k,symbol=True,at=(np.array(d)*.1).tolist(),normal=list(d),up=np.cross(d,axes(d)[0]).tolist()) for k,d in SIDES.items() if k!='front']
 def run(name,want,pics=None,uv=lambda U:U,fit=None,far=None,files=None,dx=0.):
  with tempfile.TemporaryDirectory() as t:
   d=Path(t)/'M';(d/'game').mkdir(parents=True);(d/'maps').mkdir();(d/'model.json').write_text('{"name":"M"}');(d/'fit.json').write_text(json.dumps(dict(prints=[{**row,**(fit or {})}]+[{**o,'worn':bool((fit or {}).get('worn')),'moulded':bool((fit or {}).get('moulded'))} for o in others])));p={**base,**(pics or {})};p={k:v for k,v in p.items() if v is not None}
   cv.imwrite(str(d/'maps/Body_BaseColor.png'),(files or p).get('color',base['color']));cv.imwrite(str(d/'maps/Body_Height.png'),(h*255).astype(np.uint8))
   for l,m in enumerate((4,3,2,1)):
    T,U=box(m,dx if l==2 else 0.);write_glb(d/f'game/M_LOD{l}.glb',T,uv(U),{**p,**(far or {})} if l==1 else p)
   o=check(d,say=lambda *a:None,others=False);F=[q[2] for q in o if q[0]=='FAIL'];assert (d/'checks/light.jpg').is_file()
   if want is None:return f'{name}: must pass, but: {F}' if F else None
   return None if any(want in q for q in F) else f'{name}: must fail with "{want}", got {F or o}'
 def bent(q,R=.07): # the same plate with its middle line laid round a circle
  gx,gy=np.meshgrid((np.arange(n)+.5)/n*.2-.1,.1-(np.arange(n)+.5)/n*.2);a=np.arctan2(gx,gy+R)*R;b=np.hypot(gx,gy+R)-R;return cv.remap(q,((a+.1)/.2*n-.5).astype(np.float32),((.1-b)/.2*n-.5).astype(np.float32),cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
 flip=lambda U:np.stack([1-U[...,0],U[...,1]],-1);over=lambda U:1-U
 reader=read([art()]) is not None;C=[('an honest model',None,{}),('moulded letters',None,dict(pics=dict(color=np.full((n,n,3),(172,190,196),np.uint8)+rng.integers(0,4,(n,n,1),np.uint8),normal=stamp),fit=dict(moulded=True))),('a rubbed label that says so',None,dict(pics=dict(color=art(ink=(150,145,130))),fit=dict(worn=True))),
  ('moulded letters that are not there','smooth there',dict(fit=dict(moulded=True),pics=dict(normal=np.full((n,n,3),(255,128,128),np.uint8)+rng.integers(0,2,(n,n,1),np.uint8)*0))),('faint print','too faint',dict(pics=dict(color=art(ink=(158,152,136))))),('blurred print','texture pixels high' if False else 'should say' if reader else 'faint',dict(pics=dict(color=art(blur=16)))),('a place beside the label','should say' if reader else 'nothing printed',dict(fit=dict(at=[0,-.1,.07]))),('a place that cuts the letters','cuts through',dict(fit=dict(size=[.16,.009]))),('a label over the edge','hangs over an edge',dict(fit=dict(at=[.11,-.1,0]))),
  ('color and normal swapped','holds a normal map',dict(pics=dict(color=norm(),normal=art()))),('DirectX normal map','wrong way round',dict(pics=dict(normal=norm(-1)))),('no roughness map','is missing',dict(pics=dict(orm=None))),('one roughness','one value',dict(pics=dict(orm=np.full((n,n,3),(0,128,255),np.uint8)))),('old texture inside','export it again',dict(files=dict(color=255-art()))),
  ('a level that moved','not in the same place',dict(dx=.02)),('a level with another map','another color map',dict(far=dict(color=np.full((n,n,3),(40,60,150),np.uint8))))]
 if reader:C+=[('mirrored print','mirrored',dict(uv=flip)),('print upside down','upside down',dict(uv=over)),('the wrong word','should say',dict(pics=dict(color=art('STILTECH 12')))),('a word on an arc',None,dict(pics=dict(color=bent(art())),fit=dict(arc=.07))),('a word on an arc nobody told of','should say',dict(pics=dict(color=bent(art()))))]
 with ThreadPoolExecutor(4) as pool:bad=[q for q in pool.map(lambda c:run(c[0],c[1],**c[2]),C) if q]
 assert not bad,'\n'.join(bad)
 print(f"light: {sum(c[1] is None for c in C)} honest models pass, {sum(c[1] is not None for c in C)} broken ones fail"+('' if reader else ' (no text reader here: words were not read)'))
if __name__=='__main__':
 sys.stdout.reconfigure(encoding='utf8');A=[a for a in sys.argv[1:] if a!='--fast']
 if A==['--test']:test()
 elif len(A)==1:sys.exit(any(q[0]=='FAIL' for q in check(A[0],'--fast' in sys.argv)))
 else:print(__doc__)
