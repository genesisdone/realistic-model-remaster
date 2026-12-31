"""Render registered comparisons of the embedded glTF, without rebuilding geometry."""
from pathlib import Path
import bpy,math,sys
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent));from device import gpu,sky;from onesided import onesided
D=Path('.').resolve()
out=D/'proof';out.mkdir(exist_ok=True)
# direction, point of interest, field width in metres, image size
import json;CFG=json.loads((D/'model.json').read_text(encoding='utf8'));views={k:tuple(v) for k,v in CFG['views'].items()}
def load(mode,l):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 sc=bpy.context.scene
 sc.render.engine='CYCLES';sc.cycles.samples=40;sc.cycles.max_bounces=4;sc.cycles.transparent_max_bounces=32
 gpu(sc)
 sc.cycles.use_denoising=True;sc.cycles.seed=310
 sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
 sc.world=bpy.data.worlds.new('Studio');sky(sc.world)
 sc.render.image_settings.file_format='PNG'
 sc.render.resolution_percentage=100
 ldir={'clean':D/'Clean','wear':D}[mode]
 bpy.ops.import_scene.gltf(filepath=str(ldir/'game'/f'{CFG["name"]}_LOD{l}.glb'));onesided()
 if mode=='wear' and not l and 'save' in args:
  bpy.context.preferences.filepaths.save_version=0
  bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(D/f'{CFG["name"]}.blend'),compress=True)
 W_=[o.matrix_world@Vector(c) for o in sc.objects if o.type=='MESH' for c in o.bound_box];low,back=min(0,min(v.z for v in W_)),max(v.y for v in W_)
 bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,low-.00001 if not CFG.get('wall') else low-.6))
 floor=bpy.data.materials.new('Slab');floor.diffuse_color=(.064,.066,.069,1);floor.use_nodes=True;b=floor.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(.13,.132,.137,1);b.inputs['Roughness'].default_value=.75;bpy.context.object.data.materials.append(floor)
 if CFG.get('wall'): # wall-hung: a wall right behind it instead of a table
  bpy.context.object.name='Plane';bpy.ops.mesh.primitive_plane_add(size=100,location=(0,back+.0002,0),rotation=(1.5707963,0,0));bpy.context.object.name='Wall';bpy.context.object.data.materials.append(floor)
 cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Comparison'))
 sc.collection.objects.link(cam);sc.camera=cam;cam.data.type='ORTHO';cam.data.clip_start=.0002
 return sc
def expose(sc,name,mode,l,light):
 for o in list(sc.objects):
  if o.type=='LIGHT':bpy.data.objects.remove(o,do_unlink=True)
 ang,t,w,a,b=views[name];p=Vector(t);ang=Vector(ang).normalized()
 cam=sc.camera;cam.location=p+ang*max(2.2,w*1.3);cam.data.ortho_scale=w
 cam.rotation_euler=(-ang).to_track_quat('-Z','Y').to_euler()
 sc.render.resolution_x=a;sc.render.resolution_y=b
 bpy.data.objects['Plane'].hide_render=ang.z<0
 if 'Wall' in bpy.data.objects:bpy.data.objects['Wall'].hide_render=ang.y>0

 far=max(1,w/2.7) # wide pictures: the lamps step back, or they stand inside a long model
 def lamp(vec,energy,size,other,color):
  data=bpy.data.lights.new('Strip','AREA');data.energy=energy*far*far;data.shape='RECTANGLE'
  data.size=size*far;data.size_y=other*far;data.color=color
  obj=bpy.data.objects.new('Strip',data);sc.collection.objects.link(obj)
  obj.location=p+Vector(vec).normalized()*1.65*far
  obj.rotation_euler=(p-obj.location).to_track_quat('-Z','Y').to_euler()
 if ang.z<0:lamp((.36,-.6,-1),68,1.5,1.45,(1,.96,.87))
 s=1 if ang.y<0 else -1
 normal=Vector((-1,0,0)) if name=='side' else Vector((0,-s,0))
 spec=2*ang.dot(normal)*normal-ang
 if light=='soft':
  lamp((-.45,-s,1.2),64,1.6,1.6,(1,.93,.83))
  lamp((1.1,-s*.6,.51),22,1.15,1.4,(.81,.91,1))
  lamp((.75,s,1.2),55,.9,1.1,(1,.98,.94))
 else:
  # Move the reflected strip across the clear part of the panel.
  lamp(spec+Vector((.106,-.01,.125)),10,.075,1.02,(1,.965,.91))
  lamp((.39,-s,.95),12,1,1,(.8,.87,1))
 if l:
  sc.render.resolution_percentage=(100,66,42,24)[l]
 sc.render.filepath=str(out/f'{name}_{light}_{mode}{l}.png')
 bpy.ops.render.render(write_still=True)
args=sys.argv[sys.argv.index('--')+1:]
for mode in [q for q in args if q in ('wear','clean')]:
 for l in [int(s) for s in args if s.isdigit()]:
  sc=load(mode,l)
  for view in [a for a in args if a in views]:
   for light in [a for a in args if a in ('soft','rake')]:expose(sc,view,mode,l,light)
