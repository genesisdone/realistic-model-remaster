"""Clear sheets named in model.json "one_sided" are seen from their front only: a mirror coating that throws light back at one side and is looked through from the other.
A game simply does not draw the back of such faces. Cycles draws both, so for pictures the back is made fully clear here."""
import bpy
def onesided():
 for m in bpy.data.materials:
  if not m.use_nodes or not m.use_backface_culling or m.get('onesided'):continue
  n=m.node_tree;b=next((x for x in n.nodes if x.type=='BSDF_PRINCIPLED'),None)
  if not b or not b.inputs['Alpha'].is_linked:continue # only clear ones
  a=b.inputs['Alpha'].links[0].from_socket;g=n.nodes.new('ShaderNodeNewGeometry');k=n.nodes.new('ShaderNodeMath');k.operation='SUBTRACT';k.use_clamp=True;n.links.new(a,k.inputs[0]);n.links.new(g.outputs['Backfacing'],k.inputs[1]);n.links.new(k.outputs[0],b.inputs['Alpha']);m['onesided']=1
