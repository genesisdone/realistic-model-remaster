"""blender -b --python partshot.py -- MODEL_FOLDER [TEXTURE_FOLDER]   every part of proof/paint/list.npz by itself, painted, from the side its photo was taken (_0) and once turned (_1), lit by lamps and once more under an even white sky (_0c, _1c).
With a texture folder its pictures (SHEET_BaseColor.png, SHEET_NormalGL.png, SHEET_ORM.png) stand in for the ones in the model: that is how one part is tried without painting the rest."""
import bpy,bmesh,json,math,sys,numpy as np
from pathlib import Path
from mathutils import Vector,kdtree
sys.path.insert(0,str(Path(__file__).resolve().parent));from device import gpu
a=sys.argv[sys.argv.index('--')+1:];R=Path(a[0]).resolve();O=R/'proof/paint';name=json.loads((R/'model.json').read_text(encoding='utf8'))['name'];L=json.loads((O/'list.json').read_text(encoding='utf8'));z=np.load(O/'list.npz')
_l,_g=R/'art/islands.json',R/f'game/{name}_LOD0.glb'
if _l.is_file() and _g.is_file() and _l.stat().st_mtime>_g.stat().st_mtime+1:print('ERROR the shape was laid out again after the model was made: make the model first, or every part wears paint from another place');sys.exit(1)
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=32;sc.render.use_persistent_data=True;gpu(sc);sc.cycles.use_denoising=True;sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
# one even grey: a black part must not vanish in a black room
sc.world=bpy.data.worlds.new('Studio');sc.world.use_nodes=True;BG=next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND').inputs[0];BG.default_value=(.2,.21,.23,1);sc.render.resolution_x=sc.render.resolution_y=900;sc.render.image_settings.file_format='PNG'
# metal shows what stands around it: in an even room it looks like chalk. So, as in a photographer's tent, a wide white cloth above and to one side, a dark floor, a dark room and a soft white card behind the camera (without it every flat face turned to the camera is black), turned with the camera. The camera itself still sees the plain grey.
_W=sc.world.node_tree;_N=lambda k,**v:[q:=_W.nodes.new('ShaderNode'+k),[setattr(q,a_,b_) for a_,b_ in v.items()]][0]
_c=_N('TexCoord');_m=_N('Mapping',vector_type='VECTOR');TENT=_m.inputs['Rotation'];_x=_N('SeparateXYZ');_W.links.new(_c.outputs['Generated'],_m.inputs[0]);_W.links.new(_m.outputs[0],_x.inputs[0])
def _ramp(src,pts):
 r=_N('ValToRGB');e=r.color_ramp.elements;_W.links.new(src,r.inputs[0]);e[0].position,e[0].color=pts[0][0],(*[pts[0][1]]*3,1);e[1].position,e[1].color=pts[-1][0],(*[pts[-1][1]]*3,1)
 for p_,v_ in pts[1:-1]:e.new(p_).color=(v_,v_,v_,1)
 return r.outputs[0]
