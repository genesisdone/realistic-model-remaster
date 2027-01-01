"""Negative controls for the counterpart rule. Each deliberately wrong part must fail."""
import copy,json,tempfile
from pathlib import Path
from PIL import Image
import os,shutil,atexit
_lib=Path(tempfile.mkdtemp());atexit.register(shutil.rmtree,_lib,True);_src=Path(__file__).resolve().parents[1]/'library' # a small library of its own, so the test runs on a fresh copy
for _n in('library.py','sockets.json','texture_catalog.json'):shutil.copy(_src/_n,_lib/_n)
for _n,_v in {'photos':[dict(id='vga0',file='photos/vga0.png',kind='photo',object='15 pin VGA socket on a computer',shows=['pin rows','two jackscrews'],tags=['vga','socket','port','metal'],view='front',size=[9,9],source='test',license='test',sha256='')],'textures':[dict(id='Plastic010',folder='.',maps={},size=[9,9],look='grained plastic',tags=['plastic'],suits=[],source='test',license='CC0')],'symbols':[dict(id='usb',file='symbols/usb.png',from_='test',source='test')],'brands/brands':dict(brands=[dict(name='Lockmaster',file='l.png',texture='t',fits=['lock'],note='',sharp_up_to_cm=2)])}.items():
    (_lib/_n).parent.mkdir(exist_ok=True);(_lib/f'{_n}.json').write_text(json.dumps(_v))
(_lib/'photos').mkdir();Image.new('RGB',(9,9)).save(_lib/'photos/vga0.png');os.environ['PROP_LIBRARY']=str(_lib)
import part_review as r,surface_check as sc,period
period.LIMIT=2008;r.NEVER=['BADNAME']
import numpy as np,cv2 as cv,struct
def block(c,size,skip='',scale=1.):
    """Closed box in metres, Z up, faces outward, texture at the same scale on every side. skip leaves sides out: x X y Y z Z."""
    T=[];U=[];c=np.asarray(c,float);h=np.asarray(size,float)/2
    for a in range(3):
        for s in(-1,1):
            if ('XYZ' if s>0 else 'xyz')[a] in skip:continue
            i,j=(a+1)%3,(a+2)%3;e=np.eye(3);q=[c+s*h[a]*e[a]+x*h[i]*e[i]+y*h[j]*e[j] for x,y in((-1,-1),(1,-1),(1,1),(-1,1))];u=np.array([(0,0),(2*h[i],0),(2*h[i],2*h[j]),(0,2*h[j])])*scale*8
            for t in((0,1,2),(0,2,3)) if s>0 else((0,2,1),(0,3,2)):T.append([q[k] for k in t]);U.append(u[list(t)])
    return np.array(T),np.array(U)
def solid_uv(path,*parts):
    T=np.concatenate([p[0] for p in parts]).reshape(-1,3).astype('f4');U=np.concatenate([p[1] for p in parts]).reshape(-1,2).astype('f4');P=np.stack([T[:,0],T[:,2],-T[:,1]],1);b=P.tobytes()+U.tobytes();A=lambda i,t:dict(bufferView=i,componentType=5126,count=len(P),type=t)
    j=json.dumps(dict(asset=dict(version='2.0'),buffers=[dict(byteLength=len(b))],bufferViews=[dict(buffer=0,byteLength=P.nbytes),dict(buffer=0,byteOffset=P.nbytes,byteLength=U.nbytes)],accessors=[A(0,'VEC3'),A(1,'VEC2')],materials=[dict(name='Case')],
     meshes=[dict(primitives=[dict(attributes=dict(POSITION=0,TEXCOORD_0=1),material=0)])],nodes=[dict(mesh=0)],scenes=[dict(nodes=[0])],scene=0)).encode();j+=b' '*(-len(j)%4)
    path.write_bytes(struct.pack('<4s4I',b'glTF',2,28+len(j)+len(b),len(j),0x4e4f534a)+j+struct.pack('<II',len(b),0x004e4942)+b)
