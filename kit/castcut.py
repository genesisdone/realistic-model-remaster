"""castcut.py : run by castlib.recut inside Blender. For every level: simplified body + bosses - holes, tidied afterwards."""
import bpy,bmesh,pickle,sys,time,numpy as np
from pathlib import Path
from mathutils import kdtree
d=Path(sys.argv[sys.argv.index('--')+1]);out=[];T0=time.time()
def obj(n,V,F,body=False):
 m=bpy.data.meshes.new(n);m.from_pydata([tuple(map(float,v)) for v in V],[],[tuple(map(int,f)) for f in F]);o=bpy.data.objects.new(n,m);bpy.context.scene.collection.objects.link(o)
 b=bmesh.new();b.from_mesh(m)
 if not body:bmesh.ops.recalc_face_normals(b,faces=b.faces) # the body keeps its own: a hollow closed in on all sides must go on facing inwards
 if b.calc_volume(signed=True)<0:bmesh.ops.reverse_faces(b,faces=b.faces)
 b.to_mesh(m);b.free();return o
def vol(o):
 b=bmesh.new();b.from_mesh(o.data);v=b.calc_volume(signed=True);k=sum(not e.is_manifold for e in b.edges);b.free();return v,k
def heal(o):
 "Hairline slits and slivers left by earlier cuts, which make the next one fail."
 b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=b.verts,dist=.02);bmesh.ops.dissolve_degenerate(b,edges=b.edges,dist=.02)
 bad=[e for e in b.edges if e.is_boundary]
 if bad:bmesh.ops.holes_fill(b,edges=bad,sides=8)
 b.to_mesh(o.data);b.free()
def step(o,V,F,op):
 "One cut; tries the fast solver, then the exact one, then both again on a healed body with the tool a hair aside; keeps the old body if all spoil it (more open edges than the body came with, or the wrong volume)."
 v0,k0=vol(o);old=o.data.copy()
 for a in range(4):
  t=obj('tool',np.asarray(V,float)+a*np.array([.031,-.023,.027]),F);vt=abs(vol(t)[0])
  for s in('MANIFOLD','EXACT'):
   o.data=old.copy()
   if a>1:heal(o)
   o.modifiers.clear();m=o.modifiers.new('b','BOOLEAN');m.object=t;m.operation=op;m.solver=s
   if s=='EXACT' and a>2:m.use_self=True
   dg=bpy.context.evaluated_depsgraph_get();dg.update();n=bpy.data.meshes.new_from_object(o.evaluated_get(dg));o.modifiers.clear();o.data=n;v,k=vol(o);g=v-v0
   if n.polygons and k<=max(k0,K0) and (-.02*vt-1<=g<=vt*1.02+1 if op=='UNION' else -vt*1.02-1<=g<=.02*vt+1):bpy.data.objects.remove(t);return 1
  bpy.data.objects.remove(t)
 o.data=old
 print('cut refused',op,'at',np.mean(V,0).round(1).tolist(),'size',np.ptp(V,0).round(1).tolist(),'change',round(g,1),'of',round(vt,1),'open',k,'was',k0,K0);return 0
for l,(V,F,add,cut,late,last) in enumerate(pickle.load(open(d/'in.pkl','rb'))):
 o=obj('body',V,F,True);v0,k0=vol(o)
 if k0: # simplifying folded it somewhere: made sound once, or every cut would be measured wrong
  old=o.data.copy();c=np.asarray(V).max(0)+50;t=obj('far',c+np.array([[x,y,z] for x in(0,1) for y in(0,1) for z in(0,1)]),[[0,1,3,2],[4,6,7,5],[0,4,5,1],[2,3,7,6],[0,2,6,4],[1,5,7,3]]);m=o.modifiers.new('b','BOOLEAN');m.object=t;m.operation='DIFFERENCE';m.solver='EXACT';m.use_self=True;dg=bpy.context.evaluated_depsgraph_get();dg.update();o.data=bpy.data.meshes.new_from_object(o.evaluated_get(dg));o.modifiers.clear();bpy.data.objects.remove(t);v,k=vol(o);print('cut body made sound:',k0,'->',k,'open edges, volume',round(100*v/v0,2),'%')
  if k>k0 or abs(v-v0)>.01*abs(v0):o.data=old
 b=bmesh.new();b.from_mesh(o.data);n1=len(b.faces);v1=b.calc_volume(signed=True);k1=sum(not e.is_manifold for e in b.edges) # points that only divide a flat face or a straight edge go: what is left are the true corners
 bmesh.ops.dissolve_limit(b,angle_limit=.03,verts=b.verts[:],edges=b.edges[:]);bmesh.ops.triangulate(b,faces=b.faces[:],quad_method='BEAUTY',ngon_method='BEAUTY');bmesh.ops.dissolve_degenerate(b,edges=b.edges[:],dist=.01);bmesh.ops.triangulate(b,faces=b.faces[:])
 if abs(b.calc_volume(signed=True)-v1)<.01*abs(v1) and sum(not e.is_manifold for e in b.edges)<=k1:b.to_mesh(o.data);print('cut tidied',l,n1,'->',len(b.faces))
 b.free();n0=len(o.data.polygons);bad=0;K0=vol(o)[1];own=kdtree.KDTree(len(o.data.vertices));[own.insert(v.co,i) for i,v in enumerate(o.data.vertices)];own.balance()
 for V1,F1 in add:bad+=1-step(o,V1,F1,'UNION')
 for V1,F1 in cut:bad+=1-step(o,V1,F1,'DIFFERENCE')
 for V1,F1 in late:bad+=1-step(o,V1,F1,'UNION')
 for V1,F1 in last:bad+=1-step(o,V1,F1,'DIFFERENCE')
 if len(o.data.polygons)<n0+3*(len(add)+len(cut)+len(late)+len(last))*.5:bad+=1;print('cut lost work: only',len(o.data.polygons),'faces after all cuts') # a later cut went back to an older body
 b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=b.verts,dist=.004)
 new={v for v in b.verts if own.find(v.co)[2]>.01} # only what the cuts made: the soft body keeps the faces it was given
 bmesh.ops.dissolve_limit(b,angle_limit=.08,verts=list(new),edges=[e for e in b.edges if e.verts[0] in new or e.verts[1] in new]) # splinters melt into the flat they lie on
 bmesh.ops.triangulate(b,faces=b.faces,quad_method='BEAUTY',ngon_method='BEAUTY');bmesh.ops.dissolve_degenerate(b,edges=b.edges,dist=.03);bmesh.ops.triangulate(b,faces=b.faces);b.verts.index_update()
 out.append((np.array([v.co[:] for v in b.verts],float),np.array([[v.index for v in f.verts] for f in b.faces])))
 print('cut level',l,n0,'->',len(b.faces),'triangles,',len(add),'bosses,',len(cut),'holes, refused',bad,round(time.time()-T0,1),'s, open edges',sum(not e.is_manifold for e in b.edges));b.free()
pickle.dump(out,open(d/'out.pkl','wb'))
