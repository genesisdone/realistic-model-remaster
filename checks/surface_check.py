"""Fail any exported material that reads as one flat color. Reads the textures inside the delivered GLB.

Floors come from measured ambientCG scans. Real moulded plastic scans tilt 21 degrees at the 95th percentile, and aged
plastic varies .06 to .12 in roughness. The first PC tower measured 3.5 degrees and .055, and was rejected by eye as flat.
"""
import io,json,struct,sys
from pathlib import Path
import numpy as np,cv2 as cv
FINISH={ # relief p95 degrees, roughness spread, broad roughness spread, lightness spread
 'textured':(8.,.055,.030,1.5),   # moulded plastic, cast metal, powder coat, fabric, wood, masonry
 'smooth':(0.,.075,.045,2.0),     # enamel, gloss plastic, glass
 'metal':(0.,.045,.030,2.0)}      # bare rolled or plated metal. Six real metal scans vary .017 to .067, with .012 to .047 broad
WEAR=(6.,1.5) # colour change from the clean version (delta E): how far the worn areas moved, and how uneven that is
def read_glb(path):
 with open(path,'rb') as f:
  head=f.read(20)
  if len(head)<20 or head[:4]!=b'glTF':raise ValueError('not a GLB')
  doc=json.loads(f.read(struct.unpack_from('<I',head,12)[0]));f.read(8);return doc,f.read()
def measure(color,rough,normal):
 """Lightness spread, roughness spread, broad roughness spread, relief p95 in degrees."""
 L=cv.cvtColor(color,cv.COLOR_BGR2LAB)[...,0].astype('f')/2.55;r=rough.astype('f')/255
 n=normal[...,::-1].astype('f')/127.5-1;t=np.degrees(np.arccos(np.clip(n[...,2]/np.maximum(1e-6,np.linalg.norm(n,axis=2)),-1,1)))
 return dict(relief=float(np.percentile(t,95)),rough=float(r.std()),broad=float(cv.GaussianBlur(r,(0,0),6*r.shape[0]/1024).std()),tone=float(L.std()))
def aged(worn,clean):
 """How far the finished color has moved from the same surface when new, after fine grain is blurred away."""
 if clean.shape!=worn.shape:clean=cv.resize(clean,worn.shape[1::-1],interpolation=cv.INTER_AREA)
 s=worn.shape[0]/200;a,b=[cv.GaussianBlur(cv.cvtColor(i.astype('f')/255,cv.COLOR_BGR2LAB),(0,0),s) for i in (worn,clean)]
 d=np.linalg.norm(a-b,axis=2);p=np.percentile(d,(10,95));return float(p[1]),float(p[1]-p[0])
def wear_failure(name,color,note,root):
 """note['wear'] = {clean: path of the unworn color map, marks: [{what, where}] at least three}. note['new'] = the user's own words asking for a new object."""
 note=note or {}
 if str(note.get('plain','')).strip() or str(note.get('new','')).strip():return ''
 w=note.get('wear') or {};marks=[m for m in w.get('marks',[]) if str(m.get('what','')).strip() and str(m.get('where','')).strip()]
 if len(marks)<3:return name+': looks brand new, fewer than three kinds of wear are recorded with the place each one happens'
 clean=cv.imread(str(Path(root)/str(w.get('clean',''))),cv.IMREAD_COLOR) if w.get('clean') else None
 if clean is None:return name+': no clean version to measure the wear against'
 if color is None:return name+': no color map'
 far,spread=aged(color,clean)
 need=WEAR if not str(note.get('light','')).strip() else [round(v*.7,2) for v in WEAR] # note['light'] = the user's own words asking for only light use
 if far<need[0]:return f'{name}: looks brand new, the most worn areas moved only {far:.1f} from clean, {need[0]:g} needed'
 if spread<need[1]:return f'{name}: worn by an even tint, not by use (unevenness {spread:.1f}, {need[1]:g} needed)'
 return ''
