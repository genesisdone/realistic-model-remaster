"""blender -b --python bake.py   place, direction and shading of every texel of both sheets, from the nearest level."""
import bpy,sys,json
from pathlib import Path
D=Path('.').resolve();bpy.ops.wm.read_factory_settings(use_empty=True)
K=Path(__file__).resolve().parent if '__file__' in globals() else Path(sys.argv[sys.argv.index('--python')+1]).resolve().parent
sys.path.insert(0,str(K));from device import gpu
for f in('kit','shape','mesh'):exec(compile(((K if f!='shape' else D)/f'{f}.py').read_text(encoding='utf8'),f+'.py','exec'))
sc=bpy.context.scene;gpu(sc)
start(0);model();pack();later=set(LATER) if CFG.get('share') else set();dup=lambda n:n in later or any(n.startswith(q) for q in CFG.get('repeats',[]))
o=build(0,'one',only=lambda n:not dup(n));q=build(0,'rest',only=dup) if CFG.get('repeats') or later else None;w=bpy.data.worlds.new('w');sc.world=w;w.light_settings.distance=CFG.get('shade_reach',.11)
_v=np.array([o.matrix_world@v.co for v in o.data.vertices]);_lo,_hi=_v.min(0),_v.max(0) # what the model stands on or hangs from shades it: a floor under it, a wall behind it, a ceiling over it, or nothing
if CFG.get('wall'):bpy.ops.mesh.primitive_plane_add(size=4,location=(0,float(_hi[1])+.0005,0),rotation=(1.5707963,0,0))
elif CFG.get('hang')=='ceiling':bpy.ops.mesh.primitive_plane_add(size=4,location=(0,0,float(_hi[2])+.0005))
elif CFG.get('hang'):bpy.ops.mesh.primitive_plane_add(size=4,location=(0,0,float(_lo[2])-3.))
else:bpy.ops.mesh.primitive_plane_add(size=4,location=(0,0,min(0.,float(_lo[2]))-.0005))
bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
imgs=[];A=[]
for m in o.data.materials:
 N=SHEETS[m.name];i=bpy.data.images.new(m.name,N,N,float_buffer=True,alpha=True,is_data=True);m.use_nodes=True;g=m.node_tree;t=g.nodes.new('ShaderNodeTexImage');t.image=i;g.nodes.active=t;g.nodes.remove(g.nodes['Principled BSDF']);e=g.nodes.new('ShaderNodeEmission');c=g.nodes.new('ShaderNodeNewGeometry');g.links.new(e.outputs[0],g.nodes['Material Output'].inputs[0]);imgs.append(i);A.append((g,e,c))
def bake(what,kind='EMIT',n=1):
 for g,e,c in A:g.links.new(c.outputs[what],e.inputs[0])
 sc.cycles.samples=n
 for i in imgs:i.pixels.foreach_set(np.zeros(i.size[0]**2*4,'f'))
 bpy.ops.object.bake(type=kind,margin=5,margin_type='EXTEND',use_clear=False);r=[]
 for i in imgs:N=i.size[0];a=np.zeros(N*N*4,'f');i.pixels.foreach_get(a);r.append(a.reshape(N,N,4)[::-1])
 print('BAKED',what,kind,flush=True);return r
P=bake('Position');K=bake('Normal');O_=bake('Position','AO',48)
for j,m in enumerate(SHEETS):np.save(D/f'art/{m}_place.npy',(P[j][...,:3]*1000).astype('f'));np.save(D/f'art/{m}_dir.npy',K[j][...,:3].astype('f2'));np.save(D/f'art/{m}_ao.npy',O_[j][...,0].astype('f2'));np.save(D/f'art/{m}_on.npy',P[j][...,3]>.5)
