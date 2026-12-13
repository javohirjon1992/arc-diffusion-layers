"""Dependent and eight-state, scalar, in-register timing with independent reference outputs."""
from verify import *
import os,time,random,platform,statistics
data=root/'data'
params={p['profile']:p for p in json.loads((data/'parameters.json').read_text()) if p['m']*p['n']==64}
rotations={'Ascon':[0,19,28],'SHA512':[28,34,39]}
code=['#include <stdint.h>']
for label in [*params,*rotations]:
    code.append(f'static inline uint64_t op{label}(uint64_t x){{')
    if label in params:
        code.append('uint32_t a=x, b=x>>32;')
        for j,r in enumerate(params[label]['R']):
            a,b=('a','b') if j%2==0 else ('b','a')
            code.append(f'{a} ^= ({b}<<{r}) | ({b}>>{32-r});')
        code.append('return ((uint64_t)b<<32)|a;}')
    else:
        code.append('return '+' ^ '.join(f'((x>>{j})|(x<<{64-j}))' if j else 'x' for j in rotations[label])+';}')
    for w in (1,8):
        code.append(f'void run{label}{w}(uint64_t *s,int n){{')
        for j in range(w):code.append(f'uint64_t x{j}=s[{j}];')
        code.append('for(int i=0;i<n;i++){')
        for j in range(w):code.append(f'x{j}=op{label}(x{j});')
        code.append('}')
        for j in range(w):code.append(f's[{j}]=x{j};')
        code.append('}')
def reference(x,label):
    if label in params:return transform(x,params[label])
    val=0
    for r in rotations[label]:val^=((x>>r)|(x<<(64-r)))&((1<<64)-1)
    return val
def repeat(x,label,n):
    A=[reference(1<<j,label) for j in range(64)]
    while n:
        if n&1:x=apply(A,x)
        A=[apply(A,z) for z in A];n>>=1
    return x
with native_dir() as td:
    folder=Path(td);so=folder/'run.dll';src=folder/'run.c';src.write_text('\n'.join(code))
    flags=['-O3','-fno-tree-vectorize','-shared','-fPIC']
    subprocess.run(['gcc',*flags,str(src),'-o',str(so)],check=True)
    lib=C.CDLL(str(so));core=pin_cpu()
    output=dict(compiler=subprocess.check_output(['gcc','--version'],text=True).splitlines()[0],os=platform.platform(),core=core,cpu=cpu_name(),flags=flags,values={})
    rng=random.Random(4317);tests=[]
    for name in [*params,*rotations]:
        for w in [1,8]:
            f=getattr(lib,f'run{name}{w}');f.argtypes=[C.POINTER(C.c_uint64),C.c_int];f.restype=None
            n=1200000//w+3;inputs=[rng.getrandbits(64) for _ in range(w)]
            expected=[repeat(x,name,n) for x in inputs];arr=(C.c_uint64*w)(*inputs);f(arr,8192)
            tests.append((name,w,n,inputs,expected,f));output['values'][name+str(w)]=[]
    for _ in range(31):
        rng.shuffle(tests)
        for name,w,n,inputs,expected,f in tests:
            arr=(C.c_uint64*w)(*inputs);start=time.perf_counter_ns();f(arr,n);end=time.perf_counter_ns()
            assert list(arr)==expected
            output['values'][name+str(w)].append((end-start)/(w*n))
    (data/'streams.json').write_text(json.dumps(output,indent=1))
    print(output['cpu'],output['compiler'])
    for key,v in output['values'].items():print(key,[round(t,3) for t in statistics.quantiles(v,n=4,method='inclusive')])
