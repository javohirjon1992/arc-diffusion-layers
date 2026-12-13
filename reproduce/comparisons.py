"""Compute the component comparisons and paired flip frequencies."""
import sys
import json
import os
from itertools import combinations
import time

import numpy as np


from core.gf2 import _rank
from core import metrics as MT
from core.transforms import existing_transforms, ARCParams, arc_forward, Transform
from core.catalog import load_recommended, arc_transform
from core.spn import avalanche_profile, avalanche_distribution


OUT = "data"
steps = set(sys.argv[1:]) or {"t1", "aval", "diff", "large", "perf", "adapt"}
EX = {t.key: t for t in existing_transforms()}
REC = load_recommended()


def byte_distance(matrix, inverse):
    """Use the same two-sided radius 3 as the value enumeration.

    A vector supported in A maps into B iff projecting the selected
    columns outside B loses rank. Subsets suffice at the minimum.
    """
    width = matrix.N // 8
    groups = range(width)
    for total in range(2, 9):
        for left in range(1, min(total // 2, 3) + 1):
            right = total - left
            if right > width:
                continue
            masks = [sum(255 << (8*i) for i in subset)
                     for subset in combinations(groups, right)]
            for source in (matrix, inverse):
                for subset in combinations(groups,left):
                    cols = [source.cols[i*8+b] for i in subset for b in range(8)]
                    if any(_rank([x & ~mask for x in cols]) < len(cols) for mask in masks):
                        return total, True
    return 8, False


def rec(profile, N, n):
    return REC[f"{profile}-{N}-{n}"]["p"]


def mt(p):
    t = arc_transform(p)
    t.name = f"ARC-{p.profile}-{p.N}"
    return t


def save(name, obj):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


def struct_xor(t):
    """Count XORs in the structured implementation."""
    if t.kind == "proposed":
        return t.params.S / 2
    return None


# ---------------------------------------------------------------- Component table
if "t1" in steps:
    keys32 = ["sha256_S0", "sha256_S1", "sha256_s0", "sha256_s1", "sm3_P0", "sm3_P1", "aes_mc"]
    keys64 = ["sha512_S0", "sha512_S1", "ascon_S0", "ascon_S4", "grostl_mb", "streebog_L"]
    ts = [EX[k] for k in keys32] + [mt(rec(p, 32, 16)) for p in "FLS"] + \
         [EX[k] for k in keys64] + [mt(rec(p, 64, 32)) for p in "FLS"]
    rows = []
    for t in ts:
        t0 = time.time()
        M = t.linmap()
        Mi = M.inverse()
        w = 6 if t.N <= 64 else 3
        bd = MT.branch_number(M, w, Minv=Mi)
        bl = MT.branch_number(M, w, linear=True, Minv=Mi)
        nb = MT.cell_branch_number(M, 4, 3, Minv=Mi)
        byb = byte_distance(M, Mi)
        r = dict(key=t.key, name=t.name, N=t.N, kind=t.kind, note=t.note, source=t.source,
                 bd=bd[0], bd_exact=bd[1], bl=bl[0], bl_exact=bl[1], nib=nb[0], nib_exact=nb[1],
                 byte=byb[0], byte_exact=byb[1], dens=M.density(), dens_inv=Mi.density(),
                 fp=MT.fixed_point_dim(M), order=MT.order_fast(M), mincol=MT.min_column_weight(M),
                 xor_naive=MT.naive_xor_count(M), xor_paar=MT.paar_xor_count(M), xor_struct=struct_xor(t),
                 fd=MT.full_diffusion_rounds(M, 16), fd_inv=MT.full_diffusion_rounds(Mi, 16))
        if t.kind == "proposed":
            r["params"] = t.note
        rows.append(r)
        print(r["name"], r["bd"], r["bl"], r["nib"], r["byte"], r["xor_paar"], f"{time.time() - t0:.0f}s", flush=True)
    save("table1.json", rows)

# ---------------------------------------------------------------- Avalanche
if "aval" in steps:
    ts = [EX[k] for k in ["sha512_S0", "ascon_S0", "grostl_mb", "streebog_L"]] + \
         [mt(rec(p, 64, 32)) for p in "FLS"]
    res = {}
    for t in ts:
        prof, P = avalanche_profile(t.linmap(), 8, 1000)
        dist = avalanche_distribution(t.linmap(), 2, 5000)
        np.save(os.path.join(OUT,t.key+"_paired1000.npy"),np.rint(P*1000).astype(np.uint16))
        res[t.name] = dict(profile=prof, dist_mean=float(dist.mean()), dist_std=float(dist.std()), kind=t.kind,
                           P1=P[0].tolist() if t.name in ("Streebog L", "ARC-S-64", "Ascon Σ0", "ARC-F-64") else None)
        print(t.name, [round(p["avalanche"], 3) for p in prof], flush=True)
    save("avalanche.json", {k: {kk: vv for kk, vv in v.items() if kk != "P1"} for k, v in res.items()})

# ---------------------------------------------------------------- 64-bit diffusion
if "diff" in steps:
    ts = [EX[k] for k in ["sha512_S0", "ascon_S0", "grostl_mb", "streebog_L"]] + \
         [mt(rec(p, 64, 32)) for p in "FLS"]
    res = {}
    for i, t in enumerate(ts):
        M = t.linmap()
        Mi = M.inverse()
        dp, dpi = MT.density_profile(M, 6), MT.density_profile(Mi, 6)
        res[t.name] = dict(dens=dp, dens_inv=dpi)
    save("density64.json", res)

# ---------------------------------------------------------------- Large states
if "large" in steps:
    with open("data/results.json") as source:
        verified = json.load(source)
    pairs = [("ascon_L", 320, 32), ("xoodoo_theta", 384, 32)]
    rows = []
    for key, NN, nn in pairs:
        for t in [EX[key]] + [mt(rec(p, NN, nn)) for p in "FLS"]:
            t0 = time.time()
            M = t.linmap()
            Mi = M.inverse()
            if t.kind == "proposed":
                row = next(v for v in verified if v["N"] == NN and v["profile"] == t.params.profile)
                bd = (row["D"][0], row["D"][0] == row["D"][1])
                bl = (row["L"][0], row["L"][0] == row["L"][1])
            else:
                bd = MT.branch_number(M, 4, Minv=Mi)
                bl = MT.branch_number(M, 4, linear=True, Minv=Mi)
            fd = MT.full_diffusion_rounds(M, 32)
            fdi = MT.full_diffusion_rounds(Mi, 32)
            r = dict(name=t.name, N=t.N, kind=t.kind, bd=bd[0], bd_exact=bd[1], bl=bl[0], bl_exact=bl[1],
                     dens=M.density(), dens_inv=Mi.density(), fd=fd, fd_inv=fdi, fp=MT.fixed_point_dim(M),
                     mincol=MT.min_column_weight(M))
            rows.append(r)
            print(r, f"{time.time() - t0:.0f}s", flush=True)
    save("large.json", rows)

# ---------------------------------------------------------------- Performance
if "adapt" in steps:
    rows = []
    with open("data/table1.json",encoding="utf8") as source:
        small=json.load(source)
    import verify
    import ctypes
    import subprocess
    from pathlib import Path
    native = Path('_build/search.dll').resolve()
    native.parent.mkdir(exist_ok=True)
    subprocess.run(['gcc','-O3','-march=native','-shared','-fPIC','reproduce/search.c','-o',str(native)],check=True)
    verify.lib = ctypes.CDLL(str(native))
    def cell_label(matrix, inverse, size, radius):
        value, exact, *_ = MT.cell_branch_number(matrix,size,radius,Minv=inverse)
        return str(value) + ('' if exact else '+')

    for item in sorted(REC.values(), key=lambda row: (row['p'].N, row['p'].profile)):
        p = item['p']
        matrix = mt(p).linmap()
        inverse = matrix.inverse()
        radius = 6 if p.N<=64 else 5 if p.N==128 else 4 if p.N<=384 else 3
        weight = min(verify.search(A.cols,radius,p.n)[0] for A in (matrix,inverse))
        limit = 2*radius+2
        bit = str(min(weight,limit)) + ('+' if weight>limit else '')
        if p.N<=64:
            entry = next(v for v in small if v['name']==mt(p).name)
            nibble = str(entry['nib']) + ('' if entry['nib_exact'] else '+')
            byte = str(entry['byte']) + ('' if entry['byte_exact'] else '+')
        else:
            nibble = cell_label(matrix,inverse,4,2) if p.N<=256 else '—'
            byte = cell_label(matrix,inverse,8,2) if p.N<=128 else '—'
        rows.append(dict(N=p.N,n=p.n,m=p.m,profile=p.profile,R=p.R,D=p.D,bn=bit,
                         nib=nibble,byte=byte,note=f'wt<={radius}',xor_per_bit=p.S/2))
    save("adapt.json", rows)
print("done")
