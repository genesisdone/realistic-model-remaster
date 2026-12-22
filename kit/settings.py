"""Where things are on this computer. settings.json in the main folder is written by `python remaster.py setup`; environment variables win over it."""
import json,os,re,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];FILE=ROOT/'settings.json'
# scans kit/painter.py uses on every model for grain, dirt, scratches and finger marks. Others are fetched when a paint.py names them
STARTER='SurfaceImperfections016 SurfaceImperfections014 SurfaceImperfections013 SurfaceImperfections008 Scratches003 Scratches002 Fingerprints002 Metal055A Metal053C Metal041A PaintedMetal014 Rubber004 Plastic010'.split()
def load():return json.loads(FILE.read_text(encoding='utf8')) if FILE.is_file() else {}
def save(**new):FILE.write_text(json.dumps({**load(),**new},indent=1),encoding='utf8')
def textures():return Path(os.environ.get('PBR_LIBRARY') or load().get('textures') or ROOT/'library/textures')
def library():return Path(os.environ.get('PROP_LIBRARY') or ROOT/'library')
def scans():
 "Every scanned texture on this computer: {id: row}, with the folder that holds its maps."
 f=library()/'textures.json';rows=json.loads(f.read_text(encoding='utf8')) if f.is_file() else []
 return {r['id']:dict(r,folder=str(textures()/r['id'])) for r in rows}
def blender():
 "Blender's program file, or None."
 for p in (os.environ.get('BLENDER'),load().get('blender'),shutil.which('blender')):
  if p and Path(p).is_file():return str(p)
 places=[Path(os.environ.get('ProgramFiles','C:/Program Files'))/'Blender Foundation'] if os.name=='nt' else [Path('/Applications'),Path.home()/'Applications',Path('/opt'),Path.home()]
 found=[f for d in places if d.is_dir() for g in ('*/blender.exe','Blender*.app/Contents/MacOS/Blender','blender*/blender') for f in d.glob(g) if f.is_file()]
 return str(max(found,key=lambda f:[int(n) for n in re.findall(r'\d+',str(f.parent.name))] or [0])) if found else None
def font_named(name,size):
 "The font a label was designed with, or a plain one where this computer does not have it."
 from PIL import ImageFont
 try:return ImageFont.truetype(name,size)
 except OSError:return font(size,'b' in name.lower())
def font(size,bold=False):
 "A plain sans font for labels, whatever this computer has."
 from PIL import ImageFont
 for n in (('arialbd.ttf','Arial Bold.ttf','DejaVuSans-Bold.ttf','LiberationSans-Bold.ttf') if bold else ('arial.ttf','Arial.ttf','DejaVuSans.ttf','LiberationSans-Regular.ttf')):
  try:return ImageFont.truetype(n,size)
  except OSError:pass
 return ImageFont.load_default(size)
