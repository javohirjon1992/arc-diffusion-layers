from verify import *
import random,verify
def reflection(x,n,m):
    return sum(((x>>(i*n+b))&1)<<(((1-i)%m)*n+n-1-b) for i in range(m) for b in range(n))
rng=random.Random(1618)
with native_dir() as td:
    so=Path(td)/'search.dll';subprocess.run(['gcc','-O3','-shared','-fPIC',str(root/'reproduce/search.c'),'-o',str(so)],check=True);verify.lib=C.CDLL(str(so))
    for n,m in [(1,2),(2,2),(3,4),(4,2)]:
        for _ in range(8):
            S=rng.choice((2,4,6,8));N=n*m
            p=dict(n=n,m=m,R=[rng.randrange(n) for _ in range(S)],D=[1+2*rng.randrange(m//2) for _ in range(S)])
            M,I=([transform(1<<i,p,rev) for i in range(N)] for rev in (False,True))
            MT=tr(M)
            for i in range(N):
                assert MT[i]==reflection(apply(I,reflection(1<<i,n,m)),n,m)
            brute=min(x.bit_count()+apply(M,x).bit_count() for x in range(1,1<<N))
            v=min(search(A,3,n)[0] for A in (M,I))
            assert min(v,8)<=brute<=v and brute<={2:3,4:5,6:8,8:13}[S]
            assert min(search(A,(brute+1)//2,n)[0] for A in (M,I))==brute
print('32 small instances passed exhaustive distance, reflection and Fibonacci tests.')