def fit_tests(t):
    # A 100 mm box with a button on top, then one thing wrong at a time
    import fit_check as ft;ft.FINE=160 # small models, so coarse pictures will do
    box=block((0,0,.05),(.1,.1,.1));button=block((0,0,.103),(.02,.02,.0062));far=t/'x_LOD1.glb';note=t/'fit.json'
    def go(*parts,lod=None,**spec):
        solid_uv(t/'x_LOD0.glb',*parts);solid_uv(far,*(lod or parts));note.write_text(json.dumps(spec));return ft.faults(t/'x_LOD0.glb',note)
    assert go(box,button)==[],go(box,button)
    squash=(box[0],np.concatenate([box[1][:-2],box[1][-2:]*[1,.2]]));coarse=(box[0],np.concatenate([box[1][:-2],box[1][-2:]*.15]));fine=(box[0],np.concatenate([box[1][:-2],box[1][-2:]*7]))
    ring=[((x*.009,y*.009,.1),(x*.012,y*.012,.1)) for x,y in((-1,-1),(0,-1),(1,-1),(1,0),(1,1),(0,1),(-1,1),(-1,0))];mark=lambda:[dict(name='sticker',normal=[0,0,1],points=ring)]
    label=lambda h:block((0,0,.1+h/2),(.02,.02,h))
    assert go(box,label(.0001),flat=mark())==[]
    w=.12;M=np.array([[1,0,0],[0,np.cos(w),np.sin(w)],[0,-np.sin(w),np.cos(w)]]);tilt=lambda b:((b[0]-[0,0,.1])@M+[0,0,.1],b[1]);slope=[dict(name='sticker',normal=[0,-np.sin(w),np.cos(w)],points=ring)] # same height given for every point on a sloping top
    assert go(tilt(box),tilt(label(.0001)),flat=slope)==[],go(tilt(box),tilt(label(.0001)),flat=slope)
    cases={'button floating off the case':('Floating',(box,block((0,0,.106),(.02,.02,.006))),{}),'screw hanging beside the case':('Floating',(box,button,block((.08,0,.05),(.01,.01,.01))),{}),'free piece excused with no reason':('Floating',(box,block((0,0,.106),(.02,.02,.006))),dict(loose=[dict(at=[0,0,.106],within=.01,why='')])),
     'side left off the case':('Open',(block((0,0,.05),(.1,.1,.1),'Z'),),{}),'back never closed':('Open',(block((0,0,.05),(.1,.1,.1),'Y'),button),{}),'faces turned inside out':('Open',((box[0][:,::-1],box[1][:,::-1]),),{}),
     'two faces in one plane':('Two faces',(box,button,block((0,0,.05),(.06,.1,.06))),{}),'texture pulled one way':('stretched',(squash,),{}),'texture too coarse on one side':('coarser',(coarse,),{}),'texture too fine on one side':('finer',(fine,),{}),
     'no texture layout':('no texture layout',((box[0],box[1]*np.nan),),{}),'distant model shrunk':('LOD1',(box,button),dict(lod=((box[0]*.95,box[1]),))),'distant model shifted':('LOD1',(box,button),dict(lod=((box[0]+[.004,0,0],box[1]),))),'distant model lost a handle':('LOD1',(box,block((0,0,.11),(.04,.01,.02))),dict(lod=(box,))),
     'sticker on a raised block':('lie flat',(box,label(.001)),dict(flat=mark())),'raised sticker on a sloping top':('lie flat',(tilt(box),tilt(label(.001))),dict(flat=slope)),'sticker with no test points':('test points',(box,label(.0001)),dict(flat=[dict(name='sticker',normal=[0,0,1],points=ring[:3])])),'sticker missing from the case':('nothing under',(box,),dict(flat=[dict(name='sticker',normal=[0,0,1],points=[((1,0,i),(1,0,i)) for i in range(8)])]))}
    for k,(word,parts,spec) in cases.items():
        why=go(*parts,**spec);assert any(word in w for w in why),(k,why);print('Failed as it should:',k,'->',next(w for w in why if word in w))
    assert go(box,block((0,0,.106),(.02,.02,.006)),loose=[dict(at=[0,0,.106],within=.01,why='hangs on its cord')])==[];assert go(block((0,0,.05),(.1,.1,.1),'z'),hollow=[dict(at=p,within=.02,why='open moulding underneath') for p in([0,0,.1],[.033,.033,.023],[.033,-.033,.023],[-.033,.033,.023],[-.033,-.033,.023])])==[]
    # Moving parts: a wheel standing in a slot cut through a lid, on an axle
    lid=lambda g:[block((sx*(.03+g/2),0,.05),(.04-g,.1,.01)) for sx in(-1,1)] # two halves with a slot between them
    wheel=block((0,0,.05),(.02,.04,.04));axle=block((0,0,.05),(.0215,.004,.004));row=lambda **k:[dict(dict(name='wheel: scroll wheel',at=[0,0,.07]),**k)]
    def turn(g,rows,*more):return ft.moves(np.concatenate([p[0] for p in [*lid(g),wheel,*more]]),rows)
    assert turn(.0005,row())==[],turn(.0005,row())
    assert turn(.0005,row(rests=[dict(at=[0,0,.05],within=.012,why='turns on its axle')]),axle)==[]
    rub={'wheel cutting into the lid':('cuts into',(-.002,row())),'wheel rubbing the lid':('clears',(.00005,row())),'gap smaller than asked for':('clears',(.0005,row(gap=.9))),'wheel on an axle nobody listed':('cuts into',(.0005,row(),axle)),
     'axle excused with no reason':('no reason',(.0005,row(rests=[dict(at=[0,0,.05],within=.012,why='')]),axle)),'wheel listed at the wrong place':('no part',(.0005,row(at=[0,0,.2])))}
    for k,(word,a) in rub.items():
        why=turn(*a);assert any(word in w for w in why),(k,why);print('Failed as it should:',k,'->',next(w for w in why if word in w))
    T=np.concatenate([box[0],wheel[0]]);T[-1,0]=box[0][0,0];why=ft.moves(T,[dict(name='wheel',at=[0,0,.099])]);assert any('one piece' in w for w in why),why
    # Cushions: a seat 450 mm wide, seen from above
    def seat(f,n=60):
        g=np.linspace(-.225,.225,n+1);X,Y=np.meshgrid(g,g);Z=.05+f(X/.225,Y/.225);P=np.stack([X,Y,Z],-1);a,b,c,d=P[:-1,:-1],P[:-1,1:],P[1:,1:],P[1:,:-1];return np.concatenate([np.stack([a,b,c],-2).reshape(-1,3,3),np.stack([a,c,d],-2).reshape(-1,3,3)])
    crown=lambda x,y:.022*(1-x*x)*(1-y*y);used=lambda x,y:crown(x,y)-.008*np.exp(-((x/.45)**2+((y+.1)/.4)**2))+.0009*np.sin(9*x+3*y)*np.exp(-((y-.5)/.25)**2)+.0007*np.sin(14*x*y)
    pad=lambda f:ft.padding(seat(f),[dict(name='seat cushion',at=[0,0,.05+float(f(0.,0.))],normal=[0,0,1])])
    assert pad(used)==[],pad(used)
    soft={'flat cushion':('is flat',lambda x,y:0*x),'nearly flat cushion':('is flat',lambda x,y:.15*crown(x,y)),'smooth balloon':('smooth dome',crown),'flat top with a rolled edge':('dead flat',lambda x,y:np.minimum(crown(x,y),.012)+.0*x)}
    for k,(word,f) in soft.items():
        why=pad(f);assert any(word in w for w in why),(k,why);print('Failed as it should:',k,'->',next(w for w in why if word in w))
    # Lights
    solid_uv(t/'dark.glb',box);assert 'does not glow' in ft.lights(t/'dark.glb',[dict(name='lamp',at=[0,0,.1])])[0];print('Failed as it should: lamp with no light in it')
    raw=(t/'dark.glb').read_bytes();n=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+n]);j['materials'][0]['emissiveFactor']=[1,.3,.1];q_=j['materials'][0].setdefault('pbrMetallicRoughness',{});q_.pop('baseColorTexture',None);q_['baseColorFactor']=[.1,.03,.01,1];j=json.dumps(j).encode();j+=b' '*(-len(j)%4);(t/'lit.glb').write_bytes(struct.pack('<4s4I',b'glTF',2,20+len(j)+len(raw)-20-n,len(j),0x4e4f534a)+j+raw[20+n:]);assert ft.lights(t/'lit.glb',[dict(name='lamp',at=[0,0,.1])])==[]
    # Plugs: a power inlet in a panel facing back, and a plug that fits it
    import socket_check as sk
    C=np.array(sk.standards()['iec-c14']['outline'],float);m=.00146
    def rings(H,y0,y1,wide=None):
        F=[];n=len(H);p=lambda q,y:(-q[0]*m,y*m,q[1]*m);ang=np.arctan2(H[:,1],H[:,0]);W=np.c_[np.cos(ang),np.sin(ang)]*30
        for i in range(n):
            j=(i+1)%n;F+=[[p(H[i],y0),p(H[j],y0),p(H[j],y1)],[p(H[i],y0),p(H[j],y1),p(H[i],y1)],[p((0,0),y0),p(H[j],y0),p(H[i],y0)]]
            if wide:F+=[[p(H[i],y1),p(H[j],y1),p(W[j],y1)],[p(H[i],y1),p(W[j],y1),p(W[i],y1)]]
        return np.array(F)
    solid(t/'port.glb',rings(C,-14,0,True));yaw=30;at=[1,2,0]
    def seat(scale=.93,deep=11,tilt=0,shift=0,flip=1,standard='iec-c14',**k):
        F=rings(C*scale*[1,flip],-deep,25);a=np.radians(tilt);F=F@np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]]).T+[shift*m,0,0]
        solid(t/'plug.glb',ft.pose(F,dict(p=at,yaw=yaw)));return ft.seated(dict(name='plug',plug='plug.glb',socket='port.glb',socket_pose=dict(p=at,yaw=yaw),centre=[0,0,0],normal=[0,1,0],up=[0,0,1],scale=m,standard=standard,**k),t)
    assert seat()=='',seat()
    plugs={'plug stops short of the port':('goes only',dict(deep=2)),'plug never reaches the port':('no plug',dict(deep=-24)),'plug too big for its port':('wall',dict(scale=1.35)),'plug upside down':('wall',dict(flip=-1,scale=.97)),'plug beside its port':('off centre',dict(shift=4)),
     'plug aimed wrong':('degrees',dict(tilt=6,scale=.8)),'plug through the back of the port':('through the back',dict(deep=18)),'port of unknown kind':('no real outline',dict(standard='made-up')),'plug without its screws':('no screw',dict(screws=[[-20,0],[20,0]]))}
    for k,(word,a) in plugs.items():
        why=seat(**a);assert word in why,(k,why);print('Failed as it should:',k,'->',why)
    print('Fit:',len(cases)+len(plugs)+len(rub)+len(soft)+2,'wrong examples rejected, 9 correct ones accepted')
