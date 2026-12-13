"""Binary linear maps represented by integer columns."""
from __future__ import annotations

import numpy as np


def rotl(x: int, r: int, n: int) -> int:
    r %= n
    mask = (1 << n) - 1
    return ((x << r) | (x >> (n - r))) & mask if r else x & mask


def rotr(x: int, r: int, n: int) -> int:
    return rotl(x, (n - r) % n, n)


def words_to_int(words, n):
    v = 0
    for i, w in enumerate(words):
        v |= (w & ((1 << n) - 1)) << (i * n)
    return v


def int_to_words(v, n, m):
    mask = (1 << n) - 1
    return [(v >> (i * n)) & mask for i in range(m)]


class LinMap:
    """An N-bit linear map with columns ordered from bit zero."""

    def __init__(self, cols, N, name=""):
        self.cols = list(cols)
        self.N = N
        self.name = name


    @classmethod
    def from_function(cls, f, N, name=""):
        return cls([f(1 << j) for j in range(N)], N, name)

    @classmethod
    def identity(cls, N):
        return cls([1 << j for j in range(N)], N, "I")


    def apply(self, x: int) -> int:
        y = 0
        j = 0
        cols = self.cols
        while x:
            if x & 1:
                y ^= cols[j]
            x >>= 1
            j += 1
        return y

    def rows(self):
        N = self.N
        rows = [0] * N
        for j, c in enumerate(self.cols):
            i = 0
            while c:
                if c & 1:
                    rows[i] |= 1 << j
                c >>= 1
                i += 1
        return rows

    def transpose(self):
        return LinMap(self.rows(), self.N, self.name + "^T")

    def compose(self, other):
        """Apply the argument first, then this map."""
        return LinMap([self.apply(c) for c in other.cols], self.N, (f"{self.name}*{other.name}" if len(self.name)+len(other.name)<160 else "composition"))

    def power(self, k):
        R = LinMap.identity(self.N)
        B = self
        while k:
            if k & 1:
                R = B.compose(R)
            B = B.compose(B)
            k >>= 1
        return R

    def is_identity(self):
        return all(c == (1 << j) for j, c in enumerate(self.cols))

    def rank(self):
        return _rank(list(self.cols))

    def inverse(self):
        N = self.N

        rows = self.rows()
        aug = [(rows[i], 1 << i) for i in range(N)]
        r = 0
        for c in range(N):
            piv = None
            for i in range(r, N):
                if (aug[i][0] >> c) & 1:
                    piv = i
                    break
            if piv is None:
                return None
            aug[r], aug[piv] = aug[piv], aug[r]
            pr, pi = aug[r]
            for i in range(N):
                if i != r and (aug[i][0] >> c) & 1:
                    aug[i] = (aug[i][0] ^ pr, aug[i][1] ^ pi)
            r += 1
        inv_rows = [aug[i][1] for i in range(N)]
        inv = LinMap(inv_rows, N).transpose()
        inv.name = self.name + "^-1"
        return inv

    def density(self):
        """Fraction of nonzero matrix entries."""
        return sum(c.bit_count() for c in self.cols) / (self.N * self.N)

    def ones(self):
        return sum(c.bit_count() for c in self.cols)

    def to_numpy(self):
        """Return packed 64-bit column words."""
        N = self.N
        W = (N + 63) // 64
        a = np.zeros((N, W), dtype=np.uint64)
        mask = (1 << 64) - 1
        for j, c in enumerate(self.cols):
            for w in range(W):
                a[j, w] = (c >> (64 * w)) & mask
        return a

    def to_dense(self):
        N = self.N
        D = np.zeros((N, N), dtype=np.uint8)
        for j, c in enumerate(self.cols):
            for i in range(N):
                if (c >> i) & 1:
                    D[i, j] = 1
        return D


def _rank(vecs):
    rank = 0
    vecs = [v for v in vecs if v]
    basis = {}
    for v in vecs:
        while v:
            h = v.bit_length() - 1
            if h in basis:
                v ^= basis[h]
            else:
                basis[h] = v
                rank += 1
                break
    return rank


def popcount_np(a):
    return np.bitwise_count(a).sum(axis=-1)
