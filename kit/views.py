"""The same six sides of several models under one camera, light and scale.
blender -b --python views.py -- OUT_FOLDER NAME=file.glb [NAME=file.glb ...]   writes NAME_front.png and so on"""
import bpy,sys,numpy as np
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent));from device import gpu,sky;from onesided import onesided
SIDES={'front':(-.5,-1,.35),'back':(.5,1,.35),'left':(-1,-.14,.16),'right':(1,-.14,.16),'top':(-.35,-1,1.6),'underside':(.3,-.7,-.8)}
def shoot(models,out,sides=SIDES,size=900):
 out=Path(out);out.mkdir(parents=True,exist_ok=True);boxes=[]
 bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;gpu(sc);sc.cycles.samples=40;sc.cycles.use_denoising=True;sc.cycles.seed=310
 sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.world=bpy.data.worlds.new('Studio');sky(sc.world);sc.render.image_settings.file_format='PNG'
 G={}
 for n,f in models.items():
  old=set(sc.objects);bpy.ops.import_scene.gltf(filepath=str(f));onesided();G[n]=[o for o in sc.objects if o not in old];bpy.context.view_layer.update()
  q=np.array([o.matrix_world@Vector(c) for o in G[n] if o.type=='MESH' for c in o.bound_box]);boxes.append((q.min(0),q.max(0)))
 for (lo,hi),n in zip(boxes,G): # every model stands on the floor, centred like the first one
  if n!=next(iter(G)):
   a,b=boxes[0];d=Vector(((a[0]+b[0]-lo[0]-hi[0])/2,(a[1]+b[1]-lo[1]-hi[1])/2,a[2]-lo[2]))
   for o in G[n]:
    if o.parent is None:o.location+=d
 lo=np.min([b[0] for b in boxes],0);hi=np.max([b[1] for b in boxes],0);c=Vector((boxes[0][0]+boxes[0][1])/2);r=float(np.linalg.norm(hi-lo))/2
 bpy.ops.mesh.primitive_plane_add(size=r*60,location=(c.x,c.y,float(lo[2])-r*2e-4));floor=bpy.context.object;m=bpy.data.materials.new('Floor');m.diffuse_color=(.2,.2,.2,1);m.use_nodes=True;m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.16,.16,.165,1);m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.8;floor.data.materials.append(m)
 cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'));sc.collection.objects.link(cam);sc.camera=cam;cam.data.lens=85;cam.data.clip_start=r*.01;cam.data.clip_end=r*200
 L=[]
 for where,power,wide in(((-.55,-.9,1.2),64,1.6),((1.1,-.5,.5),22,1.3),((.3,1.1,1.1),50,1.1)):
  l=bpy.data.lights.new('Light','AREA');l.energy=power*r*r;l.size=wide*r;o=bpy.data.objects.new('Light',l);sc.collection.objects.link(o);L.append((o,Vector(where)))
 for s,d in sides.items():
  d=Vector(d).normalized();flip=-1 if d.y>0 else 1;floor.hide_render=d.z<0
  x=d.cross(Vector((0,0,1))).normalized();y=x.cross(d);q=[Vector(p)-c for a,b in boxes for p in ((i,j,k) for i in(a[0],b[0]) for j in(a[1],b[1]) for k in(a[2],b[2]))]
  w=2*max(abs(p.dot(x)) for p in q);h=2*max(abs(p.dot(y)) for p in q);k=min(1.5,max(.5,w/max(h,1e-6)));sc.render.resolution_x=int(size*min(1,k));sc.render.resolution_y=int(size*min(1,1/k))
  cam.location=c+d*(max(w,h)*.5/np.tan(np.arctan(18/85))*1.12+r*.6);cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
  for o,v in L:o.location=c+Vector((v.x*flip,v.y*flip,v.z*(1 if d.z>=0 else -1))).normalized()*r*2.6;o.rotation_euler=(c-o.location).to_track_quat('-Z','Y').to_euler()
  for n,objs in G.items():
   for g in G.values():
    for o in g:o.hide_render=g is not objs
   sc.render.filepath=str(out/f'{n}_{s}.png');bpy.ops.render.render(write_still=True)
if __name__=='__main__':
 a=sys.argv[sys.argv.index('--')+1:];shoot(dict(q.split('=',1) for q in a[1:]),a[0])
