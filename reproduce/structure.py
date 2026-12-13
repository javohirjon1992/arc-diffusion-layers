from verify import *
from random import Random
def extra(p):
    n,m=p['n'],p['m'];N=n*m; anchors=[1,1<<n];x=anchors[:]
    for order in range(1,200001):
        x=[transform(v,p) for v in x]
        if x==anchors:break
    else:order=None
    A=[transform(1<<i,p) for i in range(N)]
    from core.exact_order import certify
    if order is None:raise ArithmeticError("Unresolved ARK period")
    certify(A,order)
    x=[1<<i for i in range(N)]
    for steps in range(1,N+1):
        y=[]
        for v in x:
            w=0
            while v:
                j=v&-v;w|=A[j.bit_length()-1];v^=j
            y.append(w)
        if all(w==(1<<N)-1 for w in y):break
        if y==x:steps=None;break
        x=y
    else:steps=None
    return dict(N=N,profile=p['profile'],order=order,reach=steps)
def avalanche(p):
    rng=Random(20261209);s=[12,5,6,11,9,0,10,13,3,14,15,8,4,7,1,2]
    lut=[sum(s[(v>>(4*j))&15]<<(j*4) for j in range(2)) for v in range(256)]
    def step(x):return transform(int.from_bytes(bytes(lut[i] for i in x.to_bytes(8,'little')),'little'),p)
    samples=256;store=[[ [0]*64 for i in range(64)] for r in range(4)]
    for _ in range(samples):
        x=rng.getrandbits(64);ys=[x^(1<<i) for i in range(64)]
        for r in range(4):
            x=step(x);ys=[step(y) for y in ys]
            for i,y in enumerate(ys):
                d=y^x
                while d:
                    bit=d&-d;store[r][i][bit.bit_length()-1]+=1;d^=bit
    out=[]
    for rows in store:
        ps=[c/samples for row in rows for c in row]
        out.append([sum(ps)/4096,(sum((q-.5)**2 for q in ps)/4096)**.5,min(ps),max(ps)])
    return out
if __name__=='__main__':
    rows=[]
    for p in json.loads((root/'data/parameters.json').read_text()):
        row=extra(p)
        if row['N']==64:row['avalanche']=avalanche(p)
        rows.append(row)
    (root/'data/structure.json').write_text(json.dumps(rows,indent=1))
