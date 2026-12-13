"""Independent nibble and Ascon-aligned cell searches."""
from verify import *
def nibble(A):
    # One active cell can be moved to nibble 0 of either word by word rotation.
    lookup=[[apply(A,v<<(4*i)) for v in range(1,16)] for i in range(16)]
    mask=0x1111111111111111;best=17;witness=0
    for i in (0,8):
        rest=[j for j in range(16) if j!=i]
        for size in range(1,4):
            for tail in itertools.combinations(rest,size-1):
                ids=(i,)+tail
                for vals in itertools.product(range(15),repeat=size):
                    y=0
                    for j,v in zip(ids,vals):y^=lookup[j][v]
                    score=size+((y|y>>1|y>>2|y>>3)&mask).bit_count()
                    if score<best:
                        best=score;witness=sum((v+1)<<(4*j) for j,v in zip(ids,vals))
    return best,witness
def aligned(A):
    # Every single active column is equivalent to column 0 or 32.
    cells=[[((2*l+h)*32+b) for l in range(5)] for h in range(2) for b in range(32)]
    best=65;mask=(1<<64)-1
    items=[]
    for c in cells:
        block=[]
        for v in range(1,32):
            x=sum((v>>q&1)<<i for q,i in enumerate(c))
            block.append((x,apply(A,x)))
        items.append(block)
    def weight(y):
        return ((y|(y>>64)|(y>>128)|(y>>192)|(y>>256))&mask).bit_count()
    for j in (0,32):
        for x,y in items[j]:
            score=1+weight(y)
            if score<best:best,w=score,x
            for t,block in enumerate(items):
                if t==j:continue
                for z,v in block:
                    score=2+weight(y^v)
                    if score<best:best,w=score,x^z
    return best,w
if __name__=='__main__':
    res=[]
    for p in json.loads((root/'data/parameters.json').read_text()):
        N=p['n']*p['m']
        if N not in (64,320):continue
        A,B=([transform(1<<i,p,v) for i in range(N)] for v in (False,True))
        fn,k=(nibble,3) if N==64 else (aligned,2)
        for name,M,I in [('D',A,B),('L',tr(A),tr(B))]:
            b,x=fn(M);v,y=fn(I)
            if v<b:b,x=v,apply(I,y)
            res.append(dict(N=N,profile=p['profile'],direction=name,lo=min(b,2*k+2),hi=b,x=hex(x),y=hex(apply(M,x))))
        (root/'data/cells.json').write_text(json.dumps(res,indent=1))
