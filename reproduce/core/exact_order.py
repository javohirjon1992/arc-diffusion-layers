"""Exact orders of binary maps. No floating point or order cutoff."""
from math import lcm
from functools import reduce
from operator import xor

def unit(n):return [1<<i for i in range(n)]
def apply(A,v):
    s=0
    while v:
        bit=v&-v
        s ^= A[bit.bit_length()-1]
        v ^= bit
    return s
def product(A,B):return [apply(A,v) for v in B]
def power(A,k):
    if k<0: raise ValueError('negative exponent')
    out=unit(len(A))
    while k:
        if k&1:out=product(A,out)
        k>>=1
        if k:A=product(A,A)
    return out
def rank(A):
    piv={}
    for v in A:
        while v:
            i=v.bit_length()
            if i not in piv:piv[i]=v;break
            v ^= piv[i]
    return len(piv)
def inverse(A):
    n=len(A)
    B=[v | 1<<(n+i) for i,v in enumerate(A)]
    for i in range(n):
        b=1<<i
        j=next((j for j in range(i,n) if B[j]&b),None)
        if j is None:raise ValueError('singular matrix')
        B[i],B[j]=B[j],B[i]
        for k in range(n):
            if k!=i and B[k]&b:B[k]^=B[i]
    return [v>>n for v in B]

def minpoly(A):
    # First dependence of the flattened matrices I,A,...,A^n.
    n=len(A); B=unit(n); piv={}
    for i in range(n+1):
        c=1<<i; w=sum(v<<(n*j) for j,v in enumerate(B))
        while w:
            j=w.bit_length()
            if j not in piv:piv[j]=(w,c);break
            a,b=piv[j];w^=a;c^=b
        if not w:return c
        B=product(A,B)
    raise ArithmeticError('Cayley-Hamilton')
def times(a,b,f):
    out=0;n=f.bit_length()-1
    while b:
        if b&1:out^=a
        b>>=1;a<<=1
        if a>>n:a^=f
    return out
def exact(A):
    n=len(A)
    if n>64:raise ValueError('For larger maps use a verified multiple and certify().')
    f=minpoly(A)
    if not f&1:raise ValueError('singular matrix')
    # Every irreducible of degree d divides x^(2^d-1)+1. Repeated
    # factors are covered by rounding the polynomial degree up to a power of 2.
    m=f.bit_length()-1
    h=(1<<(m-1).bit_length())*lcm(*[(1<<i)-1 for i in range(1,m+1)])
    q=[2 if m>1 else 1]
    for _ in range(h.bit_length()):q.append(times(q[-1],q[-1],f))
    def identity(t):
        v=1
        while t:
            i=(t&-t).bit_length()-1
            v=times(v,q[i],f);t&=t-1
        return v==1
    for p in PRIMES:
        while h%p==0 and identity(h//p):h//=p
    certify(A,h)
    return h
def prime_divisors(h):
    if h<1:raise ValueError('positive candidate required')
    ps=[]
    for p in PRIMES:
        if h%p==0:
            ps.append(p)
            while h%p==0:h//=p
    if h!=1:raise ArithmeticError('unfactored candidate')
    return ps
def certify(A,h):
    I=unit(len(A))
    if power(A,h)!=I:raise ArithmeticError('not a multiple of the order')
    witnesses={}
    for p in prime_divisors(h):
        B=power(A,h//p)
        i=next((j for j,v in enumerate(B) if v!=I[j]),None)
        if i is None:raise ArithmeticError('not minimal')
        witnesses[str(p)]={'exponent':h//p,'basis_bit':i,'image':hex(B[i])}
    return witnesses
# Distinct prime divisors of 2 and 2^d-1 for 1 <= d <= 64.
PRIMES = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 71, 73, 79, 89, 97, 103, 109, 113, 127, 151, 157, 223, 233, 241, 251, 257, 331, 337, 397, 431, 601, 631, 641, 673, 683, 881, 1103, 1321, 1613, 1801, 2089, 2113, 2143, 2351, 2731, 3191, 4051, 4513, 5419, 6361, 8191, 9719, 11119, 13367, 23311, 32377, 43691, 61681, 65537, 69431, 87211, 92737, 121369, 122921, 131071, 174763, 178481, 179951, 201961, 262657, 524287, 599479, 649657, 1212847, 2099863, 2796203, 3033169, 6700417, 13264529, 15790321, 20394401, 164511353, 616318177, 715827883, 2147483647, 3203431780337, 4432676798593, 2305843009213693951]
