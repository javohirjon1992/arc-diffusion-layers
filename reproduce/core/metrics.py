"""Diffusion, support and implementation metrics."""
from __future__ import annotations

import itertools
import math
import time

import numpy as np

from .gf2 import LinMap, popcount_np


def _min_weight_sum(cols_np: np.ndarray, max_w: int):
    """Search for minimum input plus output weight within the input weight limit."""
    N = cols_np.shape[0]
    best = (10 ** 9, None)

    w1 = popcount_np(cols_np)
    j = int(np.argmin(w1))
    best = (int(w1[j]) + 1, (j,))
    if max_w >= 2:
        for i in range(N - 1):
            v = cols_np[i] ^ cols_np[i + 1:]
            pc = popcount_np(v)
            k = int(np.argmin(pc))
            if pc[k] + 2 < best[0]:
                best = (int(pc[k]) + 2, (i, i + 1 + k))
    if max_w >= 3:
        for i in range(N - 2):
            ci = cols_np[i]
            for j in range(i + 1, N - 1):
                v = (ci ^ cols_np[j]) ^ cols_np[j + 1:]
                pc = popcount_np(v)
                k = int(np.argmin(pc))
                if pc[k] + 3 < best[0]:
                    best = (int(pc[k]) + 3, (i, j, j + 1 + k))
    if max_w >= 4:

        pairs_idx = [(i, j) for i in range(N) for j in range(i + 1, N)]
        P = np.array([cols_np[i] ^ cols_np[j] for i, j in pairs_idx])
        pidx = np.array(pairs_idx)
        for k in range(4, max_w + 1):
            for combo in itertools.combinations(range(N), k - 2):
                last = combo[-1]
                start = _pair_start(N, last + 1)
                if start >= len(pairs_idx):
                    continue
                acc = cols_np[combo[0]].copy()
                for c in combo[1:]:
                    acc ^= cols_np[c]
                v = acc ^ P[start:]
                pc = popcount_np(v)
                q = int(np.argmin(pc))
                if pc[q] + k < best[0]:
                    kk, ll = pidx[start + q]
                    best = (int(pc[q]) + k, tuple(combo) + (int(kk), int(ll)))
    return best


def _pair_start(N, i):
    """Index the first pair starting at i."""
    return i * N - i * (i + 1) // 2


def branch_number(M: LinMap, max_w: int = 3, linear: bool = False, Minv: LinMap | None = None):
    """Compute bit branch values subject to the search budget."""
    A = M.transpose() if linear else M
    Ainv = Minv if Minv is not None else M.inverse()
    if linear and Ainv is not None:
        Ainv = Ainv.transpose()
    from . import fastbn
    if fastbn.lib() is not None:
        best = fastbn.min_sum_bits(A.to_numpy(), max_w)
        if Ainv is not None:
            best = fastbn.min_sum_bits(Ainv.to_numpy(), max_w, best)
        bound = 2 * max_w + 2
        return (best if best <= bound else bound), best <= bound, None
    b1 = _min_weight_sum(A.to_numpy(), max_w)
    best = b1
    if Ainv is not None:
        b2 = _min_weight_sum(Ainv.to_numpy(), max_w)
        if b2[0] < best[0]:
            best = b2
    bound = 2 * max_w + 2
    exact = best[0] <= bound
    return (best[0] if exact else bound), exact, best[1]