def glb(path,relief,rough,tone):
    """One-material GLB whose maps have the requested spread. Zero everywhere is a flat color."""
    g=np.random.default_rng(1);N=256;f=cv.resize(g.standard_normal((40,40)),(N,N),interpolation=cv.INTER_CUBIC);f/=f.std()
    n=g.standard_normal((N,N,2))*np.tan(np.radians(relief))/2.45;n=np.dstack([n,np.ones((N,N))]);n/=np.linalg.norm(n,axis=2,keepdims=True)
    maps=[np.repeat((150+f*tone*2.55)[...,None],3,2),np.dstack([f*0,140+f*rough*255,f*0+255]),(n*127.5+127.5)[...,::-1]]
    T,U=block((0,0,.05),(.1,.1,.1));P=T.reshape(-1,3).astype('f4');P=np.stack([P[:,0],P[:,2],-P[:,1]],1);blob=P.tobytes()+U.astype('f4').tobytes();views=[dict(buffer=0,byteLength=P.nbytes),dict(buffer=0,byteOffset=P.nbytes,byteLength=len(blob)-P.nbytes)]
    for m in maps:
        p=cv.imencode('.png',np.clip(m,0,255).astype('u1'))[1].tobytes();views.append(dict(buffer=0,byteOffset=len(blob),byteLength=len(p)));blob+=p+b'\0'*(-len(p)%4)
    doc=dict(asset=dict(version='2.0'),buffers=[dict(byteLength=len(blob))],bufferViews=views,accessors=[dict(bufferView=0,componentType=5126,count=len(P),type='VEC3'),dict(bufferView=1,componentType=5126,count=len(P),type='VEC2')],meshes=[dict(primitives=[dict(attributes=dict(POSITION=0,TEXCOORD_0=1),material=0)])],nodes=[dict(mesh=0)],scenes=[dict(nodes=[0])],scene=0,
     images=[dict(bufferView=i+2) for i in range(3)],textures=[dict(source=i) for i in range(3)],
     materials=[dict(name='Shell_LOD0',normalTexture=dict(index=2),pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicRoughnessTexture=dict(index=1)))])
    j=json.dumps(doc).encode();j+=b' '*(-len(j)%4)
    path.write_bytes(struct.pack('<4s4I',b'glTF',2,28+len(j)+len(blob),len(j),0x4e4f534a)+j+struct.pack('<II',len(blob),0x004e4942)+blob)
