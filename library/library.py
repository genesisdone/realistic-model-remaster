"""Shared library of real reference photos and PBR texture sets.

python library.py find <words> [--photos | --textures]   best matches, installed first
python library.py add-photo <file> --source URL --object "..." --shows "a; b" --tags "x y" --view front [--license ..]
python library.py get-texture <id> [--res 2K]            download an ambientCG or Poly Haven set and list it
python library.py starter                                the scans the painter and the example use
python library.py check                                  every listed file exists, is unchanged and has a source
python library.py page                                   rebuild Browse.html
"""
import argparse,hashlib,io,json,os,re,shutil,sys,urllib.request,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
PHOTOS=HERE/'photos.json';TEXTURES=HERE/'textures.json';CATALOG=HERE/'texture_catalog.json'
sys.path.insert(0,str(HERE.parent/'kit'));import settings
TEXTURE_ROOT=settings.textures()
STOP=set('a an and any are at by for from have in is it its less no not of on or real detailed than that the this to what which with vs part model matches match does photo picture view old one two new used shown shows'.split())
SAME={'rj11':'telephone jack modem','rj45':'ethernet jack network lan','ps2':'mini-din keyboard mouse port','de9':'serial dsub','de15':'vga dsub','db25':'parallel printer dsub','da15':'game joystick dsub',
 'c14':'iec power inlet','thumbscrew':'screw knurled','galvanized':'zinc steel metal','zinc':'galvanized steel metal','abs':'plastic','bezel':'plastic front','smudge':'smear fingerprints','oil':'fingerprints smear','dirt':'dust grime',
 'grime':'dust dirt smear','chrome':'metal polished','stainless':'steel metal brushed','caster':'wheel castor','castor':'wheel caster','upholstery':'fabric','carpet':'fabric floor','laminate':'wood plastic desk','cord':'cable','cable':'cord'}
MATERIAL=set('''plastic metal steel zinc galvanized iron aluminium aluminum brass copper chrome nickel gold rust painted paint coated powder enamel brushed polished
 rubber vinyl leather fabric cloth cotton wool carpet weave wood oak plywood veneer laminate hardboard cardboard paper concrete cement plaster brick tile ceramic porcelain marble terrazzo asphalt gravel stone rock glass
 dust dirt grime stain smear smudge fingerprint scratch scratched scuff scuffed leak streak lint worn aged yellowed grain pebbled satin matte tread diamond corrugated perforated grate mesh foam cork linoleum ground grass soil sand'''.split())
def load(p,default=None):return json.loads(p.read_text(encoding='utf8')) if p.exists() else ([] if default is None else default)
def store(p,v):
 t=p.with_suffix('.tmp');t.write_text(json.dumps(v,indent=1,ensure_ascii=False),encoding='utf8');os.replace(t,p)
class locked:
 "Hold this around read, change and store. Two workers saving at once used to wipe each other's new entries."
 def __init__(self,p):self.f=Path(str(p)+'.lock')
 def __enter__(self):
  import time;end=time.time()+60
  while True:
   try:os.close(os.open(self.f,os.O_CREAT|os.O_EXCL));return self
   except (FileExistsError,PermissionError):
    try:
     if time.time()-self.f.stat().st_mtime>45:self.f.unlink() # left behind by a stopped run
    except OSError:pass
    if time.time()>end:raise SystemExit(f'{self.f} stays locked')
    time.sleep(.1)
 def __exit__(self,*a):self.f.unlink(missing_ok=True)
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def words(t):
 out=[]
 for w in re.findall(r'[a-z0-9]+',str(t).lower().replace('ps/2','ps2').replace('de-9','de9').replace('db-25','db25').replace('da-15','da15').replace('de-15','de15')):
  if w in STOP or len(w)<2:continue
  out.append(w[:-1] if len(w)>3 and w.endswith('s') and not w.endswith('ss') else w)
 return out
def score(q,strong,weak):
 s=set(words(strong));k=set(words(weak));total=0
 for w in dict.fromkeys(q):
  alt=set(words(SAME.get(w,'')))
  total+=3 if w in s else 1.5 if w in k else 1 if alt&s else .4 if alt&k else 0
 return total/max(1,len(set(q)))
def find_photos(text,limit=6,floor=.75):
 q=words(text);rows=[(score(q,r['object']+' '+' '.join(r['tags']),' '.join(r['shows'])+' '+r['view']),r) for r in load(PHOTOS) if r.get('kind')!='drawing']
 return [r for s,r in sorted(rows,key=lambda x:-x[0]) if s>=floor][:limit]
