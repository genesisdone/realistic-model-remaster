"""blender -b --python partshot.py -- MODEL_FOLDER [TEXTURE_FOLDER]   every part of proof/paint/list.npz by itself, painted, from the side its photo was taken (_0) and once turned (_1), lit by lamps and once more under an even white sky (_0c, _1c).
With a texture folder its pictures (SHEET_BaseColor.png, SHEET_NormalGL.png, SHEET_ORM.png) stand in for the ones in the model: that is how one part is tried without painting the rest."""
import bpy,bmesh,json,sys,numpy as np
from pathlib import Path
from mathutils import Vector,kdtree
sys.path.insert(0,str(Path(__file__).resolve().parent));from device import gpu
a=sys.argv[sys.argv.index('--')+1:];R=Path(a[0]).resolve();O=R/'proof/paint';name=json.loads((R/'model.json').read_text(encoding='utf8'))['name'];L=json.loads((O/'list.json').read_text(encoding='utf8'));z=np.load(O/'list.npz')
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=32;gpu(sc);sc.cycles.use_denoising=True;sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
# one even grey: a black part must not vanish in a black room
sc.world=bpy.data.worlds.new('Studio');sc.world.use_nodes=True;BG=next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND').inputs[0];BG.default_value=(.2,.21,.23,1);sc.render.resolution_x=sc.render.resolution_y=900;sc.render.image_settings.file_format='PNG'
bpy.ops.import_scene.gltf(filepath=str(R/f'game/{name}_LOD0.glb'))
if len(a)>1:
 for i in bpy.data.images:
  for f in Path(a[1]).resolve().glob('*.png'):
   s,k=f.stem.rsplit('_',1)
   if i.name.startswith(s+'_') and k in i.name:
    c=i.colorspace_settings.name
    if i.packed_file:i.unpack(method='REMOVE')
    i.source='FILE';i.filepath=str(f);i.reload();i.colorspace_settings.name=c
kd=kdtree.KDTree(len(z['c']))
for i,c in enumerate(z['c']):kd.insert(c,i)
kd.balance();M=[o for o in sc.objects if o.type=='MESH'];who={o.name:[int(z['own'][kd.find(o.matrix_world@p.center)[1]]) for p in o.data.polygons] for o in M}
for o in M:o.hide_render=True
cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'));sc.collection.objects.link(cam);sc.camera=cam;cam.data.type='ORTHO';cam.data.clip_start=.0002
def even(on):
 "An even white sky and no lamps: the picture then shows the color a surface has, without glare. The color is measured on it."
 for o in sc.objects:
  if o.type=='LIGHT':o.hide_render=on
 BG.default_value=(1,1,1,1) if on else (.2,.21,.23,1);sc.view_settings.view_transform='Standard' if on else 'AgX';sc.view_settings.look='None' if on else 'AgX - Medium High Contrast';sc.cycles.samples=12 if on else 32
def light(p,v,w):
 "The same three lamps for every part, sized to it and turned with the camera, so that two parts can be compared."
 for o in [o for o in sc.objects if o.type=='LIGHT']:bpy.data.objects.remove(o,do_unlink=True)
 up=Vector((0,0,1)) if abs(v.z)<.8 else Vector((0,-1,0));r=up.cross(v).normalized();u=v.cross(r);d=max(.02,w*1.6);cam.data.clip_end=d*20
 for x,y,q,e,s,k in((-.9,1.,.9,1.,1.,(1,.95,.88)),(1.3,.3,.7,.35,.8,(.82,.91,1)),(.2,1.,-.7,.5,.8,(1,.98,.94))):
  l=bpy.data.lights.new('Lamp','AREA');l.energy=e*30*d*d;l.size=s*d;l.color=k;o=bpy.data.objects.new('Lamp',l);sc.collection.objects.link(o);t=(r*x+u*y+v*q).normalized();o.location=p+t*d;o.rotation_euler=(-t).to_track_quat('-Z','Y').to_euler()
for q in L:
 new=[]
 for o in M:
  keep={i for i,k in enumerate(who[o.name]) if k==q['n']}
  if not keep:continue
  n=o.copy();n.hide_render=False;n.data=o.data.copy();sc.collection.objects.link(n);b=bmesh.new();b.from_mesh(n.data);b.faces.ensure_lookup_table();bmesh.ops.delete(b,geom=[f for f in b.faces if f.index not in keep],context='FACES');b.to_mesh(n.data);b.free();new.append(n)
 if not new:print('LOD0 has nothing of',q['part']);continue
 W=[n.matrix_world@v.co for n in new for v in n.data.vertices];p=sum(W,Vector())/len(W);f=Vector(q['front']).normalized();turn=(f+(Vector((.8,0,.55)) if abs(f.x)<.7 else Vector((0,-.8,.55)))).normalized();C=[]
 for j,v in enumerate((f,turn)):
  cam.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler();r=cam.rotation_euler.to_matrix();X=[(k-p)@r.col[0] for k in W];Y=[(k-p)@r.col[1] for k in W];w=max(max(X)-min(X),max(Y)-min(Y))*1.08;c=p+r.col[0]*((max(X)+min(X))/2)+r.col[1]*((max(Y)+min(Y))/2)
  light(c,v,w);cam.location=c+v*max(.1,w*4);cam.data.ortho_scale=w;sc.render.filepath=str(O/f'{q["slug"]}_{j}.png');bpy.ops.render.render(write_still=True);even(True);sc.render.filepath=str(O/f'{q["slug"]}_{j}c.png');bpy.ops.render.render(write_still=True);even(False);C.append(dict(at=list(c),x=list(r.col[0]),y=list(r.col[1]),z=list(v),wide=w))
 (O/f'{q["slug"]}.json').write_text(json.dumps(C))
 for n in new:bpy.data.objects.remove(n,do_unlink=True)