def solid(path,faces):
    """Bare geometry, given in metres with Z up."""
    P=np.array([p for f in faces for p in f],'f4');P=np.stack([P[:,0],P[:,2],-P[:,1]],1);b=P.tobytes()
    j=json.dumps(dict(asset=dict(version='2.0'),buffers=[dict(byteLength=len(b))],bufferViews=[dict(buffer=0,byteLength=len(b))],accessors=[dict(bufferView=0,componentType=5126,count=len(P),type='VEC3')],
     meshes=[dict(primitives=[dict(attributes=dict(POSITION=0))])],nodes=[dict(mesh=0)],scenes=[dict(nodes=[0])],scene=0)).encode();j+=b' '*(-len(j)%4)
    path.write_bytes(struct.pack('<4s4I',b'glTF',2,28+len(j)+len(b),len(j),0x4e4f534a)+j+struct.pack('<II',len(b),0x004e4942)+b)
def socket_tests(t):
    # A 60 mm plate facing -Y with a cavity in it, at 1.46 times real size
    import socket_check as sk
    C=np.array(sk.standards()['iec-c14']['outline'],float);m=.00146
    def model(hole,deep=14,pins=((-7,2),(7,2),(0,-2)),tall=9,turn=1):
        F=[];H=np.asarray(hole,float)*[1,turn];n=len(H);ang=np.arctan2(H[:,1],H[:,0]);R=np.c_[np.cos(ang),np.sin(ang)]*30
        P=lambda q,y:(q[0]*m,y*m,q[1]*m)
        for i in range(n):
            j=(i+1)%n
            for a,b,c,d in ((P(R[i],0),P(R[j],0),P(H[j],0),P(H[i],0)),(P(H[i],0),P(H[j],0),P(H[j],deep),P(H[i],deep)),(P((0,0),deep),P(H[i],deep),P(H[j],deep),P((0,0),deep))):F+=[[a,b,c],[a,c,d]]
        for x,z in pins:
            q=[P((x+i,z+k),deep-tall) for i,k in ((-1,-2),(1,-2),(1,2),(-1,2))];F+=[[q[0],q[1],q[2]],[q[0],q[2],q[3]]]
        solid(t/'k.glb',F)
    (t/'k.json').write_text(json.dumps(dict(sockets=[dict(name='inlet',standard='iec-c14',centre=[0,0,0],normal=[0,-1,0],up=[0,0,1],scale=m)])))
    part=dict(id='p',checks=['port'],socket=dict(measured='k.json'));go=lambda:r.socket_failures(part,dict(exports=['k.glb']),t)
    model(C);assert go()==[],go()
    sq=[(12.2,8.2),(-12.2,8.2),(-12.2,-8.2),(12.2,-8.2)]
    cases={'square hole for a power socket':lambda:model(sq),'socket upside down':lambda:model(C,turn=-1),'socket too small':lambda:model(C*.9),'socket too big':lambda:model(C*1.12),
     'painted-on shallow socket':lambda:model(C,deep=1,tall=.5),'socket with no pins':lambda:model(C,pins=()),'pins in the wrong place':lambda:model(C,pins=((-7,-2),(7,-2),(0,2))),'pins sticking out':lambda:model(C,tall=16),'pins flush with the rim':lambda:model(C,tall=14),'port that barely goes in':lambda:model(C,deep=7,tall=5.5)}
    for k,f in cases.items():
        f();why=go();assert why,k;print('Failed as it should:',k,'->',why[0])
    assert r.socket_failures(dict(id='p',checks=['port']),{},t);assert not r.socket_failures(dict(id='p',checks=['port'],socket=dict(none='slide switch')),{},t)
    # Holes for the plug's pins must be drilled, not marked on the face
    import itertools;V=np.array(sk.standards()['de15-holes']['bores']);S=np.array(sk.standards()['de15-holes']['outline'],float)
    def dshell(deep,tall=5.5):
        F=[];q=lambda x,z,y:(x*m,-y*m,z*m)
        def tile(x0,x1,z0,z1,y):a,b,c,d=q(x0,z0,y),q(x1,z0,y),q(x1,z1,y),q(x0,z1,y);F.extend([[a,b,c],[a,c,d]])
        tile(-20,20,-20,20,0);k=.25
        import cv2 as cv
        for x,z in itertools.product(np.arange(-9,9,k),np.arange(-5,5,k)):
            if cv.pointPolygonTest(S.astype('f'),(float(x+k/2),float(z+k/2)),False)<0:continue
            hole=(np.hypot(*(V-[x+k/2,z+k/2]).T)<.6).any();tile(x,x+k,z,z+k,tall-(deep if hole else 0))
        solid(t/'k.glb',F)
    (t/'k.json').write_text(json.dumps(dict(sockets=[dict(name='vga',standard='de15-holes',centre=[0,0,0],normal=[0,-1,0],up=[0,0,1],scale=m)])))
    dshell(5);assert go()==[],go()
    for k,a in {'contact holes only marked on':(.4,),'contact holes too shallow':(2,),'shell that barely stands out':(5,2)}.items():
        dshell(*a);why=go();assert why,k;print('Failed as it should:',k,'->',why[0])
    print('Sockets:',len(cases)+4,'wrong examples rejected, correct one accepted')
