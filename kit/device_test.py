import bpy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from device import gpu
k=gpu(bpy.context.scene);print('DEVICE renders on',k,', '.join(d.name for d in bpy.context.preferences.addons['cycles'].preferences.devices if d.use) if k!='CPU' else '(slow, a graphics card is much faster)')