def _half(s):h=_N('MapRange');h.inputs['From Min'].default_value=-1;_W.links.new(s,h.inputs[0]);return h.outputs[0]
_up=_ramp(_half(_x.outputs[1]),[(0,.02),(.40,.03),(.52,.10),(.60,.75),(.80,.95),(1,.55)]);_side=_ramp(_half(_x.outputs[0]),[(0,.62),(.14,.62),(.22,.0),(1,.0)]);_d=_N('VectorMath',operation='DOT_PRODUCT');_d.inputs[1].default_value=(-.30,.34,.89);_W.links.new(_m.outputs[0],_d.inputs[0]);_card=_ramp(_half(_d.outputs['Value']),[(0,.0),(.84,.0),(.93,.22),(.975,.6),(1,.75)]);_a=_N('MixRGB',blend_type='ADD');_a.inputs[0].default_value=1;_W.links.new(_up,_a.inputs[1]);_W.links.new(_side,_a.inputs[2]);_s=_N('MixRGB',blend_type='ADD');_s.inputs[0].default_value=1;_W.links.new(_a.outputs[0],_s.inputs[1]);_W.links.new(_card,_s.inputs[2])
_bg=_N('Background');_W.links.new(_s.outputs[0],_bg.inputs[0]);_lp=_N('LightPath');_mx=_N('MixShader');_out=next(n for n in _W.nodes if n.type=='OUTPUT_WORLD');_plain=next(n for n in _W.nodes if n.type=='BACKGROUND' and n!=_bg)
_W.links.new(_lp.outputs['Is Camera Ray'],_mx.inputs[0]);_W.links.new(_bg.outputs[0],_mx.inputs[1]);_W.links.new(_plain.outputs[0],_mx.inputs[2]);_W.links.new(_mx.outputs[0],_out.inputs[0])
bpy.ops.import_scene.gltf(filepath=str(R/f'game/{name}_LOD0.glb'));sys.path.insert(0,str(Path(__file__).resolve().parent));from onesided import onesided;onesided()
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
PN=z['N'];PT=z['T']
def framed(q):
 "Corners to frame. A part that sits in two places, or a long line with one fitting on its photo, would come out as a few dots: then one of the pieces its photo shows is framed up close, with what stands round it."
 on=z['own']==q['n'];A=PT[on].reshape(-1,3);full=float(np.ptp(A,axis=0).max());best=None
 for k in q.get('aim') or []:
  a=PT[on&(PN==k)].reshape(-1,3);s=float(np.ptp(a,axis=0).max()) if len(a) else 0
  if s and (best is None or s>best[0]):best=(s,a)
 if best is None or best[0]*3>full:return None
 c=(best[1].min(0)+best[1].max(0))/2;near=A[(abs(A-c)<best[0]*1.3).all(1)];return [Vector(v) for v in near]
kd.balance();M=[o for o in sc.objects if o.type=='MESH'];who={o.name:[int(z['own'][kd.find(o.matrix_world@p.center)[1]]) for p in o.data.polygons] for o in M}
for o in M:o.hide_render=True
cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'));sc.collection.objects.link(cam);sc.camera=cam;cam.data.type='ORTHO';cam.data.clip_start=.0002
def even(on):
 "An even white sky and no lamps: the picture then shows the color a surface has, without glare. The color is measured on it."
 for o in sc.objects:
  if o.type=='LIGHT':o.hide_render=on
 _W.links.new((_plain if on else _mx).outputs[0],_out.inputs[0]);BG.default_value=(1,1,1,1) if on else (.2,.21,.23,1);sc.view_settings.view_transform='Standard' if on else 'AgX';sc.view_settings.look='None' if on else 'AgX - Medium High Contrast';sc.cycles.samples=12 if on else 32
def light(p,v,w):
 "The same three lamps for every part, sized to it and turned with the camera, so that two parts can be compared."
 for o in [o for o in sc.objects if o.type=='LIGHT']:bpy.data.objects.remove(o,do_unlink=True)
 up=Vector((0,0,1)) if abs(v.z)<.8 else Vector((0,-1,0));r=up.cross(v).normalized();u=v.cross(r);d=max(.02,w*1.6);cam.data.clip_end=d*20
 for x,y,q,e,s,k in((-.9,1.,.9,1.,1.,(1,.95,.88)),(1.3,.3,.7,.35,.8,(.82,.91,1)),(.2,1.,-.7,.5,.8,(1,.98,.94))):
  l=bpy.data.lights.new('Lamp','AREA');l.energy=e*30*d*d;l.size=s*d;l.color=k;o=bpy.data.objects.new('Lamp',l);sc.collection.objects.link(o);t=(r*x+u*y+v*q).normalized();o.location=p+t*d;o.rotation_euler=(-t).to_track_quat('-Z','Y').to_euler()
SHINE=[] # roughness and metal of every spot as flat color, for the check
for m_ in bpy.data.materials:
 if not m_.use_nodes:continue
 g_=m_.node_tree;b_=next((n for n in g_.nodes if n.type=='BSDF_PRINCIPLED'),None);o_=next((n for n in g_.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output),None)
 if not b_ or not o_ or not o_.inputs[0].links:continue
 k_=g_.nodes.new('ShaderNodeCombineColor');e_=g_.nodes.new('ShaderNodeEmission');g_.links.new(k_.outputs[0],e_.inputs[0])
 for w_,j_ in(('Roughness',1),('Metallic',2)):
  if b_.inputs[w_].links:g_.links.new(b_.inputs[w_].links[0].from_socket,k_.inputs[j_])
  else:k_.inputs[j_].default_value=b_.inputs[w_].default_value
 SHINE.append((g_,o_,o_.inputs[0].links[0].from_socket,e_.outputs[0]))
