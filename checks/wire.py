"""blender -b --python wire.py -- OUT.png "ax,ay,az" size MODEL.glb [MODEL.glb ...]   clean wireframe pictures side by side.
Direction the camera looks from, picture size, then the levels. Each triangle edge is drawn; joined corners are welded first."""
import bpy,sys,numpy as np,bmesh
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:];d=Vector([float(q) for q in a[1].split(',')]).normalized();N=int(a[2]);im=[]
for g in a[3:]:
 bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;bpy.ops.import_scene.gltf(filepath=g);sc.render.engine='BLENDER_WORKBENCH';sc.render.resolution_x=sc.render.resolution_y=N
 s=sc.display.shading;s.light='FLAT';s.color_type='SINGLE';s.single_color=(.82,.82,.82);s.background_type='VIEWPORT';s.background_color=(.03,.03,.03);s.show_cavity=False
 O=[o for o in sc.objects if o.type=='MESH'];P=[];t=0
 for o in O:
  t+=sum(len(p.vertices)-2 for p in o.data.polygons);P+=[o.matrix_world@Vector(c) for c in o.bound_box];w=o.copy();w.data=o.data.copy();sc.collection.objects.link(w);b=bmesh.new();b.from_mesh(w.data);bmesh.ops.remove_doubles(b,verts=b.verts,dist=1e-6);b.to_mesh(w.data);b.free()
  w.data.materials.clear();m=w.modifiers.new('w','WIREFRAME');w['wire']=1
 c=sum(P,Vector())/len(P);cam=bpy.data.objects.new('c',bpy.data.cameras.new('c'));sc.collection.objects.link(cam);sc.camera=cam;cam.data.type='ORTHO';cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler();R=cam.rotation_euler.to_matrix();u,v=R.col[0],R.col[1];x=[(p-c)@u if False else (p-c).dot(u) for p in P];y=[(p-c).dot(v) for p in P];S=max(max(x)-min(x),max(y)-min(y))*1.05
 cam.location=c+u*(max(x)+min(x))/2+v*(max(y)+min(y))/2+d*S*3;cam.data.ortho_scale=S;cam.data.clip_end=S*9
 for o in sc.objects:
  if o.get('wire'):
   m=o.modifiers['w'];m.thickness=S/N*.9;m.use_even_offset=False;o.color=(.05,.06,.1,1)
  elif o.type=='MESH':o.color=(.82,.82,.82,1)
 s.color_type='OBJECT';sc.render.filepath=a[0]+'.t.png';sc.view_settings.view_transform='Standard';bpy.ops.render.render(write_still=True);q=bpy.data.images.load(a[0]+'.t.png');z=np.zeros(N*N*4,'f');q.pixels.foreach_get(z);im.append(z.reshape(N,N,4));print('WIRE',g.replace('\\','/').split('/')[-1],t,flush=True)
z=np.concatenate(im,1);q=bpy.data.images.new('s',z.shape[1],N);q.pixels.foreach_set(z.ravel());q.filepath_raw=a[0];q.file_format='PNG';q.save();import os;os.remove(a[0]+'.t.png')
