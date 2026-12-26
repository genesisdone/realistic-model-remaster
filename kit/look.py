"""blender -b --python look.py -- out.png level view [view ...]  grey pictures of the shape"""
import bpy,sys,numpy as np
from mathutils import Vector
from pathlib import Path
D=Path('.').resolve();(D/'proof').mkdir(exist_ok=True);a=sys.argv[sys.argv.index('--')+1:];z=np.load(D/f'art/clay{a[1]}.npz')
import json;C=json.loads((D/'model.json').read_text(encoding='utf8'));VIEW={**{k:(v[0],[q*1000 for q in v[1]],v[2]*1000) for k,v in C['views'].items()},**{k:tuple(v) for k,v in C.get('look',{}).items()}} # both kinds of view names work
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;me=bpy.data.meshes.new('c');n=z['n'];i=z['i'];s=np.concatenate([[0],n.cumsum()]);me.from_pydata((z['v']/1000).tolist(),[],[i[s[k]:s[k+1]].tolist() for k in range(len(n))]);me.polygons.foreach_set('use_smooth',[True]*len(n));me.update();me.set_sharp_from_angle(angle=.7)
o=bpy.data.objects.new('c',me);sc.collection.objects.link(o);m=bpy.data.materials.new('g');m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(.5,.49,.47,1);b.inputs['Roughness'].default_value=.45;me.materials.append(m);w_=o.modifiers.new('n','WEIGHTED_NORMAL');w_.keep_sharp=True;w_.weight=60
g=m.node_tree;k=g.nodes.new('ShaderNodeNewGeometry');x=g.nodes.new('ShaderNodeMix');x.data_type='RGBA';x.inputs[6].default_value=(.5,.49,.47,1);x.inputs[7].default_value=(1,.05,.02,1);g.links.new(k.outputs['Backfacing'],x.inputs[0]);g.links.new(x.outputs[2],b.inputs['Base Color'])
sc.render.engine='BLENDER_EEVEE';sc.eevee.taa_render_samples=16;sc.render.resolution_x=sc.render.resolution_y=760;w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.35,.37,.4,1);sc.view_settings.view_transform='AgX'
for d,e in(((-.5,-.7,-.8),3.),((.9,.4,-.3),1.4),((0,.3,1),.8)):l=bpy.data.lights.new('s','SUN');l.energy=e;l.angle=.2;q=bpy.data.objects.new('s',l);q.rotation_euler=Vector(d).to_track_quat('-Z','Y').to_euler();sc.collection.objects.link(q)
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c'));sc.collection.objects.link(cam);sc.camera=cam;cam.data.lens=70;fs=[]
for v in a[2:]:
 d,t,h=VIEW[v];d=Vector(d).normalized();t=Vector(t)/1000;cam.location=t+d*h/1000*70/36*1.05;cam.data.clip_start=.01;cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler();sc.render.filepath=str(D/f'proof/_{a[1]}_{v}.png');bpy.ops.render.render(write_still=True);fs.append(sc.render.filepath)
im=[bpy.data.images.load(f) for f in fs];c=min(3,len(im));r=-(-len(im)//c);S=np.zeros((r*760,c*760,4),'f')
for k,q in enumerate(im):p=np.zeros(760*760*4,'f');q.pixels.foreach_get(p);S[(r-1-k//c)*760:(r-k//c)*760,k%c*760:(k%c+1)*760]=p.reshape(760,760,4)
q=bpy.data.images.new('s',c*760,r*760);q.pixels.foreach_set(S.ravel());q.filepath_raw=str(D/a[0]);q.file_format='PNG';q.save()
