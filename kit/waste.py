"""blender -b --python waste.py -- MODEL_FOLDER... : which parts hold triangles that do nothing (same measure as topology_check.py), per level."""
import bpy,sys,os,json,numpy as np,importlib.util,types
from pathlib import Path
from collections import Counter
K=Path(sys.argv[sys.argv.index('--python')+1]).resolve().parent;src=(K/'kit.py').read_text(encoding='utf8')
s=(K.parent/'checks/topology_check.py').read_text(encoding='utf8');T={'__name__':'t'};exec(compile(s,'topology_check.py','exec'),T)
for a in sys.argv[sys.argv.index('--')+1:]:
 os.chdir(a);D=Path('.').resolve();g={'__name__':'tris','__file__':str(K/'kit.py')}
 exec(compile(src,'kit.py','exec'),g);g['D']=D;g['K']=K;exec(compile((D/'shape.py').read_text(encoding='utf8'),'shape.py','exec'),g)
 for l in range(4):
  g['start'](l);g['model']();V=np.array(g['V']);me=bpy.data.meshes.new('m');me.from_pydata(V.tolist(),[],[list(q) for q in g['F']]);me.calc_loop_triangles();n=len(me.loop_triangles);F=np.empty(n*3,'i4');me.loop_triangles.foreach_get('vertices',F);P=np.empty(n,'i4');me.loop_triangles.foreach_get('polygon_index',P)
  if len(me.polygons)!=len(g['S']):print('WASTE count differs')
  name=[k.split('/')[0].rstrip('0123456789-').rstrip('LR').rstrip('0123456789-') for k in g['S']];u=sorted(set(name));ix={k:i for i,k in enumerate(u)};M=np.array([ix[name[p]] for p in P]);T['load']=lambda p:(V.astype(float),F.reshape(-1,3).astype(int),M,u)
  q=T['study']('x',2e-5);w=sorted(((v['wasted'],v['tris'],k) for k,v in q['parts'].items()),reverse=True)[:7];print('WASTE',Path(a).parent.name,'LOD',l,q['tris'],'tris',q['wasted'],'waste',q['poles'],'poles |',', '.join(f'{k} {x}/{y}' for x,y,k in w if x))
