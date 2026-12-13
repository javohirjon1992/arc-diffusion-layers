"""Substitution-permutation networks for diffusion experiments."""
from __future__ import annotations

import numpy as np

from .gf2 import LinMap

PRESENT_SBOX = np.array([0xC, 0x5, 0x6, 0xB, 0x9, 0x0, 0xA, 0xD, 0x3, 0xE, 0xF, 0x8, 0x4, 0x7, 0x1, 0x2],
                        dtype=np.uint8)


class ToySPN:
    def __init__(self, L: LinMap, seed: int = 2024):
        self.N = L.N
        assert self.N % 4 == 0
        self.D = L.to_dense().astype(np.uint8)
        rng = np.random.default_rng(seed)
        self.rc = rng.integers(0, 2, size=(64, self.N), dtype=np.uint8)

        self.sb_bits = np.array([[(PRESENT_SBOX[v] >> k) & 1 for k in range(4)] for v in range(16)], dtype=np.uint8)

    def sbox_layer(self, X):
        K = X.shape[0]
        nib = X.reshape(K, -1, 4)
        v = nib[:, :, 0] | (nib[:, :, 1] << 1) | (nib[:, :, 2] << 2) | (nib[:, :, 3] << 3)
        return self.sb_bits[v].reshape(K, self.N)

    def linear_layer(self, X):
        return (X.astype(np.int32) @ self.D.T.astype(np.int32) & 1).astype(np.uint8)

    def rounds(self, X, R):
        """Iterate the network rounds."""
        out = []
        for r in range(R):
            X = X ^ self.rc[r]
            X = self.sbox_layer(X)
            X = self.linear_layer(X)
            out.append(X)
        return out


def avalanche_profile(L: LinMap, R: int = 6, samples: int = 300, seed: int = 7):
    """Measure bit flips across rounds."""
    spn = ToySPN(L)
    N = L.N
    rng = np.random.default_rng(seed)
    X = rng.integers(0, 2, size=(samples, N), dtype=np.uint8)
    base = spn.rounds(X, R)
    P = np.zeros((R, N, N))
    for i in range(N):
        Xi = X.copy()
        Xi[:, i] ^= 1
        outs = spn.rounds(Xi, R)
        for r in range(R):
            P[r, i] = (outs[r] ^ base[r]).mean(axis=0)
    res = []
    for r in range(R):
        Pr = P[r]
        res.append(dict(
            round=r + 1,
            avalanche=float(Pr.sum(axis=1).mean() / N),
            sac_mean_dev=float(np.abs(Pr - 0.5).mean()),
            sac_max_dev=float(np.abs(Pr - 0.5).max()),
            dependence=float((Pr > 0).mean()),
        ))
    return res, P


def avalanche_distribution(L: LinMap, R: int, samples: int = 2000, seed: int = 9):
    """Measure the distribution of output changes."""
    spn = ToySPN(L)
    N = L.N
    rng = np.random.default_rng(seed)
    X = rng.integers(0, 2, size=(samples, N), dtype=np.uint8)
    pos = rng.integers(0, N, size=samples)
    Xi = X.copy()
    Xi[np.arange(samples), pos] ^= 1
    a = spn.rounds(X, R)[-1]
    b = spn.rounds(Xi, R)[-1]
    return (a ^ b).sum(axis=1)
