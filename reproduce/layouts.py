from verify import *
data=root/'data'
def byte_counts(M):
    masks=[sum(255<<(8*j) for j in range(8) if i>>j&1) for i in range(256)]
    # Rotate all bytes within each word to normalize the input support.
    counts=[0]*65536
    def shift(i):
        return ((i<<1)&238)|((i>>3)&17)
    done=set()
    for a in range(256):
        if a in done:continue
        cols=[v for j,v in enumerate(M) if a>>(j//8)&1]
        for b,mask in enumerate(masks):
            number=1<<(len(cols)-rank([v&~mask for v in cols]))
            u,v=a,b
            for _ in range(4):
                counts[u*256+v]=number;done.add(u);u,v=shift(u),shift(v)
    for j in range(16):
        step=1<<j
        for a in range(0,65536,2*step):
            for k in range(a,a+step):counts[k+step]-=counts[k]
    assert min(counts)>=0 and sum(counts)==1<<64
    return counts
def paths(c):
    pred=[[] for _ in range(256)]
    for k,v in enumerate(c):
        if v and k:pred[k%256].append(k//256)
    dp=[a.bit_count() for a in range(256)];seen={};seq=[]
    for r in range(1,257):
        mn=min(dp[1:]);key=tuple(x-mn for x in dp[1:])
        if key in seen:
            old,score=seen[key]
            return dict(start=old,period=r-old,gain=mn-score,terms=seq,edges=sum(map(len,pred)))
        seen[key]=r,mn;seq.append(mn)
        dp=[0]+[b.bit_count()+min(dp[a] for a in pred[b]) for b in range(1,256)]
    raise ArithmeticError
out={}
for p in json.loads((data/'parameters.json').read_text()):
    if p['n']*p['m']!=64:continue
    name=p['profile'];out[name]=[]
    for j in range(8):
        def perm(v,r):
            z=v>>32
            return (v&0xffffffff)|((((z<<r)|(z>>(32-r)))&0xffffffff)<<32)
        M=[perm(transform(perm(1<<i,j),p),32-j) for i in range(64)]
        c=byte_counts(M)
        if not j:assert c==json.loads((data/(name+'D_counts.json')).read_text())
        row=paths(c)
        def val(r):
            if r<=len(row['terms']):return row['terms'][r-1]
            q,t=divmod(r-row['start'],row['period'])
            return row['terms'][row['start']-1+t]+q*row['gain']
        row['cost']=[val(r) for r in range(1,33)]
        out[name].append(row)
        print(name,j,row['cost'][1],row['cost'][15],row['start'],row['period'],row['gain'],flush=True)
(data/'layouts.json').write_text(json.dumps(out,indent=1))
