# dry.py SHEETS… : run in a model folder; paints for real but every kind that raises is reported once and filled with grey
import sys,traceback,types,numpy as np
from pathlib import Path
src=Path('paint.py').read_text(encoding='utf8')
sys.path.insert(0,'.');sys.path.insert(0,str(Path(__file__).resolve().parent));G={'__name__':'dry','__file__':str(Path('paint.py').resolve())}
exec(compile(src,'paint.py','exec'),G)
seen=set()
def wrap(name,f):
    def g(p,w,*a,**k):
        try:
            q=f(p,w,*a,**k)
            bad=[n_ for n_,v in zip('crmhs',q) if not np.isfinite(v).all()]
            if bad and name not in seen:seen.add(name);print('NONFINITE',name,bad,{a_:bool(np.isfinite(getattr(p,a_)).all()) for a_ in('x','y','z','u','v','crest','crease','ao')},p.shape,flush=True)
            return q
        except Exception as e:
            if name not in seen:
                seen.add(name);tb=[t for t in traceback.extract_tb(e.__traceback__)][1:4];print('BAD',name,type(e).__name__,str(e)[:160],'|',' > '.join(f'{Path(t.filename).name}:{t.lineno}' for t in tb))
            z=np.zeros(p.shape,'f');z[...]=np.linspace(0,1,p.shape[1])*.01;return (np.full((*p.shape,3),.5,'f'),z+.5,z*0,z+.5,np.zeros((*p.shape,2),'f'))
    return g
own=dict(G)
for t in list(G):
    if isinstance(G[t],types.FunctionType):own[t]=wrap(t,G[t])
G['run'](own)
