from verify import *
def div(a,b):
    q=0
    while a.bit_length()>=b.bit_length():
        j=a.bit_length()-b.bit_length();q^=1<<j;a^=b<<j
    return q,a
def prod(a,b):return apply([a<<i for i in range(b.bit_length())],b)
def gcd(a,b):
    while b:a,b=b,div(a,b)[1]
    return a
def krylov(p,v):
    basis={}
    for k in itertools.count():
        x=v;c=1<<k
        while x:
            j=x.bit_length()
            if j not in basis:break
            y,h=basis[j];x^=y;c^=h
        if not x:return c
        basis[x.bit_length()]=x,c;v=transform(v,p)
def polynomials(p):
    n,m=p['n'],p['m'];small=dict(p,n=1,R=[0]*len(p['R']))
    cols=[transform(1<<i,small) for i in range(m)]
    # Determinant by subset expansion in characteristic two at z=1.
    dp={0:1}
    for row in range(m):
        nxt={}
        for mask,v in dp.items():
            for j,col in enumerate(cols):
                if mask>>j&1:continue
                entry=(col>>row&1)^(2 if row==j else 0);s=mask|1<<j
                nxt[s]=nxt.get(s,0)^prod(v,entry)
        dp=nxt
    c=dp[(1<<m)-1];ch=sum((c>>i&1)<<(i*n) for i in range(m+1))
    a,b=[krylov(p,1<<j) for j in (0,n)]
    mi=prod(div(a,gcd(a,b))[0],b);assert div(ch,mi)[1]==0
    mid=len(p['R'])//2
    def phase(x,k):
        # Zero rotations cannot stand in for omitted phases: apply just phase k.
        mask=(1<<n)-1;out=x
        for i in range(k%2,m,2):
            z=x>>(((i+p['D'][k])%m)*n)&mask;r=p['R'][k]
            out^=(((z<<r)|(z>>(n-r)))&mask)<<(i*n)
        return out
    pairs=[]
    for j in (0,n):
        x=y=1<<j
        for k in reversed(range(mid)):x=phase(x,k)
        for k in range(mid,len(p['R'])):y=phase(y,k)
        assert transform(x,p)==y
        pairs.append((x.bit_count()+y.bit_count(),hex(x),hex(y)))
    return dict(N=n*m,profile=p['profile'],minimal=hex(mi),characteristic=hex(ch),midpoint=min(pairs))
if __name__=='__main__':
    (root/'data/algebra.json').write_text(json.dumps([polynomials(p) for p in json.loads((root/'data/parameters.json').read_text())],indent=1))