def cell_branch_number(M: LinMap, s: int, max_w: int = 2, Minv: LinMap | None = None):
    """Evaluate branch values with s-bit cells."""
    from . import fastbn
    if fastbn.lib() is not None:
        Minv = Minv if Minv is not None else M.inverse()
        best = fastbn.min_sum_cells(M.to_numpy(), s, max_w)
        if Minv is not None:
            best = fastbn.min_sum_cells(Minv.to_numpy(), s, max_w, best)
        bound = 2 * max_w + 2
        return (best if best <= bound else bound), best <= bound
    N = M.N
    nc = N // s

    def cellw(arr):

        K = arr.shape[0]
        tot = np.zeros(K, dtype=np.int64)
        cmask = np.uint64((1 << s) - 1)
        for w in range(arr.shape[1]):
            col = arr[:, w]
            for c in range(64 // s):
                tot += ((col >> np.uint64(c * s)) & cmask) != 0
        return tot

    def search(L):
        cols = L.to_numpy()
        best = 10 ** 9
        vals = np.arange(1, 1 << s)

        img = []
        for c in range(nc):
            block = cols[c * s:(c + 1) * s]
            out = np.zeros((len(vals), cols.shape[1]), dtype=np.uint64)
            for b in range(s):
                sel = ((vals >> b) & 1).astype(bool)
                out[sel] ^= block[b]
            img.append(out)
        for k in range(1, max_w + 1):
            for combo in itertools.combinations(range(nc), k):
                acc = img[combo[0]]
                for c in combo[1:]:
                    acc = (acc[:, None, :] ^ img[c][None, :, :]).reshape(-1, cols.shape[1])
                cw = cellw(acc)
                m = int(cw.min()) + k
                if m < best:
                    best = m
        return best

    best = search(M)
    Minv = Minv if Minv is not None else M.inverse()
    if Minv is not None:
        best = min(best, search(Minv))
    bound = 2 * max_w + 2
    return (best if best <= bound else bound), best <= bound


def full_diffusion_rounds(M: LinMap, max_r: int = 32):
    """Find the first round with complete structural reach."""
    N = M.N
    full = (1 << N) - 1

    supp = list(M.cols)
    cur = list(supp)
    for r in range(1, max_r + 1):
        if all(c == full for c in cur):
            return r
        nxt = []
        for c in cur:
            acc = 0
            x = c
            j = 0
            while x:
                if x & 1:
                    acc |= supp[j]
                x >>= 1
                j += 1
            nxt.append(acc)
        cur = nxt
    return None


def density_profile(M: LinMap, rounds: int = 8):
    """Track density under binary matrix powers."""
    res = []
    P = M
    for r in range(1, rounds + 1):
        res.append(P.density())
        P = M.compose(P)
    return res


def min_column_weight(M: LinMap):
    return min(c.bit_count() for c in M.cols)


def fixed_point_dim(M: LinMap):
    """Dimension of the kernel of M + I."""
    N = M.N
    cols = [c ^ (1 << j) for j, c in enumerate(M.cols)]
    return N - LinMap(cols, N).rank()


def matrix_order(M: LinMap, limit: int = 4096):
    """Search for an identity power within the supplied limit."""
    P = M
    for k in range(1, limit + 1):
        if P.is_identity():
            return k
        P = M.compose(P)
    return None


def order_fast(M: LinMap, limit_pow=None):
    """Exact order for invertible maps of up to 64 bits. An unsupported map
    raises an exception. limit_pow is accepted only for legacy call sites."""
    from .exact_order import exact
    return exact(M.cols)


def naive_xor_count(M: LinMap):
    """Count XORs for direct matrix evaluation."""
    return sum(max(r.bit_count() - 1, 0) for r in M.rows())


def paar_xor_count(M: LinMap, max_iter: int = 100000):
    """Estimate XOR count using Paar common subexpressions."""
    rows = [set(i for i in range(M.N) if (r >> i) & 1) for r in M.rows()]
    nxt = M.N
    count = 0
    for _ in range(max_iter):

        freq = {}
        for r in rows:
            if len(r) < 2:
                continue
            rl = sorted(r)
            for a in range(len(rl)):
                for b in range(a + 1, len(rl)):
                    key = (rl[a], rl[b])
                    freq[key] = freq.get(key, 0) + 1
        if not freq:
            break
        (a, b), f = max(freq.items(), key=lambda kv: kv[1])
        if f < 2:
            break
        new = nxt
        nxt += 1
        count += 1
        for r in rows:
            if a in r and b in r:
                r.discard(a)
                r.discard(b)
                r.add(new)
    count += sum(max(len(r) - 1, 0) for r in rows)
    return count


def time_function(fn, state, reps=20000):
    t0 = time.perf_counter()
    for _ in range(reps):
        state = fn(state)
    dt = time.perf_counter() - t0
    return dt / reps