def shine(on):
 for g_,o_,a_,b_ in SHINE:g_.links.new(b_ if on else a_,o_.inputs[0])
 if on:sc.view_settings.view_transform='Raw';sc.cycles.samples=4
def glint(n):
 "From where a flat face mirrors the edge of the first lamp: half of it bright, half of it not, if it is smooth."
 n=Vector(n).normalized();l=Vector((-.9,1.,.9)).normalized();z=Vector((0,0,1));e=l.lerp(z,0);w=l.angle(z)-math.atan(.5);e=(z*math.sin(l.angle(z)-w)+l*math.sin(w)).normalized();h=(z+e).normalized();best=None
 for i in range(6000):
  c=1-2*(i+.5)/6000;a=math.pi*(1+5**.5)*(i+.5);s=math.sqrt(1-c*c);v=Vector((s*math.cos(a),s*math.sin(a),c));m=(-v).to_track_quat('-Z','Y').to_matrix();k=(m.col[0]*h.x+m.col[1]*h.y+m.col[2]*h.z).dot(n)
  if best is None or k>best[0]:best=(k,v)
 return best[1]
CHALK=bpy.data.materials.new('Chalk');CHALK.use_nodes=True;CHALK.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(1,1,1,1);CHALK.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=1
for q in L:
 new=[]
 for o in M:
  keep={i for i,k in enumerate(who[o.name]) if k==q['n']}
  if not keep:continue
  n=o.copy();n.hide_render=False;n.data=o.data.copy();sc.collection.objects.link(n);b=bmesh.new();b.from_mesh(n.data);b.faces.ensure_lookup_table();bmesh.ops.delete(b,geom=[f for f in b.faces if f.index not in keep],context='FACES');b.to_mesh(n.data);b.free();new.append(n)
 if not new:print('LOD0 has nothing of',q['part']);continue
 W=framed(q) or [n.matrix_world@v.co for n in new for v in n.data.vertices];p=sum(W,Vector())/len(W);f=Vector(q['front']).normalized();turn=(f+(Vector((.8,0,.55)) if abs(f.x)<.7 else Vector((0,-.8,.55)))).normalized();C=[]
 for j,v in enumerate([f,turn]+([glint(q['flat'])] if q.get('flat') else [])): # a flat shiny face mirrors one spot only: one more picture, aimed at the edge of a lamp
  cam.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler();r=cam.rotation_euler.to_matrix();TENT.default_value=r.transposed().to_euler();X=[(k-p)@r.col[0] for k in W];Y=[(k-p)@r.col[1] for k in W];w=max(max(X)-min(X),max(Y)-min(Y))*1.08;c=p+r.col[0]*((max(X)+min(X))/2)+r.col[1]*((max(Y)+min(Y))/2)
  light(c,v,w);cam.location=c+v*max(.1,w*4);cam.data.ortho_scale=w;sc.render.filepath=str(O/f'{q["slug"]}_{j}.png');bpy.ops.render.render(write_still=True);even(True);sc.render.filepath=str(O/f'{q["slug"]}_{j}c.png');bpy.ops.render.render(write_still=True);sc.view_layers[0].material_override=CHALK;sc.render.filepath=str(O/f'{q["slug"]}_{j}w.png');bpy.ops.render.render(write_still=True);sc.view_layers[0].material_override=None;shine(True);sc.render.filepath=str(O/f'{q["slug"]}_{j}r.png');bpy.ops.render.render(write_still=True);shine(False);even(False);C.append(dict(at=list(c),x=list(r.col[0]),y=list(r.col[1]),z=list(v),wide=w))
 (O/f'{q["slug"]}.json').write_text(json.dumps(C))
 for n in new:bpy.data.objects.remove(n,do_unlink=True)
