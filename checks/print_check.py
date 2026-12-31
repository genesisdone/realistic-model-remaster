"""Are the words, numbers and symbols people use readable? Measures print on a render of the finished model.
Usage: python print_check.py PICTURE prints.json [MODEL FOLDER]      python print_check.py --test
prints.json = [{"name": "part id: which one", "box": [x, y, width, height], "worn": false}]   box in picture pixels, tight round one legend.
Contrast = (lighter + .05) / (darker + .05) of the real brightness, as in WCAG 2. Ink is the darkest or lightest 4 % core of the box
that stands out from its ground. 7 needed, 4.5 where "worn" is true. At most a quarter of the legends may be marked worn.
With the model's folder as third argument its fit.json says more about a legend of the same name:
"moulded": true   cut, stamped or raised letters without paint. Not their color counts but their depth, measured on the finished model:
                  .076 mm deep and 1.6 mm high at least (.003 inch and 1/16 inch, the least US law allows for marks on guns, 27 CFR 478.92),
                  and three times what the skin round them goes up and down.
"real": [{"photo", "box", "source", "says"}]   the same print on photos of the real product. No more is asked than the real one reaches there,
                  measured with this same rule; of several photos the one counts whose ground is as bright as on the model. The photo must be
                  one of the parts list's, its box 10 pixels or more across. A real mark under 3 (least for large letters, WCAG 2) is named."""
import json,sys
from pathlib import Path
import numpy as np
from PIL import Image
SOUND,WORN,LARGE=7.,4.5,3.
DEEP,HIGH,CLEAR=.0762e-3,1.5875e-3,3.
def light(a):
 a=np.asarray(a,float)[...,:3]/255;a=np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4);return a@[.2126,.7152,.0722]
def contrast(im,box):
 x,y,w,h=map(int,box);q=light(im[max(y,0):y+h,max(x,0):x+w]).ravel()
 if q.size<40:return 0.
 g=np.median(q);n=max(3,int(.04*q.size));s=np.sort(q);lo,hi=np.median(s[:n]),np.median(s[-n:]);r=lambda a,b:(max(a,b)+.05)/(min(a,b)+.05)
 return float(max(r(g,lo),r(g,hi)))
def ground(im,box):x,y,w,h=map(int,box);return float(np.median(light(im[max(y,0):y+h,max(x,0):x+w])))+.05
def heights(G,n,I,x,y,px):
 """Height in metres over one label, from its normal picture (BGR, as light_check.look gives it), I the triangle at each point, px points per metre.
 A normal map speaks in the directions of its own texture, so the turn of each triangle's texture is undone first. Then the slopes are added up."""
 v=n[...,::-1].astype(float)/127.5-1;z=np.maximum(v[...,2],.15);on=I>=0
 if not on.any():return np.zeros(I.shape)
 t=np.unique(I[on]);T=G['T'][t];U=G['uv'][t];e,f=T[:,1]-T[:,0],T[:,2]-T[:,0];a,b=U[:,1]-U[:,0],U[:,2]-U[:,0];d=a[:,0]*b[:,1]-a[:,1]*b[:,0];d=np.where(np.abs(d)<1e-14,1e-14,d)[:,None]
 one=lambda q:q/np.maximum(np.linalg.norm(q,axis=1),1e-12)[:,None];u=one((e*b[:,1:2]-f*a[:,1:2])/d);w=-one((f*a[:,:1]-e*b[:,:1])/d);j=np.searchsorted(t,np.maximum(I,t[0]))
 p=-(v[...,0]*(u@x)[j]+v[...,1]*(w@x)[j])/z;q=(v[...,0]*(u@y)[j]+v[...,1]*(w@y)[j])/z;p[~on]=0;q[~on]=0;p-=np.median(p[on])*on;q-=np.median(q[on])*on
 h,w=p.shape;P=np.pad(p,((0,h),(0,w)),'symmetric');Q=np.pad(q,((0,h),(0,w)),'symmetric');P[:,w:]*=-1;Q[h:]*=-1
 fx=np.fft.fftfreq(2*w)*2*np.pi;fy=np.fft.fftfreq(2*h)[:,None]*2*np.pi;D=fx**2+fy**2;D[0,0]=1;H=(-1j*fx*np.fft.fft2(P)-1j*fy*np.fft.fft2(Q))/D;H[0,0]=0;return np.real(np.fft.ifft2(H))[:h,:w]/px
