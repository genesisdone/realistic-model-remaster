"""Starter: a small sheet steel junction box with a lid, four screws and rubber feet. Replace it with your own prop.
Millimetres. Origin on the floor under the middle, x right, y away from the viewer, z up. The whole toolkit is described in guide/shape.md."""
exec(compile((K/'steel_file.py').read_text(encoding='utf8'),'steel_file.py','exec'))
WIDE,DEEP,HIGH=160.,110.,84.
def body():
 with part('body'):plate('b','paint',rr(WIDE,DEEP,7),HIGH-18,W.at(0,0,6),1.2,dens=1.)
def lid():
 with part('lid'):plate('l','paint',rr(WIDE+5,DEEP+5,9),13,W.at(0,0,HIGH-13.6),1.6) # overlaps the body by 0.6 mm, so no light shows between them
def screws():
 for i,(x,y) in enumerate(((-1,-1),(1,-1),(1,1),(-1,1))):screw(f'screw{i}',W.at(x*(WIDE/2-11),y*(DEEP/2-11),HIGH-.6,17+53*i),4.6,2.6)
def feet():
 for i,(x,y) in enumerate(((-1,-1),(1,-1),(1,1),(-1,1))):
  with part(f'foot{i}',2):turn('f','rubber',[(0,0),(8.4,0),(9.6,1.2),(9,6.6),(0,6.6)],W.at(x*(WIDE/2-18),y*(DEEP/2-18),0),24)
def model():
 body();lid();screws();feet()