def raised_tests(t):
    # A 10 mm button facing -Y with a 4 mm square symbol whose face is .3 mm proud, optionally tilted like a sloped case front
    def quad(h,y,slope=0):
        q=[(-h,y+slope*h,-h),(h,y+slope*h,-h),(h,y-slope*h,h),(-h,y-slope*h,h)];return [[q[0],q[1],q[2]],[q[0],q[2],q[3]]]
    e=np.linspace(-.0018,.0018,7);ring=[((x,-.001,s*.0018),(x,-.001,s*.0023)) for x in e for s in (-1,1)]+[((s*.0018,-.001,z),(s*.0023,-.001,z)) for z in e for s in (-1,1)]
    seat=lambda pts:(t/'seat.json').write_text(json.dumps(dict(marks=[dict(name='plus',normal=[0,-1,0],points=pts)])))
    part=dict(id='p',checks=['print'],seat=dict(raised='seat.json'));go=lambda:r.seat_failures(part,dict(exports=['s.glb']),t)
    seat(ring);solid(t/'s.glb',quad(.005,0)+quad(.002,-.0003));assert go()==[],go()
    cases={'symbol tilted into its button':(quad(.005,0)+quad(.002,-.0003,.2),ring),'symbol buried in its button':(quad(.005,-.001)+quad(.002,-.0003),ring),
     'symbol flush with its button':(quad(.005,0)+quad(.002,-.00002),ring),'symbol missing from the model':(quad(.005,0),ring),'too few test points':(quad(.005,0)+quad(.002,-.0003),ring[:4]),
     'test points beside the model':(quad(.005,0)+quad(.002,-.0003),[((1,0,i),(1,0,i)) for i in range(9)])}
    for k,(g,pts) in cases.items():
        solid(t/'s.glb',g);seat(pts);why=go();assert why,k;print('Failed as it should:',k,'->',why[0])
    (t/'seat.json').unlink();assert go();assert r.seat_failures(dict(id='p',checks=['print']),{},t)
    print('Raised marks:',len(cases)+2,'wrong examples rejected, correct one accepted')
