"""Generate three unrolled 64-bit scalar kernels and time dependent invocations."""
from verify import *
import os,platform,statistics,time
ps=[p for p in json.loads((root/'data/parameters.json').read_text()) if p['n']*p['m']==64]
code='#include <stdint.h>\n'
for p in ps:
    name=p['profile']
    code+=f'__attribute__((noinline)) uint64_t {name}(uint64_t x){{uint32_t a=x,b=x>>32;\n'
    for k,r in enumerate(p['R']):
        a,b=('a','b') if k%2==0 else ('b','a')
        code+=f'{a}^=({b}<<{r})|({b}>>{32-r});\n'
    code+='return (uint64_t)b<<32|a;}\n'
    code+=f'uint64_t loop{name}(uint64_t x,int count){{while(count--)x={name}(x);return x;}}\n'
with native_dir() as td:
    path=Path(td);(path/'bench.c').write_text(code);so=path/'bench.dll'
    flags=['-O3','-fno-tree-vectorize','-fPIC','-shared']
    subprocess.run(['gcc',*flags,str(path/'bench.c'),'-o',str(so)],check=True)
    lib=C.CDLL(str(so));cpu=pin_cpu()
    out={'compiler':subprocess.check_output(['gcc','--version'],text=True).splitlines()[0],'flags':flags,'platform':platform.platform(),'cpu':cpu_name(),'affinity':cpu,'n':1000003,'profiles':{}}
    for p in ps:
        f=getattr(lib,'loop'+p['profile']);f.argtypes=[C.c_uint64,C.c_int];f.restype=C.c_uint64
        for i in range(64):assert f(1<<i,1)==transform(1<<i,p)
        x=f(0x0123456789abcdef,8192);times=[]
        for t in range(21):
            start=time.perf_counter_ns();x=f(x,out['n']);times.append((time.perf_counter_ns()-start)/out['n'])
        out['profiles'][p['profile']]=dict(ns_per_state=times,checksum=hex(x),median=statistics.median(times),quartiles=statistics.quantiles(times,n=4,method='inclusive'))
    (root/'data/bench.json').write_text(json.dumps(out,indent=1))
