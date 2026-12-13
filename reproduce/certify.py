"""Check compressed claims against the archived raw arrays without recompilation."""
from verify import *
import numpy as np, random
data=root/'data'
def read(key):return json.loads((data/(key+'.json')).read_text())
def revbyte(v):return int(f'{v:08b}'[::-1],2)
study=read('study');layouts=read('layouts')
for p,r,g in zip(read('parameters'),read('results'),read('algebra'),strict=True):
    n=p['n'];N=n*p['m'];A=[transform(1<<i,p) for i in range(N)]
    assert r['sha256']==hashlib.sha256(b''.join(x.to_bytes(N//8,'little') for x in A)).hexdigest()
    b,x,y=g['midpoint'];x=int(x,16);y=int(y,16)
    assert apply(A,x)==y and x.bit_count()+y.bit_count()==b
    for t,M in [('D',A),('L',tr(A))]:
        lo,hi,x,y,k=r[t];x=int(x,16);y=int(y,16)
        assert apply(M,x)==y and x.bit_count()+y.bit_count()==hi and lo==min(hi,2*k+2)
    if N!=64:continue
    name=p['profile'];u=study[name];counts=read(name+'D_counts');dual=read(name+'L_counts')
    assert len(counts)==len(dual)==65536
    for a in range(256):
        assert sum(counts[a::256])==sum(counts[a*256:a*256+256])==255**a.bit_count()
        for b in range(256):assert counts[256*a+b]==dual[256*revbyte(b)+revbyte(a)]
    for size,(weight,path) in enumerate(u['D']['paths'],2):
        assert size==len(path) and sum(x.bit_count() for x in path)==weight==layouts[name][0]['cost'][size-1]
        assert all(counts[256*a+b] for a,b in zip(path,path[1:]))
    assert len(u['variants'])==len(p['R'])*31 and all(v[2]==v[3] for v in u['variants'])
    # Recompute the first round exactly using the 16 local inputs.
    S=[12,5,6,11,9,0,10,13,3,14,15,8,4,7,1,2]
    exact=np.zeros((64,64),dtype=int)
    for i in range(64):
        for nibble in range(16):
            delta=S[nibble]^S[nibble^(1<<(i%4))]
            value=apply(A,delta<<(i//4*4))
            for j in range(64):exact[i,j]+=value>>j&1
    sampled=np.load(data/(name+'_avalanche.npy'))
    assert np.array_equal(exact==0,sampled[0]==0) and np.array_equal(exact==16,sampled[0]==4096)
    print(name,'exact first round',np.mean(exact/16),np.mean((exact/16-.5)**2)**.5)
print('All 21 matrix digests, midpoint pairs and 42 search witnesses passed.')
print('All byte graph row/column sums, reflected edges, minimizing paths and first-round endpoints passed.')
