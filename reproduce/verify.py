"""Run from project root: python3 reproduce/verify.py (requires a C compiler)."""
import ctypes as C, hashlib,itertools,json,subprocess,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
import os,platform,psutil,contextlib
if os.name=="nt":
    import shutil
    gcc_dll_directory=os.add_dll_directory(str(Path(shutil.which("gcc")).resolve().parent)) if shutil.which("gcc") else None
def cpu_name():
    if os.name=='nt':
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'HARDWARE\DESCRIPTION\System\CentralProcessor\0') as key:
            return winreg.QueryValueEx(key,'ProcessorNameString')[0].strip()
    return next((x.split(':',1)[1].strip() for x in Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')),platform.processor())
def pin_cpu():
    proc=psutil.Process()
    i=min(proc.cpu_affinity())
    proc.cpu_affinity([i])
    assert proc.cpu_affinity()==[i]
    return i
@contextlib.contextmanager
def native_dir():
    # Windows holds loaded DLLs until process exit. Parent removes this tree.
    path=root/'_build'
    path.mkdir(exist_ok=True)
    yield tempfile.mkdtemp(dir=path)
def apply(cols,x):
    y=0
    while x:
        bit=x&-x
        y^=cols[bit.bit_length()-1];x^=bit
    return y
def rank(cols):
    basis={}
    for x in cols:
        while x:
            i=x.bit_length()
            if i not in basis:
                basis[i]=x;break
            x^=basis[i]
    return len(basis)
def transform(v,p,rev=False):
    n,m=p['n'],p['m'];mask=(1<<n)-1
    a=[(v>>(i*n))&mask for i in range(m)]
    phases=list(enumerate(zip(p['R'],p['D'])))
    for k,(r,d) in (reversed(phases) if rev else phases):
        for i in range(k%2,m,2):
            z=a[(i+d)%m];a[i]^=((z<<r)|(z>>(n-r)))&mask
    return sum(x<<(i*n) for i,x in enumerate(a))
def tr(A):
    return [sum(((v>>i)&1)<<j for j,v in enumerate(A)) for i in range(len(A))]
def cellbranch(A,s):
    N=len(A);c=N//s
    # kernel of projection outside the proposed output support
    for b in range(2,c+2):
        for a in range(1,b):
            if a>b-a:continue
            for M in (A, inverse_current):
                for I in itertools.combinations(range(c),a):
                    cols=[M[i*s+j] for i in I for j in range(s)]
                    for J in itertools.combinations(range(c),b-a):
                        mask=sum(((1<<s)-1)<<(j*s) for j in J)
                        if rank([v&~mask for v in cols])<s*a:return b
def search(A,k,n):
    N=len(A);w=(N+63)//64
    cols=(C.c_uint64*(N*w))(*(v>>(64*h)&((1<<64)-1) for v in A for h in range(w)))
    out=(C.c_uint64*w)()
    b=lib.run(N,n,k,cols,out);x=sum(v<<(64*i) for i,v in enumerate(out))
    assert x.bit_count()+apply(A,x).bit_count()==b
    return b,x
def metrics(p):
    global inverse_current
    n,m=p['n'],p['m'];N=n*m
    A,B=([transform(1<<i,p,rev) for i in range(N)] for rev in (False,True))
    assert all(apply(B,x)==1<<i and apply(A,B[i])==1<<i for i,x in enumerate(A))
    h=hashlib.sha256(b''.join(v.to_bytes(N//8,'little') for v in A)).hexdigest()
    r=dict(N=N,profile=p['profile'],sha256=h,kat=hex(A[0]),fixed=N-rank([v^(1<<i) for i,v in enumerate(A)]))
    P=A;dens=[]
    for j in range(4):
        dens.append(sum(v.bit_count() for v in P)/N**2);P=[apply(A,v) for v in P]
    r['density']=dens
    if N<=64:
        P=A;order=1
        while any(v!=1<<i for i,v in enumerate(P)):
            P=[apply(A,v) for v in P];order+=1
            assert order<=10000
        r['order']=order
    k=min({'F':2,'L':3,'S':6}[p['profile']],6 if N<=128 else 5 if N==128 else 4)
    for label,M,I in [('D',A,B),('L',tr(A),tr(B))]:
        u,x=search(M,k,n);v,y=search(I,k,n)
        if v<u:u,x=v,apply(I,y)
        r[label]=[min(u,2*k+2),u,hex(x),hex(apply(M,x)),k]
        if N==64:
            inverse_current=I
            r[label+'byte']=cellbranch(M,8)
    return r
if __name__=='__main__':
    with native_dir() as tmp:
        dest=Path(tmp)/'search.dll'
        subprocess.run(['gcc','-O3','-march=native','-shared','-fPIC',str(root/'reproduce/search.c'),'-o',str(dest)],check=True)
        lib=C.CDLL(str(dest));results=[]
        for p in json.loads((root/'data/parameters.json').read_text()):
            results.append(metrics(p))
            (root/'data/results.json').write_text(json.dumps(results,indent=1))
            print(results[-1]['N'],p['profile'],results[-1]['D'][:2],flush=True)
