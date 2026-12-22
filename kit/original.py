"""blender -b --python original.py -- FILE OUT_FOLDER SCALE TURN   loads the old model, stands it on the floor, measures it and takes its pictures.
Writes original.glb (metres, z up, centred on the floor), info.json and one picture per side."""
import bpy,sys,json,numpy as np
from math import radians
from pathlib import Path
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent));import views
src,out,scale,turn=sys.argv[sys.argv.index('--')+1:][:4];src=Path(src);out=Path(out);out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True);e=src.suffix.lower()
if e in('.glb','.gltf'):bpy.ops.import_scene.gltf(filepath=str(src))
elif e=='.obj':bpy.ops.wm.obj_import(filepath=str(src))
elif e=='.fbx':bpy.ops.import_scene.fbx(filepath=str(src))
elif e=='.stl':bpy.ops.wm.stl_import(filepath=str(src))
elif e=='.ply':bpy.ops.wm.ply_import(filepath=str(src))
elif e=='.blend':
 with bpy.data.libraries.load(str(src)) as (a,b):b.objects=a.objects
 for o in b.objects:bpy.context.scene.collection.objects.link(o)
else:raise SystemExit('Cannot read '+e+': use glb, gltf, obj, fbx, stl, ply or blend')
O=[o for o in bpy.context.scene.objects if o.type=='MESH'];assert O,'no mesh in '+src.name
bpy.context.view_layer.update();T=Matrix.Rotation(radians(float(turn)),4,'Z')@Matrix.Scale(float(scale),4)
for o in O:
 w=T@o.matrix_world;o.data=o.data.copy();o.parent=None;o.animation_data_clear();o.matrix_world=Matrix();o.data.transform(w)
 if w.determinant()<0:o.data.flip_normals()
for o in [o for o in bpy.context.scene.objects if o not in O]:bpy.data.objects.remove(o)
P=np.concatenate([np.array([v.co for v in o.data.vertices]) for o in O]);lo,hi=P.min(0),P.max(0);move=Matrix.Translation(Vector((-(lo[0]+hi[0])/2,-(lo[1]+hi[1])/2,-lo[2])))
for o in O:o.data.transform(move)
def color(m):
 "Average color of a material, 0 to 255, tint included."
 if not m:return [128]*3,None
 b=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None) if m.use_nodes else None;c=np.array(b.inputs['Base Color'].default_value[:3] if b else m.diffuse_color[:3]);name=None
 if b and b.inputs['Base Color'].is_linked:
  todo=[b.inputs['Base Color'].links[0].from_node];c=np.ones(3)
  while todo:
   n=todo.pop()
   if n.type=='TEX_IMAGE' and n.image and n.image.size[0]:
    a=np.empty(len(n.image.pixels),'f');n.image.pixels.foreach_get(a);a=a.reshape(-1,n.image.channels)[:,:3];c=c*np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4).mean(0);name=n.image.name
   for i in n.inputs:
    if i.is_linked:todo.append(i.links[0].from_node)
    elif i.type=='RGBA' and n.type in('MIX','MIX_RGB') and i.enabled:c=c*np.array(i.default_value[:3])
 return [round(float(v)*255) for v in np.where(c<=.0031308,c*12.92,1.055*np.maximum(c,0)**(1/2.4)-.055)],name
area={};tris=0
for o in O:
 for p in o.data.polygons:
  tris+=len(p.vertices)-2;m=o.material_slots[p.material_index].material if o.material_slots and p.material_index<len(o.material_slots) else None;area[m]=area.get(m,0)+p.area
rows=[]
for m,a in sorted(area.items(),key=lambda x:-x[1]):c,t=color(m);rows.append(dict(material=m.name if m else 'none',average_rgb=c,texture=t,share_of_surface=round(a/max(1e-9,sum(area.values())),3)))
size=[round(float(v)*1000,1) for v in hi-lo];info=dict(file=src.name,size_mm=size,triangles=tris,pieces=[o.name for o in O],materials=rows)
(out/'info.json').write_text(json.dumps(info,indent=1),encoding='utf8')
bpy.ops.object.select_all(action='DESELECT')
for o in O:o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(out/'original.glb'),export_format='GLB',use_selection=True)
views.shoot({'original':out/'original.glb'},out)
print('ORIGINAL',size,'mm wide, deep, high,',tris,'triangles');[print('ORIGINAL',r) for r in rows]
