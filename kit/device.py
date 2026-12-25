"""Picks the fastest way Cycles can render on this computer. REMASTER_CPU=1 forces the processor."""
import bpy,os
def gpu(sc):
 sc.render.engine='CYCLES';p=bpy.context.preferences.addons['cycles'].preferences
 for kind in () if os.environ.get('REMASTER_CPU') else ('OPTIX','CUDA','HIP','METAL','ONEAPI'):
  try:p.compute_device_type=kind
  except TypeError:continue # this Blender was built without it
  p.get_devices()
  if any(d.type==kind for d in p.devices):
   for d in p.devices:d.use=d.type==kind
   sc.cycles.device='GPU'
   if hasattr(sc.cycles,'denoising_use_gpu'):sc.cycles.denoising_use_gpu=True # on the processor cleaning one picture takes longer than drawing it
   return kind
 sc.cycles.device='CPU';return 'CPU'
def sky(w):
 "The room fades to dark where it meets the floor, so low cameras see no edge. Only the camera sees this; the light in the room stays the same."
 w.use_nodes=True;old=next((tuple(q.inputs[0].default_value) for q in w.node_tree.nodes if q.type=='BACKGROUND'),(.0509,.0509,.0509,1));T=w.node_tree;N=T.nodes;L=T.links;N.clear();n=lambda k,**v:[q:=N.new('ShaderNode'+k),[setattr(q,a,b) for a,b in v.items()]][0]
 c=old;x=n('TexCoord');s=n('SeparateXYZ');r=n('MapRange',interpolation_type='SMOOTHSTEP');r.inputs['From Min'].default_value=0;r.inputs['From Max'].default_value=.45
 p=n('LightPath');g=n('Mix',data_type='RGBA');g.inputs[6].default_value=(.0075,.0075,.0078,1);g.inputs[7].default_value=c;m=n('Mix',data_type='RGBA');m.inputs[6].default_value=c;b=n('Background');o=n('OutputWorld')
 for q,e in ((x.outputs['Generated'],s.inputs[0]),(s.outputs[2],r.inputs[0]),(r.outputs[0],g.inputs[0]),(p.outputs['Is Camera Ray'],m.inputs[0]),(g.outputs[2],m.inputs[7]),(m.outputs[2],b.inputs[0]),(b.outputs[0],o.inputs[0])):L.new(q,e)
