"""Exact byte support spectra, powers, rotation replacements and avalanche samples."""
from verify import *
import verify, random, numpy as np
data=root/'data'
profiles=[p for p in json.loads((data/'parameters.json').read_text()) if p['n']*p['m']==64]
def support_matrix(M):
    counts=[]
    masks=[sum(255<<(8*j) for j in range(8) if i>>j&1) for i in range(256)]
    for a in range(256):
        cols=[v for j,v in enumerate(M) if a>>(j//8)&1]
        for mask in masks:
            counts.append(1<<(len(cols)-rank([v&~mask for v in cols])))
    for j in range(16):
        bit=1<<j
        for i in range(65536):
            if i&bit:counts[i]-=counts[i^bit]
    assert min(counts)>=0 and sum(counts)==1<<64
    for a in range(256):assert sum(counts[256*a:256*a+256])==255**a.bit_count()
    return counts
def graph(M,name):
    counts=support_matrix(M)
    (data/(name+'_counts.json')).write_text(json.dumps(counts))
    edges=[(i>>8,i&255) for i,v in enumerate(counts) if i and v]
    spectrum=[0]*17;pattern=[0]*17
    for a,b in edges:
        j=a.bit_count()+b.bit_count();spectrum[j]+=counts[a*256+b];pattern[j]+=1
    dp={a:(a.bit_count(),[a]) for a in range(1,256)}
    paths=[]
    for r in range(2,17):
        nxt={}
        for a,b in edges:
            score,path=dp[a]
            if b not in nxt or score+b.bit_count()<nxt[b][0]:nxt[b]=score+b.bit_count(),path+[b]
        dp=nxt;paths.append(min(dp.values()))
    return dict(edges=len(edges),pattern=pattern,spectrum=spectrum,paths=paths)
def powers(M):
    P=M;Q=M;out=[]
    for k in range(1,33):
        out.append([sum(v.bit_count() for v in A)/4096 for A in (P,Q)]+[min(v.bit_count() for v in P),max(v.bit_count() for v in P)])
        P=[apply(M,v) for v in P]
        QQ=[]
        for x in Q:
            z=0
            while x:
                bit=x&-x;z|=M[bit.bit_length()-1];x^=bit
            QQ.append(z)
        Q=QQ
    return out
def variants(p):
    records=[]
    for j,r in enumerate(p['R']):
        for v in range(32):
            if v==r:continue
            R=p['R'][:];R[j]=v;q=dict(p,R=R)
            M,I=([transform(1<<i,q,b) for i in range(64)] for b in (False,True))
            k={'F':2,'L':3,'S':6}[p['profile']]
            d=min(search(A,k,32)[0] for A in (M,I))
            records.append([j,v,min(2*k+2,d),min(d,{'F':5,'L':8,'S':13}[p['profile']]),sum(x.bit_count() for x in M)])
    return records
def avalanche(p):
    rng=random.Random(20261210);size=4096
    base=np.array([rng.getrandbits(64) for _ in range(size)],dtype=np.uint64)
    values=base[:,None]^np.array([0]+[1<<i for i in range(64)],dtype=np.uint64)
    s=np.array([12,5,6,11,9,0,10,13,3,14,15,8,4,7,1,2],dtype=np.uint64)
    results=[];all_counts=[]
    for r in range(6):
        y=np.zeros_like(values)
        for j in range(0,64,4):y|=s[(values>>j)&15]<<j
        a=y&0xffffffff;b=y>>32
        for j,k in enumerate(p['R']):
            source=a if j%2 else b
            rot=((source<<k)|(source>>(32-k)))&0xffffffff
            if j%2:b^=rot
            else:a^=rot
        values=a|(b<<32)
        diff=values[:,1:]^values[:,:1]
        bits=np.unpackbits(diff.astype('<u8').view(np.uint8),axis=1,bitorder='little').reshape(size,64,64)
        counts=bits.sum(axis=0);all_counts.append(counts)
        f=counts/size;batch=bits.reshape(16,256,64,64).mean(axis=(1,2,3))
        results.append([float(f.mean()),float(np.mean((f-.5)**2)**.5),float(f.min()),float(f.max()),int(((f==0)|(f==1)).sum()),float(batch.std(ddof=1))])
    np.save(data/(p['profile']+'_avalanche.npy'),np.array(all_counts,dtype=np.uint16))
    return results
with native_dir() as d:
    so=Path(d)/'c.dll';subprocess.run(['gcc','-O3','-march=native','-shared','-fPIC',str(root/'reproduce/search.c'),'-o',str(so)],check=True)
    verify.lib=C.CDLL(str(so));results={}
    for p in profiles:
        n=p['profile'];M=[transform(1<<j,p) for j in range(64)]
        g=graph(M,n+'D');h=graph(tr(M),n+'L')
        assert g['spectrum']==h['spectrum'] and [x[0] for x in g['paths']]==[x[0] for x in h['paths']]
        results[n]=dict(D=g,L=h,powers=powers(M),variants=variants(p),avalanche=avalanche(p))
        (data/'study.json').write_text(json.dumps(results,indent=1))
        print(n,g['edges'],[x[0] for x in g['paths']],flush=True)