with tempfile.TemporaryDirectory() as t:
    t=Path(t);fit_tests(t);raised_tests(t);socket_tests(t);(t/'fit.json').write_text('{}');glb(t/'m.glb',14,.08,4)
    def clean(amount,uneven):
        # The unworn surface: undo a yellowing of the given strength, stronger in one corner when uneven
        doc,blob=sc.read_glb(t/'m.glb');v=doc['bufferViews'][2];im=cv.imdecode(np.frombuffer(blob[v['byteOffset']:v['byteOffset']+v['byteLength']],np.uint8),1).astype('f')
        k=np.linspace(1-uneven,1,im.shape[0])[:,None,None];cv.imwrite(str(t/'clean.png'),np.clip(im+k*amount*np.array([1.6,.8,.4]),0,255))
    clean(24,.7)
    for i,n in enumerate(['a','b','o','v']):Image.new('RGB',(9,9),(i*40,9,9)).save(t/(n+'.png'))
    part=dict(id='p',group='g',label='Port',question='Q?',checks=['print'],views=['a','v'],artwork=dict(usb='usb'),seat=dict(flat='printed into the color map'),counterpart=dict(variant='IEC 60320 C14 inlet',source='https://example.org',photos=['a'],features=dict(ears='modeled',blades='modeled',chamfer='modeled')))
    scan=r.shelf().load(r.shelf().TEXTURES)[0]['id']
    base=dict(asset='T',**{'class':'simple'},limits=[dict(feature='knob',original='six flat sides',real='round fluted knob in photo a',photos=['a'],build='round with 24 flutes at the same size')],earlier=dict(none='no earlier remake exists'),shared=dict(single='stands in the control room only'),prints=dict(none='nothing on it is read'),fit='fit.json',period=dict(introduced=1998,source='maker manual 1998'),materials=dict(Shell=dict(finish='textured',scan=[scan],parts=['p'],wear=dict(clean='clean.png',marks=[dict(what='yellowing',where='top'),dict(what='grime',where='seams'),dict(what='scuffs',where='base')]))),fasteners=[],coverage={**{k:{'absent':'not on this prop'} for k in r.COVERAGE},'back':['p'],'underside':['p']},exports=['m.glb'],sources=[['s','u']],parts=[part],images=dict(a=dict(file='a.png',role='photo',angle='front',label='a',source='s'),b=dict(file='b.png',role='photo',angle='rear',label='b',source='s'),o=dict(file='o.png',role='original',label='o'),v=dict(file='v.png',role='render',label='v')))
    def run(edit=None,spec=None):
        d=copy.deepcopy(base)
        if edit:edit(d['parts'][0])
        if spec:spec(d)
        (t/'review.json').write_text(json.dumps(d));p=r.compile_review(t/'review.json')['parts'][0]
        ans={'p':dict(revision=p['revision'],checks={k:'yes' for k in p['questions']},note='seen')}
        return r.verdict(p,ans),p['fails']
    assert run()==('reviewed',[]),run()
    assert run(lambda p:p.update(artwork=dict(logo=dict(design='user: our own logo on all products'),mark='a')))==('reviewed',[])
    assert run(lambda p:p.update(artwork=dict(LOCKMASTER=dict(brand='Lockmaster',**{'as':'text'}))))==('reviewed',[])
    assert run(lambda p:p.update(artwork=dict(LOCKMASTER=dict(brand='Lockmaster',cm=1))))==('reviewed',[])
    for w,a in {'unknown brand':{'ACME':dict(brand='Acme',cm=1)},'logo blown up':{'LOCKMASTER':dict(brand='Lockmaster',cm=5)},'logo without a width':{'LOCKMASTER':dict(brand='Lockmaster')},'banned brand':{'BADNAME':dict(design='user')}}.items():
        v,why=run(lambda p:p.update(artwork=a));assert v=='failed' and why,(w,v);print('Failed as it should:',w,'->',why[0])
    for k,v in {'no year':{},'too new':dict(introduced=2012,source='maker page of 2012'),'sold in 2008':dict(introduced='2008',source='maker page of 2008'),'before a later year':dict(introduced='before 2010',source='catalog of 2010'),'year without source':dict(introduced=1999),'timeless without reason':dict(introduced='generic')}.items():
        got=run(spec=lambda d:d.update(period=v));assert got[0]=='failed' and any('Period' in w for w in got[1]),(k,got);print('Failed as it should:',k,'->',got[1][0])
    for v in (dict(introduced='before 2008',source='FCC filing 2007'),dict(introduced=2007,source='maker manual 2007'),dict(introduced='generic',note='hex bolts have kept this form since the 1950s')):assert run(spec=lambda d:d.update(period=v))==('reviewed',[]),v
    assert run(lambda p:p['counterpart'].update(period=dict(introduced=2015,source='maker page of 2015')))[0]=='failed'
    bad={'no counterpart':lambda p:p.pop('counterpart'),'vague variant':lambda p:p['counterpart'].update(variant='generic port'),
     'no source':lambda p:p['counterpart'].update(source=''),'render used as photo':lambda p:p['counterpart'].update(photos=['v']),
     'too few details':lambda p:p['counterpart'].update(features={'ears':'modeled'}),
     'missing detail':lambda p:p['counterpart']['features'].update(blades='missing'),'simplified detail':lambda p:p['counterpart']['features'].update(blades='simplified'),
     'adapted without reason':lambda p:p['counterpart']['features'].update(blades={'adapted':''})}
    for k,f in bad.items():
        v,why=run(f);assert v=='failed' and why,(k,v);print('Failed as it should:',k,'->',why[0])
    assert run(lambda p:p['counterpart']['features'].update(logo={'adapted':'fictional brand'}))[0]=='reviewed'
    screw=dict(type='screw',head='hex washer',drive='Phillips',finish='zinc')
    def fit(**k):
        def go(d):d['fasteners']=['p'];d['parts'][0].update(checks=['fastener'],fastener={**screw,**k})
        return go
    assert run(spec=fit())==('reviewed',[])
    rivet=run(spec=fit(type='push rivet',drive='none',head='dome'));assert rivet[0]=='reviewed'
    worse={'blank screw head':fit(drive='none'),'no head type':fit(head=''),'no finish':fit(finish=''),'unknown fastener':fit(type='thing'),
     'fasteners never listed':lambda d:d.pop('fasteners'),'listed rivet with no part':lambda d:d.update(fasteners=['rivets'])}
    for k in r.COVERAGE:worse['no coverage of '+k]=lambda d,k=k:d['coverage'].pop(k)
    worse['underside skipped']=lambda d:d['coverage'].update(underside={'absent':'nobody looks'})
    worse['absent without reason']=lambda d:d['coverage'].update(welds={'absent':''})
    worse['coverage of a missing part']=lambda d:d['coverage'].update(welds=['ghost'])
    worse['material never described']=lambda d:d.update(materials={})
    worse['material without a scan']=lambda d:d['materials']['Shell'].pop('scan')
    worse['scan not in the library']=lambda d:d['materials']['Shell'].update(scan=['MadeUp001'])
    worse['fit never measured']=lambda d:d.pop('fit')
    worse['control never measured for room to move']=lambda d:d['parts'][0]['checks'].append('control')
    worse['cushion never measured']=lambda d:d['parts'][0].update(label='Seat cushion')
    worse['fit list missing']=lambda d:d.update(fit='gone.json')
    W=lambda **k:lambda d:d['materials']['Shell']['wear'].update(k)
    worse.update({'no class':lambda d:d.pop('class'),'old limits never listed':lambda d:d.pop('limits'),'limit kept as in the original':lambda d:d['limits'][0].update(build='exactly as in the original'),
     'limit without a photo':lambda d:d['limits'][0].update(photos=[]),'earlier version never compared':lambda d:d.pop('earlier'),'earlier point lost':lambda d:d.update(earlier=[dict(better='richer worktop with depth',kept='')]),
     'shared never answered':lambda d:d.pop('shared'),'print never measured':lambda d:d.pop('prints'),'huge budget without reason':lambda d:d.update({'class':'complex'})})
    worse['drawn symbol']=lambda d:d['parts'][0].update(artwork=dict(power='my own drawing'))
    worse['symbol copied from a render']=lambda d:d['parts'][0].update(artwork=dict(power='v'))
    worse['print with no source']=lambda d:d['parts'][0].pop('artwork')
    worse['marks with no seating recorded']=lambda d:d['parts'][0].pop('seat')
    worse['no wear recorded']=lambda d:d['materials']['Shell'].pop('wear')
    worse['only two kinds of wear']=lambda d:d['materials']['Shell']['wear']['marks'].pop()
    worse['wear with no place']=lambda d:d['materials']['Shell']['wear']['marks'][0].update(where='')
    worse['no clean version']=W(clean='gone.png')
    worse['new without the user asking']=lambda d:(d['materials']['Shell'].pop('wear'),d['materials']['Shell'].update(new=''))
    worse['plain without reason']=lambda d:d['materials'].update(Shell=dict(plain='',parts=['p']))
    for k,f in worse.items():
        v,why=run(spec=f);assert v=='failed' and why,(k,v);print('Failed as it should:',k,'->',why[0])
    bad.update(worse)
    assert run(spec=lambda d:d['materials'].update(Shell=dict(plain='unlit void behind the fan',parts=['p'])))[0]=='reviewed'
    for k,v in {'one flat color':(0,0,0),'the rejected tower plastic':(3.5,.055,4),'good relief but even shine':(14,.01,4),'good shine but no relief':(1,.08,4)}.items():
        glb(t/'m.glb',*v);got,why=run();assert got=='failed' and 'flat color' in why[0],(k,got,why);print('Failed as it should:',k,'->',why[0]);bad[k]=1
    glb(t/'m.glb',14,.08,4)
    import facet_check as fc
    keep=(t/'m.glb').read_bytes();fc.glb(t/'knob.glb',*fc.drum(6,.0155,.009));got,why=run(spec=lambda d:d.update(exports=['knob.glb']));assert got=='failed' and any('flat strips' in w for w in why),why;print('Failed as it should: six-sided knob ->',next(w for w in why if 'flat strips' in w));bad['knob']=1;(t/'m.glb').write_bytes(keep)
    for k,v in {'looks brand new':(1,.7),'one even tint':(24,0)}.items():
        clean(*v);got,why=run();assert got=='failed' and ('brand new' in why[0] or 'even tint' in why[0]),(k,got,why);print('Failed as it should:',k,'->',why[0]);bad[k]=1
    assert run(spec=lambda d:d['materials']['Shell'].update(new='user: make this one factory new'))[0]=='reviewed'
    clean(24,.7)
    lib=r.shelf();assert any(x['id']=='vga0' for x in lib.find_photos('vga socket')) and not lib.find_textures('slot cover bracket')
    tip=lambda d:(d['parts'][0].update(label='VGA socket'),d['parts'][0]['counterpart'].update(variant='DE-15 VGA socket',photos=[]))
    d=copy.deepcopy(base);tip(d);(t/'review.json').write_text(json.dumps(d));tips=r.compile_review(t/'review.json')['parts'][0]['tips']
    assert any('vga0' in x for x in tips),tips;print('Suggested from the library:',tips[0])
    d=copy.deepcopy(base);d['images']['a']=dict(library='vga0');(t/'review.json').write_text(json.dumps(d));assert not r.compile_review(t/'review.json')['parts'][0]['fails']
print('counterpart rule: 1 good part passes,',len(bad),'bad parts fail, even with every answer set to yes')
