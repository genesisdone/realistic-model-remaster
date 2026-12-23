"""Turns the shape into a Blender object: one mesh, two materials, texture places from art/islands.json."""
import bpy,json,bmesh
def build(l,name=None,mats=None,only=None,known=False):
 """only(part name) limits the faces that are kept; known leaves out faces without a texture place of their own."""
 start(l);model();name=name or CFG["name"];T=json.loads((D/'art/islands.json').read_text());uv=places(T);O=[S[i] for i in range(len(F))];s=np.cumsum([0]+[len(q) for q in F]);owner={}
 for n,a,b in parts:
  for i in (a,):owner[a]=n
 ends=np.array([b for _,_,b in parts]);who=[parts[int(np.searchsorted(ends,q[0],'right'))][0] for q in F];keep=[i for i in range(len(F)) if (only is None or only(who[i])) and (not known or S[i] in T)]
 me=bpy.data.meshes.new(name);me.from_pydata((np.array(V)/1000).tolist(),[],[F[i] for i in keep]);u=me.uv_layers.new(name='UVMap');flat=np.concatenate([np.array(uv[s[i]:s[i+1]]) for i in keep]).astype('f');u.data.foreach_set('uv',flat.ravel())
 for m in mats or SHEETS:me.materials.append(m if not isinstance(m,str) else bpy.data.materials.new(m))
 me.polygons.foreach_set('material_index',[list(SHEETS).index((T.get(S[i]) or stand_in(S[i],T))['mat']) for i in keep]);me.polygons.foreach_set('use_smooth',[True]*len(keep));me.update()
 o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o)
 b=bmesh.new();b.from_mesh(me);loose=[v for v in b.verts if not v.link_faces];bmesh.ops.delete(b,geom=loose,context='VERTS');bmesh.ops.triangulate(b,faces=[f for f in b.faces if len(f.verts)>4],quad_method='BEAUTY',ngon_method='BEAUTY');b.to_mesh(me);b.free()
 me.set_sharp_from_angle(angle=radians(CFG.get('sharp',(38,46,61,61))[l]));bpy.context.view_layer.objects.active=o;o.select_set(True);m=o.modifiers.new('n','WEIGHTED_NORMAL');m.keep_sharp=True;m.weight=60;bpy.ops.object.modifier_apply(modifier='n');return o
