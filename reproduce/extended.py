from verify import *
import verify
from random import Random
def matrix(p,rev=False):return [transform(1<<i,p,rev) for i in range(64)]
def midpoint(p):
    # Split a phase list, preserving the parity of the starting index.
    mid=len(p['R'])//2
    def step(x,k):
        a,b=x&0xffffffff,x>>32;r=p['R'][k];z=a if k%2 else b
        return x^((((z<<r)|(z>>(32-r)))&0xffffffff)<<(32*(k%2)))
    best=(130,0)
    for x in [1,1<<32]:
        u=v=x
        for k in reversed(range(mid)):u=step(u,k)
        for k in range(mid,len(p['R'])):v=step(v,k)
        assert transform(u,p)==v
        best=min(best,(u.bit_count()+v.bit_count(),u))
    return best
with native_dir() as tmp:
    so=Path(tmp)/'search.dll';subprocess.run(['gcc','-O3','-march=native','-shared','-fPIC',str(root/'reproduce/search.c'),'-o',str(so)],check=True);verify.lib=C.CDLL(str(so))
    rng=Random(4317);out=[]
    for S in [10,12,14,16]:
        pool=set()
        while len(pool)<128:pool.add(tuple(rng.randrange(32) for _ in range(S)))
        best=None
        for R in sorted(pool):
            p=dict(n=32,m=2,R=list(R),D=[1]*S)
            A=matrix(p);I=matrix(p,True)
            score=min(midpoint(p)[0],search(A,2,32)[0],search(I,2,32)[0])
            if best is None or score>best[0]:best=(score,p)
        score,p=best;A=matrix(p);I=matrix(p,True)
        b,x=search(A,7,32);v,y=search(I,7,32)
        if v<b:b,x=v,apply(I,y)
        v,y=midpoint(p)
        if v<b:b,x=v,y
        out.append(dict(phases=S,R=p['R'],lo=min(b,16),hi=b,x=hex(x),y=hex(apply(A,x)),screen=score))
    (root/'data/extended.json').write_text(json.dumps(out,indent=1))
