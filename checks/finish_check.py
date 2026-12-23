"""Used by: python remaster.py finish NAME [--keep]      python finish_check.py --test
The last step of a model. Runs every check on the files as they are now and writes checks/*.txt.
Only when every one passes are the old files of that model removed (with --keep they are only listed):
  art/*.npy, art/clay*.npz, art/raster_*.npz, art/texels.npz, art/log_*   measurements of the bake; bake.py makes them again
  proof/*.png, *.jpg older than the delivered model, unless a page, note or review in the folder shows them
  game/*_LOD*.glb with another model's or an old name, __pycache__. Versions ("variants") and extra pieces ("parts") named in model.json stay,
  and so does every file whose name has its own game/NAME.json
Never touched: shape.py, paint.py, every .json, game, maps, Clean, checks, references, the original, the first version, anything outside the folder.
What was removed is written to art/cleaned.json."""
import sys,json,time,tempfile
from pathlib import Path
MUST=('shape.py','paint.py','model.json','fit.json','art/islands.json')
def old(d,n):
 "Files that are safe to lose. Links are never followed."
 t=min((d/f'game/{n}_LOD{l}.glb').stat().st_mtime for l in range(4));told=' '.join(p.read_text(encoding='utf8',errors='ignore') for q in('*.html','*.json','*.md') for p in d.glob(q));L=[*d.glob('art/*.npy'),*d.glob('art/raster_*.npz'),*d.glob('art/texels.npz'),*d.glob('art/clay*.npz'),*d.glob('art/log_*')]
 L+=[p for q in('png','jpg') for p in d.glob(f'proof/*.{q}') if p.stat().st_mtime<t and p.name not in told]
 j=json.loads((d/'model.json').read_text(encoding='utf8'));mine={n,*(f'{n}_{q}' for q in j.get('variants',[])),*j.get('parts',[]),*(p.stem for p in d.glob('game/*.json'))} # other versions of the same shape, and the pieces it ships with, such as a plug and its lead
 L+=[p for p in d.glob('game/*_LOD*.glb') if p.stem.rsplit('_LOD',1)[0] not in mine]+[*d.glob('__pycache__/*.pyc')]
 return [p for p in L if p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(d)]
def finish(d,delete,run):
 d=Path(d).resolve();j=json.loads((d/'model.json').read_text(encoding='utf8'));n=j['name'];gone=[f for f in(*MUST,*(f'game/{n}_LOD{l}.glb' for l in range(4))) if not (d/f).is_file()]
 if gone:print(f'NOT DONE {n}: missing',*gone);return False
 stamp=[(d/f'game/{n}_LOD{l}.glb').stat().st_mtime for l in range(4)];r=d/'art/cleaned.json'
 if not list(d.glob('art/*_on.npy')) and r.exists():
  same=json.loads(r.read_text())['built']==stamp;print(f'{n}: '+('done and cleaned before' if same else 'changed since it was cleaned: bake and paint it again first'));return same
 bad=run(d,n)
 if bad:print(f'NOT DONE {n}: '+', '.join(bad)+' failed, see checks/. Nothing removed.');return False
 L=old(d,n);s=sum(p.stat().st_size for p in L);print(f'DONE {n}: every check passes. {len(L)} old files, {s/1e6:.0f} MB'+('' if delete else ' could go'))
 if delete:
  for p in L:p.unlink()
  c=d/'__pycache__'
  if c.is_dir() and not any(c.iterdir()):c.rmdir()
  r.write_text(json.dumps(dict(built=stamp,when=time.strftime('%Y-%m-%d'),mb=round(s/1e6),removed=[p.relative_to(d).as_posix() for p in L],again='python remaster.py build'),indent=1))
 else:print(*('   '+p.relative_to(d).as_posix() for p in L),sep='\n')
 return True
def test():
 import os
 with tempfile.TemporaryDirectory() as t:
  d=Path(t)/'Lamp/R1'
  for f in(*MUST,*(f'game/Lamp_LOD{l}.glb' for l in range(4)),'game/OldLamp_LOD0.glb','game/Lamp_Off_LOD0.glb','game/Plug_LOD0.glb','game/Lead_LOD0.glb','game/Lead.json','art/Body_on.npy','art/clay0.npz','art/log_Body.txt','proof/old.png','proof/shown.png','proof/new.png','maps/Body_BaseColor.png','Clean/maps/Body.png'):(d/f).parent.mkdir(parents=True,exist_ok=True);(d/f).write_text('x')
  (d/'model.json').write_text('{"name":"Lamp","variants":["Off"],"parts":["Plug"]}');(d/'review.json').write_text('{"a":"proof/shown.png"}');out=Path(t)/'other.npy';out.write_text('x')
  for f in('old','shown'):os.utime(d/f'proof/{f}.png',(1,1))
  all_=lambda:{p.relative_to(d).as_posix() for p in d.rglob('*') if p.is_file()};a=all_()
  assert not finish(d,True,lambda *q:['fit']) and all_()==a,'a failed check must stop it'
  assert finish(d,False,lambda *q:[]) and all_()==a,'with --keep nothing goes'
  (d/'game/Lamp_LOD3.glb').rename(d/'x');assert not finish(d,True,lambda *q:[]),'a missing level must stop it';(d/'x').rename(d/'game/Lamp_LOD3.glb')
  assert finish(d,True,lambda *q:[]);b=all_();assert a-b=={'game/OldLamp_LOD0.glb','art/Body_on.npy','art/clay0.npz','art/log_Body.txt','proof/old.png'},a-b
  assert out.exists() and finish(d,True,lambda *q:1/0);os.utime(d/'game/Lamp_LOD0.glb',(5,5));assert not finish(d,True,lambda *q:1/0),'a changed model must be baked again'
 print('self test ok')
if __name__=='__main__':
 A=sys.argv[1:]
 if A==['--test']:test()
 else:print(__doc__)
