from verify import *
# 64-bit component comparisons. The caller supplies a full set of orbit anchors.
def distance(cols,inv,anchors,k):
    best=len(cols)*2
    for M in (cols,inv):
        for i in anchors:
            others=[j for j in range(len(cols)) if i!=j]
            for w in range(k):
                for tail in itertools.combinations(others,w):
                    y=M[i]
                    for j in tail:y^=M[j]
                    best=min(best,1+w+y.bit_count())
    return min(best,2*k+2),best
def inverse(A):
    N=len(A);rows=[v|(1<<(N+i)) for i,v in enumerate(tr(A))]
    for i in range(N):
        j=next(j for j in range(i,N) if rows[j]>>i&1)
        rows[i],rows[j]=rows[j],rows[i]
        for j in range(N):
            if j!=i and rows[j]>>i&1:rows[j]^=rows[i]
    return tr([v>>N for v in rows])
def mul(a,b):
    v=0
    while b:
        if b&1:v^=a
        a=((a<<1)^(0x11b if a&128 else 0))&255;b>>=1
    return v
res={}
for name,R in [('SHA512-Sigma0',[28,34,39]),('Ascon-Sigma0',[0,19,28])]:
    A=[]
    for b in range(64):A.append(sum(1<<((b-r)%64) for r in R))
    res[name]=distance(A,inverse(A),[0],1)
c=[2,2,3,4,5,3,5,7];A=[]
for j in range(64):
    i,b=divmod(j,8)
    A.append(sum(mul(1<<b,c[(i-row)%8])<<(8*row) for row in range(8)))
I=inverse(A)
res['Groestl-MixBytes']={name:distance(M,J,range(8),4) for name,M,J in [('D',A,I),('L',tr(A),tr(I))]}
(root/'data/comparator.json').write_text(json.dumps(res,indent=1))