def depth(H,px,high):
 "How deep (or high) the letters in the middle two thirds lie against the skin round them, and how much that skin itself goes up and down. Metres."
 import cv2 as cv
 a,b=H.shape;s=max(1.,high*px*.6);k=max(1,int(s/8));S=H if k<2 else cv.resize(H,(max(2,b//k),max(2,a//k)),interpolation=cv.INTER_AREA) # so wide a blur is the same on a shrunk copy, and takes a hundredth of the time
 S=cv.GaussianBlur(S,(0,0),s/k);H=H-(S if k<2 else cv.resize(S,(b,a),interpolation=cv.INTER_CUBIC));m=np.zeros(H.shape,bool);m[a//6:a-a//6,b//6:b-b//6]=True;g=np.median(H[~m]);lo,hi=np.percentile(H[m],(3,97));u,o=np.percentile(H[~m],(3,97));return float(max(g-lo,hi-g)),float(o-u)/2
def cut(name,deep,rough,high):
 "What is wrong with letters that are cut or raised"
 if high<HIGH:return f'{name}: letters {high*1e3:.1f} mm high, {HIGH*1e3:.1f} needed for cut or raised ones'
 if deep<DEEP:return f'{name}: cut or raised by {deep*1e3:.3f} mm only, {DEEP*1e3:.3f} needed'
 if deep<CLEAR*rough:return f'{name}: lost in the skin round it, which goes up and down by {rough*1e3:.3f} mm against {deep*1e3:.3f} mm of the letters'
def relief(root,P):
 "{name: (depth, roughness, height)} of the cut and raised legends on the finished model"
 import light_check as L
 root=Path(root);N=json.loads((root/'model.json').read_text(encoding='utf8'))['name'];A=L.Glb(root/f'game/{N}_LOD0.glb');out={}
 for p in P:
  z,y=L.unit(p['normal']),L.unit(p['up']);x=L.unit(np.cross(y,z));y=np.cross(z,x);w,h=[1.5*v for v in p['size']];px=1200/max(w,h);n,on,_,I=L.look(A,p,x,y,z,w,h,px,slot='normal');out[p['name']]=(*depth(heights(A.G,n,I,x,y,px),px,p['size'][1]),p['size'][1])
 return out
def real(name,R,g,known):
 "(contrast the real print reaches, complaints). g: brightness of the ground on the model, known: photo files of the parts list"
 out=[];M=[]
 for q in R:
  f=Path(str(q.get('photo','')));b=q.get('box') or []
  if not f.is_file():out.append(f'{name}: photo of the real print is missing: {f.name}');continue
  if f.name not in known:out.append(f'{name}: {f.name} is no photo of the parts list');continue
  if len(b)!=4 or min(b[2:])<10:out.append(f'{name}: the real print on {f.name} is under 10 pixels across, too small to measure');continue
  if not str(q.get('source','')).startswith('http') or len(str(q.get('says','')))<20:out.append(f'{name}: say where {f.name} comes from and what stands in the box');continue
  a=np.array(Image.open(f).convert('RGB'));M.append((abs(np.log(ground(a,b)/g)),contrast(a,b),f.name))
 return (min(M)[1:] if M else None),out
def judge(picture,rows,root=None):
 "[(name, what was measured, complaint or None)]"
 im=np.array(Image.open(picture).convert('RGB'));P={};known=set();out=[]
 if root and (Path(root)/'fit.json').is_file():
  P={p['name']:p for p in json.loads((Path(root)/'fit.json').read_text(encoding='utf8')).get('prints',[])}
  if any(p.get('real') for p in P.values()):import re;known={Path(k).name for k in re.findall(r'"([^"]+\.(?:jpe?g|png|webp))"',(Path(root)/'drawings.json').read_text(encoding='utf8'),re.I)} if (Path(root)/'drawings.json').is_file() else set()
 form=[P[r['name']] for r in rows if P.get(r['name'],{}).get('moulded')];D=relief(root,form) if form else {}
 for r in rows:
  n=r['name'];p=P.get(n,{})
  if n in D:d,k,h=D[n];out.append((n,f'cut {d*1e3:.2f} mm, skin {k*1e3:.2f}',cut(n,d,k,h)));continue
  c=contrast(im,r['box']);need=WORN if r.get('worn') else SOUND;note=f'{c:5.1f}';bad=[]
  if p.get('real') and c<need:
   best,bad=real(n,p['real'],ground(im,r['box']),known)
   if best:need=min(need,round(best[0],1));note+=f', real one {best[0]:.1f} on {best[1]}'+(' (faint on the real one too)' if best[0]<LARGE else '')
  if round(c,1)<need:bad.append(f'{n}: too faint to read easily, contrast {c:.1f}, {need} needed')
  out.append((n,note,'; '.join(bad) or None))
 return out
def check(picture,rows,root=None):
 if not rows:return ['No legends listed']
 J=judge(picture,rows,root);return (['More than a quarter of the legends are called worn'] if sum(bool(r.get('worn')) for r in rows)*4>len(rows) else [])+[b for *_,b in J if b]
def test():
 from PIL import ImageDraw
 import tempfile
 with tempfile.TemporaryDirectory() as t:
  def pic(ink,ground,n):
   I=Image.new('RGB',(200,60),(ground,)*3);d=ImageDraw.Draw(I);d.rectangle((20,15,26,45),fill=(ink,)*3);d.rectangle((20,40,45,45),fill=(ink,)*3);p=Path(t)/n;I.save(p);return p
  R=lambda w=False:[dict(name='key: L',box=[10,8,45,44],worn=w)]
  assert not check(pic(30,215,'a.png'),R()),'black on cream must pass'
  assert not check(pic(235,40,'b.png'),R()),'white on dark must pass'
  assert check(pic(130,215,'c.png'),R()),'grey on cream must fail'
  assert check(pic(215,215,'d.png'),R()),'no print must fail'
  assert check(pic(30,215,'a.png'),R(True)),'calling everything worn must fail'
  assert check(pic(30,215,'a.png'),[]),'an empty list must fail'
  # letters cut 0.15 and 0.03 mm deep, on a texture that lies straight and one turned by a quarter
  import cv2 as cv
  def plate(deep,turn,noise=0.):
   n=300;px=n/.012;h=np.zeros((n,n),np.uint8);cv.putText(h,'E',(105,200),cv.FONT_HERSHEY_SIMPLEX,4.,255,16,cv.LINE_AA);h=-deep*cv.GaussianBlur(h.astype(np.float32)/255,(0,0),2.);h=h+noise*cv.GaussianBlur(np.random.default_rng(1).standard_normal((n,n)).astype(np.float32),(0,0),3.)*10
   gy,gx=np.gradient(h*px);N=np.stack([-gx,gy,np.ones_like(h)],-1)
   if turn:N[...,0],N[...,1]=N[...,1].copy(),-N[...,0].copy()
   N/=np.linalg.norm(N,axis=-1)[...,None];s=.006;V=np.array([[-s,-s,0],[s,-s,0],[s,s,0],[-s,s,0]]);U=np.array([[0,1],[1,1],[1,0],[0,0]],float)
   if turn:U=np.array([[1,1],[1,0],[0,0],[0,1]],float) # texture u runs up the plate, its up runs to the left
   F=np.array([[0,1,2],[0,2,3]]);I=np.where(np.add.outer(np.arange(n),np.arange(n))<n,1,0);I=np.where(np.subtract.outer(np.arange(n),np.arange(n))>0,0,1)
   return depth(heights(dict(T=V[F],uv=U[F]),np.rint((N[...,::-1]+1)*127.5).astype(np.uint8),I,np.array([1.,0,0]),np.array([0,1.,0]),px),px,.004)
  for turn in(0,1):
   a,b=plate(.15e-3,turn),plate(.03e-3,turn);assert .11e-3<a[0]<.2e-3,('depth of a 0.15 mm letter',turn,a);assert not cut('E',*a,.004),'a deep letter must pass';assert cut('E',*b,.004),'a scratch must fail'
  assert cut('E',*plate(0.,0),.004),'no letter must fail';assert cut('E',*plate(.15e-3,0),.001),'a tiny letter must fail';q=plate(.10e-3,0,.12e-3);assert cut('E',*q,.004),('a letter lost in a rough skin must fail',q)
  # print that is no stronger on the real product
  m=pic(125,40,'mine.png');k=dict(photo=str(pic(120,45,'shop.png')),box=[10,8,45,44],source='http://shop/1',says='the same letter on the real key');go=lambda **o:(lambda t2:check(m,R(),t2))(folder(**{**k,**o}))
  def folder(listed=True,**o):d=Path(t)/'M';d.mkdir(exist_ok=True);(d/'fit.json').write_text(json.dumps(dict(prints=[dict(name='key: L',real=[o])])));(d/'drawings.json').write_text(json.dumps(dict(parts=[dict(file='shop.png' if listed else 'other.png')])));return d
  assert check(m,R()),'faint print must fail while nothing is known of the real one';assert not go(),go();assert go(listed=False),'a photo from outside the parts list must fail';assert go(box=[20,15,7,30]),'a tiny real print must fail';assert go(says='L'),'an unexplained box must fail'
  assert go(photo=str(pic(235,40,'shop.png'))),'fainter than the real one must fail'
 print('print rule: 2 good legends pass, 4 bad ones fail; 2 cut letters pass, 5 bad ones fail; 1 print as strong as the real one passes, 5 fail')
if __name__=='__main__':
 A=sys.argv[1:]
 if A==['--test']:test();sys.exit()
 rows=json.loads(Path(A[1]).read_text(encoding='utf8'));root=A[2] if len(A)>2 else None
 for n,note,_ in judge(A[0],rows,root):print(f'{n:24} {note}')
 bad=check(A[0],rows,root)
 for b in bad:print('PRINT',b)
 print('print',('FAILED' if bad else 'ok'));sys.exit(bool(bad))
