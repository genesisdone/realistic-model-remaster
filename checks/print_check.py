"""Are the words, numbers and symbols people use readable? Measures print on a render of the finished model.
Usage: python print_check.py PICTURE prints.json      python print_check.py --test
prints.json = [{"name": "part id: which one", "box": [x, y, width, height], "worn": false}]   box in picture pixels, tight round one legend.
Contrast = (lighter + .05) / (darker + .05) of the real brightness, as in WCAG 2. Ink is the darkest or lightest 4 % core of the box
that stands out from its ground. 7 needed, 4.5 where "worn" is true. At most a quarter of the legends may be marked worn."""
import json,sys
from pathlib import Path
import numpy as np
from PIL import Image
SOUND,WORN=7.,4.5
def light(a):
 a=np.asarray(a,float)[...,:3]/255;a=np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4);return a@[.2126,.7152,.0722]
def contrast(im,box):
 x,y,w,h=map(int,box);q=light(im)[max(y,0):y+h,max(x,0):x+w].ravel()
 if q.size<40:return 0.
 g=np.median(q);n=max(3,int(.04*q.size));s=np.sort(q);lo,hi=np.median(s[:n]),np.median(s[-n:]);r=lambda a,b:(max(a,b)+.05)/(min(a,b)+.05)
 return float(max(r(g,lo),r(g,hi)))
def check(picture,rows):
 im=np.array(Image.open(picture).convert('RGB'));out=[]
 if not rows:return ['No legends listed']
 if sum(bool(r.get('worn')) for r in rows)*4>len(rows):out.append('More than a quarter of the legends are called worn')
 for r in rows:
  c=contrast(im,r['box']);need=WORN if r.get('worn') else SOUND
  if c<need:out.append(f"{r['name']}: too faint to read easily, contrast {c:.1f}, {need} needed")
 return out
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
 print('print rule: 2 good legends pass, 4 bad ones fail')
if __name__=='__main__':
 A=sys.argv[1:]
 if A==['--test']:test();sys.exit()
 im=np.array(Image.open(A[0]).convert('RGB'));rows=json.loads(Path(A[1]).read_text(encoding='utf8'))
 for r in rows:print(f"{r['name']:24} {contrast(im,r['box']):5.1f}")
 bad=check(A[0],rows)
 for b in bad:print('PRINT',b)
 print('print',('FAILED' if bad else 'ok'));sys.exit(bool(bad))