def find_textures(text,limit=8,floor=.45):
 # Only material words count here, so 'slot cover' never brings back ground cover.
 q=[w for w in words(text) if w in MATERIAL]
 if not q:return []
 have=load(TEXTURES);own={r['id'] for r in have}
 rows=[(score(q,r['look']+' '+' '.join(r['tags'])+' '+' '.join(r['suits']),'')+.5,dict(r,installed=True)) for r in have]
 rows+=[(score(q,r['name']+' '+' '.join(r['tags']),r.get('category','')),dict(r,installed=False)) for r in load(CATALOG) if r['id'] not in own]
 return [r for s,r in sorted(rows,key=lambda x:-x[0]) if s>=floor+(.5 if r['installed'] else 0)][:limit]
def path_of(r):return HERE/r['file']
def add_photo(file,source,obj,shows,tags,view,license='unstated, reference use only',kind='photo',id=None):
 from PIL import Image
 src=Path(file);h=digest(src);rows=load(PHOTOS)
 for r in rows:
  if r['sha256']==h:return r
 if not source:raise ValueError('A photo needs its source')
 with Image.open(src) as im:size=list(im.size)
 with locked(PHOTOS):
  rows=load(PHOTOS)
  id=id or src.stem;base=id;n=2
  while any(r['id']==id for r in rows):id=f'{base}-{n}';n+=1
  dest=HERE/'photos'/(id+src.suffix.lower());dest.parent.mkdir(exist_ok=True);shutil.copyfile(src,dest)
  r=dict(id=id,file='photos/'+dest.name,kind=kind,object=obj,shows=shows,tags=tags,view=view,size=size,source=source,license=license,sha256=h)
  rows.append(r);store(PHOTOS,rows);return r
KINDS={'color':'Color','diff':'Color','diffuse':'Color','roughness':'Roughness','rough':'Roughness','normalgl':'Normal','nor_gl':'Normal','displacement':'Height','disp':'Height','metalness':'Metalness','metal':'Metalness','opacity':'Opacity','ambientocclusion':'AO','ao':'AO'}
def list_maps(folder):
 out={}
 for p in sorted(folder.glob('*')):
  k=re.sub(r'^.*?_\d+K(-PNG|-JPG)?_|_\d+k$','',p.stem,flags=re.I).lower()
  if p.suffix.lower() in('.png','.jpg','.exr') and k in KINDS:out[KINDS[k]]=p.name
 return out
def register_texture(id,look,tags,suits,source,license='CC0'):
 from PIL import Image
 Image.MAX_IMAGE_PIXELS=None
 folder=TEXTURE_ROOT/id;maps=list_maps(folder)
 if not maps:raise ValueError('No texture maps in '+str(folder))
 with Image.open(folder/next(iter(maps.values()))) as im:size=list(im.size)
 with locked(TEXTURES):
  rows=[r for r in load(TEXTURES) if r['id']!=id]
  rows.append(dict(id=id,folder=id,maps=maps,size=size,look=look,tags=tags,suits=suits,source=source,license=license))
  store(TEXTURES,sorted(rows,key=lambda r:r['id']));return rows[-1]
def fetch(url):
 return urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'texture-library'}),timeout=300).read()
def get_texture(id,res='2K',look=None,suits=()):
 row=next((r for r in load(CATALOG) if r['id']==id),None)
 if not row:raise ValueError('Not in the catalog: '+id)
 done=TEXTURE_ROOT/id
 if not (done.is_dir() and list_maps(done)):
  folder=TEXTURE_ROOT/(id+'.part');shutil.rmtree(folder,True);folder.mkdir(parents=True) # renamed when complete, so a cut off download is never mistaken for a set
  if row['site']=='ambientCG':
   z=zipfile.ZipFile(io.BytesIO(fetch(f'https://ambientcg.com/get?file={id}_{res}-PNG.zip')))
   for i in z.infolist():
    name=os.path.basename(i.filename)
    if name==i.filename and name.endswith('.png'):(folder/name).write_bytes(z.read(i))
  else:
   files=json.loads(fetch('https://api.polyhaven.com/files/'+id))
   for k in ('Diffuse','Rough','nor_gl','Displacement','Metal','AO'):
    f=files.get(k,{}).get(res.lower(),{}).get('png')
    if f:(folder/f'{id}_{k.lower()}_{res.lower()}.png').write_bytes(fetch(f['url']))
   for p in folder.glob('*'):  # id_kind_2k.png -> id_2K_kind.png
    m=re.match(rf'{re.escape(id)}_(.+)_(\d+k)\.png$',p.name)
    if m:p.rename(folder/f'{id}_{m[2].upper()}_{m[1]}.png')
  if not list_maps(folder):raise ValueError('The site sent no texture maps for '+id)
  folder.rename(done)
 return register_texture(id,look or row['name']+', '+' '.join(row['tags'][:8]),row['tags'],list(suits),row['url'])