def materials(path,colors=None):
 doc,blob=read_glb(path);out={}
 def img(slot):
  if not slot:return None
  im=doc['images'][doc['textures'][slot['index']]['source']]
  if 'bufferView' not in im:return cv.imread(str(Path(path).parent/im['uri']))
  v=doc['bufferViews'][im['bufferView']];a=v.get('byteOffset',0)
  return cv.imdecode(np.frombuffer(blob[a:a+v['byteLength']],np.uint8),cv.IMREAD_COLOR)
 for m in doc.get('materials',[]):
  p=m.get('pbrMetallicRoughness',{});c=img(p.get('baseColorTexture'));o=img(p.get('metallicRoughnessTexture'));n=img(m.get('normalTexture'))
  name=m['name'].split('_LOD')[0]
  if colors is not None:colors[name]=c
  out[name]=None if c is None or o is None or n is None else measure(c,o[...,1],n)
 return out
OWN_RELIEF=2.
def part_by_part(d):
 "True when every part that can be seen has its own texture run (drawings.json: paint). paint_check then holds each skin against its photo, and a sheet of smooth castings need not be lumpy."
 f=Path(d)/'drawings.json'
 if not f.is_file():return False
 P=[q for q in json.loads(f.read_text(encoding='utf8')).get('parts',[]) if q.get('pieces') and not {'hidden','same_as'}&set(q.get('match') or {})];return bool(P) and all(q.get('paint') for q in P)
def failure(name,row,note,own=False):
 """note = {finish:'textured'|'smooth', scan:[library ids]} or {plain: reason} for a lens, a contact or an unlit void."""
 if note is None:return 'Material not described: '+name
 if str(note.get('plain','')).strip():return ''
 if not note.get('scan') and not str(note.get('custom','')).strip():return name+': no scanned material recorded. Name the library texture it came from'
 if note.get('finish') not in FINISH:return name+': say whether the real finish is textured, smooth or bare metal'
 if row is None:return name+': flat color, it has no color, roughness and relief maps'
 need=FINISH[note['finish']];need=(min(need[0],OWN_RELIEF),*need[1:]) if own else need
 low=[f'{k} {row[k]:.3g} under {v:g}' for k,v in zip(('relief','rough','broad','tone'),need) if row[k]<v]
 return name+': reads as flat color ('+', '.join(low)+')' if low else ''
def acc(doc,blob,i):
 a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']];t=np.dtype({5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]);n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];o=v.get('byteOffset',0)+a.get('byteOffset',0);w=v.get('byteStride') or n*t.itemsize
 return np.ndarray((a['count'],n),t,blob,o,(w,t.itemsize))
def screen_gap(glow,used=None):
 """Share of the width and height left dark round a lit picture: (left, right, top, bottom), or None when this is a lamp and not a picture."""
 a=glow.max(2).astype('f') if glow.ndim==3 else glow.astype('f')
 if used is not None and used.any(): # only the part of the sheet that the model really shows
  y,x=np.flatnonzero(used.any(1)),np.flatnonzero(used.any(0));a=np.where(used,a,255)[y[0]:y[-1]+1,x[0]:x[-1]+1]
 on=a>10
 if on.mean()<.5 or (abs(np.diff(a,axis=1))>25).mean()<.002:return None # a lamp, a label or a small display on a larger sheet: no picture with sharp detail
 on=a>.3*np.median(a[on]) # the soft glow beside a picture is not the picture
 def gap(k):q=np.flatnonzero(k>.5);return q[0]/len(k),(len(k)-1-q[-1])/len(k)
 return (*gap(on.mean(0)),*gap(on.mean(1)))
