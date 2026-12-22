"""blender -b --python keys.py   pieces of the far levels that have no texture place of their own at LOD0 (they would show a wrong patch)."""
import sys;from pathlib import Path
src=(Path(sys.argv[sys.argv.index('--python')+1]).resolve().parent/'clay.py').read_text(encoding='utf8').split('for l in')[0]
exec(compile(src,'clay','exec'));T=None
for l in range(4):
 start(l);model()
 if T is None:T=set(S);continue
 miss=sorted(set(S)-T);print('KEYS',l,len(miss),'without a place',miss[:14])
