"""castcut.py : run by recut() in cast.py inside Blender. For every level: simplified body + bosses - holes, tidied afterwards."""
import bpy,bmesh,pickle,sys,time,numpy as np
from pathlib import Path
d=Path(sys.argv[sys.argv.index('--')+1]);out=[];T0=time.time()
def obj(n,V,F,body=False):
 m=bpy.data.meshes.new(n);m.from_pydata([tuple(map(float,v)) for v in V],[],[tuple(map(int,f)) for f in F]);o=bpy.data.objects.new(n,m);bpy.context.scene.collection.objects.link(o)
 b=bmesh.new();b.from_mesh(m)
 if not body:bmesh.ops.recalc_face_normals(b,faces=b.faces) # the body keeps its own: a hollow closed in on all sides must go on facing inwards
 if b.calc_volume(signed=True)<0:bmesh.ops.reverse_faces(b,faces=b.faces)
 b.to_mesh(m);b.free();return o
def vol(o):
 b=bmesh.new();b.from_mesh(o.data);v=b.calc_volume(signed=True);k=sum(not e.is_manifold for e in b.edges);b.free();return v,k
def step(o,V,F,op):
 "One cut; tries the fast solver, then the exact one, and keeps the old body if both spoil it."
 t=obj('tool',V,F);v0,k0=vol(o);vt=abs(vol(t)[0]);old=o.data.copy()
 for s in('MANIFOLD','EXACT'):
  o.modifiers.clear();m=o.modifiers.new('b','BOOLEAN');m.object=t;m.operation=op;m.solver=s
  dg=bpy.context.evaluated_depsgraph_get();dg.update();n=bpy.data.meshes.new_from_object(o.evaluated_get(dg));o.modifiers.clear();o.data=n;v,k=vol(o);g=v-v0
  if n.polygons and k<=k0 and (-.02*vt-1<=g<=vt*1.02+1 if op=='UNION' else -vt*1.02-1<=g<=.02*vt+1):bpy.data.objects.remove(t);return 1
  o.data=old.copy()
 print('cut refused',op,'at',np.mean(V,0).round(1).tolist(),'size',np.ptp(V,0).round(1).tolist(),'change',round(g,1),'of',round(vt,1),'open',k);bpy.data.objects.remove(t);return 0
for l,(V,F,add,cut,late,last) in enumerate(pickle.load(open(d/'in.pkl','rb'))):
 o=obj('body',V,F,True);v0,k0=vol(o)
 if k0: # simplifying folded it somewhere: made sound once, or every cut would be measured wrong
  old=o.data.copy();c=np.asarray(V).max(0)+50;t=obj('far',c+np.array([[x,y,z] for x in(0,1) for y in(0,1) for z in(0,1)]),[[0,1,3,2],[4,6,7,5],[0,4,5,1],[2,3,7,6],[0,2,6,4],[1,5,7,3]]);m=o.modifiers.new('b','BOOLEAN');m.object=t;m.operation='DIFFERENCE';m.solver='EXACT';m.use_self=True;dg=bpy.context.evaluated_depsgraph_get();dg.update();o.data=bpy.data.meshes.new_from_object(o.evaluated_get(dg));o.modifiers.clear();bpy.data.objects.remove(t);v,k=vol(o);print('cut body made sound:',k0,'->',k,'open edges, volume',round(100*v/v0,2),'%')
  if k>k0 or abs(v-v0)>.01*abs(v0):o.data=old
 n0=len(o.data.polygons);bad=0
 for V1,F1 in add:bad+=1-step(o,V1,F1,'UNION')
 for V1,F1 in cut:bad+=1-step(o,V1,F1,'DIFFERENCE')
 for V1,F1 in late:bad+=1-step(o,V1,F1,'UNION')
 for V1,F1 in last:bad+=1-step(o,V1,F1,'DIFFERENCE')
 b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=b.verts,dist=.004)
 bmesh.ops.dissolve_limit(b,angle_limit=.035,verts=b.verts,edges=b.edges) # splinters left by the cuts melt into the flat they lie on
 bmesh.ops.triangulate(b,faces=b.faces,quad_method='BEAUTY',ngon_method='BEAUTY');bmesh.ops.dissolve_degenerate(b,edges=b.edges,dist=.03);bmesh.ops.triangulate(b,faces=b.faces);b.verts.index_update()
 out.append((np.array([v.co[:] for v in b.verts],float),np.array([[v.index for v in f.verts] for f in b.faces])))
 print('cut level',l,n0,'->',len(b.faces),'triangles,',len(add),'bosses,',len(cut),'holes, refused',bad,round(time.time()-T0,1),'s, open edges',sum(not e.is_manifold for e in b.edges));b.free()
pickle.dump(out,open(d/'out.pkl','wb'))