def screens(path,most=.015,said=None):
 """A lit picture must reach the frame of its screen. fit.json "screen_border": {material: "the real thing that has this dark border"} allows one."""
 doc,blob=read_glb(path);out=[]
 for m in doc.get('materials',[]):
  s=m.get('emissiveTexture');name=m['name'].split('_LOD')[0]
  if not s or str((said or {}).get(name,'')).strip():continue
  im=doc['images'][doc['textures'][s['index']]['source']]
  if 'bufferView' in im:v=doc['bufferViews'][im['bufferView']];a=v.get('byteOffset',0);g=cv.imdecode(np.frombuffer(blob[a:a+v['byteLength']],np.uint8),cv.IMREAD_COLOR)
  else:g=cv.imread(str(Path(path).parent/im['uri']))
  used=np.zeros(g.shape[:2],np.uint8);size=np.array([g.shape[1],g.shape[0]])
  for e in doc['meshes']:
   for t in e['primitives']:
    if doc['materials'][t.get('material',0)] is not m or 'TEXCOORD_0' not in t['attributes']:continue
    uv,ix=[acc(doc,blob,i) for i in(t['attributes']['TEXCOORD_0'],t['indices'])]
    for f in np.int32(np.floor(uv[ix.reshape(-1,3)]*size)):cv.fillConvexPoly(used,f,1)
  gap=screen_gap(g,used>0)
  if gap and max(gap)>most:out.append(f'{name}: the lit picture does not fill the screen, dark border left {gap[0]:.1%} right {gap[1]:.1%} top {gap[2]:.1%} bottom {gap[3]:.1%}, {most:.1%} allowed')
 return out
def test():
 g=np.zeros((300,400,3),np.uint8);full=g.copy();full[2:-2,2:-2]=(120,90,40);full[60:200,30:370:9]=0;small=g.copy();small[12:-12,15:-15]=(200,200,200);small[40:260:8,30:370]=0;small[60:200,30:370:9]=0;side=g.copy();side[:,14:]=200;side[60:200,30:370:9]=0;lamp=g.copy();lamp[140:160,180:220]=255;glow=np.repeat(np.repeat(np.uint8(np.minimum(200,np.arange(400)*4))[None,:,None],300,0),3,2);assert screen_gap(glow) is None;text=full.copy();text[40:260:8,30:370]=0
 assert max(screen_gap(full))<.015 and max(screen_gap(text))<.015 and screen_gap(lamp) is None;half=np.zeros((300,400),bool);half[:240,:320]=1;q=g.copy();q[:240,:320]=200;q[40:200,30:280:9]=0;assert max(screen_gap(q))>.15 and max(screen_gap(q,half))<.015 # an unused part of the sheet is not a border
 assert min(screen_gap(small))>.015 and screen_gap(side)[0]>.015;row=dict(relief=5.,rough=.07,broad=.04,tone=3.);n=dict(finish='textured',scan=['a']);assert failure('x',row,n) and not failure('x',row,n,True) and failure('x',{**row,'relief':1.},n,True) and failure('x',{**row,'tone':1.},n,True);print('self test ok')
if __name__=='__main__':
 if '--test' in sys.argv:test();sys.exit()
 bad=0;note=json.loads(Path(sys.argv[2]).read_text(encoding='utf8')).get('finish',{}) if len(sys.argv)>2 else {} # model.json: "finish": {material: textured | smooth | metal | {"plain": "why"}}
 own=part_by_part(Path(sys.argv[1]).resolve().parent.parent)
 for k,v in sorted(materials(sys.argv[1]).items()):
  q=note.get(k,'textured');q=dict(is_=q) if isinstance(q,str) else {**q,'is_':q.get('is')};why=(k+': a stated finish needs its reason in "why"') if q.get('is') and len(str(q.get('why','')).strip())<8 else failure(k,v,{'plain':q['plain']} if 'plain' in q else {'finish':q['is_'],'scan':['?']},own);bad+=bool(why)
  print(f'{k:10}',v and ' '.join(f'{a} {b:.3f}' for a,b in v.items()),'|',why or 'ok')
 fj=Path(sys.argv[1]).resolve().parent.parent/'fit.json'
 for q in screens(sys.argv[1],said=json.loads(fj.read_text(encoding='utf8')).get('screen_border') if fj.exists() else None):print('SCREEN',q);bad+=1
 sys.exit(bool(bad))
