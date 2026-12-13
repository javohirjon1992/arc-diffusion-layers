from verify import *
with native_dir() as t:
    so=Path(t)/'aligned.dll'
    subprocess.run(['gcc','-O3','-march=native','-shared','-fPIC',str(root/'reproduce/aligned.c'),'-o',str(so)],check=True)
    lib=C.CDLL(str(so));out=[]
    inputs=[sum((v>>q&1)<<(q*64+c) for q in range(5)) for c in range(64) for v in range(1,32)]
    for p in json.loads((root/'data/parameters.json').read_text()):
        if p['n']*p['m']!=320:continue
        A,I=([transform(1<<i,p,rev) for i in range(320)] for rev in (False,True))
        for direction,M,B in [('D',A,I),('L',tr(A),tr(I))]:
            best=65
            for rev,H in enumerate((M,B)):
                vals=[apply(H,x) for x in inputs]
                images=(C.c_uint64*(len(vals)*5))(*(v>>(64*q)&((1<<64)-1) for v in vals for q in range(5)))
                ids=(C.c_int*3)();v=lib.aligned3(images,ids)
                if v<best:
                    best=v;x=0
                    for i in ids:
                        if i>=0:x^=inputs[i]
                    if rev:x=apply(B,x)
            y=apply(M,x);w=lambda z:((z|(z>>64)|(z>>128)|(z>>192)|(z>>256))&((1<<64)-1)).bit_count()
            assert w(x)+w(y)==best
            out.append(dict(profile=p['profile'],direction=direction,lo=min(8,best),hi=best,x=hex(x),y=hex(y)))
    (root/'data/aligned.json').write_text(json.dumps(out,indent=1))
