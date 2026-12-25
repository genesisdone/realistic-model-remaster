# castpiece.py : puts a casting made with kit/cast.py into a model. In shape.py: exec(compile((K/'castpiece.py').read_text(encoding='utf8'),'castpiece.py','exec'))
def castpart(name,kind,file,mat=None,dens=1.,upto=3,move=None,mirror=False,kinds=None,place=None):
 """A casting made by castlib (cast/<file>.npz): one solid body with fillets, its four levels and its flat patches. kinds(n, c) may give a patch another finish by the direction it faces and its middle."""
 z=np.load(D/'cast'/(file+'.npz'));V_,F_,C_=(z[k+str(lod)] for k in'VFC');V_=V_.astype(float)
 with part(name,upto):
  for c in np.unique(C_):
   f_=F_[C_==c];v_,i_=np.unique(f_,return_inverse=True);i_=i_.reshape(-1,3);P=V_[v_];lo,hi=z['lo'][c],z['hi'][c];uv=np.clip(P@z['R'][c].T,lo,hi)-lo;k_=kind if kinds is None else kinds(np.cross(*z['R'][c]),P.mean(0),hi-lo)
   if mirror:P=P*[-1,1,1]
   if move is not None:P=P+np.asarray(move,float)
   if place is not None:P=place(P)
   key=island(f'c{c}',*np.maximum(hi-lo,2.),k_,'u',dens*(1. if max(hi-lo)>40 else .8),mat or M0);add(P,[tuple(map(int,q)) for q in i_],uv,key)
