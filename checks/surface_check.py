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
def failure(name,row,note):
 """note = {finish:'textured'|'smooth', scan:[library ids]} or {plain: reason} for a lens, a contact or an unlit void."""
 if note is None:return 'Material not described: '+name
 if str(note.get('plain','')).strip():return ''
 if not note.get('scan') and not str(note.get('custom','')).strip():return name+': no scanned material recorded. Name the library texture it came from'
 if note.get('finish') not in FINISH:return name+': say whether the real finish is textured, smooth or bare metal'
 if row is None:return name+': flat color, it has no color, roughness and relief maps'
 low=[f'{k} {row[k]:.3g} under {v:g}' for k,v in zip(('relief','rough','broad','tone'),FINISH[note['finish']]) if row[k]<v]
 return name+': reads as flat color ('+', '.join(low)+')' if low else ''
if __name__=='__main__':
 bad=0;note=json.loads(Path(sys.argv[2]).read_text(encoding='utf8')).get('finish',{}) if len(sys.argv)>2 else {} # model.json: "finish": {material: textured | smooth | metal | {"plain": "why"}}
 for k,v in sorted(materials(sys.argv[1]).items()):
  q=note.get(k,'textured');why=failure(k,v,{'plain':q.get('plain','')} if isinstance(q,dict) else {'finish':q,'scan':['?']});bad+=bool(why)
  print(f'{k:10}',v and ' '.join(f'{a} {b:.3f}' for a,b in v.items()),'|',why or 'ok')
 sys.exit(bool(bad))