def check():
 bad=[]
 for r in load(PHOTOS):
  p=path_of(r)
  if not p.exists():bad.append('missing '+r['file'])
  elif digest(p)!=r['sha256']:bad.append('changed '+r['file'])
  for k in ('object','source','view'):
   if not r.get(k):bad.append(r['id']+' has no '+k)
 for r in load(TEXTURES):
  for f in r['maps'].values():
   if not (TEXTURE_ROOT/r['id']/f).exists():bad.append('missing '+r['id']+'/'+f)
  if not r.get('source'):bad.append(r['id']+' has no source')
 return bad
def page():
 rows=load(PHOTOS);tex=load(TEXTURES)
 import html
 e=lambda t:html.escape(str(t),quote=True)
 card=lambda src,t,s,q,u:f'<figure data-q="{e(q).lower()}"><img loading=lazy src="{e(src)}"><b>{e(t)}</b><p>{e(s)}</p><a href="{e(u)}">source</a></figure>'
 ph=''.join(card(r['file'],r['object'],'; '.join(r['shows'])+' ('+r['view']+')',' '.join([r['id'],r['object'],r['view'],*r['tags'],*r['shows']]),r['source']) for r in rows)
 tx=''.join(card((TEXTURE_ROOT/r['id']/r['maps']['Color']).as_uri(),r['id'],r['look']+' | '+', '.join(r['suits']),' '.join([r['id'],r['look'],*r['tags'],*r['suits']]),r['source']) for r in tex)
 (HERE/'Browse.html').write_text('''<!doctype html><meta charset=utf8><title>Reference library</title><style>body{font:14px system-ui;margin:20px;background:#eee;color:#222}input{font-size:18px;padding:8px;width:min(500px,90%)}section{display:flex;flex-wrap:wrap;gap:12px}figure{margin:0;width:220px;background:#fff;padding:8px}img{width:100%;height:170px;object-fit:contain;background:#ddd}p{margin:4px 0;font-size:12px}</style><input id=q placeholder="Search photos and textures" autofocus><h2>Real photos ('''+str(len(rows))+')</h2><section>'+ph+'</section><h2>Texture sets on disk ('+str(len(tex))+')</h2><section>'+tx+'''</section><script>q.oninput=()=>{let w=q.value.toLowerCase().split(/\\s+/);document.querySelectorAll('figure').forEach(f=>f.hidden=!w.every(x=>f.dataset.q.includes(x)))}</script>''',encoding='utf8')
def main():
 sys.stdout.reconfigure(encoding='utf8')
 a=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter);s=a.add_subparsers(dest='c',required=True)
 f=s.add_parser('find');f.add_argument('text',nargs='+');f.add_argument('--photos',action='store_true');f.add_argument('--textures',action='store_true')
 p=s.add_parser('add-photo');p.add_argument('file')
 for k in ('source','object','shows','tags','view'):p.add_argument('--'+k,required=True)
 p.add_argument('--license',default='unstated, reference use only')
 t=s.add_parser('get-texture');t.add_argument('id');t.add_argument('--res',default='2K')
 b=s.add_parser('starter');b.add_argument('--res',default='2K')
 s.add_parser('check');s.add_parser('page');a=a.parse_args()
 if a.c=='starter':
  for i in settings.STARTER:print(TEXTURE_ROOT/get_texture(i,a.res)['id'],flush=True)
 elif a.c=='find':
  q=' '.join(a.text)
  if not a.textures:
   for r in find_photos(q):print('PHOTO  ',r['id'],'|',r['object'],'|','; '.join(r['shows']),'|',r['view'],'|',path_of(r))
  if not a.textures:
   for r in load(HERE/'symbols.json'):
    if any(k in (r['id']+' '+r['from_']).lower() for k in words(q)):print('SYMBOL ',r['id'],'|',r['from_'],'|',HERE/r['file'])
  if not a.photos:
   for r in find_textures(q):print('TEXTURE',r['id'],'|',(r['look']+' | '+str(TEXTURE_ROOT/r['id'])) if r['installed'] else r['name']+' | not downloaded: python remaster.py texture '+r['id'])
 elif a.c=='add-photo':print(add_photo(a.file,a.source,a.object,[x.strip() for x in a.shows.split(';')],a.tags.split(),a.view,a.license)['id']);page()
 elif a.c=='get-texture':print(TEXTURE_ROOT/get_texture(a.id,a.res)['id'])
 elif a.c=='page':page()
 else:
  bad=check();print(len(load(PHOTOS)),'photos',len(load(TEXTURES)),'texture sets on disk',len(load(CATALOG)),'in the online catalog');print('\n'.join(bad) or 'All files present and sourced')
  sys.exit(bool(bad))
if __name__=='__main__':main()
