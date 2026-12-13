"""Compare supplied C phase schedules with the manifest on a binary basis.
Usage: python reproduce/archive_audit.py (reads the original C files in inputs).
"""
from verify import *
import re,sys,zipfile
out={}
for file,inner in zip(['ARC_benchmark','ARC_dastur'],['ARC_benchmark/bench.c','ARC_dastur/tezlik_paketi/bench.c']):
    raw=(root/'inputs'/(file+'.c')).read_bytes();s=raw.decode();rows=[]
    for idx,p in enumerate(json.loads((root/'data/parameters.json').read_text())):
        match=re.search(r'void arc_'+str(idx)+r'\([^)]*\)\s*\{([^}]+)\}',s)
        if match is None:
            rows.append([p['n']*p['m'],p['profile'],None]);continue
        body=match.group(1)
        body=re.sub(r'x\[(\d+)\] \^= x\[(\d+)\];',lambda q:f'x[{q[1]}] ^= ROTL{p["n"]}(x[{q[2]}],0);',body)
        ops=[tuple(map(int,v)) for v in re.findall(r'x\[(\d+)\] \^= ROTL(\d+)\(x\[(\d+)\],(\d+)\)',body)]
        n,m=p['n'],p['m'];N=n*m;mask=(1<<n)-1
        assert len(ops)==len(p['R'])*m//2
        different=0
        for i in range(N):
            a=[0]*m;a[i//n]=1<<(i%n)
            for dst,width,src,r in ops:
                assert width==n
                z=a[src];a[dst]^=((z<<r)|(z>>(n-r)))&mask
            y=sum(z<<(j*n) for j,z in enumerate(a))
            different+=y!=transform(1<<i,p)
        rows.append([N,p['profile'],different])
    out[inner]={'sha256':hashlib.sha256(raw).hexdigest(),'columns_differing':rows}
(root/'data/archive_audit.json').write_text(json.dumps(out,indent=1))
